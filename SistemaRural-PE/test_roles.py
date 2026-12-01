"""Permisos de recepción y atención: solo datos inventados y archivos temporales."""
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from sistemarural.acceso import Acceso, SistemaConSesion
from sistemarural.repositorio import RepositorioJSON
from sistemarural.servicios import SistemaSalud, LIMA


class PruebasRoles(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.ruta = Path(self.temporal.name) / 'datos.json'
        self.repo = RepositorioJSON(self.ruta)
        self.sistema = SistemaSalud(self.repo)
        self.acceso = Acceso(self.repo)
        self.acceso.crear_maestra('admin@example.test', 'ClavePrueba123')
        self.admin = self.acceso.iniciar('admin@example.test', 'ClavePrueba123')
        self.acceso.registrar_secretaria(self.admin, 'secretaria@example.test', 'ClavePrueba123')
        self.token_secretaria = self.acceso.iniciar('secretaria@example.test', 'ClavePrueba123')
        self.secretaria = SistemaConSesion(self.sistema, self.acceso, self.token_secretaria)
        self.doctores, self.citas, self.pacientes = [], [], []
        fecha = (datetime.now(LIMA) + timedelta(days=2)).strftime('%Y-%m-%d %H:%M')
        for i in (1, 2):
            persona = self.acceso.registrar_profesional(self.admin, self.sistema, f'Doctor {i}',
                f'{i:08}', f'doctor{i}@example.test', 'ClavePrueba123', 'Medicina')
            token = self.acceso.iniciar(f'doctor{i}@example.test', 'ClavePrueba123')
            self.doctores.append((persona, SistemaConSesion(self.sistema, self.acceso, token), token))
            paciente = self.secretaria.registrar('paciente', f'Paciente {i}', f'{i+10:08}')
            self.pacientes.append(paciente)
            self.citas.append(self.secretaria.agendar(paciente.id, persona.id, fecha))

    def tearDown(self):
        self.repo.cerrar()
        self.temporal.cleanup()

    def test_secretaria_gestiona_sin_administrar(self):
        p = self.secretaria.registrar('paciente', 'Nuevo', '00000033')
        self.secretaria.editar('paciente', p.id, 'Corregido', '00000033')
        self.secretaria.eliminar('paciente', p.id)
        for accion in (
            lambda: self.acceso.registrar_secretaria(self.token_secretaria, 'otro@example.test', 'ClavePrueba123'),
            lambda: self.secretaria.editar('profesional', self.doctores[0][0].id, 'Cambio', '00000001', 'Medicina'),
            lambda: self.secretaria.eliminar('profesional', self.doctores[0][0].id),
            lambda: self.secretaria.cambiar_estado(self.citas[0].id, 'atendida'),
        ):
            with self.assertRaises(ValueError): accion()
        self.secretaria.cambiar_estado(self.citas[0].id, 'cancelada')
        self.assertEqual(self.secretaria.reporte()['cancelada'], 1)

    def test_doctor_ve_solo_sus_citas_y_pacientes(self):
        doctor = self.doctores[0][1]
        self.assertEqual([c['id'] for c in doctor.citas()], [self.citas[0].id])
        self.assertEqual([p.id for p in doctor.personas('paciente')], [self.pacientes[0].id])
        self.assertEqual([p.id for p in doctor.personas('profesional')], [self.doctores[0][0].id])
        self.assertEqual(doctor.reporte()['pendiente'], 1)

    def test_doctor_solo_registra_atencion_propia(self):
        doctor = self.doctores[0][1]
        for accion in (
            lambda: doctor.cambiar_estado(self.citas[1].id, 'atendida'),
            lambda: doctor.cambiar_estado(self.citas[0].id, 'cancelada'),
            lambda: doctor.registrar('paciente', 'Otro', '00000099'),
            lambda: doctor.editar('paciente', self.pacientes[0].id, 'Cambio', '00000011'),
            lambda: doctor.eliminar('paciente', self.pacientes[0].id),
            lambda: doctor.agendar('paciente', 'doctor', '2099-01-01 10:00'),
        ):
            with self.assertRaises(ValueError): accion()
        doctor.cambiar_estado(self.citas[0].id, 'atendida')
        self.assertEqual(doctor.citas()[0]['estado'], 'atendida')
        with self.assertRaises(ValueError): doctor.cambiar_estado(self.citas[0].id, 'atendida')

    def test_roles_persisten_y_cerrar_revoca(self):
        self.repo.cerrar()
        with RepositorioJSON(self.ruta) as repo:
            acceso = Acceso(repo)
            token = acceso.iniciar('secretaria@example.test', 'ClavePrueba123')
            self.assertEqual(acceso.usuario(token)['rol'], 'secretaria')
            token = acceso.iniciar('doctor1@example.test', 'ClavePrueba123')
            self.assertEqual(acceso.usuario(token)['profesional'], self.doctores[0][0].id)
        self.acceso.cerrar(self.doctores[0][2])
        with self.assertRaises(ValueError): self.doctores[0][1].citas()

    def test_permiso_se_revisa_en_cada_operacion(self):
        cuenta = self.repo.buscar_cuenta(correo='secretaria@example.test')
        cuenta.update(rol='profesional', profesional=self.doctores[0][0].id)
        with self.assertRaises(ValueError): self.secretaria.registrar('paciente', 'Otro', '00000099')
        cuenta['rol'] = 'desconocido'
        with self.assertRaises(ValueError): self.secretaria.citas()

    def test_restablecer_clave_conserva_citas_y_revoca_sesion(self):
        correo = 'doctor1@example.test'
        with self.assertRaises(ValueError):
            self.acceso.restablecer_clave(self.token_secretaria, correo, 'NuevaClave123')
        for _ in range(4):
            with self.assertRaisesRegex(ValueError, 'incorrectos'):
                self.acceso.iniciar(correo, 'incorrecta')
        with self.assertRaisesRegex(ValueError, 'bloqueado'):
            self.acceso.iniciar(correo, 'incorrecta')
        self.acceso.restablecer_clave(self.admin, correo, 'NuevaClave123')
        with self.assertRaises(ValueError):
            self.doctores[0][1].citas()
        with self.assertRaisesRegex(ValueError, 'incorrectos'):
            self.acceso.iniciar(correo, 'ClavePrueba123')
        token = self.acceso.iniciar(correo, 'NuevaClave123')
        self.assertEqual(SistemaConSesion(self.sistema, self.acceso, token).citas()[0]['id'], self.citas[0].id)

    def test_recuperar_maestra_conserva_registros(self):
        self.acceso.recuperar_maestra_local('NuevaClave123')
        with self.assertRaises(ValueError):
            self.acceso.usuario(self.admin)
        token = self.acceso.iniciar('admin@example.test', 'NuevaClave123')
        self.assertEqual(len(SistemaConSesion(self.sistema, self.acceso, token).citas()), 2)

    def test_reprogramar_conserva_la_cita_y_rechaza_cruces(self):
        cita = self.citas[0]
        fecha = (cita.inicio + timedelta(hours=2)).strftime('%Y-%m-%d %H:%M')
        with self.assertRaises(ValueError):
            self.doctores[0][1].reprogramar(cita.id, fecha, 45)
        self.secretaria.reprogramar(cita.id, fecha, 45)
        actual = self.doctores[0][1].citas()[0]
        self.assertEqual(actual['id'], cita.id)
        self.assertEqual(datetime.fromisoformat(actual['inicio']).strftime('%Y-%m-%d %H:%M'), fecha)
        original = cita.inicio.strftime('%Y-%m-%d %H:%M')
        self.secretaria.agendar(self.pacientes[0].id, self.doctores[0][0].id, original)
        with self.assertRaisesRegex(ValueError, 'horario'):
            self.secretaria.reprogramar(cita.id, original, 30)
        self.assertIn(actual, self.doctores[0][1].citas())
        self.secretaria.cambiar_estado(cita.id, 'cancelada')
        with self.assertRaisesRegex(ValueError, 'pendiente'):
            self.secretaria.reprogramar(cita.id, fecha, 45)

    def test_archivo_bloqueado_respaldo_y_rollback_de_escritura(self):
        with self.assertRaisesRegex(ValueError, 'datos ya están abiertos'):
            RepositorioJSON(self.ruta)
        original = self.ruta.read_bytes()
        with patch.object(self.repo, '_guardar', side_effect=OSError('Sin espacio')):
            with self.assertRaises(OSError):
                self.secretaria.registrar('paciente', 'Nuevo', '00000033')
        self.assertEqual(len(self.secretaria.personas('paciente')), 2)
        self.assertEqual(self.ruta.read_bytes(), original)
        self.secretaria.registrar('paciente', 'Nuevo', '00000033')
        self.assertEqual(self.ruta.with_name('datos.anterior.json').read_bytes(), original)
        self.repo.cerrar()
        self.ruta.write_text('{', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'datos.anterior.json'):
            RepositorioJSON(self.ruta)
        self.assertEqual(self.ruta.with_name('datos.anterior.json').read_bytes(), original)

    def test_desactivar_profesional_conserva_citas_y_bloquea_acceso(self):
        persona, doctor, _ = self.doctores[0]
        cita = self.citas[0]
        admin = SistemaConSesion(self.sistema, self.acceso, self.admin)
        with self.assertRaises(ValueError):
            self.secretaria.cambiar_actividad_profesional(persona.id, False)
        with self.assertRaisesRegex(ValueError, 'pendientes'):
            admin.cambiar_actividad_profesional(persona.id, False)
        doctor.cambiar_estado(cita.id, 'atendida')
        admin.cambiar_actividad_profesional(persona.id, False)
        self.assertFalse(admin.profesional_activo(persona.id))
        self.assertIn(persona, admin.personas('profesional'))
        self.assertTrue(any(c['id'] == cita.id and c['estado'] == 'atendida' for c in admin.citas()))
        with self.assertRaisesRegex(ValueError, 'activo'):
            self.secretaria.agendar(self.pacientes[0].id, persona.id,
                (cita.inicio + timedelta(hours=2)).strftime('%Y-%m-%d %H:%M'))
        with self.assertRaisesRegex(ValueError, 'desactivada'):
            self.acceso.iniciar('doctor1@example.test', 'ClavePrueba123')
        admin.editar('profesional', persona.id, 'Nombre corregido', persona.documento, 'Medicina')
        self.assertFalse(admin.profesional_activo(persona.id))
        self.repo.cerrar()
        self.repo = RepositorioJSON(self.ruta)
        self.assertFalse(self.repo.profesional_activo(persona.id))
        self.repo.cerrar()
        with RepositorioJSON(self.ruta) as repo:
            acceso = Acceso(repo)
            token = acceso.iniciar('admin@example.test', 'ClavePrueba123')
            admin = SistemaConSesion(SistemaSalud(repo), acceso, token)
            admin.cambiar_actividad_profesional(persona.id, True)
            self.assertTrue(acceso.iniciar('doctor1@example.test', 'ClavePrueba123'))
        with self.assertRaises(ValueError):
            doctor.citas()


if __name__ == '__main__':
    unittest.main()
