"""Public legal documents for a hosted FMScouter site.

Canonical copy lives here so /privacy, /terms, /cookies, and /disclaimer stay
in sync with the in-app Legal index.
"""
from __future__ import annotations

from typing import Any, Iterable

from dash import dcc, html
import dash_bootstrap_components as dbc

LAST_UPDATED = "22 December 2026"
CONTACT_GITHUB_ISSUES = "https://github.com/AlbertShen31/FMScouter/issues"
REPO_URL = "https://github.com/AlbertShen31/FMScouter"

LEGAL_DOCS: tuple[dict[str, str], ...] = (
    {
        "id": "privacy",
        "path": "/privacy",
        "nav": "Privacy policy",
        "title": "Privacy policy",
        "lead": "What this site stores when you use FMScouter, where it lives, and how to delete it.",
    },
    {
        "id": "terms",
        "path": "/terms",
        "nav": "Terms of use",
        "title": "Terms of use",
        "lead": "Rules for using a published FMScouter site, including uploads and acceptable use.",
    },
    {
        "id": "cookies",
        "path": "/cookies",
        "nav": "Cookie policy",
        "title": "Cookie policy",
        "lead": "Cookies, browser storage, and third-party requests used to run the app.",
    },
    {
        "id": "disclaimer",
        "path": "/disclaimer",
        "nav": "Disclaimer",
        "title": "Disclaimer",
        "lead": "Unofficial fan-tool notice, trademarks, and limits of the scores FMScouter shows.",
    },
)

LEGAL_PATHS = frozenset({"/legal", *(doc["path"] for doc in LEGAL_DOCS)})

_DOC_BY_ID = {doc["id"]: doc for doc in LEGAL_DOCS}


def _p(*parts: Any) -> html.P:
    return html.P(list(parts), className="lg-p")


def _h(text: str) -> html.H3:
    return html.H3(text, className="lg-h")


def _ul(items: Iterable[Any]) -> html.Ul:
    return html.Ul([html.Li(item) for item in items], className="lg-list")


def _a(label: str, href: str) -> dcc.Link | html.A:
    if href.startswith("/"):
        return dcc.Link(label, href=href, className="lg-inline-link")
    return html.A(
        label,
        href=href,
        className="lg-inline-link",
        target="_blank",
        rel="noopener noreferrer",
    )


def _contact_line() -> html.P:
    return _p(
        "Questions about these documents can go to the operator of this FMScouter "
        "site. For the public source repository, use ",
        _a("GitHub Issues", CONTACT_GITHUB_ISSUES),
        ".",
    )


