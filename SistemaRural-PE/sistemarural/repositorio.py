"""Repository: persistencia y cifrado separados de las reglas de negocio."""
import hashlib
import hmac
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken
from .modelos import PersonaFactory


class RepositorioSQLite:
    def __init__(self, ruta, clave):
        self._cifrado = Fernet(clave)
        self._indice = hashlib.sha256(b'indice-documento' + clave).digest()
        self._db = sqlite3.connect(str(ruta), isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.execute('PRAGMA foreign_keys=ON')
        self._db.executescript('''
        CREATE TABLE IF NOT EXISTS personas (
          id TEXT PRIMARY KEY, tipo TEXT NOT NULL,
          huella TEXT NOT NULL UNIQUE, datos BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS citas (
          id TEXT PRIMARY KEY,
          paciente TEXT NOT NULL REFERENCES personas(id),
          profesional TEXT NOT NULL REFERENCES personas(id),
          inicio TEXT NOT NULL, fin TEXT NOT NULL,
          estado TEXT NOT NULL CHECK(estado IN ('pendiente','atendida','cancelada')),
          CHECK(inicio < fin));
        ''')
        self.migrar_documentos()

    @contextmanager
    def transaccion(self):
        self._db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self._db.execute('COMMIT')
        except Exception:
            self._db.execute('ROLLBACK')
            raise

    def cifrar_correo(self, correo):
        return self._cifrado.encrypt(correo.encode())

    def descifrar_correo(self, dato):
        try:
            return self._cifrado.decrypt(dato).decode()
        except InvalidToken:
            raise ValueError('No se pueden leer las cuentas: clave incorrecta o datos alterados.') from None

    def huella_correo(self, correo):
        # Separación de dominios: el índice de correo no reutiliza el de documentos.
        clave = hmac.new(self._indice, b'indice-correo-v1', hashlib.sha256).digest()
        return hmac.new(clave, correo.strip().lower().encode(), hashlib.sha256).hexdigest()

    def guardar_persona(self, tipo, persona):
        huella = self.huella(persona)
        datos = self.cifrar_persona(tipo, persona)
        try:
            self._db.execute('INSERT INTO personas VALUES (?,?,?,?)', (persona.id, tipo, huella, datos))
        except sqlite3.IntegrityError:
            raise ValueError('Ya existe una persona con ese tipo y número de documento.') from None

    def cifrar_persona(self, tipo, persona):
        contenido = {'nombre': persona.nombre, 'documento': persona.documento, 'tipo_documento': persona.tipo_documento}
        if tipo == 'profesional':
            contenido['profesion'] = persona.profesion
        return self._cifrado.encrypt(json.dumps(contenido).encode())

    def huella(self, persona):
        documento = f'{persona.tipo_documento}:{persona.documento}'
        return hmac.new(self._indice, documento.encode(), hashlib.sha256).hexdigest()

    def migrar_documentos(self):
        """Los registros anteriores se interpretan como DNI, conservando sus IDs."""
        if self._db.execute('PRAGMA user_version').fetchone()[0] >= 1:
            return
        personas = self.personas('paciente') + self.personas('profesional')
        from uuid import uuid4
        with self.transaccion():
            for persona in personas:
                self._db.execute('UPDATE personas SET huella=? WHERE id=?', (str(uuid4()), persona.id))
            for persona in personas:
                self._db.execute('UPDATE personas SET huella=? WHERE id=?', (self.huella(persona), persona.id))
            self._db.execute('PRAGMA user_version=1')

    def editar_persona(self, tipo, persona):
        try:
            cambio = self._db.execute('UPDATE personas SET huella=?, datos=? WHERE id=? AND tipo=?',
                (self.huella(persona), self.cifrar_persona(tipo, persona), persona.id, tipo))
        except sqlite3.IntegrityError:
            raise ValueError('Ya existe una persona con ese tipo y número de documento.') from None
        if cambio.rowcount == 0:
            raise ValueError('El registro ya no existe.')

    def eliminar_persona(self, tipo, identificador):
        with self.transaccion():
            persona = self._db.execute('SELECT 1 FROM personas WHERE id=? AND tipo=?', (identificador, tipo)).fetchone()
            if not persona:
                raise ValueError('El registro ya no existe.')
            if self._db.execute('SELECT 1 FROM citas WHERE paciente=? OR profesional=?', (identificador, identificador)).fetchone():
                raise ValueError('No se puede eliminar: tiene citas vinculadas. Puedes editar sus datos y conservar el historial.')
            if self._db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cuentas'").fetchone():
                self._db.execute('DELETE FROM cuentas WHERE profesional=?', (identificador,))
            self._db.execute('DELETE FROM personas WHERE id=? AND tipo=?', (identificador, tipo))

    def personas(self, tipo):
        resultado = []
        for fila in self._db.execute('SELECT * FROM personas WHERE tipo=? ORDER BY rowid', (tipo,)):
            try:
                datos = json.loads(self._cifrado.decrypt(fila['datos']))
            except InvalidToken:
                raise ValueError('No se pueden leer los datos: clave incorrecta o archivo alterado.') from None
            resultado.append(PersonaFactory.crear(tipo, fila['id'], **datos))
        return resultado

    def filas_citas(self):
        return [dict(f) for f in self._db.execute('SELECT * FROM citas ORDER BY inicio')]

    def insertar_cita(self, cita):
        self._db.execute('INSERT INTO citas VALUES (?,?,?,?,?,?)', (
            cita.id, cita.paciente_id, cita.profesional_id,
            cita.inicio.isoformat(), cita.fin.isoformat(), cita.estado.value))

    def cambiar_estado(self, identificador, estado):
        self._db.execute('UPDATE citas SET estado=? WHERE id=?', (estado.value, identificador))

    def cerrar(self):
        self._db.close()


def abrir_repositorio(carpeta):
    """No sustituye una clave perdida: evita inutilizar una base existente."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True, mode=0o700)
    clave = carpeta / 'local.key'
    base = carpeta / 'sistema.sqlite'
    if not clave.exists():
        if base.exists():
            raise ValueError('Falta local.key. Restaura la clave original desde tu respaldo.')
        import os
        descriptor = os.open(clave, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, 'wb') as archivo:
            archivo.write(Fernet.generate_key())
    repositorio = RepositorioSQLite(base, clave.read_bytes())
    base.chmod(0o600)
    return repositorio
