"""Utilidades de la capa web."""

MONEDA = "Bs"


def formato_dinero(centimos):
    return f"{MONEDA} {centimos // 100}.{centimos % 100:02d}"
