"""Staff scores: browse ranked exports by role, or enter attributes manually."""
from __future__ import annotations

from dash import ALL, Input, Output, State, callback, ctx, dcc, html, no_update, register_page
import dash_bootstrap_components as dbc
import dash_mantine_components as dmc

from components.player_filters import help_icon
from components.player_table import player_data_table
from components.scouting_shell import (
    parsed_players,
    register_library_select_callbacks,
    upload_card,
    workflow_gate,
)
from scoring import staff_scorer as ss
from scoring.export_sources import (
    export_source_legend,
    merge_squad_and_scouting,
    name_with_source_html,
)
from scoring.staff_export import parse_staff_export, score_staff_for_role, staff_row_key

register_page(__name__, path="/staff-scores", name="Staff scores")

_ATTRS = ss.attributes()
_ROLES = ss.roles()
_DEFAULT_ROLE = "coach"
_DEFAULT_MODE = "numbers"
_DEFAULT_PAGE_MODE = "browse"
_ROLE_CATEGORIES = ("Coaching", "Recruitment", "Medical")
_GROUP_ORDER = (
    "Coaching",
    "Goalkeeping",
    "Mental",
    "Knowledge",
    "Data",
    "Medical",
    "Other",
)
_BAND_OPTIONS = ss.staff_band_options()

PAGE_TIP = (
    "Browse: load a staff CSV from Uploads (Save export → Staff), pick a role, and "
    "rank everyone by the FM24 Pre-Game Editor weights. Manual: enter one person’s "
    "attributes as 1–20 numbers or word ratings. Missing export attributes are omitted "
    "from the average (not treated as 1)."
)


def _roles_by_category() -> list[tuple[str, list[dict]]]:
    grouped: dict[str, list[dict]] = {cat: [] for cat in _ROLE_CATEGORIES}
    for role in _ROLES:
        cat = str(role.get("category") or "Coaching")
        grouped.setdefault(cat, []).append(role)
    return [(cat, roles) for cat, roles in grouped.items() if roles]


def _role_options() -> list[dict]:
    return [
        {
            "group": category,
            "items": [{"value": role["id"], "label": role["label"]} for role in roles],
        }
        for category, roles in _roles_by_category()
    ]


def _attr_input(attr: dict) -> html.Div:
    attr_id = str(attr["id"])
    label = str(attr["label"])
    if attr.get("abbr"):
        label = f"{label} ({attr['abbr']})"
    if attr.get("hidden"):
        label = f"{label} (hidden)"
    return html.Div(
        [
            html.Label(label, className="ss-attr-label", htmlFor=f"ss-attr-{attr_id}"),
            html.Div(
                [
                    dmc.NumberInput(
                        id={"type": "ss-attr", "attr": attr_id},
                        min=1,
                        max=20,
                        step=1,
                        decimalScale=0,
                        hideControls=False,
                        value=1,
                        debounce=200,
                        placeholder="1",
                        className="ss-attr-input",
                        size="sm",
                    ),
                    dmc.Select(
                        id={"type": "ss-attr-band", "attr": attr_id},
                        data=_BAND_OPTIONS,
                        value=ss.DEFAULT_BAND_ID,
                        searchable=False,
                        clearable=False,
                        allowDeselect=False,
                        className="ss-attr-band",
                        size="sm",
                    ),
                ],
                className="ss-attr-control",
            ),
            html.Span("", id={"type": "ss-weight-badge", "attr": attr_id}, className="ss-weight-badge"),
        ],
        className="ss-attr-row",
        id={"type": "ss-attr-wrap", "attr": attr_id},
    )


def _attr_groups() -> list[html.Div]:
    by_group: dict[str, list] = {g: [] for g in _GROUP_ORDER}
    for attr in _ATTRS:
        group = str(attr.get("group") or "Other")
        by_group.setdefault(group, []).append(attr)
    cards = []
    for group in _GROUP_ORDER:
        items = by_group.get(group) or []
        if not items:
            continue
        cards.append(
            html.Div(
                [
                    html.Div(group, className="ss-group-title"),
                    html.Div([_attr_input(attr) for attr in items], className="ss-group-body"),
                ],
                className="ss-group-card",
            )
        )
    return cards


