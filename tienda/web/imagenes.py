"""Fotografías de productos en static/images/, nombradas con el código."""

import os
from pathlib import Path
import secrets

from flask import current_app, g, url_for

EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp"}
TAMANO_MAXIMO_IMAGEN = 5 * 1024 * 1024


class ErrorImagen(ValueError):
    """Un archivo de imagen no es válido o no se pudo guardar."""


def validar_imagen_subida(archivo):
    """Devuelve (extensión, contenido) para una imagen permitida."""
    if archivo is None or not archivo.filename:
        return None

    extension = Path(archivo.filename).suffix.lower()
    if extension not in EXTENSIONES:
        raise ErrorImagen("La imagen debe ser JPG, PNG o WebP.")

    try:
        contenido = archivo.stream.read(TAMANO_MAXIMO_IMAGEN + 1)
    except OSError as error:
        raise ErrorImagen("No se pudo leer la imagen seleccionada.") from error

    if len(contenido) > TAMANO_MAXIMO_IMAGEN:
        raise ErrorImagen("La imagen no puede superar los 5 MB.")

    firmas = {
        ".jpg": lambda datos: datos.startswith(b"\xff\xd8\xff"),
        ".jpeg": lambda datos: datos.startswith(b"\xff\xd8\xff"),
        ".png": lambda datos: datos.startswith(b"\x89PNG\r\n\x1a\n"),
        ".webp": lambda datos: (
            len(datos) >= 12 and datos[:4] == b"RIFF" and datos[8:12] == b"WEBP"
        ),
    }
    if not contenido or not firmas[extension](contenido):
        raise ErrorImagen("El archivo seleccionado no es una imagen válida.")

    return extension, contenido


def _imagenes_producto(codigo):
    carpeta = Path(current_app.static_folder) / "images" / "productos"
    if not carpeta.exists():
        return []
    return [
        archivo for archivo in carpeta.iterdir()
        if archivo.is_file()
        and archivo.suffix.lower() in EXTENSIONES
        and archivo.stem.upper() == codigo.upper()
    ]


def guardar_imagen_producto(codigo, imagen):
    """Guarda la imagen con el código del producto y reemplaza la anterior."""
    extension, contenido = imagen
    carpeta = Path(current_app.static_folder) / "images" / "productos"
    temporal = carpeta / f".{codigo}-{secrets.token_hex(8)}.tmp"
    destino = carpeta / f"{codigo}{extension}"
    respaldos = []

    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        temporal.write_bytes(contenido)
        for anterior in _imagenes_producto(codigo):
            if anterior == destino:
                continue
            respaldo = carpeta / f".{anterior.name}-{secrets.token_hex(8)}.bak"
            os.replace(anterior, respaldo)
            respaldos.append((respaldo, anterior))
        os.replace(temporal, destino)
    except OSError as error:
        try:
            if temporal.exists():
                temporal.unlink()
        except OSError:
            current_app.logger.exception(
                "No se pudo limpiar la imagen temporal de %s.", codigo)
        for respaldo, anterior in reversed(respaldos):
            try:
                if respaldo.exists():
                    os.replace(respaldo, anterior)
            except OSError:
                current_app.logger.exception(
                    "No se pudo restaurar la imagen anterior de %s.", codigo)
        raise ErrorImagen("No se pudo guardar la imagen del producto.") from error

    for respaldo, _ in respaldos:
        try:
            respaldo.unlink()
        except OSError:
            current_app.logger.exception(
                "No se pudo limpiar una imagen reemplazada de %s.", codigo)


def eliminar_imagen_producto(codigo):
    """Elimina las imágenes cuyos nombres corresponden al código."""
    for imagen in _imagenes_producto(codigo):
        imagen.unlink()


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


def codigos_con_imagen():
    """Códigos (en mayúsculas) que ya tienen una fotografía de producto."""
    return set(_archivos("productos"))


def ruta_imagen(carpeta, nombre):
    """Dirección de la imagen, o None si todavía no existe."""
    archivo = _archivos(carpeta).get(nombre.upper())
    if archivo is None:
        return None
    partes = ["images", carpeta, archivo] if carpeta else ["images", archivo]
    return url_for("static", filename="/".join(partes))
