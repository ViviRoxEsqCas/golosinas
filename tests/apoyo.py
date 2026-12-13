"""Datos comunes para las pruebas. Cada prueba usa una base nueva en memoria."""

import unittest

from tienda.datos.repositorio import Repositorio
from tienda.modelos import Producto


class PruebaConRepositorio(unittest.TestCase):
    """Prepara: A1 (1.50, 10 unidades), B2 (0.25, 3) y C3 (2.00, agotado)."""

    def setUp(self):
        self.repo = Repositorio()
        self.addCleanup(self.repo.cerrar)
        self.repo.agregar_producto(Producto("A1", "Chocolate", 150, 10))
        self.repo.agregar_producto(Producto("B2", "Chupeta de limón", 25, 3))
        self.repo.agregar_producto(Producto("C3", "Turrón", 200, 0))
