"""Player statistics page: Moneyball stats CSV vs MustermannFM benchmarks."""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from dash import (
    ALL,
    Input,
    Output,
    State,
    callback,
    clientside_callback,
    ctx,
    dcc,
    html,
    no_update,
    register_page,
)
import dash_bootstrap_components as dbc
import dash_mantine_components as dmc

from components.pack_picker import section_card_header
from scoring.division_tiers import classify_division, division_sort_key
import services.export_library as lib
from services.division_catalog import nation_abbreviation
from components.player_filters import (
    help_icon,
    player_filters,
    player_filters_host,
    archetype_filter_control,
    register_archetype_filter_callbacks,
)
from components.player_modal import player_modal, register_archetype_group_callbacks
from components.stats_compare import (
    compare_title,
    compare_control_state,
    compare_players_incompatible,
    compare_status_children,
    default_compare_eval_group,
    normalize_compare_eval_group,
    normalize_compare_view,
    stats_compare_body,
    stats_compare_modal,
)
from components.stats_player_pane import _normalize_player_view
from components.player_table import (
    IDENTITY_TEXT_COLS,
    division_tooltip_entry,
    finance_display,
    finance_sort_key,
    finance_tooltip_entry,
    feet_cell,
    feet_sort_key,
    identity_data_styles,
    identity_header_name,
    identity_header_tooltips,
    injury_cell,
    injury_tooltip_entry,
    limited_league_metric_highlight_styles,
    name_sort_text,
    nation_cell,
    nation_tooltip_entry,
    player_data_table,
    resolve_division_highlight,
    style_cell,
    style_cell_conditional,
    style_header,
    style_header_conditional,
    table_caption_row,
    table_css,
    with_nation_flags,
)
from scoring.role_scorer import (
    POS_CARDS,
    foot_match,
    player_pos_groups,
    player_row_key,
    to_int,
)
from components.scouting_shell import (
    clicked,
    parsed_players,
    parsed_scouting_players,
    pattern_matching_stubs,
    register_library_select_callbacks,
    register_marks_callbacks,
    register_pos_foot_callbacks,
    shortlist_busy_overlay,
    unpack_parsed,
    upload_card,
    workflow_gate,
)
from scoring.export_sources import (
    SOURCE_SQUAD,
    export_source_legend,
    has_scouting_rows,
    merge_squad_and_scouting,
    name_with_source_html,
    normalize_export_source,
)
from scoring.comparison import delta_html, wrap_cell_with_delta
from scoring.stats_scorer import (
    POS_GROUPS,
    adaptive_bound_options,
    adaptive_metric_bound_maps,
    adaptive_metric_p100_map,
    band_metric,
    benchmarks,
    canonical_category,
    categories_for_group,
    category_average_band,
    category_label,
    default_category_for_group,
    is_gk_group,
    labeled_view_categories,
    metric_defs,
    metrics_for,
    minutes_color,
    minutes_status,
    overall_average_band,
    parse_stats_export,
    passes_minutes_filter,
    percentile_color,
    player_key,
    scoring_stats,
    stats_for_value_mode,
    view_categories,
)
from scoring.stats_availability import (
    LIMITED_TRACKING_HINT,
    division_has_limited_tracking,
    metric_is_unavailable,
)
from scoring.stats_detail_transform import (
    detail_level_options,
    engine_detail_level_for_division,
    engine_detail_level_for_player,
    normalize_value_mode,
)
import services.ui_settings as us
import services.stats_threshold_packs as stp

register_page(__name__, path="/stats", name="Player stats")

# Role-scores-style position cards → Mustermann threshold group.
# DEF/FB → def, DM/CM/AM/WM → mid, W/ST → fwd, GK → gk.
POS_CARD_BENCH = {
    "GK": "gk",
    "DEF": "def",
    "FB": "def",
    "DM": "mid",
    "CM": "mid",
    "AM": "mid",
    "WM": "mid",
    "W": "fwd",
    "ST": "fwd",
}

AVG_PERCENTILE_COLS = (
    "overall",
    "category_avg",
    "defending",
    "final_third",
    "possession",
)
OVERALL_COL = {
    "id": "overall",
    "label": "Overall average",
    "abbr": "Ovr",
}
CATEGORY_AVG_COL = {
    "id": "category_avg",
    "abbr": "% AVG",
}

register_library_select_callbacks(
    "st",
    parse_fn=parse_stats_export,
    library_page="stats",
    pack_store=True,
    reveal_ids=["st-main"],
    catch_exceptions=True,
    library_only=True,
    secondary="scouting",
)
register_pos_foot_callbacks("st", pos_store="st-pos", foot_store="st-foot", pos_id_attr="key")
register_archetype_filter_callbacks("st")
register_archetype_group_callbacks("st")
register_marks_callbacks(
    "st",
    marked_store="st-marked",
    clear_button="st-clear-marks",
)

ST_PERSIST_DEFAULTS = {
    "pos": "all",
    "category": "all",
    "foot": "",
    "search": "",
    "max_age": "99",
    "minutes_match": "any",
    "minutes_required": None,
    "division_tier": "all",
    "include_incomplete": True,
    "value_mode": "raw",
    "page_size": None,
    "sort_by": None,
    "archetypes": [],
    "archetype_pct_basis": "multiyear",
}

VALUE_MODE_TIP = (
    "Raw shows Moneyball export values scored on that league's detail tier. "
    "Adjusted converts No Detail / Inactive rates into Full Detail equivalents "
    "and rescores percentiles against Mustermann / FM Stag Full Detail cuts."
)


def _st_persist_has_state(persist: dict | None) -> bool:
    p = {**ST_PERSIST_DEFAULTS, **(persist or {})}
    if (p.get("pos") or "all") != "all":
        return True
    if (p.get("category") or "all") != "all":
        return True
    if p.get("foot"):
        return True
    if (p.get("search") or "").strip():
        return True
    if str(p.get("max_age") or "99") != "99":
        return True
    if (p.get("minutes_match") or "any") != "any":
        return True
    if p.get("minutes_required") is not None:
        return True
    if (p.get("division_tier") or "all") != "all":
        return True
    if _persist_include_incomplete(p) is False:
        return True
    if normalize_value_mode(p.get("value_mode")) != "raw":
        return True
    if p.get("page_size") is not None:
        return True
    if p.get("sort_by"):
        return True
    from scoring.player_archetypes import normalize_archetype_filter

    if normalize_archetype_filter(p.get("archetypes")):
        return True
    from components.multi_year_ui import normalize_pct_basis

    if normalize_pct_basis(p.get("archetype_pct_basis") or "multiyear") != "multiyear":
        return True
    return False


def _persist_include_incomplete(persist: dict | None) -> bool:
    """True unless the user turned incomplete-league inclusion off."""
    p = persist or {}
    if "include_incomplete" in p:
        return p.get("include_incomplete") is not False
    if "include_striped" in p:
        return p.get("include_striped") is not False
    return True


def _help_icon(tip: str, help_id: str) -> list:
    return help_icon(tip, help_id)


def _parsed_players(data) -> list:
    return parsed_players(data)


def _unpack_parsed(data) -> dict | None:
    return unpack_parsed(data)


def _limited_divisions_for_parsed(parsed, players: list[dict]) -> list[str]:
    store = _unpack_parsed(parsed) or {}
    file_id = str(store.get("file_id") or "").strip()
    limited = list(lib.list_limited_tracking_divisions(file_id=file_id or None))
    if not limited and players:
        limited = sorted(
            {
                str(p.get("division") or "").strip()
                for p in players
                if p.get("limited_division_tracking")
                and str(p.get("division") or "").strip() not in ("", "-", "—")
            }
        )
    return limited


def _merge_export_players(squad_parsed, scout_parsed) -> tuple[list[dict], list[str]]:
    """Combine squad + scouting players; return (merged, limited_divisions)."""
    squad_store = _unpack_parsed(squad_parsed) or {}
    scout_store = _unpack_parsed(scout_parsed) or {}
    squad_players = list(squad_store.get("players") or [])
    scout_players = parsed_scouting_players(scout_parsed)
    squad_file_id = str(squad_store.get("file_id") or "").strip()
    scout_file_id = str(scout_store.get("file_id") or "").strip()
    merged = merge_squad_and_scouting(
        squad_players,
        scout_players,
        key_fn=player_key,
        squad_file_id=squad_file_id,
        scouting_file_id=scout_file_id,
    )
    limited: list[str] = []
    seen: set[str] = set()
    for store, players in (
        (squad_store, squad_players),
        (scout_store, scout_players),
    ):
        for div in _limited_divisions_for_parsed(store, players):
            if div and div not in seen:
                seen.add(div)
                limited.append(div)
    return merged, limited


def _squad_has_shortlist_finance(parsed: dict | None) -> bool:
    """True when the squad export has Transfer Value and/or Salary columns."""
    store = _unpack_parsed(parsed) or {}
    if lib.has_shortlist_finance(store.get("file_id")):
        return True
    for player in store.get("players") or []:
        if not isinstance(player, dict):
            continue
        for key in ("transfer_value", "salary", "Transfer Value", "Salary"):
            text = str(player.get(key) or "").strip()
            if text and text not in ("-", "—"):
                return True
    return False


def _find_stats_player(
    squad_parsed,
    scout_parsed,
    *,
    name: str = "",
    club: str = "",
    unique_id: str = "",
    key: str = "",
    preferred_file_id: str = "",
):
    """Find a stats player across squad and scouting stores."""
    from components.player_detail import find_parsed_player

    preferred = str(preferred_file_id or "").strip()
    key = str(key or "").strip()
    stores = []
    for raw in (squad_parsed, scout_parsed):
        store = _unpack_parsed(raw) or raw
        if store:
            stores.append(store)
    if key:
        for store in stores:
            for player in store.get("players") or []:
                if player_key(player) == key:
                    if preferred and str(store.get("file_id") or "").strip() != preferred:
                        continue
                    return player, store
        for store in stores:
            for player in store.get("players") or []:
                if player_key(player) == key:
                    return player, store
        return None, None
    candidates = []
    for store in stores:
        hit = find_parsed_player(store, name, club, unique_id=unique_id)
        if hit:
            candidates.append((hit, store))
    if not candidates:
        return None, None
    if preferred:
        for hit, store in candidates:
            if str(store.get("file_id") or "").strip() == preferred:
                return hit, store
    return candidates[0]


DETAIL_LEVEL_ORDER = ("full_detail", "no_detail", "inactive")

DETAIL_LEVEL_HINTS = {
    "full_detail": "Unadjusted Mustermann / FM Stag cuts",
    "no_detail": "Default transform for most leagues",
    "inactive": "Limited advanced match stats",
}


def _detail_level_labels() -> dict[str, str]:
    labels = {opt["value"]: opt["label"] for opt in detail_level_options()}
    for level_id, fallback in (
        ("full_detail", "Full Detail"),
        ("no_detail", "No Detail"),
        ("inactive", "Inactive"),
    ):
        labels.setdefault(level_id, fallback)
    return labels


def _settings_full_detail_sig(settings) -> str:
    settings = us.normalize(settings)
    divs = [
        str(name).strip()
        for name in (settings.get("stats_full_detail_divisions") or [])
        if str(name).strip()
    ]
    return "|".join(sorted(divs, key=str.casefold))


def _parsed_file_id(parsed) -> str:
    store = _unpack_parsed(parsed) or {}
    return str(store.get("file_id") or "").strip()


def _export_league_meta(players: list[dict]) -> dict[str, dict]:
    """division → {nation, players, tier} for leagues in the export."""
    nation_votes: dict[str, Counter] = defaultdict(Counter)
    player_counts: Counter = Counter()
    for player in players or []:
        div = str(player.get("division") or "").strip()
        if not div or div in ("-", "—"):
            continue
        nation = str(player.get("based_in") or player.get("nation") or "").strip()
        if not nation or nation in ("-", "—"):
            nation = ""
        nation_votes[div][nation] += 1
        player_counts[div] += 1
    out: dict[str, dict] = {}
    for div, counts in nation_votes.items():
        nation = counts.most_common(1)[0][0] if counts else ""
        out[div] = {
            "division": div,
            "nation": nation or "Unknown",
            "players": int(player_counts.get(div) or 0),
            "tier": classify_division(div, nation or None),
        }
    return out


def _detail_league_sort_key(row: dict) -> tuple:
    """Most players first; then top tier, nation name, league name."""
    nation = row.get("nation")
    nation_arg = None if nation in (None, "", "Unknown") else nation
    tier_key, _div_key = division_sort_key(row.get("division"), nation_arg)
    return (
        -int(row.get("players") or 0),
        tier_key,
        str(nation or "").casefold(),
        str(row.get("division") or "").casefold(),
    )


