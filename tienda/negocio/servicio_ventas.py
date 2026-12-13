"""Operaciones de venta: registrar ventas (RF3)."""

from tienda.negocio.calculo_venta import CalculadoraVenta
from tienda.negocio.validacion_stock import ValidadorStock


class ServicioVentas:
    """Coordina el cálculo, la validación y el guardado de una venta."""

    def __init__(self, repositorio):
        self.repositorio = repositorio
        self.calculadora = CalculadoraVenta(ValidadorStock(repositorio))

    def calcular(self, items):
        """RF4. Total de la compra, sin registrarla."""
        return self.calculadora.calcular(items)

    def registrar(self, items):
        """RF3. Vuelve a validar con el stock actual, guarda y descuenta."""
        venta = self.calcular(items)
        return self.repositorio.guardar_venta(venta)