def _role_button(role: dict) -> html.Button:
    role_id = str(role["id"])
    active = " active" if role_id == _DEFAULT_ROLE else ""
    return html.Button(
        [
            html.Span(role["label"], className="ss-role-name"),
            html.Span(
                "—",
                id={"type": "ss-role-score", "role": role_id},
                className="ss-role-score",
            ),
            html.Span(
                "0%",
                id={"type": "ss-role-cov", "role": role_id},
                className="ss-role-cov",
            ),
        ],
        id={"type": "ss-role-pick", "role": role_id},
        n_clicks=0,
        className="ss-role-item" + active,
        title="Show contribution for this role",
    )


def _role_buttons() -> list:
    items = []
    for category, roles in _roles_by_category():
        items.append(html.Div(category, className="ss-role-cat"))
        items.extend(_role_button(role) for role in roles)
    return items


def _manual_panel() -> html.Div:
    return html.Div(
        [
            html.Div(
                [
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span("Attributes", className="ss-panel-title"),
                                    html.Div(
                                        [
                                            dmc.SegmentedControl(
                                                id="ss-mode",
                                                value=_DEFAULT_MODE,
                                                data=[
                                                    {"value": "numbers", "label": "Numbers"},
                                                    {
                                                        "value": "thresholds",
                                                        "label": "Thresholds",
                                                    },
                                                ],
                                                size="xs",
                                                className="ss-mode-toggle",
                                            ),
                                            html.Button(
                                                "Clear",
                                                id="ss-clear",
                                                n_clicks=0,
                                                className="ss-btn ghost",
                                            ),
                                        ],
                                        className="ss-panel-actions",
                                    ),
                                ],
                                className="ss-panel-head",
                            ),
                            html.Div(
                                id="ss-band-legend",
                                className="ss-band-legend",
                                hidden=True,
                                children=(
                                    "Elite 20 · Outstanding 18–19 · Very Good 15–17 · Good 12–14 · "
                                    "Average 10–11 · Competent 7–9 · Reasonable 4–6 · Unsuited 1–3 "
                                    "(midpoint used for scores)"
                                ),
                            ),
                            html.Div(
                                _attr_groups(),
                                className="ss-attr-grid is-numbers",
                                id="ss-attr-grid",
                            ),
                        ],
                        className="ss-panel ss-inputs",
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span("Role focus", className="ss-panel-title"),
                                    dmc.Select(
                                        id="ss-role-select",
                                        data=_role_options(),
                                        value=_DEFAULT_ROLE,
                                        searchable=True,
                                        clearable=False,
                                        className="ss-role-select",
                                        size="sm",
                                    ),
                                ],
                                className="ss-panel-head",
                            ),
                            html.Div(id="ss-focus-score", className="ss-focus"),
                            html.Div(_role_buttons(), className="ss-role-list"),
                            html.Div("Contribution", className="ss-section-label"),
                            html.Div(id="ss-breakdown", className="ss-breakdown"),
                        ],
                        className="ss-panel ss-results",
                    ),
                ],
                className="ss-layout",
            ),
        ],
        id="ss-manual-panel",
        hidden=True,
        className="ss-manual-panel",
    )


