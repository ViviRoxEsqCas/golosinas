"""Punto de entrada: inicia el servidor local y abre el navegador.

Necesita una base PostgreSQL. La dirección de conexión se toma de --dsn o de la
variable de entorno DATABASE_URL (ver .env.example).

Uso:
    python main.py                      sistema completo
    python main.py --basico             solo los requisitos del proyecto (RF1 a RF4)
    python main.py --esquema demo_500   usa otro conjunto de datos (esquema)
    python main.py --puerto 8000        usa otro puerto
"""

import argparse
import os
import sys
import threading
import webbrowser

ESQUEMA_PREDETERMINADO = "public"


def leer_argumentos():
    analizador = argparse.ArgumentParser(description="Venta de golosinas")
    analizador.add_argument("--dsn", default=os.environ.get("DATABASE_URL"),
                            help="dirección de PostgreSQL (o variable DATABASE_URL)")
    analizador.add_argument("--esquema", default=ESQUEMA_PREDETERMINADO,
                            help="esquema de la base donde se guardan los datos")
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
    if not opciones.dsn:
        print("Falta la dirección de PostgreSQL. Defina DATABASE_URL o use --dsn.\n"
              "Ejemplo: postgresql://usuario:clave@localhost:5432/golosinas")
        return 1
    try:
        from tienda.datos.datos_iniciales import cargar_si_esta_vacio
        from tienda.datos.repositorio import ErrorBaseDatos, Repositorio
        from tienda.web import crear_app
    except ImportError:
        print("Falta una dependencia. Ejecute: python -m pip install -r requirements.txt")
        return 1
    try:
        repositorio = Repositorio(opciones.dsn, opciones.esquema)
        cargar_si_esta_vacio(repositorio)
    except ErrorBaseDatos as error:
        # No se muestra la dirección completa: puede contener la contraseña.
        print(f"No se pudo abrir la base de datos: {error}")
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
