"""Save marked shortlist players to a chosen profiles library."""
from __future__ import annotations

from dash import Input, Output, State, callback, dcc, html, no_update
import dash_bootstrap_components as dbc
import dash_mantine_components as dmc

from components.player_filters import help_icon
from components.scouting_shell import (
    as_list,
    parsed_players,
    parsed_scouting_players,
    unpack_parsed,
)
import services.export_library as lib
import services.player_profiles as profiles


def profile_save_panel(*, prefix: str, section_number: int) -> dbc.Card:
    options = profiles.library_options()
    active = profiles.active_library_id() or None
    return dbc.Card(
        [
            dbc.CardHeader(
                html.Div(
                    [
                        html.Span(f"{section_number}. Profiles"),
                        *help_icon(
                            "Mark players in the shortlist, then save them to a profile library. "
                            "Requires a saved library file eligible for Player stats. One row is "
                            "created per evaluated role — each save stores that shortlist row only "
                            "(not the whole file).",
                            f"{prefix}-help-profile-save",
                        ),
                    ],
                    className="rs-card-header-title",
                )
            ),
            dbc.CardBody(
                [
                    html.Div(
                        [
                            html.Label(
                                "Save to profile",
                                className="rs-field-label",
                            ),
                            dmc.Select(
                                id=f"{prefix}-profile-library",
                                data=options,
                                value=active,
                                clearable=False,
                                searchable=True,
                                placeholder="Select a profile",
                                size="sm",
                            ),
                            dcc.Interval(
                                id=f"{prefix}-profile-library-poll",
                                interval=3000,
                                n_intervals=0,
                            ),
                        ],
                        className="pf-save-library-field mb-3",
                    ),
                    html.Div(id=f"{prefix}-profile-preview", className="pf-save-preview"),
                    dmc.Button(
                        "Save marked to profile",
                        id=f"{prefix}-profile-save-btn",
                        className="me-2",
                        disabled=True,
                    ),
                    html.Div(id=f"{prefix}-profile-status", className="mt-2"),
                ]
            ),
        ],
        className="mb-4 rs-section-card",
    )


def _source_label(parsed) -> str:
    if not isinstance(parsed, dict):
        return ""
    file_id = parsed.get("file_id")
    if file_id:
        entry = lib.get_file(file_id)
        if entry:
            return lib.display_label(entry)
    return str(parsed.get("filename") or "").strip()


def _table_row_key(row) -> str:
    if not isinstance(row, dict):
        return ""
    key = str(row.get("id") or row.get("_key") or "").strip()
    if key:
        return key
    from scoring.role_scorer import player_row_key

    return player_row_key(row)


def _effective_marked_keys(marked, selected_ids=None, table_data=None) -> list[str]:
    """Use current table selection immediately, without waiting for marked-store sync."""
    marked_set = {str(key) for key in as_list(marked) if key}
    selected = {str(key) for key in (selected_ids or []) if key}
    if not selected:
        return sorted(marked_set)
    page_keys = {_table_row_key(row) for row in (table_data or []) if _table_row_key(row)}
    if page_keys:
        marked_set -= page_keys
    marked_set |= selected
    return sorted(marked_set)


def _library_label(library_id: str | None) -> str:
    meta = profiles.get_library(library_id)
    if meta:
        return str(meta.get("name") or meta.get("id") or "Profiles")
    return "Profiles"


def _store_file_id(parsed) -> str:
    store = unpack_parsed(parsed) if parsed else None
    if not isinstance(store, dict):
        store = parsed if isinstance(parsed, dict) else {}
    return str(store.get("file_id") or "").strip()


def _profiles_stats_eligible(parsed, scout_parsed=None) -> bool:
    """Profiles need percentiles/charts from a stats-eligible saved upload."""
    for store in (parsed, scout_parsed):
        file_id = _store_file_id(store)
        if file_id and lib.file_eligible_for(file_id, "stats"):
            return True
    return False


