import tkinter as tk
from tkinter import ttk


FONDO = '#eef2f6'
AZUL = '#142d4e'


def _superficie(ventana, relleno, borde, radio=9):
    """Crea una imagen que ttk estira sin deformar sus esquinas."""
    lado = radio * 2 + 1
    imagen = tk.PhotoImage(master=ventana, width=lado, height=lado)
    for y in range(lado):
        for x in range(lado):
            dx = max(radio - x - 0.5, x - radio - 0.5, 0)
            dy = max(radio - y - 0.5, y - radio - 0.5, 0)
            distancia = dx * dx + dy * dy
            if distancia <= radio * radio:
                imagen.put(borde if distancia >= (radio - 1) ** 2 else relleno, (x, y))
    return imagen


def _controles_redondeados(ventana, estilo):
    if hasattr(ventana, '_imagenes_estilo'):
        return
    imagenes = ventana._imagenes_estilo = []
    def aplicar(control, colores, estados, radio=9):
        imagenes_control = [_superficie(ventana, *color, radio) for color in colores]
        imagenes.extend(imagenes_control)
        elemento = 'SistemaRural.' + control
        estilo.element_create(elemento, 'image', imagenes_control[0],
                              *[(*estado, imagen) for estado, imagen in zip(estados, imagenes_control[1:])],
                              border=radio, padding=1, sticky='nswe')
        original = estilo.layout(control)
        _, opciones = original[-1]
        estilo.layout(control, [(elemento, opciones)])

    campos = [('white', '#c2cfdd'), ('#e8eef5', '#c2cfdd'), ('white', '#4d81b5')]
    aplicar('TEntry', campos, [('disabled',), ('focus',)], radio=8)
    aplicar('TNotebook.Tab', [(FONDO, FONDO), ('#dbe8f5', '#dbe8f5'), ('#e6edf5', '#e6edf5')],
            [('selected',), ('active',)])


def configurar(ventana):
    ventana.configure(bg=FONDO)
    estilo = ttk.Style(ventana)
    estilo.theme_use('clam')
    estilo.configure('.', font=('Helvetica', 12), background=FONDO, foreground='#20334b')
    estilo.configure('Tarjeta.TFrame', background='white')
    estilo.configure('TLabel', padding=(0, 1))
    estilo.configure('Titulo.TLabel', font=('Helvetica', 25, 'bold'), foreground=AZUL)
    estilo.configure('Subtitulo.TLabel', foreground='#5c6e82', font=('Helvetica', 11))
    estilo.configure('TButton', padding=(15, 8), foreground=AZUL, background='#dbe8f5',
                     borderwidth=1, bordercolor='#c2cfdd', lightcolor='#dbe8f5',
                     darkcolor='#dbe8f5', relief='flat')
    estilo.map('TButton', foreground=[('disabled', '#5c6e82'), ('!disabled', AZUL)],
               background=[('pressed', '#cadcf0'), ('active', '#e6edf5')],
               bordercolor=[('focus', '#4d81b5')])
    estilo.configure('TEntry', padding=(10, 7), fieldbackground='white')
    estilo.configure('TCombobox', padding=(10, 7), fieldbackground='white',
                     background='white', arrowcolor=AZUL, bordercolor='#c2cfdd',
                     lightcolor='white', darkcolor='white')
    estilo.map('TCombobox', fieldbackground=[('readonly', 'white')],
               selectbackground=[('readonly', 'white')], selectforeground=[('readonly', '#20334b')])
    estilo.configure('TNotebook', borderwidth=0, tabmargins=(0, 3, 0, 7))
    estilo.configure('TNotebook.Tab', padding=(15, 8))
    estilo.map('TNotebook.Tab', foreground=[('selected', AZUL)])
    estilo.configure('Treeview', rowheight=34, fieldbackground='white', background='white',
                     foreground='#20334b', borderwidth=0, bordercolor='#dbe4ee')
    estilo.configure('Treeview.Heading', font=('Helvetica', 11, 'bold'), padding=9,
                     background='#e4ebf3', borderwidth=0, bordercolor='#e4ebf3',
                     lightcolor='#e4ebf3', darkcolor='#e4ebf3')
    estilo.map('Treeview', background=[('selected', '#d8e8f7')], foreground=[('selected', AZUL)])
    _controles_redondeados(ventana, estilo)


def ajustar_ventana(ventana, ancho, alto, minimo):
    """Centra la ventana con espacio para la barra de menú y el Dock."""
    pantalla_ancho = ventana.winfo_screenwidth()
    pantalla_alto = ventana.winfo_screenheight()
    ancho = min(ancho, pantalla_ancho - 40)
    alto = min(alto, pantalla_alto - 100)
    ventana.minsize(min(ancho, minimo[0]), min(alto, minimo[1]))
    ventana.geometry(f'{ancho}x{alto}+{(pantalla_ancho-ancho)//2}+{(pantalla_alto-alto)//2}')
