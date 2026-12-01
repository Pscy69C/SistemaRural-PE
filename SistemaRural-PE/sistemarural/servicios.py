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
    def profesional_activo(self, identificador): ...
    def cambiar_actividad_profesional(self, identificador, activo): ...
    def personas(self, tipo): ...
    def filas_citas(self): ...
    def insertar_cita(self, cita): ...
    def cambiar_estado(self, identificador, estado): ...
    def actualizar_cita(self, identificador, **cambios): ...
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

    def profesional_activo(self, identificador):
        return self._repo.profesional_activo(identificador)

    def cambiar_actividad_profesional(self, identificador, activo):
        if not activo and any(
            c['profesional'] == identificador and c['estado'] == Estado.PENDIENTE.value
            for c in self.citas()
        ):
            raise ValueError('Este profesional tiene citas pendientes. Atiéndelas o cancélalas antes de desactivarlo.')
        self._repo.cambiar_actividad_profesional(identificador, activo)

    def citas(self):
        return self._repo.filas_citas()

    def agendar(self, paciente, profesional, fecha, minutos=30):
        inicio, fin = self._horario(fecha, minutos)
        with self._repo.transaccion():
            self._validar_disponibilidad(paciente, profesional, inicio, fin)
            cita = Cita(str(uuid4()), paciente, profesional, inicio, fin)
            self._repo.insertar_cita(cita)
        return cita

    def reprogramar(self, identificador, fecha, minutos):
        inicio, fin = self._horario(fecha, minutos)
        with self._repo.transaccion():
            cita = self._cita_pendiente(identificador)
            self._validar_disponibilidad(cita['paciente'], cita['profesional'], inicio, fin, identificador)
            self._repo.actualizar_cita(identificador, inicio=inicio.isoformat(), fin=fin.isoformat())

    @staticmethod
    def _horario(fecha, minutos):
        try:
            inicio = datetime.strptime(fecha, '%Y-%m-%d %H:%M').replace(tzinfo=LIMA)
        except ValueError:
            raise ValueError('Usa el formato AAAA-MM-DD HH:MM para la fecha.') from None
        if inicio <= datetime.now(LIMA):
            raise ValueError('La cita debe ser futura (hora de Lima).')
        if not isinstance(minutos, int) or isinstance(minutos, bool) or not 5 <= minutos <= 120:
            raise ValueError('La duración debe ser de 5 a 120 minutos.')
        return inicio, inicio + timedelta(minutes=minutos)

    def _validar_disponibilidad(self, paciente, profesional, inicio, fin, excluir=None):
        if paciente not in {p.id for p in self.personas('paciente')}:
            raise ValueError('Selecciona un paciente registrado.')
        if not self.profesional_activo(profesional):
            raise ValueError('Selecciona un profesional activo.')
        for cita in self.citas():
            if cita['id'] == excluir or cita['estado'] == Estado.CANCELADA.value:
                continue
            if cita['paciente'] != paciente and cita['profesional'] != profesional:
                continue
            if inicio < en_lima(cita['fin']) and fin > en_lima(cita['inicio']):
                raise ValueError('El paciente o profesional ya tiene una cita en ese horario.')

    def _cita_pendiente(self, identificador):
        cita = next((c for c in self.citas() if c['id'] == identificador), None)
        if cita is None:
            raise ValueError('La cita no existe.')
        if cita['estado'] != Estado.PENDIENTE.value:
            raise ValueError('Selecciona una cita pendiente.')
        return cita

    def cambiar_estado(self, identificador, nuevo):
        try:
            nuevo = Estado(nuevo)
        except ValueError:
            raise ValueError('Estado desconocido.') from None
        if nuevo == Estado.PENDIENTE:
            raise ValueError('Selecciona el estado atendida o cancelada.')
        with self._repo.transaccion():
            self._cita_pendiente(identificador)
            self._repo.cambiar_estado(identificador, nuevo)

    def reporte(self):
        return resumir_citas(self.citas())


def en_lima(valor):
    fecha = datetime.fromisoformat(valor)
    return fecha.astimezone(LIMA) if fecha.tzinfo else fecha.replace(tzinfo=LIMA)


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