def _browse_panel() -> html.Div:
    return html.Div(
        [
            upload_card(
                "ss",
                "1. Saved staff export",
                library_page="staff_scores",
                library_only=True,
                secondary="scouting",
                header_tip=(
                    "Choose club staff and/or a wider hiring pool from Uploads. "
                    "Generate staff CSVs on Save export (Export kind → Staff). "
                    "Club wins on Unique ID duplicates."
                ),
                header_help_id="ss-upload-help",
                include_data_rev=True,
                card_id="ss-upload-card",
                class_name="mb-3 rs-section-card rs-next-step",
            ),
            html.Div(
                dbc.Card(
                    [
                        dbc.CardHeader(
                            html.Div(
                                [
                                    html.Span("2. Staff role"),
                                    *help_icon(
                                        "Scores use FM24 Pre-Game Editor role weights "
                                        "(hidden staff CA / valuation estimate).",
                                        "ss-browse-role-help",
                                    ),
                                ],
                                className="rs-card-header-title",
                            )
                        ),
                        dbc.CardBody(
                            [
                                dmc.Select(
                                    id="ss-browse-role",
                                    data=_role_options(),
                                    value=_DEFAULT_ROLE,
                                    searchable=True,
                                    clearable=False,
                                    className="ss-role-select",
                                    size="sm",
                                ),
                            ]
                        ),
                    ],
                    id="ss-roles-card",
                    className="mb-3 rs-section-card",
                ),
                id="ss-roles-wrap",
                hidden=True,
            ),
            html.Div(
                [
                    dbc.Card(
                        [
                            dbc.CardHeader(
                                html.Div(
                                    [
                                        html.Span("3. Shortlist"),
                                        *help_icon(
                                            "Ranked by the selected role score. "
                                            "Search, age, job, and min-score filters apply.",
                                            "ss-shortlist-help",
                                        ),
                                    ],
                                    className="rs-card-header-title",
                                )
                            ),
                            dbc.CardBody(
                                [
                                    html.Div(
                                        id="ss-source-legend",
                                        className="mb-2",
                                    ),
                                    html.Div(
                                        [
                                            dmc.TextInput(
                                                id="ss-search",
                                                placeholder="Search name / club / job",
                                                value="",
                                                debounce=200,
                                                className="rs-search",
                                            ),
                                            dmc.NumberInput(
                                                id="ss-age-min",
                                                label="Age min",
                                                value=None,
                                                min=15,
                                                max=80,
                                                hideControls=False,
                                                debounce=200,
                                            ),
                                            dmc.NumberInput(
                                                id="ss-age-max",
                                                label="Age max",
                                                value=None,
                                                min=15,
                                                max=80,
                                                hideControls=False,
                                                debounce=200,
                                            ),
                                            dmc.TextInput(
                                                id="ss-job-filter",
                                                label="Job contains",
                                                placeholder="optional",
                                                value="",
                                                debounce=200,
                                            ),
                                            dmc.NumberInput(
                                                id="ss-min-score",
                                                label="Min score",
                                                value=None,
                                                min=1,
                                                max=20,
                                                decimalScale=2,
                                                hideControls=False,
                                                debounce=200,
                                            ),
                                        ],
                                        className="ss-browse-filters mb-3",
                                    ),
                                    html.Div(
                                        id="ss-table-caption",
                                        className="text-muted mb-2",
                                    ),
                                    player_data_table(prefix="ss", page_size=50),
                                ]
                            ),
                        ],
                        className="mb-3 rs-section-card",
                    ),
                ],
                id="ss-results",
                hidden=True,
            ),
            workflow_gate(
                "ss-need-data",
                "Load a saved staff export",
                "Choose club staff or a hiring pool above. The shortlist opens after that.",
                hidden=False,
            ),
        ],
        id="ss-browse-panel",
        className="ss-browse-panel",
    )


def layout(**_kwargs):
    return dbc.Container(
        [
            dcc.Store(id="ss-role", data=_DEFAULT_ROLE),
            dcc.Store(id="ss-rows", data=[]),
            html.Div(
                [
                    html.Div(
                        [
                            html.Span("Staff", className="ss-kicker"),
                            *help_icon(PAGE_TIP, "ss-page-help"),
                        ],
                        className="ss-kicker-row",
                    ),
                    html.H1("Staff scores", className="ss-title"),
                    html.P(
                        "Weighted averages by role from the FM24 Pre-Game Editor attribute table.",
                        className="ss-sub",
                    ),
                    dmc.SegmentedControl(
                        id="ss-page-mode",
                        value=_DEFAULT_PAGE_MODE,
                        data=[
                            {"value": "browse", "label": "Browse"},
                            {"value": "manual", "label": "Manual"},
                        ],
                        className="ss-page-mode mb-3",
                    ),
                ],
                className="ss-hero",
            ),
            _browse_panel(),
            _manual_panel(),
        ],
        fluid=True,
        className="py-3 ss-page",
    )


