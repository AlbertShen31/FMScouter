"""Managed squad, youth teams, and results that filter opponent players."""
from __future__ import annotations

from pathlib import Path

from dash import (
    Input,
    Output,
    State,
    callback,
    clientside_callback,
    ctx,
    dash_table,
    dcc,
    html,
    no_update,
    register_page,
)
import dash_bootstrap_components as dbc
import dash_mantine_components as dmc

from components.player_table import style_cell, style_header, table_css
import services.fmsave_export as fms
import services.schedule_roster as roster

register_page(__name__, path="/schedule", name="Schedule")

_SESSION = {
    "removed": [],
    "squad_pick": None,
    "opp_pick": None,
    "squad_note": "",
    "opp_note": "",
}
_DRAW_KINDS = {
    "sched-squad-first": ("squad", "first"),
    "sched-squad-all": ("squad", "all"),
    "sched-opp-first": ("opp", "first"),
    "sched-opp-all": ("opp", "all"),
}
_EMPTY_POOL = {
    "first": "No first-team players left.",
    "all": "No players left.",
}

_COLUMNS_SQUAD = [
    {"name": "Name", "id": "name"},
    {"name": "ID", "id": "id"},
    {"name": "Team", "id": "team"},
]
_COLUMNS_RESULTS = [
    {"name": "Date", "id": "date"},
    {"name": "Opponent", "id": "opponent"},
    {"name": "Comp", "id": "competition"},
    {"name": "Score", "id": "score"},
    {"name": "R", "id": "result"},
]
_COLUMNS_OPPONENTS = [
    {"name": "Club", "id": "club"},
    {"name": "Name", "id": "name"},
    {"name": "ID", "id": "id"},
    {"name": "Team", "id": "team"},
]

_COLUMN_WIDTHS = {
    "club": "160px",
    "name": "170px",
    "id": "110px",
    "team": "140px",
    "date": "140px",
    "opponent": "200px",
    "competition": "180px",
    "score": "72px",
    "result": "72px",
}
_COLUMN_WIDTHS_RESULTS = {
    "date": "108px",
    "opponent": "140px",
    "competition": "110px",
    "score": "56px",
    "result": "40px",
}


def _table(
    table_id: str,
    columns: list[dict],
    *,
    selectable: str | bool = False,
    page_size: int = 25,
    widths: dict[str, str] | None = None,
    fill: bool = True,
) -> dash_table.DataTable:
    width_map = widths or _COLUMN_WIDTHS
    conditional = []
    for column in columns:
        width = width_map[column["id"]]
        conditional.append(
            {
                "if": {"column_id": column["id"]},
                "textAlign": "left",
                "width": width,
                "minWidth": width,
                "maxWidth": width,
            }
        )
    return dash_table.DataTable(
        id=table_id,
        columns=columns,
        data=[],
        page_size=page_size,
        page_action="native",
        sort_action="native",
        sort_mode="multi",
        filter_action="native",
        row_selectable=_row_selectable(selectable),
        selected_rows=[],
        selected_row_ids=[],
        fill_width=fill,
        style_table={
            "overflowX": "auto",
            "borderRadius": "12px",
            "width": "100%",
            "minWidth": "0",
        },
        css=table_css(),
        style_cell=style_cell(text_align="left"),
        style_cell_conditional=conditional,
        style_header=style_header(),
        style_header_conditional=conditional,
    )


def _row_selectable(selectable: str | bool) -> str | bool:
    if selectable is True:
        return "multi"
    if selectable in ("single", "multi"):
        return selectable
    return False


def _draw_buttons(prefix: str) -> html.Div:
    return html.Div(
        [
            dmc.Button(
                "Random first team",
                id=f"{prefix}-first",
                size="sm",
                variant="light",
                n_clicks=0,
                disabled=prefix == "sched-opp",
            ),
            dmc.Button(
                "All players",
                id=f"{prefix}-all",
                size="sm",
                variant="light",
                n_clicks=0,
                disabled=prefix == "sched-opp",
            ),
        ],
        className="d-flex flex-wrap gap-2 mb-2",
    )


