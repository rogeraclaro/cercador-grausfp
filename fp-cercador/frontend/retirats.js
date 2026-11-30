/* Graus que el ministeri ha tret del catàleg (Pla 108). Compartit per perfil.html, index.html,
   llistes.html, llista.html, que-em-falta.html, compara.html i itinerari.html.

   GFPRetirats.load() → Promise<{ref: info}> (una sola petició per pàgina; {} si falla).
   GFPRetirats.noteHtml(info) → HTML curt i escapat: «Ja no és al catàleg…» i, si n'hi ha,
   l'equivalent oficial (amb les paraules de la norma: «equival a»), el substitut deduït
   (sempre amb «possible» i «deducció nostra»), l'equivalent del certificat on era o el mòdul
   del qual formava part, i l'enllaç a la pàgina del grau retirat (/grau/<ref>), que ho explica tot. */
(function () {
  var API_BASE = window.location.hostname === 'localhost' ? 'http://localhost:5001' : '';
  var pending = null;

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function tr(key, vars) { return typeof window.t === 'function' ? window.t(key, vars) : key; }

  // En local no hi ha la reescriptura de nginx: /grau/<ref> és /api/grau/<ref> del backend.
  function grauUrl(ref) { return (API_BASE ? API_BASE + '/api' : '') + '/grau/' + encodeURIComponent(ref); }

  function fmtDate(iso) {
    return typeof iso === 'string' && iso.length === 10 ? iso.slice(8, 10) + '/' + iso.slice(5, 7) + '/' + iso.slice(0, 4) : '';
  }

  function links(nodes) {
    return (nodes || []).map(function (n) {
      return '<a href="' + esc(grauUrl(n.ref)) + '">' + esc(n.denominacion || n.ref) + '</a>';
    }).join(', ');
  }

  function load() {
    if (!pending) {
      pending = fetch(API_BASE + '/api/graus-retirats')
        .then(function (r) { return r.ok ? r.json() : {}; })
        .catch(function () { return {}; });
    }
    return pending;
  }

  function noteHtml(info) {
    if (!info) return '';
    var parts = ['<span class="retirat-gone">' + esc(tr('retirats.gone', { data: fmtDate(info.absent_des_de) })) + '</span>'];
    if (info.tipus === 'oficial' && info.substituts && info.substituts.length) {
      parts.push(esc(tr('retirats.oficial')) + ' ' + links(info.substituts));
    } else if (info.tipus === 'deduit' && info.substituts && info.substituts.length) {
      parts.push('<span class="retirat-deduit">' + esc(tr('retirats.deduit')) + '</span> ' + links(info.substituts));
    }
    if (info.certificat && info.certificat.equivalent) {
      parts.push(esc(tr('retirats.certificat', { codi: info.certificat.codigo })) + ' ' + links([info.certificat.equivalent]));
    }
    if (info.moduls && info.moduls.length) {
      parts.push(esc(tr('retirats.moduls')) + ' ' + links(info.moduls));
    }
    parts.push('<a href="' + esc(grauUrl(info.ref || '')) + '">' + esc(tr('retirats.more')) + '</a>');
    return '<span class="retirat-note">' + parts.join(' · ') + '</span>';
  }

  // Estils de la nota, aquí perquè viatgen amb el mòdul (sense tocar site.css).
  var style = document.createElement('style');
  style.textContent =
    '.retirat-note{display:block;font-size:var(--fs-small,13px);line-height:1.5;color:var(--ink-soft,#4a4036);margin-top:2px}' +
    '.retirat-note a{color:inherit}' +
    '.retirat-gone{font-weight:600;color:var(--amber-ink,#7a4b00)}' +
    '.retirat-deduit{font-style:italic}';
  document.head.appendChild(style);

  window.GFPRetirats = {
    load: load,
    noteHtml: function (info, ref) {
      return info ? noteHtml(Object.assign({ ref: ref }, info)) : '';
    }
  };
})();
