# SistemaRural-PE

Abre esta carpeta como proyecto de PyCharm con Python 3.10 o superior y Tkinter. Ejecuta `main.py` con la configuración **SistemaRural**.

| Archivo | Responsabilidad |
|---|---|
| modelos.py | Clases de personas y citas y validación de sus datos |
| servicios.py | Reglas de las citas y reportes |
| acceso.py | Sesiones y permisos de maestra, secretaria y doctor |
| repositorio.py | Lectura y escritura de JSON |
| login.py | Pantalla de acceso y creación de cuentas |
| gestion.py | Pacientes, agenda y reportes |
| doctor.py | Citas propias con filtros Hoy y Todas en hora de Perú |
| estilo.py | Apariencia de las ventanas |
| arranque.py | Conexión entre los componentes |

Para exponer, muestra `main.py`, sigue con los permisos en `acceso.py` y termina con el filtro del doctor en `doctor.py`. Ejecuta las pruebas con `python3 -m unittest test_roles -v`.

La instalación original usa `.datos/datos.json`. En una copia nueva, crea una cuenta maestra con `python3 main.py --crear-admin`.

## Contraseñas y recuperación de datos

- La cuenta maestra puede asignar una contraseña nueva a profesionales y secretarias desde **Contraseñas**, usando el correo registrado. Se conserva la cuenta y su historial.
- Si olvidas la contraseña maestra, cierra SistemaRural-PE. Desde el terminal de PyCharm, en la carpeta del proyecto y con el mismo usuario del equipo que administra los archivos, ejecuta `python3 main.py --recuperar-admin`. El comando conserva el correo y los datos.
- En **Agenda**, selecciona una cita pendiente y pulsa **Reprogramar cita** para cambiar su fecha, hora o duración.
- El programa admite una ventana por carpeta de datos. Guarda la versión previa en `.datos/datos.anterior.json`. Para recuperarla, cierra el programa, conserva aparte el archivo dañado y copia `datos.anterior.json` como `datos.json`. Esa copia puede carecer del último cambio. Los archivos contienen datos personales y deben mantenerse en una carpeta privada.
