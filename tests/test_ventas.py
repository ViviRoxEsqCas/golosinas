"""Pruebas de registro de ventas (RF3) y almacenamiento."""

import tempfile
from pathlib import Path

from tests.apoyo import PruebaConRepositorio
from tienda.datos.datos_iniciales import PRODUCTOS_EJEMPLO, cargar_si_esta_vacio
from tienda.datos.repositorio import Repositorio
from tienda.errores import DatoInvalidoError, StockInsuficienteError
from tienda.modelos import ItemSolicitado, LineaVenta, Venta
from tienda.negocio.servicio_ventas import ServicioVentas


class TestRegistrarVenta(PruebaConRepositorio):

    def setUp(self):
        super().setUp()
        self.servicio = ServicioVentas(self.repo)

    def filas(self, tabla):
        return self.repo.conexion.execute(f"SELECT * FROM {tabla}").fetchall()

    def test_guarda_la_venta_y_descuenta_stock(self):
        venta = self.servicio.registrar(
            [ItemSolicitado("A1", 2), ItemSolicitado("B2", 3)])
        self.assertEqual((venta.numero, venta.total_centimos), (1, 375))
        self.assertEqual(self.repo.obtener_producto("A1").stock, 8)
        self.assertEqual(self.repo.obtener_producto("B2").stock, 0)
        self.assertEqual(len(self.filas("ventas")), 1)
        self.assertEqual(len(self.filas("detalle_venta")), 2)

    def test_venta_rechazada_no_cambia_nada(self):
        with self.assertRaises(StockInsuficienteError):
            self.servicio.registrar(
                [ItemSolicitado("A1", 2), ItemSolicitado("B2", 4)])
        self.assertEqual(self.repo.obtener_producto("A1").stock, 10)
        self.assertEqual(self.filas("ventas"), [])

    def test_venta_vacia(self):
        with self.assertRaises(DatoInvalidoError):
            self.servicio.registrar([])

    def test_transaccion_se_revierte_si_falta_stock_al_guardar(self):
        # Simula que el stock cambió entre el cálculo y el guardado.
        venta = Venta((
            LineaVenta("A1", "Chocolate", 2, 150),
            LineaVenta("B2", "Chupeta de limón", 99, 25),
        ), 2775)
        with self.assertRaises(StockInsuficienteError):
            self.repo.guardar_venta(venta)
        self.assertEqual(self.repo.obtener_producto("A1").stock, 10)
        self.assertEqual(self.filas("ventas"), [])
        self.assertEqual(self.filas("detalle_venta"), [])


class TestAlmacenamiento(PruebaConRepositorio):

    def test_los_datos_permanecen_al_reabrir(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "prueba.db"
            repo = Repositorio(ruta)
            cargar_si_esta_vacio(repo)
            ServicioVentas(repo).registrar([ItemSolicitado("G001", 1)])
            repo.cerrar()

            repo = Repositorio(ruta)
            cargar_si_esta_vacio(repo)  # no debe duplicar los ejemplos
            self.assertEqual(repo.contar_productos(), len(PRODUCTOS_EJEMPLO))
            self.assertEqual(repo.obtener_producto("G001").stock, 39)
            repo.cerrar()
