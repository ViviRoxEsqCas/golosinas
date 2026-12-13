# Sistema de Venta de Golosinas

Proyecto 3 · Ingeniería de Software · Enfoque de aseguramiento de la calidad (QSA)

## Qué hace

Es una aplicación web que se ejecuta en su propia computadora y se usa desde el navegador.

### A. Requisitos del proyecto (lo que pide el enunciado)

| Requisito | Función | Página |
|---|---|---|
| RF1 | Registrar productos | **Productos** |
| RF2 | Buscar productos por código o nombre | **Productos** y **Nueva venta** |
| RF3 | Registrar ventas y descontar stock | **Nueva venta** |
| RF4 | Calcular subtotales y total | **Nueva venta** |

### B. Módulos adicionales (no los pide el enunciado)

| Módulo | Función |
|---|---|
| Inventario | Editar nombre y precio, reponer stock, eliminar productos sin ventas |
| Historial | Lista de ventas y comprobante de cada una |
| Especiales | Vitrina con espacios para fotografías de colecciones |
| Preferencias | Mostrar u ocultar los stickers |
| Resumen | Totales, productos por reponer y más vendidos |

Todo lo adicional vive en `tienda/extras/`. Para mostrar **solo lo que pide el enunciado**:

```
python main.py --basico
```

## Instalación

Se necesita **Python 3.9 o superior** y un servidor **PostgreSQL 12 o superior** (probado en la 16).
Desde la carpeta del proyecto:

```
python -m pip install -r requirements.txt
```

**1. Crear la base de datos.** Si no tiene PostgreSQL, una forma rápida es Docker:

```
docker run --name golosinas-pg -e POSTGRES_PASSWORD=clave -e POSTGRES_DB=golosinas -p 5432:5432 -d postgres:16
docker exec golosinas-pg createdb -U postgres golosinas_test
```

Con un PostgreSQL ya instalado: `createdb golosinas` y `createdb golosinas_test`.

**2. Indicar la dirección de conexión** (la plantilla está en `.env.example`):

```
# Linux y macOS
export DATABASE_URL="postgresql://postgres:clave@localhost:5432/golosinas"

# Windows (PowerShell)
$env:DATABASE_URL = "postgresql://postgres:clave@localhost:5432/golosinas"

# Windows (cmd)
set DATABASE_URL=postgresql://postgres:clave@localhost:5432/golosinas
```

También puede usar `python main.py --dsn "postgresql://..."`. **No suba contraseñas a
GitHub**: `.env` está en `.gitignore`, pero la dirección con clave no debe escribirse en
ningún archivo que se publique.

## Ejecución

```
python main.py
```

Se abre el navegador en `http://127.0.0.1:5000`. Para detener el sistema, pulse `Ctrl+C`
en la consola. Si el puerto está ocupado (en macOS suele estarlo el 5000), use
`python main.py --puerto 8000`.

La primera vez se crean las tablas (en el esquema `public` de la base) con 12 golosinas
bolivianas, con precios en bolivianos. Son **precios referenciales**: algunos se tomaron de
un supermercado en línea (amarket.com.bo) y los artesanales son estimados; revíselos antes
de presentar. Para volver al estado inicial, detenga el programa y vacíe las tablas:

```
psql "$DATABASE_URL" -c "TRUNCATE detalle_venta, ventas, productos RESTART IDENTITY"
```

Demostración con 500 productos (usa un esquema aparte, `demo_500`, en la misma base):

```
python cargar_500_productos.py
python main.py --esquema demo_500
```

## Pruebas

Necesitan una base PostgreSQL **de pruebas**, distinta de la real, indicada en
`TEST_DATABASE_URL`. Cada prueba crea un esquema propio (`prueba_...`) y lo elimina al
terminar. Sin esa variable, las pruebas se **omiten** (el resultado dice `skipped`).

```
export TEST_DATABASE_URL="postgresql://postgres:clave@localhost:5432/golosinas_test"
python -m unittest -v
```

Ver los tiempos medidos para RNF2:

