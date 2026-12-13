"""Acceso a la base de datos SQLite para los requisitos del proyecto."""

import sqlite3
from dataclasses import replace
from datetime import datetime

from tienda.errores import StockInsuficienteError
from tienda.modelos import Producto

ESQUEMA = """
CREATE TABLE IF NOT EXISTS productos (
    codigo          TEXT PRIMARY KEY,
    nombre          TEXT NOT NULL,
    precio_centimos INTEGER NOT NULL CHECK (precio_centimos > 0),
    stock           INTEGER NOT NULL CHECK (stock >= 0)
);
CREATE TABLE IF NOT EXISTS ventas (
    numero          INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha           TEXT NOT NULL,
    total_centimos  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS detalle_venta (
    numero_venta    INTEGER NOT NULL REFERENCES ventas (numero),
    codigo          TEXT NOT NULL,
    nombre          TEXT NOT NULL,  -- como se llamaba al venderlo
    cantidad        INTEGER NOT NULL CHECK (cantidad > 0),
    precio_centimos INTEGER NOT NULL,
    PRIMARY KEY (numero_venta, codigo)
);
"""


class Repositorio:
    """Guarda y consulta productos y ventas."""

    def __init__(self, ruta=":memory:"):
        # El servidor web atiende en varios hilos; la aplicación los pone en
        # fila con un candado, así que pueden compartir la conexión.
        self.conexion = sqlite3.connect(ruta, check_same_thread=False)
        self.conexion.execute("PRAGMA foreign_keys = ON")
        self.conexion.executescript(ESQUEMA)

    def cerrar(self):
        self.conexion.close()

    def agregar_producto(self, producto):
        with self.conexion:  # confirma al salir; revierte si hay un error
            self.conexion.execute(
                "INSERT INTO productos VALUES (?, ?, ?, ?)",
                (producto.codigo, producto.nombre,
                 producto.precio_centimos, producto.stock),
            )

    def obtener_producto(self, codigo):
        """Devuelve el Producto con ese código, o None si no existe."""
        fila = self.conexion.execute(
            "SELECT codigo, nombre, precio_centimos, stock "
            "FROM productos WHERE codigo = ?",
            (codigo,),
        ).fetchone()
        if fila is None:
            return None
        return Producto(*fila)

    def listar_productos(self):
        filas = self.conexion.execute(
            "SELECT codigo, nombre, precio_centimos, stock "
            "FROM productos ORDER BY codigo"
        )
        return [Producto(*fila) for fila in filas]

    def contar_productos(self):
        return self.conexion.execute("SELECT COUNT(*) FROM productos").fetchone()[0]

    def guardar_venta(self, venta):
        """Guarda la venta y descuenta el stock en una sola transacción.

        Si algún producto no tiene existencias suficientes, no se guarda nada.
        Devuelve la venta con su número y fecha.
        """
        fecha = datetime.now().isoformat(sep=" ", timespec="seconds")
        with self.conexion:
            numero = self.conexion.execute(
                "INSERT INTO ventas (fecha, total_centimos) VALUES (?, ?)",
                (fecha, venta.total_centimos),
            ).lastrowid
            for linea in venta.lineas:
                self._descontar_stock(linea)
                self.conexion.execute(
                    "INSERT INTO detalle_venta VALUES (?, ?, ?, ?, ?)",
                    (numero, linea.codigo, linea.nombre,
                     linea.cantidad, linea.precio_centimos),
                )
        return replace(venta, numero=numero, fecha=fecha)

    def _descontar_stock(self, linea):
        # La condición "stock >= ?" es una segunda barrera contra la sobreventa,
        # útil si dos programas usan la misma base de datos.
        cursor = self.conexion.execute(
            "UPDATE productos SET stock = stock - ? "
            "WHERE codigo = ? AND stock >= ?",
            (linea.cantidad, linea.codigo, linea.cantidad),
        )
        if cursor.rowcount != 1:
            raise StockInsuficienteError(
                f"No hay stock suficiente de '{linea.nombre}'."
            )
