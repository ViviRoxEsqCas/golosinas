"""Páginas de los módulos adicionales."""

from flask import (
    Blueprint, abort, current_app, flash, redirect, render_template, request,
    url_for,
)

from tienda.errores import ErrorNegocio, ProductoNoEncontradoError
from tienda.extras.inventario import ServicioInventario
from tienda.extras.reportes import STOCK_BAJO, ServicioReportes

rutas = Blueprint("extras", __name__, template_folder="templates")


def _inventario():
    return ServicioInventario(current_app.repositorio)


def _reportes():
    return ServicioReportes(current_app.repositorio)


def _producto_o_404(codigo):
    try:
        return _inventario().obtener(codigo)
    except ErrorNegocio:
        abort(404)


@rutas.get("/inventario")
def inventario():
    buscado = request.args.get("q", "")
    try:
        productos, error_busqueda, estado = current_app.productos.buscar(buscado), None, 200
    except ErrorNegocio as problema:
        productos, error_busqueda, estado = [], str(problema), 400
    return render_template(
        "extras/inventario.html", productos=productos, q=buscado,
        error_busqueda=error_busqueda), estado


def _pagina_editar(producto, valores=None, errores=None, error=None, estado=200):
    if valores is None:
        precio = producto.precio_centimos
        valores = {"nombre": producto.nombre,
                   "precio": f"{precio // 100}.{precio % 100:02d}"}
    return render_template(
        "extras/editar.html", producto=producto, valores=valores,
        errores=errores or {}, error=error), estado


@rutas.get("/inventario/<codigo>")
def editar(codigo):
    return _pagina_editar(_producto_o_404(codigo))


def _aplicar(codigo, campos, operacion, mensaje):
    """Ejecuta una operación del formulario y muestra su resultado."""
    producto = _producto_o_404(codigo)
    valores = {c: request.form.get(c, "") for c in campos}
    try:
        resultado = operacion(producto.codigo, **valores)
    except ProductoNoEncontradoError:
        abort(404)
    except ErrorNegocio as problema:
        errores = getattr(problema, "errores", {})
        general = None if errores else str(problema)
        # Los campos que no venían en este formulario muestran el valor actual.
        precio = producto.precio_centimos
        mostrados = {"nombre": producto.nombre,
                     "precio": f"{precio // 100}.{precio % 100:02d}", **valores}
        return _pagina_editar(producto, mostrados, errores, general, 400)
    flash(mensaje.format(p=resultado), "exito")
    return redirect(url_for("extras.inventario"))


@rutas.post("/inventario/<codigo>/editar")
def guardar(codigo):
    return _aplicar(codigo, ("nombre", "precio"), _inventario().editar,
                    "Producto {p.codigo} actualizado.")


@rutas.post("/inventario/<codigo>/reponer")
def reponer(codigo):
    return _aplicar(codigo, ("cantidad",), _inventario().reponer,
                    "Stock de {p.codigo} actualizado: {p.stock} unidades.")


@rutas.post("/inventario/<codigo>/eliminar")
def eliminar(codigo):
    return _aplicar(codigo, (), _inventario().eliminar,
                    "Producto {p.codigo} eliminado.")


@rutas.get("/historial")
def historial():
    return render_template("extras/historial.html", ventas=_reportes().historial())


@rutas.get("/historial/<int:numero>")
def comprobante(numero):
    # Un número enorme no cabe en SQLite; se trata como inexistente.
    venta = _reportes().comprobante(numero) if numero < 2**63 else None
    if venta is None:
        abort(404)
    return render_template("extras/comprobante.html", venta=venta)


@rutas.get("/especiales")
def especiales():
    return render_template("extras/especiales.html")


@rutas.get("/preferencias")
def preferencias():
    return render_template("extras/preferencias.html")


@rutas.get("/resumen")
def resumen():
    return render_template(
        "extras/resumen.html", r=_reportes().resumen(), minimo=STOCK_BAJO)
