"""MÓDULO 2: validación de stock.

Cada condición es simple (sin 'and' ni 'or') para que el flujo de control
se pueda seguir y probar camino por camino.
"""

from tienda.errores import (
    DatoInvalidoError,
    ProductoNoEncontradoError,
    StockInsuficienteError,
)
from tienda.modelos import normalizar_codigo


class ValidadorStock:
    """Decide si una cantidad de un producto se puede vender."""

    def __init__(self, repositorio):
        self.repositorio = repositorio

    def consultar_existencias(self, codigo):
        """Devuelve las unidades disponibles de un producto existente."""
        return self._obtener_existente(codigo).stock

    def validar_cantidad(self, cantidad):
        """La cantidad debe ser un entero mayor que cero."""
        if type(cantidad) is not int:  # rechaza decimales, textos y booleanos
            raise DatoInvalidoError("La cantidad debe ser un número entero.")
        if cantidad <= 0:
            raise DatoInvalidoError("La cantidad debe ser mayor que cero.")

    def validar(self, codigo, cantidad):
        """Devuelve el Producto si la venta es posible; si no, lanza un error."""
        self.validar_cantidad(cantidad)
        producto = self._obtener_existente(codigo)
        if cantidad > producto.stock:
            raise StockInsuficienteError(
                f"Stock insuficiente de '{producto.nombre}': "
                f"disponible {producto.stock}, solicitado {cantidad}."
            )
        return producto

    def _obtener_existente(self, codigo):
        producto = self.repositorio.obtener_producto(normalizar_codigo(codigo))
        if producto is None:
            raise ProductoNoEncontradoError(
                f"No existe un producto con el código '{codigo.strip()}'."
            )
        return producto
