"""Pruebas de caja negra y caja blanca. Cada método lleva el identificador PRU de ReqView.

Ejecute desde la carpeta del proyecto, con la variable TEST_DATABASE_URL definida:
    python -m unittest -v
Cada prueba crea un esquema temporal propio y lo elimina: no toca sus datos.
"""

import ast
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from pathlib import Path

import psycopg
from psycopg.conninfo import make_conninfo

from tienda.datos.repositorio import Repositorio
from tienda.errores import (DatoInvalidoError, ProductoNoEncontradoError,
                            StockInsuficienteError)
from tienda.modelos import ItemSolicitado, LineaVenta, Producto, Venta
from tienda.negocio.calculo_venta import CalculadoraVenta
from tienda.negocio.servicio_ventas import ServicioVentas
from tienda.negocio.validacion_stock import ValidadorStock
from tienda.web import crear_app

DSN = os.environ.get("TEST_DATABASE_URL")
PNG = b"\x89PNG\r\n\x1a\n123"
RAIZ = Path(__file__).resolve().parents[1]


def administrar(sql):
    with psycopg.connect(DSN, autocommit=True) as conexion:
        conexion.execute(sql)


@unittest.skipUnless(DSN, "Defina TEST_DATABASE_URL")
class Base(unittest.TestCase):
    """Datos: A1 (1.50, 10 u.), B2 (0.25, 3 u.) y C3 (2.00, agotado)."""

    def setUp(self):
        esquema = "prueba_" + uuid.uuid4().hex[:12]
        administrar(f"CREATE SCHEMA {esquema}")
        self.addCleanup(administrar, f"DROP SCHEMA {esquema} CASCADE")
        self.repo = Repositorio(
            make_conninfo(DSN, options=f"-csearch_path={esquema}"))
        self.addCleanup(self.repo.cerrar)
        for datos in (("A1", "Chocolate", 150, 10),
                      ("B2", "Paleta de limón", 25, 3),
                      ("C3", "Turrón", 200, 0)):
            self.repo.agregar_producto(Producto(*datos))
        # Carpeta estática temporal: las pruebas no tocan las fotos reales.
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.estaticos = Path(carpeta.name)
        self.app = crear_app(self.repo)
        self.app.static_folder = str(self.estaticos)
        self.cliente = self.app.test_client()

    def enviar(self, ruta, **datos):
        return self.cliente.post(ruta, data=datos, follow_redirects=True)

    def registrar(self, nombre="Coco", precio="1", stock="5",
                  unidad="Unidad", **extra):
        return self.enviar("/productos/", nombre=nombre, precio=precio,
                           stock=stock, unidad=unidad, **extra)

    def agregar(self, codigo, cantidad):
        return self.enviar("/venta/agregar", codigo=codigo, cantidad=str(cantidad))

    def carrito(self):
        return {i.codigo: i.cantidad for i in self.app.carrito}

    def stock(self, codigo):
        return self.repo.obtener_producto(codigo).stock

    def ventas(self):
        return self.repo.conexion.execute("SELECT COUNT(*) FROM ventas").fetchone()[0]

    def productos(self):
        return self.repo.contar_productos()