register_library_select_callbacks(
    "ss",
    parse_fn=parse_staff_export,
    library_page="staff_scores",
    library_only=True,
    secondary="scouting",
    catch_exceptions=True,
)


def _fmt_score(score: float | None) -> str:
    if score is None:
        return "—"
    return f"{score:.2f}"


def _coverage_label(coverage: float, used: int, total: int) -> str:
    pct = int(round(coverage * 100))
    return f"{pct}% weight filled ({used}/{total})"


def _focus_block(result: dict) -> html.Div:
    score = result.get("score")
    return html.Div(
        [
            html.Div(result.get("label") or result.get("role_id"), className="ss-focus-role"),
            html.Div(_fmt_score(score), className="ss-focus-value"),
            html.Div(
                _coverage_label(
                    float(result.get("coverage") or 0),
                    int(result.get("used_weight") or 0),
                    int(result.get("total_weight") or 0),
                ),
                className="ss-focus-meta",
            ),
            html.Div(
                "score = Σ (attribute × weight) / Σ weights used",
                className="ss-formula",
            ),
        ]
    )


def _fmt_contrib_value(value, mode: str) -> str:
    if value is None:
        return "—"
    if mode == "thresholds":
        band = next(
            (b for b in ss.STAFF_BANDS if b["id"] == ss.band_for_value(value)),
            None,
        )
        if band:
            return str(band["label"])
    if float(value) == int(value):
        return f"{int(value)}"
    return f"{value:g}"


def _breakdown(result: dict, mode: str = _DEFAULT_MODE) -> html.Div:
    rows = []
    for item in result.get("contributions") or []:
        filled = bool(item.get("filled"))
        value = item.get("value")
        product = item.get("product")
        rows.append(
            html.Div(
                [
                    html.Span(item.get("label") or item.get("id"), className="ss-bd-name"),
                    html.Span(f"×{item.get('weight')}", className="ss-bd-w"),
                    html.Span(_fmt_contrib_value(value, mode), className="ss-bd-v"),
                    html.Span(
                        "—" if product is None else f"{product:g}",
                        className="ss-bd-p",
                    ),
                ],
                className="ss-bd-row" + ("" if filled else " missing"),
            )
        )
    if not rows:
        return html.Div("No weighted attributes for this role.", className="ss-empty")
    return html.Div(
        [
            html.Div(
                [
                    html.Span("Attribute", className="ss-bd-name head"),
                    html.Span("W", className="ss-bd-w head"),
                    html.Span("Val", className="ss-bd-v head"),
                    html.Span("Prod", className="ss-bd-p head"),
                ],
                className="ss-bd-row head",
            ),
            *rows,
        ]
    )


def _weight_badges(role_id: str) -> list:
    weights = ss.role_weights(role_id)
    outs = []
    for attr in _ATTRS:
        attr_id = str(attr["id"])
        w = weights.get(attr_id)
        outs.append(f"×{w}" if w else "")
    return outs


def _wrap_classes(role_id: str, mode: str = _DEFAULT_MODE) -> list:
    weights = ss.role_weights(role_id)
    mode_cls = " is-thresholds" if mode == "thresholds" else " is-numbers"
    outs = []
    for attr in _ATTRS:
        attr_id = str(attr["id"])
        cls = "ss-attr-row" + mode_cls
        if attr_id in weights:
            cls += " is-weighted"
            if weights[attr_id] >= 4:
                cls += " is-key"
            elif weights[attr_id] >= 3:
                cls += " is-strong"
        else:
            cls += " is-unused"
        outs.append(cls)
    return outs


def _fmt_wage(value) -> str:
    if value is None or value == "":
        return "—"
    if isinstance(value, str) and value.strip():
        return value.strip()
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "—"
    if abs(num) >= 1_000_000:
        return f"${num / 1_000_000:.2f}M p/a"
    if abs(num) >= 1_000:
        return f"${num / 1_000:.0f}K p/a"
    return f"${num:.0f} p/a"


@callback(
    Output("ss-browse-panel", "hidden"),
    Output("ss-manual-panel", "hidden"),
    Input("ss-page-mode", "value"),
)
def sync_page_mode(mode):
    mode = mode if mode in ("browse", "manual") else _DEFAULT_PAGE_MODE
    return mode != "browse", mode != "manual"


