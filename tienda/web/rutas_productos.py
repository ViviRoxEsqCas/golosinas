"""Página de productos: registrar (RF1) y buscar (RF2)."""

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from tienda.errores import ErrorNegocio

rutas = Blueprint("productos", __name__, url_prefix="/productos")
CAMPOS = ("codigo", "nombre", "precio", "stock")


def _pagina(valores=None, errores=None, error=None, estado=200):
    # La ventana de registro se abre si se pidió o si hay algo que corregir.
    abrir = bool(request.args.get("nuevo") or errores or error)
    buscado = request.args.get("q", "")
    try:
        productos, error_busqueda = current_app.productos.buscar(buscado), None
    except ErrorNegocio as problema:
        productos, error_busqueda, estado = [], str(problema), 400
    return render_template(
        "productos.html", productos=productos, q=buscado,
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
        producto = current_app.productos.registrar(**valores)
    except ErrorNegocio as problema:
        # Se conserva lo escrito para que el usuario lo corrija.
        errores = getattr(problema, "errores", {})
        general = None if errores else str(problema)
        return _pagina(valores, errores, general, estado=400)
    flash(f"Producto {producto.codigo} registrado.", "exito")
    return redirect(url_for("productos.listar"))
