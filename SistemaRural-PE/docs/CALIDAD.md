# Evidencias para explicar y revisar el código

## Requerimientos implementados

| ID | Necesidad | Evidencia |
|---|---|---|
| RF01 | Permitir acceso al personal autorizado | Acceso.iniciar, SistemaConSesion y pruebas de roles |
| RF02 | Registrar, editar y eliminar pacientes con DNI o CE | SistemaSalud y tests/test_edicion.py |
| RF03 | Administrar profesionales y sus profesiones desde la cuenta maestra | Acceso.registrar_profesional y SistemaConSesion.editar/eliminar |
| RF04 | Agendar sin cruces de paciente o profesional | SistemaSalud.agendar y pruebas de bordes de intervalos |
| RF05 | Cambiar una cita pendiente a atendida o cancelada | SistemaSalud.cambiar_estado y pruebas de transiciones |
| RF06 | Contar citas por estado sin mostrar documentos en reportes | resumir_citas, map y filter |
| RF07 | Conservar los datos entre ejecuciones | SQLite, cifrado Fernet y pruebas de persistencia |

Restricciones: Python 3.10 o superior con Tkinter; SQLite local sin servidor; dependencia de código abierto cryptography; únicamente datos ficticios; operación sin internet tras instalar; claves y base fuera del repositorio público.

Criterios verificables: rechazar un cruce de 10:15 con una cita de 10:00–10:30; aceptar otra desde las 10:30; conservar el login después de migrar una cuenta; rechazar un setter inválido sin modificar el valor anterior. Las pruebas cubren estos comportamientos.

## Comparación de paradigmas

| Paradigma | Ventaja | Desventaja | Aplicación concreta |
|---|---|---|---|
| Orientado a objetos | Reúne datos e invariantes en clases | Exige definir responsabilidades | Persona, Paciente, Profesional, Cita y servicios |
| Funcional | Facilita probar cálculos sin modificar datos | Puede ser menos familiar al empezar | map extrae estados y filter selecciona los que se cuentan |
| Orientado a eventos | Responde a acciones de la interfaz | Los callbacks deben manejar los errores | Botones de registro, agenda, edición y acceso |

Decisión D01: integrar los tres enfoques. Criterios: integridad de datos (RF02–RF04), facilidad de pruebas (RF04–RF06), claridad del código (RF02–RF03) y facilidad de uso (RF01–RF05). Esta elección se mantiene como restricción del diseño; no se reemplaza por un único bloque de instrucciones en la interfaz.

## Encapsulamiento

En [modelos.py](../sistemarural/modelos.py), Persona conserva `__nombre`, `__documento` y `__tipo_documento`. `@property` proporciona el getter; `@nombre.setter` valida al escribir. Profesional usa el mismo mecanismo para `__profesion`.

```python
paciente.nombre = 'Nombre corregido'  # Pasa por el setter.
paciente.nombre = ''                 # Lanza ValueError; conserva el anterior.
```

El ID es de solo lectura. Para cambiar tipo y número juntos se utiliza actualizar_documento: primero valida ambos y después los asigna. La edición en pantalla crea una entidad validada con el mismo ID y la guarda en el repositorio; cambiar una propiedad de un objeto en memoria por sí solo no guarda en SQLite. En Python estos mecanismos organizan el acceso; no son una barrera contra quien controla el proceso.

## Dos principios SOLID

| Principio | Ejemplo comprobable | Beneficio |
|---|---|---|
| Responsabilidad única (SRP) | modelos.py valida entidades; gui.py presenta; servicios.py define reglas; repositorio.py persiste | Una corrección de presentación no obliga a cambiar las reglas de citas |
| Inversión de dependencias (DIP) | servicios.py:11 define Repositorio como Protocol; SistemaSalud:23 recibe ese contrato | Las reglas no crean conexiones SQLite y se pueden verificar con almacenamiento temporal |

DIP se demuestra en SistemaSalud. Acceso todavía usa operaciones SQL del repositorio concreto; no se afirma que toda la aplicación sea independiente de SQLite.

## Cuatro buenas prácticas con ejemplos