def _privacy_body() -> list[Any]:
    return [
        _p(
            "This privacy policy describes how FMScouter handles information when "
            "the app is published as a website. It covers the current product: a "
            "Football Manager scouting tool with no user accounts, no payments, "
            "and no advertising or analytics scripts."
        ),
        _h("Who is responsible"),
        _p(
            "The operator of the hosted site decides where the app runs and who "
            "can open it. That operator is the controller for information stored "
            "on that host. The source code lives at ",
            _a("github.com/AlbertShen31/FMScouter", REPO_URL),
            ".",
        ),
        _h("What the site handles"),
        _p("Depending on which pages you use, FMScouter may process:"),
        _ul(
            [
                "CSV exports you upload in the browser, including player or staff "
                "attributes, match stats, wages, contracts, and fees.",
                "Football Manager save files (.fm) that Save export or Careers "
                "read from the computer running the app.",
                "Derived files the app writes while you work: scored caches, "
                "profile libraries, career snapshots, formation and role packs, "
                "and display settings.",
                "In-game names of players and staff. Those names can match real "
                "footballers as represented in Football Manager.",
                "Technical request data the host or reverse proxy may log, such "
                "as IP address, browser type, and the pages requested.",
            ]
        ),
        _p(
            "Moneyball and squad-finance exports can include contract and wage "
            "details. Treat those files as confidential."
        ),
        _h("Where information is stored"),
        _p(
            "Uploaded CSVs and generated caches are saved on the host under the "
            "app’s data folders, including data/uploads/. Profile libraries, "
            "careers, and UI settings are also stored on that host. Parsed table "
            "state for a browsing session can also sit in the browser’s "
            "sessionStorage so large exports do not need to be resent on every click."
        ),
        _p(
            "Careers import compact player attributes and season stats from a "
            "save or CSV. Raw .fm files are not kept after that import."
        ),
        _h("No accounts, shared host"),
        _p(
            "The current app has no login. Anyone who can open the published "
            "URL can use the same upload library, profiles, careers, and settings "
            "unless the operator adds access control. Do not upload files you "
            "want to keep private on a site that other people can reach."
        ),
        _h("How information is used"),
        _p("FMScouter uses stored files only to:"),
        _ul(
            [
                "Parse exports, score roles and stats, and show tables, charts, and depth views.",
                "Remember libraries, careers, formations, and display settings between visits.",
                "Let you download scored CSVs or generated views that you asked for.",
                "Keep the site running, diagnose faults, and protect the host if logs are enabled.",
            ]
        ),
        _p(
            "The app does not sell personal information, does not run ads, and "
            "does not send your uploads to Sports Interactive, SEGA, or a "
            "scouting marketplace."
        ),
        _h("Browser storage and third parties"),
        _p(
            "The page loads Inter from Google Fonts. Role scores also loads "
            "Barlow Condensed and Source Sans 3. Bootstrap CSS comes "
            "from jsDelivr, and icon drawings from the Iconify API. Those "
            "requests can send your IP address and browser details to those "
            "providers. Flag icons used in tables are served from this site. "
            "See the ",
            _a("cookie policy", "/cookies"),
            " for the storage list.",
        ),
        _h("How long information is kept"),
        _p(
            "Saved CSVs, caches, profiles, and careers stay on the host until "
            "someone deletes them in the app or on disk. Session storage lasts "
            "until the browser tab or session is cleared. Host logs, if any, "
            "follow the operator’s hosting settings."
        ),
        _h("Your choices"),
        _ul(
            [
                "Delete saved exports from the Uploads page.",
                "Remove profile libraries, careers, or custom packs from the pages that manage them.",
                "Clear site data in the browser to drop sessionStorage for this origin.",
                "Ask the site operator to delete files that remain on the host.",
            ]
        ),
        _p(
            "If privacy law in your country gives you rights of access, "
            "correction, deletion, restriction, or objection, contact the "
            "operator of this site. Because there are no accounts, the operator "
            "may need the approximate time of upload and the file names involved."
        ),
        _h("Children"),
        _p(
            "FMScouter is a tool for Football Manager players. It is not directed "
            "at children under 13, and it does not knowingly collect personal "
            "information from children."
        ),
        _h("Security"),
        _p(
            "Uploads are not published as static files by the app, but anyone "
            "with access to the host disk or to an unprotected site URL may be "
            "able to read them. Operators should keep the host patched, limit "
            "who can open the site, and avoid leaving wage files on a shared machine."
        ),
        _h("Changes"),
        _p(
            "If the product starts using accounts, analytics, or a new storage "
            "location, this policy will be updated and the date at the top will change."
        ),
        _h("Contact"),
        _contact_line(),
    ]


def _terms_body() -> list[Any]:
    return [
        _p(
            "These terms apply when you use a published FMScouter website. By "
            "opening the site or uploading files, you agree to these terms, the ",
            _a("privacy policy", "/privacy"),
            ", the ",
            _a("cookie policy", "/cookies"),
            ", and the ",
            _a("disclaimer", "/disclaimer"),
            ".",
        ),
        _h("The service"),
        _p(
            "FMScouter scores and filters Football Manager exports. Features "
            "include role scores, player and staff stats, squad finance, "
            "profiles, formations, careers, and save export. The operator may "
            "change, pause, or stop the site."
        ),
        _h("Unofficial fan tool"),
        _p(
            "FMScouter is an independent project. It is not affiliated with, "
            "endorsed by, or sponsored by Sports Interactive, SEGA, or Football "
            "Manager. Use of Football Manager remains subject to the game’s own "
            "licence terms."
        ),
        _h("Your files"),
        _p(
            "You may upload or open only files you have the right to use. You "
            "are responsible for the exports, saves, names, wages, and notes you "
            "put into the app. Do not upload malware, or files taken from "
            "someone else’s game or computer without permission."
        ),
        _p(
            "Save export and Careers can open a file chooser on the computer "
            "that runs FMScouter. Those tools are meant for a machine you "
            "control. A public host should not expose that chooser to strangers."
        ),
        _h("Acceptable use"),
        _p("You agree not to:"),
        _ul(
            [
                "Probe, overload, or disrupt the site or its host.",
                "Try to read files or settings that the operator did not make available to you.",
                "Use the site to break the law or to harass other people.",
                "Misrepresent FMScouter as an official Football Manager product.",
            ]
        ),
        _h("Intellectual property"),
        _p(
            "Football Manager, Sports Interactive, and SEGA names and marks "
            "belong to their owners. FMScouter’s own code and interface belong "
            "to the project maintainers, except for third-party libraries and "
            "assets listed in the disclaimer. Scores and tables you generate "
            "from your exports are for your own Football Manager use."
        ),
        _h("No warranty"),
        _p(
            "The site is provided as available. Role scores, percentiles, wage "
            "models, and personality estimates can be wrong, incomplete, or "
            "out of date after a game patch. Check important decisions against "
            "the game itself."
        ),
        _h("Limitation of liability"),
        _p(
            "To the extent the law allows, the operator and maintainers are not "
            "liable for lost saves, lost exports, missed transfers, wage "
            "decisions, or other losses that come from using or being unable to "
            "use the site."
        ),
        _h("Stopping use"),
        _p(
            "You can stop using the site at any time and delete files you "
            "control. The operator may block access that breaks these terms or "
            "puts the host at risk."
        ),
        _h("Changes"),
        _p(
            "Updated terms take effect when they are posted on this page. "
            "Continued use after a change means you accept the new terms."
        ),
        _h("Contact"),
        _contact_line(),
    ]


