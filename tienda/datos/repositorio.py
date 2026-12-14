"""Acceso a la base de datos PostgreSQL para los requisitos del proyecto."""

from dataclasses import replace
from datetime import datetime

import psycopg

from tienda.errores import StockInsuficienteError
from tienda.modelos import Producto

# Error base de la capa de datos: las demás capas lo usan sin importar psycopg.
ErrorBaseDatos = psycopg.Error

# BIGINT conserva el rango de 64 bits que tenía SQLite con INTEGER.
ESQUEMA = """
CREATE TABLE IF NOT EXISTS productos (
    codigo          TEXT PRIMARY KEY,
    nombre          TEXT NOT NULL,
    precio_centimos BIGINT NOT NULL CHECK (precio_centimos > 0),
    stock           BIGINT NOT NULL CHECK (stock >= 0),
    unidad_venta    TEXT NOT NULL DEFAULT 'Unidad'
);
CREATE TABLE IF NOT EXISTS ventas (
    numero          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fecha           TEXT NOT NULL,
    total_centimos  BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS detalle_venta (
    numero_venta    BIGINT NOT NULL REFERENCES ventas (numero),
    codigo          TEXT NOT NULL,
    nombre          TEXT NOT NULL,  -- como se llamaba al venderlo
    cantidad        BIGINT NOT NULL CHECK (cantidad > 0),
    precio_centimos BIGINT NOT NULL,
    unidad_venta    TEXT NOT NULL DEFAULT 'Unidad',
    PRIMARY KEY (numero_venta, codigo)
);
-- Bases creadas antes de existir la unidad de venta: se agrega sin borrar datos.
ALTER TABLE productos
    ADD COLUMN IF NOT EXISTS unidad_venta TEXT NOT NULL DEFAULT 'Unidad';
ALTER TABLE detalle_venta
    ADD COLUMN IF NOT EXISTS unidad_venta TEXT NOT NULL DEFAULT 'Unidad';
"""


class Repositorio:
    """Guarda y consulta productos y ventas.

    `dsn` es la dirección de conexión, por ejemplo
    "postgresql://usuario:clave@localhost:5432/golosinas".
    """

    def __init__(self, dsn):
        # autocommit: cada consulta suelta se confirma sola y no deja una
        # transacción abierta; las escrituras usan transaction() explícito.
        # El servidor web atiende en varios hilos; la aplicación los pone en
        # fila con un candado, así que pueden compartir la conexión.
        self.dsn = dsn
        self.conexion = psycopg.connect(dsn, autocommit=True)
        try:
            self.conexion.execute(ESQUEMA)
        except psycopg.Error:
            self.conexion.close()
            raise

    def destino(self):
        """Texto "base @ servidor:puerto" (sin usuario ni contraseña)."""
        datos = self.conexion.info
        return f"{datos.dbname} @ {datos.host}:{datos.port}"

    def comprobar_conexion(self):
        """Si la conexión se cortó (p. ej. PostgreSQL se reinició), abre otra.

        Si el servidor sigue sin responder, lanza ErrorBaseDatos.
        """
        try:
            self.conexion.execute("SELECT 1")
        except psycopg.OperationalError:
            self.conexion.close()
            self.conexion = psycopg.connect(self.dsn, autocommit=True)

    def cerrar(self):
        self.conexion.close()

    def agregar_producto(self, producto):
        with self.conexion.transaction():  # confirma al salir; revierte si hay error
            self.conexion.execute(
                "INSERT INTO productos (codigo, nombre, precio_centimos, stock, "
                "unidad_venta) VALUES (%s, %s, %s, %s, %s)",
                (producto.codigo, producto.nombre,
                 producto.precio_centimos, producto.stock, producto.unidad),
            )

    def obtener_producto(self, codigo):
        """Devuelve el Producto con ese código, o None si no existe."""
        fila = self.conexion.execute(
            "SELECT codigo, nombre, precio_centimos, stock, unidad_venta "
            "FROM productos WHERE codigo = %s",
            (codigo,),
        ).fetchone()
        if fila is None:
            return None
        return Producto(*fila)

    def listar_productos(self):
        filas = self.conexion.execute(
            "SELECT codigo, nombre, precio_centimos, stock, unidad_venta "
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
        with self.conexion.transaction():
            numero = self.conexion.execute(
                "INSERT INTO ventas (fecha, total_centimos) VALUES (%s, %s) "
                "RETURNING numero",
                (fecha, venta.total_centimos),
            ).fetchone()[0]
            for linea in venta.lineas:
                self._descontar_stock(linea)
                self.conexion.execute(
                    "INSERT INTO detalle_venta (numero_venta, codigo, nombre, "
                    "cantidad, precio_centimos, unidad_venta) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (numero, linea.codigo, linea.nombre,
                     linea.cantidad, linea.precio_centimos, linea.unidad),
                )
        return replace(venta, numero=numero, fecha=fecha)

    def _descontar_stock(self, linea):
        # La condición "stock >= %s" es una segunda barrera contra la sobreventa,
        # útil si dos programas usan la misma base de datos.
        cursor = self.conexion.execute(
            "UPDATE productos SET stock = stock - %s "
            "WHERE codigo = %s AND stock >= %s",
            (linea.cantidad, linea.codigo, linea.cantidad),
        )
        if cursor.rowcount != 1:
            raise StockInsuficienteError(
                f"No hay stock suficiente de '{linea.nombre}'."
            )
