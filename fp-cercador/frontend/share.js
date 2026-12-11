/* «Compartir» for the server-rendered pages (/grau/<ref>, /especialitat/<codi>), plan 118.
   Same behaviour as the share button in index.html: the system share sheet on touch devices, and a
   small menu (copy link, WhatsApp, email) on desktop. The server writes the markup with the
   canonical URL in data-share-url; this script only wires it up, so without JS the button stays
   hidden (the markup carries `hidden`). */
(function () {
  function tr(key, vars, fallback) {
    if (typeof window.t !== 'function') return fallback;
    var out = window.t(key, vars);
    return out === key ? fallback : out;
  }

  function wire(box) {
    var url = box.getAttribute('data-share-url');
    var name = box.getAttribute('data-share-name') || document.title;
    var btn = box.querySelector('.share-btn');
    var menu = box.querySelector('.share-menu');
    var copy = box.querySelector('[data-share-copy]');
    var copyLabel = copy.querySelector('span');
    var live = box.querySelector('.sr-only');
    if (!url || !btn || !menu) return;

    function text() { return tr('index.share.text', { name: name }, '«' + name + '» en GrausFP'); }

    function setOpen(open) {
      menu.hidden = !open;
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open) {
        box.querySelector('[data-share-wa]').href = 'https://wa.me/?text=' + encodeURIComponent(text() + ' ' + url);
        box.querySelector('[data-share-mail]').href = 'mailto:?subject=' + encodeURIComponent(text())
          + '&body=' + encodeURIComponent(text() + '\n' + url);
      }
    }

    btn.addEventListener('click', function () {
      if (navigator.share && window.matchMedia('(pointer: coarse)').matches) {
        navigator.share({ title: text(), url: url }).catch(function () { });
        return;
      }
      setOpen(menu.hidden);
    });
    copy.addEventListener('click', function () {
      if (!navigator.clipboard) return;
      navigator.clipboard.writeText(url).then(function () {
        var copied = tr('itin.share.copied', null, 'Enlace copiado');
        var before = copyLabel.textContent;
        copyLabel.textContent = copied;
        copy.classList.add('share-copied');
        live.textContent = copied;
        setTimeout(function () {
          copyLabel.textContent = before;
          copy.classList.remove('share-copied');
          live.textContent = '';
          setOpen(false);
        }, 1500);
      }).catch(function () { });
    });
    menu.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', function () { setOpen(false); });
    });
    document.addEventListener('click', function (ev) { if (!box.contains(ev.target)) setOpen(false); });
    box.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && !menu.hidden) { setOpen(false); btn.focus(); }
    });
    box.hidden = false;
  }

  function init() { document.querySelectorAll('[data-share-url]').forEach(wire); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
