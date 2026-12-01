import hashlib
import hmac
import re
import secrets
import time
from uuid import uuid4
from .modelos import Estado
from .servicios import resumir_citas


class Acceso:
    def __init__(self, repositorio):
        self.repo = repositorio
        self._sesiones = {}
        self._intentos = {}
        self._sal_falsa = secrets.token_bytes(16)

    @staticmethod
    def validar(correo, clave):
        correo = correo.strip().lower()
        if len(correo) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', correo):
            raise ValueError('Introduce un correo válido.')
        if not 8 <= len(clave) <= 128:
            raise ValueError('La contraseña debe tener entre 8 y 128 caracteres.')
        return correo

    @staticmethod
    def resumen(clave, sal):
        return hashlib.pbkdf2_hmac('sha256', clave.encode(), sal, 600000)

    def _guardar_cuenta(self, correo, clave, rol, profesional=None):
        if rol not in ('administrador', 'secretaria', 'profesional'):
            raise ValueError('Rol de cuenta desconocido.')
        correo = self.validar(correo, clave)
        sal = secrets.token_bytes(16)
        # Solo la contraseña se protege: se guarda su resumen PBKDF2 y la sal, nunca el texto.
        self.repo.agregar_cuenta({
            'id': str(uuid4()), 'correo': correo, 'rol': rol, 'profesional': profesional,
            'sal': sal.hex(), 'resumen': self.resumen(clave, sal).hex(),
        })

    def correo_maestro(self):
        cuenta = self.repo.buscar_cuenta(rol='administrador')
        return cuenta['correo'] if cuenta else ''

    def crear_maestra(self, correo, clave):
        with self.repo.transaccion():
            if self.repo.buscar_cuenta(rol='administrador'):
                raise ValueError('La cuenta maestra ya está configurada.')
            self._guardar_cuenta(correo, clave, 'administrador')

    def restablecer_clave(self, token, correo, clave):
        self.exigir_maestra(token)
        cuenta = self.repo.buscar_cuenta(correo=correo.strip().lower())
        if not cuenta or cuenta['rol'] not in ('secretaria', 'profesional'):
            raise ValueError('Introduce el correo registrado de una secretaria o un profesional.')
        self._cambiar_clave(cuenta, clave)

    def recuperar_maestra_local(self, clave):
        cuenta = self.repo.buscar_cuenta(rol='administrador')
        if not cuenta:
            raise ValueError('Configura primero la cuenta maestra.')
        self._cambiar_clave(cuenta, clave)

    def _cambiar_clave(self, cuenta, clave):
        correo = self.validar(cuenta['correo'], clave)
        sal = secrets.token_bytes(16)
        resumen = self.resumen(clave, sal).hex()
        with self.repo.transaccion():
            cuenta.update(sal=sal.hex(), resumen=resumen)
        self._intentos.pop(correo, None)
        for token, sesion in list(self._sesiones.items()):
            if sesion['id'] == cuenta['id']:
                self.cerrar(token)

    def iniciar(self, correo, clave):
        correo = correo.strip().lower()
        ahora = time.monotonic()
        intentos, hasta = self._intentos.get(correo, (0, 0))
        if ahora < hasta:
            raise ValueError('Acceso bloqueado. Intenta de nuevo en un minuto.')
        if hasta:
            intentos = 0
        cuenta = self.repo.buscar_cuenta(correo=correo)
        sal = bytes.fromhex(cuenta['sal']) if cuenta else self._sal_falsa
        resultado = self.resumen(clave[:129], sal)
        if not cuenta or len(clave) > 128 or not hmac.compare_digest(resultado, bytes.fromhex(cuenta['resumen'])):
            intentos += 1
            self._intentos[correo] = (intentos, ahora + 60 if intentos >= 5 else 0)
            if intentos >= 5:
                raise ValueError('Acceso bloqueado durante un minuto.')
            raise ValueError('Correo o contraseña incorrectos.')
        self._intentos.pop(correo, None)
        self._validar_profesional_activo(cuenta)
        token = secrets.token_urlsafe(32)
        self._sesiones[token] = {
            'id': cuenta['id'], 'correo': cuenta['correo'],
            'rol': cuenta['rol'], 'profesional': cuenta['profesional'],
        }
        return token

    def _validar_profesional_activo(self, cuenta):
        if cuenta['rol'] == 'profesional' and not self.repo.profesional_activo(cuenta['profesional']):
            raise ValueError('La cuenta del profesional está desactivada.')

    def usuario(self, token):
        if token not in self._sesiones:
            raise ValueError('Inicia sesión para continuar.')
        cuenta = self._sesiones[token]
        actual = self.repo.buscar_cuenta(id=cuenta['id'])
        if not actual:
            self.cerrar(token)
            raise ValueError('La cuenta fue eliminada. Inicia sesión con otra cuenta.')
        self._validar_profesional_activo(actual)
        return {k: actual[k] for k in ('correo', 'rol', 'profesional')}

    def exigir_maestra(self, token):
        if self.usuario(token)['rol'] != 'administrador':
            raise ValueError('Solo la cuenta maestra puede administrar las cuentas y los profesionales.')

    def cerrar(self, token):
        self._sesiones.pop(token, None)

    def cerrar_sesiones_profesional(self, identificador):
        for token, sesion in list(self._sesiones.items()):
            if sesion['profesional'] == identificador:
                self.cerrar(token)

    def registrar_profesional(self, token, sistema, nombre, documento, correo, clave, profesion="", tipo_documento="DNI"):
        self.exigir_maestra(token)
        if not profesion.strip(' ,;\t\r\n'):
            raise ValueError('Introduce al menos una profesión.')
        self.validar(correo, clave)
        with self.repo.transaccion():
            persona = sistema.registrar('profesional', nombre, documento, profesion, tipo_documento)
            self._guardar_cuenta(correo, clave, 'profesional', persona.id)
        return persona

    def secretarias(self, token):
        self.exigir_maestra(token)
        return self.repo.correos_por_rol('secretaria')

    def registrar_secretaria(self, token, correo, clave):
        self.exigir_maestra(token)
        self._guardar_cuenta(correo, clave, 'secretaria')


