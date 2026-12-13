"""Pruebas de registro (RF1) y búsqueda (RF2) de productos."""

from tests.apoyo import PruebaConRepositorio
from tienda.errores import DatoInvalidoError, ProductoDuplicadoError
from tienda.negocio.servicio_productos import ServicioProductos


class TestRegistrarProducto(PruebaConRepositorio):

    def setUp(self):
        super().setUp()
        self.servicio = ServicioProductos(self.repo)

    def test_registro_valido(self):
        self.servicio.registrar(" d4 ", "  Gomitas   dulces ", "1,5", "20")
        producto = self.repo.obtener_producto("D4")
        self.assertEqual(
            (producto.nombre, producto.precio_centimos, producto.stock),
            ("Gomitas dulces", 150, 20))

    def test_valores_limite_validos(self):
        producto = self.servicio.registrar(
            "ABCDEFGHIJ", "x" * 60, "0.01", "0")
        self.assertEqual((producto.precio_centimos, producto.stock), (1, 0))
        producto = self.servicio.registrar("MAX", "yy", "1000000", "1000000")
        self.assertEqual(producto.stock, 1_000_000)

    def test_codigo_duplicado(self):
        with self.assertRaises(ProductoDuplicadoError):
            self.servicio.registrar("a1", "Otro", "1", "1")
        self.assertEqual(self.repo.obtener_producto("A1").nombre, "Chocolate")

    def test_nombre_duplicado_sin_mirar_acentos(self):
        with self.assertRaises(ProductoDuplicadoError):
            self.servicio.registrar("D4", "TURRON", "1", "1")

    def test_informa_todos_los_campos_erroneos_a_la_vez(self):
        with self.assertRaises(DatoInvalidoError) as contexto:
            self.servicio.registrar("@", "123", "abc", "-1")
        self.assertEqual(
            sorted(contexto.exception.errores),
            ["codigo", "nombre", "precio", "stock"])

    def test_datos_invalidos(self):
        casos = {
            "codigo vacío": ("", "N", "1", "1"),
            "codigo de 11 caracteres": ("A" * 11, "N", "1", "1"),
            "codigo con espacio": ("A 1", "N", "1", "1"),
            "nombre vacío": ("D4", "   ", "1", "1"),
            "nombre de 61 caracteres": ("D4", "x" * 61, "1", "1"),
            "nombre solo números": ("D4", "12345", "1", "1"),
            "nombre solo signos": ("D4", "...", "1", "1"),
            "nombre con una letra": ("D4", "A 1", "1", "1"),
            "nombre con símbolos": ("D4", "Dulce <b>", "1", "1"),
            "nombre con emoji": ("D4", "Dulce 🍬", "1", "1"),
            "codigo solo guiones": ("---", "Dulce", "1", "1"),
            "codigo que termina en guion": ("A-", "Dulce", "1", "1"),
            "codigo con acento": ("Ñ1", "Dulce", "1", "1"),
            "codigo con símbolo que cambia al pasar a mayúsculas": ("ß", "Dulce", "1", "1"),
            "precio con letras": ("D4", "Dulce", "1a", "1"),
            "precio con miles": ("D4", "Dulce", "1,000.50", "1"),
            "precio científico": ("D4", "Dulce", "1e3", "1"),
            "stock con letras": ("D4", "Dulce", "1", "diez"),
            "stock en otro alfabeto": ("D4", "Dulce", "1", "١٢"),
            "precio vacío": ("D4", "N", "", "1"),
            "precio cero": ("D4", "N", "0.00", "1"),
            "precio negativo": ("D4", "N", "-1", "1"),
            "precio con 3 decimales": ("D4", "N", "1.999", "1"),
            "precio no numérico": ("D4", "N", "abc", "1"),
            "precio sobre el máximo": ("D4", "N", "1000000.01", "1"),
            "stock vacío": ("D4", "N", "1", ""),
            "stock negativo": ("D4", "N", "1", "-1"),
            "stock decimal": ("D4", "N", "1", "2.5"),
            "stock sobre el máximo": ("D4", "N", "1", "1000001"),
        }
        for nombre, datos in casos.items():
            with self.subTest(nombre):
                with self.assertRaises(DatoInvalidoError):
                    self.servicio.registrar(*datos)
        self.assertEqual(self.repo.contar_productos(), 3)


class TestBuscarProductos(PruebaConRepositorio):

    def setUp(self):
        super().setUp()
        self.servicio = ServicioProductos(self.repo)

    def codigos(self, texto):
        return [p.codigo for p in self.servicio.buscar(texto)]

    def test_texto_vacio_devuelve_todo(self):
        self.assertEqual(self.codigos("  "), ["A1", "B2", "C3"])

    def test_por_codigo(self):
        self.assertEqual(self.codigos("b2"), ["B2"])

    def test_por_parte_del_nombre(self):
        self.assertEqual(self.codigos("choco"), ["A1"])

    def test_sin_distinguir_acentos_ni_mayusculas(self):
        self.assertEqual(self.codigos("LIMON"), ["B2"])
        self.assertEqual(self.codigos("turrón"), ["C3"])

    def test_busqueda_con_caracteres_no_permitidos(self):
        for texto in ("<script>", "100 $", "x" * 61):
            with self.subTest(texto=texto):
                with self.assertRaises(DatoInvalidoError):
                    self.servicio.buscar(texto)

    def test_sin_coincidencias(self):
        self.assertEqual(self.codigos("zzz"), [])
