"""Pruebas del módulo de cálculo de venta (RF4)."""

from tests.apoyo import PruebaConRepositorio
from tienda.errores import (
    DatoInvalidoError,
    ProductoNoEncontradoError,
    StockInsuficienteError,
)
from tienda.modelos import ItemSolicitado
from tienda.negocio.calculo_venta import CalculadoraVenta
from tienda.negocio.validacion_stock import ValidadorStock


class TestCalculadoraVenta(PruebaConRepositorio):

    def setUp(self):
        super().setUp()
        self.calculadora = CalculadoraVenta(ValidadorStock(self.repo))

    def test_un_producto(self):
        venta = self.calculadora.calcular([ItemSolicitado("A1", 2)])
        self.assertEqual(venta.total_centimos, 300)

    def test_varios_productos_subtotales_y_total(self):
        venta = self.calculadora.calcular(
            [ItemSolicitado("A1", 2), ItemSolicitado("B2", 3)])
        self.assertEqual([x.subtotal_centimos for x in venta.lineas], [300, 75])
        self.assertEqual(venta.total_centimos, 375)

    def test_venta_vacia(self):
        with self.assertRaises(DatoInvalidoError):
            self.calculadora.calcular([])

    def test_agrupa_producto_repetido(self):
        venta = self.calculadora.calcular(
            [ItemSolicitado("A1", 2), ItemSolicitado("a1", 3)])
        self.assertEqual(len(venta.lineas), 1)
        self.assertEqual(venta.lineas[0].cantidad, 5)

    def test_repetidos_que_juntos_superan_el_stock(self):
        with self.assertRaises(StockInsuficienteError):
            self.calculadora.calcular(
                [ItemSolicitado("A1", 6), ItemSolicitado("A1", 5)])

    def test_cantidad_negativa_no_se_compensa(self):
        with self.assertRaises(DatoInvalidoError):
            self.calculadora.calcular(
                [ItemSolicitado("A1", -2), ItemSolicitado("A1", 5)])

    def test_producto_inexistente(self):
        with self.assertRaises(ProductoNoEncontradoError):
            self.calculadora.calcular([ItemSolicitado("ZZ", 1)])

    def test_calcular_no_modifica_el_stock(self):
        self.calculadora.calcular([ItemSolicitado("A1", 2)])
        self.assertEqual(self.repo.obtener_producto("A1").stock, 10)