def _export_leagues_by_detail_level(
    players: list[dict],
    *,
    settings=None,
    limited_divisions: list[str] | set[str] | frozenset[str] | None = None,
) -> dict[str, list[dict]]:
    """Unique export divisions grouped by engine detail level (settings defaults)."""
    settings = us.normalize(settings)
    full_detail = frozenset(settings.get("stats_full_detail_divisions") or [])
    limited = frozenset(limited_divisions or [])
    meta = _export_league_meta(players)
    by_level: dict[str, list[dict]] = {level: [] for level in DETAIL_LEVEL_ORDER}
    for div, row in meta.items():
        nation = row.get("nation")
        nation_arg = None if nation in (None, "", "Unknown") else nation
        level = engine_detail_level_for_division(
            div,
            nation=nation_arg,
            full_detail_divisions=full_detail,
            limited_divisions=limited,
        )
        if level not in by_level:
            by_level[level] = []
        by_level[level].append(dict(row))

    for rows in by_level.values():
        rows.sort(key=_detail_league_sort_key)
    return by_level


def _default_detail_assignments(
    players: list[dict],
    *,
    settings=None,
    limited_divisions: list[str] | set[str] | frozenset[str] | None = None,
) -> dict[str, str]:
    by_level = _export_leagues_by_detail_level(
        players,
        settings=settings,
        limited_divisions=limited_divisions,
    )
    out: dict[str, str] = {}
    for level, rows in by_level.items():
        for row in rows:
            out[str(row["division"])] = level
    return out


def _normalize_detail_assignments(raw) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    out: dict[str, str] = {}
    for key, value in raw.items():
        div = str(key or "").strip()
        level = str(value or "").strip().lower().replace(" ", "_")
        if not div or level not in DETAIL_LEVEL_ORDER:
            continue
        out[div] = level
    return out


def _sync_detail_level_map(
    store,
    *,
    file_id: str,
    settings,
    players: list[dict],
    limited_divisions,
) -> dict:
    """Page-local assignments; reset when export file or Full Detail settings change."""
    settings = us.normalize(settings)
    settings_sig = _settings_full_detail_sig(settings)
    defaults = _default_detail_assignments(
        players,
        settings=settings,
        limited_divisions=limited_divisions,
    )
    file_id = str(file_id or "").strip()
    prev = store if isinstance(store, dict) else {}
    reset = (
        not prev
        or str(prev.get("file_id") or "").strip() != file_id
        or str(prev.get("settings_sig") or "") != settings_sig
    )
    if reset:
        return {
            "file_id": file_id,
            "settings_sig": settings_sig,
            "assignments": defaults,
        }
    kept = _normalize_detail_assignments(prev.get("assignments"))
    merged: dict[str, str] = {}
    for div, default_level in defaults.items():
        merged[div] = kept.get(div) if kept.get(div) in DETAIL_LEVEL_ORDER else default_level
    return {
        "file_id": file_id,
        "settings_sig": settings_sig,
        "assignments": merged,
    }


def _apply_detail_level_drop(store: dict | None, drop: dict | None) -> dict | None:
    if not isinstance(store, dict):
        return store
    if not isinstance(drop, dict):
        return store
    division = str(drop.get("division") or "").strip()
    to_level = str(drop.get("to_level") or "").strip().lower().replace(" ", "_")
    if not division or to_level not in DETAIL_LEVEL_ORDER:
        return store
    assignments = _normalize_detail_assignments(store.get("assignments"))
    if division not in assignments:
        return store
    if assignments.get(division) == to_level:
        return store
    assignments[division] = to_level
    return {**store, "assignments": assignments}


def _detail_sets_from_map(
    detail_map,
) -> tuple[frozenset[str], frozenset[str]] | None:
    assignments = _normalize_detail_assignments((detail_map or {}).get("assignments"))
    if not assignments:
        return None
    full = frozenset(div for div, level in assignments.items() if level == "full_detail")
    inactive = frozenset(div for div, level in assignments.items() if level == "inactive")
    return full, inactive


def _banding_settings_and_limited(
    settings,
    limited_divisions,
    detail_map=None,
) -> tuple[dict, list[str] | set[str] | frozenset[str] | None]:
    """Patch settings + limited set from page detail-level map when present."""
    settings = us.normalize(settings)
    sets = _detail_sets_from_map(detail_map)
    if sets is None:
        return settings, limited_divisions
    full, inactive = sets
    patched = {
        **settings,
        "stats_full_detail_divisions": sorted(full, key=str.casefold),
    }
    return patched, sorted(inactive, key=str.casefold)


def _page_banding_bundle(
    parsed,
    players: list[dict],
    settings,
    detail_map,
    minutes_required: float,
    *,
    export_limited: list[str] | None = None,
) -> tuple[dict, list[str], list[str], dict]:
    """Return (band_settings, band_limited, export_limited, banding_ctx)."""
    settings = us.normalize(settings)
    if export_limited is None:
        export_limited = _limited_divisions_for_parsed(parsed, players)
    band_settings, band_limited = _banding_settings_and_limited(
        settings, export_limited, detail_map
    )
    band_limited_list = list(band_limited or [])
    file_id = str((parsed or {}).get("file_id") or "").strip()
    scout_ids = sorted(
        {
            str(p.get("_source_file_id") or "").strip()
            for p in (players or [])
            if str(p.get("_source_file_id") or "").strip()
        }
    )
    cache_bits = [file_id, *scout_ids] if scout_ids else [file_id]
    cache_key = "st:" + "+".join(b for b in cache_bits if b) if any(cache_bits) else None
    banding_ctx = us.build_stats_banding_context(
        band_settings,
        players,
        limited_divisions=band_limited_list,
        min_minutes=minutes_required,
        cache_key=cache_key,
    )
    return band_settings, band_limited_list, list(export_limited or []), banding_ctx


def _lookup_modal_player(parsed, player_key_value, scout_parsed=None):
    players, _ = _merge_export_players(parsed, scout_parsed)
    return next((p for p in players if player_key(p) == player_key_value), None)


def _lookup_compare_players(parsed, compare_keys, scout_parsed=None):
    keys = [str(k) for k in (compare_keys or []) if k]
    if len(keys) != 2:
        return None, None
    players, _ = _merge_export_players(parsed, scout_parsed)
    player_a = next((p for p in players if player_key(p) == keys[0]), None)
    player_b = next((p for p in players if player_key(p) == keys[1]), None)
    return player_a, player_b


def _group_rows_by_assignments(
    players: list[dict],
    assignments: dict[str, str],
) -> dict[str, list[dict]]:
    meta = _export_league_meta(players)
    by_level: dict[str, list[dict]] = {level: [] for level in DETAIL_LEVEL_ORDER}
    for div, row in meta.items():
        level = assignments.get(div) or "no_detail"
        if level not in by_level:
            level = "no_detail"
        by_level[level].append(dict(row))
    for rows in by_level.values():
        rows.sort(key=_detail_league_sort_key)
    return by_level


def _detail_level_chip(row: dict, *, level: str) -> html.Span:
    division = row["division"]
    nation = row.get("nation") or "Unknown"
    abbr = nation_abbreviation(nation)
    players = int(row.get("players") or 0)
    league_children: list = []
    if abbr:
        league_children.append(
            html.Span(abbr, className="st-detail-level-nation")
        )
        league_children.append(" ")
    league_children.append(division)
    title_nation = f"{abbr} · {nation}" if abbr else nation
    return html.Span(
        [
            html.Span(league_children, className="st-detail-level-league"),
            html.Span(
                f" ({players})",
                className="st-detail-level-count",
                title=f"{players} players in export",
            ),
        ],
        className="st-detail-level-chip",
        title=f"{division} · {title_nation} — drag to another detail level",
        draggable="true",
        **{
            "data-division": division,
            "data-level": level,
            "data-nation": nation,
            "data-nation-abbr": abbr,
        },
    )


def _detail_levels_section(
    players: list[dict],
    *,
    assignments: dict[str, str] | None = None,
    settings=None,
    limited_divisions: list[str] | set[str] | frozenset[str] | None = None,
):
    """Three horizontal drop columns for Full / No / Inactive detail."""
    if not players:
        return None

    if assignments is None:
        assignments = _default_detail_assignments(
            players,
            settings=settings,
            limited_divisions=limited_divisions,
        )
    else:
        assignments = _normalize_detail_assignments(assignments)

    by_level = _group_rows_by_assignments(players, assignments)
    labels = _detail_level_labels()
    total = sum(len(rows) for rows in by_level.values())
    if total == 0:
        return html.Span("No divisions found in this export.", className="text-muted small")

    columns = []
    for level in DETAIL_LEVEL_ORDER:
        rows = by_level.get(level) or []
        chips = [_detail_level_chip(row, level=level) for row in rows]
        columns.append(
            html.Div(
                [
                    html.Div(
                        [
                            html.Span(
                                f"{labels.get(level, level)} ({len(rows)})",
                                className="st-detail-level-heading-text",
                            ),
                            html.Span(
                                DETAIL_LEVEL_HINTS.get(level, ""),
                                className="st-detail-level-heading-hint",
                            ),
                        ],
                        className=f"st-detail-level-heading is-{level}",
                    ),
                    html.Div(
                        chips
                        or [
                            html.Span(
                                "Drop leagues here",
                                className="st-detail-level-empty",
                            )
                        ],
                        className="st-detail-level-dropzone",
                    ),
                ],
                className=f"st-detail-level-column is-{level}",
                **{"data-level": level},
            )
        )

    return html.Details(
        [
            html.Summary(
                [
                    html.Span(
                        f"League detail levels ({total})",
                        className="rs-metrics-summary-text",
                    ),
                    html.Span(
                        "Drag leagues between columns · page-only · resets when Full Detail settings change",
                        className="rs-metrics-summary-hint",
                    ),
                ],
                className="rs-metrics-summary-row",
            ),
            html.Div(columns, className="st-detail-levels-body st-detail-levels-columns"),
        ],
        className="st-detail-levels rs-metrics-details",
        open=False,
    )


def _colored_cell(text: str, color: str | None) -> str:
    if not color:
        return text
    return (
        f'<span style="color:{color};font-weight:650;font-variant-numeric:tabular-nums">'
        f"{text}</span>"
    )


def _percentile_cell(
    band: dict,
    *,
    hist_pct: float | None = None,
    compare: bool = False,
) -> str:
    """Table cell for an average-percentile column (All category view)."""
    pct = band.get("percentile")
    if pct is None:
        return '<span class="st-pct-cell is-missing">—</span>'
    text = f"{float(pct):.0f}%"
    color = band.get("color")
    style = "font-weight:750;font-variant-numeric:tabular-nums;font-size:1.08em"
    if color:
        style = f"color:{color};{style}"
    delta = ""
    if compare and hist_pct is not None:
        delta = delta_html(float(pct) - float(hist_pct), percent=True)
    if delta:
        val = f'<span style="{style}">{text}</span>'
        return f'<span class="st-pct-cell">{wrap_cell_with_delta(val, delta)}</span>'
    return f'<span class="st-pct-cell" style="{style}">{text}</span>'


def _metric_cell(
    band: dict,
    *,
    hist_pct: float | None = None,
    compare: bool = False,
) -> str:
    text = band.get("display") or "—"
    color = band.get("color")
    pct = band.get("percentile")
    val_style = "font-weight:650;font-variant-numeric:tabular-nums;line-height:1.15"
    if color:
        val_style = f"color:{color};{val_style}"
    value_html = f'<span class="st-metric-cell-val" style="{val_style}">{text}</span>'
    pct_html = ""
    if pct is not None:
        pct_f = float(pct)
        pct_html = (
            f'<span class="st-metric-cell-pct" title="~{pct_f:.0f}th percentile">'
            f"~{pct_f:.0f}th</span>"
        )
    delta = ""
    if compare and hist_pct is not None and pct is not None:
        delta = delta_html(float(pct) - float(hist_pct), percent=True)
    if pct_html or delta:
        return (
            f'<span class="st-metric-cell">'
            f"{value_html}{pct_html}{delta}</span>"
        )
    return value_html


def _strip_cell(value) -> str:
    text = "" if value is None else str(value)
    if "<" in text:
        text = re.sub(r"<[^>]+>", "", text)
    return text


def _sort_value_id(col_id: str) -> str:
    """Hidden numeric field for sorting markdown cells (percentiles + metrics)."""
    return "_sv_" + str(col_id)


TABLE_TEXT_COLS = IDENTITY_TEXT_COLS


def _cell_number(value) -> float:
    """Parse a display cell (plain or colored markdown) as a float."""
    text = _strip_cell(value).strip()
    if not text or text in ("-", "—"):
        return float("nan")
    if "(" in text:
        text = text.split("(", 1)[0].strip()
    match = re.search(r"-?\d+(?:\.\d+)?", text.replace("%", ""))
    if not match:
        return float("nan")
    try:
        return float(match.group(0))
    except ValueError:
        return float("nan")


def _row_sort_number(row: dict, column_id: str) -> float:
    sid = _sort_value_id(column_id)
    if sid in row:
        try:
            val = row[sid]
            if val is None:
                return float("nan")
            return float(val)
        except (TypeError, ValueError):
            return float("nan")
    return _cell_number(row.get(column_id))