def _pick_row(prefix: str) -> html.Div:
    return html.Div(
        [
            html.Div(id=f"{prefix}-pick", className="text-muted sched-pick-text"),
            dmc.Button(
                "Remove from list",
                id=f"{prefix}-remove",
                size="sm",
                variant="light",
                color="red",
                n_clicks=0,
                disabled=True,
            ),
        ],
        className="d-flex align-items-center gap-2 mb-3 sched-pick-row",
    )


def _roster_panel(side: str, caption_default: str, columns: list[dict]) -> html.Div:
    return html.Div(
        [
            html.Div(
                id=f"sched-{side}-caption",
                children=caption_default,
                className="sched-panel-caption",
            ),
            html.Div(
                [
                    _draw_buttons(f"sched-{side}"),
                    _pick_row(f"sched-{side}"),
                    _table(f"sched-{side}-table", columns, page_size=20),
                ],
                className="sched-panel-body",
            ),
        ],
        className=f"sched-panel sched-panel-{side}",
    )


def layout(**_kwargs):
    return dbc.Container(
        [
            # Page-local sentinel so store-driven callbacks cannot fire off /schedule.
            dcc.Store(id="sched-page", data=True),
            html.Div(
                [
                    html.H4("Schedule", className="mb-0"),
                    html.Div(
                        [
                            dmc.TextInput(
                                id="sched-file-name",
                                placeholder="No save selected",
                                size="sm",
                                className="sched-file-name",
                                readOnly=True,
                            ),
                            dmc.Button(
                                "Load",
                                id="sched-load",
                                size="sm",
                                variant="light",
                                n_clicks=0,
                            ),
                            dmc.Button(
                                "Show all clubs",
                                id="sched-clear",
                                size="sm",
                                variant="subtle",
                                n_clicks=0,
                            ),
                            dmc.Button(
                                "Reload",
                                id="sched-reload",
                                size="sm",
                                variant="light",
                                n_clicks=0,
                            ),
                        ],
                        className="d-flex flex-wrap align-items-center gap-2",
                    ),
                ],
                className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2",
            ),
            html.P(
                "Pick a result, then compare your squad and that opponent side by side. "
                "Squad lists include youth teams; results are first-team matches only "
                "(friendlies left out).",
                className="text-muted mb-3",
            ),
            dcc.Loading(
                html.Div(
                    [
                        html.Div(id="sched-meta"),
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.Div(
                                            id="sched-results-caption",
                                            children="Results",
                                            className="sched-panel-caption",
                                        ),
                                        html.Div(
                                            _table(
                                                "sched-results-table",
                                                _COLUMNS_RESULTS,
                                                selectable="single",
                                                page_size=15,
                                                widths=_COLUMN_WIDTHS_RESULTS,
                                            ),
                                            className="sched-panel-body",
                                        ),
                                    ],
                                    className="sched-panel sched-results-panel",
                                ),
                                html.Div(
                                    [
                                        html.Div(
                                            [
                                                html.Span("1–11", className="text-muted"),
                                                dmc.Button(
                                                    "Roll",
                                                    id="sched-roll",
                                                    size="sm",
                                                    variant="light",
                                                    n_clicks=0,
                                                ),
                                                html.Span(
                                                    html.Span(
                                                        "—",
                                                        id="sched-roll-value",
                                                        className="fw-semibold sched-roll-value",
                                                    ),
                                                    className="sched-roll-window",
                                                    **{"aria-live": "polite"},
                                                ),
                                                html.Span(
                                                    "Select a result, then draw from either side.",
                                                    className="text-muted sched-compare-hint",
                                                ),
                                            ],
                                            className="sched-compare-toolbar",
                                        ),
                                        html.Div(
                                            [
                                                _roster_panel(
                                                    "squad", "Squad", _COLUMNS_SQUAD
                                                ),
                                                _roster_panel(
                                                    "opp",
                                                    "Schedule clubs",
                                                    _COLUMNS_OPPONENTS,
                                                ),
                                            ],
                                            className="sched-compare",
                                        ),
                                    ],
                                    className="sched-compare-pane",
                                ),
                            ],
                            className="sched-workspace",
                        ),
                    ]
                ),
                id="sched-loading",
                parent_className="sched-loading",
                type="default",
                color="var(--app-accent)",
            ),
        ],
        fluid=True,
        className="py-3 sched-page",
    )


