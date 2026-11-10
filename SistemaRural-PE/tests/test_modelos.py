"""Los setters rechazan cambios que dejarían entidades inválidas."""
import unittest
from sistemarural.modelos import Paciente, Profesional


class PruebasPropiedades(unittest.TestCase):
    def test_nombre_validado_e_identidad_estable(self):
        paciente = Paciente('id-1', 'Paciente Demo', '00000001')
        paciente.nombre = '  Nombre corregido  '
        self.assertEqual(paciente.nombre, 'Nombre corregido')
        with self.assertRaises(ValueError):
            paciente.nombre = ' '
        self.assertEqual(paciente.nombre, 'Nombre corregido')
        with self.assertRaises(AttributeError):
            paciente.id = 'otro'
        self.assertFalse(hasattr(paciente, '__dict__'))

    def test_documento_atomico(self):
        paciente = Paciente('id-1', 'Paciente Demo', '00000001')
        with self.assertRaises(ValueError):
            paciente.actualizar_documento('CE', '!')
        self.assertEqual((paciente.tipo_documento, paciente.documento), ('DNI', '00000001'))
        paciente.actualizar_documento('ce', 'ab1234567')
        self.assertEqual((paciente.tipo_documento, paciente.documento), ('CE', 'AB1234567'))
        paciente.documento = 'CD1234567'
        self.assertEqual(paciente.documento, 'CD1234567')

    def test_profesion_privada_y_repr(self):
        profesional = Profesional('id-2', 'Profesional Demo', '00000002', 'Enfermería')
        profesional.profesion = ' Medicina '
        self.assertEqual(profesional.profesion, 'Medicina')
        with self.assertRaises(ValueError):
            profesional.profesion = 'X' * 61
        self.assertEqual(profesional.profesion, 'Medicina')
        self.assertFalse(hasattr(profesional, '__dict__'))
        self.assertNotIn(profesional.documento, repr(profesional))
        self.assertNotIn(profesional.nombre, repr(profesional))
