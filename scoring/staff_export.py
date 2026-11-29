"""Parse staff CSV exports and batch-score staff for a selected role."""
from __future__ import annotations

import csv
import io
from typing import Any

from scoring import staff_scorer as ss
from scoring.role_scorer import pick, sniff_delimiter, unique_headers

# CSV header → scorer attribute id.
STAFF_ATTR_HEADERS: dict[str, str] = {
    "Attacking": "attacking",
    "Defending": "defending",
    "Fitness": "fitness",
    "Set Pieces": "set_pieces",
    "Mental": "mental",
    "Tactical": "tactical",
    "Technical": "technical",
    "Working With Youngsters": "working_with_youngsters",
    "GK Distribution": "gk_distribution",
    "GK Handling": "gk_handling",
    "GK Shot Stopping": "gk_shot_stopping",
    "Adaptability": "adaptability",
    "Determination": "determination",
    "Level of Discipline": "level_of_discipline",
    "Motivating": "motivating",
    "People Management": "people_management",
    "Judging Player Ability": "judging_player_ability",
    "Judging Player Potential": "judging_player_potential",
    "Judging Staff Ability": "judging_staff_ability",
    "Negotiating": "negotiating",
    "Tactical Knowledge": "tactical_knowledge",
    "Analysing Data": "analysing_data",
    "Physiotherapy": "physiotherapy",
    "Sports Science": "sports_science",
    "Business": "business",
    # fmsave field names (FM renamed these; accept either header).
    "Possession": "mental",
    "Authority": "level_of_discipline",
}

# Probe headers used for library eligibility (distinct from player ATTR_MAP).
STAFF_PROBE_HEADERS: tuple[str, ...] = (
    "Judging Player Ability",
    "Judging Player Potential",
    "Physiotherapy",
    "Working With Youngsters",
    "Analysing Data",
    "Sports Science",
    "People Management",
    "Motivating",
    "Attacking",
    "GK Shot Stopping",
)

IDENTITY_ALIASES: dict[str, tuple[str, ...]] = {
    "Name": ("Name", "Player", "Staff"),
    "UniqueID": ("Unique ID", "UID", "UniqueID"),
    "Age": ("Age",),
    "Club": ("Club",),
    "Nation": ("Nation", "Nationality"),
    "Job": ("Job", "Role", "Staff Job"),
    "Wage": ("Wage", "Salary"),
    "Ability": ("Ability", "CA"),
    "Potential": ("Potential", "PA"),
    "Employment": ("Employment",),
}


def staff_attr_header_for_id(attr_id: str) -> str | None:
    for header, mapped in STAFF_ATTR_HEADERS.items():
        if mapped == attr_id:
            return header
    return None


def _header_bases(header: list[str]) -> set[str]:
    return {str(h or "").strip() for h in header if str(h or "").strip()}


def has_staff_attribute_columns(header: list[str]) -> bool:
    bases = _header_bases(header)
    hits = sum(1 for probe in STAFF_PROBE_HEADERS if probe in bases)
    return hits >= 2


def _has_name_column(header: list[str]) -> bool:
    bases = _header_bases(header)
    return any(alias in bases for alias in IDENTITY_ALIASES["Name"])


