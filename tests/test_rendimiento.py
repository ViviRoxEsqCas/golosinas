"""RNF1 (500 productos) y RNF2 (menos de 2 segundos por operación).

Usa una base de datos en disco, igual que el programa real.
Para ver los tiempos medidos: python -m unittest tests.test_rendimiento -v
"""

import tempfile
import time
import unittest
from pathlib import Path

from cargar_500_productos import cargar
from tienda.datos.repositorio import Repositorio
from tienda.modelos import ItemSolicitado
from tienda.negocio.servicio_productos import ServicioProductos
from tienda.negocio.servicio_ventas import ServicioVentas

LIMITE_SEGUNDOS = 2.0


class TestRendimiento(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.carpeta = tempfile.TemporaryDirectory()
        cls.repo = Repositorio(Path(cls.carpeta.name) / "rendimiento.db")
        cargar(cls.repo, 500)
        cls.productos = ServicioProductos(cls.repo)
        cls.ventas = ServicioVentas(cls.repo)
        cls.items = [ItemSolicitado(f"P{n:04d}", 1) for n in range(1, 501)]

    @classmethod
    def tearDownClass(cls):
        cls.repo.cerrar()
        cls.carpeta.cleanup()

    def medir(self, nombre, operacion):
        inicio = time.perf_counter()
        resultado = operacion()
        duracion = time.perf_counter() - inicio
        print(f"\n    {nombre}: {duracion:.4f} s", end=" ")
        self.assertLess(duracion, LIMITE_SEGUNDOS)
        return resultado

    def test_maneja_500_productos(self):
        self.assertGreaterEqual(len(self.productos.buscar("")), 500)

    def test_tiempo_registrar_producto(self):
        self.medir("registrar producto", lambda: self.productos.registrar(
            "NUEVO", "Producto 501", "1", "1"))

    def test_tiempo_buscar_productos(self):
        encontrados = self.medir(
            "buscar entre 500", lambda: self.productos.buscar("prueba 500"))
        self.assertEqual(len(encontrados), 1)

    def test_tiempo_calcular_total_de_500_lineas(self):
        venta = self.medir(
            "calcular 500 líneas", lambda: self.ventas.calcular(self.items))
        self.assertEqual(venta.total_centimos, 500 * 50)

    def test_tiempo_registrar_venta_de_500_lineas(self):
        venta = self.medir(
            "registrar 500 líneas", lambda: self.ventas.registrar(self.items))
        self.assertEqual(len(venta.lineas), 500)
