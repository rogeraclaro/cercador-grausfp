/* Shared top bar: fills <nav id="topbar-nav"> with the main links and <div id="lang-menu"> with the
   language menu. Include right after the bar markup (synchronously, so the bar does not jump).
   Labels carry data-i18n, so i18n.js translates them on load and on a live language switch; without
   i18n.js (admin.html) they stay in Catalan. Exposes window.initBarMenu(details) for the other bar
   dropdowns (auth.js admin menu): one open at a time, closed by Escape or a click outside. */
(function () {
  var LINKS = [
    { href: 'com-funciona.html', key: 'footer.com', ca: 'Com funciona' },
    { href: 'observatori.html', key: 'footer.obs', ca: 'Observatori' },
    { href: 'per-que-grausfp.html', key: 'footer.perque', ca: 'Per què GrausFP?' },
    { href: 'https://centres.grausfp.es/', key: 'nav.centres', ca: 'Centres', button: true, external: true },
    { href: 'que-em-falta.html', key: 'nav.gap', ca: 'Què em falta?', button: true }
  ];
  var LANGS = [{ code: 'ca', name: 'Català' }, { code: 'es', name: 'Castellano' }];
  var CHEVRON = '<svg class="bar-menu-chevron" width="10" height="10" viewBox="0 0 24 24" fill="none" ' +
    'stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="m6 9 6 6 6-6"/></svg>';
  var BURGER = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>';

  var menus = [];

  function label(key, fallback) {
    var text = typeof window.t === 'function' ? window.t(key) : key;
    return text === key ? fallback : text;
  }

  window.initBarMenu = function (details) {
    menus.push(details);
    details.addEventListener('toggle', function () {
      if (!details.open) return;
      menus.forEach(function (other) { if (other !== details) other.open = false; });
    });
    details.addEventListener('keydown', function (event) {
      if (event.key !== 'Escape' || !details.open) return;
      details.open = false;
      details.querySelector('summary').focus();
    });
  };

  document.addEventListener('click', function (event) {
    menus.forEach(function (details) {
      if (details.open && !details.contains(event.target)) details.open = false;
    });
  });

  var currentPage = location.pathname.split('/').pop() || 'index.html';

  function linkEl(link) {
    var anchor = document.createElement('a');
    anchor.href = link.href;
    anchor.className = link.button ? 'auth-btn' : 'topbar-link';
    anchor.setAttribute('data-i18n', link.key);
    anchor.textContent = label(link.key, link.ca);
    if (link.external) {
      /* i18n.js turns this into https://centres.grausfp.es/<lang>/ */
      anchor.setAttribute('data-lang-href', link.href);
      anchor.target = '_blank';
      anchor.rel = 'noopener';
    }
    if (link.href === currentPage) anchor.setAttribute('aria-current', 'page');
    return anchor;
  }

  var nav = document.getElementById('topbar-nav');
  if (nav) {
    var inline = document.createElement('div');
    inline.className = 'topbar-links';
    LINKS.forEach(function (link) { inline.appendChild(linkEl(link)); });

    /* Same links behind a menu button below 900px (CSS shows one presentation or the other) */
    var burger = document.createElement('details');
    burger.className = 'bar-menu bar-menu--nav';
    burger.innerHTML = '<summary class="bar-menu-burger" data-i18n-aria="nav.menu" aria-label="' +
      label('nav.menu', 'Menú') + '">' + BURGER + '</summary><div class="bar-menu-panel"></div>';
    var panel = burger.querySelector('.bar-menu-panel');
    LINKS.forEach(function (link) {
      var anchor = linkEl(link);
      anchor.className = '';
      panel.appendChild(anchor);
    });

    /* Below 769px the language picker lives in this menu, not in the bar (mobile review 2026-12-05,
       point 7). i18n.js marks the active one (.lang-btn--active). */
    var langGroup = document.createElement('div');
    langGroup.className = 'bar-menu-mobile bar-menu-lang';
    LANGS.forEach(function (lang) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'lang-btn';
      btn.setAttribute('data-lang', lang.code);
      btn.lang = lang.code;
      btn.textContent = lang.name;
      btn.addEventListener('click', function () {
        burger.open = false;
        if (typeof window.setLang === 'function') window.setLang(lang.code);
      });
      langGroup.appendChild(btn);
    });
    panel.appendChild(langGroup);

    nav.appendChild(inline);
    nav.appendChild(burger);
    window.initBarMenu(burger);
  }

  var langHost = document.getElementById('lang-menu');
  if (langHost) {
    var langMenu = document.createElement('details');
    langMenu.className = 'bar-menu bar-menu--lang';
    langMenu.innerHTML = '<summary class="lang-summary" data-i18n-aria="nav.lang" aria-label="' +
      label('nav.lang', 'Idioma') + '"><span class="lang-current"></span>' + CHEVRON + '</summary>' +
      '<div class="bar-menu-panel">' + LANGS.map(function (lang) {
        return '<button type="button" class="lang-btn" data-lang="' + lang.code + '" lang="' + lang.code + '">' +
          lang.name + '</button>';
      }).join('') + '</div>';
    var current = langMenu.querySelector('.lang-current');
    var showCurrent = function () {
      var code = typeof window.getLang === 'function' ? window.getLang() : 'ca';
      current.textContent = code.toUpperCase();
    };
    showCurrent();
    langMenu.querySelectorAll('.lang-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        langMenu.open = false;
        if (typeof window.setLang === 'function') window.setLang(btn.getAttribute('data-lang'));
      });
    });
    document.addEventListener('langchange', showCurrent);
    langHost.appendChild(langMenu);
    window.initBarMenu(langMenu);
  }
})();
