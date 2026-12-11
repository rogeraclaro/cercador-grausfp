"""
own_url.py — URLs listed by a third-party site are fetched only on that site (plan 117).

Foment's sitemap and CCOO's product API give the addresses of the course pages. The scraper runs
on the VPS, next to internal services on 127.0.0.1, so a listed URL must be https on the source's
own host, and so must every redirect it leads to.
"""
import re
from urllib.parse import urljoin, urlsplit

import requests

_CONTROL_RE = re.compile(r'[\x00-\x20\x7f]')


def clean_url(url) -> str:
    """The URL without control characters or spaces (they would break an .ics line or a link)."""
    return _CONTROL_RE.sub('', url) if isinstance(url, str) else ''


def own_url(url, host: str) -> str:
    """`url` if it is https on exactly `host` and has no control characters; '' otherwise."""
    if not isinstance(url, str) or _CONTROL_RE.search(url):
        return ''
    parts = urlsplit(url)
    if parts.scheme != 'https' or parts.hostname != host or parts.port not in (None, 443):
        return ''
    return url


class OffSiteURL(requests.RequestException):
    """A listed URL, or a redirect, that leaves the source's own host."""


def get_own(session, url: str, host: str, *, max_redirects: int = 3, **kwargs):
    """session.get on `host` only: redirects are followed by hand and each one is checked."""
    for _ in range(max_redirects + 1):
        if not own_url(url, host):
            raise OffSiteURL(f'fora de {host}: {url!r}')
        resp = session.get(url, allow_redirects=False, **kwargs)
        if not resp.is_redirect:
            return resp
        url = urljoin(url, resp.headers.get('Location', ''))
    raise OffSiteURL(f'massa redireccions: {url!r}')
