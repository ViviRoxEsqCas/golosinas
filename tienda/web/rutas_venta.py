"""Página de venta: carrito, total (RF4) y registro de la venta (RF3)."""

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from tienda.errores import ErrorNegocio
from tienda.modelos import ItemSolicitado
from tienda.negocio import entradas

rutas = Blueprint("venta", __name__, url_prefix="/venta")


def _calcular_carrito():
    """Devuelve la Venta del carrito, o None si está vacío."""
    if not current_app.carrito:
        return None
    try:
        return current_app.ventas.calcular(current_app.carrito)
    except ErrorNegocio as problema:
        # El catálogo o el stock cambiaron después de armar el carrito.
        current_app.carrito = []
        flash(f"Se vació el carrito: {problema}", "error")
        return None


def _pagina(valores=None, errores=None, error=None, estado=200,
            error_carrito=None):
    buscado = request.args.get("q", "")
    try:
        productos, error_busqueda = current_app.productos.buscar(buscado), None
    except ErrorNegocio as problema:
        productos, error_busqueda, estado = [], str(problema), 400
    venta = _calcular_carrito()
    abrir = bool(error_carrito or request.args.get("carrito"))
    return render_template(
        "venta.html", productos=productos, q=buscado, venta=venta,
        error_busqueda=error_busqueda, errores=errores or {}, error=error,
        error_carrito=error_carrito, abrir_carrito=abrir,
        valores=valores or {"codigo": "", "cantidad": "1"},
    ), estado


def _volver():
    return redirect(url_for("venta.ver"))


@rutas.get("/")
def ver():
    return _pagina()


@rutas.post("/agregar")
def agregar():
    valores = {c: request.form.get(c, "") for c in ("codigo", "cantidad")}
    try:
        datos = entradas.leer_campos({
            "codigo": (entradas.leer_codigo, valores["codigo"]),
            "cantidad": (entradas.leer_cantidad, valores["cantidad"]),
        })
        nuevo = ItemSolicitado(datos["codigo"], datos["cantidad"])
        venta = current_app.ventas.calcular(current_app.carrito + [nuevo])
    except ErrorNegocio as problema:
        errores = getattr(problema, "errores", {})
        general = None if errores else str(problema)
        return _pagina(valores, errores, general, estado=400)
    current_app.carrito = [ItemSolicitado(x.codigo, x.cantidad) for x in venta.lineas]
    agregado = next(x for x in venta.lineas if x.codigo == nuevo.codigo)
    flash(f"{agregado.nombre} agregado al carrito.", "toast")
    if request.form.get("desde_tarjeta"):  # vuelve a la misma tarjeta
        return redirect(url_for("venta.ver", _anchor=f"p-{agregado.codigo}"))
    return _volver()


@rutas.post("/quitar")
def quitar():
    codigo = request.form.get("codigo", "")
    current_app.carrito = [i for i in current_app.carrito if i.codigo != codigo]
    return redirect(url_for("venta.ver", carrito=1))  # sigue abierto


@rutas.post("/vaciar")
def vaciar():
    current_app.carrito = []
    return _volver()


@rutas.post("/registrar")
def registrar():
    try:
        venta = current_app.ventas.calcular(current_app.carrito)
        # El total confirmado en pantalla debe seguir siendo el real.
        if request.form.get("total") != str(venta.total_centimos):
            flash("El carrito o los precios cambiaron. Revise el total y "
                  "confirme de nuevo.", "error")
            return _volver()
        venta = current_app.ventas.registrar(current_app.carrito)
    except ErrorNegocio as problema:
        return _pagina(error_carrito=str(problema), estado=400)
    current_app.carrito = []
    flash(f"Venta N.º {venta.numero} registrada el {venta.fecha}. "
          f"Total: {current_app.jinja_env.filters['dinero'](venta.total_centimos)}",
          "exito")
    return _volver()
