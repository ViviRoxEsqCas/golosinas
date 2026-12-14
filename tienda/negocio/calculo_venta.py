"""MÓDULO 1: cálculo de venta (RF4).

Calcula subtotales y total. No guarda nada ni modifica el stock.
"""

from tienda.errores import DatoInvalidoError
from tienda.modelos import LineaVenta, Venta, normalizar_codigo


class CalculadoraVenta:
    """Convierte una lista de productos solicitados en una Venta calculada."""

    def __init__(self, validador):
        self.validador = validador

    def calcular(self, items):
        """Recibe una lista de ItemSolicitado y devuelve una Venta."""
        if not items:
            raise DatoInvalidoError("La venta no tiene productos.")

        # Primero se agrupan las cantidades repetidas de un mismo producto.
        # Así no se puede superar el stock repartiéndolo en varios renglones.
        cantidades = {}
        for item in items:
            self.validador.validar_cantidad(item.cantidad)
            codigo = normalizar_codigo(item.codigo)
            cantidades[codigo] = cantidades.get(codigo, 0) + item.cantidad

        lineas = []
        total = 0
        for codigo, cantidad in cantidades.items():
            producto = self.validador.validar(codigo, cantidad)
            linea = LineaVenta(
                producto.codigo, producto.nombre,
                cantidad, producto.precio_centimos, producto.unidad,
            )
            lineas.append(linea)
            total += linea.subtotal_centimos

        return Venta(tuple(lineas), total)
