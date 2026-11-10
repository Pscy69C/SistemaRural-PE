"""El cifrado y las migraciones conservan el acceso sin texto plano."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from cryptography.fernet import Fernet
from sistemarural.acceso import Acceso
from sistemarural.repositorio import RepositorioSQLite


class PruebasCorreos(unittest.TestCase):
    def setUp(self):
        self.repo = RepositorioSQLite(':memory:', Fernet.generate_key())

    def tearDown(self):
        self.repo.cerrar()

    def tabla_antigua(self):
        self.repo._db.execute('''CREATE TABLE cuentas (
            id TEXT PRIMARY KEY, correo TEXT UNIQUE NOT NULL, sal BLOB,
            resumen BLOB, rol TEXT, profesional TEXT REFERENCES personas(id))''')

    def insertar_antigua(self, identificador, correo):
        sal = b'sal-ficticia-para-pruebas'
        self.repo._db.execute('INSERT INTO cuentas VALUES (?,?,?,?,?,?)',
            (identificador, correo, sal, Acceso.resumen('Prueba12345', sal), 'administrador', None))

    def test_correo_cifrado_y_normalizacion(self):
        acceso = Acceso(self.repo)
        acceso.crear_maestra('Admin@Example.test', 'Prueba12345')
        fila = self.repo._db.execute('SELECT * FROM cuentas').fetchone()
        self.assertNotIn(b'admin@example.test', fila['correo'])
        self.assertEqual(self.repo.descifrar_correo(fila['correo']), 'admin@example.test')
        token = acceso.iniciar(' ADMIN@example.test ', 'Prueba12345')
        self.assertEqual(acceso.usuario(token)['correo'], 'admin@example.test')

    def test_migracion_conserva_identidad_y_clave(self):
        self.tabla_antigua()
        self.insertar_antigua('cuenta-antigua', 'admin@example.test')
        anterior = dict(self.repo._db.execute('SELECT * FROM cuentas').fetchone())
        for _ in range(2):
            acceso = Acceso(self.repo)
            acceso.iniciar('admin@example.test', 'Prueba12345')
            nueva = self.repo._db.execute('SELECT * FROM cuentas').fetchone()
            self.assertEqual(nueva['id'], anterior['id'])
            self.assertEqual(nueva['sal'], anterior['sal'])
            self.assertEqual(nueva['resumen'], anterior['resumen'])
            self.assertEqual(acceso.correo_maestro(), 'admin@example.test')

    def test_migracion_repetidos_revierte(self):
        self.tabla_antigua()
        self.insertar_antigua('uno', 'Admin@example.test')
        self.insertar_antigua('dos', 'admin@example.test')
        with self.assertRaisesRegex(ValueError, 'repetidos'):
            Acceso(self.repo)
        filas = self.repo._db.execute('SELECT * FROM cuentas').fetchall()
        self.assertEqual(len(filas), 2)
        self.assertIsInstance(filas[0]['correo'], str)
        self.assertIsNone(self.repo._db.execute("SELECT 1 FROM sqlite_master WHERE name='cuentas_nuevas'").fetchone())

    def test_archivo_migrado_sin_correo_anterior(self):
        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / 'prueba.sqlite'
            repo = RepositorioSQLite(archivo, Fernet.generate_key())
            repo._db.execute('''CREATE TABLE cuentas (
                id TEXT PRIMARY KEY, correo TEXT UNIQUE, sal BLOB,
                resumen BLOB, rol TEXT, profesional TEXT)''')
            sal = b'sal-demo'
            repo._db.execute('INSERT INTO cuentas VALUES (?,?,?,?,?,?)', ('id', 'demo@example.test', sal,
                Acceso.resumen('Prueba12345', sal), 'administrador', None))
            Acceso(repo)
            repo.cerrar()
            self.assertNotIn(b'demo@example.test', archivo.read_bytes())
