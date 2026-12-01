"""Búsqueda y selección de especialidades en los formularios."""
import tkinter as tk
import unicodedata
from tkinter import ttk

from .especialidades import AREAS_MEDICAS, separar_especialidades
from .estilo import AZUL


class SelectorEspecialidades(ttk.Frame):
    def __init__(self, panel, valor=''):
        super().__init__(panel)
        self.pack(fill='x', pady=(0, 5))
        ttk.Label(self, text='Buscar especialidad', font=('', 12, 'bold')).pack(anchor='w')
        self.busqueda = tk.StringVar(master=self)
        self.opcion = ttk.Entry(self, textvariable=self.busqueda, width=22)
        self.opcion.pack(fill='x', pady=(4, 5))
        self.resultados = self.crear_lista(3, 'Agregar', self.agregar)
        self.estado = ttk.Label(self)
        self.estado.pack(anchor='w')
        self.contador = ttk.Label(self)
        self.contador.pack(anchor='w', pady=(6, 2))
        self.lista = self.crear_lista(2, 'Quitar', self.quitar)
        for especialidad in separar_especialidades(valor):
            self.lista.insert('end', especialidad)
        self.busqueda.trace_add('write', self.filtrar)
        self.opcion.bind('<Down>', self.bajar)
        self.opcion.bind('<Return>', self.confirmar_busqueda)
        self.resultados.bind('<Return>', self.agregar_evento)
        self.resultados.bind('<Double-Button-1>', self.agregar_evento)
        self.lista.bind('<Delete>', self.quitar)
        self.actualizar_seleccion()
        self.filtrar()

    def crear_lista(self, alto, texto, accion):
        fila = ttk.Frame(self)
        fila.pack(fill='x')
        ttk.Button(fila, text=texto, command=accion, width=8).pack(side='right', padx=(8, 0))
        barra = ttk.Scrollbar(fila, orient='vertical')
        barra.pack(side='right', fill='y')
        lista = tk.Listbox(fila, height=alto, width=22, exportselection=False,
                           background='white', foreground=AZUL, selectbackground=AZUL,
                           selectforeground='white', relief='flat',
                           yscrollcommand=barra.set)
        lista.pack(side='left', fill='x', expand=True)
        barra.configure(command=lista.yview)
        return lista

    @staticmethod
    def normalizar(texto):
        return ''.join(c for c in unicodedata.normalize('NFD', texto.casefold())
                       if not unicodedata.combining(c)).strip()

    def filtrar(self, *_):
        consulta = self.normalizar(self.busqueda.get())
        seleccionadas = self.lista.get(0, 'end')
        self.resultados.delete(0, 'end')
        for area in AREAS_MEDICAS:
            if area not in seleccionadas and consulta in self.normalizar(area):
                self.resultados.insert('end', area)
        self.estado.configure(text='' if self.resultados.size() else 'Sin coincidencias')
        if self.resultados.size():
            self.resultados.selection_set(0)
            self.resultados.activate(0)

    def bajar(self, _evento):
        if self.resultados.size():
            self.resultados.focus_set()
        return 'break'

    def confirmar_busqueda(self, evento):
        if self.busqueda.get().strip() and self.resultados.size() == 1:
            return self.agregar_evento(evento)
        return self.bajar(evento)

    def agregar_evento(self, _evento):
        self.agregar()
        return 'break'

    def agregar(self):
        seleccion = self.resultados.curselection()
        if seleccion:
            self.lista.insert('end', self.resultados.get(seleccion[0]))
            self.lista.see('end')
            self.actualizar_seleccion()
            self.busqueda.set('')
            self.opcion.focus_set()

    def quitar(self, _evento=None):
        for indice in reversed(self.lista.curselection()):
            self.lista.delete(indice)
        self.actualizar_seleccion()
        self.filtrar()
        return 'break'

    def actualizar_seleccion(self):
        self.contador.configure(text=f'Seleccionadas · {self.lista.size()}')

    def get(self):
        return '; '.join(self.lista.get(0, 'end'))

    def limpiar(self):
        self.lista.delete(0, 'end')
        self.actualizar_seleccion()
        self.busqueda.set('')
