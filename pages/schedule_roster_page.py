"""Managed squad, youth teams, and results that filter opponent players."""
from __future__ import annotations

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
    "sched-squad-xi": ("squad", "xi"),
    "sched-squad-first": ("squad", "first"),
    "sched-squad-all": ("squad", "all"),
    "sched-opp-xi": ("opp", "xi"),
    "sched-opp-first": ("opp", "first"),
    "sched-opp-all": ("opp", "all"),
}
_EMPTY_POOL = {
    "xi": "No starting XI players left.",
    "first": "No first-team players left.",
    "all": "No players left.",
}

_COLUMNS_SQUAD = [
    {"name": "Name", "id": "name"},
    {"name": "ID", "id": "id"},
    {"name": "Team", "id": "team"},
    {"name": "Lineup", "id": "lineup"},
]
_COLUMNS_RESULTS = [
    {"name": "Date", "id": "date"},
    {"name": "Team", "id": "team"},
    {"name": "Opponent", "id": "opponent"},
    {"name": "Competition", "id": "competition"},
    {"name": "Score", "id": "score"},
    {"name": "Result", "id": "result"},
]
_COLUMNS_OPPONENTS = [
    {"name": "Club", "id": "club"},
    {"name": "Name", "id": "name"},
    {"name": "ID", "id": "id"},
    {"name": "Team", "id": "team"},
    {"name": "Lineup", "id": "lineup"},
]

_COLUMN_WIDTHS = {
    "club": "240px",
    "name": "220px",
    "id": "130px",
    "team": "200px",
    "lineup": "120px",
    "date": "160px",
    "opponent": "240px",
    "competition": "200px",
    "score": "80px",
    "result": "80px",
}


def _table(
    table_id: str,
    columns: list[dict],
    *,
    selectable: str | bool = False,
    page_size: int = 25,
) -> dash_table.DataTable:
    conditional = []
    for column in columns:
        width = _COLUMN_WIDTHS[column["id"]]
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
        fill_width=False,
        style_table={
            "overflowX": "auto",
            "borderRadius": "12px",
            "width": "max-content",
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
                "Random Starting XI",
                id=f"{prefix}-xi",
                size="sm",
                variant="light",
                n_clicks=0,
                disabled=prefix == "sched-opp",
            ),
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
            html.Div(id=f"{prefix}-pick", className="text-muted"),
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
        className="d-flex align-items-center gap-2 mb-3",
    )


def layout(**_kwargs):
    return dbc.Container(
        [
            dcc.Store(id="sched-payload"),
            dcc.Store(id="sched-session", data=dict(_SESSION)),
            dcc.Store(id="sched-active-save"),
            html.Div(
                [
                    html.H4("Schedule", className="mb-0"),
                    html.Div(
                        [
                            dmc.TextInput(
                                id="sched-file-name",
                                placeholder="Save file name",
                                size="sm",
                                className="sched-file-name",
                                n_submit=0,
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
                "Squad lists include youth teams. Results are first-team matches only. "
                "Starting XI is who started the first team's last competitive match. "
                "Friendlies are left out. Select a result to draw from that opponent.",
                className="text-muted mb-3",
            ),
            dbc.Card(
                dbc.CardBody(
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
                        ],
                        className="d-flex align-items-center gap-2",
                    ),
                    className="py-2",
                ),
                className="mb-3",
            ),
            dcc.Loading(
                html.Div(
                    [
                        html.Div(id="sched-meta"),
                        dbc.Card(
                            [
                                dbc.CardHeader(id="sched-squad-caption", children="Squad"),
                                dbc.CardBody(
                                    [
                                        _draw_buttons("sched-squad"),
                                        _pick_row("sched-squad"),
                                        _table("sched-squad-table", _COLUMNS_SQUAD),
                                    ]
                                ),
                            ],
                            className="mb-3",
                        ),
                        dbc.Card(
                            [
                                dbc.CardHeader(id="sched-results-caption", children="Results"),
                                dbc.CardBody(
                                        _table(
                                        "sched-results-table",
                                        _COLUMNS_RESULTS,
                                        selectable="single",
                                        page_size=15,
                                    )
                                ),
                            ],
                            className="mb-3",
                        ),
                        dbc.Card(
                            [
                                dbc.CardHeader(
                                    id="sched-opp-caption",
                                    children="Schedule clubs",
                                ),
                                dbc.CardBody(
                                    [
                                        _draw_buttons("sched-opp"),
                                        _pick_row("sched-opp"),
                                        _table("sched-opp-table", _COLUMNS_OPPONENTS),
                                    ]
                                ),
                            ],
                        ),
                    ]
                ),
                type="default",
                color="var(--app-accent)",
            ),
        ],
        fluid=True,
        className="py-3",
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
            html.P(competitions, className="text-muted mb-3"),
        ]
    )


def _table_player(row: dict, *, club: bool) -> dict:
    shown = {
        "name": row.get("name") or "",
        "id": row.get("id") or "",
        "team": row.get("team") or "",
        "lineup": row.get("lineup") or "",
    }
    if club:
        shown["club"] = row.get("club") or ""
    return shown


def _pick_text(pick: dict | None, note: str) -> str:
    if pick:
        parts = [pick.get("club") or "", pick.get("name") or "", pick.get("id") or "", pick.get("team") or ""]
        if pick.get("lineup"):
            parts.append(pick["lineup"])
        return " · ".join(part for part in parts if part)
    return note or "No player selected."


def _public_pick(row: dict) -> dict:
    return {
        "key": str(row.get("key") or ""),
        "club": row.get("club") or "",
        "name": row.get("name") or "",
        "id": row.get("id") or "",
        "team": row.get("team") or "",
        "lineup": row.get("lineup") or "",
    }


@callback(
    Output("sched-meta", "children"),
    Output("sched-results-caption", "children"),
    Output("sched-results-table", "data"),
    Output("sched-payload", "data"),
    Output("sched-active-save", "data"),
    Input("sched-reload", "n_clicks"),
    Input("sched-load", "n_clicks"),
    Input("sched-file-name", "n_submit"),
    State("sched-file-name", "value"),
    State("sched-active-save", "data"),
)
def render_schedule(_reload, _load, _submit, file_name, active):
    active = active if isinstance(active, dict) else {}
    triggered = ctx.triggered_id
    clicking_load = triggered in ("sched-load", "sched-file-name") and (
        (triggered == "sched-load" and _load) or (triggered == "sched-file-name" and _submit)
    )
    refreshing = triggered == "sched-reload" and bool(_reload)
    path = active.get("path")
    if clicking_load:
        path, error = roster.resolve_save_name(file_name)
        if error:
            return _meta({"ok": False, "error": error}), no_update, no_update, no_update, no_update
    elif not refreshing:
        path = None
    result = roster.load_schedule_roster(path, refresh=bool(clicking_load or refreshing))
    stored = {"path": result.get("save_path") or path, "rev": int(active.get("rev") or 0) + 1}
    if not result.get("ok"):
        return _meta(result), "Results", [], None, stored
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
    )


