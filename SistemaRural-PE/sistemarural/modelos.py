"""Entidades con atributos privados y validaciones mediante propiedades."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Estado(str, Enum):
    PENDIENTE = 'pendiente'
    ATENDIDA = 'atendida'
    CANCELADA = 'cancelada'


class Persona:
    """Atributos privados con getters y setters que validan cada cambio."""
    __slots__ = ('__id', '__nombre', '__documento', '__tipo_documento')

    def __init__(self, id, nombre, documento, *, tipo_documento="DNI"):
        self.__id = id
        self.nombre = nombre
        self.actualizar_documento(tipo_documento, documento)

    @property
    def id(self):
        """Identidad de solo lectura: editar datos no rompe las citas."""
        return self.__id

    @property
    def nombre(self):
        return self.__nombre

    @nombre.setter
    def nombre(self, valor):
        valor = valor.strip()
        if not 1 <= len(valor) <= 100:
            raise ValueError('El nombre debe tener entre 1 y 100 caracteres.')
        self.__nombre = valor

    @property
    def documento(self):
        return self.__documento

    @documento.setter
    def documento(self, valor):
        self.actualizar_documento(self.tipo_documento, valor)

    @property
    def tipo_documento(self):
        return self.__tipo_documento

    @tipo_documento.setter
    def tipo_documento(self, valor):
        self.actualizar_documento(valor, self.documento)

    def actualizar_documento(self, tipo, numero):
        """Valida ambos valores antes de modificar cualquiera de ellos."""
        tipo, numero = tipo.strip().upper(), numero.strip().upper()
        if tipo == 'DNI':
            if len(numero) != 8 or not numero.isascii() or not numero.isdigit():
                raise ValueError('El DNI debe contener ocho dígitos.')
        elif tipo == 'CE':
            # Regla del prototipo; no constituye verificación oficial del CE.
            if not 9 <= len(numero) <= 12 or not numero.isascii() or not numero.isalnum():
                raise ValueError('Para esta demostración, el CE debe tener de 9 a 12 letras o números.')
        else:
            raise ValueError('Selecciona DNI o CE.')
        self.__tipo_documento, self.__documento = tipo, numero

    def __repr__(self):
        return f'{type(self).__name__}(id={self.id!r})'

    def __eq__(self, otra):
        if type(self) is not type(otra):
            return NotImplemented
        return self.id == otra.id

    def __hash__(self):
        return hash((type(self), self.id))


class Paciente(Persona):
    __slots__ = ()


class Profesional(Persona):
    __slots__ = ('__profesion',)

    def __init__(self, id, nombre, documento, profesion="", *, tipo_documento="DNI"):
        super().__init__(id, nombre, documento, tipo_documento=tipo_documento)
        self.profesion = profesion

    @property
    def profesion(self):
        return self.__profesion

    @profesion.setter
    def profesion(self, valor):
        valor = valor.strip()
        # El vacío permite leer registros creados antes de añadir profesiones.
        if len(valor) > 60:
            raise ValueError('La profesión debe tener como máximo 60 caracteres.')
        self.__profesion = valor


class PersonaFactory:
    """Centraliza la creación de los tipos admitidos (Factory)."""
    @staticmethod
    def crear(tipo, identificador, nombre, documento, profesion="", tipo_documento="DNI"):
        tipos = {'paciente': Paciente, 'profesional': Profesional}
        if tipo not in tipos:
            raise ValueError('Tipo de persona desconocido.')
        if tipo == 'profesional':
            return Profesional(identificador, nombre.strip(), documento.strip().upper(), profesion.strip(), tipo_documento=tipo_documento)
        return Paciente(identificador, nombre.strip(), documento.strip().upper(), tipo_documento=tipo_documento)


@dataclass(frozen=True)
class Cita:
    id: str
    paciente_id: str
    profesional_id: str
    inicio: datetime
    fin: datetime
    estado: Estado = Estado.PENDIENTE
