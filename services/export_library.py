"""On-disk CSV library for Role scores / Player stats / Squad finance.

Files live under ``data/uploads/`` with metadata in ``index.json``. Eligibility is
inferred from CSV headers (same gates as each page's parser).
"""
from __future__ import annotations

import csv
import io
import json
import re
import threading
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from config.paths import UPLOADS_DIR, UPLOADS_INDEX_PATH, VIEWS_DIR
from scoring.role_scorer import (
    FINANCE_CSV,
    IDENTITY,
    _has_attribute_columns,
    _has_name_column,
    sniff_delimiter,
    unique_headers,
)
from scoring.stats_scorer import _has_stats_columns

PAGE_LABELS = {
    "role_scores": "Role scores",
    "stats": "Player stats",
    "squad_finance": "Squad finance",
    "staff_scores": "Staff scores",
}

KIND_SINGLE = "single"
KIND_MULTI_YEAR = "multi_year"
YEAR_KEYS = ("1", "2", "3")
DEFAULT_YEAR_WEIGHTS = {"1": 0.5, "2": 0.75, "3": 1.0}
EXPORT_SOURCE_FMSAVE = "fmsave"
EXPORT_MODE_MONEYBALL = "moneyball"
EXPORT_MODE_RAW = "raw"

_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")
# Save export scores on a background thread while Generate / Uploads mutate
# the same index.json. Unlocked read-modify-write drops whichever writer loses.
_INDEX_LOCK = threading.RLock()


def is_fmsave_export(entry: dict[str, Any] | None) -> bool:
    """True for CSVs produced by the Save export page / fmsave pipeline.

    Tagged on save as ``export_source=fmsave``; older uploads are detected by the
    ``fmsave_`` filename prefix used in :func:`services.fmsave_export._export_filename`.
    """
    if not entry:
        return False
    if str(entry.get("export_source") or "").strip().casefold() == EXPORT_SOURCE_FMSAVE:
        return True
    for key in ("original_name", "display_name", "stored_name"):
        name = Path(str(entry.get(key) or "")).name
        # stored_name is ``{id}_{safe}``; strip the id prefix when present.
        if key == "stored_name" and "_" in name:
            name = name.split("_", 1)[1]
        if name.casefold().startswith("fmsave_"):
            return True
    return False


def is_raw_fmsave_export(entry: dict[str, Any] | None) -> bool:
    """True for Save-export CSVs written in raw (non-Moneyball) mode."""
    if not entry:
        return False
    mode = str(entry.get("export_mode") or "").strip().casefold()
    if mode == EXPORT_MODE_RAW:
        return True
    for key in ("original_name", "display_name", "stored_name"):
        name = Path(str(entry.get(key) or "")).name
        if key == "stored_name" and "_" in name:
            name = name.split("_", 1)[1]
        if name.casefold().startswith("fmsave_raw_"):
            return True
    return False


def restrict_eligibility_for_raw_export(eligibility: dict[str, Any]) -> dict[str, Any]:
    """Drop Moneyball-only consumers that mis-read raw wages/dates/formatting."""
    elig = dict(eligibility or {})
    notes = list(elig.get("notes") or [])
    note = (
        "Raw save export: Squad finance disabled "
        "(weekly wages / non-Moneyball values)"
    )
    if note not in notes:
        notes.append(note)
    elig["notes"] = notes
    elig["squad_finance"] = False
    pages = [p for p in (elig.get("pages") or []) if p != "squad_finance"]
    elig["pages"] = pages
    return elig


def ensure_dirs() -> None:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    VIEWS_DIR.mkdir(parents=True, exist_ok=True)
    with _INDEX_LOCK:
        if not UPLOADS_INDEX_PATH.exists():
            _write_index([])


def _write_index(entries: list[dict[str, Any]]) -> None:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(entries, indent=2, ensure_ascii=False) + "\n"
    tmp_path = UPLOADS_INDEX_PATH.with_suffix(UPLOADS_INDEX_PATH.suffix + ".tmp")
    tmp_path.write_text(payload, encoding="utf-8")
    tmp_path.replace(UPLOADS_INDEX_PATH)


