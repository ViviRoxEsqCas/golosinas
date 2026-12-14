/* Ventanas modales: abrir, cerrar, foto ambiental al azar y confirmaciones. */
(function () {
  const confirmar = document.getElementById('modalConfirmar');
  const mensaje = document.getElementById('modalMensaje');
  const imagenConfirmacion = document.getElementById('modalImagenConfirmacion');
  const aceptar = document.getElementById('modalAceptar');
  let pendiente = null;

  // Elige una de las fotografías ambientales que existan.
  function ponerFotoAmbiental(modal) {
    const hueco = modal.querySelector('[data-fotos]');
    if (!hueco) return;
    const fotos = hueco.dataset.fotos.split('|').filter(Boolean);
    if (!fotos.length) return;
    hueco.querySelector('img').src = fotos[Math.floor(Math.random() * fotos.length)];
    hueco.classList.add('has-image');
  }

  function abrir(modal) {
    if (!modal || modal.open) return;
    ponerFotoAmbiental(modal);
    modal.showModal();
  }

  document.addEventListener('click', (evento) => {
    const abridor = evento.target.closest('[data-modal-open]');
    if (abridor) { evento.preventDefault(); abrir(document.getElementById(abridor.dataset.modalOpen)); return; }
    const cierre = evento.target.closest('[data-modal-close]');
    if (cierre) { cierre.closest('dialog').close(); return; }
    // Clic en el fondo oscurecido (fuera de la ventana).
    if (evento.target.tagName === 'DIALOG') evento.target.close();
  });

  document.addEventListener('submit', (evento) => {
    const formulario = evento.target;
    if (!formulario.dataset.confirmar) return;
    evento.preventDefault();
    pendiente = formulario;
    mensaje.textContent = formulario.dataset.confirmar;
    const imagen = formulario.dataset.confirmarImagen;
    imagenConfirmacion.hidden = !imagen;
    if (imagen) imagenConfirmacion.src = imagen;
    else imagenConfirmacion.removeAttribute('src');
    aceptar.disabled = false;
    confirmar.showModal();
  });

  aceptar.addEventListener('click', () => {
    aceptar.disabled = true; // evita el doble envío
    pendiente.submit();
  });

  document.querySelectorAll('dialog[data-abrir]').forEach(abrir);
})();
