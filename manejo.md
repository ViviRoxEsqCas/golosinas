# Como funciona el sistema por dentro

Este documento explica, paso a paso y con palabras sencillas, que ocurre cuando el usuario usa el sistema.

## Ruta principal de una accion

```text
Pagina en el navegador
        |
        v
Ruta Flask
        |
        v
Servicio del negocio
        |
        v
Base de datos PostgreSQL
        |
        v
Respuesta mostrada al usuario
```

Las rutas son las puertas de entrada del sistema. Cuando el usuario presiona un boton o envia un formulario, la solicitud llega a una ruta HTTP.

- Las rutas de productos estan en `tienda/web/rutas_productos.py`.
- Las rutas de ventas estan en `tienda/web/rutas_venta.py`.
- Las reglas del sistema estan en `tienda/negocio/`.
- Los datos se guardan en `tienda/datos/repositorio.py`.

## RF1. Registrar productos

### Que hace el usuario

1. Abre **Registrar golosina**.
2. Escribe el nombre, precio y stock.
3. Opcionalmente selecciona una fotografia.
4. Presiona **Guardar producto**.

### Movimiento de la ruta

```text
Formulario del navegador
        |
        v
POST /productos/
        |
        v
rutas_productos.registrar()
        |
        v
ServicioProductos.registrar()
        |
        v
Validacion de los datos
        |
        v
Repositorio.agregar_producto()
        |
        v
INSERT en la tabla productos
        |
        v
Regreso a /productos/
```

### Que ocurre

La ruta recibe los datos escritos por el usuario. El servicio verifica que el nombre, precio y stock sean correctos. Luego se comprueba que no exista un codigo o nombre igual.

Si todo esta bien, el sistema crea el producto y lo guarda en PostgreSQL. Si hay un error, vuelve a la pagina y muestra el mensaje junto al dato incorrecto.

### Codigo relacionado

- Formulario: `tienda/web/templates/productos.html`
- Ruta: `tienda/web/rutas_productos.py`
- Reglas: `tienda/negocio/servicio_productos.py`
- Validacion: `tienda/negocio/entradas.py`
- Guardado: `tienda/datos/repositorio.py`

## RF2. Buscar productos

### Que hace el usuario

1. Escribe una parte del nombre o del codigo.
2. El sistema muestra los productos que coinciden.

### Movimiento de la ruta

```text
Buscador del navegador
        |
        v
GET /productos/?q=texto
        |
        v
rutas_productos.listar()
        |
        v
ServicioProductos.buscar()
        |
        v
Repositorio.listar_productos()
        |
        v
Consulta a PostgreSQL
        |
        v
Muestra los resultados en productos.html
```

### Que ocurre

La ruta toma el texto escrito en `q`. El sistema lo convierte a minusculas y elimina los acentos para facilitar la busqueda.

Por ejemplo:

- `limon` puede encontrar `Limón`.
- `a1` puede encontrar el producto cuyo codigo es `A1`.

Si el buscador esta vacio, el sistema muestra todos los productos.

### Codigo relacionado

- Buscador: `tienda/web/templates/productos.html`
- Ruta: `tienda/web/rutas_productos.py`
- Reglas de busqueda: `tienda/negocio/servicio_productos.py`
- Consulta: `tienda/datos/repositorio.py`

## RF3. Registrar ventas

### Que hace el usuario

1. Selecciona una golosina.
2. Escribe la cantidad.
3. Presiona **Agregar al carrito**.
4. Revisa el carrito.
5. Presiona **Registrar venta**.

### Movimiento de la ruta

```text
Seleccion del producto
        |
        v
POST /venta/agregar
        |
        v
rutas_venta.agregar()
        |
        v
ServicioVentas.calcular()
        |
        v
Valida la cantidad y el stock
        |
        v
Guarda temporalmente la linea en app.carrito
        |
        v
Mostrar el carrito actualizado
```

Cuando el usuario presiona **Registrar venta**, ocurre el siguiente recorrido:

