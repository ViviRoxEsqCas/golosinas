/* Mostrar u ocultar los stickers decorativos (se recuerda en este navegador). */
(function () {
  const CLAVE = 'golosinas.sinStickers';
  let ocultos = false;
  try { ocultos = localStorage.getItem(CLAVE) === '1'; } catch (e) { /* sin almacenamiento */ }
  document.body.classList.toggle('stickers-hidden', ocultos);

  const casilla = document.getElementById('toggleStickersCheckbox');
  if (!casilla) return;
  casilla.checked = !ocultos;
  casilla.addEventListener('change', () => {
    document.body.classList.toggle('stickers-hidden', !casilla.checked);
    try { localStorage.setItem(CLAVE, casilla.checked ? '0' : '1'); } catch (e) { /* sin almacenamiento */ }
  });
})();