```
python -m unittest tests.test_rendimiento -v
```

Cobertura de líneas y decisiones (opcional, útil para caja blanca):

```
python -m pip install -r requirements-dev.txt
python -m coverage run -m unittest
python -m coverage report
```

Las pruebas usan esquemas temporales: nunca modifican los datos de `DATABASE_URL`.

## Arquitectura

```
navegador
    ↓  formularios
web       (Flask: recibe los datos y muestra las páginas)
    ↓
negocio   (reglas, validaciones, cálculo y stock)
    ↓
datos     (PostgreSQL)
```

`modelos.py` y `errores.py` son comunes. `extras/` usa las capas anteriores, pero los
requisitos RF1 a RF4 no dependen de ella.

## Estructura y responsabilidad de cada archivo

| Archivo | Responsabilidad |
|---|---|
| `main.py` | Inicia el servidor y abre el navegador |
| `cargar_500_productos.py` | Genera el esquema de demostración con 500 productos |
| `tienda/modelos.py` | Clases `Producto`, `ItemSolicitado`, `LineaVenta`, `Venta` |
| `tienda/errores.py` | Errores de negocio con mensajes para el usuario |
| `tienda/datos/repositorio.py` | Clase `Repositorio`: tablas, consultas y transacciones |
| `tienda/datos/datos_iniciales.py` | Productos de ejemplo |
| `tienda/negocio/entradas.py` | Control de todo lo que escribe el usuario |
| `tienda/negocio/servicio_productos.py` | Registrar (RF1) y buscar (RF2) |
| **`tienda/negocio/calculo_venta.py`** | **Módulo 1: cálculo de venta (RF4)** |
| **`tienda/negocio/validacion_stock.py`** | **Módulo 2: validación de stock** |
| `tienda/negocio/servicio_ventas.py` | Registrar la venta (RF3) |
| `tienda/web/__init__.py` | Crea la aplicación, protege las solicitudes y maneja errores |
| `tienda/web/comunes.py` | Formato de dinero |
| `tienda/web/rutas_productos.py` | Página de productos |
| `tienda/web/rutas_venta.py` | Carrito, total y registro de la venta |
| `tienda/web/templates/` | Páginas HTML (`base`, `macros`, `productos`, `venta`, `error`) |
| `tienda/web/static/` | Estilos, scripts, fuentes y fotos (ver Diseño) |
| `tienda/extras/inventario.py` | Editar, reponer y eliminar |
| `tienda/extras/reportes.py` | Historial, comprobante y resumen |
| `tienda/extras/datos.py` | Consultas de los módulos adicionales |
| `tienda/extras/rutas.py` | Páginas de los módulos adicionales |
| `tienda/extras/templates/` | HTML de los módulos adicionales |
| `tests/apoyo.py` | Datos iniciales comunes de las pruebas |
| `tests/test_*.py` | Pruebas de los requisitos, las páginas y el rendimiento |
| `tests/extras/` | Pruebas de los módulos adicionales |

## Diseño y fotografías

La interfaz usa las hojas de estilo, la barra lateral, los stickers y las tipografías de la
maqueta de referencia. Las fuentes van incluidas (licencia OFL) y los iconos de carrito,
recibo y gráfico son de Lucide (ISC). No hace falta internet.

El carrito se abre en una ventana modal con el botón del carrito (arriba o flotante, en
**Nueva venta**). El registro de productos también es una ventana modal.

**Fotografías:** copie cada archivo en `tienda/web/static/images/` con el nombre que muestra
su espacio (`.jpg`, `.jpeg`, `.png` o `.webp`) y recargue la página.

| Espacio | Archivo | Proporción |
|---|---|---|
| Foto de cada producto | `productos/G001.jpg` (el código) | 4:5 |
| Portada del catálogo | `portada.jpg` | 16:10 |
| Ventana de registro (se elige una al azar) | `modal/modal-ambient-01.jpg` a `03` | 4:3 |
| Especiales | `especiales/especial-01.jpg` a `03` | 1:1 |