class CajaNegra(Base):

    def vender(self, codigo="A1", cantidad=1):
        self.agregar(codigo, cantidad)
        total = self.repo.obtener_producto(codigo).precio_centimos * cantidad
        return self.enviar("/venta/registrar", total=str(total))

    def test_PRU01_registro_valido(self):
        r = self.registrar("Coco rallado", "0,50", "7")
        self.assertIn("Producto G001 registrado.", r.text)
        self.assertEqual(self.repo.obtener_producto("G001"),
                         Producto("G001", "Coco rallado", 50, 7))
        self.repo.agregar_producto(Producto("G007", "Anterior", 100, 1))
        r = self.registrar("Con foto", imagen=(io.BytesIO(PNG), "f.png"))
        self.assertIn("Producto G008 registrado.", r.text)
        self.assertTrue((self.estaticos / "images/productos/G008.png").exists())

    def test_PRU02_tipos_incorrectos(self):
        r = self.registrar("12345", "abc", "-1")
        self.assertEqual(r.status_code, 400)
        for texto in ("al menos 2 letras", "El precio debe ser un número",
                      "El stock debe ser un número entero", 'value="abc"'):
            self.assertIn(texto, r.text)
        self.assertEqual(self.productos(), 3)

    def test_PRU03_valores_limite_de_registro(self):
        precios = {"0": False, "0.01": True, "1000000": True,
                   "1000000.01": False, "1.999": False, "1,000.50": False}
        stocks = {"-1": False, "0": True, "1000000": True,
                  "1000001": False, "2.5": False}
        for n, (precio, valido) in enumerate(precios.items()):
            with self.subTest(precio=precio):
                r = self.registrar("Dulce " + "x" * (n + 1), precio=precio)
                self.assertEqual(r.status_code, 200 if valido else 400)
        for n, (stock, valido) in enumerate(stocks.items()):
            with self.subTest(stock=stock):
                r = self.registrar("Dulce " + "y" * (n + 1), stock=stock)
                self.assertEqual(r.status_code, 200 if valido else 400)
        self.assertEqual(self.registrar("a" * 60).status_code, 200)
        self.assertEqual(self.registrar("b" * 61).status_code, 400)

    def test_PRU04_nombre_duplicado(self):
        r = self.registrar("PALETA DE LIMON")
        self.assertEqual(r.status_code, 400)
        self.assertIn("Ya existe un producto llamado", r.text)
        self.assertEqual(self.productos(), 3)

    def test_PRU05_busqueda(self):
        buscar = self.app.productos.buscar
        self.assertEqual([p.codigo for p in buscar("LIMON")], ["B2"])
        self.assertEqual([p.codigo for p in buscar("a1")], ["A1"])
        self.assertEqual(len(buscar("")), 3)
        self.assertIn("No se encontraron productos",
                      self.cliente.get("/productos/?q=zzz").text)
        r = self.cliente.get("/productos/?q=<script>")
        self.assertEqual(r.status_code, 400)
        self.assertIn("caracteres no permitidos", r.text)

    def test_PRU06_calculo_de_total(self):
        self.agregar("A1", 2)
        self.agregar("B2", 3)
        self.agregar("A1", 1)
        self.assertEqual(self.carrito(), {"A1": 3, "B2": 3})
        texto = self.cliente.get("/venta/?carrito=1").text
        for importe in ("Bs 4.50", "Bs 0.75", "TOTAL:</small> Bs 5.25"):
            self.assertIn(importe, texto)
        self.assertEqual(self.stock("A1"), 10)

    def test_PRU07_venta_sin_stock(self):
        self.assertEqual(self.agregar("B2", 3).status_code, 200)
        r = self.agregar("B2", 1)
        self.assertEqual(r.status_code, 400)
        self.assertIn("disponible 3, solicitado 4", r.text)
        self.assertEqual(self.carrito(), {"B2": 3})

    def test_PRU08_cantidades_y_productos_no_vendibles(self):
        for codigo, cantidad in (("A1", "0"), ("A1", "1.5"), ("A1", "abc"),
                                 ("A1", "-2"), ("A1", "1000001"), ("ZZ9", "1"),
                                 ("C3", "1"), ("X" * 11, "1")):
            with self.subTest(codigo=codigo, cantidad=cantidad):
                self.assertEqual(self.agregar(codigo, cantidad).status_code, 400)
        self.assertEqual(self.carrito(), {})
        from tienda.negocio import entradas
        self.assertEqual(entradas.leer_cantidad("1000000"), 1000000)
        self.assertEqual(entradas.leer_codigo("X" * 10), "X" * 10)

    def test_PRU09_carrito(self):
        r = self.cliente.post("/venta/agregar",
                              data={"codigo": "A1", "cantidad": "2"},
                              headers={"X-Requested-With": "XMLHttpRequest"})
        self.assertEqual((r.json["unidades"], r.json["total"]), (2, "Bs 3.00"))
        self.agregar("B2", 1)
        self.enviar("/venta/quitar", codigo="A1")
        self.assertEqual(self.carrito(), {"B2": 1})
        self.enviar("/venta/vaciar")
        self.assertEqual(self.carrito(), {})
        self.agregar("A1", 5)
        self.repo.conexion.execute("UPDATE productos SET stock = 1 WHERE codigo = 'A1'")
        self.cliente.get("/venta/")
        self.assertEqual(self.carrito(), {})

    def test_PRU10_registro_de_venta(self):
        self.agregar("A1", 2)
        self.agregar("B2", 3)
        r = self.enviar("/venta/registrar", total="375")
        self.assertRegex(r.text, r"Venta N\.º 1 registrada el .*Total: Bs 3\.75")
        self.assertEqual((self.stock("A1"), self.stock("B2")), (8, 0))
        self.assertEqual((self.ventas(), self.carrito()), (1, {}))

    def test_PRU11_confirmacion_de_venta(self):
        self.agregar("A1", 2)
        r = self.enviar("/venta/registrar", total="1")
        self.assertIn("confirme de nuevo", r.text)
        self.assertEqual((self.ventas(), self.stock("A1")), (0, 10))
        self.repo.conexion.execute("UPDATE productos SET stock = 1 WHERE codigo = 'A1'")
        r = self.enviar("/venta/registrar", total="300")
        self.assertIn("Se vació el carrito: Stock insuficiente", r.text.replace("&#39;", "'"))
        self.assertEqual((self.ventas(), self.carrito()), (0, {}))
        r = self.enviar("/venta/registrar", total="0")
        self.assertIn("La venta no tiene productos.", r.text)

    def test_PRU12_venta_completa_o_nada(self):
        venta = Venta((LineaVenta("A1", "Chocolate", 2, 150),
                       LineaVenta("B2", "Paleta de limón", 99, 25)), 2775)
        with self.assertRaises(StockInsuficienteError):
            self.repo.guardar_venta(venta)
        self.assertEqual((self.stock("A1"), self.ventas()), (10, 0))
        detalle = self.repo.conexion.execute("SELECT COUNT(*) FROM detalle_venta")
        self.assertEqual(detalle.fetchone()[0], 0)

    def test_PRU13_editar_producto(self):
        self.vender("A1", 1)
        self.enviar("/inventario/A1/editar", nombre="Chocolate negro", precio="2",
                    unidad="Barra de 100 g")
        self.assertEqual(self.repo.obtener_producto("A1"),
                         Producto("A1", "Chocolate negro", 200, 9, "Barra de 100 g"))
        for nombre, precio, mensaje in (("Turrón", "3", "Ya existe"),
                                        ("Otro", "x", "El precio")):
            r = self.enviar("/inventario/A1/editar", nombre=nombre, precio=precio,
                            unidad="Unidad")
            self.assertEqual(r.status_code, 400)
            self.assertIn(mensaje, r.text)
        self.assertEqual(self.repo.obtener_producto("A1").precio_centimos, 200)
        comprobante = self.cliente.get("/historial/1").text
        self.assertIn("Bs 1.50", comprobante)
        self.assertNotIn("Chocolate negro", comprobante)

    def test_PRU14_reponer_stock(self):
        self.enviar("/inventario/C3/reponer", cantidad="5")
        self.assertEqual(self.stock("C3"), 5)
        for cantidad in ("0", "-1", "2.5", "1000000"):
            with self.subTest(cantidad=cantidad):
                r = self.enviar("/inventario/C3/reponer", cantidad=cantidad)
                self.assertEqual(r.status_code, 400)
        self.assertEqual(self.stock("C3"), 5)

    def test_PRU15_eliminar_producto(self):
        self.vender("A1", 1)
        r = self.enviar("/inventario/A1/eliminar")
        self.assertIn("tiene ventas registradas", r.text)
        self.assertIsNotNone(self.repo.obtener_producto("A1"))
        foto = self.estaticos / "images/productos/B2.png"
        foto.parent.mkdir(parents=True)
        foto.write_bytes(PNG)
        self.agregar("B2", 1)
        self.enviar("/inventario/B2/eliminar")
        self.assertIsNone(self.repo.obtener_producto("B2"))
        self.assertEqual(self.carrito(), {})
        self.assertFalse(foto.exists())

    def test_PRU16_historial_y_comprobante(self):
        self.vender("A1", 2)
        self.vender("B2", 3)
        listado = self.cliente.get("/historial").text
        self.assertLess(listado.index("/historial/2"), listado.index("/historial/1"))
        self.assertIn("Bs 3.00", listado)
        comprobante = self.cliente.get("/historial/1").text
        for texto in ("Chocolate", "Bs 1.50", "Bs 3.00"):
            self.assertIn(texto, comprobante)
        self.assertEqual(self.cliente.get("/historial/999").status_code, 404)

    def test_PRU17_resumen(self):
        self.repo.agregar_producto(Producto("D4", "Diez", 100, 30))
        for n, stock in (("E5", 30), ("F6", 30), ("G7", 17), ("H8", 30)):
            self.repo.agregar_producto(Producto(n, "Dulce " + n, 100, stock))
        for codigo, cantidad in (("A1", 6), ("D4", 5), ("E5", 4), ("F6", 3),
                                 ("G7", 7), ("H8", 1)):
            self.vender(codigo, cantidad)
        from tienda.extras.reportes import ServicioReportes
        r = ServicioReportes(self.repo).resumen()
        self.assertEqual((r["productos"], r["ventas"], r["ingresos"]), (8, 6, 2900))
        # G7 queda con 10 (entra) y A1 con 4; los de 25 o más no entran.
        self.assertEqual(sorted(p.codigo for p in r["por_reponer"]),
                         ["A1", "B2", "C3", "G7"])
        self.assertEqual([fila[0] for fila in r["mas_vendidos"]],
                         ["G7", "A1", "D4", "E5", "F6"])

    def test_PRU27_unidad_de_venta(self):
        for unidad in ("", "100", "x" * 31, "<b>"):
            with self.subTest(unidad=unidad):
                r = self.registrar("Gomitas", unidad=unidad)
                self.assertEqual(r.status_code, 400)
        self.registrar("Gomitas", unidad="Bolsa de 100 g")
        self.assertIn("Bolsa de 100 g", self.cliente.get("/productos/").text)
        self.agregar("G001", 2)
        self.assertIn("2 × Bolsa de 100 g",
                      self.cliente.get("/venta/?carrito=1").text)
        self.enviar("/venta/registrar", total="200")
        # El comprobante conserva la unidad con la que se vendió.
        self.enviar("/inventario/G001/editar", nombre="Gomitas", precio="1",
                    unidad="Bolsa de 250 g")
        comprobante = self.cliente.get("/historial/1").text
        self.assertIn("2 × Bolsa de 100 g", comprobante)
        self.assertNotIn("Bolsa de 250 g", comprobante)

    def test_PRU28_base_anterior_se_actualiza(self):
        for tabla in ("productos", "detalle_venta"):
            self.repo.conexion.execute(
                f"ALTER TABLE {tabla} DROP COLUMN unidad_venta")
        nuevo = Repositorio(self.repo.dsn)
        self.addCleanup(nuevo.cerrar)
        self.assertEqual(nuevo.obtener_producto("A1"),
                         Producto("A1", "Chocolate", 150, 10, "Unidad"))

    def _cargar_500(self):
        for n in range(1, 498):
            self.repo.agregar_producto(Producto(f"P{n:04d}", f"Prueba {n}", 50, 100))
        self.assertEqual(self.productos(), 500)

    def test_PRU18_quinientos_productos(self):
        self._cargar_500()
        for ruta in ("/productos/", "/venta/", "/inventario", "/resumen"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.cliente.get(ruta).status_code, 200)
        self.assertEqual(len(self.app.productos.buscar("")), 500)

    def test_PRU19_tiempos_de_respuesta(self):
        self._cargar_500()
        servicio = ServicioVentas(self.repo)
        items = [ItemSolicitado(p.codigo, 1)
                 for p in self.repo.listar_productos() if p.stock > 0]
        operaciones = {
            "página de catálogo": lambda: self.cliente.get("/productos/"),
            "búsqueda": lambda: self.cliente.get("/productos/?q=prueba+497"),
            "registro de producto": lambda: self.registrar("Nuevo producto"),
            "cálculo (499 líneas)": lambda: servicio.calcular(items),
            "venta (499 líneas)": lambda: servicio.registrar(items),
        }
        for nombre, operacion in operaciones.items():
            inicio = time.perf_counter()
            operacion()
            duracion = time.perf_counter() - inicio
            print(f"\n    {nombre}: {duracion:.3f} s", end=" ")
            self.assertLess(duracion, 2.0, nombre)

    def test_PRU20_paginas_de_error(self):
        from tienda.web import MENSAJES_HTTP
        for respuesta, codigo in (
                (self.cliente.get("/no-existe"), 404),
                (self.cliente.get("/venta/vaciar"), 405),
                (self.cliente.post("/productos/",
                                   data={"nombre": "x" * (7 * 1024 * 1024)}), 413)):
            self.assertEqual(respuesta.status_code, codigo)
            self.assertIn(MENSAJES_HTTP[codigo], respuesta.text)
            self.assertNotIn("Traceback", respuesta.text)
        # Simula la pérdida de la base: se corta y no se puede volver a abrir.
        self.repo.dsn = "postgresql://u@127.0.0.1:1/x"
        self.repo.cerrar()
        r = self.cliente.get("/productos/")
        self.assertEqual(r.status_code, 500)
        self.assertIn("No se pudo acceder a la base de datos.", r.text)
        self.assertNotIn("Traceback", r.text)

    def test_PRU21_origen_externo_y_escucha_local(self):
        self.agregar("A1", 1)
        r = self.cliente.post("/venta/vaciar",
                              headers={"Origin": "http://otro.sitio"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.carrito(), {"A1": 1})
        principal = (RAIZ / "main.py").read_text(encoding="utf-8")
        self.assertIn('app.run(host="127.0.0.1"', principal)

    def test_anfitrion_ajeno(self):
        self.agregar("A1", 1)
        ajeno = {"Host": "otro.sitio:5000", "Origin": "http://otro.sitio:5000"}
        r = self.cliente.post("/venta/vaciar", headers=ajeno)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.carrito(), {"A1": 1})
        self.assertEqual(
            self.cliente.get("/productos/", headers=ajeno).status_code, 403)
        for anfitrion in ("127.0.0.1:5000", "localhost:8000"):
            r = self.cliente.get("/productos/", headers={"Host": anfitrion})
            self.assertEqual(r.status_code, 200, anfitrion)

    def test_reconexion_con_la_base(self):
        pid = self.repo.conexion.info.backend_pid
        administrar(f"SELECT pg_terminate_backend({pid})")
        for ruta in ("/productos/", "/historial"):
            self.assertEqual(self.cliente.get(ruta).status_code, 200, ruta)
        self.assertNotEqual(self.repo.conexion.info.backend_pid, pid)

    def test_PRU22_archivos_y_texto_maliciosos(self):
        for nombre, contenido in (("a.gif", b"GIF89a"), ("a.png", b"texto"),
                                  ("a.png", PNG + b"0" * (5 * 1024 * 1024))):
            with self.subTest(archivo=nombre):
                r = self.registrar(imagen=(io.BytesIO(contenido), nombre))
                self.assertEqual(r.status_code, 400)
        for texto in ("<b>x</b>", "a\x00b"):
            with self.subTest(texto=texto):
                self.assertEqual(self.registrar(texto).status_code, 400)
        self.assertEqual(self.productos(), 3)
        # Texto con forma de SQL: se guarda como texto y no se ejecuta.
        self.registrar("x' OR '1")
        self.assertEqual(self.repo.obtener_producto("G001").nombre, "x' OR '1")
        self.assertEqual(self.productos(), 4)

    def test_PRU23_producto_nuevo_sin_foto_ajena(self):
        fotos = self.estaticos / "images" / "productos"
        fotos.mkdir(parents=True)
        (fotos / "G001.png").write_bytes(PNG)  # archivo que ya existía
        r = self.registrar("Producto sin foto")
        self.assertIn("Producto G002 registrado.", r.text)
        self.assertNotIn("images/productos/G001.png", r.text)

    def test_PRU24_confirmaciones_y_menu(self):
        self.agregar("A1", 1)
        self.assertIn('data-confirmar="¿Registrar la venta',
                      self.cliente.get("/venta/?carrito=1").text)
        self.assertIn('data-confirmar="¿Está seguro de eliminar',
                      self.cliente.get("/inventario/B2").text)
        for ruta in ("/productos/", "/venta/", "/inventario", "/historial", "/resumen"):
            texto = self.cliente.get(ruta).text
            for enlace in ('href="/productos/"', 'href="/venta/"', 'href="/inventario"',
                           'href="/historial"', 'href="/resumen"'):
                self.assertIn(enlace, texto, ruta)

    def test_PRU25_arranque_y_recursos_locales(self):
        entorno = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
        for argumentos, mensaje in (
                ([], "Falta la dirección de PostgreSQL"),
                (["--dsn", "postgresql://u:secreta@127.0.0.1:1/x"],
                 "No se pudo abrir la base de datos")):
            r = subprocess.run(
                [sys.executable, str(RAIZ / "main.py"), "--sin-navegador", *argumentos],
                cwd=RAIZ, env=entorno, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 1)
            self.assertIn(mensaje, r.stdout)
            self.assertNotIn("secreta", r.stdout + r.stderr)
        for plantilla in (RAIZ / "tienda").rglob("*.html"):
            self.assertNotRegex(plantilla.read_text(encoding="utf-8"),
                                r'(src|href)="https?://', plantilla.name)

    def test_PRU26_capas_y_modo_basico(self):
        for archivo in (RAIZ / "tienda" / "negocio").glob("*.py"):
            for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
                modulos = []
                if isinstance(nodo, ast.ImportFrom):
                    modulos = [f"{nodo.module}.{a.name}" for a in nodo.names]
                elif isinstance(nodo, ast.Import):
                    modulos = [a.name for a in nodo.names]
                for modulo in modulos:
                    self.assertNotRegex(modulo, r"flask|psycopg|\.web|\.datos|\.extras")
        app = crear_app(self.repo, con_extras=False)
        app.static_folder = str(self.estaticos)
        basico = app.test_client()
        self.assertEqual(basico.get("/inventario").status_code, 404)
        basico.post("/productos/", data={"nombre": "Coco", "precio": "1", "stock": "2",
                                        "unidad": "Unidad"})
        basico.post("/venta/agregar", data={"codigo": "G001", "cantidad": "2"})
        basico.post("/venta/registrar", data={"total": "200"})
        self.assertEqual((self.ventas(), self.stock("G001")), (1, 0))


