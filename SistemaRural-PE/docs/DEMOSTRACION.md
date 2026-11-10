# Recorrido breve para demostrar el programa

## Primera instalación en otra computadora

1. Abre `SistemaRural-PE` en PyCharm.
2. Configura Python 3.10 o superior con Tkinter y un entorno virtual.
3. Instala `requirements-dev.txt`.
4. Desde la terminal del proyecto ejecuta `python -m sistemarural --crear-admin` e introduce el correo y contraseña de la cuenta maestra. No se incluyen credenciales en la descarga pública.
5. Ejecuta `main.py`.

La instalación local del usuario conserva su cuenta maestra anterior: no debe crearla de nuevo.

## Mostrar el funcionamiento

Utiliza nombres y documentos inventados. No uses registros reales en la exposición.

1. Entra con la cuenta maestra.
2. En Profesionales, crea un profesional con profesión, documento y acceso ficticios. Por ejemplo, un documento `00000002` y un correo del dominio reservado `example.test`.
3. En Pacientes, registra un paciente ficticio con DNI `00000001`, o CE `AB1234567`.
4. En Agenda, selecciona ambos. Escribe una fecha futura con día/mes/año y una hora en formato de 24 horas. Programa 30 minutos.
5. Intenta agendar otra cita que comience 15 minutos después con el mismo paciente o profesional. Explica el rechazo por cruce de horarios.
6. Marca la cita atendida y muestra el reporte.
7. Edita el nombre del paciente y comprueba que la cita sigue vinculada a su ID.
8. Explica que eliminar solicita confirmación y que una persona con citas no se elimina para conservar el historial. No borres datos durante una demostración si no es necesario.
9. Cierra sesión. Entra con la cuenta del profesional y comprueba que no aparece la administración de profesionales.
10. Ejecuta `python -m pytest -q` para mostrar los resultados reales de las pruebas.

## Explicación oral del código

> La ventana recoge los datos. El servicio revisa las reglas. El repositorio cifra y guarda. Las clases representan personas y citas. El reporte usa map y filter. Las pruebas comprueban que los datos inválidos y los cruces de horarios se rechacen.

## Respuestas que debes poder explicar

- ¿Por qué herencia? Paciente y Profesional comparten los datos de Persona.
- ¿Por qué getters/setters? Validan los cambios antes de modificar atributos privados.
- ¿Por qué conservar el ID al editar? Las citas se vinculan mediante ese identificador.
- ¿Por qué una transacción? Revisar y guardar la reserva debe ser una sola operación.
- ¿Por qué cifrado y hash son distintos? Los datos visibles se descifran cuando corresponde; las contraseñas se verifican mediante un resumen, no se recuperan.
- ¿Qué demuestra SOLID? Responsabilidades separadas y reglas de citas dependientes del contrato del repositorio.
- ¿Qué falta para uso real? Evaluación institucional y normativa, protección del equipo, respaldos y mayores controles de acceso.

## Material que el equipo prepara aparte

El informe final de hasta 15 páginas, la presentación de hasta 10 diapositivas (sin portada/referencias) y la declaración oficial de uso de IA. Deben adaptarse al establecimiento elegido y al formato del docente; los archivos de docs/ son material técnico de apoyo, no sustituyen esos entregables.