1. **Validación centralizada:** Persona.actualizar_documento y los setters rechazan valores inválidos antes de asignarlos (modelos.py:54).
2. **Consultas parametrizadas:** editar_persona utiliza parámetros `?` en vez de concatenar entradas del usuario (repositorio.py:88).
3. **Operaciones atómicas:** transaccion hace BEGIN IMMEDIATE, COMMIT o ROLLBACK; agendar revisa y guarda dentro de ella (servicios.py:57).
4. **Pruebas aisladas:** tests usan bases en memoria o carpetas temporales; no necesitan la cuenta maestra local ni datos reales.

También hay nombres descriptivos, módulos separados y mensajes de error en español.

## Protección de datos implementada

Nombres, documentos, profesión y correos se guardan cifrados con Fernet. Las búsquedas por documento/correo utilizan HMAC; las contraseñas usan PBKDF2-SHA256 con sal aleatoria. El correo se normaliza antes de buscarlo. Las migraciones conservan IDs, sales y hashes existentes y revierten si detectan duplicados.

La migración de correos activa secure_delete para que el correo anterior no permanezca en páginas liberadas de SQLite. No borra copias de respaldo anteriores ni archivos externos. El programa necesita descifrar nombres y correos para mostrarlos a usuarios autenticados.

Permanecen visibles en SQLite los identificadores, las relaciones, los horarios y los estados de las citas. La clave vive en un archivo local protegido, excluido de Git. Quien obtiene base y clave puede descifrar. Estas medidas técnicas no equivalen a una certificación de cumplimiento normativo ni permiten utilizar datos clínicos reales en este prototipo.

## Pruebas y resultados

Ejecutar desde la carpeta del proyecto:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q --junitxml=evidencias/pruebas.xml
```

Se ejecutan las pruebas escritas con unittest mediante pytest, sin reescribirlas. Resultado verificado: **28 pruebas aprobadas**. Archivos: [salida](../evidencias/pruebas.txt) y [JUnit XML](../evidencias/pruebas.xml). Cubren reglas, roles, CRUD, CE, cifrado, migraciones y setters. No se afirma que se haya aplicado TDD; estas pruebas se desarrollaron junto con las mejoras.

## Consecuencias para usuarios

Un cruce de citas puede retrasar la atención y hacer viajar innecesariamente a un paciente. Una edición con ID incorrecto puede vincular información con otra persona. Un borrado sin controles puede perder el historial. Una exposición de documentos o correos puede perjudicar la privacidad. Por eso se validan horarios e identidades, se conserva el historial con citas y se excluyen datos y claves del código público.

La solución beneficia al personal con acceso a una computadora. Una persona sin capacitación o un establecimiento sin electricidad o equipo puede quedar excluido; debe mantenerse un procedimiento de atención alternativo.

## Limitaciones y recomendaciones

- Solo funciona en un equipo; no sincroniza establecimientos ni incluye historias clínicas.
- Las sesiones no caducan automáticamente y no existe recuperación de contraseña.
- La eliminación se bloquea si hay citas, incluso canceladas; no se diseñó archivo clínico definitivo.
- Requiere proteger la computadora, la clave y los respaldos.

Recomendaciones: validar el flujo con la institución elegida antes de usarlo; definir una política de respaldo y recuperación; evaluar autenticación y protección de metadatos antes de una puesta en producción. La revisión normativa debe realizarse aparte.

## Articulación y uso de IA

Se retoman condicionales, bucles, funciones y colecciones. Se practica POO, funciones de orden superior, eventos, pruebas y control de versiones; esto prepara el estudio posterior de bases de datos e ingeniería de software. El equipo debe sustituir esta descripción por los nombres reales de sus cursos y el caso institucional seleccionado.

Codex implementó y verificó; Claude Opus 5.5 revisó el diseño de las mejoras. El equipo debe completar la declaración oficial de uso de IA y entender cada decisión antes de sustentar.

Referencias técnicas: [property en Python](https://docs.python.org/3/library/functions.html#property), [pytest con unittest](https://docs.pytest.org/en/stable/how-to/unittest.html), [Fernet](https://cryptography.io/en/latest/fernet/).
