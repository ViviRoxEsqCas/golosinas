"""Datos comunes para las pruebas.

Las pruebas necesitan una base PostgreSQL de pruebas, indicada en la variable
TEST_DATABASE_URL. Cada prueba crea su propio esquema, independiente de los
demás, y lo elimina al terminar: nunca toca el esquema `public` ni otros datos.
Si la variable no está definida, las pruebas se omiten.
"""

import os
import unittest
import uuid

from tienda.datos.repositorio import Repositorio
from tienda.modelos import Producto

DSN_PRUEBAS = os.environ.get("TEST_DATABASE_URL")


def exigir_base():
    if not DSN_PRUEBAS:
        raise unittest.SkipTest(
            "Defina TEST_DATABASE_URL con la dirección de una base PostgreSQL "
            "de pruebas (ver README).")


def esquema_nuevo():
    return "prueba_" + uuid.uuid4().hex[:12]


def abrir_repositorio(prueba, esquema=None):
    """Abre un Repositorio en un esquema propio; se borra al terminar la prueba."""
    exigir_base()
    repo = Repositorio(DSN_PRUEBAS, esquema or esquema_nuevo())
    prueba.addCleanup(repo.cerrar)
    prueba.addCleanup(repo.borrar_esquema)  # se ejecuta antes de cerrar
    return repo


class PruebaConRepositorio(unittest.TestCase):
    """Prepara: A1 (1.50, 10 unidades), B2 (0.25, 3) y C3 (2.00, agotado)."""

    def setUp(self):
        self.repo = abrir_repositorio(self)
        self.repo.agregar_producto(Producto("A1", "Chocolate", 150, 10))
        self.repo.agregar_producto(Producto("B2", "Chupeta de limón", 25, 3))
        self.repo.agregar_producto(Producto("C3", "Turrón", 200, 0))
