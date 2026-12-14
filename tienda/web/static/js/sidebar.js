/* Barra lateral: contraer en escritorio y abrir en móvil (maqueta de referencia). */
(function () {
  const sidebar = document.getElementById('appSidebar');
  const collapseToggle = document.getElementById('sidebarCollapseToggle');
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

  function actualizarColapso(contraido) {
    sidebar.classList.toggle('is-collapsed', contraido);
    collapseToggle.setAttribute('aria-expanded', String(!contraido));
    collapseToggle.title = contraido ? 'Expandir barra lateral' : 'Contraer barra lateral';
  }

  function contraerSidebar(contraido) {
    actualizarColapso(contraido);
    guardar(contraido ? '1' : '0');
  }

  actualizarColapso(window.innerWidth > 860 && leer() === '1');
  collapseToggle.addEventListener('click', () => {
    if (window.innerWidth > 860) {
      contraerSidebar(!sidebar.classList.contains('is-collapsed'));
    }
  });
  mobileToggle.addEventListener('click', () => mostrarMovil(!sidebar.classList.contains('is-mobile-open')));
  backdrop.addEventListener('click', () => mostrarMovil(false));
  window.addEventListener('resize', () => {
    if (window.innerWidth > 860) {
      actualizarColapso(leer() === '1');
      mostrarMovil(false);
    } else {
      actualizarColapso(false);
    }
  });
})();
