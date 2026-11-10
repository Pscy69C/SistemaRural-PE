# Diseño de clases

El diagrama representa el código actual. Las operaciones de persistencia enumeradas en el contrato también están implementadas por RepositorioSQLite.

```mermaid
classDiagram
    direction TB
    class Persona {
        -str __id
        -str __nombre
        -str __documento
        -str __tipo_documento
        +id getter
        +nombre getter_setter
        +documento getter_setter
        +tipo_documento getter_setter
        +actualizar_documento(tipo, numero)
    }
    class Paciente
    class Profesional {
        -str __profesion
        +profesion getter_setter
    }
    class PersonaFactory {
        <<Factory>>
        +crear(tipo, identificador, nombre, documento, profesion, tipo_documento)$
    }
    class Cita {
        +str id
        +str paciente_id
        +str profesional_id
        +datetime inicio
        +datetime fin
        +Estado estado
    }
    class Estado {
        <<enumeration>>
        PENDIENTE
        ATENDIDA
        CANCELADA
    }
    class Repositorio {
        <<Protocol>>
        +guardar_persona(tipo, persona)
        +editar_persona(tipo, persona)
        +eliminar_persona(tipo, identificador)
        +personas(tipo)
        +filas_citas()
        +insertar_cita(cita)
        +cambiar_estado(identificador, estado)
        +transaccion()
    }
    class RepositorioSQLite {
        <<Repository>>
        -Connection _db
        -Fernet _cifrado
        -bytes _indice
        +cifrar_persona(tipo, persona)
        +cifrar_correo(correo)
        +descifrar_correo(dato)
        +huella_correo(correo)
        +migrar_documentos()
        +cerrar()
    }
    class SistemaSalud {
        -Repositorio _repo
        +registrar(tipo, nombre, documento, profesion, tipo_documento)
        +editar(tipo, identificador, nombre, documento, profesion, tipo_documento)
        +eliminar(tipo, identificador)
        +personas(tipo)
        +citas()
        +agendar(paciente, profesional, fecha, minutos)
        +cambiar_estado(identificador, nuevo)
        +reporte()
    }
    class Acceso {
        +RepositorioSQLite repo
        -dict _sesiones
        -dict _intentos
        +crear_maestra(correo, clave)
        +iniciar(correo, clave)
        +usuario(token)
        +exigir_maestra(token)
        +cerrar(token)
        +registrar_profesional(token, sistema, nombre, documento, correo, clave, profesion, tipo_documento)
    }
    class SistemaConSesion {
        -SistemaSalud _sistema
        -Acceso _acceso
        -str _token
        +registrar(tipo, nombre, documento, tipo_documento)
        +editar(tipo, identificador, nombre, documento, profesion, tipo_documento)
        +eliminar(tipo, identificador)
        +personas(tipo)
        +citas()
        +agendar(argumentos)
        +cambiar_estado(argumentos)
        +reporte()
    }
    class Login {
        +Entry correo
        +Entry clave
        +entrar()
        +crear_formulario(panel, app, token)
        +crear_listado(panel, app)
    }
    class Aplicacion {
        +SistemaConSesion sistema
        +Notebook panel
        +crear_personas(panel)
        +crear_agenda(panel)
        +crear_reportes(panel)
        +registrar()
        +editar_persona(tipo, persona)
        +eliminar_persona(tipo, persona)
        +agendar()
        +refrescar()
        +ejecutar(accion)
    }
    class Notebook {
        <<ttk>>
        +add(panel, text)
        +select(panel)
    }
    Persona <|-- Paciente
    Persona <|-- Profesional
    PersonaFactory ..> Paciente : crea
    PersonaFactory ..> Profesional : crea
    Paciente "1" <-- "0..*" Cita : paciente_id
    Profesional "1" <-- "0..*" Cita : profesional_id
    Cita --> Estado
    Repositorio <|.. RepositorioSQLite : contrato estructural
    SistemaSalud o-- Repositorio : recibido al construir
    SistemaSalud ..> PersonaFactory
    SistemaSalud ..> Cita : crea
    Acceso o-- RepositorioSQLite
    SistemaConSesion o-- SistemaSalud
    SistemaConSesion o-- Acceso
    Aplicacion o-- SistemaConSesion
    Aplicacion *-- Notebook : crea y contiene
    Login o-- Acceso
    Login o-- SistemaSalud
    Login ..> Aplicacion : crea al autenticar
```

## Relaciones y decisiones

1. **Herencia:** Paciente y Profesional reutilizan identidad, nombre y documento de Persona. Profesional añade profesión.
2. **Asociación:** cada Cita se vincula a un paciente y un profesional mediante identificadores; SQLite comprueba las claves foráneas. No son referencias Python directas.
3. **Agregación:** SistemaSalud recibe su repositorio. No lo crea ni decide cuándo cerrarlo. El arranque controla ese ciclo de vida.
4. **Composición:** Aplicacion crea y contiene el Notebook de pestañas; al destruir la aplicación se destruyen sus widgets hijos.
5. **Dependencia:** el servicio utiliza PersonaFactory para crear el tipo correcto de persona.
6. **Realización estructural:** RepositorioSQLite ofrece las operaciones del Protocol Repositorio sin heredar explícitamente de él.

## Patrones

- **Factory (fábrica simple):** PersonaFactory centraliza la construcción de Paciente y Profesional. Evita duplicar la selección de clase en registro y lectura desde SQLite. Es una fábrica simple, no se presenta como Factory Method con subclases creadoras.
- **Repository:** RepositorioSQLite concentra la persistencia; SistemaSalud consume un contrato. Así se pueden probar las reglas con una base temporal sin abrir la interfaz.

No se agregó Singleton porque la conexión se pasa explícitamente entre componentes y su uso global dificultaría las pruebas.

La composición dibujada corresponde a widgets de la interfaz. Las citas persisten independientemente de esa ventana; por eso no se dibujan como composición de Aplicacion.

El archivo editable es [clases.mmd](clases.mmd). GitHub representa el bloque Mermaid de esta página. Puede copiarse a una herramienta compatible con Mermaid para exportarlo.
