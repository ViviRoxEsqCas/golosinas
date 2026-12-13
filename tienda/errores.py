"""Errores de reglas de negocio. El mensaje de cada uno se muestra al usuario."""


class ErrorNegocio(Exception):
    """Base de todos los errores controlados del sistema."""


class DatoInvalidoError(ErrorNegocio):
    """Un dato de entrada no cumple el formato o el rango permitido.

    `errores` relaciona cada campo del formulario con su mensaje.
    """

    def __init__(self, mensaje, errores=None):
        super().__init__(mensaje)
        self.errores = errores or {}


class ProductoDuplicadoError(ErrorNegocio):
    """Ya existe un producto con el mismo código o nombre."""


class ProductoNoEncontradoError(ErrorNegocio):
    """No existe un producto con el código indicado."""


class StockInsuficienteError(ErrorNegocio):
    """La cantidad solicitada supera las existencias."""


class OperacionNoPermitidaError(ErrorNegocio):
    """La operación rompería la información ya registrada."""
