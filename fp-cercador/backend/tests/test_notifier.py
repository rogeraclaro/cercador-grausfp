"""notifier._build_html — data from other sites is escaped (plan 117)."""
import notifier


def test_el_nom_d_una_familia_amb_html_surt_escapat():
    items = [{"ts": "2026-12-11T10:00:00", "total": 12,
              "changes": {"new_families": ["<a href='https://mal.example'>Clica</a>"]}}]
    out = notifier._build_html(items, "https://grausfp.es")
    assert "<a href='https://mal.example'>" not in out
    assert "&lt;a href=&#x27;https://mal.example&#x27;&gt;Clica&lt;/a&gt;" in out
