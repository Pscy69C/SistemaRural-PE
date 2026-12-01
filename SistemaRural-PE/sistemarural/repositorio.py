import copy
import json
import stat
import tempfile
import os
from contextlib import contextmanager
from pathlib import Path
from .modelos import PersonaFactory


class RepositorioJSON:
    """Repository: guarda pacientes, profesionales, citas y cuentas en un JSON legible."""

    def __init__(self, ruta):
        self._ruta = Path(ruta)
        self._nivel = 0  # profundidad de transacciones abiertas
        self._bloqueo = (self._ruta.parent / '.bloqueo').open('a+b')
        try:
            self._bloquear()
            if self._ruta.exists():
                try:
                    self._datos = json.loads(self._ruta.read_text(encoding='utf-8'))
                    if not isinstance(self._datos, dict) or any(
                        not isinstance(self._datos.get(nombre, []), list)
                        for nombre in ('personas', 'citas', 'cuentas')
                    ):
                        raise ValueError()
                except ValueError:
                    raise ValueError(
                        'datos.json no se puede leer. Cierra el programa y revisa datos.anterior.json.'
                    ) from None
                if os.name != 'nt':
                    self._ruta.chmod(stat.S_IRUSR | stat.S_IWUSR)
            else:
                if self._ruta.with_name('datos.anterior.json').exists():
                    raise ValueError('Falta datos.json. Revisa la copia datos.anterior.json antes de iniciar.')
                self._datos = {}
            for coleccion in ('personas', 'citas', 'cuentas'):
                self._datos.setdefault(coleccion, [])
        except BaseException:
            self.cerrar()
            raise

    def _bloquear(self):
        try:
            if os.name == 'nt':
                import msvcrt
                self._bloqueo.seek(0)
                msvcrt.locking(self._bloqueo.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self._bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ValueError('Los datos ya están abiertos. Cierra la otra ventana de SistemaRural-PE.') from None

    @staticmethod
    def _escribir_atomico(ruta, contenido):
        archivo = tempfile.NamedTemporaryFile(dir=ruta.parent, delete=False)
        temporal = Path(archivo.name)
        try:
            with archivo:
                archivo.write(contenido)
                archivo.flush()
                os.fsync(archivo.fileno())
            os.replace(temporal, ruta)
        finally:
            temporal.unlink(missing_ok=True)

    def _guardar(self):
        contenido = json.dumps(self._datos, ensure_ascii=False, indent=2).encode('utf-8')
        if self._ruta.exists():
            anterior = self._ruta.read_bytes()
            if anterior == contenido:
                return
            self._escribir_atomico(self._ruta.with_name('datos.anterior.json'), anterior)
        self._escribir_atomico(self._ruta, contenido)

    @contextmanager
    def transaccion(self):
        """Si algo falla dentro del bloque, se deshacen todos sus cambios."""
        copia = copy.deepcopy(self._datos)
        self._nivel += 1
        try:
            yield
            if self._nivel == 1:
                self._guardar()
        except BaseException:
            self._datos = copia
            raise
        finally:
            self._nivel -= 1

    # ---------- Personas ----------
    def _registro(self, identificador, tipo):
        for registro in self._datos['personas']:
            if registro['id'] == identificador and registro['tipo'] == tipo:
                return registro
        return None

    def _documento_repetido(self, persona):
        # Un mismo documento no puede registrarse dos veces, ni en dos roles.
        return any(
            r['tipo_documento'] == persona.tipo_documento and r['documento'] == persona.documento
            and r['id'] != persona.id
            for r in self._datos['personas']
        )

    @staticmethod
    def _a_diccionario(tipo, persona):
        registro = {'id': persona.id, 'tipo': tipo, 'nombre': persona.nombre,
                    'tipo_documento': persona.tipo_documento, 'documento': persona.documento}
        if tipo == 'profesional':
            registro['profesion'] = persona.profesion
        return registro

    def guardar_persona(self, tipo, persona):
        if self._documento_repetido(persona):
            raise ValueError('Ya existe una persona con ese tipo y número de documento.')
        with self.transaccion():
            self._datos['personas'].append(self._a_diccionario(tipo, persona))

    def editar_persona(self, tipo, persona):
        registro = self._registro(persona.id, tipo)
        if registro is None:
            raise ValueError('El registro ya no existe.')
        if self._documento_repetido(persona):
            raise ValueError('Ya existe una persona con ese tipo y número de documento.')
        with self.transaccion():
            registro.update(self._a_diccionario(tipo, persona))

    def eliminar_persona(self, tipo, identificador):
        if self._registro(identificador, tipo) is None:
            raise ValueError('El registro ya no existe.')
        if any(identificador in (c['paciente'], c['profesional']) for c in self._datos['citas']):
            alternativa = 'Usa Desactivar para conservar el historial.' if tipo == 'profesional' else 'Puedes editar sus datos.'
            raise ValueError(f'Tiene citas vinculadas. {alternativa}')
        # Eliminar un profesional también elimina su cuenta.
        with self.transaccion():
            self._datos['cuentas'] = [c for c in self._datos['cuentas'] if c['profesional'] != identificador]
            self._datos['personas'] = [r for r in self._datos['personas'] if r['id'] != identificador]

    def profesional_activo(self, identificador):
        registro = self._registro(identificador, 'profesional')
        return registro is not None and registro.get('activo', True)

    def cambiar_actividad_profesional(self, identificador, activo):
        registro = self._registro(identificador, 'profesional')
        if registro is None:
            raise ValueError('El profesional ya no existe.')
        with self.transaccion():
            registro['activo'] = activo

    def personas(self, tipo):
        return [
            PersonaFactory.crear(tipo, r['id'], r['nombre'], r['documento'],
                                 r.get('profesion', ''), r['tipo_documento'])
            for r in self._datos['personas'] if r['tipo'] == tipo
        ]

    # ---------- Citas ----------
    def filas_citas(self):
        return sorted((dict(c) for c in self._datos['citas']), key=lambda c: c['inicio'])

    def insertar_cita(self, cita):
        with self.transaccion():
            self._datos['citas'].append({
                'id': cita.id, 'paciente': cita.paciente_id, 'profesional': cita.profesional_id,
                'inicio': cita.inicio.isoformat(), 'fin': cita.fin.isoformat(), 'estado': cita.estado.value,
            })

    def actualizar_cita(self, identificador, **cambios):
        with self.transaccion():
            for cita in self._datos['citas']:
                if cita['id'] == identificador:
                    cita.update(cambios)
                    return
            raise ValueError('La cita no existe.')

    def cambiar_estado(self, identificador, estado):
        self.actualizar_cita(identificador, estado=estado.value)

    # ---------- Cuentas ----------
    def buscar_cuenta(self, **filtro):
        for cuenta in self._datos['cuentas']:
            if all(cuenta.get(campo) == valor for campo, valor in filtro.items()):
                return cuenta
        return None

    def correos_por_rol(self, rol):
        return sorted(cuenta['correo'] for cuenta in self._datos['cuentas'] if cuenta['rol'] == rol)

    def agregar_cuenta(self, cuenta):
        if self.buscar_cuenta(correo=cuenta['correo']):
            raise ValueError('Ese correo ya tiene una cuenta.')
        with self.transaccion():
            self._datos['cuentas'].append(cuenta)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.cerrar()

    def cerrar(self):
        self._bloqueo.close()


def abrir_repositorio(carpeta):
    carpeta = Path(carpeta)
    carpeta.mkdir(mode=0o700, parents=True, exist_ok=True)
    return RepositorioJSON(carpeta / 'datos.json')
