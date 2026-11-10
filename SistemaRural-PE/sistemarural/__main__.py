"""Ejecutar con python -m sistemarural."""
import argparse
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
from .login import Login
from .acceso import Acceso
from .estilo import configurar
from .repositorio import abrir_repositorio
from .servicios import SistemaSalud


def main():
    parser = argparse.ArgumentParser(description='SistemaRural-PE: datos ficticios exclusivamente')
    parser.add_argument('--datos', type=Path, default=Path(__file__).resolve().parent.parent / '.datos')
    parser.add_argument('--crear-admin', action='store_true', help='Configurar la cuenta maestra inicial desde la terminal')
    opciones = parser.parse_args()
    if opciones.crear_admin:
        from getpass import getpass
        repo = abrir_repositorio(opciones.datos)
        try:
            correo = input('Correo de la cuenta maestra: ')
            clave = getpass('Contraseña: ')
            if clave != getpass('Repetir contraseña: '):
                raise ValueError('Las contraseñas no coinciden.')
            Acceso(repo).crear_maestra(correo, clave)
            print('Cuenta maestra configurada.')
        finally:
            repo.cerrar()
        return
    ventana = tk.Tk()
    ventana.withdraw()
    repo = None
    try:
        repo = abrir_repositorio(opciones.datos)
        configurar(ventana)
        Login(ventana, SistemaSalud(repo), Acceso(repo))
        ventana.deiconify()
        ventana.mainloop()
    except ValueError as error:
        messagebox.showerror('No se pudo iniciar', str(error))
    finally:
        if repo:
            repo.cerrar()
        try:
            ventana.destroy()
        except tk.TclError:
            pass


if __name__ == '__main__':
    main()
