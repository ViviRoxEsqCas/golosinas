"""Gestión del catálogo: registrar (RF1) y buscar (RF2) productos."""

import re
import unicodedata
from functools import partial

from tienda.errores import ProductoDuplicadoError
from tienda.modelos import Producto
from tienda.negocio import entradas


def simplificar(texto):
    """Minúsculas y sin acentos, para que 'limon' encuentre 'Limón'."""
    descompuesto = unicodedata.normalize("NFD", texto.casefold())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def comprobar_nombre_libre(repositorio, nombre, codigo_propio=None):
    """Impide dos productos con el mismo nombre (sin mirar acentos)."""
    for producto in repositorio.listar_productos():
        if producto.codigo == codigo_propio:
            continue
        if simplificar(producto.nombre) == simplificar(nombre):
            raise ProductoDuplicadoError(
                f"Ya existe un producto llamado '{producto.nombre}' "
                f"(código {producto.codigo})."
            )


class ServicioProductos:
    """Reglas del catálogo de productos."""

    def __init__(self, repositorio):
        self.repositorio = repositorio

    def siguiente_codigo(self, ocupados=()):
        """Genera el próximo código G seguido de al menos tres dígitos.

        Salta los códigos "ocupados" (en mayúsculas), por ejemplo los que ya
        tienen una fotografía guardada: un producto nuevo no debe heredarla.
        """
        mayor = 0
        for producto in self.repositorio.listar_productos():
            coincidencia = re.fullmatch(
                r"G([0-9]{3,})", producto.codigo, re.IGNORECASE)
            if coincidencia:
                mayor = max(mayor, int(coincidencia.group(1)))
        numero = mayor + 1
        while f"G{numero:03d}" in ocupados:
            numero += 1
        return f"G{numero:03d}"

    def registrar(self, codigo, nombre, precio, stock, unidad):
        """RF1. Recibe los textos del formulario y devuelve el Producto creado."""
        datos = entradas.leer_campos({
            "codigo": (entradas.leer_codigo, codigo),
            "nombre": (entradas.leer_nombre, nombre),
            "precio": (entradas.leer_precio, precio),
            "stock": (partial(entradas.leer_entero, campo="El stock"), stock),
            "unidad": (entradas.leer_unidad, unidad),
        })
        producto = Producto(
            datos["codigo"], datos["nombre"], datos["precio"], datos["stock"],
            datos["unidad"])
        if self.repositorio.obtener_producto(producto.codigo) is not None:
            raise ProductoDuplicadoError(
                f"Ya existe un producto con el código {producto.codigo}."
            )
        comprobar_nombre_libre(self.repositorio, producto.nombre)
        self.repositorio.agregar_producto(producto)
        return producto

    def buscar(self, texto=""):
        """RF2. Busca por parte del código o del nombre. Vacío devuelve todo."""
        buscado = simplificar(entradas.leer_busqueda(texto))
        return [
            producto
            for producto in self.repositorio.listar_productos()
            if buscado in simplificar(producto.codigo)
            or buscado in simplificar(producto.nombre)
        ]
