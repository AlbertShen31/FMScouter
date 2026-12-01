"""Managed squad, youth teams, and results that filter opponent players."""
from __future__ import annotations

from dash import Input, Output, callback, dash_table, dcc, html, register_page
import dash_bootstrap_components as dbc
import dash_mantine_components as dmc

from components.player_table import style_cell, style_header, table_css
import services.schedule_roster as roster

register_page(__name__, path="/schedule", name="Schedule")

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
    "date": "110px",
    "opponent": "240px",
    "competition": "200px",
    "score": "80px",
    "result": "80px",
}


def _table(
    table_id: str,
    columns: list[dict],
    *,
    selectable: bool = False,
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
        row_selectable="multi" if selectable else False,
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


def layout(**_kwargs):
    return dbc.Container(
        [
            dcc.Store(id="sched-payload"),
            html.Div(
                [
                    html.H4("Schedule", className="mb-2"),
                    html.Div(
                        [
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
                        className="d-flex gap-2",
                    ),
                ],
                className="d-flex align-items-center justify-content-between mb-2",
            ),
            html.P(
                "First team and youth teams from the newest save in the default games folder. "
                "Starting XI is who started that team's last competitive match. "
                "Friendlies are left out. Select results to limit the club list.",
                className="text-muted mb-3",
            ),
            dcc.Loading(
                html.Div(
                    [
                        html.Div(id="sched-meta"),
                        dbc.Card(
                            [
                                dbc.CardHeader(id="sched-squad-caption", children="Squad"),
                                dbc.CardBody(_table("sched-squad-table", _COLUMNS_SQUAD)),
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
                                        selectable=True,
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
                                dbc.CardBody(_table("sched-opp-table", _COLUMNS_OPPONENTS)),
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
            f"{len(result.get('schedule') or [])} results",
        )
        if part
    )
    return html.Div(
        [
            html.P(bits, className="text-muted mb-1"),
            html.P(competitions, className="text-muted mb-3"),
        ]
    )


@callback(
    Output("sched-meta", "children"),
    Output("sched-squad-caption", "children"),
    Output("sched-squad-table", "data"),
    Output("sched-results-caption", "children"),
    Output("sched-results-table", "data"),
    Output("sched-payload", "data"),
    Input("sched-reload", "n_clicks"),
)
def render_schedule(_n_clicks):
    result = roster.load_schedule_roster(refresh=bool(_n_clicks))
    if not result.get("ok"):
        return _meta(result), "Squad", [], "Results", [], None
    managed = result.get("managed_club_name") or "Managed club"
    squad = result.get("squad") or []
    schedule = result.get("schedule") or []
    return (
        _meta(result),
        f"{managed} · {len(squad)} players",
        squad,
        f"Results · {len(schedule)}",
        schedule,
        {"schedule": schedule, "opponents": result.get("opponents") or []},
    )


@callback(
    Output("sched-results-table", "selected_row_ids"),
    Output("sched-results-table", "selected_rows"),
    Input("sched-clear", "n_clicks"),
    Input("sched-reload", "n_clicks"),
    prevent_initial_call=True,
)
def clear_result_selection(_clear_clicks, _reload_clicks):
    return [], []


@callback(
    Output("sched-opp-table", "data"),
    Output("sched-opp-caption", "children"),
    Input("sched-payload", "data"),
    Input("sched-results-table", "selected_row_ids"),
)
def filter_opponents(payload, selected_ids):
    if not payload:
        return [], "Schedule clubs"
    rows, caption = roster.visible_opponents(
        payload.get("opponents") or [],
        payload.get("schedule") or [],
        selected_ids or None,
    )
    table_rows = [
        {
            "club": row.get("club") or "",
            "name": row.get("name") or "",
            "id": row.get("id") or "",
            "team": row.get("team") or "",
            "lineup": row.get("lineup") or "",
        }
        for row in rows
    ]
    return table_rows, caption
