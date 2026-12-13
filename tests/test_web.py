"""Pruebas de las páginas (RF1 a RF4) simulando lo que envía el navegador."""

import shutil
import tempfile
import time
import unittest
from pathlib import Path

from cargar_500_productos import cargar
from tests.apoyo import PruebaConRepositorio
from tienda.datos.datos_iniciales import PRODUCTOS_EJEMPLO
from tienda.negocio import entradas
from tienda.web import crear_app


class TestWeb(PruebaConRepositorio):

    def setUp(self):
        super().setUp()
        self.app = crear_app(self.repo)
        self.cliente = self.app.test_client()

    def enviar(self, ruta, **datos):
        return self.cliente.post(ruta, data=datos, follow_redirects=True)

    def stock(self, codigo):
        return self.repo.obtener_producto(codigo).stock

    def test_registrar_producto(self):
        respuesta = self.enviar("/productos/", codigo="d4", nombre="Coco",
                                precio="0,50", stock="7")
        self.assertIn("Producto D4 registrado.", respuesta.text)
        self.assertEqual(self.stock("D4"), 7)

    def test_registro_con_errores_conserva_lo_escrito(self):
        respuesta = self.enviar("/productos/", codigo="d4", nombre="Coco",
                                precio="barato", stock="7")
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('value="barato"', respuesta.text)
        self.assertIn("El precio debe ser un número", respuesta.text)
        self.assertIsNone(self.repo.obtener_producto("D4"))

    def test_venta_completa(self):
        self.enviar("/venta/agregar", codigo="a1", cantidad="2")
        respuesta = self.enviar("/venta/agregar", codigo="B2", cantidad="1")
        self.assertIn("TOTAL:</small> Bs 3.25", respuesta.text)
        respuesta = self.enviar("/venta/registrar", total="325")
        self.assertIn("Venta N.º 1 registrada", respuesta.text)
        self.assertEqual((self.stock("A1"), self.stock("B2")), (8, 2))
        self.assertEqual(self.app.carrito, [])

    def test_reenviar_la_venta_no_la_duplica(self):
        self.enviar("/venta/agregar", codigo="A1", cantidad="1")
        self.enviar("/venta/registrar", total="150")
        self.enviar("/venta/registrar", total="150")
        self.assertEqual(self.stock("A1"), 9)

    def test_total_confirmado_distinto_no_registra(self):
        self.enviar("/venta/agregar", codigo="A1", cantidad="1")
        respuesta = self.enviar("/venta/registrar", total="1")
        self.assertIn("cambiaron", respuesta.text)
        self.assertEqual(self.stock("A1"), 10)

    def test_cantidades_invalidas_no_entran_al_carrito(self):
        for cantidad in ("", "0", "-1", "1.5", "dos", "1 0", "11", "9" * 30):
            with self.subTest(cantidad=cantidad):
                respuesta = self.enviar(
                    "/venta/agregar", codigo="A1", cantidad=cantidad)
                self.assertEqual(respuesta.status_code, 400)
                self.assertEqual(self.app.carrito, [])

    def test_quitar_y_vaciar(self):
        self.enviar("/venta/agregar", codigo="A1", cantidad="1")
        self.enviar("/venta/agregar", codigo="B2", cantidad="1")
        self.enviar("/venta/quitar", codigo="A1")
        self.assertEqual([i.codigo for i in self.app.carrito], ["B2"])
        self.enviar("/venta/vaciar")
        self.assertEqual(self.app.carrito, [])

    def test_muestra_la_foto_solo_si_existe_el_archivo(self):
        self.app.static_folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.app.static_folder)
        foto = 'src="/static/images/productos/'
        self.assertNotIn(foto, self.cliente.get("/productos/").text)
        carpeta = Path(self.app.static_folder) / "images" / "productos"
        carpeta.mkdir(parents=True)
        (carpeta / "a1.JPG").write_bytes(b"foto")
        (carpeta / "B2.txt").write_bytes(b"no es una foto")
        texto = self.cliente.get("/productos/").text
        self.assertIn(foto + "a1.JPG", texto)
        self.assertEqual(texto.count(foto), 1)

    def test_las_ventanas_modales_se_abren_cuando_corresponde(self):
        self.assertNotIn("data-abrir", self.cliente.get("/productos/").text)
        self.assertIn("data-abrir", self.cliente.get("/productos/?nuevo=1").text)
        self.assertIn("data-abrir", self.enviar("/productos/", codigo="@").text)
        self.assertNotIn("data-abrir", self.cliente.get("/venta/").text)
        self.enviar("/venta/agregar", codigo="A1", cantidad="1")
        respuesta = self.enviar("/venta/quitar", codigo="B2")
        self.assertIn("data-abrir", respuesta.text)

    def test_los_ejemplos_cumplen_las_reglas_de_entrada(self):
        codigos = [p.codigo for p in PRODUCTOS_EJEMPLO]
        self.assertEqual(len(codigos), len(set(codigos)))
        for p in PRODUCTOS_EJEMPLO:
            with self.subTest(codigo=p.codigo):
                self.assertEqual(entradas.leer_codigo(p.codigo), p.codigo)
                self.assertEqual(entradas.leer_nombre(p.nombre), p.nombre)

    def test_texto_malicioso_nunca_rompe_el_sistema(self):
        basura = ("", " ", "' OR 1=1 --", "<script>alert(1)</script>",
                  "\x00", "🍬", "9" * 5000, "../..", "%s{{7*7}}")
        formularios = {
            "/productos/": ("codigo", "nombre", "precio", "stock"),
            "/venta/agregar": ("codigo", "cantidad"),
            "/venta/quitar": ("codigo",),
            "/venta/registrar": ("total",),
        }
        for ruta, campos in formularios.items():
            for texto in basura:
                with self.subTest(ruta=ruta, texto=texto[:20]):
                    respuesta = self.enviar(ruta, **{c: texto for c in campos})
                    self.assertLess(respuesta.status_code, 500)
                    self.assertNotIn("<script>alert", respuesta.text)
        for texto in basura:
            self.assertLess(self.cliente.get(
                "/productos/", query_string={"q": texto}).status_code, 500)
        self.assertEqual(self.repo.contar_productos(), 3)

    def test_formulario_sin_campos(self):
        self.assertEqual(self.enviar("/productos/").status_code, 400)
        self.assertEqual(self.enviar("/venta/agregar").status_code, 400)

    def test_paginas_de_error(self):
        self.assertEqual(self.cliente.get("/no-existe").status_code, 404)
        self.assertEqual(self.cliente.get("/venta/vaciar").status_code, 405)
        self.assertEqual(
            self.enviar("/productos/", nombre="x" * 20000).status_code, 413)

    def test_rechaza_formularios_de_otro_sitio(self):
        respuesta = self.cliente.post(
            "/venta/vaciar", headers={"Origin": "http://otro.sitio"})
        self.assertEqual(respuesta.status_code, 403)

    def test_modo_basico_oculta_los_adicionales(self):
        cliente = crear_app(self.repo, con_extras=False).test_client()
        self.assertNotIn("Módulos adicionales", cliente.get("/productos/").text)
        self.assertEqual(cliente.get("/inventario").status_code, 404)

    def test_paginas_con_500_productos_en_menos_de_2_segundos(self):
        cargar(self.repo, 500)
        for ruta in ("/productos/", "/venta/", "/inventario", "/resumen"):
            with self.subTest(ruta=ruta):
                inicio = time.perf_counter()
                respuesta = self.cliente.get(ruta)
                self.assertLess(time.perf_counter() - inicio, 2.0)
                self.assertEqual(respuesta.status_code, 200)


if __name__ == "__main__":
    unittest.main()