@callback(
    Output("sched-squad-caption", "children"),
    Output("sched-squad-table", "data"),
    Input("sched-payload", "data"),
    Input("sched-session", "data"),
)
def render_squad(payload, session):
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
    Output("sched-results-table", "selected_row_ids"),
    Output("sched-results-table", "selected_rows"),
    Input("sched-clear", "n_clicks"),
    Input("sched-active-save", "data"),
    prevent_initial_call=True,
)
def clear_result_selection(_clear_clicks, _active_save):
    return [], []


@callback(
    Output("sched-opp-table", "data"),
    Output("sched-opp-caption", "children"),
    Input("sched-payload", "data"),
    Input("sched-results-table", "selected_row_ids"),
    Input("sched-session", "data"),
)
def filter_opponents(payload, selected_ids, session):
    if not payload:
        return [], "Schedule clubs"
    removed = (session or {}).get("removed") or []
    opponents = roster.without_removed(payload.get("opponents") or [], removed)
    rows, caption = roster.visible_opponents(
        opponents,
        payload.get("schedule") or [],
        selected_ids or None,
    )
    return [_table_player(row, club=True) for row in rows], caption


@callback(
    Output("sched-opp-xi", "disabled"),
    Output("sched-opp-first", "disabled"),
    Output("sched-opp-all", "disabled"),
    Input("sched-results-table", "selected_row_ids"),
)
def gate_opponent_draw(selected_ids):
    locked = not selected_ids
    return locked, locked, locked


@callback(
    Output("sched-session", "data"),
    Input("sched-squad-xi", "n_clicks"),
    Input("sched-squad-first", "n_clicks"),
    Input("sched-squad-all", "n_clicks"),
    Input("sched-opp-xi", "n_clicks"),
    Input("sched-opp-first", "n_clicks"),
    Input("sched-opp-all", "n_clicks"),
    Input("sched-squad-remove", "n_clicks"),
    Input("sched-opp-remove", "n_clicks"),
    Input("sched-active-save", "data"),
    State("sched-session", "data"),
    State("sched-payload", "data"),
    State("sched-results-table", "selected_row_ids"),
    prevent_initial_call=True,
)
def update_draw(
    _squad_xi,
    _squad_first,
    _squad_youth,
    _opp_xi,
    _opp_first,
    _opp_youth,
    _squad_remove,
    _opp_remove,
    _active_save,
    session,
    payload,
    selected_ids,
):
    state = dict(_SESSION)
    if session:
        state.update(session)
        state["removed"] = list(session.get("removed") or [])
    triggered = ctx.triggered_id
    if triggered == "sched-active-save":
        return dict(_SESSION)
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
    Input("sched-session", "data"),
)
def render_picks(session):
    state = session or _SESSION
    squad_pick = state.get("squad_pick")
    opp_pick = state.get("opp_pick")
    return (
        _pick_text(squad_pick, state.get("squad_note") or ""),
        not squad_pick,
        _pick_text(opp_pick, state.get("opp_note") or ""),
        not opp_pick,
    )
