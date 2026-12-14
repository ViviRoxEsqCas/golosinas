/* Permite alternar entre escribir un término y elegir un producto. */
(function () {
  document.querySelectorAll('[data-product-picker]').forEach((picker) => {
    const filtro = picker.querySelector('[data-product-filter]');
    const selector = picker.querySelector('[name="codigo"]');
    const resultados = picker.querySelector('[role="listbox"]');
    const sinCoincidencias = picker.querySelector('[data-product-filter-empty]');
    const errorSeleccion = picker.querySelector('[data-picker-error]');
    const errorServidor = picker.querySelector('[data-server-error]');
    const formulario = picker.closest('form');
    if (!filtro || !selector || !resultados || !formulario) return;

    const opciones = Array.from(selector.options).filter((opcion) => opcion.value);
    const botones = opciones.map((opcion) => {
      const boton = document.createElement('button');
      boton.type = 'button';
      boton.className = 'product-search-option';
      boton.setAttribute('role', 'option');
      boton.setAttribute('aria-selected', 'false');
      boton.dataset.codigo = opcion.value;
      boton.dataset.label = opcion.dataset.label || opcion.textContent.trim();
      boton.textContent = opcion.textContent.trim();
      resultados.appendChild(boton);
      return boton;
    });
    const normalizar = (texto) => texto.normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase();
    let indiceActivo = -1;

    function cerrarResultados() {
      resultados.hidden = true;
      filtro.setAttribute('aria-expanded', 'false');
      filtro.removeAttribute('aria-activedescendant');
      indiceActivo = -1;
      botones.forEach((boton) => boton.setAttribute('aria-selected', 'false'));
      if (sinCoincidencias) sinCoincidencias.hidden = true;
    }

    function mostrarResultados() {
      const termino = normalizar(filtro.value.trim());
      let coincidencias = 0;
      indiceActivo = -1;
      filtro.removeAttribute('aria-activedescendant');
      botones.forEach((boton) => boton.setAttribute('aria-selected', 'false'));
      botones.forEach((boton) => {
        const coincide = normalizar(boton.textContent).includes(termino);
        boton.hidden = !coincide || coincidencias >= 10;
        if (coincide && !boton.hidden) coincidencias += 1;
      });
      resultados.hidden = false;
      filtro.setAttribute('aria-expanded', 'true');
      if (sinCoincidencias) sinCoincidencias.hidden = coincidencias > 0;
    }

    function seleccionar(boton) {
      selector.value = boton.dataset.codigo;
      filtro.value = boton.dataset.label;
      if (errorSeleccion) errorSeleccion.hidden = true;
      if (errorServidor) errorServidor.hidden = true;
      filtro.classList.remove('mal');
      filtro.removeAttribute('aria-invalid');
      cerrarResultados();
    }

    function actualizarActivo(nuevoIndice) {
      const visibles = botones.filter((boton) => !boton.hidden);
      if (!visibles.length) return;
      indiceActivo = (nuevoIndice + visibles.length) % visibles.length;
      botones.forEach((boton) => boton.setAttribute('aria-selected', 'false'));
      const activo = visibles[indiceActivo];
      activo.setAttribute('aria-selected', 'true');
      filtro.setAttribute('aria-activedescendant', activo.id || '');
      if (!activo.id) {
        activo.id = `resultado-${activo.dataset.codigo}`;
        filtro.setAttribute('aria-activedescendant', activo.id);
      }
    }

    picker.classList.add('is-enhanced');
    filtro.hidden = false;
    picker.querySelector('[data-picker-search-label]').hidden = false;
    picker.querySelector('[data-picker-select-label]').hidden = true;
    if (selector.value) {
      const opcionInicial = opciones.find((opcion) => opcion.value === selector.value);
      filtro.value = opcionInicial
        ? opcionInicial.dataset.label || opcionInicial.textContent.trim()
        : selector.value;
    }

    filtro.addEventListener('input', () => {
      selector.value = '';
      indiceActivo = -1;
      if (errorSeleccion) errorSeleccion.hidden = true;
      if (errorServidor) errorServidor.hidden = true;
      mostrarResultados();
    });
    filtro.addEventListener('focus', mostrarResultados);
    filtro.addEventListener('keydown', (evento) => {
      if (evento.key === 'ArrowDown' || evento.key === 'ArrowUp') {
        evento.preventDefault();
        if (resultados.hidden) mostrarResultados();
        actualizarActivo(indiceActivo + (evento.key === 'ArrowDown' ? 1 : -1));
      } else if (evento.key === 'Enter' && !resultados.hidden) {
        const visibles = botones.filter((boton) => !boton.hidden);
        const activo = botones.find((boton) => boton.getAttribute('aria-selected') === 'true')
          || (visibles.length === 1 ? visibles[0] : null);
        if (activo) {
          evento.preventDefault();
          seleccionar(activo);
        }
      } else if (evento.key === 'Escape') {
        cerrarResultados();
      }
    });
    botones.forEach((boton) => {
      boton.addEventListener('mousedown', (evento) => evento.preventDefault());
      boton.addEventListener('click', () => seleccionar(boton));
    });
    document.addEventListener('mousedown', (evento) => {
      if (!picker.contains(evento.target)) cerrarResultados();
    });
    formulario.addEventListener('submit', (evento) => {
      if (selector.value) return;
      evento.preventDefault();
      evento.stopImmediatePropagation();
      filtro.setAttribute('aria-invalid', 'true');
      filtro.classList.add('mal');
      if (errorSeleccion) errorSeleccion.hidden = false;
      filtro.focus();
      mostrarResultados();
    });

    formulario.addEventListener('reset', () => {
      window.setTimeout(() => {
        filtro.value = '';
        selector.value = '';
        if (errorSeleccion) errorSeleccion.hidden = true;
        if (errorServidor) errorServidor.hidden = true;
        filtro.classList.remove('mal');
        filtro.removeAttribute('aria-invalid');
        cerrarResultados();
      }, 0);
    });
  });

  document.querySelectorAll('form.buscador').forEach((formulario) => {
    const texto = formulario.querySelector('[name="q"]');
    const producto = formulario.querySelector('[name="producto"]');
    if (!texto || !producto) return;

    texto.addEventListener('input', () => {
      if (texto.value) producto.value = '';
    });
    producto.addEventListener('change', () => {
      if (producto.value) texto.value = '';
    });
  });
})();
