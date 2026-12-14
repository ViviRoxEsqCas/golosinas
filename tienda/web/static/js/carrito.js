/* Agrega productos sin recargar la página de venta. */
(function () {
  const formularios = document.querySelectorAll('form[data-carrito-agregar]');
  if (!formularios.length) return;

  function mostrarAviso(texto, error) {
    const anterior = document.querySelector('[data-carrito-aviso]');
    if (anterior) anterior.remove();

    const aviso = document.createElement('div');
    aviso.className = `visual-toast${error ? ' carrito-aviso-error' : ''}`;
    aviso.dataset.carritoAviso = 'true';
    aviso.setAttribute('role', error ? 'alert' : 'status');
    aviso.setAttribute('aria-live', error ? 'assertive' : 'polite');
    aviso.textContent = texto;
    document.body.appendChild(aviso);
    window.setTimeout(() => aviso.remove(), 4800);
  }

  formularios.forEach((formulario) => {
    formulario.addEventListener('submit', async (evento) => {
      evento.preventDefault();
      const boton = formulario.querySelector(
        'button[type="submit"], button:not([type])');
      if (boton && boton.disabled) return;
      if (boton) {
        boton.disabled = true;
        boton.setAttribute('aria-busy', 'true');
      }

      try {
        let respuesta;
        try {
          respuesta = await fetch(formulario.action, {
            method: 'POST',
            body: new FormData(formulario),
            headers: {
              'Accept': 'application/json',
              'X-Requested-With': 'XMLHttpRequest'
            }
          });
        } catch (error) {
          if (!(error instanceof TypeError)) throw error;
          mostrarAviso('No se pudo conectar con el servidor. Inténtalo otra vez.', true);
          return;
        }

        if (!(respuesta.headers.get('content-type') || '').includes('application/json')) {
          mostrarAviso('El servidor no pudo completar la solicitud.', true);
          return;
        }

        let resultado;
        try {
          resultado = await respuesta.json();
        } catch (error) {
          if (!(error instanceof SyntaxError)) throw error;
          mostrarAviso('El servidor devolvió una respuesta inválida.', true);
          return;
        }

        if (!respuesta.ok || !resultado.ok) {
          mostrarAviso(resultado.mensaje || 'No se pudo agregar el producto.', true);
          return;
        }

        const contenido = document.getElementById('carritoContenido');
        if (!contenido) {
          mostrarAviso('No se pudo actualizar el contenido del carrito.', true);
          return;
        }
        contenido.innerHTML = resultado.contenido;
        document.querySelectorAll('[data-cart-count]').forEach((contador) => {
          contador.textContent = resultado.unidades;
        });
        document.querySelectorAll('[data-cart-total]').forEach((total) => {
          total.textContent = resultado.total;
        });
        formulario.reset();
        mostrarAviso(resultado.mensaje, false);
      } finally {
        if (boton) {
          boton.disabled = false;
          boton.removeAttribute('aria-busy');
        }
      }
    });
  });
})();
