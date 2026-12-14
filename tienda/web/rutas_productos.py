"""Página de productos: registrar (RF1) y buscar (RF2)."""

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from tienda.errores import ErrorNegocio
from tienda.web.imagenes import (
    ErrorImagen, codigos_con_imagen, guardar_imagen_producto,
    validar_imagen_subida,
)

rutas = Blueprint("productos", __name__, url_prefix="/productos")
CAMPOS = ("nombre", "precio", "stock", "unidad")


def _codigo_nuevo():
    return current_app.productos.siguiente_codigo(codigos_con_imagen())


def _pagina(valores=None, errores=None, error=None, estado=200):
    # La ventana de registro se reabre si hay algo que corregir.
    abrir = bool(errores or error)
    q = request.args.get("q", "")
    producto_seleccionado = request.args.get("producto", "")
    buscado = producto_seleccionado or q
    try:
        productos, error_busqueda = current_app.productos.buscar(buscado), None
    except ErrorNegocio as problema:
        productos, error_busqueda, estado = [], str(problema), 400
    return render_template(
        "productos.html", productos=productos, q=q,
        producto_seleccionado=producto_seleccionado,
        codigo_nuevo=_codigo_nuevo(),
        error_busqueda=error_busqueda, valores=valores or {},
        errores=errores or {}, error_registro=error, abrir_registro=abrir,
    ), estado


@rutas.get("/")
def listar():
    return _pagina()


@rutas.post("/")
def registrar():
    valores = {campo: request.form.get(campo, "") for campo in CAMPOS}
    try:
        imagen = validar_imagen_subida(request.files.get("imagen"))
    except ErrorImagen as problema:
        return _pagina(valores, error=str(problema), estado=400)

    try:
        producto = current_app.productos.registrar(
            codigo=_codigo_nuevo(), **valores)
    except ErrorNegocio as problema:
        # Se conserva lo escrito para que el usuario lo corrija.
        errores = getattr(problema, "errores", {})
        general = None if errores else str(problema)
        return _pagina(valores, errores, general, estado=400)

    if imagen:
        try:
            guardar_imagen_producto(producto.codigo, imagen)
        except ErrorImagen as problema:
            current_app.logger.exception(
                "No se pudo guardar la imagen de %s.", producto.codigo)
            flash(
                f"Producto {producto.codigo} registrado, pero no se pudo "
                f"guardar su imagen: {problema}", "error")
            return redirect(url_for("productos.listar"))

    flash(f"Producto {producto.codigo} registrado.", "exito")
    return redirect(url_for("productos.listar"))
