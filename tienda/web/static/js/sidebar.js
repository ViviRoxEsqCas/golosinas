/* Barra lateral: contraer en escritorio y abrir en móvil (maqueta de referencia). */
(function () {
  const sidebar = document.getElementById('appSidebar');
  const collapseBtn = document.getElementById('sidebarCollapseBtn');
  const mobileToggle = document.getElementById('mobileSidebarToggle');
  const backdrop = document.getElementById('sidebarBackdrop');
  const CLAVE = 'golosinas.sidebarContraido';

  // Se recuerda entre páginas; si el navegador no lo permite, no pasa nada.
  function guardar(valor) { try { localStorage.setItem(CLAVE, valor); } catch (e) { /* sin almacenamiento */ } }
  function leer() { try { return localStorage.getItem(CLAVE); } catch (e) { return null; } }

  function mostrarMovil(abierto) {
    sidebar.classList.toggle('is-mobile-open', abierto);
    backdrop.hidden = !abierto;
    mobileToggle.setAttribute('aria-expanded', String(abierto));
  }

  if (leer() === '1') sidebar.classList.add('is-collapsed');
  collapseBtn.addEventListener('click', () => {
    guardar(sidebar.classList.toggle('is-collapsed') ? '1' : '0');
  });
  mobileToggle.addEventListener('click', () => mostrarMovil(!sidebar.classList.contains('is-mobile-open')));
  backdrop.addEventListener('click', () => mostrarMovil(false));
  window.addEventListener('resize', () => { if (window.innerWidth > 860) mostrarMovil(false); });
})();