```text
POST /venta/registrar
        |
        v
rutas_venta.registrar()
        |
        v
ServicioVentas.registrar()
        |
        v
Calculo y nueva validacion del stock
        |
        v
Repositorio.guardar_venta()
        |
        v
Guardar venta y descontar stock
        |
        v
Vaciar el carrito
```

### Que ocurre

Agregar al carrito solo prepara la compra; no cambia aun el stock.

Al registrar la venta, el sistema vuelve a revisar los precios y existencias. Luego realiza todas las operaciones juntas:

1. Guarda la venta.
2. Guarda los productos vendidos.
3. Reduce el stock.

Si una operacion falla, ninguna queda guardada parcialmente.

### Codigo relacionado

- Pagina de venta: `tienda/web/templates/venta.html`
- Rutas: `tienda/web/rutas_venta.py`
- Coordinacion: `tienda/negocio/servicio_ventas.py`
- Validacion: `tienda/negocio/validacion_stock.py`
- Guardado: `tienda/datos/repositorio.py`

## RF4. Calcular el total

### Que hace el usuario

El usuario agrega uno o varios productos al carrito y el sistema muestra el total.

### Movimiento de la ruta

```text
Producto y cantidad
        |
        v
ServicioVentas.calcular()
        |
        v
CalculadoraVenta.calcular()
        |
        v
Busca el precio del producto
        |
        v
Multiplica cantidad por precio
        |
        v
Suma todos los productos
        |
        v
Muestra el total al usuario
```

### Que ocurre

Si un producto cuesta `3.00 Bs` y el usuario agrega `2` unidades, el subtotal es:

```text
2 x 3.00 = 6.00 Bs
```

Si el carrito contiene varios productos, el sistema suma todos los subtotales para obtener el total final.

Si el mismo producto se agrega varias veces, el sistema suma las cantidades y verifica el stock total.

### Codigo relacionado

- Calculo: `tienda/negocio/calculo_venta.py`
- Coordinacion: `tienda/negocio/servicio_ventas.py`
- Modelos: `tienda/modelos.py`
- Vista: `tienda/web/templates/venta.html`

## RNF1. Manejar 500 productos

El sistema utiliza PostgreSQL para guardar los productos y puede consultar hasta 500 o mas registros.

La prueba `test_PRU18_quinientos_productos` carga 500 productos y visita las paginas principales. Esta prueba verifica que el catalogo siga funcionando y que pueda mostrar todos los productos.

### Recorrido al revisar 500 productos

```text
Crear 500 productos
        |
        v
Guardar cada uno en PostgreSQL
        |
        v
Abrir el catalogo
        |
        v
Lista todos los productos
        |
        v
Verifica que sean 500
```

## RNF2. Responder en menos de dos segundos

El sistema busca terminar las operaciones principales en menos de `2 segundos`.

La prueba `test_PRU19_tiempos_de_respuesta` revisa estas acciones con 500 productos:

- Abrir el catalogo.
- Buscar un producto.
- Registrar un producto.
- Calcular una venta.
- Registrar una venta.

Cada accion debe tardar menos de 2 segundos.

## Resumen del recorrido

| Requerimiento | Ruta principal | Resultado |
|---|---|---|
| RF1 - Registrar producto | `POST /productos/` | Guarda un producto |
| RF2 - Buscar producto | `GET /productos/?q=texto` | Muestra coincidencias |
| RF3 - Registrar venta | `POST /venta/registrar` | Guarda la venta y reduce el stock |
| RF4 - Calcular total | Al agregar o revisar el carrito | Calcula el total |
| RNF1 - 500 productos | Consultas a PostgreSQL | El catalogo conserva 500 registros |
| RNF2 - Menos de 2 segundos | Todas las operaciones principales | Cada prueba mide el tiempo |

## Si ocurre un error

Algunas situaciones habituales son:

- Nombre o codigo repetido.
- Precio o cantidad incorrecta.
- No hay suficiente stock.
- No existe el producto.
- No se puede conectar con PostgreSQL.

Cuando ocurre una de estas situaciones, la ruta envia el error al navegador y el usuario recibe un mensaje claro. No se guarda una venta o producto si los datos no son correctos.
