/* Plan 119: message to the SEPE entities, sent from the user's own account (Gmail, Outlook or mail program).
   Pure functions, shared by index.html and scripts/test_ent_mail.js. GrausFP sends and stores nothing. */
(function (root) {
  var MAX_RECIPIENTS = 20;

  /* One plain address. SEPE's field is free text: lists, notes and accented typos are left out. */
  var ADDRESS_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$/;

  function isAddress(value) { return typeof value === 'string' && ADDRESS_RE.test(value); }

  function uniqueAddresses(values) {
    var seen = {}, out = [];
    (values || []).forEach(function (value) {
      if (!isAddress(value)) return;
      var key = value.toLowerCase();
      if (!Object.prototype.hasOwnProperty.call(seen, key)) { seen[key] = true; out.push(value); }
    });
    return out;
  }

  function crlf(text) { return String(text).replace(/\r\n|\r|\n/g, '\r\n'); }
  function enc(text) { return encodeURIComponent(text); }
  function bccList(addresses) {
    return addresses.map(function (a) { return enc(a).replace(/%40/g, '@'); }).join(',');
  }

  /* How to open a new message. bcc: the link carries the recipients. Outlook on the web is not known to read
     bcc from the link, so its user pastes them: never put them in "to", every recipient would see the rest. */
  var APPS = {
    gmail: { bcc: true, max: 6000, link: function (a, s, b) {
      return 'https://mail.google.com/mail/?view=cm&fs=1&tf=cm&bcc=' + bccList(a) + '&su=' + enc(s) + '&body=' + enc(b); } },
    outlook: { bcc: false, max: 6000, link: function (a, s, b) {
      return 'https://outlook.live.com/mail/0/deeplink/compose?subject=' + enc(s) + '&body=' + enc(b); } },
    office: { bcc: false, max: 6000, link: function (a, s, b) {
      return 'https://outlook.office.com/mail/deeplink/compose?subject=' + enc(s) + '&body=' + enc(b); } },
    // Some mail programs and browsers cut longer mailto: links.
    program: { bcc: true, max: 1900, link: function (a, s, b) {
      return 'mailto:?bcc=' + bccList(a) + '&subject=' + enc(s) + '&body=' + enc(b); } }
  };

  /* [{addresses, href}] with at most 20 recipients per group, each link within the limit of the app.
     href is null in every group when the message alone does not fit: the user has to copy it. */
  function buildGroups(values, subject, body, appName) {
    var app = APPS[appName] || APPS.program;
    var addresses = uniqueAddresses(values), groups = [], current = [];
    var subj = String(subject).replace(/[\r\n]+/g, ' '), text = crlf(body);
    function link(list) { return app.link(list, subj, text); }
    var fits = addresses.every(function (a) { return link([a]).length <= app.max; });
    addresses.forEach(function (address) {
      var next = current.concat(address);
      if (current.length && (next.length > MAX_RECIPIENTS || (fits && link(next).length > app.max))) {
        groups.push(current);
        next = [address];
      }
      current = next;
    });
    if (current.length) groups.push(current);
    return groups.map(function (g) { return { addresses: g, href: fits ? link(g) : null }; });
  }

  var TEXT = {
    es: {
      mode: { teleformacio: ' en teleformación (online)', presencial: ' en modalidad presencial' },
      subject: function (c) { return 'Consulta sobre el curso ' + c.title + ' (' + c.code + ')'; },
      body: function (c, mode) {
        return 'Buenos días:\n\n' +
          'En el registro del SEPE he visto que su entidad está autorizada a impartir la especialidad «' + c.title + '» (' + c.code + ').\n\n' +
          'Me interesa hacerla' + mode + ' y querría saber:\n' +
          '- Si tienen plazas ahora o cuándo prevén la próxima edición.\n' +
          '- Las fechas y el horario.\n' +
          '- El precio, o si está subvencionada, y los requisitos para inscribirse.\n\n' +
          'Muchas gracias.';
      }
    },
    ca: {
      mode: { teleformacio: ' en teleformació (en línia)', presencial: ' en modalitat presencial' },
      subject: function (c) { return 'Consulta sobre el curs ' + c.title + ' (' + c.code + ')'; },
      body: function (c, mode) {
        return 'Bon dia,\n\n' +
          'Al registre del SEPE he vist que la vostra entitat està autoritzada a impartir l\'especialitat «' + c.title + '» (' + c.code + ').\n\n' +
          'M\'interessa fer-la' + mode + ' i voldria saber:\n' +
          '- Si teniu places ara o quan preveieu la pròxima edició.\n' +
          '- Les dates i l\'horari.\n' +
          '- El preu, o si està subvencionada, i els requisits per inscriure-s\'hi.\n\n' +
          'Moltes gràcies.';
      }
    }
  };

  /* course: {code, title, type}; type is the filter of the panel ('teleformacio', 'presencial' or ''). */
  function draft(lang, course) {
    var text = TEXT[lang] || TEXT.es;
    return { subject: text.subject(course), body: text.body(course, text.mode[course.type] || '') };
  }

  function sign(body, name) {
    var n = String(name || '').trim();
    return n ? body + '\n\n' + n : body;
  }

  var api = { isAddress: isAddress, uniqueAddresses: uniqueAddresses, buildGroups: buildGroups, draft: draft, sign: sign,
    APPS: APPS, MAX_RECIPIENTS: MAX_RECIPIENTS };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.GFPEntMail = api;
})(typeof window !== 'undefined' ? window : this);
