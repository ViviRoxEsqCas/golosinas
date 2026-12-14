"""Clases del dominio. Los importes se guardan en céntimos (enteros).

Usar enteros evita los errores de redondeo de los números decimales
(por ejemplo, 0.1 + 0.2 no es exactamente 0.3 en punto flotante).
"""

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class Producto:
    """Golosina del catálogo."""

    codigo: str
    nombre: str
    precio_centimos: int
    stock: int
    unidad: str = "Unidad"  # qué recibe el cliente al pedir 1


@dataclass(frozen=True)
class ItemSolicitado:
    """Producto y cantidad que pide el cliente, antes de validar."""

    codigo: str
    cantidad: int


@dataclass(frozen=True)
class LineaVenta:
    """Renglón de una venta ya validada."""

    codigo: str
    nombre: str
    cantidad: int
    precio_centimos: int
    unidad: str = "Unidad"  # como se vendía en ese momento

    @property
    def subtotal_centimos(self):
        return self.cantidad * self.precio_centimos


@dataclass(frozen=True)
class Venta:
    """Venta calculada. `numero` y `fecha` se asignan al registrarla."""

    lineas: Tuple[LineaVenta, ...]
    total_centimos: int
    numero: Optional[int] = None
    fecha: Optional[str] = None


def normalizar_codigo(codigo):
    """Deja el código en un formato único: sin espacios y en mayúsculas."""
    return codigo.strip().upper()
