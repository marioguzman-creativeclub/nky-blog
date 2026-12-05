/* NKY Blog — comportamiento del sitio. Sin dependencias. */
(function () {
  var RAIZ = document.documentElement.getAttribute('data-raiz') || '';
  var CLAVE = 'nky-guardados';

  function leerGuardados() {
    try { return JSON.parse(localStorage.getItem(CLAVE) || '[]'); } catch (e) { return []; }
  }
  function escribirGuardados(lista) {
    try { localStorage.setItem(CLAVE, JSON.stringify(lista)); return true; } catch (e) { return false; }
  }
  function aviso(texto) {
    var a = document.querySelector('.aviso');
    if (!a) { a = document.createElement('div'); a.className = 'aviso'; a.setAttribute('role', 'status'); document.body.appendChild(a); }
    a.textContent = texto; a.classList.add('ver');
    clearTimeout(a._t); a._t = setTimeout(function () { a.classList.remove('ver'); }, 1800);
  }
  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; });
  }
  function tarjeta(n) {
    return '<a class="card" href="' + RAIZ + 'articulos/' + n.slug + '/"><span>' + esc(n.seccion) + ' • ' + esc(n.fechaTexto) +
      '</span><h4>' + esc(n.titulo) + '</h4><p>' + esc(n.bajada) + '</p><b class="firma">' + esc(n.firma) + '</b></a>';
  }
  function cargarNotas() {
    return fetch(RAIZ + 'notas.json').then(function (r) { return r.json(); });
  }

  /* Menú */
  var panel = document.querySelector('.panel');
  document.querySelectorAll('[data-menu]').forEach(function (b) {
    b.addEventListener('click', function () {
      var abrir = !panel.classList.contains('abierto');
      panel.classList.toggle('abierto', abrir);
      document.querySelector('.menu').setAttribute('aria-expanded', abrir);
    });
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && panel) panel.classList.remove('abierto'); });

  /* Barra de progreso de lectura */
  var progreso = document.getElementById('progreso');
  if (progreso) {
    var medir = function () {
      var max = document.documentElement.scrollHeight - window.innerHeight;
      progreso.style.width = (max > 0 ? Math.min(100, window.scrollY / max * 100) : 100) + '%';
    };
    window.addEventListener('scroll', medir, { passive: true });
    medir();
  }

  /* Guardar nota */
  var botonGuardar = document.querySelector('[data-guardar]');
  if (botonGuardar) {
    var slug = botonGuardar.getAttribute('data-guardar');
    var pintar = function () { botonGuardar.setAttribute('aria-pressed', leerGuardados().indexOf(slug) > -1); };
    pintar();
    botonGuardar.addEventListener('click', function () {
      var lista = leerGuardados(), i = lista.indexOf(slug);
      if (i > -1) lista.splice(i, 1); else lista.unshift(slug);
      if (escribirGuardados(lista)) aviso(i > -1 ? 'Quitada de guardados' : 'Guardada');
      else aviso('Este navegador no permite guardar');
      pintar();
    });
  }

  /* Compartir */
  document.querySelectorAll('[data-compartir]').forEach(function (b) {
    b.addEventListener('click', function () {
      var datos = { title: document.querySelector('meta[property="og:title"]').content, url: document.querySelector('link[rel="canonical"]').href };
      if (navigator.share) { navigator.share(datos).catch(function () {}); return; }
      copiar(datos.url);
    });
  });
  document.querySelectorAll('[data-copiar]').forEach(function (b) {
    b.addEventListener('click', function () { copiar(document.querySelector('link[rel="canonical"]').href); });
  });
  document.querySelectorAll('[data-copiar-texto]').forEach(function (b) {
    b.addEventListener('click', function () { copiar(b.getAttribute('data-copiar-texto')); });
  });
  function copiar(url) {
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(function () { aviso('Link copiado'); }, function () { aviso(url); });
    else aviso(url);
  }

  /* Buscar */
  var buscador = document.getElementById('buscador');
  if (buscador) {
    var caja = document.getElementById('resultados');
    var normal = function (s) { return s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); };
    cargarNotas().then(function (notas) {
      var mostrar = function () {
        var q = normal(buscador.value.trim());
        var hallados = notas.filter(function (n) {
          return !q || normal(n.titulo + ' ' + n.bajada + ' ' + n.seccion + ' ' + n.firma + ' ' + n.texto).indexOf(q) > -1;
        });
        caja.innerHTML = hallados.length ? hallados.map(tarjeta).join('') : '<p class="vacio">No hay notas con «' + esc(buscador.value) + '».</p>';
      };
      buscador.addEventListener('input', mostrar);
      var inicial = new URLSearchParams(location.search).get('q');
      if (inicial) buscador.value = inicial;
      mostrar();
    });
  }

  /* Guardados */
  var cajaGuardados = document.getElementById('guardados');
  if (cajaGuardados) {
    cargarNotas().then(function (notas) {
      var lista = leerGuardados();
      var elegidas = lista.map(function (s) { return notas.filter(function (n) { return n.slug === s; })[0]; }).filter(Boolean);
      cajaGuardados.innerHTML = elegidas.length ? elegidas.map(tarjeta).join('')
        : '<p class="vacio">Todavía no guardaste notas. Tocá el marcador arriba a la derecha de cualquier nota para tenerla acá.</p>';
    });
  }
})();
