"""Golosinas bolivianas de ejemplo. Precios en centavos de boliviano.

Son precios referenciales para la demostración, no una lista oficial.
"""

from tienda.modelos import Producto

PRODUCTOS_EJEMPLO = (
    Producto("G001", "Chocolate Para Ti con sabores 100 g", 3760, 40),
    Producto("G002", "Chupete de fresa", 100, 200),
    Producto("G003", "Caramelos de miel Mi Abejita (12 u.)", 810, 60),
    Producto("G004", "Confite de maní potosino 250 g", 1000, 35),
    Producto("G005", "Galleta Moraditas Mabel's 100 g", 500, 50),
    Producto("G006", "Chicle Tumix clorofila", 280, 300),
    Producto("G007", "Cocada artesanal", 300, 25),
    Producto("G008", "Tawa tawas con miel (bolsa)", 700, 18),
    Producto("G009", "Chocolate Taboada con maní 100 g", 3630, 5),
    Producto("G010", "Paleta de limón", 100, 0),
    Producto("G011", "Tablilla de maní", 400, 40),
    Producto("G012", "Grageas de maní Cóndor 60 g", 2290, 30),
)


def cargar_si_esta_vacio(repositorio):
    """Carga los ejemplos solo cuando el catálogo no tiene productos."""
    if repositorio.contar_productos() > 0:
        return
    for producto in PRODUCTOS_EJEMPLO:
        repositorio.agregar_producto(producto)