@callback(
    Output("ss-results", "hidden"),
    Output("ss-need-data", "hidden"),
    Output("ss-roles-card", "className"),
    Output("ss-upload-card", "className"),
    Output("ss-need-data-title", "children"),
    Output("ss-need-data-copy", "children"),
    Output("ss-need-data-link", "hidden"),
    Output("ss-roles-wrap", "hidden"),
    Input("ss-parsed", "data"),
    Input("ss-parsed-scouting", "data"),
    Input("ss-browse-role", "value"),
)
def reveal_browse(parsed, scout_parsed, role_id):
    has_data = bool(parsed_players(parsed) or parsed_players(scout_parsed))
    role_ok = bool(role_id)
    show = has_data and role_ok
    upload_cls = "mb-3 rs-section-card"
    roles_cls = "mb-3 rs-section-card"
    if not has_data:
        upload_cls += " rs-next-step"
        title = "Load a saved staff export"
        copy = "Choose club staff or a hiring pool above. The shortlist opens after that."
        link_hidden = False
    elif not role_ok:
        roles_cls += " rs-next-step"
        title = "Choose a staff role"
        copy = "Pick a role above. The shortlist opens next."
        link_hidden = True
    else:
        title = "Load a saved staff export"
        copy = "Choose club staff or a hiring pool above. The shortlist opens after that."
        link_hidden = True
    return (not show), show, roles_cls, upload_cls, title, copy, link_hidden, not has_data


@callback(
    Output("ss-rows", "data"),
    Output("ss-source-legend", "children"),
    Input("ss-parsed", "data"),
    Input("ss-parsed-scouting", "data"),
    Input("ss-browse-role", "value"),
)
def rescore_browse(parsed, scout_parsed, role_id):
    role_id = role_id or _DEFAULT_ROLE
    squad = parsed_players(parsed)
    scout = parsed_players(scout_parsed)
    merged = merge_squad_and_scouting(
        squad,
        scout,
        key_fn=staff_row_key,
        squad_file_id=str((parsed or {}).get("file_id") or "") if isinstance(parsed, dict) else "",
        scouting_file_id=(
            str((scout_parsed or {}).get("file_id") or "")
            if isinstance(scout_parsed, dict)
            else ""
        ),
    )
    dual = bool(squad) and bool(scout)
    legend = export_source_legend(active=dual)
    if not merged:
        return [], legend
    scored = score_staff_for_role(merged, role_id)
    # Drop heavy contribution payloads from the store.
    slim = []
    for row in scored:
        slim.append(
            {
                "id": staff_row_key(row),
                "name": row.get("name"),
                "unique_id": row.get("unique_id"),
                "age": row.get("age"),
                "club": row.get("club"),
                "nation": row.get("nation"),
                "job": row.get("job"),
                "wage": row.get("wage"),
                "wage_display": row.get("wage_display"),
                "ability": row.get("ability"),
                "score": row.get("score"),
                "coverage": row.get("coverage"),
                "_export_source": row.get("_export_source"),
            }
        )
    return slim, legend


def _filter_staff_rows(rows, *, search, age_min, age_max, job_filter, min_score):
    needle = str(search or "").strip().casefold()
    job_needle = str(job_filter or "").strip().casefold()
    filtered = []
    for row in rows or []:
        if needle:
            hay = " ".join(
                str(row.get(k) or "")
                for k in ("name", "club", "job", "nation")
            ).casefold()
            if needle not in hay:
                continue
        age = row.get("age")
        if age_min is not None and (age is None or int(age) < int(age_min)):
            continue
        if age_max is not None and (age is None or int(age) > int(age_max)):
            continue
        if job_needle and job_needle not in str(row.get("job") or "").casefold():
            continue
        score = row.get("score")
        if min_score is not None and (score is None or float(score) < float(min_score)):
            continue
        filtered.append(row)
    return filtered


