"""Pantalla de acceso y creación de cuentas por la cuenta maestra."""
import sqlite3
from tkinter import ttk, messagebox
from .acceso import SistemaConSesion
from .gui import Aplicacion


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
    ttk.Button(fila, text='@', width=3, takefocus=False, command=lambda: insertar_arroba(campo)).pack(side='left', padx=(8, 0))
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
        super().__init__(ventana, padding=40)
        self.ventana, self.sistema, self.acceso = ventana, sistema, acceso
        ventana.title('SistemaRural-PE | Acceso')
        ventana.geometry('600x540')
        ventana.minsize(600, 540)
        self.pack(fill='both', expand=True)
        ttk.Label(self, text='SISTEMA DE GESTIÓN DE SALUD', style='Subtitulo.TLabel').pack(pady=(35, 4))
        ttk.Label(self, text='SistemaRural-PE', style='Titulo.TLabel').pack()
        ttk.Label(self, text='Inicia sesión para acceder al establecimiento.', style='Subtitulo.TLabel').pack(pady=(5, 25))
        self.correo = campo_correo(self)
        correo_maestro = self.acceso.correo_maestro()
        if correo_maestro:
            self.correo.insert(0, correo_maestro)
        self.clave = self.campo('Contraseña', secreto=True)
        ttk.Button(self, text='Iniciar sesión', command=self.entrar).pack(fill='x', pady=20)
        self.mensaje = ttk.Label(self, text='', foreground='#ab2635', wraplength=480)
        self.mensaje.pack()
        ttk.Label(self, text='Acceso exclusivo para personal autorizado.', style='Subtitulo.TLabel').pack(side='bottom')
        self.clave.bind('<Return>', lambda evento: self.entrar())
        self.clave.focus_set()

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
            return
        except sqlite3.Error:
            self.mensaje['text'] = 'No se pudo acceder al almacenamiento local.'
            return
        self.clave.delete(0, 'end')
        self.destroy()
        sistema = SistemaConSesion(self.sistema, self.acceso, token)
        app = Aplicacion(self.ventana, sistema)
        self.ventana.minsize(1000, 740)
        barra = ttk.Frame(app)
        barra.pack(before=app.winfo_children()[0], fill='x', pady=(0, 12))
        rol = 'Cuenta maestra' if usuario['rol'] == 'administrador' else 'Profesional'
        ttk.Label(barra, text=f"{rol}  ·  {usuario['correo']}", style='Subtitulo.TLabel').pack(side='left')
        def salir():
            self.acceso.cerrar(token)
            app.destroy()
            Login(self.ventana, self.sistema, self.acceso)
        ttk.Button(barra, text='Cerrar sesión', command=salir).pack(side='right')
        if usuario['rol'] == 'administrador':
            panel = ttk.Frame(app.panel, padding=22)
            app.panel.add(panel, text='Profesionales')
            secciones = ttk.Notebook(panel)
            secciones.pack(fill='both', expand=True)
            registro = ttk.Frame(secciones, padding=12)
            listado = ttk.Frame(secciones, padding=12)
            secciones.add(registro, text='Nuevo profesional')
            secciones.add(listado, text='Profesionales registrados')
            self.crear_formulario(registro, app, token)
            self.crear_listado(listado, app)

    def crear_formulario(self, panel, app, token):
        ttk.Label(panel, text='Registrar profesional', style='Titulo.TLabel').pack(anchor='w', pady=(0, 10))
        ttk.Label(panel, text='Crea su registro y su cuenta de acceso.', style='Subtitulo.TLabel').pack(anchor='w', pady=(0, 10))
        columnas = ttk.Frame(panel)
        columnas.pack(fill='x')
        izquierda = ttk.Frame(columnas)
        izquierda.pack(side='left', fill='both', expand=True, padx=(0, 18))
        derecha = ttk.Frame(columnas)
        derecha.pack(side='left', fill='both', expand=True)
        nombre = app.entrada(izquierda, 'Nombre')
        tipo_documento = app.combo(izquierda, 'Tipo de documento', ['DNI', 'CE'])
        documento = app.entrada(izquierda, 'Número de documento ficticio')
        profesion = app.entrada(izquierda, 'Profesión (ej.: Medicina, Enfermería, Obstetricia)')
        correo = campo_correo(derecha)
        clave = app.entrada(derecha, 'Contraseña (mínimo 8 caracteres)')
        clave.configure(show='•')
        confirmacion = app.entrada(derecha, 'Repetir contraseña')
        confirmacion.configure(show='•')
        def guardar():
            if clave.get() != confirmacion.get():
                raise ValueError('Las contraseñas no coinciden.')
            self.acceso.registrar_profesional(token, self.sistema, nombre.get(), documento.get(), correo.get(), clave.get(), profesion.get(), tipo_documento.get())
            for campo in (nombre, documento, profesion, correo, clave, confirmacion):
                campo.delete(0, 'end')
            app.refrescar()
            messagebox.showinfo('Profesional registrado', 'El profesional ya puede iniciar sesión con su cuenta.')
        ttk.Button(panel, text='Crear cuenta profesional', command=lambda: app.ejecutar(guardar)).pack(anchor='w', pady=16)

    def crear_listado(self, panel, app):
        tabla = ttk.Treeview(panel, columns=('nombre', 'profesion', 'documento'), show='headings', height=9)
        for columna, titulo in [('nombre', 'Nombre'), ('profesion', 'Profesión'), ('documento', 'Documento')]:
            tabla.heading(columna, text=titulo)
            tabla.column(columna, width=230)
        tabla.pack(fill='both', expand=True)

        def actualizar():
            for fila in tabla.get_children():
                tabla.delete(fila)
            for persona in app.profesionales:
                tabla.insert('', 'end', iid=persona.id, values=(persona.nombre, persona.profesion,
                    f'{persona.tipo_documento} ******{persona.documento[-2:]}'))

        def seleccionado():
            seleccion = tabla.selection()
            if not seleccion:
                raise ValueError('Selecciona un profesional de la lista.')
            return next(p for p in app.profesionales if p.id == seleccion[0])

        def editar():
            app.editar_persona('profesional', seleccionado())

        def eliminar():
            app.eliminar_persona('profesional', seleccionado())

        acciones = ttk.Frame(panel)
        acciones.pack(fill='x', pady=12)
        ttk.Button(acciones, text='Editar seleccionado', command=lambda: app.ejecutar(editar)).pack(side='left', padx=(0, 8))
        ttk.Button(acciones, text='Eliminar seleccionado', command=lambda: app.ejecutar(eliminar)).pack(side='left')
        app.actualizar_lista_profesionales = actualizar
        actualizar()
