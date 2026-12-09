"""Módulo propio: guarda y maneja las actualizaciones de precios.

Usa SQLAlchemy (módulo externo) para guardar los datos en una base
SQLite (archivo precios.db), el módulo logging para registrar cada
acción en registro.log y el módulo csv para exportar e importar
archivos .csv (tablas guardadas como texto).

Toda la lógica vive acá; main.py solo habla con el usuario.
Así cada archivo tiene una sola responsabilidad.
"""

import csv
import logging
import os

from sqlalchemy import String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

# Carpeta donde está este archivo: así los archivos se crean siempre en el
# proyecto, sin importar desde qué carpeta se ejecute el programa.
CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA_DB = os.path.join(CARPETA, "precios.db")
RUTA_LOG = os.path.join(CARPETA, "registro.log")
PRIORIDADES = ("alta", "media", "baja")
COLUMNAS_CSV = ["producto", "precio_actual", "precio_nuevo", "prioridad",
                "estado", "motivo"]

logging.basicConfig(
    filename=RUTA_LOG,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8",
)
motor = create_engine(f"sqlite:///{RUTA_DB}")


class Base(DeclarativeBase):
    """Clase base de la que heredan las tablas."""


class Actualizacion(Base):
    """Un cambio de precio pendiente o aplicado (una fila de la tabla)."""

    __tablename__ = "actualizaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    producto: Mapped[str] = mapped_column(String(80))
    precio_actual: Mapped[float]
    precio_nuevo: Mapped[float]
    prioridad: Mapped[str] = mapped_column(String(5))
    estado: Mapped[str] = mapped_column(String(10), default="pendiente")
    motivo: Mapped[str] = mapped_column(String(200), default="")

    @property
    def variacion(self) -> float:
        """Devuelve cuánto cambia el precio, en porcentaje."""
        sube = self.precio_nuevo - self.precio_actual
        return sube / self.precio_actual * 100


def iniciar_base() -> None:
    """Crea la tabla si todavía no existe."""
    Base.metadata.create_all(motor)


def validar(producto: str, precio_actual: float, precio_nuevo: float,
            prioridad: str) -> None:
    """Revisa los datos antes de guardarlos.

    Raises:
        ValueError: si el producto está vacío, algún precio no es
            mayor que 0 o la prioridad no es alta, media o baja.
    """
    if not producto.strip():
        raise ValueError("El producto no puede estar vacío.")
    if precio_actual <= 0 or precio_nuevo <= 0:
        raise ValueError("Los precios tienen que ser mayores que 0.")
    if prioridad not in PRIORIDADES:
        raise ValueError("La prioridad tiene que ser alta, media o baja.")


def agregar(producto: str, precio_actual: float, precio_nuevo: float,
            prioridad: str, motivo: str = "") -> int:
    """Guarda una actualización nueva.

    Args:
        producto: nombre del producto.
        precio_actual: precio de hoy.
        precio_nuevo: precio que hay que aplicar.
        prioridad: "alta", "media" o "baja".
        motivo: por qué cambia el precio (opcional).

    Returns:
        El ID que la base le asignó.

    Raises:
        ValueError: si algún dato no es válido (ver validar).
    """
    validar(producto, precio_actual, precio_nuevo, prioridad)
    with Session(motor) as sesion:
        nueva = Actualizacion(producto=producto.strip(),
                              precio_actual=precio_actual,
                              precio_nuevo=precio_nuevo, prioridad=prioridad,
                              motivo=motivo.strip())
        sesion.add(nueva)
        sesion.commit()
        logging.info("AGREGAR - ID %s - %s", nueva.id, nueva.producto)
        return nueva.id


def listar(prioridad: str | None = None) -> list[Actualizacion]:
    """Devuelve las actualizaciones, todas o solo las de una prioridad.

    Args:
        prioridad: si se indica, filtra por esa prioridad.

    Returns:
        Lista de actualizaciones ordenada por ID.
    """
    consulta = select(Actualizacion).order_by(Actualizacion.id)
    if prioridad:
        consulta = consulta.where(Actualizacion.prioridad == prioridad)
    with Session(motor, expire_on_commit=False) as sesion:
        return list(sesion.scalars(consulta))


def marcar_aplicada(id_buscar: int) -> bool:
    """Cambia el estado de una actualización a "aplicada".

    Returns:
        True si existía y se marcó; False si no existe ese ID.
    """
    with Session(motor) as sesion:
        fila = sesion.get(Actualizacion, id_buscar)
        if fila is None:
            logging.warning("APLICAR - ID %s inexistente", id_buscar)
            return False
        fila.estado = "aplicada"
        sesion.commit()
        logging.info("APLICAR - ID %s", id_buscar)
        return True


def eliminar(id_buscar: int) -> bool:
    """Borra una actualización por su ID.

    Returns:
        True si la borró; False si no existe ese ID.
    """
    with Session(motor) as sesion:
        fila = sesion.get(Actualizacion, id_buscar)
        if fila is None:
            logging.warning("ELIMINAR - ID %s inexistente", id_buscar)
            return False
        sesion.delete(fila)
        sesion.commit()
        logging.info("ELIMINAR - ID %s", id_buscar)
        return True


def exportar_csv(nombre_archivo: str = "precios.csv") -> int:
    """Escribe todas las actualizaciones en un archivo CSV.

    Args:
        nombre_archivo: nombre del archivo que se crea en la carpeta
            del proyecto. Si ya existe, se reemplaza.

    Returns:
        La cantidad de filas escritas.
    """
    ruta = os.path.join(CARPETA, nombre_archivo)
    filas = listar()
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS_CSV)
        for a in filas:
            escritor.writerow([a.producto, a.precio_actual, a.precio_nuevo,
                               a.prioridad, a.estado, a.motivo])
    logging.info("EXPORTAR - %s filas a %s", len(filas), nombre_archivo)
    return len(filas)


def importar_csv(nombre_archivo: str) -> tuple[int, int]:
    """Lee un archivo CSV y agrega cada fila válida como actualización.

    El archivo tiene que tener una primera fila con los títulos
    producto, precio_actual, precio_nuevo y prioridad (motivo es
    opcional). Las filas con datos inválidos se saltean y quedan
    anotadas en registro.log.

    Args:
        nombre_archivo: nombre del archivo, en la carpeta del proyecto.

    Returns:
        Una tupla (agregadas, rechazadas).

    Raises:
        FileNotFoundError: si el archivo no existe.
    """
    ruta = os.path.join(CARPETA, nombre_archivo)
    agregadas = 0
    rechazadas = 0
    with open(ruta, "r", newline="", encoding="utf-8") as archivo:
        for numero, fila in enumerate(csv.DictReader(archivo), start=2):
            try:
                agregar(fila["producto"], float(fila["precio_actual"]),
                        float(fila["precio_nuevo"]), fila["prioridad"],
                        fila.get("motivo") or "")
                agregadas += 1
            except (KeyError, TypeError, ValueError) as e:
                rechazadas += 1
                logging.warning("IMPORTAR - fila %s rechazada: %s", numero, e)
    return agregadas, rechazadas