def register_role_profile_save_callbacks(
    prefix: str,
    *,
    marked_store: str,
    parsed_id: str,
    rows_id: str,
    focus_id: str,
    hybrids_id: str,
) -> None:
    @callback(
        Output(f"{prefix}-profile-library", "data"),
        Output(f"{prefix}-profile-library", "value"),
        Input(f"{prefix}-profile-library-poll", "n_intervals"),
        State(f"{prefix}-profile-library", "value"),
        State(f"{prefix}-profile-library", "data"),
    )
    def _refresh_library_options(_n, current, current_data):
        # Pick up libraries created on the Profiles page without a full reload.
        options = profiles.library_options()
        values = {opt["value"] for opt in options}
        active = profiles.active_library_id()
        if current in values:
            value = current
        elif active in values:
            value = active
        else:
            value = None
        data_out = options if options != (current_data or []) else no_update
        value_out = value if value != current else no_update
        return data_out, value_out

    @callback(
        Output(f"{prefix}-profile-preview", "children"),
        Output(f"{prefix}-profile-save-btn", "disabled"),
        Input(marked_store, "data"),
        Input(parsed_id, "data"),
        Input(rows_id, "data"),
        Input(focus_id, "data"),
        Input(hybrids_id, "checked"),
        Input(f"{prefix}-table", "selected_row_ids"),
        Input(f"{prefix}-profile-library", "value"),
        Input(f"{prefix}-parsed-scouting", "data"),
        State(f"{prefix}-table", "data"),
    )
    def _preview_marked(
        marked,
        parsed,
        payload,
        focus_role,
        hybrids_only,
        selected_ids,
        library_id,
        scout_parsed,
        table_data,
    ):
        marked_list = _effective_marked_keys(marked, selected_ids, table_data)
        has_library = bool(str(library_id or "").strip())
        stats_ok = _profiles_stats_eligible(parsed, scout_parsed)
        if not stats_ok:
            preview = html.P(lib.STATS_REQUIRED_MSG, className="text-muted mb-0")
        elif not marked_list:
            preview = html.P("No players marked yet.", className="text-muted mb-0")
        else:
            items = profiles.expand_role_profile_rows(
                marked_list,
                payload if isinstance(payload, dict) else None,
                focus_roles=focus_role,
                hybrids_only=bool(hybrids_only),
                eligible_only=False,
            )
            n_players = len(marked_list)
            n_rows = len(items)
            preview = html.P(
                f"{n_players} player{'s' if n_players != 1 else ''} marked → "
                f"{n_rows} role profile row{'s' if n_rows != 1 else ''} for "
                f"{_library_label(library_id)}.",
                className="text-muted mb-0",
            )
        disabled = not marked_list or not payload or not has_library or not stats_ok
        return preview, disabled

    @callback(
        Output(f"{prefix}-profile-status", "children"),
        Output(marked_store, "data", allow_duplicate=True),
        Output(f"{prefix}-table", "selected_row_ids", allow_duplicate=True),
        Input(f"{prefix}-profile-save-btn", "n_clicks"),
        State(marked_store, "data"),
        State(parsed_id, "data"),
        State(rows_id, "data"),
        State(focus_id, "data"),
        State(hybrids_id, "checked"),
        State("ui-settings", "data"),
        State(f"{prefix}-table", "selected_row_ids"),
        State(f"{prefix}-table", "data"),
        State(f"{prefix}-profile-library", "value"),
        State(f"{prefix}-parsed-scouting", "data"),
        prevent_initial_call=True,
    )
    def _save_marked(
        n_clicks,
        marked,
        parsed,
        payload,
        focus_role,
        hybrids_only,
        settings,
        selected_ids,
        table_data,
        library_id,
        scout_parsed,
    ):
        if not n_clicks:
            return no_update, no_update, no_update
        marked_list = _effective_marked_keys(marked, selected_ids, table_data)
        if not marked_list or not payload:
            return no_update, no_update, no_update
        if not _profiles_stats_eligible(parsed, scout_parsed):
            return html.Div(lib.STATS_REQUIRED_MSG, className="text-danger small"), no_update, no_update
        try:
            file_id = _store_file_id(parsed)
            scout_file_id = _store_file_id(scout_parsed)
            role_players, stats_players = profiles.cohorts_for_profile_save(
                parsed_players(parsed),
                parsed_scouting_players(scout_parsed),
                squad_file_id=file_id,
                scout_file_id=scout_file_id,
            )
            items = profiles.expand_role_profile_rows(
                marked_list,
                payload,
                focus_roles=focus_role,
                hybrids_only=bool(hybrids_only),
                eligible_only=False,
                role_players=role_players,
                stats_players=stats_players,
                file_id=file_id or scout_file_id,
                settings=settings,
            )
            if not items:
                raise ValueError(
                    "No role profile rows to save for the marked players."
                )
            saved = profiles.save_profile_rows(
                items,
                saved_from="role_scores",
                source_label=_source_label(parsed),
                library_id=library_id,
            )
            msg = html.Div(
                [
                    html.Span("✓ ", className="rs-upload-ok"),
                    html.Span(
                        f"Saved {len(saved)} role profile row"
                        f"{'' if len(saved) == 1 else 's'} to "
                        f"{_library_label(library_id)}."
                    ),
                ],
                className="up-save-row",
            )
        except Exception as exc:
            msg = html.Div(str(exc), className="text-danger small")
            return msg, no_update, no_update
        return msg, [], []