def _numeric_sort_key(number: float, *, desc: bool = False) -> tuple:
    """Sort key that keeps missing last and treats signed zero as negative.

    Export values rounded to two decimals can become ``-0.0`` / ``0.0``. Python
    compares those as equal, so ``-0.00`` would interleave with ``0.00``. Honor
    the IEEE sign bit as a tie-breaker so truncated negatives sort below true zeros.
    """
    if number != number:  # NaN
        return (1, 0.0, 0.0)
    primary = -number if desc else number
    sign = math.copysign(1.0, number)
    tie = -sign if desc else sign
    return (0, primary, tie)


def _column_sort_key(
    column_id: str,
    value,
    row: dict | None = None,
    *,
    desc: bool = False,
) -> tuple:
    if column_id == "Feet" and row is not None:
        return feet_sort_key(row)
    if column_id in ("Salary", "Transfer Value"):
        return finance_sort_key(row, column_id, desc=desc)
    if column_id in TABLE_TEXT_COLS:
        text = (
            name_sort_text(value)
            if column_id in ("Name", "Nation")
            else _strip_cell(value).strip()
        )
        if not text or text in ("-", "—"):
            return (1, "\uffff")
        return (0, text.casefold())
    number = (
        _row_sort_number(row, column_id)
        if row is not None
        else _cell_number(value)
    )
    # Direction applied by list.sort(reverse=...); keep asc key form here.
    return _numeric_sort_key(number, desc=False)


def _is_percentile_sort_column(column_id: str) -> bool:
    """Avg percentile cols + metric cells (colored rates / %)."""
    if not column_id or column_id in TABLE_TEXT_COLS:
        return False
    if column_id in ("Feet", "Minutes", "Age", "Height"):
        return False
    return True


def _sort_table_rows(rows: list[dict], sort_by) -> None:
    if not sort_by:
        return
    item = sort_by[0]
    column = item.get("column_id")
    reverse = item.get("direction") == "desc"
    if column in ("Salary", "Transfer Value"):
        rows.sort(
            key=lambda row: finance_sort_key(row, column, desc=reverse)
        )
        return
    if _is_percentile_sort_column(column):
        # Encode direction in the key so missing (—) values always sort last.
        def pct_key(row, *, _col=column, _desc=reverse):
            return _numeric_sort_key(_row_sort_number(row, _col), desc=_desc)

        rows.sort(key=pct_key)
        return
    rows.sort(
        key=lambda row: _column_sort_key(column, row.get(column), row),
        reverse=reverse,
    )


def _default_sort_by(category: str) -> list[dict]:
    """All → overall desc; single category → that category's avg desc."""
    column = OVERALL_COL["id"] if category == "all" else CATEGORY_AVG_COL["id"]
    return [{"column_id": column, "direction": "desc"}]


def _effective_sort_by(sort_by, category: str, column_ids: set[str]) -> list[dict]:
    if sort_by:
        column = (sort_by[0] or {}).get("column_id")
        if column in column_ids:
            return list(sort_by)
    return _default_sort_by(category)


def _coerce_sort_by(
    sort_by,
    category: str,
    column_ids: set[str],
    *,
    triggered_id,
    previous,
) -> list[dict]:
    """Keep a sensible sort; map DataTable's desc→clear click to asc on that column."""
    default = _default_sort_by(category)
    if triggered_id == "st-category":
        return default
    if not sort_by:
        if triggered_id == "st-table":
            prev = (previous or [None])[0] or {}
            col = prev.get("column_id")
            if col in column_ids:
                return [{"column_id": col, "direction": "asc"}]
        return default
    return _effective_sort_by(sort_by, category, column_ids)


def _player_pos_cards(player: dict) -> list[str]:
    """Role-scores-style position cards (GK / DEF / FB / DM / AM / WM / W / ST)."""
    cards = player.get("pos_cards")
    if isinstance(cards, list) and cards:
        return [str(c) for c in cards]
    positions = player.get("positions") or []
    if positions:
        return player_pos_groups(positions)
    pg = player.get("pos_group") or "mid"
    return {
        "gk": ["GK"],
        "def": ["DEF"],
        "mid": ["DM", "AM", "WM"],
        "fwd": ["ST", "W"],
    }.get(pg, ["DM", "AM"])


def _bench_group_for_filter(pos_filter: str | None) -> str | None:
    """Benchmark group for a position-card filter; None when All is selected."""
    key = (pos_filter or "all").strip()
    if key in ("", "all"):
        return None
    if key in ("gk", "def", "mid", "fwd"):
        return key
    return POS_CARD_BENCH.get(key) or POS_CARD_BENCH.get(key.upper())


def _player_matches_pos_filter(player: dict, pos_filter: str | None) -> bool:
    key = (pos_filter or "all").strip()
    if key in ("", "all"):
        return True
    if key in ("gk", "def", "mid", "fwd"):
        return (player.get("pos_group") or "mid") == key
    return key in _player_pos_cards(player) or key.upper() in _player_pos_cards(player)


def _resolve_category(group: str, category: str) -> tuple[str, str]:
    """Pick a valid shared category for the active position filter.

    Categories are always Defending / Final third / Possession (plus All).
    Goalkeepers use the mapped GK benchmark blocks under those same ids.
    Position cards (DEF/FB/DM/AM/WM/W/ST/GK) map onto def/mid/fwd/gk thresholds.
    """
    bench = _bench_group_for_filter(group)
    g = bench or "def"
    if is_gk_group(g):
        g = "gk"
    elif g not in ("def", "mid", "fwd"):
        g = "def"
    cat = canonical_category(category)
    if cat == "all":
        return g, "all"
    if any(c["id"] == cat for c in view_categories()):
        return g, cat
    return g, default_category_for_group(g)


def _band_group_cat(player: dict, view_group: str, view_cat: str) -> tuple[str | None, str | None]:
    """Benchmark group + shared category for one player under the current view."""
    if not _player_matches_pos_filter(player, view_group):
        return None, None
    cat = canonical_category(view_cat)
    bench = _bench_group_for_filter(view_group)
    if bench:
        use_g = bench
    else:
        pg = player.get("pos_group") or "mid"
        use_g = "gk" if is_gk_group(pg) else pg
    return use_g, cat


def _pos_groups_for_bar(players: list[dict], active: str) -> list[dict]:
    counts = {"all": len(players)}
    for key, _name, _code, _css in POS_CARDS[1:]:
        counts[key] = sum(1 for p in players if key in _player_pos_cards(p))
    return [
        {
            "key": key,
            "label": name,
            "code": code,
            "css": css,
            "count": counts.get(key, 0),
        }
        for key, name, code, css in POS_CARDS
    ]


def _category_items(group: str, active: str) -> tuple[list[dict[str, str]], str]:
    g, active = _resolve_category(group, active)
    cats = [
        {"id": "all", "label": "All"},
        *labeled_view_categories(group=g),
    ]
    return cats, active


def _filters_bar(
    players: list[dict],
    *,
    pos: str,
    category: str,
    foot: str,
    foot_thresholds,
):
    cats, category = _category_items(pos, category)
    return player_filters(
        prefix="st",
        pos_groups=_pos_groups_for_bar(players, pos),
        active_pos=pos or "all",
        active_foot=foot or "",
        foot_thresholds=foot_thresholds,
        categories=cats,
        active_category=category,
        pos_id_attr="key",
        foot_inline=False,
    )


def _clicked(n_clicks) -> bool:
    return clicked(n_clicks)


def _stats_metric_styles() -> list[dict]:
    """Minutes + All-category average column sizing (stats-only)."""
    return [
        {
            "if": {"column_id": "Minutes"},
            "textAlign": "center",
            "minWidth": "64px",
            "width": "68px",
            "maxWidth": "76px",
            "fontWeight": "650",
            "fontVariantNumeric": "tabular-nums",
        },
        *[
            {
                "if": {"column_id": col_id},
                "textAlign": "center",
                "minWidth": "72px" if col_id == "category_avg" else "64px",
                "width": "80px" if col_id == "category_avg" else "72px",
                "maxWidth": "88px" if col_id == "category_avg" else "80px",
                "fontVariantNumeric": "tabular-nums",
            }
            for col_id in AVG_PERCENTILE_COLS
        ],
    ]


def _table_css() -> list[dict]:
    return table_css(center_non_identity=True)


def _table_base_styles(theme: str | None = None, settings=None) -> list[dict]:
    return identity_data_styles(
        theme,
        settings=settings,
        extra=(
            _stats_metric_styles()
            + limited_league_metric_highlight_styles(theme)
            + _KEY_COLUMN_HIDE
        ),
    )


def _avg_header_styles() -> list[dict]:
    return [
        {
            "if": {"column_id": col_id},
            "textAlign": "center",
            "minWidth": "72px" if col_id == "category_avg" else "64px",
            "width": "80px" if col_id == "category_avg" else "72px",
            "maxWidth": "88px" if col_id == "category_avg" else "80px",
            "whiteSpace": "pre-line",
            "overflow": "visible",
            "lineHeight": "1.2",
            "padding": "10px 8px",
        }
        for col_id in AVG_PERCENTILE_COLS
    ]


def _avg_category_columns(group: str) -> list[dict[str, str]]:
    """All-category average columns; Final third shows both outfield + GK names."""
    bench = _bench_group_for_filter(group)
    return labeled_view_categories(
        group=bench,
        dual_final_third=bench is None,
    )


def _single_category_avg_section(group: str, category: str) -> dict[str, str] | None:
    """Labeled section for the selected category's average column (non-All)."""
    g, cat = _resolve_category(group, category)
    if cat == "all":
        return None
    for section in labeled_view_categories(group=g, dual_final_third=False):
        if section["id"] == cat:
            return section
    return {
        "id": cat,
        "label": category_label(cat, group=g),
        "abbr": CATEGORY_AVG_COL["abbr"],
    }


def _avg_header_name(section: dict[str, str]) -> str:
    """Compact All-category headers; allow dual labels to wrap on a clean break."""
    text = section.get("abbr") or section.get("label") or section.get("id") or ""
    return text.replace(" / ", " /\n")


def _display_blank(value) -> str:
    text = str(value or "").strip()
    return text if text and text not in ("-", "—") else "-"


def _row_mark_key(row: dict) -> str:
    """Stable player id for row selection (matches stats ``player_key``)."""
    key = str(row.get("_key") or "").strip()
    if key:
        return key
    return player_row_key(
        {
            "Name": row.get("Name"),
            "Unique ID": row.get("Unique ID") or row.get("unique_id"),
            "Club": row.get("Club"),
        }
    )


def _hidden_key_column() -> dict:
    return {"name": "", "id": "_key"}


_KEY_COLUMN_HIDE = [
    {
        "if": {"column_id": "_key"},
        "display": "none",
        "width": "0px",
        "minWidth": "0px",
        "maxWidth": "0px",
        "padding": "0",
        "border": "none",
    },
]


def _table_columns(
    group: str,
    category: str,
    threshold_overrides=None,
    settings=None,
    *,
    include_status: bool = False,
    highlight_source: bool = False,
    finance_available: bool = True,
) -> list[dict]:
    g, cat = _resolve_category(group, category)
    settings = us.normalize(settings)
    cols = []
    for col in us.with_shortlist_finance_columns(
        us.shortlist_columns_for("player_stats", settings),
        settings,
        page="player_stats",
        available=finance_available,
    ):
        spec = {
            "name": identity_header_name(
                col, salary_period=us.salary_period(settings)
            ),
            "id": col,
        }
        if col in ("Feet", "Injury", "Status", "Name", "Nation") or (
            highlight_source and col == "Name"
        ):
            spec["presentation"] = "markdown"
        cols.append(spec)
        if include_status and col == "Name":
            cols.append(
                {"name": "Status", "id": "Status", "presentation": "markdown"}
            )
    if include_status and not any(c.get("id") == "Status" for c in cols):
        cols.insert(
            1, {"name": "Status", "id": "Status", "presentation": "markdown"}
        )
    cols.append({"name": "Mins", "id": "Minutes", "presentation": "markdown"})
    if cat == "all":
        cols.append(
            {
                "name": OVERALL_COL["abbr"],
                "id": OVERALL_COL["id"],
                "presentation": "markdown",
            }
        )
        for section in _avg_category_columns(group):
            cols.append(
                {
                    "name": _avg_header_name(section),
                    "id": section["id"],
                    "presentation": "markdown",
                }
            )
        cols.append(_hidden_key_column())
        return cols
    avg_section = _single_category_avg_section(group, cat)
    if avg_section:
        cols.append(
            {
                "name": CATEGORY_AVG_COL["abbr"],
                "id": CATEGORY_AVG_COL["id"],
                "presentation": "markdown",
            }
        )
    for mid in metrics_for(g, cat, threshold_overrides):
        abbr = metric_defs()[mid]["abbr"]
        cols.append({"name": abbr, "id": abbr, "presentation": "markdown"})
    cols.append(_hidden_key_column())
    return cols


