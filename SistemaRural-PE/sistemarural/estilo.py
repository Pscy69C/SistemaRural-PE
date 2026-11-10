"""Estilo común: azul institucional, fondos claros y controles legibles."""
from tkinter import ttk

FONDO = '#eef2f6'
AZUL = '#142d4e'


def configurar(ventana):
    ventana.configure(bg=FONDO)
    estilo = ttk.Style(ventana)
    estilo.theme_use('clam')
    estilo.configure('.', font=('Helvetica', 12), background=FONDO, foreground='#20334b')
    estilo.configure('TFrame', background=FONDO)
    estilo.configure('Tarjeta.TFrame', background='white')
    estilo.configure('TLabel', background=FONDO, padding=(0, 1))
    estilo.configure('Titulo.TLabel', font=('Helvetica', 25, 'bold'), foreground=AZUL)
    estilo.configure('Subtitulo.TLabel', foreground='#5c6e82', font=('Helvetica', 11))
    estilo.configure('TButton', padding=(16, 9), background=AZUL, foreground='white', borderwidth=0)
    estilo.map('TButton', background=[('active', '#24517c'), ('disabled', '#acb7c4')])
    estilo.configure('TEntry', padding=5, fieldbackground='white', foreground='#20334b')
    estilo.configure('TCombobox', padding=5, fieldbackground='white', foreground='#20334b')
    estilo.map('TCombobox', fieldbackground=[('readonly', 'white')], selectbackground=[('readonly', '#dce8f5')], selectforeground=[('readonly', '#20334b')])
    estilo.configure('TNotebook', borderwidth=0)
    estilo.configure('TNotebook.Tab', padding=(22, 9), background='#dce4ee')
    estilo.map('TNotebook.Tab', background=[('selected', AZUL)], foreground=[('selected', 'white')])
    estilo.configure('Treeview', rowheight=34, fieldbackground='white', background='white', foreground='#20334b', borderwidth=0)
    estilo.configure('Treeview.Heading', font=('Helvetica', 11, 'bold'), padding=10, background='#dce4ee')
    estilo.map('Treeview', background=[('selected', '#d8e8f7')], foreground=[('selected', AZUL)])
