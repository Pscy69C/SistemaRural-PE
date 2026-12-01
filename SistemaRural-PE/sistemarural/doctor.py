from .estilo import ajustar_ventana
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from .modelos import Estado
from .servicios import LIMA, en_lima


class VistaDoctor(ttk.Frame):
    """Vista clínica: citas propias, sin herramientas administrativas."""
    def __init__(self, ventana, sistema):
        super().__init__(ventana, padding=24)
        self.sistema = sistema
        self.pack(fill='both', expand=True)
        ventana.title('SistemaRural-PE | Atención de pacientes')
        ajustar_ventana(ventana, 860, 560, (620, 400))
        ttk.Label(self, text='Mis citas', style='Titulo.TLabel').pack(anchor='w', pady=(0, 14))
        filtros = ttk.Frame(self)
        filtros.pack(fill='x', pady=(0, 12))
        self.periodo = tk.StringVar(value='Hoy')
        for opcion in ('Hoy', 'Todas'):
            ttk.Radiobutton(filtros, text=opcion, value=opcion, variable=self.periodo,
                            command=self.actualizar).pack(side='left', padx=(0, 16))
        self.total = ttk.Label(filtros)
        self.total.pack(side='right')
        self.tabla = ttk.Treeview(self, columns=('paciente', 'fecha', 'hora', 'estado'), show='headings', selectmode='browse', height=8)
        for columna, titulo in [('paciente', 'Paciente'), ('fecha', 'Fecha'), ('hora', 'Hora (Perú)'), ('estado', 'Estado')]:
            self.tabla.heading(columna, text=titulo)
            self.tabla.column(columna, width=260 if columna == 'paciente' else 135, minwidth=80)
        self.tabla.pack(fill='both', expand=True)
        acciones = ttk.Frame(self)
        acciones.pack(fill='x', pady=16)
        ttk.Button(acciones, text='Marcar como atendida', command=self.atender).pack(side='left', padx=(0, 10))
        ttk.Button(acciones, text='Actualizar citas', command=self.actualizar).pack(side='left')
        self.actualizar()

    def actualizar(self):
        try:
            citas = self.sistema.citas()
            pacientes = {p.id: p.nombre for p in self.sistema.personas('paciente')}
            for fila in self.tabla.get_children():
                self.tabla.delete(fila)
            hoy = datetime.now(LIMA).date()
            visibles = []
            for cita in citas:
                inicio = en_lima(cita['inicio'])
                if self.periodo.get() == 'Todas' or inicio.date() == hoy:
                    visibles.append((inicio, cita))
            total = sum(c['estado'] != Estado.CANCELADA.value for _, c in visibles)
            canceladas = len(visibles) - total
            self.total.config(text=f'Citas: {total}  ·  Canceladas: {canceladas}'
                              if visibles else 'Sin citas para este período')
            for inicio, cita in sorted(visibles, key=lambda fila: fila[0]):
                self.tabla.insert('', 'end', iid=cita['id'], values=(pacientes[cita['paciente']],
                    inicio.strftime('%d/%m/%Y'), inicio.strftime('%H:%M'), cita['estado']))
        except (ValueError, OSError) as error:
            messagebox.showerror('No se pudo actualizar', str(error), parent=self)

    def atender(self):
        try:
            seleccion = self.tabla.selection()
            if not seleccion:
                raise ValueError('Selecciona una cita pendiente.')
            valores = self.tabla.item(seleccion[0], 'values')
            if valores[-1] != Estado.PENDIENTE.value:
                raise ValueError('Selecciona una cita pendiente.')
            paciente, fecha, hora, _ = valores
            if not messagebox.askyesno('Confirmar atención',
                                       f'¿Marcar como atendida la cita de {paciente} del {fecha} a las {hora}?',
                                       parent=self):
                return
            self.sistema.cambiar_estado(seleccion[0], 'atendida')
            self.actualizar()
        except (ValueError, OSError) as error:
            messagebox.showerror('No se pudo registrar la atención', str(error), parent=self)
