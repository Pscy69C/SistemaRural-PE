"""Edición, eliminación, CE y compatibilidad con datos anteriores."""
import hashlib
import hmac
import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from cryptography.fernet import Fernet
from sistemarural.acceso import Acceso, SistemaConSesion
from sistemarural.repositorio import RepositorioSQLite
from sistemarural.servicios import SistemaSalud, LIMA


class PruebasEdicion(unittest.TestCase):
    def setUp(self):
        self.repo = RepositorioSQLite(':memory:', Fernet.generate_key())
        self.sistema = SistemaSalud(self.repo)
        self.acceso = Acceso(self.repo)
        self.acceso.crear_maestra('admin@example.test', 'Prueba12345')
        self.token = self.acceso.iniciar('admin@example.test', 'Prueba12345')
        self.admin = SistemaConSesion(self.sistema, self.acceso, self.token)

    def tearDown(self):
        self.repo.cerrar()

    def profesional(self):
        return self.acceso.registrar_profesional(self.token, self.sistema, 'Profesional Demo', '00000002',
            'doctor@example.test', 'Prueba12345', 'Enfermería')

    def test_ce_y_edicion(self):
        p = self.admin.registrar('paciente', 'Paciente Demo', 'ab1234567', tipo_documento='CE')
        self.assertEqual(p.documento, 'AB1234567')
        cambio = self.admin.editar('paciente', p.id, 'Paciente Editado', '00000001', tipo_documento='DNI')
        self.assertEqual(cambio.id, p.id)
        self.assertEqual(self.sistema.personas('paciente')[0].tipo_documento, 'DNI')
        for numero in ('123', 'AB!234567', 'A' * 13):
            with self.assertRaises(ValueError):
                self.admin.registrar('paciente', 'Inválido', numero, tipo_documento='CE')

    def test_duplicado_no_modifica(self):
        p = self.admin.registrar('paciente', 'Uno', '00000001')
        otro = self.admin.registrar('paciente', 'Dos', '00000003')
        with self.assertRaises(ValueError):
            self.admin.editar('paciente', otro.id, 'Cambiado', p.documento)
        self.assertEqual(self.sistema.personas('paciente')[1].nombre, 'Dos')
        self.admin.eliminar('paciente', otro.id)
        self.assertEqual(len(self.admin.personas('paciente')), 1)

    def test_eliminar_profesional_revoca_sesion(self):
        profesional = self.profesional()
        token = self.acceso.iniciar('doctor@example.test', 'Prueba12345')
        self.admin.eliminar('profesional', profesional.id)
        with self.assertRaises(ValueError):
            self.acceso.usuario(token)
        with self.assertRaises(ValueError):
            self.acceso.iniciar('doctor@example.test', 'Prueba12345')
        self.assertEqual(self.admin.personas('profesional'), [])

    def test_permisos_y_editar_profesion(self):
        profesional = self.profesional()
        token = self.acceso.iniciar('doctor@example.test', 'Prueba12345')
        limitado = SistemaConSesion(self.sistema, self.acceso, token)
        with self.assertRaises(ValueError):
            limitado.editar('profesional', profesional.id, 'Nombre', profesional.documento, 'Medicina')
        with self.assertRaises(ValueError):
            limitado.eliminar('profesional', profesional.id)
        self.admin.editar('profesional', profesional.id, 'Editado', 'AB1234567', 'Medicina', 'CE')
        self.assertEqual(self.admin.personas('profesional')[0].profesion, 'Medicina')
        self.assertEqual(self.acceso.usuario(token)['profesional'], profesional.id)

    def test_conserva_historial_y_cuenta(self):
        paciente = self.admin.registrar('paciente', 'Paciente', '00000001')
        profesional = self.profesional()
        fecha = (datetime.now(LIMA) + timedelta(days=2)).strftime('%Y-%m-%d %H:%M')
        cita = self.admin.agendar(paciente.id, profesional.id, fecha)
        self.admin.cambiar_estado(cita.id, 'cancelada')
        for tipo, persona in [('paciente', paciente), ('profesional', profesional)]:
            with self.assertRaisesRegex(ValueError, 'citas vinculadas'):
                self.admin.eliminar(tipo, persona.id)
        self.acceso.iniciar('doctor@example.test', 'Prueba12345')
        self.admin.editar('paciente', paciente.id, 'Nombre nuevo', '00000009')
        self.assertEqual(self.admin.citas()[0]['paciente'], paciente.id)

    def test_migracion_antigua_idempotente(self):
        clave = Fernet.generate_key()
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / 'prueba.sqlite'
            repo = RepositorioSQLite(ruta, clave)
            persona = SistemaSalud(repo).registrar('paciente', 'Antiguo', '00000008')
            datos = repo._cifrado.encrypt(json.dumps({'nombre': persona.nombre, 'documento': persona.documento}).encode())
            huella_vieja = hmac.new(repo._indice, persona.documento.encode(), hashlib.sha256).hexdigest()
            repo._db.execute('UPDATE personas SET datos=?, huella=?', (datos, huella_vieja))
            repo._db.execute('PRAGMA user_version=0')
            repo.cerrar()
            for _ in range(2):
                repo = RepositorioSQLite(ruta, clave)
                self.assertEqual(repo.personas('paciente')[0].tipo_documento, 'DNI')
                with self.assertRaises(ValueError):
                    SistemaSalud(repo).registrar('paciente', 'Duplicado', '00000008')
                repo.cerrar()