def _read_index() -> list[dict[str, Any]]:
    ensure_dirs()
    if not UPLOADS_INDEX_PATH.exists():
        return []
    try:
        data = json.loads(UPLOADS_INDEX_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def _safe_filename(name: str) -> str:
    base = Path(name or "export.csv").name
    if not base.lower().endswith(".csv"):
        base = f"{base}.csv"
    stem = _SAFE_NAME.sub("_", Path(base).stem).strip("._") or "export"
    return f"{stem}.csv"


def _read_header(text: str) -> list[str]:
    if not text or not text.strip():
        raise ValueError("The file is empty.")
    delim = sniff_delimiter(text)
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    try:
        raw = next(reader)
    except StopIteration as exc:
        raise ValueError("The file has no header row.") from exc
    return unique_headers(raw)


def _header_bases(header: list[str]) -> set[str]:
    return {h.split(".")[0] for h in header}


def _has_aliases(header: list[str], aliases: list[str]) -> bool:
    keys = set(header)
    bases = _header_bases(header)
    return any(alias in keys or alias in bases for alias in aliases)


def _has_player_info(header: list[str]) -> bool:
    """Club / Age / Position (or Best Pos) — identity beyond Name."""
    club = _has_aliases(header, IDENTITY.get("Club", ["Club"]))
    age = _has_aliases(header, IDENTITY.get("Age", ["Age"]))
    pos = _has_aliases(header, IDENTITY.get("Position", ["Position"])) or _has_aliases(
        header, IDENTITY.get("BestPos", ["Best Pos"])
    )
    return sum(bool(x) for x in (club, age, pos)) >= 2


def _has_salary(header: list[str]) -> bool:
    return _has_aliases(header, FINANCE_CSV.get("salary", ["Salary"]))


def _has_transfer_value(header: list[str]) -> bool:
    return _has_aliases(
        header, FINANCE_CSV.get("transfer_value", ["Transfer Value"])
    )


def _has_fees(header: list[str]) -> bool:
    return _has_aliases(
        header, FINANCE_CSV.get("appearance_fee", ["Appearance Fee"])
    ) or _has_aliases(
        header, FINANCE_CSV.get("unused_sub_fee", ["Unused Substitute Fee"])
    )


def classify_eligibility(text: str) -> dict[str, Any]:
    """Return page eligibility flags from CSV text (header-based)."""
    from scoring.staff_export import has_staff_attribute_columns

    header = _read_header(text)
    has_name = _has_name_column(header)
    has_attrs = _has_attribute_columns(header)
    has_staff_attrs = has_staff_attribute_columns(header)
    has_stats = _has_stats_columns(header)
    has_info = _has_player_info(header)
    has_sal = _has_salary(header)
    has_tv = _has_transfer_value(header)
    has_fee = _has_fees(header)

    has_position = _has_aliases(
        header, IDENTITY.get("Position", ["Position"])
    ) or _has_aliases(header, IDENTITY.get("BestPos", ["Best Pos"]))
    # Staff coaching headers overlap player ATTR_MAP names (Attacking, …).
    # Require a position column before treating a staff-shaped file as Role scores.
    role_ok = (
        has_name
        and has_attrs
        and has_info
        and (not has_staff_attrs or has_position)
    )
    stats_ok = has_name and has_stats and has_info
    finance_ok = has_name and has_sal and has_fee and has_info
    staff_ok = has_name and has_staff_attrs

    notes: list[str] = []
    if not has_name:
        notes.append("Missing Name/Player")
    if has_name and not has_info and not staff_ok:
        notes.append("Limited player info (need Club/Age/Position)")
    if has_name and not has_attrs and not has_stats and not has_sal and not has_staff_attrs:
        notes.append("No attributes, stats, salary, or staff columns")

    return {
        "role_scores": role_ok,
        "stats": stats_ok,
        "squad_finance": finance_ok,
        "staff_scores": staff_ok,
        "has_name": has_name,
        "has_attributes": has_attrs,
        "has_staff_attributes": has_staff_attrs,
        "has_stats": has_stats,
        "has_player_info": has_info,
        "has_salary": has_sal,
        "has_transfer_value": has_tv,
        "has_fees": has_fee,
        "notes": notes,
        "pages": [
            key
            for key, ok in (
                ("role_scores", role_ok),
                ("stats", stats_ok),
                ("squad_finance", finance_ok),
                ("staff_scores", staff_ok),
            )
            if ok
        ],
    }


def has_shortlist_finance(file_id: str | None) -> bool:
    """Whether a saved export has Transfer Value and/or Salary for shortlists."""
    fid = str(file_id or "").strip()
    if not fid:
        return False
    entry = get_file(fid)
    if not entry:
        return False
    if is_raw_fmsave_export(entry):
        # Raw wages/values are not Moneyball-shaped; avoid 52× annual mis-reads.
        return False
    if is_multi_year(entry):
        return any(
            has_shortlist_finance(src) for src in configured_years(entry).values()
        )
    if entry.get("has_transfer_value") or entry.get("has_salary"):
        return True
    # Legacy library rows predate has_transfer_value; Salary alone is enough.
    return bool(entry.get("has_salary"))


def display_label(entry: dict[str, Any] | None) -> str:
    """User-facing name for a saved file."""
    if not entry:
        return "export.csv"
    name = (entry.get("display_name") or "").strip()
    if name:
        return name
    return (
        entry.get("original_name")
        or entry.get("stored_name")
        or entry.get("id")
        or "export.csv"
    )


def _header_alias_indexes(header: list[str], aliases: list[str]) -> list[int]:
    names = set(aliases)
    return [
        i
        for i, col in enumerate(header)
        if col in names or col.split(".")[0] in names
    ]


def _first_cell(raw: list[str], indexes: list[int]) -> str:
    for i in indexes:
        if i < len(raw):
            val = str(raw[i]).strip()
            if val:
                return val
    return ""


def _iter_csv_player_keys(text: str):
    """Yield ``Name|Unique ID`` (name-only fallback) for each named CSV row."""
    if not text or not text.strip():
        return
    delim = sniff_delimiter(text)
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    try:
        raw_header = next(reader)
    except StopIteration:
        return
    header = unique_headers(raw_header)
    name_idxs = _header_alias_indexes(header, IDENTITY["Name"])
    uid_idxs = _header_alias_indexes(header, IDENTITY["UniqueID"])
    for raw in reader:
        if not raw or all(not str(cell).strip() for cell in raw):
            continue
        name = _first_cell(raw, name_idxs)
        if not name:
            continue
        uid = _first_cell(raw, uid_idxs)
        yield f"{name}|{uid}" if uid else name


def count_csv_players(text: str) -> int:
    """Count named player rows in CSV text (header excluded, blanks skipped)."""
    return sum(1 for _ in _iter_csv_player_keys(text))


def csv_player_keys(text: str) -> set[str]:
    """Identity keys for named rows — used to union multi-year sources."""
    return set(_iter_csv_player_keys(text))


def player_count_of(entry: dict[str, Any] | None) -> int | None:
    """Stored player count for a library row, if known."""
    if not entry:
        return None
    raw = entry.get("player_count")
    if raw is None:
        raw = (entry.get("cache") or {}).get("n_players")
    try:
        n = int(raw)
    except (TypeError, ValueError):
        return None
    return n if n >= 0 else None


def player_count_phrase(n: int | None) -> str:
    if n is None:
        return ""
    return f"{n:,} player" if n == 1 else f"{n:,} players"


def player_count_suffix(entry: dict[str, Any] | None) -> str:
    phrase = player_count_phrase(player_count_of(entry))
    return f" · {phrase}" if phrase else ""


def _read_stored_csv_text(entry: dict[str, Any] | None) -> str | None:
    if not entry or is_multi_year(entry):
        return None
    path = UPLOADS_DIR / (entry.get("stored_name") or "")
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def unique_player_count_from_sources(
    file_ids: list[str],
    by_id: dict[str, dict[str, Any]],
    *,
    texts: dict[str, str] | None = None,
) -> int | None:
    """Union of player identity keys across single-file sources."""
    texts = texts if texts is not None else {}
    keys: set[str] = set()
    any_src = False
    for fid in file_ids:
        src = by_id.get(fid)
        if not src or is_multi_year(src):
            continue
        text = texts.get(fid)
        if text is None:
            text = _read_stored_csv_text(src)
            if text is not None:
                texts[fid] = text
        if not text:
            continue
        keys |= csv_player_keys(text)
        any_src = True
    if not any_src:
        return None
    return len(keys)


def _backfill_index_player_counts(index: list[dict[str, Any]]) -> bool:
    """Stamp missing counts from CSVs on disk. Returns True if written."""
    by_id = {e.get("id"): e for e in index if e.get("id")}
    texts: dict[str, str] = {}
    changed = False
    for entry in index:
        if player_count_of(entry) is not None:
            continue
        if is_multi_year(entry):
            years = configured_years(entry)
            n = unique_player_count_from_sources(
                list(years.values()), by_id, texts=texts
            )
            if n is None:
                continue
            entry["player_count"] = n
            changed = True
            continue
        fid = str(entry.get("id") or "")
        text = texts.get(fid)
        if text is None:
            text = _read_stored_csv_text(entry)
            if text is not None and fid:
                texts[fid] = text
        if text is None:
            continue
        entry["player_count"] = count_csv_players(text)
        changed = True
    return changed


def is_multi_year(entry: dict[str, Any] | None) -> bool:
    return bool(entry) and entry.get("kind") == KIND_MULTI_YEAR


def configured_years(entry: dict[str, Any] | None) -> dict[str, str]:
    """Return year key → source file_id for slots that are filled."""
    if not entry:
        return {}
    raw = entry.get("years") or {}
    if not isinstance(raw, dict):
        return {}
    out: dict[str, str] = {}
    for key in YEAR_KEYS:
        fid = str(raw.get(key) or "").strip()
        if fid:
            out[key] = fid
    return out


def year_weights(entry: dict[str, Any] | None) -> dict[str, float]:
    weights = dict(DEFAULT_YEAR_WEIGHTS)
    if not entry:
        return weights
    raw = entry.get("weights") or {}
    if isinstance(raw, dict):
        for key in YEAR_KEYS:
            try:
                val = float(raw.get(key, weights[key]))
            except (TypeError, ValueError):
                continue
            if val > 0:
                weights[key] = val
    return weights


def _normalize_entry(entry: dict[str, Any]) -> dict[str, Any]:
    item = dict(entry)
    item.setdefault("kind", KIND_SINGLE)
    item.setdefault("display_name", item.get("original_name") or "")
    item.setdefault("user_note", "")
    if "eligibility_notes" not in item:
        legacy = item.get("notes")
        item["eligibility_notes"] = list(legacy) if isinstance(legacy, list) else []
    return item


def _single_csv_exists(entry: dict[str, Any]) -> bool:
    path = UPLOADS_DIR / (entry.get("stored_name") or "")
    return path.is_file()


def _pack_sources_ok(entry: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> bool:
    years = configured_years(entry)
    if not years:
        return False
    for fid in years.values():
        src = by_id.get(fid)
        if not src or src.get("kind") == KIND_MULTI_YEAR:
            return False
        if not _single_csv_exists(src):
            return False
    return True


def list_files(*, page: str | None = None) -> list[dict[str, Any]]:
    """Return index entries newest-first. Optional ``page`` filters eligibility."""
    ensure_dirs()
    with _INDEX_LOCK:
        raw_index = _read_index()
        if _backfill_index_player_counts(raw_index):
            _write_index(raw_index)
    by_id = {e.get("id"): e for e in raw_index if e.get("id")}
    entries = []
    for entry in raw_index:
        if is_multi_year(entry):
            if not _pack_sources_ok(entry, by_id):
                continue
        elif not _single_csv_exists(entry):
            continue
        if page and page not in (entry.get("pages") or []):
            continue
        entries.append(_normalize_entry(entry))
    entries.sort(key=lambda e: e.get("saved_at") or "", reverse=True)
    return entries


def list_single_files(*, page: str | None = None) -> list[dict[str, Any]]:
    """Single CSV library rows only (for multi-year pack source pickers)."""
    return [e for e in list_files(page=page) if not is_multi_year(e)]


def list_multi_year_packs(*, page: str | None = None) -> list[dict[str, Any]]:
    """Multi-year pack rows only (for roll-forward / pack pickers)."""
    return [e for e in list_files(page=page) if is_multi_year(e)]


def get_file(file_id: str) -> dict[str, Any] | None:
    for entry in list_files():
        if entry.get("id") == file_id:
            return entry
    return None


def file_eligible_for(file_id: str, page: str) -> bool:
    """Whether a saved upload is eligible for a scouting page (header-based)."""
    entry = get_file(file_id)
    if not entry:
        return False
    return page in (entry.get("pages") or [])


STATS_REQUIRED_MSG = (
    "Profiles need a saved file eligible for Player stats "
    "(Moneyball statistics columns). Upload a combined export on Uploads, "
    "or pick one from the library dropdown."
)


def read_text(file_id: str) -> tuple[str, dict[str, Any]]:
    entry = get_file(file_id)
    if not entry:
        raise FileNotFoundError("Saved file not found.")
    if is_multi_year(entry):
        raise ValueError(
            "Multi-year packs have no single CSV. Load from cache or recompute on Uploads."
        )
    path = UPLOADS_DIR / entry["stored_name"]
    if not path.is_file():
        raise FileNotFoundError("Saved file missing on disk.")
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    return text, entry


def _pack_eligibility(sources: list[dict[str, Any]]) -> dict[str, Any]:
    """Intersection of source capabilities; packs never include squad finance."""
    if not sources:
        raise ValueError("Pick at least one season file.")
    role_ok = all(bool(s.get("role_scores")) for s in sources)
    stats_ok = all(bool(s.get("stats")) for s in sources)
    notes: list[str] = []
    if not role_ok and not stats_ok:
        notes.append("Sources do not share Role scores or Player stats eligibility")
    elif not role_ok:
        notes.append("Not all sources are eligible for Role scores")
    elif not stats_ok:
        notes.append("Not all sources are eligible for Player stats")
    pages = [
        key
        for key, ok in (("role_scores", role_ok), ("stats", stats_ok))
        if ok
    ]
    return {
        "role_scores": role_ok,
        "stats": stats_ok,
        "squad_finance": False,
        "has_attributes": all(bool(s.get("has_attributes")) for s in sources),
        "has_stats": all(bool(s.get("has_stats")) for s in sources),
        "has_salary": False,
        "has_fees": False,
        "has_player_info": all(bool(s.get("has_player_info", True)) for s in sources),
        "eligibility_notes": notes,
        "pages": pages,
    }


def _normalize_year_map(years: dict[str, str] | None) -> dict[str, str | None]:
    raw = years or {}
    out: dict[str, str | None] = {key: None for key in YEAR_KEYS}
    seen: set[str] = set()
    for key in YEAR_KEYS:
        fid = str(raw.get(key) or "").strip() or None
        if fid:
            if fid in seen:
                raise ValueError("Each season file can only be assigned once.")
            seen.add(fid)
        out[key] = fid
    if not any(out.values()):
        raise ValueError("Assign at least one season (Year 3 = most recent).")
    return out


def planned_roll_forward_years(
    years: dict[str, str] | None,
    new_year_file_id: str,
) -> dict[str, str | None]:
    """Shift seasons forward: new → Y3, old Y3 → Y2, old Y2 → Y1, drop old Y1."""
    current = configured_years({"years": years or {}})
    new_id = str(new_year_file_id or "").strip()
    if not new_id:
        raise ValueError("Pick the new latest season file.")
    kept = {fid for key in ("3", "2") if (fid := current.get(key))}
    if new_id in kept:
        raise ValueError(
            "That season is already Year 3 or Year 2 on this pack. "
            "Pick a different CSV (or Edit the pack to swap seasons)."
        )
    return {
        "3": new_id,
        "2": current.get("3"),
        "1": current.get("2"),
    }


def add_latest_year_to_pack(
    *,
    pack_id: str,
    new_year_file_id: str,
    display_name: str,
    user_note: str = "",
    recompute: bool = True,
) -> dict[str, Any]:
    """Create a new multi-year pack by rolling a latest season onto an existing pack.

    The source pack is left unchanged. On the new pack: new CSV → Year 3, former
    Year 3 → Year 2, Year 2 → Year 1, and former Year 1 is dropped.
    """
    pid = str(pack_id or "").strip()
    if not pid:
        raise ValueError("Select a multi-year pack to base the new pack on.")
    pack = get_file(pid)
    if not pack:
        raise FileNotFoundError("Multi-year pack not found.")
    if not is_multi_year(pack):
        raise ValueError("Select a multi-year pack.")
    year_map = planned_roll_forward_years(configured_years(pack), new_year_file_id)
    return save_multi_year_pack(
        display_name=display_name,
        years={k: (v or "") for k, v in year_map.items()},
        user_note=user_note,
        pack_id=None,
        recompute=recompute,
    )


def save_multi_year_pack(
    *,
    display_name: str,
    years: dict[str, str] | None,
    user_note: str = "",
    pack_id: str | None = None,
    recompute: bool = True,
) -> dict[str, Any]:
    """Create or update a multi-year pack entry (metadata only; no CSV on disk).

    When ``recompute`` is False, only the index entry is written — callers can
    close a modal first, then call ``upload_cache.compute_file`` separately.
    """
    ensure_dirs()
    name = str(display_name or "").strip()
    if not name:
        raise ValueError("Name cannot be empty.")
    if len(name) > 120:
        raise ValueError("Name is too long (max 120 characters).")
    note = str(user_note or "").strip()
    if len(note) > 500:
        raise ValueError("Note is too long (max 500 characters).")

    year_map = _normalize_year_map(years)
    sources: list[dict[str, Any]] = []
    for key in YEAR_KEYS:
        fid = year_map[key]
        if not fid:
            continue
        src = get_file(fid)
        if not src:
            raise ValueError(f"Year {key}: saved file not found.")
        if is_multi_year(src):
            raise ValueError(f"Year {key}: cannot nest multi-year packs.")
        sources.append(src)

    elig = _pack_eligibility(sources)
    if not elig["pages"]:
        raise ValueError(
            "Sources must share Role scores and/or Player stats eligibility."
        )

    file_id = pack_id or uuid.uuid4().hex[:12]
    pack_count = unique_player_count_from_sources(
        [fid for fid in year_map.values() if fid],
        {src["id"]: src for src in sources if src.get("id")},
    )
    with _INDEX_LOCK:
        index = _read_index()
        existing = None
        if pack_id:
            for item in index:
                if item.get("id") == pack_id:
                    existing = item
                    break
            if not existing:
                raise FileNotFoundError("Multi-year pack not found.")
            if existing.get("kind") != KIND_MULTI_YEAR:
                raise ValueError("That id is not a multi-year pack.")

        entry = {
            "id": file_id,
            "kind": KIND_MULTI_YEAR,
            "original_name": name,
            "display_name": name,
            "user_note": note,
            "stored_name": "",
            "saved_at": (
                existing.get("saved_at")
                if existing
                else datetime.now(timezone.utc).isoformat(timespec="seconds")
            ),
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "size_bytes": 0,
            "years": year_map,
            "weights": dict(DEFAULT_YEAR_WEIGHTS),
            "pages": elig["pages"],
            "role_scores": elig["role_scores"],
            "stats": elig["stats"],
            "squad_finance": False,
            "has_attributes": elig["has_attributes"],
            "has_stats": elig["has_stats"],
            "has_salary": False,
            "has_fees": False,
            "has_player_info": elig["has_player_info"],
            "eligibility_notes": elig["eligibility_notes"],
        }
        if pack_count is not None:
            entry["player_count"] = pack_count
        if existing:
            for i, item in enumerate(index):
                if item.get("id") == file_id:
                    # Preserve cache meta until recompute overwrites it.
                    if existing.get("cache"):
                        entry["cache"] = existing["cache"]
                    if existing.get("limited_tracking_divisions") is not None:
                        entry["limited_tracking_divisions"] = existing[
                            "limited_tracking_divisions"
                        ]
                    if existing.get("limited_tracking_by_nation") is not None:
                        entry["limited_tracking_by_nation"] = existing[
                            "limited_tracking_by_nation"
                        ]
                    index[i] = entry
                    break
        else:
            index.append(entry)
        _write_index(index)

    if not recompute:
        return entry

    try:
        import services.upload_cache as upload_cache

        upload_cache.compute_file(file_id)
        entry = get_file(file_id) or entry
    except Exception as exc:
        entry = dict(entry)
        entry["cache"] = {
            "status": "error",
            "error": str(exc),
            "role_scores": False,
            "stats": False,
        }
        with _INDEX_LOCK:
            index = _read_index()
            for item in index:
                if item.get("id") == file_id:
                    item["cache"] = entry["cache"]
                    break
            _write_index(index)
    return entry


_async_compute_lock = threading.Lock()
_async_compute_ids: set[str] = set()


def schedule_upload_compute(file_id: str) -> None:
    """Run ``upload_cache.compute_file`` on a daemon thread (deduped per id)."""
    fid = str(file_id or "").strip()
    if not fid:
        return
    with _async_compute_lock:
        if fid in _async_compute_ids:
            return
        _async_compute_ids.add(fid)

    def _run() -> None:
        try:
            import services.upload_cache as upload_cache

            upload_cache.compute_file(fid)
        except Exception as exc:  # noqa: BLE001 — persist without crashing the worker
            entry = get_file(fid)
            if not entry:
                return
            cache = {
                "status": "error",
                "error": str(exc),
                "role_scores": False,
                "stats": False,
            }
            with _INDEX_LOCK:
                index = _read_index()
                for item in index:
                    if item.get("id") == fid:
                        item["cache"] = cache
                        break
                _write_index(index)
        finally:
            with _async_compute_lock:
                _async_compute_ids.discard(fid)

    threading.Thread(
        target=_run,
        name=f"upload-cache-{fid}",
        daemon=True,
    ).start()


def save_upload(
    filename: str,
    text: str,
    *,
    export_source: str | None = None,
    export_mode: str | None = None,
    eligibility: dict[str, Any] | None = None,
    player_count: int | None = None,
    precompute: bool | Literal["async"] = True,
) -> dict[str, Any]:
    """Persist CSV text and append an index entry.

    Pass ``eligibility`` / ``player_count`` when the caller already classified the CSV
    (Save export) to skip a second header/row scan. ``precompute="async"`` writes the
    file immediately and scores in a background thread.
    """
    ensure_dirs()
    _elig_keys = (
        "pages",
        "role_scores",
        "stats",
        "squad_finance",
        "staff_scores",
        "has_attributes",
        "has_stats",
        "has_salary",
        "has_transfer_value",
        "has_fees",
        "has_player_info",
        "notes",
    )
    if isinstance(eligibility, dict) and all(key in eligibility for key in _elig_keys):
        elig = eligibility
    else:
        elig = classify_eligibility(text)
    mode = str(export_mode or "").strip().casefold() or None
    if mode == EXPORT_MODE_RAW:
        elig = restrict_eligibility_for_raw_export(elig)
    original = Path(filename or "export.csv").name
    safe = _safe_filename(original)
    file_id = uuid.uuid4().hex[:12]
    stored = f"{file_id}_{safe}"
    path = UPLOADS_DIR / stored
    path.write_text(text, encoding="utf-8")
    source = str(export_source or "").strip()
    if not source and original.casefold().startswith("fmsave_"):
        source = EXPORT_SOURCE_FMSAVE
    if mode is None and original.casefold().startswith("fmsave_raw_"):
        mode = EXPORT_MODE_RAW
        elig = restrict_eligibility_for_raw_export(elig)
    counted = player_count
    if counted is None:
        counted = count_csv_players(text)
    else:
        try:
            counted = int(counted)
        except (TypeError, ValueError):
            counted = count_csv_players(text)
    entry = {
        "id": file_id,
        "kind": KIND_SINGLE,
        "original_name": original,
        "display_name": original,
        "user_note": "",
        "stored_name": stored,
        "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "size_bytes": path.stat().st_size,
        "pages": elig["pages"],
        "role_scores": elig["role_scores"],
        "stats": elig["stats"],
        "squad_finance": elig["squad_finance"],
        "staff_scores": elig.get("staff_scores", False),
        "has_attributes": elig["has_attributes"],
        "has_staff_attributes": elig.get("has_staff_attributes", False),
        "has_stats": elig["has_stats"],
        "has_salary": elig["has_salary"],
        "has_transfer_value": elig["has_transfer_value"],
        "has_fees": elig["has_fees"],
        "has_player_info": elig["has_player_info"],
        "eligibility_notes": elig["notes"],
        "player_count": counted,
    }
    if source:
        entry["export_source"] = source
    if mode:
        entry["export_mode"] = mode

    do_precompute = precompute is True
    do_async = precompute == "async"
    if do_async:
        entry["cache"] = {
            "status": "computing",
            "role_scores": False,
            "stats": False,
        }

    with _INDEX_LOCK:
        index = _read_index()
        index.append(entry)
        _write_index(index)

    if do_async:
        schedule_upload_compute(file_id)
        return entry

    if not do_precompute:
        return entry

    # Precompute role scores / stats percentiles for faster page loads.
    try:
        import services.compute_progress as compute_progress
        import services.upload_cache as upload_cache

        compute_progress.update(
            phase="Saving to Uploads…",
            message=str(entry.get("display_name") or original),
            done=0,
            total=0,
        )
        upload_cache.compute_file(file_id)
        # Refresh entry with cache metadata written by compute_file.
        entry = get_file(file_id) or entry
    except Exception as exc:
        entry = dict(entry)
        entry["cache"] = {
            "status": "error",
            "error": str(exc),
            "role_scores": False,
            "stats": False,
        }
        # Persist error status without failing the upload itself.
        with _INDEX_LOCK:
            index = _read_index()
            for item in index:
                if item.get("id") == file_id:
                    item["cache"] = entry["cache"]
                    break
            _write_index(index)
    return entry


def update_file_meta(
    file_id: str,
    *,
    display_name: str | None = None,
    user_note: str | None = None,
) -> dict[str, Any] | None:
    """Rename and/or set a user note for a saved file (metadata only)."""
    ensure_dirs()
    with _INDEX_LOCK:
        index = _read_index()
        updated = None
        for entry in index:
            if entry.get("id") != file_id:
                continue
            if display_name is not None:
                name = str(display_name).strip()
                if not name:
                    raise ValueError("Name cannot be empty.")
                if len(name) > 120:
                    raise ValueError("Name is too long (max 120 characters).")
                entry["display_name"] = name
            if user_note is not None:
                note = str(user_note).strip()
                if len(note) > 500:
                    raise ValueError("Note is too long (max 500 characters).")
                entry["user_note"] = note
            updated = dict(entry)
            break
        if not updated:
            return None
        _write_index(index)
    return get_file(file_id) or updated


def delete_file(file_id: str) -> bool:
    ensure_dirs()
    with _INDEX_LOCK:
        index = _read_index()
        kept: list[dict[str, Any]] = []
        removed = None
        for entry in index:
            if entry.get("id") == file_id:
                removed = entry
            else:
                kept.append(entry)
        if not removed:
            return False
        # Drop multi-year packs that referenced this source.
        if not is_multi_year(removed):
            still: list[dict[str, Any]] = []
            for entry in kept:
                if is_multi_year(entry) and file_id in configured_years(entry).values():
                    try:
                        import services.upload_cache as upload_cache

                        upload_cache.delete_cache(str(entry.get("id") or ""))
                    except Exception:
                        pass
                    continue
                still.append(entry)
            kept = still
        stored = removed.get("stored_name") or ""
        if stored:
            path = UPLOADS_DIR / stored
            if path.is_file():
                path.unlink()
        try:
            import services.upload_cache as upload_cache

            upload_cache.delete_cache(file_id)
        except Exception:
            pass
        _write_index(kept)
        return True


def preview_delete(file_ids: list[str] | None) -> dict[str, list[dict[str, Any]]]:
    """Resolve selected library rows and packs that would be removed as a side effect."""
    by_id = {e.get("id"): e for e in list_files() if e.get("id")}
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in file_ids or []:
        fid = str(raw or "").strip()
        if not fid or fid in seen:
            continue
        entry = by_id.get(fid)
        if not entry:
            continue
        seen.add(fid)
        selected.append(entry)
    cascaded: list[dict[str, Any]] = []
    cascaded_ids: set[str] = set()
    for entry in selected:
        if is_multi_year(entry):
            continue
        for pack in packs_referencing(str(entry.get("id") or "")):
            pid = str(pack.get("id") or "")
            if not pid or pid in seen or pid in cascaded_ids:
                continue
            cascaded_ids.add(pid)
            cascaded.append(pack)
    return {"selected": selected, "cascaded": cascaded}


def delete_files(file_ids: list[str] | None) -> dict[str, Any]:
    """Delete selected library rows. Source CSV deletes still drop referencing packs."""
    preview = preview_delete(file_ids)
    before = {e.get("id") for e in list_files() if e.get("id")}
    for entry in preview["selected"]:
        fid = str(entry.get("id") or "")
        if fid and get_file(fid):
            delete_file(fid)
    after = {e.get("id") for e in list_files() if e.get("id")}
    removed_ids = [fid for fid in before if fid not in after]
    return {
        "removed_ids": removed_ids,
        "removed": len(removed_ids),
        "selected": len(preview["selected"]),
        "cascaded": len(preview["cascaded"]),
    }


def packs_referencing(file_id: str) -> list[dict[str, Any]]:
    """Multi-year packs that use ``file_id`` as a season source."""
    return [
        e
        for e in list_files()
        if is_multi_year(e) and file_id in configured_years(e).values()
    ]


def list_limited_tracking_divisions(
    *,
    file_id: str | None = None,
) -> list[str]:
    """Limited-stat leagues recorded on upload(s).

    When ``file_id`` is set, return that file's list. Otherwise union across the
    whole library (used by Profiles when snapshots span multiple exports).
    Save (fmsave) exports never contribute — their season stats are full-detail.
    """
    if file_id:
        entry = get_file(file_id)
        if not entry or is_fmsave_export(entry):
            return []
        raw = entry.get("limited_tracking_divisions") or []
        if isinstance(raw, list):
            return sorted({str(x).strip() for x in raw if str(x).strip()})
        return []
    found: set[str] = set()
    for entry in list_files():
        if is_fmsave_export(entry):
            continue
        raw = entry.get("limited_tracking_divisions") or []
        if not isinstance(raw, list):
            continue
        for name in raw:
            text = str(name).strip()
            if text and text not in ("-", "—"):
                found.add(text)
    return sorted(found)


def select_options(
    *,
    page: str | None = None,
    include_cache: bool = True,
) -> list[dict]:
    """Dash Select / Mantine options for eligible files.

    When ``include_cache`` is True and ``page`` is ``role_scores`` or ``stats``,
    labels include Ready / Stale / Not computed from upload precompute status.
    Ready files are listed first.

    Labels always lead with ``Single year`` or ``Multi-year (Y…)`` so the closed
    Select shows the kind. When both kinds are present, options are grouped under
    those headings for easier scanning.
    """
    entries = list_files(page=page)
    show_cache = bool(include_cache and page in {"role_scores", "stats"})
    sig_key = None
    status_by_id: dict[str, dict] = {}
    if show_cache:
        import services.upload_cache as upload_cache

        sig_key = upload_cache.signature_key()
        for entry in entries:
            status_by_id[str(entry.get("id") or "")] = upload_cache.cache_status_light(
                entry,
                page=page,
                sig_key=sig_key,
            )

    rank = {"ready": 0, "stale": 1, "missing": 2, "error": 3, "n/a": 4}

    def _status_rank(entry: dict) -> int:
        fid = str(entry.get("id") or "")
        st = (status_by_id.get(fid) or {}).get("status") or "n/a"
        return rank.get(st, 9)

    if show_cache:
        # Newest first within a status, then Ready → Stale → Not computed.
        entries = sorted(
            entries,
            key=lambda e: e.get("saved_at") or "",
            reverse=True,
        )
        entries = sorted(entries, key=_status_rank)

    single_opts: list[dict[str, str]] = []
    multi_opts: list[dict[str, str]] = []
    for entry in entries:
        name = display_label(entry)
        when = (entry.get("saved_at") or "")[:10]
        note = (entry.get("user_note") or "").strip()
        if is_multi_year(entry):
            years = configured_years(entry)
            slots = "+".join(f"Y{k}" for k in YEAR_KEYS if k in years)
            kind = f"Multi-year ({slots})" if slots else "Multi-year"
            bucket = multi_opts
        else:
            kind = "Single year"
            bucket = single_opts
        # Kind first so long names / closed Select still show single vs multi.
        label = f"{kind} · {name}" + player_count_suffix(entry)
        if when:
            label = f"{label} · {when}"
        if note:
            short = note if len(note) <= 40 else note[:37] + "…"
            label = f"{label} — {short}"
        if show_cache:
            st = status_by_id.get(str(entry.get("id") or "")) or {}
            cache_label = st.get("label")
            if cache_label and cache_label != "—":
                label = f"{label} · {cache_label}"
        bucket.append({"value": entry["id"], "label": label})

    if single_opts and multi_opts:
        return [
            {"group": "Single year", "items": single_opts},
            {"group": "Multi-year", "items": multi_opts},
        ]
    return single_opts + multi_opts


def list_view_files() -> list[Path]:
    ensure_dirs()
    files = []
    for path in sorted(VIEWS_DIR.iterdir()):
        if path.is_file() and path.name not in (".gitkeep", "README.md"):
            files.append(path)
    return files


def views_zip_bytes() -> bytes | None:
    """Zip all custom view files for a single download."""
    files = list_view_files()
    if not files:
        return None
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            zf.write(path, arcname=path.name)
    return buf.getvalue()
