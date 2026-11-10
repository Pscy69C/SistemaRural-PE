"""Inicio de sesión y permisos. Las contraseñas se guardan como hashes con sal."""
import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from uuid import uuid4


class Acceso:
    def __init__(self, repositorio):
        self.repo = repositorio
        self._sesiones = {}
        self._intentos = {}
        self.repo._db.execute('''CREATE TABLE IF NOT EXISTS cuentas (
            id TEXT PRIMARY KEY, correo TEXT UNIQUE NOT NULL,
            sal BLOB NOT NULL, resumen BLOB NOT NULL,
            rol TEXT NOT NULL CHECK(rol IN ('administrador', 'profesional')),
            profesional TEXT REFERENCES personas(id))''')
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
        correo = self.validar(correo, clave)
        sal = secrets.token_bytes(16)
        try:
            self.repo._db.execute('INSERT INTO cuentas VALUES (?,?,?,?,?,?)',
                (str(uuid4()), correo, sal, self.resumen(clave, sal), rol, profesional))
        except sqlite3.IntegrityError:
            raise ValueError('Ese correo ya tiene una cuenta.') from None

    def correo_maestro(self):
        cuenta = self.repo._db.execute(
            "SELECT correo FROM cuentas WHERE rol='administrador'"
        ).fetchone()
        return cuenta['correo'] if cuenta else ''

    def crear_maestra(self, correo, clave):
        with self.repo.transaccion():
            if self.repo._db.execute("SELECT 1 FROM cuentas WHERE rol='administrador'").fetchone():
                raise ValueError('La cuenta maestra ya está configurada.')
            self._guardar_cuenta(correo, clave, 'administrador')

    def iniciar(self, correo, clave):
        correo = correo.strip().lower()
        ahora = time.monotonic()
        intentos, hasta = self._intentos.get(correo, (0, 0))
        if ahora < hasta:
            raise ValueError('Demasiados intentos. Espera un minuto.')
        cuenta = self.repo._db.execute('SELECT * FROM cuentas WHERE correo=?', (correo,)).fetchone()
        sal = cuenta['sal'] if cuenta else self._sal_falsa
        resultado = self.resumen(clave[:129], sal)
        if not cuenta or len(clave) > 128 or not hmac.compare_digest(resultado, cuenta['resumen']):
            intentos += 1
            self._intentos[correo] = (intentos, ahora + 60 if intentos >= 5 else 0)
            raise ValueError('Correo o contraseña incorrectos.')
        self._intentos.pop(correo, None)
        token = secrets.token_urlsafe(32)
        self._sesiones[token] = dict(cuenta)
        return token

    def usuario(self, token):
        if token not in self._sesiones:
            raise ValueError('Inicia sesión para continuar.')
        cuenta = self._sesiones[token]
        if not self.repo._db.execute('SELECT 1 FROM cuentas WHERE id=?', (cuenta['id'],)).fetchone():
            self.cerrar(token)
            raise ValueError('La cuenta fue eliminada. Inicia sesión con otra cuenta.')
        return {k: cuenta[k] for k in ('correo', 'rol', 'profesional')}

    def exigir_maestra(self, token):
        if self.usuario(token)['rol'] != 'administrador':
            raise ValueError('Solo la cuenta maestra puede registrar profesionales.')

    def cerrar(self, token):
        self._sesiones.pop(token, None)

    def registrar_profesional(self, token, sistema, nombre, documento, correo, clave, profesion="", tipo_documento="DNI"):
        self.exigir_maestra(token)
        if not profesion.strip():
            raise ValueError('Introduce la profesión del profesional.')
        self.validar(correo, clave)
        with self.repo.transaccion():
            persona = sistema.registrar('profesional', nombre, documento, profesion, tipo_documento)
            self._guardar_cuenta(correo, clave, 'profesional', persona.id)
        return persona


class SistemaConSesion:
    """Comprueba la sesión en cada operación utilizada por la ventana."""
    def __init__(self, sistema, acceso, token):
        self._sistema, self._acceso, self._token = sistema, acceso, token

    def registrar(self, tipo, nombre, documento, tipo_documento="DNI"):
        self._acceso.usuario(self._token)
        if tipo != 'paciente':
            raise ValueError('Los profesionales se registran desde su sección exclusiva.')
        return self._sistema.registrar(tipo, nombre, documento, tipo_documento=tipo_documento)

    def editar(self, tipo, identificador, nombre, documento, profesion="", tipo_documento="DNI"):
        self._acceso.usuario(self._token)
        if tipo == 'profesional':
            self._acceso.exigir_maestra(self._token)
            if not profesion.strip():
                raise ValueError('Introduce la profesión.')
        return self._sistema.editar(tipo, identificador, nombre, documento, profesion, tipo_documento)

    def eliminar(self, tipo, identificador):
        self._acceso.usuario(self._token)
        if tipo == 'profesional':
            self._acceso.exigir_maestra(self._token)
        self._sistema.eliminar(tipo, identificador)

    def personas(self, tipo):
        self._acceso.usuario(self._token)
        return self._sistema.personas(tipo)

    def citas(self):
        self._acceso.usuario(self._token)
        return self._sistema.citas()

    def agendar(self, *argumentos):
        self._acceso.usuario(self._token)
        return self._sistema.agendar(*argumentos)

    def cambiar_estado(self, *argumentos):
        self._acceso.usuario(self._token)
        return self._sistema.cambiar_estado(*argumentos)

    def reporte(self):
        self._acceso.usuario(self._token)
        return self._sistema.reporte()