class SistemaConSesion:
    """Permisos: administración, recepción y atención clínica por separado."""
    def __init__(self, sistema, acceso, token):
        self._sistema, self._acceso, self._token = sistema, acceso, token

    def usuario(self):
        usuario = self._acceso.usuario(self._token)
        if usuario['rol'] not in ('administrador', 'secretaria', 'profesional'):
            raise ValueError('La cuenta no tiene un rol válido.')
        if usuario['rol'] == 'profesional' and not usuario['profesional']:
            raise ValueError('La cuenta no tiene un profesional asignado.')
        return usuario

    def exigir_gestion(self):
        if self.usuario()['rol'] not in ('administrador', 'secretaria'):
            raise ValueError('El doctor solo puede consultar sus citas y registrar la atención.')

    def registrar(self, tipo, nombre, documento, tipo_documento="DNI"):
        self.exigir_gestion()
        if tipo != 'paciente':
            raise ValueError('Los profesionales se registran desde su sección exclusiva.')
        return self._sistema.registrar(tipo, nombre, documento, tipo_documento=tipo_documento)

    def editar(self, tipo, identificador, nombre, documento, profesion="", tipo_documento="DNI"):
        self.exigir_gestion()
        if tipo == 'profesional':
            self._acceso.exigir_maestra(self._token)
            if not profesion.strip(' ,;\t\r\n'):
                raise ValueError('Introduce al menos una profesión.')
        return self._sistema.editar(tipo, identificador, nombre, documento, profesion, tipo_documento)

    def eliminar(self, tipo, identificador):
        self.exigir_gestion()
        if tipo == 'profesional':
            self._acceso.exigir_maestra(self._token)
        self._sistema.eliminar(tipo, identificador)

    def profesional_activo(self, identificador):
        self.exigir_gestion()
        return self._sistema.profesional_activo(identificador)

    def cambiar_actividad_profesional(self, identificador, activo):
        self._acceso.exigir_maestra(self._token)
        self._sistema.cambiar_actividad_profesional(identificador, activo)
        if not activo:
            self._acceso.cerrar_sesiones_profesional(identificador)

    def personas(self, tipo):
        usuario = self.usuario()
        personas = self._sistema.personas(tipo)
        if usuario['rol'] != 'profesional':
            return personas
        if tipo == 'profesional':
            return [p for p in personas if p.id == usuario['profesional']]
        pacientes_propios = {c['paciente'] for c in self.citas()}
        return [p for p in personas if p.id in pacientes_propios]

    def citas(self):
        usuario = self.usuario()
        citas = self._sistema.citas()
        if usuario['rol'] == 'profesional':
            return [c for c in citas if c['profesional'] == usuario['profesional']]
        return citas

    def agendar(self, *argumentos):
        self.exigir_gestion()
        return self._sistema.agendar(*argumentos)

    def reprogramar(self, identificador, fecha, minutos):
        self.exigir_gestion()
        return self._sistema.reprogramar(identificador, fecha, minutos)

    def cambiar_estado(self, identificador, nuevo):
        usuario = self.usuario()
        if usuario['rol'] == 'profesional':
            if nuevo != Estado.ATENDIDA.value:
                raise ValueError('El doctor solo puede marcar sus citas como atendidas.')
            if not any(c['id'] == identificador for c in self.citas()):
                raise ValueError('La cita no pertenece a este doctor.')
        elif usuario['rol'] == 'secretaria' and nuevo != Estado.CANCELADA.value:
            raise ValueError('La atención solo puede registrarla el doctor. Puedes cancelar la cita.')
        return self._sistema.cambiar_estado(identificador, nuevo)

    def reporte(self):
        return resumir_citas(self.citas())
