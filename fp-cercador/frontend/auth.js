/* Temporary (2026-12-05): browsing needs no account (official grau pages, full occupation search).
   An account is still needed to save things: favourites, alerts, lists, follows, CSV.
   Set to false to put the registration wall back on browsing (index.html canBrowse, itinerari.html). */
window.GFP_OPEN_ACCESS = true;

(function () {
  var API_BASE = window.location.hostname === 'localhost'
    ? 'http://localhost:5001' : '';

  async function initAuth() {
    var widget = document.getElementById('auth-widget');
    if (!widget) return;
    try {
      var res = await fetch(API_BASE + '/api/auth/me', { credentials: 'include' });
      if (res.ok) {
        var data = await res.json();
        widget.innerHTML =
          '<span class="auth-greeting">' + t('nav.greeting', { email: escHtml(data.email) }) + '</span>' +
          (data.is_admin ? adminMenuHtml() : '') +
          '<a class="auth-btn" href="perfil.html">' + t('nav.profile') + '</a>' +
          '<button class="auth-btn auth-btn--logout" id="btn-logout">' + t('nav.logout') + '</button>';
        document.getElementById('btn-logout').addEventListener('click', logout);
        var adminMenu = widget.querySelector('.bar-menu');
        if (adminMenu && typeof window.initBarMenu === 'function') window.initBarMenu(adminMenu);
      } else {
        showGuestButtons(widget);
      }
    } catch (_) {
      showGuestButtons(widget);
    }
  }

  /* Sections of admin.html (its <h2>s). Catalan only, like the admin panel itself.
     Only drawn for admins: the backend still guards admin.html and /api/admin/*. */
  var ADMIN_SECTIONS = [
    ['', 'Panell'],
    ['section-refresh', 'Refresh manual'],
    ['section-centres', 'Actualitzar centres'],
    ['section-fpo', 'Cursos FPO (SOC)'],
    ['section-sepe-programes', 'Programes del SEPE'],
    ['section-scheduler', 'Refresh periòdic'],
    ['section-users', 'Usuaris registrats'],
    ['section-feedback', 'Comentaris'],
    ['section-corrections', 'Correccions'],
    ['section-terms', 'Equivalències de cerca'],
    ['section-misses', 'Cerques sense resultat'],
    ['section-baixes', 'Baixes sense equivalència']
  ];

  function adminMenuHtml() {
    return '<details class="bar-menu">' +
      '<summary class="auth-btn">' + t('nav.admin') +
      '<svg class="bar-menu-chevron" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>' +
      '</summary><div class="bar-menu-panel">' +
      ADMIN_SECTIONS.map(function (section) {
        return '<a href="admin.html' + (section[0] ? '#' + section[0] : '') + '">' + section[1] + '</a>';
      }).join('') +
      '</div></details>';
  }

  function showGuestButtons(widget) {
    widget.innerHTML =
      '<a class="auth-btn auth-btn--login" href="login.html">' + t('nav.login') + '</a>' +
      '<a class="auth-btn auth-btn--primary" href="register.html">' + t('nav.register') + '</a>';
    /* Below 769px «Entra» moves into the bar menu (topbar.js); site.css hides the bar button. */
    var navPanel = document.querySelector('.bar-menu--nav .bar-menu-panel');
    if (navPanel && !navPanel.querySelector('.bar-menu-login')) {
      var login = document.createElement('a');
      login.href = 'login.html';
      login.className = 'bar-menu-mobile bar-menu-login';
      login.setAttribute('data-i18n', 'nav.login');
      login.textContent = t('nav.login');
      navPanel.appendChild(login);
    }
  }

  async function logout() {
    await fetch(API_BASE + '/api/auth/logout', { method: 'POST', credentials: 'include' }).catch(function () { });
    // Pla 117: on a shared computer the next account must not inherit this one's «Ja el tinc».
    try { localStorage.removeItem('heldRefs'); } catch (e) { }
    window.location.reload();
  }

  function escHtml(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  // Avisos de tornada del backend: /?verified=1, /?unsubscribed=1, /?unsubscribe_error=1, /?google_error=<codi>.
  function showRedirectToast() {
    var url = new URL(window.location.href);
    var params = url.searchParams;
    var key = params.get('verified') === '1' ? 'auth.verified.toast'
      : params.get('unsubscribed') === '1' ? 'auth.unsubscribed.toast'
      : params.get('unsubscribe_error') === '1' ? 'auth.unsubscribe_error.toast'
      : params.get('google_error') ? 'auth.google_error.toast' : null;
    if (!key) return;
    var isError = key === 'auth.google_error.toast' || key === 'auth.unsubscribe_error.toast';
    ['verified', 'unsubscribed', 'unsubscribe_error', 'google_error'].forEach(function (k) { params.delete(k); });
    history.replaceState(null, '', url);
    var toast = document.createElement('div');
    toast.setAttribute('role', isError ? 'alert' : 'status');
    toast.textContent = t(key);
    Object.assign(toast.style, {
      position: 'fixed', top: '24px', left: '50%',
      transform: 'translateX(-50%)',
      background: isError ? '#b3261e' : '#2e7d32', color: '#fff',
      padding: '12px 24px', borderRadius: '8px',
      fontSize: '15px', fontWeight: '500',
      boxShadow: '0 4px 12px rgba(0,0,0,0.2)',
      zIndex: '9999', opacity: '0',
      transition: 'opacity 0.3s ease',
    });
    document.body.appendChild(toast);
    requestAnimationFrame(function () { toast.style.opacity = '1'; });
    setTimeout(function () {
      toast.style.opacity = '0';
      setTimeout(function () { toast.remove(); }, 300);
    }, 5000);
  }

  document.addEventListener('DOMContentLoaded', function () { initAuth(); showRedirectToast(); });
})();
