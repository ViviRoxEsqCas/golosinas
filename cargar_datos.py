"""Carga datos_golosinas.sql en la base indicada por DATABASE_URL (sin psql)."""

import os
import sys
from pathlib import Path

from tienda.datos.repositorio import ErrorBaseDatos, Repositorio


def main():
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        print("Defina la variable DATABASE_URL.")
        return 1
    sql = Path(__file__).with_name("datos_golosinas.sql").read_text(encoding="utf-8")
    try:
        repositorio = Repositorio(dsn)  # crea las tablas y columnas que falten
        repositorio.conexion.execute(sql)
    except ErrorBaseDatos as error:
        print(f"No se pudieron cargar los datos: {error}")
        return 1
    print(f"Catálogo cargado: {repositorio.contar_productos()} productos.")
    repositorio.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
