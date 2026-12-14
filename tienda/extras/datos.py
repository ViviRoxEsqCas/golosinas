"""Consultas SQL que solo usan los módulos adicionales."""


class DatosExtras:

    def __init__(self, repositorio):
        self.conexion = repositorio.conexion

    def actualizar_producto(self, codigo, nombre, precio_centimos, unidad):
        with self.conexion.transaction():
            self.conexion.execute(
                "UPDATE productos SET nombre = %s, precio_centimos = %s, "
                "unidad_venta = %s WHERE codigo = %s",
                (nombre, precio_centimos, unidad, codigo))

    def sumar_stock(self, codigo, cantidad):
        with self.conexion.transaction():
            self.conexion.execute(
                "UPDATE productos SET stock = stock + %s WHERE codigo = %s",
                (cantidad, codigo))

    def eliminar_producto(self, codigo):
        with self.conexion.transaction():
            self.conexion.execute(
                "DELETE FROM productos WHERE codigo = %s", (codigo,))

    def tiene_ventas(self, codigo):
        fila = self.conexion.execute(
            "SELECT 1 FROM detalle_venta WHERE codigo = %s LIMIT 1", (codigo,))
        return fila.fetchone() is not None

    def listar_ventas(self):
        """(numero, fecha, total, unidades), de la más reciente a la más antigua."""
        return self.conexion.execute(
            "SELECT v.numero, v.fecha, v.total_centimos, "
            "CAST(SUM(d.cantidad) AS BIGINT) "
            "FROM ventas v JOIN detalle_venta d ON d.numero_venta = v.numero "
            "GROUP BY v.numero ORDER BY v.numero DESC").fetchall()

    def obtener_venta(self, numero):
        return self.conexion.execute(
            "SELECT numero, fecha, total_centimos FROM ventas WHERE numero = %s",
            (numero,)).fetchone()

    def obtener_lineas(self, numero):
        return self.conexion.execute(
            "SELECT codigo, nombre, cantidad, precio_centimos, unidad_venta "
            "FROM detalle_venta WHERE numero_venta = %s ORDER BY codigo",
            (numero,)).fetchall()

    def mas_vendidos(self, limite):
        return self.conexion.execute(
            "SELECT codigo, MAX(nombre), CAST(SUM(cantidad) AS BIGINT) AS unidades, "
            "unidad_venta FROM detalle_venta GROUP BY codigo, unidad_venta "
            "ORDER BY unidades DESC, codigo LIMIT %s", (limite,)).fetchall()
