# SistemaRural-PE

Programa académico para registrar personas ficticias, organizar citas y consultar sus totales. Funciona en la computadora, sin internet después de instalar sus dependencias.

## Ejecutar en PyCharm

Abre esta carpeta y ejecuta `main.py`. El entorno local `.venv` ya tiene instalada la dependencia. En otro equipo, configura Python 3.10 o superior con Tkinter e instala:

```sh
python -m pip install -r requirements.txt
```

## Usar el programa

1. **Acceso:** inicia sesión con tu cuenta. La cuenta maestra local ya está configurada con las credenciales indicadas por el usuario.
2. **Profesionales (solo cuenta maestra):** registra nombre, documento ficticio, profesión, correo y contraseña. El profesional podrá iniciar sesión con esa cuenta. La profesión es obligatoria para nuevos registros y aparece al elegir al profesional en la agenda.
3. **Pacientes:** registra al paciente con nombre y documento ficticios. Elige DNI o CE. DNI: ocho dígitos. CE: de 9 a 12 caracteres alfanuméricos (regla de esta demostración, no validación oficial). No se repite el mismo tipo y número de documento.
4. **Agenda:** selecciona ambos, escribe la fecha futura como `25/12/2026` y la hora por separado como `14:30` (2:30 p. m.) y una duración de 5 a 120 minutos. Pulsa **Agendar cita**.
5. Selecciona una cita para marcarla **atendida** o **cancelarla**. Estos cambios son definitivos. Cancelar libera el horario.
6. **Reportes:** consulta cuántas citas hay en cada estado, incluyendo todas las fechas.

No se permiten citas que se crucen para el mismo paciente o profesional. Los horarios corresponden a Lima.

## Entender el código

| Archivo | Función |
|---|---|
| `main.py` | Inicia el programa. |
| `sistemarural/__main__.py` | Conecta la ventana, las reglas y el almacenamiento. |
| `sistemarural/gui.py` | Muestra los campos y responde a los botones. |
| `sistemarural/modelos.py` | Define Persona, Paciente, Profesional y Cita. |
| `sistemarural/servicios.py` | Valida registros, evita cruces y cuenta las citas. |
| `sistemarural/repositorio.py` | Guarda y recupera los datos en SQLite. |
| `tests/test_sistema.py` | Comprueba el funcionamiento. |

El recorrido es: **botón → servicio → repositorio → datos guardados**.

- **Objetos:** las clases representan personas y citas. Paciente y Profesional heredan de Persona. Persona y Profesional utilizan atributos privados y getters/setters mediante propiedades validadas. El ID es de solo lectura; Cita sigue siendo inmutable.
- **Funciones:** `map` obtiene los estados y `filter` selecciona los que se cuentan en el reporte.
- **Eventos:** pulsar un botón ejecuta una función de la interfaz. `partial` prepara una función con sus argumentos, sin ejecutarla todavía.
- **Factory:** crea el tipo correcto de persona. **Repository:** separa el almacenamiento de las reglas del programa.

La interfaz está dividida en métodos pequeños: crear cada pestaña, registrar, agendar y actualizar cada lista. El servicio concentra las reglas para no repetirlas en los botones.

## Datos locales

Los datos se guardan en `.datos/sistema.sqlite`. Los nombres y documentos se cifran usando `.datos/local.key`; los horarios, estados e identificadores permanecen visibles en la base. Conserva ambos archivos en un respaldo privado y no publiques la clave. Sin ella no se recuperan los campos cifrados.

Usa solo datos ficticios. Es un prototipo local con inicio de sesión, sin historias clínicas; no acredita cumplimiento legal. Un mismo documento no puede registrarse en dos roles.

## Pruebas

```sh
python -m unittest discover -s tests -v
```

Las pruebas comprueban registros, duplicados, cifrado, cruces de citas, cancelaciones, reportes y persistencia.

## Entrega del curso

El UML y las evidencias técnicas están en docs/ y evidencias/. El informe final, las diapositivas y la declaración oficial de IA se preparan a partir de estas evidencias. El historial empieza con la versión existente y continúa con mejoras reales, sin recrear fechas ni etapas pasadas.

Codex implementó el programa y consultó a Claude Opus 5.5 para revisar el diseño y su simplificación. Referencia de cifrado: https://cryptography.io/en/latest/fernet/

## Cuentas y permisos

La cuenta maestra crea profesionales. Las cuentas profesionales pueden registrar pacientes y gestionar la agenda y los reportes del establecimiento. Cerrar sesión revoca el acceso de esa sesión. Tras cinco intentos fallidos, ese correo queda bloqueado durante un minuto en el proceso actual.

Las contraseñas se guardan con PBKDF2-SHA256 y sal aleatoria, nunca en texto plano. Las cuentas están en la base local excluida de Git y del ZIP. El correo de acceso se almacena cifrado y se busca mediante una huella HMAC. No hay recuperación de contraseñas ni vencimiento automático de sesión. El control de acceso de esta aplicación local no protege frente a alguien con control del equipo y de sus archivos.

En una instalación nueva sin cuentas, ejecuta `python -m sistemarural --crear-admin` desde la terminal e introduce las credenciales de la cuenta maestra. No sobrescribe una cuenta maestra existente.

## Editar y eliminar

En **Pacientes**, selecciona un registro y pulsa **Editar seleccionado** o **Eliminar seleccionado**. En **Profesionales → Profesionales registrados**, la cuenta maestra dispone de los mismos botones. Se puede cambiar nombre, tipo y número de documento, y profesión. Las cuentas conservan su correo y contraseña al editar los datos personales.

Eliminar solicita confirmación. Si hay citas vinculadas, el sistema impide borrar para conservar el historial, incluso si están canceladas. Eliminar un profesional sin citas también elimina su cuenta y revoca su acceso. Los documentos anteriores se interpretan como DNI.

## Material para la sustentación

- [Diagrama UML](docs/UML.md).
- [Requerimientos, paradigmas, SOLID y calidad](docs/CALIDAD.md).
- [Resultados de pruebas](evidencias/pruebas.txt).

Para ejecutar las pruebas con pytest: `python -m pip install -r requirements-dev.txt` y `python -m pytest -q`.
