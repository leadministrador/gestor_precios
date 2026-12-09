"""Gestor de actualización de precios: menú por consola.

Programa principal. Pide los datos al usuario y usa el módulo propio
precios.py para guardarlos en la base de datos.
Usa colorama (módulo externo) para mostrar colores en la consola.

Para ejecutarlo:  python main.py
"""

import logging

from colorama import Fore, Style, init
from sqlalchemy.exc import SQLAlchemyError

import precios

init(autoreset=True)  # vuelve al color normal después de cada print

OPCIONES = {
    "1": "Agregar actualización",
    "2": "Listar todas",
    "3": "Listar por prioridad",
    "4": "Marcar como aplicada",
    "5": "Eliminar actualización",
    "6": "Exportar a CSV",
    "7": "Importar desde CSV",
    "0": "Salir",
}
COLOR_PRIORIDAD = {"alta": Fore.RED, "media": Fore.YELLOW, "baja": Fore.GREEN}


def ok(mensaje: str) -> None:
    """Muestra un mensaje de éxito en verde."""
    print(Fore.GREEN + mensaje)


def error(mensaje: str) -> None:
    """Muestra un mensaje de error en rojo."""
    print(Fore.RED + mensaje)


def pedir_numero(texto: str, tipo: type = float) -> float | int | None:
    """Pide un número; acepta coma o punto como decimal.

    Returns:
        El número, o None si lo escrito no es un número válido.
    """
    try:
        return tipo(input(texto).strip().replace(",", "."))
    except ValueError:
        error("Tenés que escribir un número.")
        return None


def pedir_prioridad() -> str:
    """Pide una prioridad hasta que sea alta, media o baja."""
    while True:
        prioridad = input("Prioridad (alta / media / baja): ").strip().lower()
        if prioridad in precios.PRIORIDADES:
            return prioridad
        error("Prioridad inválida, probá de nuevo.")


def mostrar(filas: list) -> None:
    """Muestra las actualizaciones, una por bloque."""
    if not filas:
        print("No hay actualizaciones para mostrar.")
        return
    for a in filas:
        color = COLOR_PRIORIDAD[a.prioridad]
        print(f"{Style.BRIGHT}[ID {a.id}] {a.producto}")
        print(f"  Precio: ${a.precio_actual:,.2f} -> "
              f"${a.precio_nuevo:,.2f} ({a.variacion:+.1f} %)")
        print(f"  Prioridad: {color}{a.prioridad}{Style.RESET_ALL}"
              f" · Estado: {a.estado}")
        if a.motivo:
            print(f"  Motivo: {a.motivo}")


def opcion_agregar() -> None:
    """Pide los datos de una actualización y la guarda."""
    producto = input("Producto: ")
    if not producto.strip():
        error("El producto no puede estar vacío.")
        return
    precio_actual = pedir_numero("Precio actual: ")
    if precio_actual is None:
        return
    precio_nuevo = pedir_numero("Precio nuevo: ")
    if precio_nuevo is None:
        return
    prioridad = pedir_prioridad()
    motivo = input("Motivo (opcional): ")
    try:
        nuevo_id = precios.agregar(producto, precio_actual, precio_nuevo,
                                   prioridad, motivo)
        ok(f"Se guardó la actualización con ID {nuevo_id}.")
    except ValueError as e:
        error(str(e))


def opcion_por_id(accion, texto_ok: str) -> None:
    """Pide un ID y le aplica una acción (marcar o eliminar)."""
    id_buscar = pedir_numero("ID: ", int)
    if id_buscar is None:
        return
    if accion(id_buscar):
        ok(texto_ok)
    else:
        error("No existe una actualización con ese ID.")


def opcion_exportar() -> None:
    """Guarda todas las actualizaciones en precios.csv."""
    cantidad = precios.exportar_csv()
    ok(f"Filas exportadas a precios.csv: {cantidad}.")


def opcion_importar() -> None:
    """Pide el nombre de un CSV y carga sus filas."""
    nombre = input("Archivo a importar (Enter = nuevos.csv): ").strip()
    try:
        agregadas, rechazadas = precios.importar_csv(nombre or "nuevos.csv")
    except FileNotFoundError:
        error("No existe ese archivo en la carpeta del proyecto.")
        return
    ok(f"Filas agregadas: {agregadas}.")
    if rechazadas:
        error(f"Filas rechazadas: {rechazadas} (ver registro.log).")


def main() -> None:
    """Muestra el menú y ejecuta la opción elegida hasta salir."""
    try:
        precios.iniciar_base()
    except SQLAlchemyError as e:
        error("No se pudo abrir la base precios.db. "
              "Quedó anotado en registro.log.")
        logging.error("INICIO - %s", e)
        return
    while True:
        print("\n" + Fore.CYAN + Style.BRIGHT
              + "GESTOR DE ACTUALIZACIÓN DE PRECIOS")
        for clave, texto in OPCIONES.items():
            print(f"{clave} - {texto}")
        opcion = input("Opción: ").strip()
        try:
            if opcion == "1":
                opcion_agregar()
            elif opcion == "2":
                mostrar(precios.listar())
            elif opcion == "3":
                mostrar(precios.listar(pedir_prioridad()))
            elif opcion == "4":
                opcion_por_id(precios.marcar_aplicada,
                              "Marcada como aplicada.")
            elif opcion == "5":
                opcion_por_id(precios.eliminar, "Actualización eliminada.")
            elif opcion == "6":
                opcion_exportar()
            elif opcion == "7":
                opcion_importar()
            elif opcion == "0":
                print("Fin del programa.")
                break
            else:
                error("Opción inválida.")
        except SQLAlchemyError as e:
            # Los errores nunca deben pasar en silencio (Zen de Python).
            error("Problema con la base de datos. "
                  "Quedó anotado en registro.log.")
            logging.error("BASE DE DATOS - %s", e)


if __name__ == "__main__":
    main()
