"""Reglas de aplicación; la interfaz depende del contrato del repositorio."""
from datetime import datetime, timedelta
from typing import Protocol
from uuid import uuid4
from zoneinfo import ZoneInfo
from .modelos import Cita, Estado, PersonaFactory

LIMA = ZoneInfo('America/Lima')


class Repositorio(Protocol):
    def guardar_persona(self, tipo, persona): ...
    def editar_persona(self, tipo, persona): ...
    def eliminar_persona(self, tipo, identificador): ...
    def personas(self, tipo): ...
    def filas_citas(self): ...
    def insertar_cita(self, cita): ...
    def cambiar_estado(self, identificador, estado): ...
    def transaccion(self): ...


class SistemaSalud:
    def __init__(self, repositorio: Repositorio):
        self._repo = repositorio

    def registrar(self, tipo, nombre, documento, profesion="", tipo_documento="DNI"):
        persona = PersonaFactory.crear(tipo, str(uuid4()), nombre, documento, profesion, tipo_documento)
        self._repo.guardar_persona(tipo, persona)
        return persona

    def editar(self, tipo, identificador, nombre, documento, profesion="", tipo_documento="DNI"):
        persona = PersonaFactory.crear(tipo, identificador, nombre, documento, profesion, tipo_documento)
        self._repo.editar_persona(tipo, persona)
        return persona

    def eliminar(self, tipo, identificador):
        if tipo not in ('paciente', 'profesional'):
            raise ValueError('Tipo de persona desconocido.')
        self._repo.eliminar_persona(tipo, identificador)

    def personas(self, tipo):
        return self._repo.personas(tipo)

    def citas(self):
        return self._repo.filas_citas()

    def agendar(self, paciente, profesional, fecha, minutos=30):
        try:
            inicio = datetime.strptime(fecha, '%Y-%m-%d %H:%M').replace(tzinfo=LIMA)
        except ValueError:
            raise ValueError('Usa el formato AAAA-MM-DD HH:MM para la fecha.') from None
        if inicio <= datetime.now(LIMA):
            raise ValueError('La cita debe ser futura (hora de Lima).')
        if not isinstance(minutos, int) or isinstance(minutos, bool) or not 5 <= minutos <= 120:
            raise ValueError('La duración debe ser de 5 a 120 minutos.')
        fin = inicio + timedelta(minutes=minutos)
        with self._repo.transaccion():
            if paciente not in {p.id for p in self.personas('paciente')}:
                raise ValueError('Selecciona un paciente registrado.')
            if profesional not in {p.id for p in self.personas('profesional')}:
                raise ValueError('Selecciona un profesional registrado.')
            for c in self.citas():
                if c['estado'] == Estado.CANCELADA.value:
                    continue  # Una cita cancelada deja libre el horario.
                mismo_paciente = c['paciente'] == paciente
                mismo_profesional = c['profesional'] == profesional
                inicio_existente = datetime.fromisoformat(c['inicio'])
                fin_existente = datetime.fromisoformat(c['fin'])
                horarios_cruzados = inicio < fin_existente and fin > inicio_existente
                if horarios_cruzados and (mismo_paciente or mismo_profesional):
                    raise ValueError('El paciente o profesional ya tiene una cita en ese horario.')
            cita = Cita(str(uuid4()), paciente, profesional, inicio, fin)
            self._repo.insertar_cita(cita)
        return cita

    def cambiar_estado(self, identificador, nuevo):
        try:
            nuevo = Estado(nuevo)
        except ValueError:
            raise ValueError('Estado desconocido.') from None
        with self._repo.transaccion():
            actual = None
            for cita in self.citas():
                if cita['id'] == identificador:
                    actual = cita
                    break
            if actual is None:
                raise ValueError('La cita no existe.')
            if actual['estado'] != Estado.PENDIENTE.value or nuevo == Estado.PENDIENTE:
                raise ValueError('Solo se permite pasar de pendiente a atendida o cancelada.')
            self._repo.cambiar_estado(identificador, nuevo)

    def reporte(self):
        return resumir_citas(self.citas())


def resumir_citas(citas):
    """Cuenta las citas de cada estado sin modificar los datos recibidos."""
    # map obtiene únicamente los estados de las citas.
    estados = list(map(lambda cita: cita['estado'], citas))
    reporte = {}
    for estado in Estado:
        # filter conserva los estados iguales al que estamos contando.
        coincidencias = filter(lambda valor: valor == estado.value, estados)
        reporte[estado.value] = len(list(coincidencias))
    return reporte
