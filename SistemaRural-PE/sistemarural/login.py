import tkinter as tk
from .estilo import ajustar_ventana
from .selector_especialidades import SelectorEspecialidades
from tkinter import ttk, messagebox
from .acceso import SistemaConSesion
from .gestion import Aplicacion
from .doctor import VistaDoctor


def insertar_arroba(campo):
    """Inserta @ en el cursor o sustituye el texto seleccionado."""
    if campo.selection_present():
        inicio = campo.index('sel.first')
        campo.delete('sel.first', 'sel.last')
        campo.icursor(inicio)
    campo.insert('insert', '@')
    campo.focus_set()


def campo_correo(panel):
    ttk.Label(panel, text='Correo electrónico').pack(anchor='w')
    fila = ttk.Frame(panel)
    fila.pack(fill='x', pady=(3, 12))
    campo = ttk.Entry(fila)
    campo.pack(side='left', fill='x', expand=True)
    def escribir_arroba(evento):
        insertar_arroba(campo)
        return 'break'

    def tecla_correo(evento):
        # macOS entrega el carácter compuesto, no siempre la tecla q o 2.
        if evento.char == '@' or evento.keysym in ('at', '@'):
            return escribir_arroba(evento)

    def opcion_correo(evento):
        if evento.keysym in ('2', 'q', 'leftdoublequotemark', 'at', '@'):
            return escribir_arroba(evento)
        return tecla_correo(evento)

    campo.bind('<KeyPress>', tecla_correo)
    campo.bind('<Option-KeyPress>', opcion_correo)
    campo.bind('<F2>', escribir_arroba)
    return campo


