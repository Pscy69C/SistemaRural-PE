"""Interfaz por eventos: los botones delegan las reglas al servicio."""
import sqlite3
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox
from functools import partial


class Aplicacion(ttk.Frame):
    def __init__(self, ventana, sistema):
        super().__init__(ventana, padding=18)
        self.sistema = sistema
        self.pack(fill='both', expand=True)
        ventana.title('SistemaRural-PE | Gestión del establecimiento')
        ventana.geometry('1120x820')
        ttk.Label(self, text='SistemaRural-PE', style='Titulo.TLabel').pack(anchor='w')
        ttk.Label(self, text='Gestión de pacientes y citas  ·  Hora de Lima  ·  Datos ficticios', style='Subtitulo.TLabel').pack(anchor='w', pady=(0, 16))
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
        ttk.Label(personas, text='Registro de pacientes', style='Titulo.TLabel').pack(anchor='w', pady=(0, 12))
        self.nombre = self.entrada(personas, 'Nombre ficticio')
        self.tipo_documento = self.combo(personas, 'Tipo de documento', ['DNI', 'CE'])
        self.documento = self.entrada(personas, 'Número de documento ficticio')
        ttk.Button(personas, text='Registrar paciente', command=partial(self.ejecutar, self.registrar)).pack(anchor='w', pady=12)
        self.lista_personas = tk.Listbox(personas, height=9, bg='white', fg='#20334b', selectbackground='#d8e8f7', selectforeground='#142d4e', font=('Helvetica', 12), relief='flat', highlightthickness=0)
        acciones = ttk.Frame(personas)
        acciones.pack(fill='x', pady=(0, 10))
        ttk.Button(acciones, text='Editar seleccionado', command=partial(self.ejecutar, self.editar_paciente)).pack(side='left', padx=(0, 8))
        ttk.Button(acciones, text='Eliminar seleccionado', command=partial(self.ejecutar, self.eliminar_paciente)).pack(side='left')
        self.lista_personas.pack(fill='both', expand=True)

    def crear_agenda(self, citas):
        self.paciente = self.combo(citas, 'Paciente', [])
        self.profesional = self.combo(citas, 'Profesional', [])
        horario = ttk.Frame(citas)
        horario.pack(fill='x', pady=(5, 8))
        fecha = ttk.Frame(horario)
        fecha.pack(side='left', anchor='n', padx=(0, 24))
        hora = ttk.Frame(horario)
        hora.pack(side='left', anchor='n', padx=(0, 24))
        duracion = ttk.Frame(horario)
        duracion.pack(side='left', anchor='n')
        self.fecha = self.entrada(fecha, 'Fecha de la cita')
        self.fecha.configure(width=22)
        ttk.Label(fecha, text='Día/mes/año · Ej.: 25/12/2026', style='Subtitulo.TLabel').pack(anchor='w')
        self.hora = self.entrada(hora, 'Hora de la cita')
        self.hora.configure(width=18)
        ttk.Label(hora, text='24 horas · Ej.: 14:30 (2:30 p. m.)', style='Subtitulo.TLabel').pack(anchor='w')
        self.duracion = self.entrada(duracion, 'Duración (minutos)')
        self.duracion.configure(width=18)
        ttk.Label(duracion, text='Entre 5 y 120 minutos', style='Subtitulo.TLabel').pack(anchor='w')
        self.duracion.insert(0, '30')
        ttk.Button(citas, text='Agendar cita', command=partial(self.ejecutar, self.agendar)).pack(anchor='w', pady=8)
        self.tabla = ttk.Treeview(citas, columns=('paciente', 'profesional', 'inicio', 'estado'), show='headings', height=5)
        for campo in self.tabla['columns']:
            self.tabla.heading(campo, text=campo.capitalize())
            self.tabla.column(campo, width=180)
        self.tabla.pack(fill='both', expand=True)
        acciones = ttk.Frame(citas)
        acciones.pack(anchor='w', pady=8)
        ttk.Button(acciones, text='Marcar atendida', command=self.marcar_atendida).pack(side='left', padx=4)
        ttk.Button(acciones, text='Cancelar cita', command=self.cancelar_cita).pack(side='left', padx=4)

    def crear_reportes(self, reportes):
        ttk.Button(reportes, text='Actualizar conteos', command=partial(self.ejecutar, self.actualizar_reporte)).pack(anchor='w')
        self.resumen = ttk.Label(reportes, font=('', 16), justify='left')
        self.resumen.pack(anchor='w', pady=20)
        ttk.Label(reportes, text='Conteos internos de demostración. No contienen nombres ni documentos.').pack(anchor='w')

    @staticmethod
    def entrada(panel, etiqueta):
        ttk.Label(panel, text=etiqueta).pack(anchor='w')
        control = ttk.Entry(panel, width=48)
        control.pack(anchor='w', pady=(2, 7))
        return control

    @staticmethod
    def combo(panel, etiqueta, opciones):
        ttk.Label(panel, text=etiqueta).pack(anchor='w')
        control = ttk.Combobox(panel, values=opciones, state='readonly', width=48)
        control.pack(anchor='w', pady=(2, 7))
        if opciones:
            control.current(0)
        return control

    def ejecutar(self, accion):
        """Ejecuta una acción del botón y muestra los errores esperados."""
        try:
            accion()
        except ValueError as error:
            messagebox.showerror('Revisa los datos', str(error))
        except sqlite3.Error:
            messagebox.showerror('Almacenamiento', 'No se pudo completar la operación. Revisa el archivo local y sus permisos.')

    def registrar(self):
        self.sistema.registrar('paciente', self.nombre.get(), self.documento.get(), tipo_documento=self.tipo_documento.get())
        self.nombre.delete(0, 'end')
        self.documento.delete(0, 'end')
        self.refrescar()
        messagebox.showinfo('Registro', 'Persona registrada correctamente.')

    def paciente_seleccionado(self):
        seleccion = self.lista_personas.curselection()
        if not seleccion:
            raise ValueError('Selecciona un paciente de la lista.')
        return self.pacientes[seleccion[0]]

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
        ventana = tk.Toplevel(self)
        ventana.title('Editar ' + tipo)
        ventana.geometry('560x570')
        ventana.transient(self.winfo_toplevel())
        panel = ttk.Frame(ventana, padding=24)
        panel.pack(fill='both', expand=True)
        ttk.Label(panel, text='Editar ' + tipo, style='Titulo.TLabel').pack(anchor='w', pady=(0, 12))
        nombre = self.entrada(panel, 'Nombre')
        nombre.insert(0, persona.nombre)
        tipo_documento = self.combo(panel, 'Tipo de documento', ['DNI', 'CE'])
        tipo_documento.set(persona.tipo_documento)
        documento = self.entrada(panel, 'Número de documento ficticio')
        documento.insert(0, persona.documento)
        profesion = None
        if tipo == 'profesional':
            profesion = self.entrada(panel, 'Profesión')
            profesion.insert(0, persona.profesion)

        def guardar():
            self.sistema.editar(tipo, persona.id, nombre.get(), documento.get(),
                profesion.get() if profesion else '', tipo_documento.get())
            self.refrescar()
            ventana.destroy()

        acciones = ttk.Frame(panel)
        acciones.pack(anchor='w', pady=18)
        ttk.Button(acciones, text='Guardar cambios', command=partial(self.ejecutar, guardar)).pack(side='left', padx=(0, 8))
        ttk.Button(acciones, text='Cancelar', command=ventana.destroy).pack(side='left')
        ventana.grab_set()

    def agendar(self):
        try:
            minutos = int(self.duracion.get())
        except ValueError:
            raise ValueError('La duración debe ser un número entero.') from None
        if self.paciente.current() < 0 or self.profesional.current() < 0:
            raise ValueError('Registra y selecciona un paciente y un profesional.')
        paciente = self.pacientes[self.paciente.current()]
        profesional = self.profesionales[self.profesional.current()]
        try:
            inicio = datetime.strptime(
                self.fecha.get().strip() + ' ' + self.hora.get().strip(),
                '%d/%m/%Y %H:%M',
            )
        except ValueError:
            raise ValueError('Escribe una fecha válida como 25/12/2026 y una hora como 14:30 (formato de 24 horas).') from None
        self.sistema.agendar(paciente.id, profesional.id, inicio.strftime('%Y-%m-%d %H:%M'), minutos)
        self.refrescar()
        messagebox.showinfo('Agenda', 'Cita registrada correctamente.')

    def marcar_atendida(self):
        self.ejecutar(partial(self.cambiar, 'atendida'))

    def cancelar_cita(self):
        self.ejecutar(partial(self.cambiar, 'cancelada'))

    def cambiar(self, estado):
        seleccion = self.tabla.selection()
        if not seleccion:
            raise ValueError('Selecciona una cita en la tabla.')
        self.sistema.cambiar_estado(seleccion[0], estado)
        self.refrescar()

    def refrescar(self):
        self.actualizar_personas()
        self.actualizar_citas()
        self.actualizar_reporte()

    def actualizar_personas(self):
        self.pacientes = self.sistema.personas('paciente')
        self.profesionales = self.sistema.personas('profesional')
        self.lista_personas.delete(0, 'end')
        for tipo, personas, combo in [('Paciente', self.pacientes, self.paciente), ('Profesional', self.profesionales, self.profesional)]:
            seleccion_anterior = combo.get()
            opciones = []
            for persona in personas:
                profesion = getattr(persona, 'profesion', '')
                detalle = f' · {profesion}' if profesion else ''
                opciones.append(f'{persona.nombre}{detalle} · {persona.id[:8]}')
            combo['values'] = opciones
            if seleccion_anterior not in opciones:
                combo.set('')
        for paciente in self.pacientes:
            self.lista_personas.insert('end', f'{paciente.nombre} · {paciente.tipo_documento} ******{paciente.documento[-2:]}')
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
            self.tabla.insert('', 'end', iid=c['id'], values=(nombres[c['paciente']], nombres[c['profesional']], datetime.fromisoformat(c['inicio']).strftime('%d/%m/%Y %H:%M'), c['estado']))

    def actualizar_reporte(self):
        self.resumen['text'] = '\n'.join(f'{estado.capitalize()}: {cantidad}' for estado, cantidad in self.sistema.reporte().items())