def _meta(result: dict) -> html.Div:
    if not result.get("ok"):
        return html.Div(
            result.get("error") or "Could not read the save.",
            className="text-danger mb-3",
        )
    when = result.get("game_date") or "unknown date"
    game = result.get("game") or ""
    competitions = ", ".join(result.get("competitions") or []) or "No competitive fixtures"
    bits = " · ".join(
        part
        for part in (
            result.get("save_name"),
            game,
            when,
            f"{len(result.get('schedule') or []) + len(result.get('upcoming') or [])} results",
        )
        if part
    )
    return html.Div(
        [
            html.P(bits, className="text-muted mb-1"),
            html.P(competitions, className="text-muted mb-2"),
        ],
        className="sched-meta",
    )


def _table_player(row: dict, *, club: bool) -> dict:
    shown = {
        "name": row.get("name") or "",
        "id": row.get("id") or "",
        "team": row.get("team") or "",
    }
    if club:
        shown["club"] = row.get("club") or ""
    return shown


def _pick_text(pick: dict | None, note: str) -> str:
    if pick:
        parts = [pick.get("club") or "", pick.get("name") or "", pick.get("id") or "", pick.get("team") or ""]
        return " · ".join(part for part in parts if part)
    return note or "No player selected."


def _public_pick(row: dict) -> dict:
    return {
        "key": str(row.get("key") or ""),
        "club": row.get("club") or "",
        "name": row.get("name") or "",
        "id": row.get("id") or "",
        "team": row.get("team") or "",
    }


def _schedule_outputs(result: dict, *, path: str | None, active: dict, bump_rev: bool):
    save_path = result.get("save_path") or path
    if bump_rev:
        stored = {"path": save_path, "rev": int(active.get("rev") or 0) + 1}
    else:
        stored = no_update
    shown = result.get("save_name") or (Path(str(path)).name if path else "")
    if not result.get("ok"):
        return _meta(result), "Results", [], None, stored, shown
    schedule = roster.result_table_rows(result.get("schedule") or [], result.get("upcoming") or [])
    return (
        _meta(result),
        f"Results · {len(schedule)}",
        schedule,
        {
            "managed": result.get("managed_club_name") or "Managed club",
            "schedule": schedule,
            "squad": result.get("squad") or [],
            "opponents": result.get("opponents") or [],
        },
        stored,
        shown,
    )


@callback(
    Output("sched-meta", "children"),
    Output("sched-results-caption", "children"),
    Output("sched-results-table", "data"),
    Output("sched-payload", "data"),
    Output("sched-active-save", "data"),
    Output("sched-file-name", "value"),
    Input("sched-reload", "n_clicks"),
    Input("sched-load", "n_clicks"),
    State("sched-active-save", "data"),
)
def restore_schedule(_reload, _load, active):
    """Fill the page on enter/remount. Load/Reload clicks are handled below."""
    triggered = ctx.triggered_id
    if triggered == "sched-load" and _load:
        return (no_update,) * 6
    if triggered == "sched-reload" and _reload:
        return (no_update,) * 6
    active = active if isinstance(active, dict) else {}
    path = active.get("path")
    if path:
        result = roster.load_schedule_roster(path, refresh=False)
        return _schedule_outputs(result, path=path, active=active, bump_rev=False)
    result = roster.load_schedule_roster(None, refresh=False)
    return _schedule_outputs(
        result,
        path=result.get("save_path"),
        active=active,
        bump_rev=True,
    )


