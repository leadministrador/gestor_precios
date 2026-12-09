# Gestor de Actualización de Precios

Trabajo Final · Programación 1 · ISTEA · Carrera: Programación
Autor: **Leandro Lencina** · Profesor: Juan Pablo Sosa

## ¿Qué problema resuelve?

En un comercio los precios cambian seguido. Este programa anota cada cambio de
precio pendiente (producto, precio actual, precio nuevo, prioridad y motivo),
muestra cuánto sube en porcentaje y permite marcarlo como aplicado cuando ya se
cambió en el local. Todo queda guardado en una base de datos, así no se pierde
nada al cerrar el programa.

## Qué hace

| Opción | Acción |
|---|---|
| 1 | Agregar una actualización (valida producto, precios mayores que 0 y prioridad) |
| 2 | Listar todas, con la variación en % |
| 3 | Listar por prioridad (alta / media / baja), cada una con su color |
| 4 | Marcar una actualización como aplicada |
| 5 | Eliminar una actualización por ID |
| 6 | Exportar todo a `precios.csv` (escribe un archivo) |
| 7 | Importar desde un CSV, por ejemplo `nuevos.csv` (lee un archivo y valida cada fila) |
| 0 | Salir |

## Estructura del proyecto

```
gestor_precios/
├── main.py            # Programa principal: menú y datos del usuario
├── precios.py         # Módulo propio: base de datos, validaciones y registro
├── requirements.txt   # Dependencias con su versión exacta
├── README.md          # Este archivo
├── nuevos.csv         # Ejemplo para importar (opción 7)
├── .gitignore         # Lo que no se sube a GitHub (venv, base, log, csv exportado)
├── precios.db         # Base SQLite (se crea sola al ejecutar)
├── registro.log       # Registro de acciones y errores (se crea solo)
└── precios.csv        # Exportación (se crea con la opción 6)
```

Todos los archivos se crean en la carpeta del proyecto, aunque el programa
se ejecute desde otra carpeta: las rutas se arman con `os.path.join()` a
partir de `__file__`.

## Formato del CSV para importar

La primera fila lleva los títulos. `motivo` es opcional.

```
producto,precio_actual,precio_nuevo,prioridad,motivo
Yerba 1kg,4500,5200,alta,Aumento del proveedor
```

Las filas con datos inválidos (precio que no es número, prioridad distinta de
alta/media/baja, producto vacío) no se cargan y quedan anotadas en
`registro.log`.

## Módulos usados

| Módulo | Tipo | Para qué |
|---|---|---|
| `sqlalchemy` | externo | guardar los datos en una base SQLite usando clases (ORM) |
| `colorama` | externo | colores en la consola (funciona también en Windows) |
| `precios` | **propio** | toda la lógica del programa |
| `logging` | de Python | registrar acciones y errores en `registro.log` |
| `csv` | de Python | leer y escribir archivos CSV |
| `os` | de Python | armar rutas que funcionan en Windows y Linux |

## Instalación (con entorno virtual)

**Windows**

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**Linux / macOS**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Uso

```bash
python main.py
```

Ejemplo de lo que muestra la opción 2:

```
[ID 1] Yerba 1 kg
  Precio: $1,500.00 -> $1,800.50 (+20.0 %)
  Prioridad: alta · Estado: pendiente
  Motivo: aumento proveedor
```

Para salir del entorno virtual: `deactivate`.

## Buenas prácticas aplicadas

- **PEP 8**: revisado con `flake8` (sin errores).
- **PEP 257**: docstrings en módulos, clases y funciones, revisados con `pydocstyle`.
- **Zen de Python**: "Los errores nunca deberían pasar silenciosamente": cada
  error se muestra al usuario y queda en `registro.log`.
- **Modularización**: `main.py` habla con el usuario y `precios.py` hace el trabajo.
- **Entorno virtual + requirements.txt**: cualquiera instala lo mismo, en la misma versión.