def _identity_cells(
    player: dict,
    identity_cols: list[str],
    *,
    limited_divisions: set[str] | frozenset[str] | list[str] | None = None,
    highlight_source: bool = False,
    salary_period: str = "annual",
) -> dict:
    """Build shortlist identity cells for one stats player row."""
    from scoring.division_tiers import apply_division_tier
    from components.player_table import apply_division_limited_flag
    from components.multi_year_ui import status_markdown

    left = player.get("left_foot") or ""
    right = player.get("right_foot") or ""
    foot_row = {"Left Foot": left, "Right Foot": right}
    getters = {
        "Name": lambda: with_nation_flags(
            name_with_source_html(
                player.get("name") or "",
                player.get("_export_source"),
                highlight=highlight_source,
            ),
            nation=player.get("nation"),
            second_nation=player.get("second_nation"),
        ),
        "Age": lambda: player.get("age") or "—",
        "Height": lambda: _display_blank(player.get("height")),
        "Position": lambda: player.get("position") or "—",
        "Club": lambda: player.get("club") or "—",
        "Injury": lambda: injury_cell(player.get("injury")),
        "Division": lambda: _display_blank(player.get("division")),
        "Nation": lambda: nation_cell(
            player.get("nation"),
            player.get("second_nation"),
        ),
        "Inf": lambda: _display_blank(player.get("inf")),
        "Best Pos": lambda: _display_blank(player.get("best_pos")),
        "Feet": lambda: feet_cell(foot_row),
        "Status": lambda: status_markdown(player.get("multi_year_status")),
        "Transfer Value": lambda: finance_display(player.get("transfer_value")),
        "Salary": lambda: finance_display(
            player.get("salary"),
            numeric=player.get("salary_numeric"),
            currency=player.get("salary_currency"),
            salary_period=salary_period,
            is_salary=True,
        ),
    }
    row: dict = {
        "Division": _display_blank(player.get("division")),
        "Nation": _display_blank(player.get("nation")),
        "Second Nation": _display_blank(player.get("second_nation")),
        "based_in": str(player.get("based_in") or "").strip(),
        "Based In": str(player.get("based_in") or "").strip(),
        "Unique ID": str(player.get("unique_id") or "").strip(),
        "_export_source": normalize_export_source(player.get("_export_source")),
        "_source_file_id": str(player.get("_source_file_id") or "").strip(),
        "transfer_value": player.get("transfer_value"),
        "salary": player.get("salary"),
        "transfer_value_numeric": player.get("transfer_value_numeric"),
        "transfer_value_min": player.get("transfer_value_min"),
        "transfer_value_max": player.get("transfer_value_max"),
        "salary_numeric": player.get("salary_numeric"),
        "salary_currency": player.get("salary_currency"),
    }
    for col in identity_cols:
        getter = getters.get(col)
        if getter is not None:
            row[col] = getter()
    if "Feet" in identity_cols:
        row["Left Foot"] = left
        row["Right Foot"] = right
    apply_division_tier(row)
    apply_division_limited_flag(row, limited_divisions)
    from scoring.personality_tiers import apply_personality_tier

    apply_personality_tier(row)
    return row


def _header_tooltips(
    group: str,
    category: str,
    threshold_overrides=None,
    settings=None,
) -> dict[str, str]:
    """Full names for abbreviated Mins / Ht / percentile / metric headers."""
    g, cat = _resolve_category(group, category)
    identity_cols = us.shortlist_columns_for("player_stats", settings)
    tips = identity_header_tooltips(
        *identity_cols,
        "Minutes",
        salary_period=us.salary_period(settings),
    )
    tips["Status"] = "Multi-year presence (new / departed / continuous / partial)"
    tips["Name"] = (
        "Colored by export when scouting is loaded: Squad vs Scouting"
    )
    if cat == "all":
        tips[OVERALL_COL["id"]] = OVERALL_COL["label"]
        for section in _avg_category_columns(group):
            tips[section["id"]] = section["label"]
        return tips
    avg_section = _single_category_avg_section(group, cat)
    if avg_section:
        tips[CATEGORY_AVG_COL["id"]] = f"{avg_section['label']} average"
    for mid in metrics_for(g, cat, threshold_overrides):
        meta = metric_defs()[mid]
        tips[meta["abbr"]] = meta["label"]
    return tips


def _default_threshold_tree(settings) -> dict:
    settings = us.normalize(settings)
    trees = settings.get("stats_threshold_trees") or {}
    return trees.get("no_detail") or settings.get("stats_thresholds") or {}


def _player_percentile_map(
    player,
    *,
    group,
    category,
    threshold_overrides=None,
    metric_p100=None,
    metric_p0=None,
    banding_ctx=None,
    value_mode: str = "raw",
    settings=None,
    limited_divisions: set[str] | frozenset[str] | list[str] | None = None,
) -> dict[str, float | None]:
    """Percentiles for comparison columns keyed by table column id."""
    mode = normalize_value_mode(value_mode)
    settings = us.normalize(settings) if settings is not None else {}
    full_detail = frozenset(
        (banding_ctx or {}).get("full_detail_divisions")
        or settings.get("stats_full_detail_divisions")
        or []
    )
    limited = frozenset(
        (banding_ctx or {}).get("limited_divisions")
        if banding_ctx is not None
        else (limited_divisions or [])
    )
    export_level = engine_detail_level_for_player(
        player,
        full_detail_divisions=full_detail,
        limited_divisions=limited,
    )
    if banding_ctx is not None:
        threshold_overrides, metric_p0, metric_p100 = us.banding_for_value_mode(
            banding_ctx, player, mode
        )
    elif mode == "adjusted":
        threshold_overrides, metric_p0, metric_p100 = us.banding_for_value_mode(
            None, player, mode, settings=settings, limited_divisions=limited
        )
    g, cat = _resolve_category(group, category)
    out: dict[str, float | None] = {}
    if cat == "all":
        bg, bc = _band_group_cat(player, group, cat)
        if bg is None or bc is None:
            return out
        use_g = g if _bench_group_for_filter(group) else bg
        stats = stats_for_value_mode(
            scoring_stats(player),
            use_g,
            export_level=export_level,
            value_mode=mode,
        )
        out[OVERALL_COL["id"]] = overall_average_band(
            use_g,
            stats,
            threshold_overrides=threshold_overrides,
            metric_p100=metric_p100,
            metric_p0=metric_p0,
        ).get("percentile")
        for section in _avg_category_columns(g):
            col_id = section["id"]
            out[col_id] = category_average_band(
                use_g,
                section["id"],
                stats,
                threshold_overrides=threshold_overrides,
                metric_p100=metric_p100,
                metric_p0=metric_p0,
            ).get("percentile")
        return out
    bg, bc = _band_group_cat(player, group, cat)
    if bg is None or bc is None:
        return out
    use_g, use_c = (g, cat) if _bench_group_for_filter(group) else (bg, bc)
    stats = stats_for_value_mode(
        scoring_stats(player),
        use_g,
        export_level=export_level,
        value_mode=mode,
    )
    out[CATEGORY_AVG_COL["id"]] = category_average_band(
        use_g,
        use_c,
        stats,
        threshold_overrides=threshold_overrides,
        metric_p100=metric_p100,
        metric_p0=metric_p0,
    ).get("percentile")
    for mid in metrics_for(g, cat, threshold_overrides):
        abbr = metric_defs()[mid]["abbr"]
        if mid not in metrics_for(use_g, use_c, threshold_overrides):
            continue
        out[abbr] = band_metric(
            use_g,
            use_c,
            mid,
            stats.get(mid),
            threshold_overrides=threshold_overrides,
            metric_p100=metric_p100,
            metric_p0=metric_p0,
        ).get("percentile")
    return out


def _set_sort_value(row: dict, col_id: str, value: float | None) -> None:
    if value is None:
        return
    try:
        row[_sort_value_id(col_id)] = float(value)
    except (TypeError, ValueError):
        return


def _build_rows(
    players,
    *,
    group,
    category,
    minutes_required,
    threshold_overrides=None,
    settings=None,
    metric_p100=None,
    metric_p0=None,
    limited_divisions: set[str] | frozenset[str] | list[str] | None = None,
    banding_ctx=None,
    value_mode: str = "raw",
    banding_full_detail: set[str] | frozenset[str] | list[str] | None = None,
    banding_limited: set[str] | frozenset[str] | list[str] | None = None,
    finance_available: bool = True,
) -> list[dict]:
    settings = us.normalize(settings)
    salary_period = us.salary_period(settings)
    identity_cols = us.with_shortlist_finance_columns(
        list(us.shortlist_columns_for("player_stats", settings)),
        settings,
        page="player_stats",
        available=finance_available,
    )
    include_status = any(
        isinstance(p, dict) and p.get("multi_year_status") for p in (players or [])
    )
    highlight_source = has_scouting_rows(players)
    if include_status and "Status" not in identity_cols:
        if "Name" in identity_cols:
            identity_cols.insert(identity_cols.index("Name") + 1, "Status")
        else:
            identity_cols.insert(0, "Status")
    g, cat = _resolve_category(group, category)
    metric_ids = (
        [] if cat == "all" else metrics_for(g, cat, threshold_overrides)
    )
    avg_cats = _avg_category_columns(g) if cat == "all" else []
    # Division / percentile cell stripes follow the page Inactive column when the
    # detail-level map is active; otherwise fall back to export limited-tracking.
    stripe_limited = set(
        banding_limited if banding_limited is not None else (limited_divisions or [])
    )
    full_detail = frozenset(
        banding_full_detail
        if banding_full_detail is not None
        else (settings.get("stats_full_detail_divisions") or [])
    )
    limited = frozenset(stripe_limited)
    mode = normalize_value_mode(value_mode)
    rows = []
    for p in players:
        if banding_ctx is not None:
            threshold_overrides, metric_p0, metric_p100 = us.banding_for_value_mode(
                banding_ctx, p, mode
            )
        elif mode == "adjusted":
            threshold_overrides, metric_p0, metric_p100 = us.banding_for_value_mode(
                None,
                p,
                mode,
                settings=settings,
                limited_divisions=limited,
            )
        if not _player_matches_pos_filter(p, group):
            continue
        status = minutes_status(p.get("minutes"), minutes_required)
        mins = p.get("minutes")
        mins_text = "—" if mins is None else f"{mins:.0f}"
        row = _identity_cells(
            p,
            identity_cols,
            limited_divisions=stripe_limited,
            highlight_source=highlight_source,
            salary_period=salary_period,
        )
        row["Minutes"] = _colored_cell(mins_text, minutes_color(status))
        pkey = player_key(p)
        row["_key"] = pkey
        export_level = engine_detail_level_for_player(
            p,
            full_detail_divisions=full_detail,
            limited_divisions=limited,
        )
        bg, bc = _band_group_cat(p, group, cat)
        if cat == "all":
            if bg is None or bc is None:
                row[OVERALL_COL["id"]] = _percentile_cell(
                    {"percentile": None, "color": None}
                )
                for section in avg_cats:
                    row[section["id"]] = _percentile_cell(
                        {"percentile": None, "color": None}
                    )
                rows.append(row)
                continue
            use_g = g if _bench_group_for_filter(group) else bg
            stats = stats_for_value_mode(
                scoring_stats(p),
                use_g,
                export_level=export_level,
                value_mode=mode,
            )
            overall_band = overall_average_band(
                use_g,
                stats,
                threshold_overrides=threshold_overrides,
                metric_p100=metric_p100,
                metric_p0=metric_p0,
            )
            row[OVERALL_COL["id"]] = _percentile_cell(overall_band)
            _set_sort_value(row, OVERALL_COL["id"], overall_band.get("percentile"))
            for section in avg_cats:
                col_id = section["id"]
                band = category_average_band(
                    use_g,
                    section["id"],
                    stats,
                    threshold_overrides=threshold_overrides,
                    metric_p100=metric_p100,
                    metric_p0=metric_p0,
                )
                row[col_id] = _percentile_cell(band)
                _set_sort_value(row, col_id, band.get("percentile"))
            rows.append(row)
            continue
        # Single category: avg percentile, then individual metrics.
        if bg is None or bc is None:
            row[CATEGORY_AVG_COL["id"]] = _percentile_cell(
                {"percentile": None, "color": None}
            )
            for mid in metric_ids:
                abbr = metric_defs()[mid]["abbr"]
                row[abbr] = "—"
            rows.append(row)
            continue
        use_g, use_c = (g, cat) if _bench_group_for_filter(group) else (bg, bc)
        stats = stats_for_value_mode(
            scoring_stats(p),
            use_g,
            export_level=export_level,
            value_mode=mode,
        )
        cat_band = category_average_band(
            use_g,
            use_c,
            stats,
            threshold_overrides=threshold_overrides,
            metric_p100=metric_p100,
            metric_p0=metric_p0,
        )
        row[CATEGORY_AVG_COL["id"]] = _percentile_cell(cat_band)
        _set_sort_value(row, CATEGORY_AVG_COL["id"], cat_band.get("percentile"))
        for mid in metric_ids:
            abbr = metric_defs()[mid]["abbr"]
            if mid not in metrics_for(use_g, use_c, threshold_overrides):
                row[abbr] = "—"
                continue
            if metric_is_unavailable(p, mid):
                row[abbr] = (
                    '<span class="st-pct-cell is-unavailable" title="Not tracked in this league">'
                    "N/A</span>"
                )
                continue
            band = band_metric(
                use_g,
                use_c,
                mid,
                stats.get(mid),
                threshold_overrides=threshold_overrides,
                metric_p100=metric_p100,
                metric_p0=metric_p0,
            )
            row[abbr] = _metric_cell(band)
            _set_sort_value(row, abbr, band.get("value"))
        rows.append(row)
    return rows


