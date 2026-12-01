from .estilo import ajustar_ventana
from .selector_especialidades import SelectorEspecialidades
from .servicios import en_lima
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from functools import partial
from collections import Counter
import unicodedata


PACIENTES_POR_PAGINA = 50


def normalizar_busqueda(texto):
    caracteres = unicodedata.normalize('NFD', texto.casefold())
    return ''.join(c for c in caracteres if not unicodedata.combining(c))


class Aplicacion(ttk.Frame):
    def __init__(self, ventana, sistema, rol='administrador'):
        super().__init__(ventana, padding=18)
        self.rol = rol
        self.sistema = sistema
        self.pack(fill='both', expand=True)
        ventana.title('SistemaRural-PE | Gestión del establecimiento')
        ajustar_ventana(ventana, 1000, 730, (700, 630))
        ttk.Label(self, text='SistemaRural-PE', style='Titulo.TLabel').pack(anchor='w')
        panel = self.panel = ttk.Notebook(self)
        panel.pack(fill='both', expand=True)
        personas = ttk.Frame(panel, padding=15)
        citas = ttk.Frame(panel, padding=15)
        reportes = ttk.Frame(panel, padding=15)
        panel.add(personas, text='Pacientes')
        panel.add(citas, text='Agenda')
        panel.add(reportes, text='Reportes')
        self.crear_personas(personas)
        self.crear_agenda(citas)
        self.crear_reportes(reportes)
        self.refrescar()

    def crear_personas(self, personas):
        cabecera = ttk.Frame(personas)
        cabecera.pack(fill='x', pady=(0, 16))
        ttk.Label(cabecera, text='Pacientes registrados', style='Titulo.TLabel').pack(side='left')
        ttk.Button(cabecera, text='Registrar paciente',
                   command=partial(self.formulario_persona, 'paciente')).pack(side='right')
        self.filtro_pacientes = tk.StringVar(master=self)
        self.pagina_pacientes = 0
        self.entrada(personas, 'Buscar por nombre, DNI o CE').configure(textvariable=self.filtro_pacientes)
        lista = ttk.Frame(personas)
        self.lista_personas = tk.Listbox(lista, height=8, exportselection=False, bg='white', fg='#20334b', selectbackground='#d8e8f7', selectforeground='#142d4e', font=('Helvetica', 12), relief='flat', highlightthickness=0)
        acciones = ttk.Frame(personas)
        acciones.pack(fill='x', pady=(0, 10))
        ttk.Button(acciones, text='Editar seleccionado', command=partial(self.ejecutar, self.editar_paciente)).pack(side='left', padx=(0, 8))
        ttk.Button(acciones, text='Eliminar seleccionado', command=partial(self.ejecutar, self.eliminar_paciente)).pack(side='left')
        navegacion = ttk.Frame(personas)
        navegacion.pack(side='bottom', fill='x', pady=(8, 0))
        self.total_pacientes = ttk.Label(navegacion, style='Subtitulo.TLabel')
        self.total_pacientes.pack(side='left')
        self.siguiente_pacientes = ttk.Button(navegacion, text='Siguiente',
                                             command=partial(self.mostrar_pacientes, 1))
        self.siguiente_pacientes.pack(side='right')
        self.anterior_pacientes = ttk.Button(navegacion, text='Anterior',
                                            command=partial(self.mostrar_pacientes, -1))
        self.anterior_pacientes.pack(side='right', padx=(0, 8))
        lista.pack(fill='both', expand=True)
        scroll = ttk.Scrollbar(lista, orient='vertical', command=self.lista_personas.yview)
        self.lista_personas.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.lista_personas.pack(side='left', fill='both', expand=True)
        self.filtro_pacientes.trace_add('write', self.filtrar_pacientes)

    def crear_agenda(self, citas):
        cabecera = ttk.Frame(citas)
        cabecera.pack(fill='x', pady=(0, 8))
        ttk.Label(cabecera, text='Citas registradas', style='Titulo.TLabel').pack(side='left')
        ttk.Button(cabecera, text='Agendar cita',
                   command=self.formulario_cita).pack(side='right')
        listado = ttk.Frame(citas)
        self.tabla = ttk.Treeview(listado, columns=('paciente', 'profesional', 'inicio', 'estado'), show='headings', selectmode='browse', height=8)
        for campo in self.tabla['columns']:
            self.tabla.heading(campo, text=campo.capitalize())
            self.tabla.column(campo, width=145, minwidth=80)
        acciones = ttk.Frame(citas)
        acciones.pack(anchor='w', pady=8)
        if self.rol == 'administrador':
            ttk.Button(acciones, text='Marcar atendida', command=self.marcar_atendida).pack(side='left', padx=4)
        ttk.Button(acciones, text='Reprogramar cita', command=partial(self.ejecutar, self.reprogramar)).pack(side='left', padx=4)
        ttk.Button(acciones, text='Cancelar cita', command=self.cancelar_cita).pack(side='left', padx=4)
        listado.pack(fill='both', expand=True)
        scroll = ttk.Scrollbar(listado, orient='vertical', command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.tabla.pack(side='left', fill='both', expand=True)


    def formulario_cita(self):
        ventana = tk.Toplevel(self)
        ventana.title('Agendar cita')
        ventana.transient(self.winfo_toplevel())
        citas = ttk.Frame(ventana, padding=24)
        citas.pack(fill='both', expand=True)
        profesionales = [p for p in self.profesionales if self.sistema.profesional_activo(p.id)]
        opciones_profesionales = [
            f'{p.nombre} · {p.profesion} · {p.id[:8]}' if p.profesion else f'{p.nombre} · {p.id[:8]}'
            for p in profesionales
        ]
        filtro = tk.StringVar(master=ventana)
        buscador = self.entrada(citas, 'Buscar paciente por nombre, DNI o CE')
        buscador.configure(textvariable=filtro)
        paciente = self.combo(citas, 'Seleccionar paciente', [])
        resultados = ttk.Label(citas, style='Subtitulo.TLabel')
        resultados.pack(anchor='w', pady=(0, 4))
        profesional = self.combo(citas, 'Profesional', opciones_profesionales)
        horario = ttk.Frame(citas)
        horario.pack(fill='x', pady=(5, 8))
        fecha = ttk.Frame(horario)
        fecha.pack(side='left', anchor='n', padx=(0, 24))
        hora = ttk.Frame(horario)
        hora.pack(side='left', anchor='n', padx=(0, 24))
        duracion = ttk.Frame(horario)
        duracion.pack(side='left', anchor='n')
        campo_fecha = self.entrada(fecha, 'Fecha de la cita')
        campo_fecha.configure(width=22)
        ttk.Label(fecha, text='Día/mes/año · Ej.: 25/12/2026', style='Subtitulo.TLabel').pack(anchor='w')
        campo_hora = self.entrada(hora, 'Hora de la cita')
        campo_hora.configure(width=18)
        ttk.Label(hora, text='24 horas · Ej.: 14:30 (2:30 p. m.)', style='Subtitulo.TLabel').pack(anchor='w')
        campo_duracion = self.entrada(duracion, 'Duración (minutos)')
        campo_duracion.configure(width=18)
        ttk.Label(duracion, text='Entre 5 y 120 minutos', style='Subtitulo.TLabel').pack(anchor='w')
        campo_duracion.insert(0, '30')
        profesional.set('')
        pacientes = []

        def filtrar(*_):
            coincidencias = self.buscar_pacientes(filtro.get())
            pacientes[:] = coincidencias[:PACIENTES_POR_PAGINA]
            etiquetas = [self.etiqueta_paciente(p) for p in pacientes]
            repeticiones = Counter(etiquetas)
            paciente['values'] = [
                f'{etiqueta} · {p.id}' if repeticiones[etiqueta] > 1 else etiqueta
                for p, etiqueta in zip(pacientes, etiquetas)
            ]
            paciente.set('')
            cantidad = len(coincidencias)
            if cantidad > PACIENTES_POR_PAGINA:
                mensaje = f'{cantidad} coincidencias. Escribe más para acotar los resultados.'
            else:
                mensaje = f'Coincidencias: {cantidad}' if cantidad else 'Sin coincidencias.'
            resultados.configure(text=mensaje)

        def guardar():
            if paciente.current() < 0 or profesional.current() < 0:
                raise ValueError('Selecciona un paciente y un profesional.')
            horario = self.leer_horario(campo_fecha, campo_hora, campo_duracion)
            cita = self.sistema.agendar(pacientes[paciente.current()].id,
                                        profesionales[profesional.current()].id, *horario)
            ventana.destroy()
            self.actualizar_citas()
            self.actualizar_reporte()
            self.tabla.selection_set(cita.id)
            self.tabla.see(cita.id)

        acciones = ttk.Frame(citas)
        acciones.pack(anchor='w', pady=(12, 0))
        ttk.Button(acciones, text='Guardar', command=partial(self.ejecutar, guardar)).pack(side='left', padx=(0, 8))
        ttk.Button(acciones, text='Cancelar', command=ventana.destroy).pack(side='left')
        filtro.trace_add('write', filtrar)
        filtrar()
        ventana.bind('<Escape>', lambda evento: ventana.destroy())
        ventana.update_idletasks()
        ancho, alto = citas.winfo_reqwidth() + 12, citas.winfo_reqheight() + 12
        ajustar_ventana(ventana, ancho, alto, (ancho, alto))
        ventana.grab_set()
        buscador.focus_set()

    def crear_reportes(self, reportes):
        ttk.Button(reportes, text='Actualizar conteos', command=partial(self.ejecutar, self.actualizar_reporte)).pack(anchor='w')
        self.resumen = ttk.Label(reportes, font=('', 16), justify='left')
        self.resumen.pack(anchor='w', pady=20)

    @staticmethod
    def entrada(panel, etiqueta):
        ttk.Label(panel, text=etiqueta).pack(anchor='w')
        control = ttk.Entry(panel, width=30)
        control.pack(anchor='w', fill='x', pady=(2, 5))
        return control

    @staticmethod
    def combo(panel, etiqueta, opciones):
        ttk.Label(panel, text=etiqueta).pack(anchor='w')
        control = ttk.Combobox(panel, values=opciones, state='readonly', width=30)
        control.pack(anchor='w', fill='x', pady=(2, 5))
        if opciones:
            control.current(0)
        return control

    def ejecutar(self, accion):
        """Ejecuta una acción del botón y muestra los errores esperados."""
        try:
            accion()
        except ValueError as error:
            messagebox.showerror('Revisa los datos', str(error))
        except OSError:
            messagebox.showerror('Almacenamiento', 'No se pudo completar la operación. Revisa el archivo local y sus permisos.')

    def paciente_seleccionado(self):
        seleccion = self.lista_personas.curselection()
        if not seleccion:
            raise ValueError('Selecciona un paciente de la lista.')
        return self.pacientes_visibles[seleccion[0]]

    def editar_paciente(self):
        self.editar_persona('paciente', self.paciente_seleccionado())

    def eliminar_paciente(self):
        self.eliminar_persona('paciente', self.paciente_seleccionado())

    def eliminar_persona(self, tipo, persona):
        detalle = ' También se eliminará su cuenta de acceso.' if tipo == 'profesional' else ''
        if messagebox.askyesno('Eliminar registro', f'¿Eliminar a {persona.nombre}?{detalle}', parent=self):
            self.sistema.eliminar(tipo, persona.id)
            self.refrescar()

    def editar_persona(self, tipo, persona):
        self.formulario_persona(tipo, persona)

    def formulario_persona(self, tipo, persona=None):
        ventana = tk.Toplevel(self)
        titulo = f'Editar {tipo}' if persona else f'Registrar {tipo}'
        ventana.title(titulo)
        ventana.transient(self.winfo_toplevel())
        panel = ttk.Frame(ventana, padding=24)
        panel.pack(fill='both', expand=True)
        ttk.Label(panel, text=titulo, style='Titulo.TLabel').pack(anchor='w', pady=(0, 12))
        nombre = self.entrada(panel, 'Nombre')
        tipo_documento = self.combo(panel, 'Tipo de documento', ['DNI', 'CE'])
        documento = self.entrada(panel, 'Número de documento')
        if persona:
            nombre.insert(0, persona.nombre)
            tipo_documento.set(persona.tipo_documento)
            documento.insert(0, persona.documento)
        profesion = None
        if tipo == 'profesional':
            profesion = SelectorEspecialidades(panel, persona.profesion)

        def guardar():
            if persona:
                self.sistema.editar(tipo, persona.id, nombre.get(), documento.get(),
                    profesion.get() if profesion else '', tipo_documento.get())
            else:
                self.sistema.registrar(tipo, nombre.get(), documento.get(), tipo_documento=tipo_documento.get())
                self.filtro_pacientes.set('')
            self.refrescar()
            ventana.destroy()

        acciones = ttk.Frame(panel)
        acciones.pack(anchor='w', pady=18)
        ttk.Button(acciones, text='Guardar cambios' if persona else 'Guardar', command=partial(self.ejecutar, guardar)).pack(side='left', padx=(0, 8))
        ttk.Button(acciones, text='Cancelar', command=ventana.destroy).pack(side='left')
        ventana.update_idletasks()
        alto = panel.winfo_reqheight()
        ajustar_ventana(ventana, 580, alto + 16, (460, alto))
        ventana.bind('<Escape>', lambda evento: ventana.destroy())
        ventana.grab_set()
        nombre.focus_set()

    @staticmethod
    def leer_horario(fecha, hora, duracion):
        try:
            minutos = int(duracion.get())
        except ValueError:
            raise ValueError('La duración debe ser un número entero.') from None
        try:
            inicio = datetime.strptime(
                fecha.get().strip() + ' ' + hora.get().strip(), '%d/%m/%Y %H:%M'
            )
        except ValueError:
            raise ValueError('Usa día/mes/año y hora de 24 horas. Ejemplo: 25/12/2026 y 14:30.') from None
        return inicio.strftime('%Y-%m-%d %H:%M'), minutos

    def cita_seleccionada(self):
        seleccion = self.tabla.selection()
        if len(seleccion) != 1:
            raise ValueError('Selecciona una cita en la tabla.')
        cita = next((c for c in self.sistema.citas() if c['id'] == seleccion[0]), None)
        if not cita or cita['estado'] != 'pendiente':
            raise ValueError('Selecciona una cita pendiente.')
        return cita

    def reprogramar(self):
        cita = self.cita_seleccionada()
        inicio, fin = en_lima(cita['inicio']), en_lima(cita['fin'])
        ventana = tk.Toplevel(self)
        ventana.title('Reprogramar cita')
        ventana.transient(self.winfo_toplevel())
        panel = ttk.Frame(ventana, padding=24)
        panel.pack(fill='both', expand=True)
        fecha = self.entrada(panel, 'Fecha (día/mes/año)')
        fecha.insert(0, inicio.strftime('%d/%m/%Y'))
        hora = self.entrada(panel, 'Hora de Perú (24 horas)')
        hora.insert(0, inicio.strftime('%H:%M'))
        duracion = self.entrada(panel, 'Duración (minutos)')
        duracion.insert(0, str(int((fin - inicio).total_seconds() // 60)))

        def guardar():
            self.sistema.reprogramar(cita['id'], *self.leer_horario(fecha, hora, duracion))
            self.refrescar()
            self.tabla.selection_set(cita['id'])
            self.tabla.see(cita['id'])
            ventana.destroy()

        ttk.Button(panel, text='Guardar cambios', command=partial(self.ejecutar, guardar)).pack(anchor='w', pady=(12, 0))
        ventana.grab_set()
        fecha.focus_set()

    def marcar_atendida(self):
        self.ejecutar(partial(self.cambiar, 'atendida'))

    def cancelar_cita(self):
        self.ejecutar(partial(self.cambiar, 'cancelada'))

    def cambiar(self, estado):
        cita = self.cita_seleccionada()
        paciente, profesional, horario, _ = self.tabla.item(cita['id'], 'values')
        if not messagebox.askyesno('Confirmar cambio',
                                   f'¿Quieres marcar como {estado} la cita del {horario}?\n{paciente} · {profesional}',
                                   parent=self):
            return
        self.sistema.cambiar_estado(cita['id'], estado)
        self.refrescar()

    def refrescar(self):
        self.actualizar_personas()
        self.actualizar_citas()
        self.actualizar_reporte()

    def buscar_pacientes(self, consulta):
        palabras = normalizar_busqueda(consulta).split()
        return [paciente for paciente, texto in self.indice_pacientes
                if all(palabra in texto for palabra in palabras)]

    @staticmethod
    def etiqueta_paciente(paciente):
        return (f'{paciente.nombre} · {paciente.tipo_documento} '
                f'{paciente.documento[-2:].rjust(len(paciente.documento), "*")}')

    def filtrar_pacientes(self, *_):
        self.coincidencias_pacientes = self.buscar_pacientes(self.filtro_pacientes.get())
        self.pagina_pacientes = 0
        self.mostrar_pacientes()

    def mostrar_pacientes(self, avance=0):
        self.pagina_pacientes += avance
        inicio = self.pagina_pacientes * PACIENTES_POR_PAGINA
        fin = min(inicio + PACIENTES_POR_PAGINA, len(self.coincidencias_pacientes))
        self.pacientes_visibles = self.coincidencias_pacientes[inicio:fin]
        self.lista_personas.delete(0, 'end')
        self.lista_personas.insert('end', *(self.etiqueta_paciente(p) for p in self.pacientes_visibles))
        cantidad = len(self.coincidencias_pacientes)
        self.total_pacientes.configure(text=f'{inicio + 1}–{fin} de {cantidad}' if cantidad else 'Sin pacientes para mostrar')
        self.anterior_pacientes.configure(state='normal' if inicio else 'disabled')
        self.siguiente_pacientes.configure(state='normal' if fin < cantidad else 'disabled')

    def actualizar_personas(self):
        self.pacientes = self.sistema.personas('paciente')
        self.indice_pacientes = sorted(
            ((p, normalizar_busqueda(f'{p.nombre} {p.tipo_documento} {p.documento}')) for p in self.pacientes),
            key=lambda registro: registro[1],
        )
        self.filtrar_pacientes()

        self.profesionales = self.sistema.personas('profesional')
        if hasattr(self, 'actualizar_lista_profesionales'):
            self.actualizar_lista_profesionales()

    def actualizar_citas(self):
        nombres = {p.id: p.nombre for p in self.pacientes}
        for profesional in self.profesionales:
            detalle = f' · {profesional.profesion}' if profesional.profesion else ''
            nombres[profesional.id] = profesional.nombre + detalle
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        for c in self.sistema.citas():
            self.tabla.insert('', 'end', iid=c['id'], values=(nombres[c['paciente']], nombres[c['profesional']], en_lima(c['inicio']).strftime('%d/%m/%Y %H:%M'), c['estado']))

    def actualizar_reporte(self):
        self.resumen['text'] = '\n'.join(f'{estado.capitalize()}: {cantidad}' for estado, cantidad in self.sistema.reporte().items())
