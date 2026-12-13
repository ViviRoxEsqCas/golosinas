"""Módulo adicional: historial de ventas y resumen del negocio."""

from tienda.extras.datos import DatosExtras
from tienda.modelos import LineaVenta, Venta

STOCK_BAJO = 10
CANTIDAD_MAS_VENDIDOS = 5


class ServicioReportes:

    def __init__(self, repositorio):
        self.repositorio = repositorio
        self.datos = DatosExtras(repositorio)

    def historial(self):
        return self.datos.listar_ventas()

    def comprobante(self, numero):
        """Devuelve la Venta registrada con ese número, o None."""
        cabecera = self.datos.obtener_venta(numero)
        if cabecera is None:
            return None
        lineas = tuple(
            LineaVenta(*fila) for fila in self.datos.obtener_lineas(numero))
        return Venta(lineas, cabecera[2], cabecera[0], cabecera[1])

    def resumen(self):
        productos = self.repositorio.listar_productos()
        ventas = self.datos.listar_ventas()
        return {
            "productos": len(productos),
            "ventas": len(ventas),
            "ingresos": sum(venta[2] for venta in ventas),
            "por_reponer": sorted(
                (p for p in productos if p.stock <= STOCK_BAJO),
                key=lambda p: (p.stock, p.codigo)),
            "mas_vendidos": self.datos.mas_vendidos(CANTIDAD_MAS_VENDIDOS),
        }
