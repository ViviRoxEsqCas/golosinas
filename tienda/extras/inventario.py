"""Módulo adicional: editar, reponer y eliminar productos."""

from dataclasses import replace
from functools import partial

from tienda.errores import (
    DatoInvalidoError,
    OperacionNoPermitidaError,
    ProductoNoEncontradoError,
)
from tienda.extras.datos import DatosExtras
from tienda.negocio import entradas
from tienda.negocio.servicio_productos import comprobar_nombre_libre


class ServicioInventario:

    def __init__(self, repositorio):
        self.repositorio = repositorio
        self.datos = DatosExtras(repositorio)

    def obtener(self, codigo):
        producto = self.repositorio.obtener_producto(entradas.leer_codigo(codigo))
        if producto is None:
            raise ProductoNoEncontradoError(f"No existe el producto '{codigo}'.")
        return producto

    def editar(self, codigo, nombre, precio, unidad):
        """Cambia nombre, precio y unidad de venta. El código no cambia."""
        producto = self.obtener(codigo)
        nuevos = entradas.leer_campos({
            "nombre": (entradas.leer_nombre, nombre),
            "precio": (entradas.leer_precio, precio),
            "unidad": (entradas.leer_unidad, unidad),
        })
        comprobar_nombre_libre(self.repositorio, nuevos["nombre"], producto.codigo)
        self.datos.actualizar_producto(
            producto.codigo, nuevos["nombre"], nuevos["precio"],
            nuevos["unidad"])
        return replace(producto, nombre=nuevos["nombre"],
                       precio_centimos=nuevos["precio"], unidad=nuevos["unidad"])

    def reponer(self, codigo, cantidad):
        """Suma unidades al stock. Devuelve el producto actualizado."""
        producto = self.obtener(codigo)
        leer = partial(entradas.leer_cantidad, campo="La cantidad a reponer")
        unidades = entradas.leer_campos({"cantidad": (leer, cantidad)})["cantidad"]
        if producto.stock + unidades > entradas.ENTERO_MAXIMO:
            mensaje = f"El stock no puede superar {entradas.ENTERO_MAXIMO}."
            raise DatoInvalidoError(mensaje, {"cantidad": mensaje})
        self.datos.sumar_stock(producto.codigo, unidades)
        return replace(producto, stock=producto.stock + unidades)

    def eliminar(self, codigo):
        """Solo se eliminan productos sin ventas, para no perder el historial."""
        producto = self.obtener(codigo)
        if self.datos.tiene_ventas(producto.codigo):
            raise OperacionNoPermitidaError(
                f"'{producto.nombre}' tiene ventas registradas y no se puede "
                "eliminar.")
        self.datos.eliminar_producto(producto.codigo)
        return producto