def _staff_table_rows(filtered, *, dual: bool) -> list[dict]:
    table_rows = []
    for row in filtered:
        score = row.get("score")
        cov = float(row.get("coverage") or 0)
        table_rows.append(
            {
                "id": row.get("id"),
                "Name": name_with_source_html(
                    row.get("name"),
                    row.get("_export_source"),
                    highlight=dual,
                ),
                "Club": row.get("club") or "—",
                "Age": "" if row.get("age") is None else str(row.get("age")),
                "Job": row.get("job") or "—",
                "Nation": row.get("nation") or "",
                "Wage": row.get("wage_display") or _fmt_wage(row.get("wage")),
                "Score": _fmt_score(None if score is None else float(score)),
                "Coverage": f"{int(round(cov * 100))}%",
                "_score_sort": -1e9 if score is None else float(score),
            }
        )
    return table_rows


@callback(
    Output("ss-table", "data"),
    Output("ss-table", "columns"),
    Output("ss-table", "sort_by"),
    Output("ss-table-caption", "children"),
    Input("ss-rows", "data"),
    Input("ss-search", "value"),
    Input("ss-age-min", "value"),
    Input("ss-age-max", "value"),
    Input("ss-job-filter", "value"),
    Input("ss-min-score", "value"),
    Input("ss-browse-role", "value"),
    Input("ss-table", "sort_by"),
)
def render_shortlist(
    rows,
    search,
    age_min,
    age_max,
    job_filter,
    min_score,
    role_id,
    sort_by,
):
    role_id = role_id or _DEFAULT_ROLE
    role_label = next((r["label"] for r in _ROLES if r["id"] == role_id), role_id)
    dual = any(
        str(r.get("_export_source") or "") == "scouting" for r in (rows or [])
    ) and any(str(r.get("_export_source") or "") == "squad" for r in (rows or []))

    filtered = _filter_staff_rows(
        rows,
        search=search,
        age_min=age_min,
        age_max=age_max,
        job_filter=job_filter,
        min_score=min_score,
    )
    table_rows = _staff_table_rows(filtered, dual=dual)

    triggered = ctx.triggered_id
    if triggered == "ss-table" and sort_by:
        col = sort_by[0].get("column_id")
        direction = sort_by[0].get("direction") or "asc"
        reverse = direction == "desc"

        def _sort_key(row):
            if col == "Score":
                return row.get("_score_sort", -1e9)
            if col == "Age":
                try:
                    return int(row.get("Age") or -1)
                except ValueError:
                    return -1
            return str(row.get(col) or "").casefold()

        table_rows.sort(key=_sort_key, reverse=reverse)
        next_sort = sort_by
    else:
        table_rows.sort(key=lambda r: r.get("_score_sort", -1e9), reverse=True)
        next_sort = [{"column_id": "Score", "direction": "desc"}]

    columns = [
        {"name": "Name", "id": "Name", "presentation": "markdown"},
        {"name": "Club", "id": "Club"},
        {"name": "Age", "id": "Age"},
        {"name": "Job", "id": "Job"},
        {"name": "Nation", "id": "Nation"},
        {"name": "Wage", "id": "Wage"},
        {"name": role_label, "id": "Score"},
        {"name": "Coverage", "id": "Coverage"},
    ]
    caption = f"{len(table_rows):,} staff · {role_label}"
    return table_rows, columns, next_sort, caption


# --- Manual calculator callbacks (unchanged behavior) ---


@callback(
    Output("ss-band-legend", "hidden"),
    Output("ss-attr-grid", "className"),
    Output({"type": "ss-attr", "attr": ALL}, "value", allow_duplicate=True),
    Output({"type": "ss-attr-band", "attr": ALL}, "value", allow_duplicate=True),
    Input("ss-mode", "value"),
    State({"type": "ss-attr", "attr": ALL}, "value"),
    State({"type": "ss-attr-band", "attr": ALL}, "value"),
    prevent_initial_call=True,
)
def sync_mode(mode, num_values, band_values):
    mode = mode if mode in ("numbers", "thresholds") else _DEFAULT_MODE
    n_num = len(num_values or [])
    n_band = len(band_values or [])
    if mode == "thresholds":
        return (
            False,
            "ss-attr-grid is-thresholds",
            [no_update] * n_num,
            [ss.band_for_value(v) for v in (num_values or [])],
        )
    nums = [ss.band_score(v) for v in (band_values or [])]
    nums = [int(v) if float(v) == int(v) else v for v in nums]
    return (
        True,
        "ss-attr-grid is-numbers",
        nums,
        [no_update] * n_band,
    )


