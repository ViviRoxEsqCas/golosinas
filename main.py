"""Punto de entrada: inicia el servidor local y abre el navegador.

Uso:
    python main.py                  sistema completo
    python main.py --basico         solo los requisitos del proyecto (RF1 a RF4)
    python main.py demo_500.db      usa otra base de datos
    python main.py --puerto 8000    usa otro puerto
"""

import argparse
import sqlite3
import sys
import threading
import webbrowser
from pathlib import Path

from tienda.datos.datos_iniciales import cargar_si_esta_vacio
from tienda.datos.repositorio import Repositorio

RUTA_PREDETERMINADA = Path(__file__).resolve().parent / "golosinas_bolivia.db"


def leer_argumentos():
    analizador = argparse.ArgumentParser(description="Venta de golosinas")
    analizador.add_argument("base", nargs="?", default=RUTA_PREDETERMINADA)
    analizador.add_argument("--basico", action="store_true",
                            help="oculta los módulos adicionales")
    analizador.add_argument("--puerto", type=int, default=5000)
    analizador.add_argument("--sin-navegador", action="store_true")
    return analizador.parse_args()


def main():
    opciones = leer_argumentos()
    if not 1024 <= opciones.puerto <= 65535:
        print("El puerto debe estar entre 1024 y 65535.")
        return 1
    try:
        from tienda.web import crear_app
    except ImportError:
        print("Falta Flask. Ejecute: python -m pip install -r requirements.txt")
        return 1
    try:
        repositorio = Repositorio(opciones.base)
        cargar_si_esta_vacio(repositorio)
    except sqlite3.Error as error:
        print(f"No se pudo abrir la base de datos '{opciones.base}': {error}")
        return 1

    app = crear_app(repositorio, con_extras=not opciones.basico)
    direccion = f"http://127.0.0.1:{opciones.puerto}"
    print(f"Sistema disponible en {direccion}  (Ctrl+C para detenerlo)")
    if not opciones.sin_navegador:
        threading.Timer(1.0, webbrowser.open, [direccion]).start()
    try:
        # 127.0.0.1: solo se puede entrar desde esta misma computadora.
        app.run(host="127.0.0.1", port=opciones.puerto, debug=False)
    finally:
        repositorio.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
