"""Managed squad and players at non-friendly schedule opponents."""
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
]
_COLUMNS_OPPONENTS = [
    {"name": "Club", "id": "club"},
    {"name": "Name", "id": "name"},
    {"name": "ID", "id": "id"},
]


_COLUMN_WIDTHS = {
    "club": "260px",
    "name": "240px",
    "id": "140px",
}


def _table(table_id: str, columns: list[dict], rows: list[dict]) -> dash_table.DataTable:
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
        data=rows,
        page_size=25,
        page_action="native",
        sort_action="native",
        sort_mode="multi",
        filter_action="native",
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


def _result_body(result: dict) -> html.Div:
    if not result.get("ok"):
        return html.Div(
            result.get("error") or "Could not read the save.",
            className="text-danger",
        )
    competitions = result.get("competitions") or []
    comp_label = ", ".join(competitions) if competitions else "No non-friendly fixtures"
    clubs = result.get("clubs") or []
    squad = result.get("squad") or []
    opponents = result.get("opponents") or []
    managed = result.get("managed_club_name") or "Managed club"
    when = result.get("game_date") or "unknown date"
    game = result.get("game") or ""
    meta = " · ".join(
        part
        for part in (
            result.get("save_name"),
            game,
            when,
            f"{len(clubs)} clubs",
        )
        if part
    )
    return html.Div(
        [
            html.P(meta, className="text-muted mb-1"),
            html.P(comp_label, className="text-muted mb-3"),
            dbc.Card(
                [
                    dbc.CardHeader(f"{managed} first team · {len(squad)} players"),
                    dbc.CardBody(_table("sched-squad-table", _COLUMNS_SQUAD, squad)),
                ],
                className="mb-3",
            ),
            dbc.Card(
                [
                    dbc.CardHeader(
                        f"Schedule clubs · {len(opponents)} players"
                    ),
                    dbc.CardBody(
                        _table("sched-opp-table", _COLUMNS_OPPONENTS, opponents)
                        if opponents
                        else html.P(
                            "No players at the non-friendly opponents.",
                            className="text-muted mb-0",
                        )
                    ),
                ],
            ),
        ]
    )


def layout(**_kwargs):
    return dbc.Container(
        [
            html.Div(
                [
                    html.H4("Schedule", className="mb-2"),
                    dmc.Button(
                        "Reload",
                        id="sched-reload",
                        size="sm",
                        variant="light",
                        n_clicks=0,
                    ),
                ],
                className="d-flex align-items-center justify-content-between mb-2",
            ),
            html.P(
                "Your first-team squad, and every player at clubs on that schedule. "
                "Friendlies are left out. Reads the newest .fm in the default games folder.",
                className="text-muted mb-3",
            ),
            dcc.Loading(
                html.Div(id="sched-body", children=html.P("Reading save…", className="text-muted")),
                type="default",
                color="var(--app-accent)",
            ),
        ],
        fluid=True,
        className="py-3",
    )


@callback(
    Output("sched-body", "children"),
    Input("sched-reload", "n_clicks"),
)
def render_schedule(_n_clicks):
    refresh = bool(_n_clicks)
    return _result_body(roster.load_schedule_roster(refresh=refresh))