def _parse_optional_number(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text in {"-", "—", "N/A", "n/a"}:
        return None
    # Strip currency / p/a suffixes from Salary-style cells.
    cleaned = (
        text.replace("$", "")
        .replace(",", "")
        .replace("p/a", "")
        .replace("pw", "")
        .strip()
    )
    if cleaned.endswith("M") or cleaned.endswith("m"):
        try:
            return float(cleaned[:-1]) * 1_000_000
        except ValueError:
            return None
    if cleaned.endswith("K") or cleaned.endswith("k"):
        try:
            return float(cleaned[:-1]) * 1_000
        except ValueError:
            return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _parse_attr_cell(value: Any) -> float | None:
    """Parse a staff attribute cell; blank stays missing (no default 1)."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if any(str(band["id"]) == text for band in ss.STAFF_BANDS):
        return ss.band_score(text)
    try:
        num = float(text)
    except ValueError:
        return None
    if num != num:
        return None
    return max(1.0, min(20.0, num))


def parse_staff_export(text: str) -> list[dict[str, Any]]:
    """Parse a staff CSV into identity + attribute dicts keyed by scorer ids."""
    if not text or not str(text).strip():
        return []
    delimiter = sniff_delimiter(text)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    try:
        raw_header = next(reader)
    except StopIteration:
        return []
    header = unique_headers([str(h or "").strip() for h in raw_header])
    if not _has_name_column(header) or not has_staff_attribute_columns(header):
        return []

    attr_cols: list[tuple[int, str]] = []
    for idx, col in enumerate(header):
        attr_id = STAFF_ATTR_HEADERS.get(col)
        if attr_id:
            attr_cols.append((idx, attr_id))

    rows: list[dict[str, Any]] = []
    for raw in reader:
        if not raw or all(not str(c or "").strip() for c in raw):
            continue
        # Pad short rows.
        while len(raw) < len(header):
            raw.append("")
        mapped = {header[i]: raw[i] for i in range(len(header))}
        name = pick(mapped, IDENTITY_ALIASES["Name"])
        if not name:
            continue
        attrs: dict[str, float] = {}
        for idx, attr_id in attr_cols:
            parsed = _parse_attr_cell(raw[idx] if idx < len(raw) else None)
            if parsed is not None:
                attrs[attr_id] = parsed
        age_raw = pick(mapped, IDENTITY_ALIASES["Age"])
        age_num = _parse_optional_number(age_raw)
        wage_raw = pick(mapped, IDENTITY_ALIASES["Wage"])
        wage_num = _parse_optional_number(wage_raw)
        ability_raw = pick(mapped, IDENTITY_ALIASES["Ability"])
        potential_raw = pick(mapped, IDENTITY_ALIASES["Potential"])
        rows.append(
            {
                "name": str(name).strip(),
                "unique_id": str(pick(mapped, IDENTITY_ALIASES["UniqueID"]) or "").strip(),
                "age": int(age_num) if age_num is not None else None,
                "club": str(pick(mapped, IDENTITY_ALIASES["Club"]) or "").strip(),
                "nation": str(pick(mapped, IDENTITY_ALIASES["Nation"]) or "").strip(),
                "job": str(pick(mapped, IDENTITY_ALIASES["Job"]) or "").strip(),
                "wage": wage_num,
                "wage_display": str(wage_raw or "").strip(),
                "ability": _parse_optional_number(ability_raw),
                "potential": _parse_optional_number(potential_raw),
                "employment": str(
                    pick(mapped, IDENTITY_ALIASES["Employment"]) or ""
                ).strip(),
                "attrs": attrs,
            }
        )
    return rows


def staff_row_key(row: dict[str, Any]) -> str:
    uid = str(row.get("unique_id") or "").strip()
    name = str(row.get("name") or "").strip()
    if uid:
        return f"{name}|{uid}"
    club = str(row.get("club") or "").strip()
    return f"{name}|{club}" if club else name


def score_staff_for_role(
    staff: list[dict[str, Any]],
    role_id: str,
) -> list[dict[str, Any]]:
    """Score each staff row for ``role_id``; sort best-first. Missing attrs omitted."""
    role_meta = {r["id"]: r for r in ss.roles()}
    label = str((role_meta.get(role_id) or {}).get("label") or role_id)
    out: list[dict[str, Any]] = []
    for person in staff:
        attrs = person.get("attrs") or {}
        result = ss.score_role(role_id, attrs, omit_missing=True)
        row = dict(person)
        row["role_id"] = role_id
        row["role_label"] = label
        row["score"] = result.get("score")
        row["coverage"] = result.get("coverage")
        row["used_weight"] = result.get("used_weight")
        row["total_weight"] = result.get("total_weight")
        row["contributions"] = result.get("contributions")
        out.append(row)
    out.sort(
        key=lambda row: (
            row.get("score") is None,
            -(float(row["score"]) if row.get("score") is not None else 0.0),
            str(row.get("name") or ""),
        )
    )
    return out