class Login(ttk.Frame):
    def __init__(self, ventana, sistema, acceso):
        super().__init__(ventana, padding=28)
        self.ventana, self.sistema, self.acceso = ventana, sistema, acceso
        ventana.title('SistemaRural-PE | Acceso')
        ajustar_ventana(ventana, 440, 350, (340, 350))
        self.pack(fill='both', expand=True)
        ttk.Label(self, text='SistemaRural-PE', style='Titulo.TLabel').pack(pady=(0, 12))
        self.correo = campo_correo(self)
        self.clave = self.campo('Contraseña', secreto=True)
        ttk.Button(self, text='Iniciar sesión', command=self.entrar).pack(fill='x', pady=(4, 8))
        self.mensaje = ttk.Label(self, text='', foreground='#ab2635', wraplength=280)
        self.mensaje.pack(fill='x', side='bottom')
        for campo in (self.correo, self.clave):
            campo.bind('<Return>', lambda evento: self.entrar())
        self.correo.focus_set()

    def campo(self, nombre, secreto=False):
        ttk.Label(self, text=nombre).pack(anchor='w')
        campo = ttk.Entry(self, show='•' if secreto else '')
        campo.pack(fill='x', pady=(3, 12))
        return campo

    def entrar(self):
        try:
            token = self.acceso.iniciar(self.correo.get(), self.clave.get())
            usuario = self.acceso.usuario(token)
        except ValueError as error:
            self.mensaje['text'] = str(error)
            self.clave.delete(0, 'end')
            messagebox.showwarning('Inicio de sesión', str(error), parent=self.ventana)
            self.clave.focus_set()
            return
        except OSError:
            self.mensaje['text'] = 'No se pudo acceder al almacenamiento local.'
            return
        self.clave.delete(0, 'end')
        self.destroy()
        sistema = SistemaConSesion(self.sistema, self.acceso, token)
        if usuario['rol'] == 'profesional':
            app = VistaDoctor(self.ventana, sistema)
        else:
            app = Aplicacion(self.ventana, sistema, usuario['rol'])
        barra = ttk.Frame(app)
        barra.pack(before=app.winfo_children()[0], fill='x', pady=(0, 12))
        rol = {'administrador': 'Cuenta maestra', 'secretaria': 'Secretaria', 'profesional': 'Doctor'}[usuario['rol']]
        ttk.Label(barra, text=rol, style='Subtitulo.TLabel').pack(side='left')
        def salir():
            self.acceso.cerrar(token)
            app.destroy()
            Login(self.ventana, self.sistema, self.acceso)
        ttk.Button(barra, text='Cerrar sesión', command=salir).pack(side='right')
        if usuario['rol'] == 'administrador':
            panel = ttk.Frame(app.panel, padding=22)
            app.panel.add(panel, text='Profesionales')
            self.crear_listado(panel, app, token)
            secretaria = ttk.Frame(app.panel, padding=24)
            app.panel.add(secretaria, text='Secretarias')
            self.crear_listado_secretarias(secretaria, app, token)

            cuentas = ttk.Frame(app.panel, padding=24)
            app.panel.add(cuentas, text='Contraseñas')
            self.crear_restablecimiento(cuentas, app, token)

    def crear_restablecimiento(self, panel, app, token):
        correo = campo_correo(panel)
        clave = app.entrada(panel, 'Nueva contraseña (mínimo 8 caracteres)')
        clave.configure(show='•')
        confirmacion = app.entrada(panel, 'Repetir contraseña')
        confirmacion.configure(show='•')

        def guardar():
            if clave.get() != confirmacion.get():
                raise ValueError('Las contraseñas no coinciden.')
            self.acceso.restablecer_clave(token, correo.get(), clave.get())
            for campo in (correo, clave, confirmacion):
                campo.delete(0, 'end')
            messagebox.showinfo('Contraseña actualizada', 'La cuenta ya puede usar la nueva contraseña.', parent=app)

        ttk.Button(panel, text='Restablecer contraseña',
                   command=lambda: app.ejecutar(guardar)).pack(anchor='w', pady=12)

    def crear_listado_secretarias(self, panel, app, token):
        cabecera = ttk.Frame(panel)
        cabecera.pack(fill='x', pady=(0, 12))
        ttk.Label(cabecera, text='Secretarias registradas', style='Titulo.TLabel').pack(side='left')

        total = ttk.Label(panel, style='Subtitulo.TLabel')
        total.pack(anchor='w', pady=(0, 8))
        listado = ttk.Frame(panel)
        listado.pack(fill='both', expand=True)
        tabla = ttk.Treeview(listado, columns=('correo',), show='headings', selectmode='browse')
        tabla.heading('correo', text='Correo electrónico', anchor='w')
        scroll = ttk.Scrollbar(listado, orient='vertical', command=tabla.yview)
        tabla.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        tabla.pack(side='left', fill='both', expand=True)

        def actualizar():
            correos = self.acceso.secretarias(token)
            tabla.delete(*tabla.get_children())
            for correo in correos:
                tabla.insert('', 'end', values=(correo,))
            total.configure(text=f'Total de cuentas: {len(correos)}')

        def registrar():
            ventana = tk.Toplevel(app)
            ventana.title('Registrar secretaria')
            ventana.transient(app.winfo_toplevel())
            formulario = ttk.Frame(ventana, padding=24)
            formulario.pack(fill='both', expand=True)
            correo = campo_correo(formulario)
            clave = app.entrada(formulario, 'Contraseña (mínimo 8 caracteres)')
            clave.configure(show='•')
            confirmacion = app.entrada(formulario, 'Repetir contraseña')
            confirmacion.configure(show='•')

            def guardar():
                if clave.get() != confirmacion.get():
                    raise ValueError('Las contraseñas no coinciden.')
                self.acceso.registrar_secretaria(token, correo.get(), clave.get())
                ventana.destroy()
                actualizar()

            acciones = ttk.Frame(formulario)
            acciones.pack(anchor='w', pady=(12, 0))
            ttk.Button(acciones, text='Guardar', command=lambda: app.ejecutar(guardar)).pack(side='left', padx=(0, 8))
            ttk.Button(acciones, text='Cancelar', command=ventana.destroy).pack(side='left')
            ventana.bind('<Escape>', lambda evento: ventana.destroy())
            ventana.update_idletasks()
            alto = formulario.winfo_reqheight() + 12
            ajustar_ventana(ventana, 450, alto, (360, alto))
            ventana.grab_set()
            correo.focus_set()

        ttk.Button(cabecera, text='Registrar secretaria',
                   command=lambda: app.ejecutar(registrar)).pack(side='right')
        actualizar()

    def crear_formulario(self, app, token):
        ventana = tk.Toplevel(app)
        ventana.title('Registrar profesional')
        ventana.transient(app.winfo_toplevel())
        panel = ttk.Frame(ventana, padding=22)
        panel.pack(fill='both', expand=True)

        ttk.Label(panel, text='Registrar profesional', style='Titulo.TLabel').pack(anchor='w', pady=(0, 10))
        columnas = ttk.Frame(panel)
        columnas.pack(fill='x')
        izquierda = ttk.Frame(columnas)
        izquierda.pack(side='left', fill='both', expand=True, padx=(0, 18))
        derecha = ttk.Frame(columnas)
        derecha.pack(side='left', fill='both', expand=True)
        nombre = app.entrada(izquierda, 'Nombre')
        tipo_documento = app.combo(izquierda, 'Tipo de documento', ['DNI', 'CE'])
        documento = app.entrada(izquierda, 'Número de documento')
        profesion = SelectorEspecialidades(izquierda)
        correo = campo_correo(derecha)
        clave = app.entrada(derecha, 'Contraseña (mínimo 8 caracteres)')
        clave.configure(show='•')
        confirmacion = app.entrada(derecha, 'Repetir contraseña')
        confirmacion.configure(show='•')
        def guardar():
            if clave.get() != confirmacion.get():
                raise ValueError('Las contraseñas no coinciden.')
            self.acceso.registrar_profesional(token, self.sistema, nombre.get(), documento.get(), correo.get(), clave.get(), profesion.get(), tipo_documento.get())
            ventana.destroy()
            app.refrescar()

        acciones = ttk.Frame(panel)
        acciones.pack(anchor='w', pady=(14, 0))
        ttk.Button(acciones, text='Guardar', command=lambda: app.ejecutar(guardar)).pack(side='left', padx=(0, 8))
        ttk.Button(acciones, text='Cancelar', command=ventana.destroy).pack(side='left')
        ventana.bind('<Escape>', lambda evento: ventana.destroy())
        ventana.update_idletasks()
        ajustar_ventana(ventana, max(740, panel.winfo_reqwidth()), panel.winfo_reqheight()+12, (700, panel.winfo_reqheight()))
        ventana.grab_set()
        nombre.focus_set()

    def crear_listado(self, panel, app, token):
        cabecera = ttk.Frame(panel)
        cabecera.pack(fill='x', pady=(0, 12))
        ttk.Label(cabecera, text='Profesionales registrados', style='Titulo.TLabel').pack(side='left')
        ttk.Button(cabecera, text='Registrar profesional',
                   command=lambda: self.crear_formulario(app, token)).pack(side='right')
        tabla = ttk.Treeview(panel, columns=('nombre', 'profesion', 'documento', 'estado'), show='headings', selectmode='browse', height=9)
        for columna, titulo in [('nombre', 'Nombre'), ('profesion', 'Especialidades'), ('documento', 'Documento'), ('estado', 'Estado')]:
            tabla.heading(columna, text=titulo)
            tabla.column(columna, width=95 if columna == 'estado' else 190)
        tabla.pack(fill='both', expand=True)

        def actualizar():
            for fila in tabla.get_children():
                tabla.delete(fila)
            for persona in app.profesionales:
                tabla.insert('', 'end', iid=persona.id, values=(persona.nombre, persona.profesion,
                    f'{persona.tipo_documento} ******{persona.documento[-2:]}',
                    'Activo' if app.sistema.profesional_activo(persona.id) else 'Inactivo'))

        def seleccionado():
            seleccion = tabla.selection()
            if not seleccion:
                raise ValueError('Selecciona un profesional de la lista.')
            return next(p for p in app.profesionales if p.id == seleccion[0])

        def editar():
            app.editar_persona('profesional', seleccionado())

        def eliminar():
            app.eliminar_persona('profesional', seleccionado())

        def cambiar_actividad():
            persona = seleccionado()
            activar = not app.sistema.profesional_activo(persona.id)
            accion = 'Reactivar' if activar else 'Desactivar'
            detalle = 'Podrá iniciar sesión y recibir citas.' if activar else 'Conservará su historial y dejará de recibir citas.'
            if messagebox.askyesno(accion, f'¿{accion} a {persona.nombre}? {detalle}', parent=app):
                app.sistema.cambiar_actividad_profesional(persona.id, activar)
                app.refrescar()
                tabla.selection_set(persona.id)

        acciones = ttk.Frame(panel)
        acciones.pack(fill='x', pady=12)
        ttk.Button(acciones, text='Editar seleccionado', command=lambda: app.ejecutar(editar)).pack(side='left', padx=(0, 8))
        ttk.Button(acciones, text='Eliminar seleccionado', command=lambda: app.ejecutar(eliminar)).pack(side='left')
        actividad = ttk.Button(acciones, text='Desactivar', state='disabled',
                               command=lambda: app.ejecutar(cambiar_actividad))
        actividad.pack(side='left', padx=(8, 0))

        def actualizar_accion(_evento):
            seleccion = tabla.selection()
            actividad.state(['!disabled'] if seleccion else ['disabled'])
            if seleccion:
                activo = app.sistema.profesional_activo(seleccion[0])
                actividad.configure(text='Desactivar' if activo else 'Reactivar')

        tabla.bind('<<TreeviewSelect>>', actualizar_accion)
        app.actualizar_lista_profesionales = actualizar
        actualizar()
