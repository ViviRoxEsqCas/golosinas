"""Capa web (Flask): recibe los formularios y muestra las páginas."""

import secrets
import threading

from flask import Flask, abort, g, redirect, render_template, request, url_for
from werkzeug.exceptions import HTTPException

from tienda.datos.repositorio import ErrorBaseDatos
from tienda.negocio.servicio_productos import ServicioProductos
from tienda.negocio.servicio_ventas import ServicioVentas
from tienda.web import rutas_productos, rutas_venta
from tienda.web.comunes import formato_dinero
from tienda.web.imagenes import ruta_imagen

MENSAJES_HTTP = {
    403: "La solicitud no vino de esta aplicación.",
    404: "La página o el registro que busca no existe.",
    405: "Esa acción no se puede abrir de esta forma.",
    413: "Se envió demasiada información.",
}


# El servidor escucha solo en esta computadora: estos son sus únicos nombres.
ANFITRIONES_LOCALES = {"127.0.0.1", "localhost"}


def crear_app(repositorio, con_extras=True):
    """Arma la aplicación. Con con_extras=False quedan solo RF1 a RF4."""
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secrets.token_hex(16),
        MAX_CONTENT_LENGTH=6 * 1024 * 1024,
        CON_EXTRAS=con_extras,
    )
    app.repositorio = repositorio
    app.productos = ServicioProductos(repositorio)
    app.ventas = ServicioVentas(repositorio)
    app.carrito = []  # una sola caja: el carrito vive en el servidor
    app.jinja_env.filters["dinero"] = formato_dinero
    app.jinja_env.globals["ruta_imagen"] = ruta_imagen

    app.register_blueprint(rutas_productos.rutas)
    app.register_blueprint(rutas_venta.rutas)
    if con_extras:
        from tienda.extras.rutas import rutas as rutas_extras
        app.register_blueprint(rutas_extras)

    _proteger_solicitudes(app)
    _manejar_errores(app)

    @app.route("/")
    def inicio():
        return redirect(url_for("productos.listar"))

    return app


def _proteger_solicitudes(app):
    candado = threading.Lock()

    @app.before_request
    def antes():
        # Un dominio ajeno que apunte a 127.0.0.1 no puede usar la aplicación.
        if request.host.rsplit(":", 1)[0].lower() not in ANFITRIONES_LOCALES:
            abort(403)
        # Otra página web abierta en el navegador no puede enviar formularios.
        origen = request.headers.get("Origin")
        if request.method == "POST" and origen:
            if origen != request.host_url.rstrip("/"):
                abort(403)
        candado.acquire()  # una solicitud a la vez sobre la base y el carrito
        g.con_candado = True
        # Los archivos estáticos no usan la base y deben cargar aunque falle.
        if request.endpoint != "static":
            app.repositorio.comprobar_conexion()

    @app.teardown_request
    def despues(_error):
        if g.pop("con_candado", False):
            candado.release()


def _manejar_errores(app):
    """Ningún fallo muestra al usuario una traza técnica."""

    def pagina(codigo, mensaje):
        return render_template("error.html", codigo=codigo, mensaje=mensaje), codigo

    @app.errorhandler(HTTPException)
    def error_http(error):
        return pagina(error.code, MENSAJES_HTTP.get(error.code, "Solicitud no válida."))

    @app.errorhandler(ErrorBaseDatos)
    def error_base(error):
        app.logger.exception(error)
        return pagina(500, "No se pudo acceder a la base de datos.")

    @app.errorhandler(Exception)
    def error_inesperado(error):
        app.logger.exception(error)
        return pagina(500, "Ocurrió un error inesperado.")
