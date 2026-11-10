import unittest
from cryptography.fernet import Fernet
from sistemarural.acceso import Acceso, SistemaConSesion
from sistemarural.repositorio import RepositorioSQLite
from sistemarural.servicios import SistemaSalud


class PruebasAcceso(unittest.TestCase):
    def setUp(self):
        self.repo = RepositorioSQLite(':memory:', Fernet.generate_key())
        self.sistema = SistemaSalud(self.repo)
        self.acceso = Acceso(self.repo)
        self.acceso.crear_maestra('admin@example.test', 'Prueba12345')
        self.token = self.acceso.iniciar('admin@example.test', 'Prueba12345')

    def tearDown(self):
        self.repo.cerrar()

    def test_login_y_hash(self):
        with self.assertRaises(ValueError):
            self.acceso.iniciar('admin@example.test', 'incorrecta')
        fila = self.repo._db.execute('SELECT * FROM cuentas').fetchone()
        self.assertNotEqual(fila['resumen'], b'Prueba12345')
        self.assertEqual(self.acceso.usuario(self.token)['rol'], 'administrador')
        with self.assertRaises(ValueError):
            self.acceso.crear_maestra('otra@example.test', 'Prueba12345')

    def test_profesional_y_permisos(self):
        persona = self.acceso.registrar_profesional(self.token, self.sistema, 'Profesional Demo', '00000008', 'doctor@example.test', 'Prueba56789', profesion='Enfermería')
        token = self.acceso.iniciar('doctor@example.test', 'Prueba56789')
        self.assertEqual(self.acceso.usuario(token)['profesional'], persona.id)
        with self.assertRaises(ValueError):
            self.acceso.registrar_profesional(token, self.sistema, 'Otro', '00000009', 'otro@example.test', 'Prueba56789', profesion='Enfermería')
        protegida = SistemaConSesion(self.sistema, self.acceso, token)
        with self.assertRaises(ValueError):
            protegida.registrar('profesional', 'Otro', '00000009')
        protegida.registrar('paciente', 'Paciente Demo', '00000007')
        self.acceso.cerrar(token)
        with self.assertRaises(ValueError):
            protegida.personas('paciente')

    def test_registro_atomico(self):
        with self.assertRaises(ValueError):
            self.acceso.registrar_profesional(self.token, self.sistema, 'Profesional Demo', '00000008', 'admin@example.test', 'Prueba56789', profesion='Enfermería')
        self.assertEqual(self.sistema.personas('profesional'), [])

    def test_bloqueo_intentos(self):
        for _ in range(5):
            with self.assertRaises(ValueError):
                self.acceso.iniciar('admin@example.test', 'incorrecta')
        with self.assertRaisesRegex(ValueError, 'Espera'):
            self.acceso.iniciar('admin@example.test', 'Prueba12345')

    def test_profesion_obligatoria_y_persistente(self):
        with self.assertRaisesRegex(ValueError, 'profesión'):
            self.acceso.registrar_profesional(self.token, self.sistema, 'Profesional', '00000006', 'nuevo@example.test', 'Prueba56789', profesion='  ')
        self.acceso.registrar_profesional(self.token, self.sistema, 'Profesional', '00000006', 'nuevo@example.test', 'Prueba56789', profesion='  Medicina  ')
        guardado = self.sistema.personas('profesional')[0]
        self.assertEqual(guardado.profesion, 'Medicina')
        fila = self.repo._db.execute('SELECT datos FROM personas WHERE id=?', (guardado.id,)).fetchone()
        self.assertNotIn(b'Medicina', fila['datos'])

    def test_profesionales_antiguos(self):
        persona = self.sistema.registrar('profesional', 'Registro antiguo', '00000005')
        import json
        datos = self.repo._cifrado.encrypt(json.dumps({'nombre': persona.nombre, 'documento': persona.documento}).encode())
        self.repo._db.execute('UPDATE personas SET datos=? WHERE id=?', (datos, persona.id))
        self.assertEqual(self.sistema.personas('profesional')[0].profesion, '')