@callback(
    Output("sched-meta", "children", allow_duplicate=True),
    Output("sched-results-caption", "children", allow_duplicate=True),
    Output("sched-results-table", "data", allow_duplicate=True),
    Output("sched-payload", "data", allow_duplicate=True),
    Output("sched-active-save", "data", allow_duplicate=True),
    Output("sched-file-name", "value", allow_duplicate=True),
    Output("sched-session", "data", allow_duplicate=True),
    Output("sched-result-selection", "data", allow_duplicate=True),
    Input("sched-reload", "n_clicks"),
    Input("sched-load", "n_clicks"),
    State("sched-active-save", "data"),
    prevent_initial_call=True,
)
def load_schedule(_reload, _load, active):
    """Load/Reload only — page-local inputs, so this never runs off /schedule."""
    active = active if isinstance(active, dict) else {}
    triggered = ctx.triggered_id
    clicking_load = triggered == "sched-load" and bool(_load)
    refreshing = triggered == "sched-reload" and bool(_reload)
    if not clicking_load and not refreshing:
        return (no_update,) * 8
    prev_path = active.get("path")
    if clicking_load:
        seed = prev_path or fms.default_save_path()
        picked = fms.pick_fm_save_files(seed, multiple=False)
        if not picked:
            return (no_update,) * 8
        path = picked[0]
    else:
        path = prev_path
    result = roster.load_schedule_roster(path, refresh=True)
    ui = _schedule_outputs(result, path=path, active=active, bump_rev=True)
    new_path = result.get("save_path") or path
    if new_path != prev_path:
        return (*ui, dict(_SESSION), [])
    return (*ui, no_update, no_update)


@callback(
    Output("sched-squad-caption", "children"),
    Output("sched-squad-table", "data"),
    Input("sched-page", "data"),
    Input("sched-payload", "data"),
    Input("sched-session", "data"),
)
def render_squad(_page, payload, session):
    removed = (session or {}).get("removed") or []
    if not payload:
        return "Squad", []
    rows = roster.without_removed(payload.get("squad") or [], removed)
    managed = payload.get("managed") or "Managed club"
    return (
        f"{managed} · {len(rows)} players",
        [_table_player(row, club=False) for row in rows],
    )


@callback(
    Output("sched-result-selection", "data"),
    Input("sched-results-table", "selected_row_ids"),
    prevent_initial_call=True,
)
def persist_result_selection(selected_ids):
    return list(selected_ids or [])


@callback(
    Output("sched-results-table", "selected_row_ids"),
    Output("sched-results-table", "selected_rows"),
    Output("sched-result-selection", "data", allow_duplicate=True),
    Input("sched-clear", "n_clicks"),
    prevent_initial_call=True,
)
def clear_result_selection(_clear_clicks):
    return [], [], []


@callback(
    Output("sched-results-table", "selected_row_ids", allow_duplicate=True),
    Output("sched-results-table", "selected_rows", allow_duplicate=True),
    Input("sched-results-table", "data"),
    State("sched-result-selection", "data"),
    prevent_initial_call="initial_duplicate",
)
def restore_result_selection(data, selection):
    ids = [row_id for row_id in (selection or []) if row_id is not None]
    if not data or not ids:
        return [], []
    wanted = set(ids)
    rows = [
        index
        for index, row in enumerate(data)
        if row.get("id") in wanted
    ]
    if not rows:
        return [], []
    # Single-select table: keep the first persisted match.
    chosen = data[rows[0]].get("id")
    return [chosen], [rows[0]]


@callback(
    Output("sched-opp-table", "data"),
    Output("sched-opp-table", "columns"),
    Output("sched-opp-caption", "children"),
    Input("sched-page", "data"),
    Input("sched-payload", "data"),
    Input("sched-results-table", "selected_row_ids"),
    Input("sched-session", "data"),
)
def filter_opponents(_page, payload, selected_ids, session):
    show_club = not selected_ids
    columns = _COLUMNS_OPPONENTS if show_club else _COLUMNS_SQUAD
    if not payload:
        return [], columns, "Schedule clubs"
    removed = (session or {}).get("removed") or []
    opponents = roster.without_removed(payload.get("opponents") or [], removed)
    rows, caption = roster.visible_opponents(
        opponents,
        payload.get("schedule") or [],
        selected_ids or None,
    )
    return (
        [_table_player(row, club=show_club) for row in rows],
        columns,
        caption,
    )


@callback(
    Output("sched-opp-first", "disabled"),
    Output("sched-opp-all", "disabled"),
    Input("sched-results-table", "selected_row_ids"),
)
def gate_opponent_draw(selected_ids):
    locked = not selected_ids
    return locked, locked