def _cookies_body() -> list[Any]:
    return [
        _p(
            "This cookie policy explains cookies and similar browser storage on "
            "a published FMScouter site. The current app does not use advertising "
            "or analytics cookies."
        ),
        _h("What we use"),
        _p("FMScouter relies on the following:"),
        _ul(
            [
                "sessionStorage in your browser, used by Dash to keep parsed "
                "CSV sessions and page filters for the current tab. Keys include "
                "role-score, stats, staff, finance, and schedule session stores.",
                "Optional host or reverse-proxy cookies, if the operator puts "
                "the site behind a login, HTTPS terminator, or load balancer. "
                "The app itself does not set an account cookie today.",
                "Standard browser caching of this site’s CSS, JavaScript, and flag images.",
            ]
        ),
        _h("Third-party requests"),
        _p(
            "Loading a page can contact other services. Those services may set "
            "their own cookies or collect request data under their policies:"
        ),
        _ul(
            [
                "Google Fonts (fonts.googleapis.com and fonts.gstatic.com) for Inter, plus Barlow Condensed and Source Sans 3 on Role scores.",
                "jsDelivr (cdn.jsdelivr.net) for the Bootstrap stylesheet.",
                "Iconify API (api.iconify.design) for interface icons.",
            ]
        ),
        _p(
            "Nation flags in tables are served from this site’s assets, after "
            "the Flagpedia icon set was bundled with the app."
        ),
        _h("Why this storage is used"),
        _p(
            "Session storage keeps large scored tables usable without uploading "
            "the same CSV again on every callback. Theme and colour choices are "
            "saved on the host in the app settings files so the next visit can "
            "reload them. Third-party requests fetch fonts, CSS, and icons the "
            "interface needs to draw."
        ),
        _h("How to control storage"),
        _ul(
            [
                "Clear site data or sessionStorage for this origin in your browser settings.",
                "Block third-party requests with browser or network controls. Fonts, Bootstrap styles, or icons may then fall back or fail to load.",
                "Ask the operator whether the published host adds its own cookies, such as a login gate.",
            ]
        ),
        _p(
            "Because the current app does not use non-essential tracking "
            "cookies, it does not show a marketing cookie banner. If analytics "
            "or ads are added later, this page will be updated first."
        ),
        _h("Changes"),
        _p(
            "If storage or third-party requests change, this policy and the date "
            "at the top will be updated."
        ),
        _h("Contact"),
        _contact_line(),
    ]


def _disclaimer_body() -> list[Any]:
    return [
        _p(
            "FMScouter is an unofficial Football Manager companion. Read this "
            "page together with the ",
            _a("terms of use", "/terms"),
            " and ",
            _a("privacy policy", "/privacy"),
            ".",
        ),
        _h("Not an official product"),
        _p(
            "This site is not affiliated with, endorsed by, or sponsored by "
            "Sports Interactive, SEGA, or Football Manager. Football Manager "
            "and related names, logos, and data belong to their owners."
        ),
        _h("Game data"),
        _p(
            "Tables show information from exports or saves that you provide. "
            "Player and staff names, clubs, attributes, and stats are Football "
            "Manager data. They can differ from the real world and from later "
            "game patches."
        ),
        _h("Scores are estimates"),
        _p(
            "Role scores, percentiles, wage models, hidden-attribute estimates, "
            "and depth-chart ranks are calculations for scouting inside the "
            "game. They are not scouting advice, financial advice, or a "
            "prediction of real-world results."
        ),
        _h("Inspired work"),
        _p(
            "FMScouter grew from a public Python evaluation script associated "
            "with the YouTube channel squirrel_plays. The site is an independent "
            "project and is not an official channel product."
        ),
        _h("Third-party assets"),
        _ul(
            [
                "Nation flag icons come from the Flagpedia 20×15 waving set.",
                "Some archetype icons are Game Icons (CC BY 3.0), loaded through Iconify.",
                "Interface libraries include Dash, Bootstrap, Mantine, Plotly, and related open-source packages.",
            ]
        ),
        _h("Availability"),
        _p(
            "The operator may change or withdraw the site. Local files on your "
            "own computer remain your responsibility to back up."
        ),
        _h("Contact"),
        _contact_line(),
    ]