| Archivo | Contenido |
|---|---|
| `static/css/styles.css`, `components.css`, `responsive.css` | Estilos de la maqueta |
| `static/css/sistema.css` | Formularios, tablas y carrito |
| `static/js/sidebar.js` | Barra lateral (contraer y menú móvil) |
| `static/js/modal.js` | Ventanas modales y confirmaciones |
| `static/js/preferencias.js` | Mostrar u ocultar stickers |
| `web/imagenes.py` | Busca las fotografías |
| `web/templates/iconos.html` | Iconos |

## Reglas de entrada

| Dato | Se acepta | Se rechaza, por ejemplo |
|---|---|---|
| Código | 1 a 10: letras sin acento, números y guiones intermedios. Único; se guarda en mayúsculas | `A 1`, `Ñ1`, `---`, `A-` |
| Nombre | Hasta 60: letras, números, espacios y `. , ' ( ) % & / + -`; al menos 2 letras. Único, sin mirar acentos | `12345`, `...`, `<b>`, emojis |
| Precio | De 0.01 a 1 000 000, máximo 2 decimales (punto o coma) | `abc`, `-1`, `0`, `1.999`, `1,000.50`, `1e3` |
| Stock inicial | Entero de 0 a 1 000 000 | `-1`, `2.5`, `diez` |
| Cantidad a vender o reponer | Entero mayor que 0 | `0`, `1.5`, `1 0` |
| Búsqueda | Vacía o hasta 60 caracteres de los permitidos en un nombre | `<script>`, `$` |

Toda la validación se hace en el servidor y se muestra junto al campo; lo escrito se
conserva para corregirlo. Si un producto se agrega dos veces, sus cantidades se suman y
se valida el total. El stock solo se descuenta al registrar la venta, y la venta se
guarda completa o no se guarda.

## Criterios de calidad considerados

| Atributo | Cómo se aborda | Cómo se comprueba |
|---|---|---|
| Funcionalidad | RF1 a RF4 en la capa de negocio | Pruebas unitarias |
| Fiabilidad y robustez | Validación de entradas, transacciones, restricciones en la base | Casos inválidos, límites y reversión |
| Mantenibilidad y modularidad | Capas y una responsabilidad por archivo | Revisión del código |
| Comprensibilidad y complejidad | Métodos cortos y condiciones simples | Complejidad ciclomática |
| Testeabilidad | La lógica no depende de la pantalla | Un esquema aislado por prueba |
| Usabilidad | Menú por secciones, mensajes por campo, confirmación de venta | Demostración y prueba con usuarios (pendiente) |
| Seguridad básica | Solo accesible desde la propia computadora, consultas con parámetros, texto escapado | `test_web.py` |
| Eficiencia | PostgreSQL local | `test_rendimiento.py` y prueba de páginas en `test_web.py` |
| Portabilidad | Python, navegador y PostgreSQL; dos dependencias (Flask y psycopg) | Ejecutar las pruebas en cada sistema de destino |

**Sobre las normas ISO:** el proyecto toma sus atributos como guía; **no se declara
conformidad ni certificación** con ninguna norma.

## Límites del alcance

No incluye usuarios ni contraseñas, impuestos, descuentos ni anulación de ventas.
Está pensado para **una sola caja**: el carrito es único y se pierde al detener el
programa. Usa el servidor de desarrollo de Flask en `127.0.0.1`; **no está preparado
para publicarse en internet**.

## Guion corto para la presentación

1. **Productos:** enviar el formulario con letras en precio y stock, y números en el nombre.
2. Registrar un producto correcto e intentar repetir su código.
3. Buscar `limon` (encuentra "Paleta de limón").
4. **Nueva venta:** agregar dos productos, abrir el carrito y ver subtotales y total.
5. Pedir 6 unidades de `G009` (hay 5): el sistema lo impide.
6. Registrar la venta y mostrar que el stock bajó.
7. **Adicionales:** ver el comprobante, reponer stock y revisar el resumen.
8. Abrir la demostración (`python main.py --esquema demo_500`) y ejecutar las pruebas.
