"""Fotografías que coloca el usuario en la carpeta static/images/.

No se guardan en la base de datos: basta copiar el archivo con el nombre
indicado en cada espacio (por ejemplo images/productos/G001.jpg).
"""

from pathlib import Path

from flask import current_app, g, url_for

EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp"}


def _archivos(carpeta):
    """{NOMBRE: archivo} de una carpeta. Cada carpeta se lee una vez por solicitud."""
    if "imagenes" not in g:
        g.imagenes = {}
    if carpeta not in g.imagenes:
        ruta = Path(current_app.static_folder) / "images" / carpeta
        g.imagenes[carpeta] = {
            archivo.stem.upper(): archivo.name
            for archivo in sorted(ruta.glob("*"))
            if archivo.suffix.lower() in EXTENSIONES
        }
    return g.imagenes[carpeta]


def ruta_imagen(carpeta, nombre):
    """Dirección de la imagen, o None si todavía no existe."""
    archivo = _archivos(carpeta).get(nombre.upper())
    if archivo is None:
        return None
    partes = ["images", carpeta, archivo] if carpeta else ["images", archivo]
    return url_for("static", filename="/".join(partes))