_BODIES = {
    "privacy": _privacy_body,
    "terms": _terms_body,
    "cookies": _cookies_body,
    "disclaimer": _disclaimer_body,
}


def document_plain_text(doc_id: str) -> str:
    """Flatten a document to plain text for tests and search."""
    chunks: list[str] = []

    def walk(node: Any) -> None:
        if node is None:
            return
        if isinstance(node, str):
            chunks.append(node)
            return
        children = getattr(node, "children", None)
        if isinstance(children, (list, tuple)):
            for child in children:
                walk(child)
        elif children is not None:
            walk(children)

    for block in _BODIES[doc_id]():
        walk(block)
    return " ".join(chunks)


def _sidebar(active_id: str | None) -> html.Aside:
    links = [
        html.Li(
            dcc.Link(
                "Legal index",
                href="/legal",
                className="lg-nav-link" + (" is-active" if active_id is None else ""),
            )
        )
    ]
    for doc in LEGAL_DOCS:
        links.append(
            html.Li(
                dcc.Link(
                    doc["nav"],
                    href=doc["path"],
                    className="lg-nav-link"
                    + (" is-active" if doc["id"] == active_id else ""),
                )
            )
        )
    return html.Aside(
        [
            html.Div("Documents", className="lg-nav-group-label"),
            html.Ul(links, className="lg-nav-list"),
        ],
        className="lg-sidebar",
    )


def _index_body() -> list[Any]:
    cards = []
    for doc in LEGAL_DOCS:
        cards.append(
            dcc.Link(
                [
                    html.H2(doc["title"], className="lg-card-title"),
                    html.P(doc["lead"], className="lg-card-lead"),
                    html.Span("Read document", className="lg-card-cta"),
                ],
                href=doc["path"],
                className="lg-card",
            )
        )
    return [
        _p(
            "These pages are the public documents for a hosted FMScouter site. "
            "They describe the current app: no accounts, host-side file storage, "
            "and no ads or analytics."
        ),
        html.Div(cards, className="lg-card-grid"),
        html.P(
            f"Last updated {LAST_UPDATED}.",
            className="lg-updated",
        ),
    ]


def legal_layout(doc_id: str | None = None) -> dbc.Container:
    """Render the legal index or one named document."""
    if doc_id is None:
        title = "Legal"
        lead = "Privacy, terms, cookies, and disclaimer for a published FMScouter site."
        body = _index_body()
        page_title_id = "legal"
    else:
        doc = _DOC_BY_ID[doc_id]
        title = doc["title"]
        lead = doc["lead"]
        body = [
            html.P(f"Last updated {LAST_UPDATED}.", className="lg-updated"),
            *_BODIES[doc_id](),
        ]
        page_title_id = doc_id

    return dbc.Container(
        [
            html.Div(
                [
                    html.Header(
                        [
                            html.P("FMScouter", className="lg-kicker"),
                            html.H1(title, className="lg-page-title"),
                            html.P(lead, className="lg-lead"),
                        ],
                        className="lg-hero",
                    ),
                    html.Div(
                        [
                            _sidebar(doc_id),
                            html.Article(
                                body,
                                className="lg-article",
                                id=f"lg-article-{page_title_id}",
                            ),
                        ],
                        className="lg-layout",
                    ),
                ],
                className="lg-page-inner",
            )
        ],
        fluid=True,
        className="lg-page",
    )


def footer() -> html.Footer:
    links = [
        dcc.Link("Legal", href="/legal", className="app-footer-link"),
        dcc.Link("Privacy", href="/privacy", className="app-footer-link"),
        dcc.Link("Terms", href="/terms", className="app-footer-link"),
        dcc.Link("Cookies", href="/cookies", className="app-footer-link"),
        dcc.Link("Disclaimer", href="/disclaimer", className="app-footer-link"),
    ]
    return html.Footer(
        dbc.Container(
            [
                html.Nav(links, className="app-footer-nav", **{"aria-label": "Legal"}),
                html.P(
                    "Unofficial Football Manager companion. Not affiliated with Sports Interactive or SEGA.",
                    className="app-footer-note",
                ),
            ],
            fluid=True,
            className="app-footer-inner",
        ),
        className="app-footer",
    )
