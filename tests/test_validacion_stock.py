"""Pruebas del módulo de validación de stock."""

from tests.apoyo import PruebaConRepositorio
from tienda.errores import (
    DatoInvalidoError,
    ProductoNoEncontradoError,
    StockInsuficienteError,
)
from tienda.negocio.validacion_stock import ValidadorStock


class TestValidadorStock(PruebaConRepositorio):

    def setUp(self):
        super().setUp()
        self.validador = ValidadorStock(self.repo)

    def test_cantidad_menor_que_stock(self):
        self.assertEqual(self.validador.validar("A1", 4).codigo, "A1")

    def test_cantidad_igual_al_stock(self):
        self.assertEqual(self.validador.validar("A1", 10).stock, 10)

    def test_cantidad_supera_stock_en_uno(self):
        with self.assertRaises(StockInsuficienteError):
            self.validador.validar("A1", 11)

    def test_producto_agotado(self):
        with self.assertRaises(StockInsuficienteError):
            self.validador.validar("C3", 1)

    def test_producto_inexistente(self):
        with self.assertRaises(ProductoNoEncontradoError):
            self.validador.validar("ZZ", 1)

    def test_cantidad_cero(self):
        with self.assertRaises(DatoInvalidoError):
            self.validador.validar("A1", 0)

    def test_cantidad_negativa(self):
        with self.assertRaises(DatoInvalidoError):
            self.validador.validar("A1", -1)

    def test_cantidad_no_entera(self):
        for cantidad in (1.5, "2", None, True):
            with self.subTest(cantidad=cantidad):
                with self.assertRaises(DatoInvalidoError):
                    self.validador.validar("A1", cantidad)

    def test_codigo_con_minusculas_y_espacios(self):
        self.assertEqual(self.validador.validar("  a1 ", 1).codigo, "A1")

    def test_consultar_existencias(self):
        self.assertEqual(self.validador.consultar_existencias("B2"), 3)

    def test_consultar_existencias_de_inexistente(self):
        with self.assertRaises(ProductoNoEncontradoError):
            self.validador.consultar_existencias("ZZ")