@callback(
    Output("sched-session", "data"),
    Input("sched-squad-first", "n_clicks"),
    Input("sched-squad-all", "n_clicks"),
    Input("sched-opp-first", "n_clicks"),
    Input("sched-opp-all", "n_clicks"),
    Input("sched-squad-remove", "n_clicks"),
    Input("sched-opp-remove", "n_clicks"),
    State("sched-session", "data"),
    State("sched-payload", "data"),
    State("sched-results-table", "selected_row_ids"),
    prevent_initial_call=True,
)
def update_draw(
    _squad_first,
    _squad_youth,
    _opp_first,
    _opp_youth,
    _squad_remove,
    _opp_remove,
    session,
    payload,
    selected_ids,
):
    state = dict(_SESSION)
    if session:
        state.update(session)
        state["removed"] = list(session.get("removed") or [])
    triggered = ctx.triggered_id
    if triggered in ("sched-squad-remove", "sched-opp-remove"):
        side = "squad" if triggered == "sched-squad-remove" else "opp"
        pick = state.get(f"{side}_pick") or {}
        key = str(pick.get("key") or "")
        if key and key not in state["removed"]:
            state["removed"] = [*state["removed"], key]
        state[f"{side}_pick"] = None
        state[f"{side}_note"] = ""
        return state

    kind_info = _DRAW_KINDS.get(triggered or "")
    if kind_info is None or not payload:
        return state
    side, kind = kind_info
    if side == "opp" and not selected_ids:
        state["opp_pick"] = None
        state["opp_note"] = "Select a team on the schedule first."
        return state
    if side == "squad":
        pool_rows = roster.without_removed(payload.get("squad") or [], state["removed"])
    else:
        opponents = roster.without_removed(payload.get("opponents") or [], state["removed"])
        pool_rows, _caption = roster.visible_opponents(
            opponents,
            payload.get("schedule") or [],
            selected_ids,
        )
    picked = roster.draw_from_pool(pool_rows, kind)
    if picked is None:
        state[f"{side}_pick"] = None
        state[f"{side}_note"] = _EMPTY_POOL[kind]
        return state
    state[f"{side}_pick"] = _public_pick(picked)
    state[f"{side}_note"] = ""
    return state


clientside_callback(
    """
    function(n) {
        if (!n) return window.dash_clientside.no_update;
        const el = document.getElementById("sched-roll-value");
        if (!el) return window.dash_clientside.no_update;
        const finalVal = 1 + Math.floor(Math.random() * 11);
        if (el._schedRollTimer) {
            clearTimeout(el._schedRollTimer);
            el._schedRollTimer = null;
        }
        const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        const land = () => {
            el.textContent = String(finalVal);
            el.classList.remove("sched-roll-spinning");
            el.classList.remove("sched-roll-landed");
            void el.offsetWidth;
            el.classList.add("sched-roll-landed");
            el._schedRollTimer = null;
        };
        if (reduce) {
            land();
            return window.dash_clientside.no_update;
        }
        el.classList.remove("sched-roll-landed");
        el.classList.add("sched-roll-spinning");
        const durationMs = 2000;
        const steps = 16;
        const weightSum = (steps * (steps - 1)) / 2;
        let i = 0;
        const tick = () => {
            i += 1;
            if (i >= steps) {
                land();
                return;
            }
            let next = 1 + Math.floor(Math.random() * 11);
            if (String(next) === el.textContent) next = (next % 11) + 1;
            el.textContent = String(next);
            el._schedRollTimer = setTimeout(tick, Math.round((durationMs * i) / weightSum));
        };
        el._schedRollTimer = setTimeout(tick, Math.round(durationMs / weightSum));
        return window.dash_clientside.no_update;
    }
    """,
    Output("sched-roll-value", "children"),
    Input("sched-roll", "n_clicks"),
    prevent_initial_call=True,
)


@callback(
    Output("sched-squad-pick", "children"),
    Output("sched-squad-remove", "disabled"),
    Output("sched-opp-pick", "children"),
    Output("sched-opp-remove", "disabled"),
    Input("sched-page", "data"),
    Input("sched-session", "data"),
)
def render_picks(_page, session):
    state = session or _SESSION
    squad_pick = state.get("squad_pick")
    opp_pick = state.get("opp_pick")
    return (
        _pick_text(squad_pick, state.get("squad_note") or ""),
        not squad_pick,
        _pick_text(opp_pick, state.get("opp_note") or ""),
        not opp_pick,
    )
