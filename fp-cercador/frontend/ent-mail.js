/* Plan 119: message to the SEPE entities, sent from the user's own mail program (mailto: links).
   Pure functions, shared by index.html and scripts/test_ent_mail.js. GrausFP sends and stores nothing. */
(function (root) {
  var MAX_RECIPIENTS = 20;
  var MAX_URL = 1900;   // some mail programs and browsers cut longer mailto: links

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

  function mailto(addresses, subject, body) {
    var bcc = addresses.map(function (a) { return encodeURIComponent(a).replace(/%40/g, '@'); }).join(',');
    return 'mailto:?bcc=' + bcc + '&subject=' + encodeURIComponent(String(subject).replace(/[\r\n]+/g, ' ')) +
      '&body=' + encodeURIComponent(String(body).replace(/\r\n|\r|\n/g, '\r\n'));
  }

  /* [{addresses, href}] with at most 20 recipients and 1,900 characters per link.
     null when the message alone is too long for a link: the user has to copy it. */
  function buildGroups(values, subject, body) {
    var groups = [], current = [];
    var addresses = uniqueAddresses(values);
    for (var i = 0; i < addresses.length; i++) {
      var next = current.concat(addresses[i]);
      if (current.length && (next.length > MAX_RECIPIENTS || mailto(next, subject, body).length > MAX_URL)) {
        groups.push(current);
        next = [addresses[i]];
      }
      if (next.length === 1 && mailto(next, subject, body).length > MAX_URL) return null;
      current = next;
    }
    if (current.length) groups.push(current);
    return groups.map(function (g) { return { addresses: g, href: mailto(g, subject, body) }; });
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
    MAX_RECIPIENTS: MAX_RECIPIENTS, MAX_URL: MAX_URL };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.GFPEntMail = api;
})(typeof window !== 'undefined' ? window : this);
