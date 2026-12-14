-- Reemplaza el catálogo por estos 20 productos. No borra el historial de ventas.
-- El precio se escribe en bolivianos; la tabla lo guarda en centavos (precio x 100).
BEGIN;

ALTER TABLE productos
    ADD COLUMN IF NOT EXISTS unidad_venta TEXT NOT NULL DEFAULT 'Unidad';

DELETE FROM productos;

INSERT INTO productos (codigo, nombre, precio_centimos, stock, unidad_venta)
SELECT codigo, nombre, ROUND(precio * 100)::BIGINT, stock, unidad
FROM (VALUES
    ('G001', 'Gomitas de ositos frutales', 8.00, 50, 'Bolsa de 100 g'),
    ('G002', 'Gomitas de lombrices acidas', 9.00, 40, 'Bolsa de 100 g'),
    ('G003', 'Gomitas de aros de durazno', 9.00, 35, 'Bolsa de 100 g'),
    ('G004', 'Gomitas de fresas azucaradas', 10.00, 35, 'Bolsa de 100 g'),
    ('G005', 'Chupetes rellenos de chicle', 5.00, 60, 'Unidad'),
    ('G006', 'Chupetes espiralados de frutas', 10.00, 80, 'Unidad'),
    ('G007', 'Paletas de caramelo surtidas', 4.00, 60, 'Unidad'),
    ('G008', 'Caramelos masticables de frutilla', 15.00, 50, 'Bolsa de 100 g'),
    ('G009', 'Caramelos masticables de uva', 18.00, 40, 'Bolsa de 100 g'),
    ('G010', 'Caramelos duros rellenos de frutas', 15.00, 50, 'Bolsa de 100 g'),
    ('G011', 'Malvaviscos de vainilla', 8.00, 30, 'Bolsa de 150 g'),
    ('G012', 'Malvaviscos cubiertos de chocolate', 18.00, 25, 'Bolsa de 150 g'),
    ('G013', 'Bombones rellenos de dulce de leche', 20.00, 30, 'Caja de 6 unidades'),
    ('G014', 'Trufas de chocolate', 25.00, 25, 'Caja de 6 unidades'),
    ('G015', 'Bocaditos crujientes de chocolate', 15.00, 30, 'Bolsa de 100 g'),
    ('G016', 'Galletitas rellenas de crema de fresa', 18.00, 35, 'Paquete de 6 unidades'),
    ('G017', 'Cubitos de gelatina azucarados', 8.00, 30, 'Vaso de 150 g'),
    ('G018', 'Rodajas de gelatina de frutas', 10.00, 35, 'Bandeja de 150 g'),
    ('G019', 'Algodon de azucar', 12.00, 20, 'Unidad'),
    ('G020', 'Confites de chocolate de colores', 10.00, 40, 'Bolsa de 100 g')
) AS datos (codigo, nombre, precio, stock, unidad);

COMMIT;
