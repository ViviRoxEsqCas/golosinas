"""Catálogo inicial de golosinas. Precios internos en centavos (800 = Bs 8.00)."""

from tienda.modelos import Producto

PRODUCTOS_EJEMPLO = (
    Producto("G001", "Gomitas de ositos frutales",
             800, 50, "Bolsa de 100 g"),
    Producto("G002", "Gomitas de lombrices acidas",
             900, 40, "Bolsa de 100 g"),
    Producto("G003", "Gomitas de aros de durazno",
             900, 35, "Bolsa de 100 g"),
    Producto("G004", "Gomitas de fresas azucaradas",
             1000, 35, "Bolsa de 100 g"),
    Producto("G005", "Chupetes rellenos de chicle",
             500, 60, "Unidad"),
    Producto("G006", "Chupetes espiralados de frutas",
             1000, 80, "Unidad"),
    Producto("G007", "Paleta de caramelo surtida",
             400, 60, "Unidad"),
    Producto("G008", "Caramelos masticables de frutilla",
             1500, 50, "Bolsa de 100 g"),
    Producto("G009", "Caramelos masticables de uva",
             1800, 40, "Bolsa de 100 g"),
    Producto("G010", "Caramelos duros rellenos de frutas",
             1500, 50, "Bolsa de 100 g"),
    Producto("G011", "Malvaviscos de vainilla",
             800, 30, "Bolsa de 150 g"),
    Producto("G012", "Malvaviscos cubiertos de chocolate",
             1800, 25, "Bolsa de 150 g"),
    Producto("G013", "Bombones rellenos de dulce de leche",
             2000, 30, "Caja de 6 unidades"),
    Producto("G014", "Trufas de chocolate",
             2500, 25, "Caja de 6 unidades"),
    Producto("G015", "Bocaditos crujientes de chocolate",
             1500, 30, "Bolsa de 100 g"),
    Producto("G016", "Galletitas rellenas de crema de fresa",
             1800, 35, "Paquete de 6 unidades"),
    Producto("G017", "Cubitos de gelatina azucarados",
             800, 30, "Vaso de 150 g"),
    Producto("G018", "Rodajas de gelatina de frutas",
             1000, 35, "Bandeja de 150 g"),
    Producto("G019", "Algodon de azucar",
             1200, 20, "Unidad"),
    Producto("G020", "Confites de chocolate de colores",
             1000, 40, "Bolsa de 100 g"),
)


def cargar_si_esta_vacio(repositorio):
    """Carga los ejemplos solo cuando el catálogo no tiene productos."""
    if repositorio.contar_productos() > 0:
        return
    for producto in PRODUCTOS_EJEMPLO:
        repositorio.agregar_producto(producto)
