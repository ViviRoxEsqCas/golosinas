"""Crea un conjunto de datos de demostración con 500 productos (RNF1 y RNF2).

Lo guarda en el esquema `demo_500` de la misma base PostgreSQL; no modifica
los datos reales (esquema `public`). Uso:
    python cargar_500_productos.py
    python main.py --esquema demo_500
"""

import os

from tienda.datos.repositorio import Repositorio
from tienda.negocio.servicio_productos import ServicioProductos

ESQUEMA_DEMO = "demo_500"
TOTAL_PRODUCTOS = 500


def cargar(repositorio, total=TOTAL_PRODUCTOS):
    """Completa el catálogo hasta tener `total` productos. Devuelve cuántos agregó."""
    servicio = ServicioProductos(repositorio)
    agregados = 0
    numero = 1
    while repositorio.contar_productos() < total:
        codigo = f"P{numero:04d}"
        if repositorio.obtener_producto(codigo) is None:
            servicio.registrar(codigo, f"Golosina de prueba {numero}", "0.50", "100")
            agregados += 1
        numero += 1
    return agregados


if __name__ == "__main__":
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise SystemExit("Defina DATABASE_URL (ver .env.example) antes de ejecutar.")
    repositorio_demo = Repositorio(dsn, ESQUEMA_DEMO)
    try:
        cantidad = cargar(repositorio_demo)
        print(f"Productos agregados: {cantidad}")
        print(f"Total en el catálogo: {repositorio_demo.contar_productos()}")
        print(f"Para verlos ejecute: python main.py --esquema {ESQUEMA_DEMO}")
    finally:
        repositorio_demo.cerrar()
