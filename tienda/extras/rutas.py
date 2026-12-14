"""Páginas de los módulos adicionales."""

from flask import (
    Blueprint, abort, current_app, flash, redirect, render_template, request,
    url_for,
)

from tienda.errores import ErrorNegocio, ProductoNoEncontradoError
from tienda.extras.inventario import ServicioInventario
from tienda.extras.reportes import STOCK_BAJO, ServicioReportes
from tienda.web.imagenes import (
    ErrorImagen, eliminar_imagen_producto, guardar_imagen_producto,
    validar_imagen_subida,
)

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
                   "precio": f"{precio // 100}.{precio % 100:02d}",
                   "unidad": producto.unidad}
    return render_template(
        "extras/editar.html", producto=producto, valores=valores,
        errores=errores or {}, error=error), estado


@rutas.get("/inventario/<codigo>")
def editar(codigo):
    return _pagina_editar(_producto_o_404(codigo))


def _pagina_editar_con_error(producto, valores, problema, estado=400):
    errores = getattr(problema, "errores", {})
    general = None if errores else str(problema)
    precio = producto.precio_centimos
    mostrados = {
        "nombre": producto.nombre,
        "precio": f"{precio // 100}.{precio % 100:02d}",
        "unidad": producto.unidad,
        **valores,
    }
    return _pagina_editar(producto, mostrados, errores, general, estado)


def _aplicar(codigo, campos, operacion, mensaje):
    """Ejecuta una operación del formulario y muestra su resultado."""
    producto = _producto_o_404(codigo)
    valores = {c: request.form.get(c, "") for c in campos}
    try:
        resultado = operacion(producto.codigo, **valores)
    except ProductoNoEncontradoError:
        abort(404)
    except ErrorNegocio as problema:
        return _pagina_editar_con_error(producto, valores, problema)
    flash(mensaje.format(p=resultado), "exito")
    return redirect(url_for("extras.inventario"))


@rutas.post("/inventario/<codigo>/editar")
def guardar(codigo):
    producto = _producto_o_404(codigo)
    valores = {campo: request.form.get(campo, "") for campo in ("nombre", "precio", "unidad")}
    try:
        imagen = validar_imagen_subida(request.files.get("imagen"))
    except ErrorImagen as problema:
        return _pagina_editar(
            producto, valores, error=str(problema), estado=400)

    try:
        actualizado = _inventario().editar(codigo, **valores)
    except ProductoNoEncontradoError:
        abort(404)
    except ErrorNegocio as problema:
        return _pagina_editar_con_error(producto, valores, problema)

    if imagen:
        try:
            guardar_imagen_producto(actualizado.codigo, imagen)
        except ErrorImagen as problema:
            current_app.logger.exception(
                "No se pudo guardar la nueva imagen de %s.", actualizado.codigo)
            flash(
                f"Los datos se guardaron, pero no se pudo reemplazar la imagen: "
                f"{problema}", "error")
            return redirect(url_for("extras.editar", codigo=actualizado.codigo))

    flash(f"Producto {actualizado.codigo} actualizado.", "exito")
    return redirect(url_for("extras.inventario"))


@rutas.post("/inventario/<codigo>/reponer")
def reponer(codigo):
    return _aplicar(codigo, ("cantidad",), _inventario().reponer,
                    "Stock de {p.codigo} actualizado: {p.stock} unidades.")


@rutas.post("/inventario/<codigo>/eliminar")
def eliminar(codigo):
    producto = _producto_o_404(codigo)
    try:
        eliminado = _inventario().eliminar(codigo)
    except ProductoNoEncontradoError:
        abort(404)
    except ErrorNegocio as problema:
        return _pagina_editar_con_error(producto, {}, problema)

    estaba_en_carrito = any(
        item.codigo == eliminado.codigo for item in current_app.carrito)
    if estaba_en_carrito:
        current_app.carrito = [
            item for item in current_app.carrito
            if item.codigo != eliminado.codigo
        ]

    try:
        eliminar_imagen_producto(eliminado.codigo)
    except OSError:
        current_app.logger.exception(
            "No se pudo eliminar la imagen de %s.", eliminado.codigo)
        detalle_carrito = (
            " También se retiró del carrito." if estaba_en_carrito else "")
        flash(
            f"Producto {eliminado.codigo} eliminado, pero no se pudo borrar "
            f"su imagen.{detalle_carrito}", "error")
        return redirect(url_for("extras.inventario"))

    detalle_carrito = (
        " También se retiró del carrito existente." if estaba_en_carrito else "")
    flash(f"Producto {eliminado.codigo} eliminado.{detalle_carrito}", "exito")
    return redirect(url_for("extras.inventario"))


@rutas.get("/historial")
def historial():
    return render_template("extras/historial.html", ventas=_reportes().historial())


@rutas.get("/historial/<int:numero>")
def comprobante(numero):
    # Un número enorme no cabe en BIGINT; se trata como inexistente.
    venta = _reportes().comprobante(numero) if numero < 2**63 else None
    if venta is None:
        abort(404)
    return render_template("extras/comprobante.html", venta=venta)


@rutas.get("/resumen")
def resumen():
    return render_template(
        "extras/resumen.html", r=_reportes().resumen(), minimo=STOCK_BAJO)