EVAL_GROUPS = tuple((key, label) for key, label, _css in POS_GROUPS if key != "all")
EVAL_GROUPS_GK = tuple((key, label) for key, label in EVAL_GROUPS if key == "gk")
EVAL_GROUPS_OUTFIELD = tuple((key, label) for key, label in EVAL_GROUPS if key != "gk")


def _eval_groups_for_player(player: dict | None) -> tuple[tuple[str, str], ...]:
    pg = (player or {}).get("pos_group") or "mid"
    return EVAL_GROUPS_GK if is_gk_group(pg) else EVAL_GROUPS_OUTFIELD


def _normalize_eval_group(
    group: str | None,
    fallback: str | None = "mid",
    *,
    player: dict | None = None,
) -> str:
    options = _eval_groups_for_player(player) if player is not None else EVAL_GROUPS
    allowed = {key for key, _ in options}
    default = fallback or (options[0][0] if options else "mid")
    if default not in allowed:
        default = next(iter(allowed), "mid")
    g = group or default
    return g if g in allowed else default


def _player_modal_body(
    player: dict,
    minutes_required: float,
    *,
    view: str = "bars",
    eval_group: str | None = None,
    theme: str | None = "dark",
    threshold_overrides=None,
    settings=None,
    metric_p100=None,
    metric_p0=None,
    limited_divisions: set[str] | frozenset[str] | list[str] | None = None,
    stripe_limited: set[str] | frozenset[str] | list[str] | None = None,
    banding_ctx=None,
    value_mode: str = "raw",
    pct_basis: str | None = None,
) -> html.Div:
    """Player Stats modal — thin wrapper around the shared builder."""
    from components.multi_year_ui import normalize_pct_basis
    from components.player_detail import build_player_modal_body

    return build_player_modal_body(
        player,
        settings,
        id_prefix="st",
        theme=theme,
        mode="stats",
        show_stats_controls=True,
        stats_view=view,
        eval_group=eval_group,
        stats_player=player,
        limited_divisions=limited_divisions,
        stripe_limited=stripe_limited,
        banding_ctx=banding_ctx,
        value_mode=value_mode,
        minutes_required=minutes_required,
        always_minutes_styles=True,
        identity_fields_page="player_stats",
        upload_has_stats=True,
        pct_basis=normalize_pct_basis(pct_basis),
    )


DIVISION_TIER_OPTIONS = [
    {"label": "All", "value": "all"},
    {"label": "Professional", "value": "pro"},
    {"label": "Top tier", "value": "top"},
]

LIMITED_DATA_LEAGUES_FILTER_TIP = (
    "Some Football Manager leagues do not collect advanced match stats "
    "(e.g. key passes, interceptions, progressive passes, clearances). "
    "Moneyball exports fill those columns with zeros, so this app flags "
    "those divisions with a striped Division cell, stripes stat metric "
    "cells for the same players, and excludes unavailable metrics from "
    "percentile averages. On includes players from those leagues; off "
    "hides them."
)


def _passes_division_tier(player: dict, division_tier: str | None) -> bool:
    """``pro`` keeps top + professional; ``top`` keeps top flight only."""
    mode = (division_tier or "all").strip().lower()
    if mode in ("", "all"):
        return True
    tier = classify_division(player.get("division"), player.get("based_in"))
    if mode == "top":
        return tier == "top"
    if mode == "pro":
        return tier in ("top", "pro")
    return True


def _filter_players(
    players,
    *,
    pos,
    search,
    max_age,
    minutes_match,
    minutes_required,
    foot,
    foot_thresholds,
    division_tier="all",
    include_incomplete=True,
    limited_divisions=None,
    archetype_keys=None,
):
    q = (search or "").strip().casefold()
    max_age = 99 if max_age is None else int(max_age)
    limited = limited_divisions or ()
    from scoring.stats_scorer import player_key as stats_player_key

    out = []
    for p in players:
        if not _player_matches_pos_filter(p, pos):
            continue
        if not _passes_division_tier(p, division_tier):
            continue
        if not include_incomplete and division_has_limited_tracking(
            p.get("division"), limited
        ):
            continue
        if archetype_keys is not None:
            key = str(stats_player_key(p) or "").strip()
            if key not in archetype_keys:
                continue
        if q:
            blob = " ".join(
                str(p.get(k) or "")
                for k in ("name", "club", "position", "best_pos", "division")
            ).casefold()
            if q not in blob:
                continue
        if max_age < 99 and to_int(p.get("age")) > max_age:
            continue
        status = minutes_status(p.get("minutes"), minutes_required)
        if not passes_minutes_filter(status, minutes_match or "any"):
            continue
        row = {
            "Left Foot": p.get("left_foot") or "",
            "Right Foot": p.get("right_foot") or "",
        }
        if foot and not foot_match(row, foot, foot_thresholds):
            continue
        out.append(p)
    return out


