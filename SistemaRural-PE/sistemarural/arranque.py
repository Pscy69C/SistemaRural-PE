import argparse
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
from .acceso import Acceso
from .servicios import SistemaSalud
from .repositorio import abrir_repositorio
from .login import Login
from .estilo import configurar


def main():
    parser = argparse.ArgumentParser(description='SistemaRural-PE')
    parser.add_argument('--datos', type=Path, default=Path(__file__).resolve().parent.parent / '.datos')
    cuentas = parser.add_mutually_exclusive_group()
    cuentas.add_argument('--recuperar-admin', action='store_true', help='Asignar una contraseña nueva a la cuenta maestra local')
    cuentas.add_argument('--crear-admin', action='store_true', help='Configurar la cuenta maestra inicial desde la terminal')
    opciones = parser.parse_args()
    if opciones.crear_admin or opciones.recuperar_admin:
        from getpass import getpass
        try:
            with abrir_repositorio(opciones.datos) as repo:
                correo = input('Correo de la cuenta maestra: ') if opciones.crear_admin else None
                clave = getpass('Nueva contraseña: ')
                if clave != getpass('Repetir contraseña: '):
                    raise ValueError('Las contraseñas no coinciden.')
                acceso = Acceso(repo)
                if opciones.crear_admin:
                    acceso.crear_maestra(correo, clave)
                else:
                    acceso.recuperar_maestra_local(clave)
                print('Cuenta maestra configurada.')
        except (ValueError, OSError) as error:
            parser.exit(1, f'{error}\n')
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
    except OSError:
        messagebox.showerror('No se pudo iniciar', 'Revisa el acceso a la carpeta de datos.')
    finally:
        if repo:
            repo.cerrar()
        try:
            ventana.destroy()
        except tk.TclError:
            pass
