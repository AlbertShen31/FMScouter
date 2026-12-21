"""Legal documents required to publish the site."""
from __future__ import annotations

from components.legal_docs import (
    LAST_UPDATED,
    LEGAL_DOCS,
    LEGAL_PATHS,
    document_plain_text,
    footer,
    legal_layout,
)


REQUIRED_SNIPPETS = {
    "privacy": (
        "no user accounts",
        "sessionStorage",
        "data/uploads/",
        "Google Fonts",
        "does not sell personal information",
        "children under 13",
    ),
    "terms": (
        "Sports Interactive",
        "You may upload or open only files you have the right to use",
        "as available",
    ),
    "cookies": (
        "does not use advertising",
        "api.iconify.design",
        "cdn.jsdelivr.net",
        "fonts.googleapis.com",
    ),
    "disclaimer": (
        "unofficial Football Manager companion",
        "not affiliated",
        "Flagpedia",
        "Game Icons",
    ),
}


def test_legal_docs_cover_publish_set():
    ids = [doc["id"] for doc in LEGAL_DOCS]
    assert ids == ["privacy", "terms", "cookies", "disclaimer"]
    assert LEGAL_PATHS == {
        "/legal",
        "/privacy",
        "/terms",
        "/cookies",
        "/disclaimer",
    }
    assert LAST_UPDATED


def test_legal_copy_matches_current_app_practices():
    for doc_id, snippets in REQUIRED_SNIPPETS.items():
        text = document_plain_text(doc_id)
        for snippet in snippets:
            assert snippet in text, f"{doc_id} missing {snippet!r}"


def test_legal_layouts_and_footer_render():
    index = legal_layout()
    privacy = legal_layout("privacy")
    assert index.className == "lg-page"
    assert privacy.className == "lg-page"
    foot = footer()
    assert foot.className == "app-footer"