def layout(**_kwargs):
    settings = us.load()
    mins_req = us.default_minutes_required(settings)
    foot_thresholds = settings["foot_thresholds"]
    return html.Div(
        [
            dcc.Interval(id="st-hydrate-tick", interval=50, max_intervals=1),
            dcc.Store(id="st-persist-boot"),
            dcc.Store(id="st-hydrated", data=False),
            dcc.Store(id="st-pos", data="all"),
            dcc.Store(id="st-category", data="all"),
            dcc.Store(id="st-foot", data=""),
            dcc.Store(id="st-marked", data=[]),
            dcc.Store(id="st-sort-memory", data=None),
            dcc.Store(id="st-player-key", data=None),
            dcc.Store(id="st-modal-pct-basis", data="current"),
            dcc.Store(id="st-player-view", data="bars", storage_type="local"),
            dcc.Store(id="st-player-group", data="mid"),
            dcc.Store(id="st-compare-keys", data=None),
            dcc.Store(id="st-compare-view", data="bars", storage_type="local"),
            dcc.Store(id="st-compare-group", data="mid"),
            dcc.Store(id="st-detail-level-map", data=None, storage_type="session"),
            dcc.Store(id="st-detail-level-drop", data=None),
            pattern_matching_stubs(
                "st",
                [
                    {"type": "pos", "key": "_"},
                    {"type": "cat", "key": "_"},
                    {"type": "foot", "foot": "_"},
                    {"type": "archetype", "id": "_"},
                    {"type": "archetype-pct-basis", "view": "_"},
                    {"type": "player-view", "view": "_"},
                    {"type": "player-group", "group": "_"},
                    {"type": "compare-view", "view": "_"},
                    {"type": "compare-group", "group": "_"},
                    {"type": "modal-pct-basis", "view": "_"},
                ],
            ),
            upload_card(
                "st",
                "1. Saved statistics export",
                header_tip=(
                    f"Use a saved Moneyball statistics export. Benchmarks: {benchmarks()['name']}. "
                    f"{LIMITED_TRACKING_HINT}"
                ),
                header_help_id="st-help-upload",
                library_page="stats",
                library_only=True,
                secondary="scouting",
                card_id="st-upload-card",
                class_name="mb-3 rs-section-card rs-next-step",
            ),
            workflow_gate(
                "st-need-export",
                "Load a saved statistics export",
                "Choose a squad file above. The shortlist opens after that.",
                hidden=False,
            ),
            html.Div(
                [
                    dbc.Card(
                        [
                            section_card_header("2. Shortlist"),
                            dbc.CardBody(
                                [
                                    player_filters_host(prefix="st", stacked=True),
                                    html.Div(
                                        [
                                            html.Div(
                                                [
                                                    html.Label("Search", className="rs-field-label"),
                                                    dmc.TextInput(
                                                        id="st-search",
                                                        placeholder="Name, club, position",
                                                    ),
                                                ],
                                                className="rs-filter-search",
                                            ),
                                            html.Div(
                                                [
                                                    html.Label("Max age", className="rs-field-label"),
                                                    dmc.Select(
                                                        id="st-age",
                                                        data=us.age_options(settings),
                                                        value="99",
                                                        clearable=False,
                                                        searchable=False,
                                                    ),
                                                ],
                                                className="rs-filter-age",
                                            ),
                                            archetype_filter_control(prefix="st"),
                                            html.Div(
                                                [
                                                    html.Div(
                                                        [
                                                            html.Label(
                                                                "Division",
                                                                className="rs-field-label",
                                                            ),
                                                            *_help_icon(
                                                                "All leagues, professional only "
                                                                "(top tier + lower pro), or top "
                                                                "tier alone. Division cells: "
                                                                "green = top, yellow = pro, "
                                                                "red = semi-pro / amateur; "
                                                                "striped = limited advanced "
                                                                "match stats in FM.",
                                                                "st-help-division",
                                                            ),
                                                        ],
                                                        className="rs-field-label-row",
                                                    ),
                                                    html.Div(
                                                        [
                                                            dmc.Select(
                                                                id="st-division-tier",
                                                                data=DIVISION_TIER_OPTIONS,
                                                                value="all",
                                                                clearable=False,
                                                                searchable=False,
                                                            ),
                                                            html.Div(
                                                                [
                                                                    dmc.Switch(
                                                                        id="st-include-incomplete",
                                                                        label="Include limited data leagues",
                                                                        checked=True,
                                                                        className="st-filter-incomplete-switch",
                                                                    ),
                                                                    *_help_icon(
                                                                        LIMITED_DATA_LEAGUES_FILTER_TIP,
                                                                        "st-help-incomplete",
                                                                    ),
                                                                ],
                                                                className="st-filter-incomplete-wrap",
                                                            ),
                                                        ],
                                                        className="st-division-fields",
                                                    ),
                                                ],
                                                className="st-filter-division",
                                            ),
                                            html.Div(
                                                [
                                                    html.Div(
                                                        [
                                                            html.Label(
                                                                "Minutes",
                                                                className="rs-field-label",
                                                            ),
                                                            *_help_icon(
                                                                f"Default requirement {mins_req} min. "
                                                                "Green=meet, yellow=≥half, red=below half.",
                                                                "st-help-minutes",
                                                            ),
                                                        ],
                                                        className="rs-field-label-row",
                                                    ),
                                                    html.Div(
                                                        [
                                                            dmc.NumberInput(
                                                                id="st-minutes-required",
                                                                value=mins_req,
                                                                min=0,
                                                                max=20000,
                                                                step=90,
                                                            ),
                                                            dmc.Select(
                                                                id="st-minutes-match",
                                                                data=[
                                                                    {
                                                                        "label": "Any",
                                                                        "value": "any",
                                                                    },
                                                                    {
                                                                        "label": "Half or more",
                                                                        "value": "half",
                                                                    },
                                                                    {
                                                                        "label": "Meets requirements",
                                                                        "value": "meet",
                                                                    },
                                                                ],
                                                                value="any",
                                                                clearable=False,
                                                                searchable=False,
                                                            ),
                                                        ],
                                                        className="st-minutes-fields",
                                                    ),
                                                ],
                                                className="st-filter-minutes",
                                            ),
                                            html.Div(
                                                [
                                                    html.Div(
                                                        [
                                                            html.Label(
                                                                "Values",
                                                                className="rs-field-label",
                                                            ),
                                                            *_help_icon(
                                                                VALUE_MODE_TIP,
                                                                "st-help-value-mode",
                                                            ),
                                                        ],
                                                        className="rs-field-label-row",
                                                    ),
                                                    dmc.SegmentedControl(
                                                        id="st-value-mode",
                                                        data=[
                                                            {
                                                                "label": "Raw",
                                                                "value": "raw",
                                                            },
                                                            {
                                                                "label": "Adjusted",
                                                                "value": "adjusted",
                                                            },
                                                        ],
                                                        value="raw",
                                                        className="st-value-mode-control",
                                                    ),
                                                ],
                                                className="st-filter-value-mode",
                                            ),
                                            html.Div(
                                                [
                                                    html.Label(
                                                        "Finance",
                                                        className="rs-field-label",
                                                    ),
                                                    dmc.Switch(
                                                        id="st-show-finance",
                                                        label="Show Value / Wage",
                                                        checked=us.shortlist_show_finance(
                                                            settings,
                                                            page="player_stats",
                                                        ),
                                                        className="st-show-finance-switch",
                                                    ),
                                                ],
                                                id="st-filter-finance",
                                                className="st-filter-finance",
                                                hidden=True,
                                            ),
                                        ],
                                        className="rs-shortlist-filters-row",
                                    ),
                                    html.Div(
                                        id="st-detail-levels",
                                        className="st-detail-levels-wrap",
                                    ),
                                    html.Div(
                                        id="st-source-legend",
                                        className="rs-source-legend",
                                    ),
                                    player_data_table(
                                        prefix="st",
                                        columns=_table_columns("all", "all", settings=settings),
                                        page_size=us.page_size(settings),
                                        style_cell_props=style_cell(text_align="center"),
                                        style_cell_conditional_rules=style_cell_conditional()
                                        + _KEY_COLUMN_HIDE,
                                        style_header_props=style_header(),
                                        style_header_conditional_rules=style_header_conditional(
                                            extra=_avg_header_styles() + _KEY_COLUMN_HIDE
                                        ),
                                        style_data_conditional_rules=_table_base_styles("dark"),
                                        css=_table_css(),
                                        shell_class_name="rs-table-shell mt-2",
                                    ),
                                    table_caption_row(
                                        prefix="st",
                                        clear_button_id="st-clear-marks",
                                        settings=settings,
                                        extra_actions=[
                                            dmc.Button(
                                                "Compare marked",
                                                id="st-compare-btn",
                                                size="sm",
                                                variant="light",
                                                n_clicks=0,
                                                disabled=True,
                                                className="st-compare-btn",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        id="st-compare-status",
                                        className="st-compare-status-wrap",
                                    ),
                                ]
                            ),
                        ],
                        className="mb-3 rs-section-card",
                    ),
                    shortlist_busy_overlay("st"),
                ],
                id="st-main",
                className="rs-shortlist-busy-host",
                hidden=True,
            ),
            player_modal(prefix="st"),
            stats_compare_modal(prefix="st"),
        ],
        className="rs-page st-page",
    )


@callback(
    Output("st-upload-card", "className"),
    Output("st-need-export", "hidden"),
    Input("st-parsed", "data"),
    Input("st-hydrate-tick", "n_intervals"),
)
def reveal_stats_flow(parsed, _tick):
    has_export = bool(parsed_players(parsed))
    card = "mb-3 rs-section-card"
    if not has_export:
        card += " rs-next-step"
    return card, has_export


@callback(
    Output("st-parsed", "data", allow_duplicate=True),
    Output("st-parsed-scouting", "data", allow_duplicate=True),
    Input("st-parsed", "data"),
    Input("st-parsed-scouting", "data"),
    prevent_initial_call=True,
)
def slim_st_parsed_stores(parsed, scout_parsed):
    """One-shot: strip growth maps from already-loaded stats session stores."""
    from components.scouting_shell import slim_parsed_store_if_needed

    slim_main = slim_parsed_store_if_needed(parsed)
    slim_scout = slim_parsed_store_if_needed(scout_parsed)
    if slim_main is None and slim_scout is None:
        return no_update, no_update
    return (
        slim_main if slim_main is not None else no_update,
        slim_scout if slim_scout is not None else no_update,
    )


@callback(
    Output("st-detail-level-map", "data"),
    Input("st-parsed", "data"),
    Input("st-parsed-scouting", "data"),
    Input("st-data-rev", "data"),
    Input("ui-settings", "data"),
    Input("st-detail-level-drop", "data"),
    State("st-detail-level-map", "data"),
)
def sync_detail_level_map(parsed, scout_parsed, _data_rev, settings, drop, current_map):
    players, limited = _merge_export_players(parsed, scout_parsed)
    settings = us.normalize(settings)
    if not players:
        return None
    file_id = _parsed_file_id(parsed)
    triggered = ctx.triggered_id
    if triggered == "st-detail-level-drop" and isinstance(current_map, dict):
        updated = _apply_detail_level_drop(current_map, drop)
        return updated if updated is not None else no_update
    return _sync_detail_level_map(
        current_map,
        file_id=file_id,
        settings=settings,
        players=players,
        limited_divisions=limited,
    )


@callback(
    Output("st-detail-levels", "children"),
    Input("st-detail-level-map", "data"),
    Input("st-parsed", "data"),
    Input("st-parsed-scouting", "data"),
    Input("st-data-rev", "data"),
)
def refresh_detail_levels(detail_map, parsed, scout_parsed, _data_rev):
    players, _limited = _merge_export_players(parsed, scout_parsed)
    if not players:
        return None
    assignments = _normalize_detail_assignments((detail_map or {}).get("assignments"))
    if not assignments:
        return None
    return _detail_levels_section(players, assignments=assignments)


@callback(
    Output("st-category", "data"),
    Input({"type": "st-cat", "key": ALL}, "n_clicks"),
    Input("st-pos", "data"),
    State("st-category", "data"),
    prevent_initial_call=True,
)
def set_category(n_clicks, pos, current):
    triggered = ctx.triggered_id
    if triggered == "st-pos" or (
        isinstance(triggered, dict) and triggered.get("type") == "st-pos"
    ):
        _g, cat = _resolve_category(pos or "all", current or "")
        return cat
    if not isinstance(triggered, dict) or not _clicked(n_clicks):
        return no_update
    key = triggered.get("key") or current or ""
    if key == "_":
        return no_update
    _g, cat = _resolve_category(pos or "all", key)
    return cat


@callback(
    Output("st-age", "data"),
    Output("st-age", "value", allow_duplicate=True),
    Input("ui-settings", "data"),
    State("st-age", "value"),
    prevent_initial_call="initial_duplicate",
)
def apply_stats_settings(settings, age):
    settings = us.normalize(settings)
    ages = us.age_options(settings)
    return ages, us.clamp_choice(age, ages, "99")


@callback(
    Output("st-page-size", "data"),
    Output("st-page-size", "value"),
    Output("st-minutes-required", "value"),
    Input("ui-settings", "data"),
    State("st-page-size", "value"),
    State("st-minutes-required", "value"),
)
def sync_st_controls_from_settings(settings, page_size, minutes_required):
    from components.player_table import default_page_size_value, page_size_select_data

    settings = us.normalize(settings)
    size_data = page_size_select_data(settings)
    default_size = default_page_size_value(settings)
    default_mins = us.default_minutes_required(settings)
    return (
        size_data,
        us.clamp_choice(page_size, size_data, default_size),
        minutes_required if minutes_required is not None else default_mins,
    )


@callback(
    Output("st-filter-finance", "hidden"),
    Output("st-show-finance", "checked"),
    Input("st-parsed", "data"),
    Input("ui-settings", "data"),
)
def sync_st_show_finance_controls(parsed, settings):
    available = _squad_has_shortlist_finance(parsed)
    if not available:
        return True, no_update
    return False, us.shortlist_show_finance(settings, page="player_stats")


@callback(
    Output("ui-settings", "data", allow_duplicate=True),
    Input("st-show-finance", "checked"),
    State("ui-settings", "data"),
    State("st-parsed", "data"),
    prevent_initial_call=True,
)
def persist_st_show_finance(checked, settings, parsed):
    if not _squad_has_shortlist_finance(parsed):
        return no_update
    enabled = bool(checked)
    if enabled == us.shortlist_show_finance(settings, page="player_stats"):
        return no_update
    return us.set_shortlist_show_finance("player_stats", enabled)


@callback(
    Output("st-source-legend", "children"),
    Input("st-parsed", "data"),
    Input("st-parsed-scouting", "data"),
)
def sync_st_source_legend(parsed, scout_parsed):
    players, _ = _merge_export_players(parsed, scout_parsed)
    return export_source_legend(active=has_scouting_rows(players)) or []


@callback(
    Output("st-filters", "children"),
    Output("st-table", "columns"),
    Output("st-table", "data"),
    Output("st-table", "tooltip_header"),
    Output("st-table", "tooltip_data"),
    Output("st-table", "style_data_conditional"),
    Output("st-table", "page_size"),
    Output("st-table", "page_current"),
    Output("st-table", "selected_row_ids"),
    Output("st-table", "sort_by"),
    Output("st-sort-memory", "data"),
    Output("st-table-caption", "children"),
    Output("st-clear-marks", "disabled"),
    Input("st-parsed", "data"),
    Input("st-data-rev", "data"),
    Input("st-pos", "data"),
    Input("st-category", "data"),
    Input("st-search", "value"),
    Input("st-age", "value"),
    Input("st-minutes-match", "value"),
    Input("st-minutes-required", "value"),
    Input("st-foot", "data"),
    Input("st-division-tier", "value"),
    Input("st-include-incomplete", "checked"),
    Input("st-value-mode", "value"),
    Input("st-page-size", "value"),
    Input("st-marked", "data"),
    Input("st-table", "sort_by"),
    Input("st-archetypes", "data"),
    Input("st-archetype-pct-basis", "data"),
    Input("ui-settings", "data"),
    Input("theme", "data"),
    Input("st-parsed-scouting", "data"),
    Input("st-detail-level-map", "data"),
    State("st-sort-memory", "data"),
)
def refresh_table(
    parsed,
    data_rev,
    pos,
    category,
    search,
    max_age,
    minutes_match,
    minutes_required,
    foot,
    division_tier,
    include_incomplete,
    value_mode,
    page_size,
    marked,
    sort_by,
    archetypes,
    archetype_pct_basis,
    settings,
    theme,
    scout_parsed,
    detail_map,
    sort_memory,
):
    players, limited_divisions = _merge_export_players(parsed, scout_parsed)
    pos = pos or "all"
    settings = us.normalize(settings)
    band_settings, band_limited = _banding_settings_and_limited(
        settings, limited_divisions, detail_map
    )
    minutes_required = float(
        minutes_required
        if minutes_required is not None
        else us.default_minutes_required(settings)
    )
    g, category = _resolve_category(pos, category or "")
    thresh = _default_threshold_tree(band_settings)
    banding_ctx = us.build_stats_banding_context(
        band_settings,
        players,
        limited_divisions=band_limited,
        min_minutes=minutes_required,
    )
    from scoring.player_archetypes import matching_archetype_keys

    archetype_keys = matching_archetype_keys(
        players,
        archetypes,
        settings=band_settings,
        banding_ctx=banding_ctx,
        limited_divisions=band_limited,
        value_mode=value_mode,
        pct_basis=archetype_pct_basis if archetype_pct_basis is not None else "multiyear",
    )

    filtered = _filter_players(
        players,
        pos=pos,
        search=search,
        max_age=max_age,
        minutes_match=minutes_match,
        minutes_required=minutes_required,
        foot=foot or "",
        foot_thresholds=settings["foot_thresholds"],
        division_tier=division_tier or "all",
        include_incomplete=include_incomplete is not False,
        limited_divisions=limited_divisions,
        archetype_keys=archetype_keys,
    )
    finance_available = _squad_has_shortlist_finance(parsed)
    rows = _build_rows(
        filtered,
        group=pos,
        category=category,
        minutes_required=minutes_required,
        threshold_overrides=thresh,
        settings=band_settings,
        limited_divisions=limited_divisions,
        banding_ctx=banding_ctx,
        value_mode=value_mode,
        banding_full_detail=band_settings.get("stats_full_detail_divisions"),
        banding_limited=band_limited,
        finance_available=finance_available,
    )
    cols = _table_columns(
        pos,
        category,
        thresh,
        settings=settings,
        include_status=any(
            isinstance(p, dict) and p.get("multi_year_status") for p in filtered
        ),
        highlight_source=has_scouting_rows(filtered),
        finance_available=finance_available,
    )
    col_ids = {c["id"] for c in cols}
    sort_by = _coerce_sort_by(
        sort_by,
        category,
        col_ids,
        triggered_id=ctx.triggered_id,
        previous=sort_memory,
    )
    _sort_table_rows(rows, sort_by)
    header_tips = _header_tooltips(pos, category, thresh, settings=settings)
    col_ids = [c["id"] for c in cols]
    injury_by_key = {
        player_key(p): p
        for p in filtered
        if player_key(p)
    }
    table_rows = []
    tooltip_data = []
    for row in rows:
        item = {col: row.get(col, "—") for col in col_ids}
        item["DivisionTier"] = row.get("DivisionTier") or ""
        item["DivisionLimited"] = row.get("DivisionLimited") or "no"
        item["based_in"] = row.get("based_in") or row.get("Based In") or ""
        item["Based In"] = item["based_in"]
        item["PersonalityTier"] = row.get("PersonalityTier") or ""
        item["_export_source"] = row.get("_export_source") or SOURCE_SQUAD
        item["_source_file_id"] = str(row.get("_source_file_id") or "").strip()
        key = str(row.get("_key") or "").strip()
        if key:
            item["id"] = key  # DataTable row id (stable across refreshes)
            item["_key"] = key
        table_rows.append(item)
        tip_row = injury_tooltip_entry(row=injury_by_key.get(key))
        tip_row.update(division_tooltip_entry(row=item))
        tip_row.update(nation_tooltip_entry(row=row))
        tip_row.update(
            finance_tooltip_entry(row, salary_period=us.salary_period(settings))
        )
        tooltip_data.append(tip_row)
    marked_set = set(marked or [])
    selected_ids = [row["id"] for row in table_rows if row.get("id") in marked_set]
    page_size_i = int(page_size or 50)
    style_data = _table_base_styles(theme, settings)

    caption = f"{len(rows):,} players"
    if marked_set:
        caption += f" · {len(marked_set)} marked"

    foot_filter = foot or ""
    triggered = {
        (t.get("prop_id") or "").split(".")[0]
        for t in (ctx.triggered or [])
        if t.get("prop_id")
    }
    # Updating `data` resets DataTable selection and re-fires selected_rows as [],
    # which clears marks. When *only* marks changed, leave the row data alone.
    # If parsed/data-rev also fired (replace/upload), always rebuild the shortlist.
    if triggered == {"st-marked"}:
        return (
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            caption,
            not bool(marked_set),
        )
    reset_page = bool(
        triggered & {"st-parsed", "st-parsed-scouting", "st-data-rev"}
    )
    return (
        _filters_bar(
            players,
            pos=pos,
            category=category,
            foot=foot_filter,
            foot_thresholds=settings["foot_thresholds"],
        ),
        cols,
        table_rows,
        header_tips,
        tooltip_data,
        style_data,
        page_size_i,
        0 if reset_page else no_update,
        selected_ids,
        sort_by,
        sort_by,
        caption,
        not bool(marked_set),
    )


@callback(
    Output("st-player-modal", "is_open"),
    Output("st-player-modal-title", "children"),
    Output("st-player-modal-body", "children"),
    Output("st-player-key", "data"),
    Output("st-player-group", "data"),
    Output("st-table", "active_cell"),
    Output("st-modal-pct-basis", "data", allow_duplicate=True),
    Input("st-table", "active_cell"),
    Input("st-player-modal", "is_open"),
    Input("st-player-modal-close", "n_clicks"),
    State("st-table", "derived_viewport_data"),
    State("st-parsed", "data"),
    State("st-parsed-scouting", "data"),
    State("st-minutes-required", "value"),
    State("theme", "data"),
    State("st-player-view", "data"),
    State("ui-settings", "data"),
    State("st-value-mode", "value"),
    State("st-detail-level-map", "data"),
    prevent_initial_call=True,
)
def open_player(
    active_cell,
    is_open,
    _close,
    viewport,
    parsed,
    scout_parsed,
    minutes_required,
    theme,
    view,
    settings,
    value_mode,
    detail_map,
):
    triggered = ctx.triggered_id
    if triggered == "st-player-modal":
        # Backdrop / Escape / header X — clear active_cell so the same name can reopen.
        if not is_open:
            return False, no_update, no_update, None, "mid", None, no_update
        return (
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
        )
    if triggered == "st-player-modal-close":
        return False, no_update, no_update, None, "mid", None, no_update
    if not active_cell or active_cell.get("column_id") != "Name":
        return (
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
        )
    rows = viewport or []
    idx = active_cell.get("row")
    if idx is None or idx >= len(rows):
        return (
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
            no_update,
        )
    key = _row_mark_key(rows[idx])
    players, export_limited = _merge_export_players(parsed, scout_parsed)
    player = next((p for p in players if player_key(p) == key), None)
    view = _normalize_player_view(view)
    if not player:
        return True, "Player", html.Div("Player not found."), None, "mid", None, "current"
    settings = us.normalize(settings)
    minutes_required = float(
        minutes_required
        if minutes_required is not None
        else us.default_minutes_required(settings)
    )
    eval_group = _normalize_eval_group(player.get("pos_group"), "mid", player=player)
    band_settings, band_limited, _export_limited, banding_ctx = _page_banding_bundle(
        parsed,
        players,
        settings,
        detail_map,
        minutes_required,
        export_limited=export_limited,
    )
    return (
        True,
        player.get("name"),
        _player_modal_body(
            player,
            minutes_required,
            view=view,
            eval_group=eval_group,
            theme=theme,
            settings=band_settings,
            limited_divisions=band_limited,
            stripe_limited=band_limited,
            banding_ctx=banding_ctx,
            value_mode=value_mode,
            pct_basis="current",
        ),
        key,
        eval_group,
        None,
        "current",
    )


@callback(
    Output("st-player-view", "data", allow_duplicate=True),
    Output("st-player-modal-body", "children", allow_duplicate=True),
    Input({"type": "st-player-view", "view": ALL}, "n_clicks"),
    State("st-player-view", "data"),
    State("st-player-group", "data"),
    State("st-player-key", "data"),
    State("st-parsed", "data"),
    State("st-parsed-scouting", "data"),
    State("st-minutes-required", "value"),
    State("theme", "data"),
    State("ui-settings", "data"),
    State("st-value-mode", "value"),
    State("st-detail-level-map", "data"),
    State("st-modal-pct-basis", "data"),
    prevent_initial_call=True,
)
def switch_player_view(
    n_clicks,
    current,
    eval_group,
    player_key_value,
    parsed,
    scout_parsed,
    minutes_required,
    theme,
    settings,
    value_mode,
    detail_map,
    pct_basis,
):
    if not ctx.triggered_id or not _clicked(n_clicks):
        return no_update, no_update
    view = ctx.triggered_id.get("view")
    if view == "_" or view not in ("values", "bars", "pizzas"):
        return no_update, no_update
    if view == current:
        return no_update, no_update
    player = _lookup_modal_player(parsed, player_key_value, scout_parsed)
    if not player:
        return view, html.Div("Player not found.")
    settings = us.normalize(settings)
    players, export_limited = _merge_export_players(parsed, scout_parsed)
    mins_req = float(
        minutes_required
        if minutes_required is not None
        else us.default_minutes_required(settings)
    )
    band_settings, band_limited, _export_limited, banding_ctx = _page_banding_bundle(
        parsed,
        players,
        settings,
        detail_map,
        mins_req,
        export_limited=export_limited,
    )
    return (
        view,
        _player_modal_body(
            player,
            mins_req,
            view=view,
            eval_group=eval_group,
            theme=theme,
            settings=band_settings,
            limited_divisions=band_limited,
            stripe_limited=band_limited,
            banding_ctx=banding_ctx,
            value_mode=value_mode,
            pct_basis=pct_basis,
        ),
    )


@callback(
    Output("st-player-group", "data", allow_duplicate=True),
    Output("st-player-modal-body", "children", allow_duplicate=True),
    Input({"type": "st-player-group", "group": ALL}, "n_clicks"),
    State("st-player-group", "data"),
    State("st-player-view", "data"),
    State("st-player-key", "data"),
    State("st-parsed", "data"),
    State("st-parsed-scouting", "data"),
    State("st-minutes-required", "value"),
    State("theme", "data"),
    State("ui-settings", "data"),
    State("st-value-mode", "value"),
    State("st-detail-level-map", "data"),
    State("st-modal-pct-basis", "data"),
    prevent_initial_call=True,
)
def switch_player_group(
    n_clicks,
    current,
    view,
    player_key_value,
    parsed,
    scout_parsed,
    minutes_required,
    theme,
    settings,
    value_mode,
    detail_map,
    pct_basis,
):
    if not ctx.triggered_id or not _clicked(n_clicks):
        return no_update, no_update
    group = ctx.triggered_id.get("group")
    player = _lookup_modal_player(parsed, player_key_value, scout_parsed)
    if not player:
        return no_update, no_update
    allowed = {key for key, _ in _eval_groups_for_player(player)}
    if group == "_" or group not in allowed:
        return no_update, no_update
    if group == current:
        return no_update, no_update
    settings = us.normalize(settings)
    players, export_limited = _merge_export_players(parsed, scout_parsed)
    mins_req = float(
        minutes_required
        if minutes_required is not None
        else us.default_minutes_required(settings)
    )
    band_settings, band_limited, _export_limited, banding_ctx = _page_banding_bundle(
        parsed,
        players,
        settings,
        detail_map,
        mins_req,
        export_limited=export_limited,
    )
    return (
        group,
        _player_modal_body(
            player,
            mins_req,
            view=_normalize_player_view(view),
            eval_group=group,
            theme=theme,
            settings=band_settings,
            limited_divisions=band_limited,
            stripe_limited=band_limited,
            banding_ctx=banding_ctx,
            value_mode=value_mode,
            pct_basis=pct_basis,
        ),
    )


@callback(
    Output("st-player-modal-body", "children", allow_duplicate=True),
    Input("st-value-mode", "value"),
    Input("st-detail-level-map", "data"),
    Input("st-modal-pct-basis", "data"),
    State("st-player-modal", "is_open"),
    State("st-player-key", "data"),
    State("st-player-view", "data"),
    State("st-player-group", "data"),
    State("st-parsed", "data"),
    State("st-parsed-scouting", "data"),
    State("st-minutes-required", "value"),
    State("theme", "data"),
    State("ui-settings", "data"),
    prevent_initial_call=True,
)
def refresh_player_modal_value_mode(
    value_mode,
    detail_map,
    pct_basis,
    is_open,
    player_key_value,
    view,
    eval_group,
    parsed,
    scout_parsed,
    minutes_required,
    theme,
    settings,
):
    if not is_open or not player_key_value:
        return no_update
    player = _lookup_modal_player(parsed, player_key_value, scout_parsed)
    if not player:
        return no_update
    settings = us.normalize(settings)
    players, export_limited = _merge_export_players(parsed, scout_parsed)
    mins_req = float(
        minutes_required
        if minutes_required is not None
        else us.default_minutes_required(settings)
    )
    band_settings, band_limited, _export_limited, banding_ctx = _page_banding_bundle(
        parsed,
        players,
        settings,
        detail_map,
        mins_req,
        export_limited=export_limited,
    )
    return _player_modal_body(
        player,
        mins_req,
        view=_normalize_player_view(view),
        eval_group=eval_group,
        theme=theme,
        settings=band_settings,
        limited_divisions=band_limited,
        stripe_limited=band_limited,
        banding_ctx=banding_ctx,
        value_mode=value_mode,
        pct_basis=pct_basis,
    )


@callback(
    Output("st-modal-pct-basis", "data", allow_duplicate=True),
    Input({"type": "st-modal-pct-basis", "view": ALL}, "n_clicks"),
    prevent_initial_call=True,
)
def set_stats_modal_pct_basis(n_clicks):
    from components.multi_year_ui import normalize_pct_basis

    if not ctx.triggered_id or not _clicked(n_clicks):
        return no_update
    view = (ctx.triggered_id or {}).get("view")
    if view in (None, "", "_"):
        return no_update
    return normalize_pct_basis(view)


def _build_stats_compare_body(
    player_a: dict,
    player_b: dict,
    *,
    view: str,
    eval_group: str,
    theme: str | None,
    settings: dict,
    players: list[dict],
    value_mode: str = "raw",
    detail_map=None,
    parsed=None,
) -> html.Div:
    settings = us.normalize(settings)
    mins_req = float(us.default_minutes_required(settings))
    if parsed is not None:
        band_settings, band_limited, _export_limited, banding_ctx = _page_banding_bundle(
            parsed, players, settings, detail_map, mins_req
        )
    else:
        export_limited = sorted(
            {
                str(p.get("division") or "").strip()
                for p in players
                if p.get("limited_division_tracking")
                and str(p.get("division") or "").strip() not in ("", "-", "—")
            }
        )
        band_settings, band_limited = _banding_settings_and_limited(
            settings, export_limited, detail_map
        )
        banding_ctx = us.build_stats_banding_context(
            band_settings, players, limited_divisions=band_limited
        )
    thresh_a, metric_p0_a, metric_p100_a = us.banding_for_value_mode(
        banding_ctx, player_a, value_mode
    )
    thresh_b, metric_p0_b, metric_p100_b = us.banding_for_value_mode(
        banding_ctx, player_b, value_mode
    )
    eval_group = normalize_compare_eval_group(eval_group, player_a, player_b)
    label_a = str(player_a.get("name") or "Player A")
    label_b = str(player_b.get("name") or "Player B")
    return stats_compare_body(
        player_a,
        player_b,
        label_a=label_a,
        label_b=label_b,
        view=view,
        eval_group=eval_group,
        theme=theme,
        threshold_overrides_a=thresh_a,
        threshold_overrides_b=thresh_b,
        metric_p100_a=metric_p100_a,
        metric_p0_a=metric_p0_a,
        metric_p100_b=metric_p100_b,
        metric_p0_b=metric_p0_b,
        prefix="st",
        value_mode=value_mode,
        settings=band_settings,
        limited_divisions=band_limited,
    )


@callback(
    Output("st-compare-modal", "is_open"),
    Output("st-compare-modal-title", "children"),
    Output("st-compare-modal-body", "children"),
    Output("st-compare-keys", "data"),
    Output("st-compare-group", "data", allow_duplicate=True),
    Input("st-compare-btn", "n_clicks"),
    Input("st-compare-modal", "is_open"),
    Input("st-compare-modal-close", "n_clicks"),
    State("st-marked", "data"),
    State("st-parsed", "data"),
    State("st-parsed-scouting", "data"),
    State("st-compare-view", "data"),
    State("st-compare-group", "data"),
    State("theme", "data"),
    State("ui-settings", "data"),
    State("st-value-mode", "value"),
    State("st-detail-level-map", "data"),
    prevent_initial_call=True,
)
def open_stats_compare(
    compare_clicks,
    is_open,
    _close,
    marked,
    parsed,
    scout_parsed,
    view,
    eval_group,
    theme,
    settings,
    value_mode,
    detail_map,
):
    triggered = ctx.triggered_id
    if triggered == "st-compare-modal":
        if not is_open:
            return False, no_update, no_update, None, no_update
        return no_update, no_update, no_update, no_update, no_update
    if triggered == "st-compare-modal-close":
        return False, no_update, no_update, None, no_update
    keys = [str(k) for k in (marked or []) if k]
    if len(keys) != 2:
        return no_update, no_update, no_update, no_update, no_update
    players, _limited = _merge_export_players(parsed, scout_parsed)
    player_a = next((p for p in players if player_key(p) == keys[0]), None)
    player_b = next((p for p in players if player_key(p) == keys[1]), None)
    if not player_a or not player_b:
        return (
            True,
            "Compare players",
            html.Div("One or both marked players were not found in the loaded exports."),
            keys,
            no_update,
        )
    blocked, message = compare_control_state(2, player_a=player_a, player_b=player_b)
    if blocked:
        return (no_update,) * 5
    settings = us.normalize(settings)
    eval_group = default_compare_eval_group(player_a, player_b)
    label_a = str(player_a.get("name") or "Player A")
    label_b = str(player_b.get("name") or "Player B")
    return (
        True,
        compare_title(label_a, label_b),
        _build_stats_compare_body(
            player_a,
            player_b,
            view=normalize_compare_view(view),
            eval_group=eval_group,
            theme=theme,
            settings=settings,
            players=players,
            value_mode=value_mode,
            detail_map=detail_map,
            parsed=parsed,
        ),
        keys,
        eval_group,
    )


@callback(
    Output("st-compare-view", "data", allow_duplicate=True),
    Output("st-compare-modal-body", "children", allow_duplicate=True),
    Input({"type": "st-compare-view", "view": ALL}, "n_clicks"),
    State("st-compare-view", "data"),
    State("st-compare-group", "data"),
    State("st-compare-keys", "data"),
    State("st-parsed", "data"),
    State("st-parsed-scouting", "data"),
    State("theme", "data"),
    State("ui-settings", "data"),
    State("st-value-mode", "value"),
    State("st-detail-level-map", "data"),
    prevent_initial_call=True,
)
def switch_compare_view(
    n_clicks,
    current,
    eval_group,
    compare_keys,
    parsed,
    scout_parsed,
    theme,
    settings,
    value_mode,
    detail_map,
):
    if not ctx.triggered_id or not _clicked(n_clicks):
        return no_update, no_update
    view = ctx.triggered_id.get("view")
    if view == "_" or view not in ("values", "bars"):
        return no_update, no_update
    if view == current:
        return no_update, no_update
    player_a, player_b = _lookup_compare_players(parsed, compare_keys, scout_parsed)
    if not player_a or not player_b:
        return normalize_compare_view(view), html.Div("Players not found.")
    settings = us.normalize(settings)
    return (
        normalize_compare_view(view),
        _build_stats_compare_body(
            player_a,
            player_b,
            view=view,
            eval_group=eval_group,
            theme=theme,
            settings=settings,
            players=_merge_export_players(parsed, scout_parsed)[0],
            value_mode=value_mode,
            detail_map=detail_map,
            parsed=parsed,
        ),
    )


@callback(
    Output("st-compare-group", "data", allow_duplicate=True),
    Output("st-compare-modal-body", "children", allow_duplicate=True),
    Input({"type": "st-compare-group", "group": ALL}, "n_clicks"),
    State("st-compare-group", "data"),
    State("st-compare-view", "data"),
    State("st-compare-keys", "data"),
    State("st-parsed", "data"),
    State("st-parsed-scouting", "data"),
    State("theme", "data"),
    State("ui-settings", "data"),
    State("st-value-mode", "value"),
    State("st-detail-level-map", "data"),
    prevent_initial_call=True,
)
def switch_compare_group(
    n_clicks,
    current,
    view,
    compare_keys,
    parsed,
    scout_parsed,
    theme,
    settings,
    value_mode,
    detail_map,
):
    if not ctx.triggered_id or not _clicked(n_clicks):
        return no_update, no_update
    group = ctx.triggered_id.get("group")
    if group == "_":
        return no_update, no_update
    player_a, player_b = _lookup_compare_players(parsed, compare_keys, scout_parsed)
    if not player_a or not player_b:
        return no_update, no_update
    from components.stats_compare import compare_eval_groups

    allowed = {key for key, _ in compare_eval_groups(player_a, player_b)}
    if group not in allowed:
        return no_update, no_update
    if group == current:
        return no_update, no_update
    settings = us.normalize(settings)
    return (
        group,
        _build_stats_compare_body(
            player_a,
            player_b,
            view=normalize_compare_view(view),
            eval_group=group,
            theme=theme,
            settings=settings,
            players=_merge_export_players(parsed, scout_parsed)[0],
            value_mode=value_mode,
            detail_map=detail_map,
            parsed=parsed,
        ),
    )


@callback(
    Output("st-compare-modal-body", "children", allow_duplicate=True),
    Input("st-value-mode", "value"),
    Input("st-detail-level-map", "data"),
    State("st-compare-modal", "is_open"),
    State("st-compare-keys", "data"),
    State("st-compare-view", "data"),
    State("st-compare-group", "data"),
    State("st-parsed", "data"),
    State("st-parsed-scouting", "data"),
    State("theme", "data"),
    State("ui-settings", "data"),
    prevent_initial_call=True,
)
def refresh_compare_modal_value_mode(
    value_mode,
    detail_map,
    is_open,
    compare_keys,
    view,
    eval_group,
    parsed,
    scout_parsed,
    theme,
    settings,
):
    if not is_open:
        return no_update
    player_a, player_b = _lookup_compare_players(parsed, compare_keys, scout_parsed)
    if not player_a or not player_b:
        return no_update
    settings = us.normalize(settings)
    return _build_stats_compare_body(
        player_a,
        player_b,
        view=normalize_compare_view(view),
        eval_group=eval_group,
        theme=theme,
        settings=settings,
        players=_merge_export_players(parsed, scout_parsed)[0],
        value_mode=value_mode,
        detail_map=detail_map,
        parsed=parsed,
    )


@callback(
    Output("st-compare-btn", "disabled"),
    Output("st-compare-status", "children"),
    Input("st-marked", "data"),
    State("st-parsed", "data"),
    State("st-parsed-scouting", "data"),
)
def update_stats_compare_controls(marked, parsed, scout_parsed):
    keys = [str(k) for k in (marked or []) if k]
    count = len(keys)
    if count != 2:
        disabled, message = compare_control_state(count)
        return disabled, compare_status_children(message)
    players, _ = _merge_export_players(parsed, scout_parsed)
    player_a = next((p for p in players if player_key(p) == keys[0]), None)
    player_b = next((p for p in players if player_key(p) == keys[1]), None)
    if not player_a or not player_b:
        return True, compare_status_children(
            "Marked players not found in the loaded exports."
        )
    disabled, message = compare_control_state(
        2, player_a=player_a, player_b=player_b
    )
    return disabled, compare_status_children(message)


@callback(
    Output("st-persist", "data"),
    Input("st-pos", "data"),
    Input("st-category", "data"),
    Input("st-foot", "data"),
    Input("st-search", "value"),
    Input("st-age", "value"),
    Input("st-minutes-match", "value"),
    Input("st-minutes-required", "value"),
    Input("st-division-tier", "value"),
    Input("st-include-incomplete", "checked"),
    Input("st-value-mode", "value"),
    Input("st-page-size", "value"),
    Input("st-table", "sort_by"),
    Input("st-archetypes", "data"),
    Input("st-archetype-pct-basis", "data"),
    State("st-hydrated", "data"),
    prevent_initial_call=True,
)
def save_st_page_persist(
    pos,
    category,
    foot,
    search,
    max_age,
    minutes_match,
    minutes_required,
    division_tier,
    include_incomplete,
    value_mode,
    page_size,
    sort_by,
    archetypes,
    archetype_pct_basis,
    hydrated,
):
    if not hydrated:
        return no_update
    from components.multi_year_ui import normalize_pct_basis
    from scoring.player_archetypes import normalize_archetype_filter

    basis = (
        "multiyear"
        if archetype_pct_basis is None
        else normalize_pct_basis(archetype_pct_basis)
    )
    return {
        "pos": pos or "all",
        "category": category or "all",
        "foot": foot or "",
        "search": (search or "").strip(),
        "max_age": str(max_age or "99"),
        "minutes_match": minutes_match or "any",
        "minutes_required": minutes_required,
        "division_tier": division_tier or "all",
        "include_incomplete": include_incomplete is not False,
        "value_mode": normalize_value_mode(value_mode),
        "page_size": page_size,
        "sort_by": sort_by or None,
        "archetypes": normalize_archetype_filter(archetypes),
        "archetype_pct_basis": basis,
    }


@callback(
    Output("st-archetype-pct-basis-wrap", "hidden"),
    Input("st-parsed", "data"),
    Input("st-parsed-scouting", "data"),
)
def toggle_stats_archetype_pct_basis(parsed, scout_parsed):
    players, _limited = _merge_export_players(parsed, scout_parsed)
    for player in players or []:
        if isinstance(player, dict) and (
            player.get("multi_year_status")
            or player.get("years_present")
            or player.get("by_year")
            or player.get("multi_year")
        ):
            return False
    return True


clientside_callback(
    """
    function(n) {
        if (!n) {
            return window.dash_clientside.no_update;
        }
        try {
            const raw = window.sessionStorage.getItem("st-persist");
            if (raw == null || raw === "") {
                return {};
            }
            const parsed = JSON.parse(raw);
            return parsed && typeof parsed === "object" ? parsed : {};
        } catch (e) {
            return {};
        }
    }
    """,
    Output("st-persist-boot", "data"),
    Input("st-hydrate-tick", "n_intervals"),
)


@callback(
    Output("st-pos", "data", allow_duplicate=True),
    Output("st-category", "data", allow_duplicate=True),
    Output("st-foot", "data", allow_duplicate=True),
    Output("st-search", "value"),
    Output("st-age", "value", allow_duplicate=True),
    Output("st-minutes-match", "value"),
    Output("st-minutes-required", "value", allow_duplicate=True),
    Output("st-division-tier", "value"),
    Output("st-include-incomplete", "checked"),
    Output("st-value-mode", "value"),
    Output("st-page-size", "value", allow_duplicate=True),
    Output("st-table", "sort_by", allow_duplicate=True),
    Output("st-sort-memory", "data", allow_duplicate=True),
    Output("st-archetypes", "data", allow_duplicate=True),
    Output("st-archetype-pct-basis", "data", allow_duplicate=True),
    Output("st-hydrated", "data"),
    Input("st-persist-boot", "data"),
    State("st-hydrated", "data"),
    prevent_initial_call=True,
)
def hydrate_st_page_persist(persist, hydrated):
    from components.multi_year_ui import normalize_pct_basis
    from scoring.player_archetypes import normalize_archetype_filter

    if hydrated or persist is None:
        return (no_update,) * 16
    raw = persist or {}
    if not _st_persist_has_state(raw):
        return (*((no_update,) * 15), True)
    p = {**ST_PERSIST_DEFAULTS, **raw}
    sort_by = p.get("sort_by") or None
    page_size = p.get("page_size")
    minutes_required = p.get("minutes_required")
    archetypes = normalize_archetype_filter(p.get("archetypes"))
    arch_basis = p.get("archetype_pct_basis")
    arch_basis = (
        "multiyear" if arch_basis is None else normalize_pct_basis(arch_basis)
    )
    return (
        p.get("pos") or "all",
        p.get("category") or "all",
        p.get("foot") or "",
        p.get("search") or "",
        str(p.get("max_age") or "99"),
        p.get("minutes_match") or "any",
        minutes_required if minutes_required is not None else no_update,
        p.get("division_tier") or "all",
        _persist_include_incomplete(p),
        normalize_value_mode(p.get("value_mode")),
        page_size if page_size is not None else no_update,
        sort_by if sort_by else no_update,
        sort_by if sort_by else no_update,
        archetypes if archetypes else no_update,
        arch_basis,
        True,
    )