class CajaBlancaCalculo(Base):
    """CalculadoraVenta.calcular, V(G) = 4."""

    def setUp(self):
        super().setUp()
        self.calculadora = CalculadoraVenta(ValidadorStock(self.repo))

    def test_PRU29_lista_vacia(self):
        with self.assertRaises(DatoInvalidoError):
            self.calculadora.calcular([])

    def test_PRU30_un_elemento(self):
        venta = self.calculadora.calcular([ItemSolicitado("A1", 2)])
        self.assertEqual((len(venta.lineas), venta.total_centimos), (1, 300))

    def test_PRU31_varios_productos(self):
        venta = self.calculadora.calcular(
            [ItemSolicitado("A1", 2), ItemSolicitado("B2", 3)])
        self.assertEqual((len(venta.lineas), venta.total_centimos), (2, 375))

    def test_PRU32_codigos_repetidos(self):
        venta = self.calculadora.calcular(
            [ItemSolicitado("a1", 2), ItemSolicitado("A1", 3)])
        self.assertEqual((len(venta.lineas), venta.lineas[0].cantidad,
                          venta.total_centimos), (1, 5, 750))


class CajaBlancaStock(Base):
    """ValidadorStock.validar y los métodos que invoca, V(G) = 5."""

    def setUp(self):
        super().setUp()
        self.validador = ValidadorStock(self.repo)

    def test_PRU33_cantidad_no_entera(self):
        with self.assertRaises(DatoInvalidoError):
            self.validador.validar("A1", 1.5)

    def test_PRU34_cantidad_no_positiva(self):
        with self.assertRaises(DatoInvalidoError):
            self.validador.validar("A1", 0)

    def test_PRU35_producto_inexistente(self):
        with self.assertRaises(ProductoNoEncontradoError):
            self.validador.validar("ZZ9", 1)

    def test_PRU36_stock_insuficiente(self):
        with self.assertRaises(StockInsuficienteError):
            self.validador.validar("A1", 11)

    def test_PRU37_venta_posible(self):
        self.assertEqual(self.validador.validar("A1", 10).codigo, "A1")


if __name__ == "__main__":
    unittest.main()
