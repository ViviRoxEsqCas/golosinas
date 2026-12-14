"""Control de todo lo que escribe el usuario.

Cada función recibe el texto tal como llega del formulario y devuelve un dato
válido, o lanza DatoInvalidoError explicando qué está mal.
"""

import re
import unicodedata

from tienda.errores import DatoInvalidoError
from tienda.modelos import normalizar_codigo

LARGO_MAXIMO_CODIGO = 10
LARGO_MINIMO_LETRAS_NOMBRE = 2
LARGO_MAXIMO_NOMBRE = 60
LARGO_MAXIMO_UNIDAD = 30
ENTERO_MAXIMO = 1_000_000
PRECIO_MAXIMO_CENTIMOS = 100_000_000  # 1 000 000.00

# Letras y números separados, como máximo, por un guion: G001, CH-10
PATRON_CODIGO = re.compile(r"[A-Za-z0-9]+(-[A-Za-z0-9]+)*")
LETRAS = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ"
PATRON_NOMBRE = re.compile(rf"[{LETRAS}0-9 .,'()%&/+-]+")
PATRON_LETRA = re.compile(rf"[{LETRAS}]")
# [0-9] y no \d: \d también acepta cifras de otros alfabetos.
PATRON_ENTERO = re.compile(r"[0-9]{1,7}")
PATRON_PRECIO = re.compile(r"[0-9]{1,7}([.,][0-9]{1,2})?")


def leer_codigo(texto):
    codigo = texto.strip()
    if not codigo:
        raise DatoInvalidoError("El código es obligatorio.")
    if len(codigo) > LARGO_MAXIMO_CODIGO:
        raise DatoInvalidoError(
            f"El código no puede superar {LARGO_MAXIMO_CODIGO} caracteres."
        )
    # Se revisa antes de pasar a mayúsculas, que puede transformar símbolos.
    if not PATRON_CODIGO.fullmatch(codigo):
        raise DatoInvalidoError(
            "El código solo admite letras sin acento, números y guiones "
            "intermedios (ejemplo: G001 o CH-10)."
        )
    return normalizar_codigo(codigo)


def leer_nombre(texto):
    # NFC une la letra y su acento; split/join quita espacios sobrantes.
    nombre = " ".join(unicodedata.normalize("NFC", texto).split())
    if not nombre:
        raise DatoInvalidoError("El nombre es obligatorio.")
    if len(nombre) > LARGO_MAXIMO_NOMBRE:
        raise DatoInvalidoError(
            f"El nombre no puede superar {LARGO_MAXIMO_NOMBRE} caracteres."
        )
    if not PATRON_NOMBRE.fullmatch(nombre):
        raise DatoInvalidoError(
            "El nombre tiene caracteres no permitidos. Use letras, números, "
            "espacios y . , ' ( ) % & / + -"
        )
    if len(PATRON_LETRA.findall(nombre)) < LARGO_MINIMO_LETRAS_NOMBRE:
        raise DatoInvalidoError(
            "El nombre debe tener al menos 2 letras; no puede ser solo "
            "números o signos."
        )
    return nombre


def leer_unidad(texto):
    """Unidad de venta, por ejemplo 'Unidad' o 'Bolsa de 100 g'."""
    unidad = " ".join(unicodedata.normalize("NFC", texto).split())
    if not unidad:
        raise DatoInvalidoError("La unidad de venta es obligatoria.")
    if len(unidad) > LARGO_MAXIMO_UNIDAD:
        raise DatoInvalidoError(
            f"La unidad de venta no puede superar {LARGO_MAXIMO_UNIDAD} "
            "caracteres."
        )
    if not PATRON_NOMBRE.fullmatch(unidad):
        raise DatoInvalidoError(
            "La unidad de venta tiene caracteres no permitidos."
        )
    if not PATRON_LETRA.search(unidad):
        raise DatoInvalidoError(
            "La unidad de venta debe describirse con palabras "
            "(ejemplo: Bolsa de 100 g)."
        )
    return unidad


def leer_busqueda(texto):
    """La búsqueda puede ir vacía; si no, usa los caracteres de un nombre."""
    buscado = " ".join(unicodedata.normalize("NFC", texto).split())
    if len(buscado) > LARGO_MAXIMO_NOMBRE:
        raise DatoInvalidoError(
            f"La búsqueda no puede superar {LARGO_MAXIMO_NOMBRE} caracteres."
        )
    if buscado and not PATRON_NOMBRE.fullmatch(buscado):
        raise DatoInvalidoError("La búsqueda tiene caracteres no permitidos.")
    return buscado


def leer_entero(texto, campo):
    """Acepta solo enteros entre 0 y ENTERO_MAXIMO."""
    texto = texto.strip()
    if not texto:
        raise DatoInvalidoError(f"{campo} es obligatorio.")
    if not PATRON_ENTERO.fullmatch(texto):
        raise DatoInvalidoError(
            f"{campo} debe ser un número entero, sin letras, signos, puntos "
            "ni espacios."
        )
    valor = int(texto)
    if valor > ENTERO_MAXIMO:
        raise DatoInvalidoError(f"{campo} no puede superar {ENTERO_MAXIMO}.")
    return valor


def leer_cantidad(texto, campo="La cantidad"):
    """Entero mayor que cero."""
    valor = leer_entero(texto, campo)
    if valor == 0:
        raise DatoInvalidoError(f"{campo} debe ser mayor que cero.")
    return valor


def leer_precio(texto):
    """Convierte '1.50' o '1,50' en 150 céntimos."""
    texto = texto.strip()
    if not texto:
        raise DatoInvalidoError("El precio es obligatorio.")
    if not PATRON_PRECIO.fullmatch(texto):
        raise DatoInvalidoError(
            "El precio debe ser un número positivo con máximo 2 decimales, "
            "sin letras ni separador de miles (ejemplo: 1.50)."
        )
    entero, _, decimales = texto.replace(",", ".").partition(".")
    centimos = int(entero) * 100 + int(decimales.ljust(2, "0"))
    if centimos == 0:
        raise DatoInvalidoError("El precio debe ser mayor que cero.")
    if centimos > PRECIO_MAXIMO_CENTIMOS:
        raise DatoInvalidoError("El precio supera el máximo permitido.")
    return centimos


def leer_campos(lectores):
    """Valida varios campos y reúne todos sus errores a la vez.

    `lectores` es {campo: (función_de_lectura, texto)}.
    """
    valores, errores = {}, {}
    for campo, (leer, texto) in lectores.items():
        try:
            valores[campo] = leer(texto)
        except DatoInvalidoError as error:
            errores[campo] = str(error)
    if errores:
        raise DatoInvalidoError(" ".join(errores.values()), errores)
    return valores
