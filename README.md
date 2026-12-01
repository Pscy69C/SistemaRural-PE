# SistemaRural-PE · UAIN1288P

Proyecto académico de gestión de pacientes, profesionales y citas en Python.

Abre la carpeta [SistemaRural-PE](SistemaRural-PE) en PyCharm y ejecuta [main.py](SistemaRural-PE/main.py). El proyecto está organizado en módulos y guarda los datos localmente en JSON. Consulta la [guía del proyecto](SistemaRural-PE/README.md) para configurar la cuenta maestra y ejecutar las pruebas.

Las cuentas, los datos locales y las claves se excluyen de este repositorio.

El historial Git comienza con una versión base del programa que ya existía. Los commits posteriores registran mejoras realizadas a partir de esa base; no reconstruyen un historial anterior.

## Roles

| Cuenta | Funciones |
|---|---|
| Maestra | Administra profesionales y crea cuentas de secretaria. Conserva acceso a la gestión del establecimiento. |
| Secretaria | Registra, edita y elimina pacientes; agenda y cancela citas; consulta reportes. No administra profesionales ni registra atenciones. |
| Doctor | Consulta únicamente sus citas y los pacientes vinculados; marca sus citas pendientes como atendidas. No modifica pacientes, agenda ni cancela citas. |

La cuenta maestra puede consultar cuántas secretarias hay y registrar nuevas desde **Secretarias**. En **Pacientes** y al agendar una cita se puede buscar por nombre, DNI o CE. Los profesionales pueden desactivarse cuando sus citas pendientes estén resueltas para conservar su historial.

Pruebas de permisos, desde la carpeta SistemaRural-PE: `python3 -m unittest test_roles -v`.
