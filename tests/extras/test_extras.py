"""Pruebas de los módulos adicionales."""

from tests.apoyo import PruebaConRepositorio
from tienda.errores import (
    DatoInvalidoError,
    OperacionNoPermitidaError,
    ProductoDuplicadoError,
    ProductoNoEncontradoError,
)
from tienda.extras.inventario import ServicioInventario
from tienda.extras.reportes import ServicioReportes
from tienda.modelos import ItemSolicitado
from tienda.web import crear_app


class PruebaExtras(PruebaConRepositorio):

    def setUp(self):
        super().setUp()
        self.inventario = ServicioInventario(self.repo)
        self.reportes = ServicioReportes(self.repo)
        self.app = crear_app(self.repo)
        self.cliente = self.app.test_client()

    def vender(self, codigo, cantidad):
        return self.app.ventas.registrar([ItemSolicitado(codigo, cantidad)])


class TestInventario(PruebaExtras):

    def test_editar(self):
        self.inventario.editar("A1", "Chocolate negro", "2,00")
        producto = self.repo.obtener_producto("A1")
        self.assertEqual(
            (producto.nombre, producto.precio_centimos, producto.stock),
            ("Chocolate negro", 200, 10))

    def test_editar_con_datos_invalidos_no_cambia_nada(self):
        with self.assertRaises(DatoInvalidoError):
            self.inventario.editar("A1", "123", "gratis")
        with self.assertRaises(ProductoDuplicadoError):
            self.inventario.editar("A1", "Turrón", "1")
        self.assertEqual(self.repo.obtener_producto("A1").nombre, "Chocolate")

    def test_reponer(self):
        self.assertEqual(self.inventario.reponer("C3", "5").stock, 5)

    def test_reposiciones_invalidas(self):
        for cantidad in ("", "0", "-2", "1.5", "abc", "999999"):
            with self.subTest(cantidad=cantidad):
                with self.assertRaises(DatoInvalidoError):
                    self.inventario.reponer("A1", cantidad)
        self.assertEqual(self.repo.obtener_producto("A1").stock, 10)

    def test_eliminar_sin_ventas(self):
        self.inventario.eliminar("C3")
        with self.assertRaises(ProductoNoEncontradoError):
            self.inventario.obtener("C3")

    def test_no_elimina_producto_vendido(self):
        self.vender("A1", 1)
        with self.assertRaises(OperacionNoPermitidaError):
            self.inventario.eliminar("A1")


class TestReportes(PruebaExtras):

    def test_comprobante_conserva_nombre_y_precio_de_la_venta(self):
        self.vender("A1", 2)
        self.inventario.editar("A1", "Otro nombre", "9")
        venta = self.reportes.comprobante(1)
        self.assertEqual(
            (venta.lineas[0].nombre, venta.total_centimos), ("Chocolate", 300))

    def test_resumen(self):
        self.vender("A1", 2)
        self.vender("B2", 3)
        resumen = self.reportes.resumen()
        self.assertEqual((resumen["ventas"], resumen["ingresos"]), (2, 375))
        self.assertEqual(resumen["mas_vendidos"][0][0], "B2")
        self.assertEqual(resumen["por_reponer"][0].stock, 0)


class TestPaginasExtras(PruebaExtras):

    def test_todas_las_paginas_abren(self):
        self.vender("A1", 1)
        for ruta in ("/inventario", "/inventario/A1", "/historial",
                     "/historial/1", "/resumen", "/especiales", "/preferencias"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.cliente.get(ruta).status_code, 200)

    def test_direcciones_inexistentes(self):
        for ruta in ("/inventario/ZZ", "/inventario/%3Cb%3E", "/historial/99",
                     "/historial/abc", "/historial/" + "9" * 30):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.cliente.get(ruta).status_code, 404)

    def test_errores_en_formularios(self):
        for accion, datos in (("editar", {"nombre": "1", "precio": "x"}),
                              ("reponer", {"cantidad": "muchas"})):
            with self.subTest(accion=accion):
                respuesta = self.cliente.post(f"/inventario/A1/{accion}", data=datos)
                self.assertEqual(respuesta.status_code, 400)

    def test_carrito_se_vacia_si_se_elimina_su_producto(self):
        self.cliente.post("/venta/agregar", data={"codigo": "B2", "cantidad": "1"})
        self.cliente.post("/inventario/B2/eliminar")
        respuesta = self.cliente.get("/venta/")
        self.assertIn("Se vació el carrito", respuesta.text)
        self.assertEqual(self.app.carrito, [])
