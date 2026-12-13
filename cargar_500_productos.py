"""Crea una base de datos de demostración con 500 productos (RNF1 y RNF2).

No modifica golosinas.db. Uso:
    python cargar_500_productos.py
    python main.py demo_500.db
"""

from pathlib import Path

from tienda.datos.repositorio import Repositorio
from tienda.negocio.servicio_productos import ServicioProductos

RUTA_DEMO = Path(__file__).resolve().parent / "demo_500.db"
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
    repositorio_demo = Repositorio(RUTA_DEMO)
    try:
        cantidad = cargar(repositorio_demo)
        print(f"Productos agregados: {cantidad}")
        print(f"Total en el catálogo: {repositorio_demo.contar_productos()}")
        print("Para verlos ejecute: python main.py demo_500.db")
    finally:
        repositorio_demo.cerrar()
