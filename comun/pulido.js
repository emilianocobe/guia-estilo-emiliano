/* Pulido común de los dossiers (hombre y mujer).
   Elementos de la galería «Elementos Web»: NV-10, SC-16, DN-10, MT-10/SI-15, LY-10, CP-01/CP-02, PL-01/MI-18.
   Nada de esto es imprescindible: si algo no tiene soporte, la página sigue igual. */
(function () {
  'use strict';
  var quieto = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var pu = window.pulido = {};

  /* LY-10 · reacomodar con View Transitions (el shop lo usa al filtrar) */
  pu.transicion = function (fn) {
    if (quieto || !document.startViewTransition) { fn(); return; }
    var raiz = document.documentElement;
    raiz.classList.add('pu-filtrando');
    var t = document.startViewTransition(fn);
    var nada = function () {};
    t.ready.catch(nada); t.updateCallbackDone.catch(nada);   /* si se saltea (p. ej. al cargar), el cambio igual se hace */
    t.finished.then(fin, fin);
    function fin() { raiz.classList.remove('pu-filtrando'); }
  };

  /* CP-01 + CP-02 · avisos apilados, con deshacer */
  var caja;
  pu.aviso = function (html, deshacer) {
    if (!caja) {
      caja = document.createElement('div');
      caja.className = 'pu-avisos';
      caja.setAttribute('role', 'status');
      caja.setAttribute('aria-live', 'polite');
      document.body.appendChild(caja);
    }
    while (caja.children.length > 2) caja.firstChild.remove();
    var a = document.createElement('div');
    a.className = 'pu-aviso';
    a.innerHTML = '<span>' + html + '</span>';
    if (deshacer) {
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = 'Deshacer';
      b.addEventListener('click', function () { deshacer(); cerrar(); });
      a.appendChild(b);
    }
    caja.appendChild(a);
    var reloj = setTimeout(cerrar, deshacer ? 5200 : 2800);
    a.addEventListener('mouseenter', function () { clearTimeout(reloj); });
    a.addEventListener('mouseleave', function () { reloj = setTimeout(cerrar, 2000); });
    function cerrar() {
      clearTimeout(reloj);
      a.classList.add('fuera');
      setTimeout(function () { a.remove(); }, 300);
    }
  };

  function listo(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn); else fn();
  }

  listo(function () {
    var menu = document.querySelector('header.menu');

    /* SC-16 · progreso de lectura en el borde del menú */
    if (menu && !menu.querySelector('.pu-progreso')) {
      var pr = document.createElement('span');
      pr.className = 'pu-progreso'; pr.setAttribute('aria-hidden', 'true');
      menu.appendChild(pr);
    }

    /* NV-10 · un solo subrayado que viaja entre Tu guía, Tu shop y Tus looks */
    if (menu) {
      var links = [].slice.call(menu.querySelectorAll('a[href$=".html"]:not([aria-label])'));
      var actual = menu.querySelector('a[aria-current="page"]');
      if (links.length > 1) {
        var ind = document.createElement('span');
        ind.className = 'pu-ind'; ind.setAttribute('aria-hidden', 'true');
        menu.appendChild(ind);
        menu.classList.add('pu-desliza');
        var ir = function (a) {
          if (!a) { ind.style.opacity = '0'; return; }
          var r = a.getBoundingClientRect(), m = menu.getBoundingClientRect();
          ind.style.opacity = '1';
          ind.style.width = (r.width - 8) + 'px';
          ind.style.transform = 'translateX(' + (r.left - m.left + 4) + 'px)';
        };
        ind.style.transition = 'none'; ir(actual);
        requestAnimationFrame(function () { ind.style.transition = ''; });
        links.forEach(function (a) {
          a.addEventListener('mouseenter', function () { ir(a); });
          a.addEventListener('focus', function () { ir(a); });
        });
        menu.addEventListener('mouseleave', function () { ir(actual); });
        menu.addEventListener('focusout', function (e) { if (!menu.contains(e.relatedTarget)) ir(actual); });
        addEventListener('resize', function () { ir(actual); });
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { ir(actual); });
      }
    }

    /* DN-10 · las cifras de los tableros ruedan por dígito la primera vez que se ven */
    var cifras = [].slice.call(document.querySelectorAll('.tile .cifra'));
    if (cifras.length && 'IntersectionObserver' in window && !quieto) {
      var rodar = function (el) {
        var txt = el.textContent;
        if (!/\d/.test(txt) || el.dataset.puRueda) return;
        el.dataset.puRueda = '1';
        el.setAttribute('aria-label', txt);
        var caja = document.createElement('span');
        caja.className = 'pu-rueda'; caja.setAttribute('aria-hidden', 'true');
        var tiras = [], n = 0;
        txt.split('').forEach(function (c) {
          if (/\d/.test(c)) {
            var d = document.createElement('span'); d.className = 'pu-dig';
            var t = document.createElement('span');
            for (var i = 0; i <= 9; i++) { var k = document.createElement('i'); k.textContent = i; t.appendChild(k); }
            t.style.setProperty('--d', (n++ * 0.06) + 's');
            d.appendChild(t); caja.appendChild(d); tiras.push([t, +c]);
          } else caja.appendChild(document.createTextNode(c));
        });
        el.textContent = ''; el.appendChild(caja);
        requestAnimationFrame(function () { requestAnimationFrame(function () {
          tiras.forEach(function (p) { p[0].style.transform = 'translateY(' + (-p[1]) + 'em)'; });
        }); });
      };
      var io = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); rodar(e.target); } });
      }, { threshold: 0.6 });
      cifras.forEach(function (c) { io.observe(c); });
    }

    /* MT-10 / SI-15 · marcador que respira hasta que llega la foto de la tienda */
    var vigilar = function (img) {
      var ph = img.parentNode;
      if (!ph || !ph.classList || !ph.classList.contains('ph') || img.dataset.puVista) return;
      img.dataset.puVista = '1';
      if (img.complete && img.naturalWidth) return;
      ph.classList.add('pu-espera');
      var fin = function () { ph.classList.remove('pu-espera'); };
      img.addEventListener('load', fin, { once: true });
      img.addEventListener('error', fin, { once: true });
    };
    [].forEach.call(document.querySelectorAll('.prod .ph img'), vigilar);
    if ('MutationObserver' in window) {
      new MutationObserver(function (ms) {
        ms.forEach(function (m) {
          [].forEach.call(m.addedNodes, function (n) {
            if (n.nodeType !== 1) return;
            if (n.matches && n.matches('.ph img')) vigilar(n);
            if (n.querySelectorAll) [].forEach.call(n.querySelectorAll('.ph img'), vigilar);
          });
        });
      }).observe(document.body, { childList: true, subtree: true });
    }

    /* CP-01 + CP-02 · guardar en el placard avisa, y se puede deshacer */
    document.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('.tengo-btn');
      if (!b || e.puDeshacer) return;
      setTimeout(function () {
        var art = b.closest('.prod');
        var nombre = art && art.querySelector('.nombre') ? art.querySelector('.nombre').textContent : 'La prenda';
        var dentro = b.getAttribute('aria-pressed') === 'true';
        var corto = nombre.length > 46 ? nombre.slice(0, 44) + '…' : nombre;
        pulido.aviso((dentro ? 'Guardada en tu placard: ' : 'Salió de tu placard: ') + '<b>' + corto.replace(/</g, '&lt;') + '</b>',
          function () { if (document.contains(b)) b.click(); });
      }, 0);
    }, true);   /* en captura: la ficha frena la propagación de su botón */

    /* PL-01 + MI-18 · cada look se comparte con su link directo */
    [].forEach.call(document.querySelectorAll('section.look[id^="look-"] .cierre'), function (cierre) {
      var sec = cierre.closest('section.look');
      var titulo = (sec.querySelector('h2') || {}).textContent || 'Un look';
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'pu-compartir';
      b.innerHTML = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">' +
        '<path d="M8 10V2M4.5 5.5 8 2l3.5 3.5M3 9v4.5h10V9"/></svg><span>Compartir este look</span>';
      b.setAttribute('aria-label', 'Compartir el look ' + titulo);
      b.addEventListener('click', function () {
        var url = location.origin + location.pathname + '#' + sec.id;
        if (navigator.share) {
          navigator.share({ title: titulo, text: titulo + ' · Majo Ciancaglini', url: url }).catch(function () {});
        } else if (navigator.clipboard) {
          navigator.clipboard.writeText(url).then(function () { pulido.aviso('Link de <b>' + titulo + '</b> copiado'); },
            function () { pulido.aviso('No pude copiar el link'); });
        }
      });
      cierre.appendChild(b);
    });
  });
})();