@callback(
    Output("ss-role", "data"),
    Output("ss-role-select", "value"),
    Input({"type": "ss-role-pick", "role": ALL}, "n_clicks"),
    Input("ss-role-select", "value"),
    State("ss-role", "data"),
    prevent_initial_call=True,
)
def sync_role(n_clicks, select_value, current):
    trigger = ctx.triggered_id
    current = current or _DEFAULT_ROLE
    if isinstance(trigger, dict) and trigger.get("type") == "ss-role-pick":
        fired = ctx.triggered[0].get("value") if ctx.triggered else None
        if not fired:
            return no_update, no_update
        role_id = str(trigger.get("role") or "")
        if not role_id or role_id == current:
            return no_update, no_update
        return role_id, role_id
    if trigger == "ss-role-select" and select_value and select_value != current:
        return select_value, no_update
    return no_update, no_update


@callback(
    Output({"type": "ss-attr", "attr": ALL}, "value"),
    Output({"type": "ss-attr-band", "attr": ALL}, "value"),
    Input("ss-clear", "n_clicks"),
    State({"type": "ss-attr", "attr": ALL}, "id"),
    State({"type": "ss-attr-band", "attr": ALL}, "id"),
    prevent_initial_call=True,
)
def clear_attrs(n_clicks, num_ids, band_ids):
    if not n_clicks:
        return no_update, no_update
    return (
        [1] * len(num_ids or []),
        [ss.DEFAULT_BAND_ID] * len(band_ids or []),
    )


@callback(
    Output("ss-focus-score", "children"),
    Output("ss-breakdown", "children"),
    Output({"type": "ss-role-score", "role": ALL}, "children"),
    Output({"type": "ss-role-cov", "role": ALL}, "children"),
    Output({"type": "ss-role-pick", "role": ALL}, "className"),
    Output({"type": "ss-weight-badge", "attr": ALL}, "children"),
    Output({"type": "ss-attr-wrap", "attr": ALL}, "className"),
    Input({"type": "ss-attr", "attr": ALL}, "value"),
    Input({"type": "ss-attr-band", "attr": ALL}, "value"),
    Input("ss-role", "data"),
    Input("ss-mode", "value"),
    State({"type": "ss-attr", "attr": ALL}, "id"),
    State({"type": "ss-attr-band", "attr": ALL}, "id"),
)
def recompute(num_values, band_values, role_id, mode, num_ids, band_ids):
    role_id = role_id or _DEFAULT_ROLE
    mode = mode if mode in ("numbers", "thresholds") else _DEFAULT_MODE
    if mode == "thresholds":
        attr_ids = [str(item.get("attr") or "") for item in (band_ids or [])]
        attrs = {
            attr_id: ss.band_score(value)
            for attr_id, value in zip(attr_ids, band_values or [])
        }
    else:
        attr_ids = [str(item.get("attr") or "") for item in (num_ids or [])]
        attrs = ss.attrs_from_lists(attr_ids, num_values or [])
    rows = ss.score_all_roles(attrs)
    by_id = {row["role_id"]: row for row in rows}
    focus = by_id.get(role_id) or ss.score_role(role_id, attrs)
    if "label" not in focus:
        focus["label"] = next(
            (r["label"] for r in _ROLES if r["id"] == role_id),
            role_id,
        )
    scores = []
    coverages = []
    classes = []
    for _category, roles in _roles_by_category():
        for role in roles:
            rid = str(role["id"])
            row = by_id.get(rid) or {}
            cov = float(row.get("coverage") or 0)
            scores.append(_fmt_score(row.get("score")))
            coverages.append(f"{int(round(cov * 100))}%")
            classes.append("ss-role-item" + (" active" if rid == role_id else ""))
    return (
        _focus_block(focus),
        _breakdown(focus, mode),
        scores,
        coverages,
        classes,
        _weight_badges(role_id),
        _wrap_classes(role_id, mode),
    )
