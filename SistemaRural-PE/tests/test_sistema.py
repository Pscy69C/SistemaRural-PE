"""Pruebas de comportamiento con almacenamiento temporal y datos inventados."""
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from cryptography.fernet import Fernet
from sistemarural.modelos import Paciente, PersonaFactory
from sistemarural.repositorio import RepositorioSQLite, abrir_repositorio
from sistemarural.servicios import SistemaSalud, LIMA


class PruebasSistema(unittest.TestCase):
    def setUp(self):
        self.repo = RepositorioSQLite(':memory:', Fernet.generate_key())
        self.sistema = SistemaSalud(self.repo)
        self.p = self.sistema.registrar('paciente', 'Paciente Inventado', '00000001')
        self.m = self.sistema.registrar('profesional', 'Profesional Inventado', '00000002')
        self.fecha = (datetime.now(LIMA) + timedelta(days=2)).replace(hour=10, minute=0, second=0, microsecond=0)

    def tearDown(self):
        self.repo.cerrar()

    def agendar(self, desplazamiento=0, paciente=None, profesional=None):
        fecha = (self.fecha + timedelta(minutes=desplazamiento)).strftime('%Y-%m-%d %H:%M')
        return self.sistema.agendar(paciente or self.p.id, profesional or self.m.id, fecha)

    def test_factory_y_encapsulamiento(self):
        self.assertIsInstance(self.p, Paciente)
        with self.assertRaises(ValueError):
            self.p.nombre = ''
        with self.assertRaises(AttributeError):
            self.p.id = 'otra-identidad'
        with self.assertRaises(ValueError):
            PersonaFactory.crear('otro', 'id', 'Nombre', '00000003')
        with self.assertRaises(ValueError):
            self.sistema.registrar('paciente', 'Nombre', 'abc')

    def test_documento_duplicado(self):
        with self.assertRaises(ValueError):
            self.sistema.registrar('paciente', 'Otra persona', '00000001')

    def test_cifrado_y_recuperacion(self):
        fila = self.repo._db.execute('SELECT datos FROM personas WHERE id=?', (self.p.id,)).fetchone()
        self.assertNotIn(b'Paciente Inventado', fila['datos'])
        self.assertNotIn(b'00000001', fila['datos'])
        self.assertEqual(self.sistema.personas('paciente')[0], self.p)
        self.assertNotIn(self.p.nombre, repr(self.p))

    def test_solapamiento_y_borde(self):
        self.agendar()
        with self.assertRaises(ValueError):
            self.agendar(15)
        self.agendar(30)
        self.assertEqual(len(self.sistema.citas()), 2)

    def test_choque_por_paciente_o_profesional(self):
        p2 = self.sistema.registrar('paciente', 'Paciente Dos', '00000003')
        m2 = self.sistema.registrar('profesional', 'Profesional Dos', '00000004')
        self.agendar()
        with self.assertRaises(ValueError):
            self.agendar(15, paciente=p2.id)
        with self.assertRaises(ValueError):
            self.agendar(15, profesional=m2.id)
        self.agendar(15, paciente=p2.id, profesional=m2.id)

    def test_cancelacion_y_transiciones(self):
        cita = self.agendar()
        self.sistema.cambiar_estado(cita.id, 'cancelada')
        self.agendar()
        with self.assertRaises(ValueError):
            self.sistema.cambiar_estado(cita.id, 'atendida')

    def test_reportes(self):
        cita = self.agendar()
        self.sistema.cambiar_estado(cita.id, 'atendida')
        self.agendar(30)
        self.assertEqual(self.sistema.reporte(), {'pendiente': 1, 'atendida': 1, 'cancelada': 0})
        self.assertNotIn(self.p.nombre, str(self.sistema.reporte()))

    def test_validacion_y_recuperacion_tras_error(self):
        with self.assertRaises(ValueError):
            self.sistema.agendar(self.p.id, self.m.id, 'ayer')
        with self.assertRaises(ValueError):
            self.sistema.agendar(self.p.id, self.m.id, '2020-01-01 10:00')
        with self.assertRaises(ValueError):
            self.agendar(paciente='inexistente')
        self.agendar()

    def test_persistencia_y_clave_perdida(self):
        with tempfile.TemporaryDirectory() as carpeta:
            repo = abrir_repositorio(carpeta)
            SistemaSalud(repo).registrar('paciente', 'Nombre Inventado', '00000009')
            repo.cerrar()
            repo = abrir_repositorio(carpeta)
            self.assertEqual(len(repo.personas('paciente')), 1)
            repo.cerrar()
            (Path(carpeta) / 'local.key').unlink()
            with self.assertRaises(ValueError):
                abrir_repositorio(carpeta)


if __name__ == '__main__':
    unittest.main()
