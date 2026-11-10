# Abrir en PyCharm

1. En PyCharm selecciona **Open / Abrir** y elige esta carpeta `SistemaRural-PE`.
2. Configura un intérprete Python 3.10 o superior, preferiblemente un entorno virtual nuevo.
3. Instala `requirements.txt` cuando PyCharm lo sugiera, o ejecuta en su terminal: `python -m pip install -r requirements.txt`.
4. Abre `main.py` y pulsa **Run / Ejecutar**. También puedes elegir la configuración compartida `SistemaRural`.
5. Para comprobar el código: `python -m unittest discover -s tests -v`.

Python debe incluir Tkinter. Utiliza solo datos ficticios. Consulta README.md para los límites y las instrucciones completas.

En otro equipo, primero crea la cuenta maestra con `python -m sistemarural --crear-admin`. La instalación local actual ya conserva su cuenta. Para las pruebas con pytest instala `requirements-dev.txt`.

Consulta [el recorrido de demostración](docs/DEMOSTRACION.md).
