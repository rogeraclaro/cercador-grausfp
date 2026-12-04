"""test_static_seo.py — canonical, hreflang and noindex of the static pages (plan 111, block 3)."""
import os
import re

import pytest

import og_page

FRONTEND = os.path.join(os.path.dirname(__file__), '..', '..', 'frontend')
SITE = 'https://grausfp.es'
PRIVATE = {'login', 'register', 'forgot-password', 'reset-password', 'alertes', 'seguiment', 'perfil', 'admin',
           'ocupacions', 'compara', 'llista', 'llistes',
           'manteniment'}  # plan 114: nginx serves it with 503 when the backend is down; never indexed
CA_ONLY = {'avis-legal', 'politica-privacitat'}
# Content depends on the query string (?ref=): no canonical, so itineraries are not collapsed into one URL.
NO_CANONICAL = {'itinerari'}


def _html(page):
    with open(os.path.join(FRONTEND, page + '.html'), encoding='utf-8') as f:
        return f.read()


def _url(page):
    return SITE + '/' if page == 'index' else f'{SITE}/{page}.html'


ALL_PAGES = sorted(f[:-5] for f in os.listdir(FRONTEND) if f.endswith('.html'))


def test_every_page_is_classified():
    public = set(og_page.PAGES_ES) | CA_ONLY
    assert set(ALL_PAGES) == public | PRIVATE, set(ALL_PAGES) ^ (public | PRIVATE)


@pytest.mark.parametrize('page', ALL_PAGES)
def test_page_rule(page):
    body = _html(page)
    canonicals = re.findall(r'<link rel="canonical" href="([^"]+)">', body)
    hreflangs = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', body))
    noindex = '<meta name="robots" content="noindex">' in body
    if page in PRIVATE:
        assert noindex and not canonicals and not hreflangs
    elif page in NO_CANONICAL:
        assert not noindex and not canonicals and not hreflangs
    elif page in CA_ONLY:
        assert canonicals == [_url(page)] and not hreflangs and not noindex
    else:
        assert canonicals == [_url(page)] and not noindex
        assert hreflangs == {'ca': _url(page), 'es': f'{SITE}/{page}.html?lang=es', 'x-default': _url(page)}


@pytest.mark.parametrize('page', sorted(set(og_page.PAGES_ES) - NO_CANONICAL))
def test_spanish_version_is_its_own_canonical(page):
    out = og_page.render_es(page, SITE)
    assert re.findall(r'<link rel="canonical" href="([^"]+)">', out) == [f'{SITE}/{page}.html?lang=es']
    assert f'hreflang="ca" href="{_url(page)}"' in out     # alternates unchanged
