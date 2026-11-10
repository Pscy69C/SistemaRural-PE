"""Entidades inmutables: sus invariantes se validan al construirlas."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Estado(str, Enum):
    PENDIENTE = 'pendiente'
    ATENDIDA = 'atendida'
    CANCELADA = 'cancelada'


@dataclass(frozen=True)
class Persona:
    id: str
    nombre: str = field(repr=False)
    documento: str = field(repr=False)
    tipo_documento: str = field(default="DNI", kw_only=True)

    def __post_init__(self):
        if not self.nombre.strip() or len(self.nombre) > 100:
            raise ValueError('El nombre debe tener entre 1 y 100 caracteres.')
        if self.tipo_documento == 'DNI':
            if len(self.documento) != 8 or not self.documento.isascii() or not self.documento.isdigit():
                raise ValueError('El DNI debe contener ocho dígitos.')
        elif self.tipo_documento == 'CE':
            if not 9 <= len(self.documento) <= 12 or not self.documento.isascii() or not self.documento.isalnum():
                raise ValueError('Para esta demostración, el CE debe tener de 9 a 12 letras o números.')
        else:
            raise ValueError('Selecciona DNI o CE.')


@dataclass(frozen=True)
class Paciente(Persona):
    pass


@dataclass(frozen=True)
class Profesional(Persona):
    profesion: str = ''  # Los registros antiguos pueden no tener este dato.

    def __post_init__(self):
        super().__post_init__()
        if len(self.profesion) > 60:
            raise ValueError('La profesión debe tener como máximo 60 caracteres.')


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
