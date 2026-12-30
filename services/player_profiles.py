"""Saved player profiles: named libraries of shortlist-style row snapshots.

Each library lives under ``data/profiles/packs/<id>/`` with ``meta.json``,
``index.json``, ``slot_depth.json``, ``depth_undo.json``, and ``export_staging.json``.
``active.json`` points at the current library (``{"id": null}`` means none —
the app default). Timestamped backups of a whole library live under
``data/profiles/backups/``. Legacy flat ``index.json`` / ``slot_depth.json``
are migrated once into a Default library.
"""
from __future__ import annotations

import json
import re
import shutil
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config.paths import (
    PROFILES_ACTIVE_PATH,
    PROFILES_BACKUPS_DIR,
    PROFILES_DIR,
    PROFILES_INDEX_PATH,
    PROFILES_PACKS_DIR,
)
import services.export_library as lib
from scoring.role_scorer import (
    default_partial_adjacency,
    is_fully_eligible,
    player_row_key,
    slot_foot_match,
)
from scoring.stats_scorer import player_key as stats_player_key

SAVED_FROM_LABELS = {
    "role_scores": "Role scores",
    "stats": "Player stats",
}

# Select / UI sentinel for “no active profile” (persisted as ``{"id": null}``).
NONE_LIBRARY_VALUE = "__none__"
NONE_LIBRARY_OPTION = {"label": "No profile", "value": NONE_LIBRARY_VALUE}

# Legacy flat path (pre multi-library); kept for migration only.
_LEGACY_SLOT_DEPTH_PATH = PROFILES_DIR / "slot_depth.json"
# Per-formation map key for profile ids removed from a slot (not part of depth lists).
_SLOT_EXCLUDED_KEY = "_excluded"
# Serialize index.json read-modify-write so refresh / save / delete cannot drop rows.
_INDEX_LOCK = threading.RLock()

# Identity fields copied from a scored role shortlist row into the snapshot.
ROLE_IDENTITY_KEYS = (
    "Name",
    "Unique ID",
    "Age",
    "Club",
    "Division",
    "Nation",
    "Second Nation",
    "Position",
    "Best Pos",
    "Style",
    "Height",
    "Left Foot",
    "Right Foot",
    "Inf",
    "Injury",
    "Injured On",
    "Time Missed",
    "Squad",
)


def _slugify(name: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "-", str(name or "").strip().lower()).strip("-")
    return text[:48] or "profile"


def _unique_library_id(name: str) -> str:
    base = _slugify(name)
    candidate = base
    index = 2
    while _library_dir(candidate).exists():
        candidate = f"{base}-{index}"
        index += 1
    return candidate


def _library_dir(library_id: str) -> Path:
    safe = "".join(ch for ch in str(library_id or "") if ch.isalnum() or ch in "-_")
    return PROFILES_PACKS_DIR / safe


def _meta_path(library_id: str) -> Path:
    return _library_dir(library_id) / "meta.json"


def _index_path(library_id: str | None = None) -> Path:
    return _library_dir(_resolve_library_id(library_id)) / "index.json"


def _slot_depth_path(library_id: str | None = None) -> Path:
    return _library_dir(_resolve_library_id(library_id)) / "slot_depth.json"


def _export_staging_path(library_id: str | None = None) -> Path:
    return _library_dir(_resolve_library_id(library_id)) / "export_staging.json"


def _depth_undo_path(library_id: str | None = None) -> Path:
    return _library_dir(_resolve_library_id(library_id)) / "depth_undo.json"


def _read_json(path: Path, fallback: Any) -> Any:
    if not path.is_file():
        return fallback
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def _normalize_meta(raw: Any, *, library_id: str) -> dict[str, Any]:
    payload = raw if isinstance(raw, dict) else {}
    name = str(payload.get("name") or library_id or "Profile").strip() or "Profile"
    return {
        "id": library_id,
        "name": name,
        "formation_id": str(payload.get("formation_id") or "").strip(),
        "created_at": str(payload.get("created_at") or "").strip(),
        "updated_at": str(payload.get("updated_at") or "").strip(),
    }


def _migrate_legacy_if_needed() -> None:
    """Move root index/slot_depth into packs/default once."""
    legacy_index = PROFILES_INDEX_PATH
    legacy_depth = _LEGACY_SLOT_DEPTH_PATH
    if not legacy_index.is_file() and not legacy_depth.is_file():
        return
    dest = _library_dir("default")
    if dest.exists() and (dest / "index.json").is_file():
        # Already have a default pack — archive leftovers if present.
        for path in (legacy_index, legacy_depth):
            if path.is_file():
                path.unlink()
        return
    dest.mkdir(parents=True, exist_ok=True)
    formation_id = ""
    if legacy_depth.is_file():
        depth = _read_json(legacy_depth, {})
        if isinstance(depth, dict) and depth:
            formation_id = str(next(iter(depth.keys())) or "").strip()
        target = dest / "slot_depth.json"
        if not target.exists():
            shutil.move(str(legacy_depth), str(target))
        elif legacy_depth.is_file():
            legacy_depth.unlink()
    else:
        _write_json(dest / "slot_depth.json", {})
    if legacy_index.is_file():
        target = dest / "index.json"
        if not target.exists():
            shutil.move(str(legacy_index), str(target))
        elif legacy_index.is_file():
            legacy_index.unlink()
    else:
        _write_json(dest / "index.json", [])
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if not formation_id:
        try:
            import services.formations as fm

            formation_id = fm.active_id() or ""
        except Exception:
            formation_id = ""
    _write_json(
        dest / "meta.json",
        {
            "id": "default",
            "name": "Default",
            "formation_id": formation_id,
            "created_at": now,
            "updated_at": now,
        },
    )
    if not PROFILES_ACTIVE_PATH.is_file():
        # Legacy packs keep their data; app-wide active stays unset by default.
        _write_json(PROFILES_ACTIVE_PATH, {"id": None})


def ensure_dirs() -> None:
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    PROFILES_PACKS_DIR.mkdir(parents=True, exist_ok=True)
    _migrate_legacy_if_needed()
    if not PROFILES_ACTIVE_PATH.is_file():
        _write_json(PROFILES_ACTIVE_PATH, {"id": None})
        return
    active = str(_read_json(PROFILES_ACTIVE_PATH, {}).get("id") or "").strip()
    # Stale pointer → clear to none (do not auto-pick a library).
    if active and not _library_dir(active).is_dir():
        _write_json(PROFILES_ACTIVE_PATH, {"id": None})


def list_library_ids() -> list[str]:
    if not PROFILES_PACKS_DIR.is_dir():
        return []
    return sorted(
        path.name
        for path in PROFILES_PACKS_DIR.iterdir()
        if path.is_dir() and (path / "meta.json").is_file()
    )


def normalize_library_id(library_id: str | None) -> str:
    """Map UI / store values to a real library id, or ``\"\"`` for none."""
    lid = str(library_id or "").strip()
    if not lid or lid in (NONE_LIBRARY_VALUE, "none", "null", "undefined"):
        return ""
    return lid


def _formation_display_name(formation_id: str) -> str:
    """Resolve a formation pack id to its stored display name."""
    fid = str(formation_id or "").strip()
    if not fid:
        return ""
    try:
        import services.formations as fm

        if not fm.exists(fid):
            return fid
        formation = fm.load(fid, persist=False)
        name = str((formation or {}).get("name") or "").strip()
        return name or fid
    except Exception:
        return fid


def library_options() -> list[dict[str, str]]:
    options = []
    for library_id in list_library_ids():
        meta = get_library(library_id)
        if not meta:
            continue
        formation_id = str(meta.get("formation_id") or "").strip()
        formation_label = _formation_display_name(formation_id) if formation_id else ""
        suffix = f" · {formation_label}" if formation_label else ""
        options.append(
            {
                "label": f"{meta.get('name') or library_id}{suffix}",
                "value": library_id,
            }
        )
    return options


def library_select_options(*, include_none: bool = True) -> list[dict[str, str]]:
    """Dropdown options for the Profiles active-library selector."""
    options = library_options()
    if include_none:
        return [dict(NONE_LIBRARY_OPTION), *options]
    return options


def select_value_for_active() -> str:
    """UI value for the active library selector (``NONE_LIBRARY_VALUE`` when unset)."""
    active = active_library_id()
    return active if active else NONE_LIBRARY_VALUE


def active_library_id() -> str:
    ensure_dirs()
    raw = _read_json(PROFILES_ACTIVE_PATH, {})
    library_id = str((raw or {}).get("id") or "").strip()
    if library_id and _library_dir(library_id).is_dir():
        return library_id
    return ""


def set_active_library(library_id: str | None) -> str:
    """Set the app-wide active profile library, or clear with None / none sentinel."""
    ensure_dirs()
    lid = normalize_library_id(library_id)
    if not lid:
        _write_json(PROFILES_ACTIVE_PATH, {"id": None})
        return ""
    if not _library_dir(lid).is_dir():
        raise ValueError("Profile library not found.")
    _write_json(PROFILES_ACTIVE_PATH, {"id": lid})
    return lid


def _resolve_library_id(library_id: str | None = None) -> str:
    lid = normalize_library_id(library_id)
    if lid:
        if not _library_dir(lid).is_dir():
            raise ValueError(f"Profile library not found: {lid}")
        return lid
    active = active_library_id()
    if not active:
        raise ValueError("No profile library is active.")
    return active


def get_library(library_id: str | None = None) -> dict[str, Any] | None:
    ensure_dirs()
    # Explicit none / missing active → no library (do not fall through to resolve).
    if library_id is not None and not normalize_library_id(library_id):
        return None
    try:
        lid = _resolve_library_id(library_id)
    except ValueError:
        return None
    path = _meta_path(lid)
    if not path.is_file():
        return None
    return _normalize_meta(_read_json(path, {}), library_id=lid)


def create_library(
    name: str,
    formation_id: str,
    *,
    library_id: str | None = None,
    activate: bool = True,
) -> dict[str, Any]:
    """Create an empty profile library. Formation is required."""
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    PROFILES_PACKS_DIR.mkdir(parents=True, exist_ok=True)
    _migrate_legacy_if_needed()
    label = str(name or "").strip()
    if not label:
        raise ValueError("Enter a profile name.")
    fid = str(formation_id or "").strip()
    if not fid:
        raise ValueError("Select a formation to create a profile.")
    try:
        import services.formations as fm

        if not fm.exists(fid):
            raise ValueError("Select a valid formation.")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Could not validate formation: {exc}") from exc
    lid = str(library_id or "").strip() or _unique_library_id(label)
    dest = _library_dir(lid)
    if dest.exists():
        raise ValueError(f"A profile named “{lid}” already exists.")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    meta = {
        "id": lid,
        "name": label,
        "formation_id": fid,
        "created_at": now,
        "updated_at": now,
    }
    dest.mkdir(parents=True, exist_ok=True)
    _write_json(dest / "meta.json", meta)
    _write_json(dest / "index.json", [])
    _write_json(dest / "slot_depth.json", {})
    _write_json(dest / "depth_undo.json", [])
    _write_json(dest / "export_staging.json", {"pending": []})
    if activate:
        set_active_library(lid)
    return _normalize_meta(meta, library_id=lid)


def update_library_formation(library_id: str | None, formation_id: str) -> dict[str, Any]:
    meta = get_library(library_id)
    if not meta:
        raise ValueError("Profile library not found.")
    fid = str(formation_id or "").strip()
    meta["formation_id"] = fid
    meta["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _write_json(_meta_path(meta["id"]), meta)
    return meta


def delete_library(library_id: str) -> bool:
    ensure_dirs()
    lid = str(library_id or "").strip()
    dest = _library_dir(lid)
    if not dest.is_dir():
        return False
    ids = list_library_ids()
    if len(ids) <= 1:
        raise ValueError("Cannot delete the only profile library.")
    shutil.rmtree(dest)
    if active_library_id() == lid:
        remaining = list_library_ids()
        if remaining:
            set_active_library(remaining[0])
    return True


_BACKUP_FORMAT = "fmscouter-profile-library"
_BACKUP_VERSION = 1
_BACKUP_PACK_FILES = (
    "meta.json",
    "index.json",
    "slot_depth.json",
    "depth_undo.json",
    "export_staging.json",
)


def _ensure_backups_dir() -> Path:
    PROFILES_BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    return PROFILES_BACKUPS_DIR


def _backup_path(filename: str) -> Path:
    name = Path(str(filename or "").strip()).name
    if not name or name != str(filename or "").strip() or ".." in name:
        raise ValueError("Invalid backup file.")
    if not name.endswith(".json"):
        raise ValueError("Backup must be a .json file.")
    return _ensure_backups_dir() / name


def _default_pack_payload(key: str) -> Any:
    if key == "meta.json":
        return {}
    if key == "index.json":
        return []
    if key == "slot_depth.json":
        return {}
    if key == "depth_undo.json":
        return []
    if key == "export_staging.json":
        return {"pending": []}
    return None


def build_library_backup_payload(library_id: str | None = None) -> dict[str, Any]:
    """Snapshot one library into a single JSON-serializable dict."""
    ensure_dirs()
    lid = _resolve_library_id(library_id)
    meta = get_library(lid)
    if not meta:
        raise ValueError("Profile library not found.")
    pack: dict[str, Any] = {}
    for filename in _BACKUP_PACK_FILES:
        path = _library_dir(lid) / filename
        pack[filename] = _read_json(path, _default_pack_payload(filename))
    # Prefer the live meta helper so id/name stay normalized.
    pack["meta.json"] = meta
    return {
        "format": _BACKUP_FORMAT,
        "version": _BACKUP_VERSION,
        "backed_up_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "library_id": lid,
        "files": pack,
    }


def backup_library(library_id: str | None = None) -> dict[str, Any]:
    """Write a timestamped backup JSON under ``data/profiles/backups/``.

    Returns ``{path, filename, library_id, name, backed_up_at, player_count}``.
    """
    payload = build_library_backup_payload(library_id)
    lid = str(payload["library_id"])
    meta = payload["files"].get("meta.json") or {}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"{lid}_{stamp}.json"
    path = _backup_path(filename)
    _write_json(path, payload)
    index = payload["files"].get("index.json") or []
    player_count = len(index) if isinstance(index, list) else 0
    return {
        "path": str(path),
        "filename": filename,
        "library_id": lid,
        "name": str(meta.get("name") or lid),
        "backed_up_at": payload["backed_up_at"],
        "player_count": player_count,
    }


def list_backups() -> list[dict[str, Any]]:
    """Newest-first list of backup files with labels for a select control."""
    _ensure_backups_dir()
    items: list[dict[str, Any]] = []
    for path in sorted(PROFILES_BACKUPS_DIR.glob("*.json"), reverse=True):
        if not path.is_file():
            continue
        raw = _read_json(path, {})
        if not isinstance(raw, dict) or raw.get("format") != _BACKUP_FORMAT:
            # Still list unknown JSON dumps so older manual copies can be picked.
            label = path.name
            items.append(
                {
                    "label": label,
                    "value": path.name,
                    "library_id": "",
                    "backed_up_at": "",
                    "name": path.stem,
                }
            )
            continue
        files = raw.get("files") if isinstance(raw.get("files"), dict) else {}
        meta = files.get("meta.json") if isinstance(files.get("meta.json"), dict) else {}
        lid = str(raw.get("library_id") or meta.get("id") or path.stem).strip()
        name = str(meta.get("name") or lid).strip() or lid
        backed_up_at = str(raw.get("backed_up_at") or "").strip()
        when = backed_up_at.replace("T", " ").replace("+00:00", " UTC")
        index = files.get("index.json") or []
        count = len(index) if isinstance(index, list) else 0
        suffix = f" · {count} players" if count else ""
        label = f"{name} · {when}{suffix}" if when else f"{name} · {path.name}{suffix}"
        items.append(
            {
                "label": label,
                "value": path.name,
                "library_id": lid,
                "backed_up_at": backed_up_at,
                "name": name,
            }
        )
    return items


def backup_options() -> list[dict[str, str]]:
    return [{"label": item["label"], "value": item["value"]} for item in list_backups()]


def restore_library_backup(
    filename: str,
    *,
    target_library_id: str | None = None,
    activate: bool = True,
) -> dict[str, Any]:
    """Restore a backup JSON into a library pack directory.

    Overwrites ``meta`` / ``index`` / ``slot_depth`` / ``depth_undo`` /
    ``export_staging`` for the target library. Creates the pack folder if
    needed. Returns the restored library meta.
    """
    ensure_dirs()
    path = _backup_path(filename)
    if not path.is_file():
        raise ValueError("Backup file not found.")
    raw = _read_json(path, {})
    if not isinstance(raw, dict):
        raise ValueError("Backup file is not valid JSON.")
    files = raw.get("files")
    # Allow a raw pack dump (keys are filenames) or the wrapped format.
    if isinstance(files, dict) and "meta.json" in files:
        pack_files = files
        source_id = str(raw.get("library_id") or "").strip()
    elif "meta.json" in raw and isinstance(raw.get("meta.json"), dict):
        pack_files = {key: raw[key] for key in _BACKUP_PACK_FILES if key in raw}
        source_id = str((raw.get("meta.json") or {}).get("id") or "").strip()
    else:
        raise ValueError("Unrecognized profile backup format.")
    meta_raw = pack_files.get("meta.json")
    if not isinstance(meta_raw, dict):
        raise ValueError("Backup is missing meta.json.")
    lid = str(target_library_id or source_id or meta_raw.get("id") or "").strip()
    if not lid:
        raise ValueError("Backup has no library id to restore into.")
    safe_lid = "".join(ch for ch in lid if ch.isalnum() or ch in "-_")
    if not safe_lid or safe_lid != lid:
        raise ValueError("Invalid library id in backup.")
    dest = _library_dir(lid)
    dest.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    meta = _normalize_meta(meta_raw, library_id=lid)
    meta["id"] = lid
    meta["updated_at"] = now
    if not meta.get("created_at"):
        meta["created_at"] = now
    for filename_key in _BACKUP_PACK_FILES:
        if filename_key == "meta.json":
            _write_json(dest / "meta.json", meta)
            continue
        payload = pack_files.get(filename_key, _default_pack_payload(filename_key))
        _write_json(dest / filename_key, payload)
    if activate:
        set_active_library(lid)
    return meta


def _read_slot_depth(library_id: str | None = None) -> dict[str, Any]:
    ensure_dirs()
    data = _read_json(_slot_depth_path(library_id), {})
    return data if isinstance(data, dict) else {}


def _write_slot_depth(payload: dict[str, Any], library_id: str | None = None) -> None:
    ensure_dirs()
    _write_json(_slot_depth_path(library_id), payload)


def read_depth_undo(library_id: str | None = None) -> list[dict[str, Any]]:
    """Recently removed restore tray entries for one profile library."""
    ensure_dirs()
    data = _read_json(_depth_undo_path(library_id), [])
    if not isinstance(data, list):
        return []
    return [item for item in data if isinstance(item, dict)]


def write_depth_undo(
    items: list[dict[str, Any]], library_id: str | None = None
) -> None:
    ensure_dirs()
    cleaned = [item for item in (items or []) if isinstance(item, dict)]
    _write_json(_depth_undo_path(library_id), cleaned)


def _read_export_staging(library_id: str | None = None) -> list[dict[str, Any]]:
    ensure_dirs()
    data = _read_json(_export_staging_path(library_id), {})
    if not isinstance(data, dict):
        return []
    pending = data.get("pending")
    if not isinstance(pending, list):
        return []
    return [item for item in pending if isinstance(item, dict)]


def _write_export_staging(
    pending: list[dict[str, Any]], library_id: str | None = None
) -> None:
    ensure_dirs()
    cleaned = [
        {
            "profile_id": str(item.get("profile_id") or "").strip(),
            "role_column": str(item.get("role_column") or "").strip(),
            "saved_at": str(item.get("saved_at") or "").strip(),
        }
        for item in pending
        if isinstance(item, dict)
        and str(item.get("profile_id") or "").strip()
        and str(item.get("role_column") or "").strip()
    ]
    _write_json(_export_staging_path(library_id), {"pending": cleaned})


def stage_role_export(
    profile_id: str,
    role_column: str,
    *,
    library_id: str | None = None,
    saved_at: str | None = None,
) -> None:
    """Queue a Role-scores export for the next Refresh exports on Profiles."""
    pid = str(profile_id or "").strip()
    role = str(role_column or "").strip()
    if not pid or not role or "+" not in role:
        return
    pending = _read_export_staging(library_id)
    pending = [
        item
        for item in pending
        if str(item.get("profile_id") or "").strip() != pid
    ]
    pending.append(
        {
            "profile_id": pid,
            "role_column": role,
            "saved_at": saved_at or _utc_now_iso(),
        }
    )
    _write_export_staging(pending, library_id)


def pending_staged_export_count(library_id: str | None = None) -> int:
    """How many Role-scores exports are waiting for Refresh exports."""
    lid = normalize_library_id(library_id) or active_library_id()
    if not lid:
        return 0
    pending = _read_export_staging(lid)
    if not pending:
        return 0
    valid_ids = {
        str(entry.get("id") or "").strip()
        for entry in _read_index(lid)
        if str(entry.get("id") or "").strip()
    }
    return sum(
        1
        for item in pending
        if str(item.get("profile_id") or "").strip() in valid_ids
    )


def profile_ids_in_slot_depth(
    *,
    library_id: str | None = None,
    formation_id: str | None = None,
) -> set[str]:
    """Profile ids listed on any formation slot depth (not the excluded map)."""
    store = _read_slot_depth(library_id)
    ids: set[str] = set()
    pack_filter = str(formation_id or "").strip()
    for pack, pack_map in store.items():
        if pack_filter and str(pack) != pack_filter:
            continue
        if not isinstance(pack_map, dict):
            continue
        for key, raw in pack_map.items():
            if str(key) == _SLOT_EXCLUDED_KEY or not isinstance(raw, list):
                continue
            ids.update(str(pid).strip() for pid in raw if str(pid or "").strip())
    return ids


def _slot_key(slot_index: int | str) -> str:
    try:
        return str(int(slot_index))
    except (TypeError, ValueError):
        return str(slot_index or "").strip()


def get_slot_order_ids(
    formation_id: str | None,
    slot_index: int | str,
    role_column: str,
    *,
    seed: bool = True,
    library_id: str | None = None,
) -> list[str]:
    """Return ordered profile ids for one formation slot (empty when first opened)."""
    pack = str(formation_id or "").strip()
    role = str(role_column or "").strip()
    key = _slot_key(slot_index)
    if not pack or not role or key == "" or key == _SLOT_EXCLUDED_KEY:
        return [
            str(entry.get("id") or "")
            for entry in ordered_profiles_for_role(role, library_id=library_id)
            if str(entry.get("id") or "")
        ]
    # Pin the library for the whole read/cleanup/write. Dash is threaded, so a
    # library switch mid-call must not clean this slot against another pack or
    # write the result into the newly active library.
    lid = _resolve_library_id(library_id)
    with _INDEX_LOCK:
        store = _read_slot_depth(lid)
        pack_map = store.get(pack) if isinstance(store.get(pack), dict) else {}
        raw = pack_map.get(key)
        if isinstance(raw, list):
            # Only keep profiles that still exist *and* match this slot's role.
            # Stale ids from older non-bucket hybrids (e.g. CHM+WCM-OOP on an
            # AM-CHM+WCM-OOP slot) used to linger in the list and confuse depth
            # order / Refresh for shared RAM/LAM-style slots.
            by_id = {
                str(entry.get("id") or "").strip(): entry
                for entry in list_role_profiles(lid)
                if str(entry.get("id") or "").strip()
            }
            cleaned = [
                pid
                for pid in (str(item or "").strip() for item in raw)
                if pid and _entry_role(by_id.get(pid) or {}) == role
            ]
            if cleaned != [str(item or "").strip() for item in raw if str(item or "").strip()]:
                pack_map = dict(pack_map)
                pack_map[key] = cleaned
                store[pack] = pack_map
                _write_slot_depth(store, lid)
            return cleaned
        if not seed:
            return []
        pack_map = dict(pack_map)
        pack_map[key] = []
        store[pack] = pack_map
        _write_slot_depth(store, lid)
        return []


def set_slot_order_ids(
    formation_id: str | None,
    slot_index: int | str,
    ordered_profile_ids: list[str],
    *,
    library_id: str | None = None,
) -> None:
    pack = str(formation_id or "").strip()
    key = _slot_key(slot_index)
    if not pack or key == "" or key == _SLOT_EXCLUDED_KEY:
        return
    lid = _resolve_library_id(library_id)
    with _INDEX_LOCK:
        store = _read_slot_depth(lid)
        pack_map = dict(store.get(pack) or {}) if isinstance(store.get(pack), dict) else {}
        pack_map[key] = [
            str(pid).strip() for pid in ordered_profile_ids if str(pid or "").strip()
        ]
        store[pack] = pack_map
        _write_slot_depth(store, lid)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _slot_excluded_map(pack_map: dict[str, Any]) -> dict[str, dict[str, str]]:
    raw = pack_map.get(_SLOT_EXCLUDED_KEY)
    if not isinstance(raw, dict):
        return {}
    out: dict[str, dict[str, str]] = {}
    for slot_key, payload in raw.items():
        if not isinstance(payload, dict):
            continue
        times: dict[str, str] = {}
        for pid, at in payload.items():
            pid_s = str(pid or "").strip()
            at_s = str(at or "").strip()
            if pid_s and at_s:
                times[pid_s] = at_s
        if times:
            out[str(slot_key)] = times
    return out


def get_slot_excluded_at(
    formation_id: str | None,
    slot_index: int | str,
    *,
    library_id: str | None = None,
) -> dict[str, str]:
    """Return profile_id → excluded_at for one slot (removed until restore / re-export)."""
    pack = str(formation_id or "").strip()
    key = _slot_key(slot_index)
    if not pack or key == "" or key == _SLOT_EXCLUDED_KEY:
        return {}
    lid = _resolve_library_id(library_id)
    store = _read_slot_depth(lid)
    pack_map = store.get(pack) if isinstance(store.get(pack), dict) else {}
    return dict(_slot_excluded_map(pack_map).get(key) or {})


def _write_slot_excluded_map(
    formation_id: str | None,
    slot_index: int | str,
    times: dict[str, str],
    *,
    library_id: str | None = None,
) -> None:
    pack = str(formation_id or "").strip()
    key = _slot_key(slot_index)
    if not pack or key == "" or key == _SLOT_EXCLUDED_KEY:
        return
    lid = _resolve_library_id(library_id)
    with _INDEX_LOCK:
        store = _read_slot_depth(lid)
        pack_map = dict(store.get(pack) or {}) if isinstance(store.get(pack), dict) else {}
        excluded = _slot_excluded_map(pack_map)
        cleaned = {
            pid: at
            for pid, at in times.items()
            if str(pid or "").strip() and str(at or "").strip()
        }
        if cleaned:
            excluded[key] = cleaned
        else:
            excluded.pop(key, None)
        if excluded:
            pack_map[_SLOT_EXCLUDED_KEY] = excluded
        else:
            pack_map.pop(_SLOT_EXCLUDED_KEY, None)
        store[pack] = pack_map
        _write_slot_depth(store, lid)


def mark_slot_excluded(
    formation_id: str | None,
    slot_index: int | str,
    profile_ids: list[str],
    *,
    library_id: str | None = None,
) -> None:
    lid = _resolve_library_id(library_id)
    times = get_slot_excluded_at(formation_id, slot_index, library_id=lid)
    now = _utc_now_iso()
    changed = False
    for raw in profile_ids:
        pid = str(raw or "").strip()
        if not pid:
            continue
        times[pid] = now
        changed = True
    if changed:
        _write_slot_excluded_map(formation_id, slot_index, times, library_id=lid)


def clear_slot_excluded(
    formation_id: str | None,
    slot_index: int | str,
    profile_ids: list[str],
    *,
    library_id: str | None = None,
) -> None:
    lid = _resolve_library_id(library_id)
    times = get_slot_excluded_at(formation_id, slot_index, library_id=lid)
    if not times:
        return
    next_times = dict(times)
    changed = False
    for raw in profile_ids:
        pid = str(raw or "").strip()
        if pid and pid in next_times:
            next_times.pop(pid, None)
            changed = True
    if changed:
        _write_slot_excluded_map(formation_id, slot_index, next_times, library_id=lid)


def _still_excluded_ids(
    excluded_at: dict[str, str],
    entries_by_id: dict[str, dict[str, Any]],
) -> set[str]:
    """Ids that stay off the slot: no row, or not re-exported after the remove."""
    held: set[str] = set()
    for pid, at in excluded_at.items():
        entry = entries_by_id.get(pid)
        if not entry:
            held.add(pid)
            continue
        saved = str(entry.get("saved_at") or "").strip()
        if not saved or saved <= str(at):
            held.add(pid)
    return held


def _slot_foot_thresholds():
    import services.ui_settings as us

    return us.load().get("foot_thresholds")


def _formation_slot_foot_reqs(
    formation_id: str | None, slot_index: int | str
) -> tuple[str, str]:
    """Return ``(foot_left, foot_right)`` for a formation slot index."""
    import services.formations as fm

    pack = str(formation_id or "").strip()
    if not pack or not fm.exists(pack):
        return ("none", "none")
    try:
        index = int(slot_index)
    except (TypeError, ValueError):
        return ("none", "none")
    formation = fm.load(pack, persist=False)
    slots = formation.get("slots") or []
    if index < 0 or index >= len(slots):
        return ("none", "none")
    slot = slots[index] if isinstance(slots[index], dict) else {}
    return (
        str(slot.get("foot_left") or "none"),
        str(slot.get("foot_right") or "none"),
    )


def _entry_foot_row(entry: dict[str, Any] | None) -> dict[str, Any]:
    row = (entry or {}).get("row") if isinstance(entry, dict) else None
    payload = row if isinstance(row, dict) else {}
    return {
        "Left Foot": payload.get("Left Foot") or "",
        "Right Foot": payload.get("Right Foot") or "",
    }


def profile_matches_slot_foot(
    entry: dict[str, Any] | None,
    *,
    foot_left: str | None = None,
    foot_right: str | None = None,
    thresholds=None,
) -> bool:
    """Whether a profile snapshot satisfies optional formation-slot foot gates."""
    return slot_foot_match(
        _entry_foot_row(entry),
        foot_left=foot_left,
        foot_right=foot_right,
        thresholds=thresholds if thresholds is not None else _slot_foot_thresholds(),
    )


def ordered_profiles_for_slot(
    formation_id: str | None,
    slot_index: int | str,
    role_column: str,
    *,
    entries: list[dict[str, Any]] | None = None,
    foot_left: str | None = None,
    foot_right: str | None = None,
    foot_thresholds=None,
    library_id: str | None = None,
) -> list[dict[str, Any]]:
    """Profiles for one formation slot in that slot’s depth order.

    Pass ``entries`` to reuse a preloaded role-profile list (avoids re-reading
    the library index when many slots are resolved in one request). Optional
    ``foot_left`` / ``foot_right`` (min strength ``1``–``6``) hide players who
    do not meet the formation slot’s foot gates; when omitted, requirements
    are read from the saved formation pack.
    """
    from services.formations import FOOT_REQ_NONE, _normalize_foot_req

    role = str(role_column or "").strip()
    lid = library_id
    ids = get_slot_order_ids(
        formation_id, slot_index, role, seed=True, library_id=lid
    )
    source = entries if entries is not None else list_role_profiles(lid)
    by_id = {
        str(entry.get("id") or ""): entry
        for entry in source
        if _entry_role(entry) == role
    }
    ordered = [by_id[pid] for pid in ids if pid in by_id]
    if foot_left is None and foot_right is None:
        foot_left, foot_right = _formation_slot_foot_reqs(formation_id, slot_index)
    left_n = _normalize_foot_req(foot_left)
    right_n = _normalize_foot_req(foot_right)
    if left_n == FOOT_REQ_NONE and right_n == FOOT_REQ_NONE:
        return ordered
    return [
        entry
        for entry in ordered
        if profile_matches_slot_foot(
            entry,
            foot_left=left_n,
            foot_right=right_n,
            thresholds=foot_thresholds,
        )
    ]


def profile_used_in_formation_slots(
    formation_id: str | None,
    profile_id: str,
    *,
    except_slot: int | str | None = None,
    library_id: str | None = None,
) -> bool:
    pack = str(formation_id or "").strip()
    pid = str(profile_id or "").strip()
    if not pack or not pid:
        return False
    store = _read_slot_depth(library_id)
    pack_map = store.get(pack) if isinstance(store.get(pack), dict) else {}
    skip = _slot_key(except_slot) if except_slot is not None else None
    for key, ids in pack_map.items():
        if str(key) == _SLOT_EXCLUDED_KEY:
            continue
        if skip is not None and str(key) == skip:
            continue
        if not isinstance(ids, list):
            continue
        if pid in {str(item).strip() for item in ids}:
            return True
    return False


def remove_from_slot_depth(
    formation_id: str | None,
    slot_index: int | str,
    profile_id: str,
    role_column: str,
    *,
    library_id: str | None = None,
) -> dict[str, Any] | None:
    """Remove a player from one slot’s depth only.

    Deletes the shortlist row only when no other slot in this formation still
    references the same profile id. Removals are remembered so auto-rank /
    Refresh exports do not put the player back until restore or a newer export.
    """
    pack = str(formation_id or "").strip()
    role = str(role_column or "").strip()
    pid = str(profile_id or "").strip()
    if not pack or not role or not pid:
        return None
    lid = _resolve_library_id(library_id)
    entry = get_profile(pid, lid)
    if not entry or _entry_role(entry) != role:
        # Still allow removing a stale id from the slot list.
        entry = None
    ids = get_slot_order_ids(pack, slot_index, role, seed=True, library_id=lid)
    if pid not in ids:
        return None
    next_ids = [item for item in ids if item != pid]
    set_slot_order_ids(pack, slot_index, next_ids, library_id=lid)
    mark_slot_excluded(pack, slot_index, [pid], library_id=lid)
    deleted_from_table = False
    snapshot = dict(entry) if entry else {"id": pid, "role_column": role}
    if entry and not profile_used_in_formation_slots(
        pack, pid, except_slot=slot_index, library_id=lid
    ):
        popped = pop_profile(pid, library_id=lid)
        if popped:
            snapshot = popped
            deleted_from_table = True
    return {
        "formation_id": pack,
        "slot": int(_slot_key(slot_index)) if _slot_key(slot_index).isdigit() else slot_index,
        "role": role,
        "entries": [snapshot],
        "deleted_from_table": deleted_from_table,
    }


def delete_profile_with_slot_cleanup(
    profile_id: str,
    *,
    formation_id: str | None = None,
    formation_slots: list[dict[str, Any]] | None = None,
    library_id: str | None = None,
) -> dict[str, Any] | None:
    """Delete a shortlist profile and strip it from formation slot lists.

    Returns an undo payload compatible with ``restore_to_slot_depth``.
    """
    pid = str(profile_id or "").strip()
    if not pid:
        return None
    lid = _resolve_library_id(library_id)
    entry = get_profile(pid, lid)
    if not entry:
        return None
    role = _entry_role(entry)
    pack = str(formation_id or "").strip()
    slot_refs: list[dict[str, Any]] = []
    for slot in list(formation_slots or []):
        if not isinstance(slot, dict):
            continue
        slot_role = str(slot.get("column") or role or "").strip()
        if not pack or not slot_role:
            continue
        try:
            slot_index = slot["index"]
        except KeyError:
            continue
        ids = get_slot_order_ids(
            pack, slot_index, slot_role, seed=True, library_id=lid
        )
        if pid not in ids:
            continue
        set_slot_order_ids(
            pack,
            slot_index,
            [item for item in ids if item != pid],
            library_id=lid,
        )
        mark_slot_excluded(pack, slot_index, [pid], library_id=lid)
        slot_refs.append(
            {
                "slot": int(_slot_key(slot_index))
                if _slot_key(slot_index).isdigit()
                else slot_index,
                "role": slot_role,
                "slot_label": str(
                    slot.get("display_label") or slot.get("label") or ""
                ).strip(),
            }
        )
    popped = pop_profile(pid, library_id=lid)
    if not popped:
        return None
    primary = slot_refs[0] if slot_refs else None
    return {
        "formation_id": pack,
        "slot": primary["slot"] if primary else None,
        "role": (primary["role"] if primary else role) or role,
        "slot_label": (
            primary["slot_label"]
            if primary and primary.get("slot_label")
            else "Shortlist"
        ),
        "slot_refs": slot_refs,
        "entries": [popped],
        "deleted_from_table": True,
        "source": "table",
    }


def restore_to_slot_depth(
    item: dict[str, Any], *, library_id: str | None = None
) -> list[dict[str, Any]]:
    """Restore undo item to the bottom of its formation slot depth."""
    if not isinstance(item, dict):
        return []
    pack = str(item.get("formation_id") or "").strip()
    role = str(item.get("role") or "").strip()
    slot_index = item.get("slot")
    entries = list(item.get("entries") or [])
    if not entries:
        return []
    lid = _resolve_library_id(library_id)
    if item.get("deleted_from_table"):
        restored = restore_profiles_at_depth_bottom(entries, library_id=lid)
    else:
        restored = []
        for raw in entries:
            if not isinstance(raw, dict):
                continue
            pid = str(raw.get("id") or "").strip()
            live = get_profile(pid, lid) if pid else None
            if live is None:
                restored.extend(
                    restore_profiles_at_depth_bottom([raw], library_id=lid)
                )
            else:
                restored.append(dict(live))
    if not restored:
        return []

    refs = [
        ref
        for ref in list(item.get("slot_refs") or [])
        if isinstance(ref, dict) and ref.get("slot") is not None
    ]
    if not refs and slot_index is not None and role:
        refs = [{"slot": slot_index, "role": role}]
    if not pack or not refs:
        return restored

    for ref in refs:
        ref_role = str(ref.get("role") or role or "").strip()
        ref_slot = ref.get("slot")
        if not ref_role or ref_slot is None:
            continue
        foot_left, foot_right = _formation_slot_foot_reqs(pack, ref_slot)
        thresholds = _slot_foot_thresholds()
        ids = get_slot_order_ids(
            pack, ref_slot, ref_role, seed=True, library_id=lid
        )
        restored_ids: list[str] = []
        for entry in restored:
            pid = str(entry.get("id") or "").strip()
            if not pid:
                continue
            if not profile_matches_slot_foot(
                entry,
                foot_left=foot_left,
                foot_right=foot_right,
                thresholds=thresholds,
            ):
                continue
            ids = [item_id for item_id in ids if item_id != pid]
            ids.append(pid)
            restored_ids.append(pid)
        set_slot_order_ids(pack, ref_slot, ids, library_id=lid)
        clear_slot_excluded(pack, ref_slot, restored_ids, library_id=lid)
    return restored


def auto_rank_slot_by_score(
    formation_id: str | None,
    slot_index: int | str,
    role_column: str,
    *,
    library_id: str | None = None,
) -> int:
    """Reorder one slot’s current depth by Score (then Ovr); do not re-add removals."""
    role = str(role_column or "").strip()
    if not role:
        return 0
    lid = _resolve_library_id(library_id)
    current_ids = get_slot_order_ids(
        formation_id, slot_index, role, seed=True, library_id=lid
    )
    by_id = {
        str(entry.get("id") or "").strip(): entry
        for entry in list_role_profiles(lid)
        if _entry_role(entry) == role and str(entry.get("id") or "").strip()
    }
    ordered = sorted(
        [by_id[pid] for pid in current_ids if pid in by_id],
        key=_score_name_sort_key,
    )
    ids = [str(entry.get("id") or "") for entry in ordered if entry.get("id")]
    set_slot_order_ids(formation_id, slot_index, ids, library_id=lid)
    return len(ids)


def _export_pending_handled_on_slots(
    profile_id: str,
    role_column: str,
    *,
    formation_id: str,
    slots: list[dict[str, Any]],
    entries_by_id: dict[str, dict[str, Any]],
    foot_thresholds=None,
    library_id: str | None = None,
) -> bool:
    """True when a staged export is on or excluded from every matching slot."""
    pid = str(profile_id or "").strip()
    role = str(role_column or "").strip()
    if not pid or not role:
        return True
    entry = entries_by_id.get(pid)
    thresholds = (
        foot_thresholds if foot_thresholds is not None else _slot_foot_thresholds()
    )
    role_matched = False
    foot_eligible = False
    for slot in slots:
        if not isinstance(slot, dict):
            continue
        slot_role = str(slot.get("column") or "").strip()
        if slot_role != role:
            continue
        try:
            slot_index = slot["index"]
        except KeyError:
            continue
        role_matched = True
        if not profile_matches_slot_foot(
            entry,
            foot_left=slot.get("foot_left"),
            foot_right=slot.get("foot_right"),
            thresholds=thresholds,
        ):
            continue
        foot_eligible = True
        current = get_slot_order_ids(
            formation_id, slot_index, role, seed=True, library_id=library_id
        )
        if pid in current:
            continue
        excluded_at = get_slot_excluded_at(
            formation_id, slot_index, library_id=library_id
        )
        still_excluded = _still_excluded_ids(excluded_at, entries_by_id)
        if pid in still_excluded:
            continue
        return False
    if not role_matched:
        return False
    # Role is on the formation but every copy fails the foot gate — nothing to load.
    if not foot_eligible:
        return True
    return True


def sync_formation_depth_from_exports(
    formation_id: str | None,
    slots: list[dict[str, Any]],
    *,
    library_id: str | None = None,
) -> int:
    """Pull staged Role-score exports into formation slots (append at bottom only).

    Each staged profile is added to every formation slot whose role column
    matches (e.g. shared RW/LW hybrids), unless it is already listed or
    excluded on that slot, or fails that slot’s left/right foot requirement.
    Existing slot order is preserved; removed players stay excluded until
    restore or a newer export (saved_at after the remove).
    """
    pack = str(formation_id or "").strip()
    if not pack or not slots:
        return 0
    lid = _resolve_library_id(library_id)
    pending = _read_export_staging(lid)
    if not pending:
        return 0

    role_profiles = list_role_profiles(lid)
    by_id = {
        str(entry.get("id") or "").strip(): entry
        for entry in role_profiles
        if str(entry.get("id") or "").strip()
    }
    foot_thresholds = _slot_foot_thresholds()
    total_added = 0

    for slot in slots:
        if not isinstance(slot, dict):
            continue
        try:
            slot_index = slot["index"]
        except KeyError:
            continue
        role = str(slot.get("column") or "").strip()
        if not role:
            continue

        current = get_slot_order_ids(
            pack, slot_index, role, seed=True, library_id=lid
        )
        kept = [
            pid
            for pid in current
            if pid in by_id
            and profile_matches_slot_foot(
                by_id[pid],
                foot_left=slot.get("foot_left"),
                foot_right=slot.get("foot_right"),
                thresholds=foot_thresholds,
            )
        ]
        present = set(kept)
        excluded_at = get_slot_excluded_at(pack, slot_index, library_id=lid)
        still_excluded = _still_excluded_ids(excluded_at, by_id)
        if set(excluded_at) != still_excluded:
            pruned = {
                pid: excluded_at[pid] for pid in still_excluded if pid in excluded_at
            }
            _write_slot_excluded_map(pack, slot_index, pruned, library_id=lid)

        staged_entries: list[dict[str, Any]] = []
        for item in pending:
            pid = str(item.get("profile_id") or "").strip()
            item_role = str(item.get("role_column") or "").strip()
            if not pid or item_role != role:
                continue
            if pid in present or pid in still_excluded:
                continue
            entry = by_id.get(pid)
            if not entry or _entry_role(entry) != role:
                continue
            if not profile_matches_slot_foot(
                entry,
                foot_left=slot.get("foot_left"),
                foot_right=slot.get("foot_right"),
                thresholds=foot_thresholds,
            ):
                continue
            staged_entries.append(entry)

        staged_entries.sort(key=_score_name_sort_key)
        append_ids = [
            str(entry.get("id") or "").strip()
            for entry in staged_entries
            if str(entry.get("id") or "").strip()
        ]
        new_ids = kept + append_ids
        if new_ids != current:
            set_slot_order_ids(pack, slot_index, new_ids, library_id=lid)
        if append_ids:
            total_added += len(append_ids)

    remaining = [
        item
        for item in pending
        if not _export_pending_handled_on_slots(
            str(item.get("profile_id") or "").strip(),
            str(item.get("role_column") or "").strip(),
            formation_id=pack,
            slots=slots,
            entries_by_id=by_id,
            foot_thresholds=foot_thresholds,
            library_id=lid,
        )
    ]
    if len(remaining) != len(pending):
        _write_export_staging(remaining, lid)
    return total_added


def reinstate_exported_profile_on_slots(
    profile_id: str,
    *,
    library_id: str | None = None,
) -> int:
    """After a Role-scores export, put a profile back on slots that had removed it.

    Brand-new exports (never removed from a slot) are unchanged — use Refresh
    exports to pull those in. Returns how many slots were reinstated.
    """
    pid = str(profile_id or "").strip()
    if not pid:
        return 0
    lid = _resolve_library_id(library_id)
    entry = get_profile(pid, lid)
    thresholds = _slot_foot_thresholds()
    changed = 0
    with _INDEX_LOCK:
        store = _read_slot_depth(lid)
        for pack, raw_map in list(store.items()):
            if not isinstance(raw_map, dict):
                continue
            excluded = _slot_excluded_map(raw_map)
            touched_slots = [key for key, times in excluded.items() if pid in times]
            if not touched_slots:
                continue
            pack_map = dict(raw_map)
            excluded = _slot_excluded_map(pack_map)
            for slot_key in touched_slots:
                times = dict(excluded.get(slot_key) or {})
                if pid not in times:
                    continue
                times.pop(pid, None)
                if times:
                    excluded[slot_key] = times
                else:
                    excluded.pop(slot_key, None)
                foot_left, foot_right = _formation_slot_foot_reqs(pack, slot_key)
                if not profile_matches_slot_foot(
                    entry,
                    foot_left=foot_left,
                    foot_right=foot_right,
                    thresholds=thresholds,
                ):
                    changed += 1
                    continue
                raw_ids = pack_map.get(slot_key)
                ids = (
                    [str(item).strip() for item in raw_ids if str(item or "").strip()]
                    if isinstance(raw_ids, list)
                    else []
                )
                if pid not in ids:
                    ids.append(pid)
                pack_map[slot_key] = ids
                changed += 1
            if excluded:
                pack_map[_SLOT_EXCLUDED_KEY] = excluded
            else:
                pack_map.pop(_SLOT_EXCLUDED_KEY, None)
            store[str(pack)] = pack_map
        if changed:
            _write_slot_depth(store, lid)
    return changed


def _read_index(library_id: str | None = None) -> list[dict[str, Any]]:
    ensure_dirs()
    path = _index_path(library_id)
    data = _read_json(path, [])
    return data if isinstance(data, list) else []


def _write_index(entries: list[dict[str, Any]], library_id: str | None = None) -> None:
    ensure_dirs()
    _write_json(_index_path(library_id), list(entries or []))


def split_player_key(key: str) -> tuple[str, str]:
    """Split ``Name|Unique ID`` (or legacy ``Name|Club``) into (name, rest)."""
    text = str(key or "").strip()
    if "|" in text:
        name, rest = text.split("|", 1)
        return name.strip(), rest.strip()
    return text, ""


def _norm_player_name(value: Any) -> str:
    return str(value or "").strip().casefold()


def _profile_unique_id(profile: dict[str, Any]) -> str:
    row = profile.get("row") or {}
    uid = str(row.get("Unique ID") or "").strip()
    if uid:
        return uid
    _name, rest = split_player_key(profile.get("player_key") or "")
    # FM Unique IDs are numeric; legacy keys used club names here.
    return rest if rest.isdigit() else ""


def _index_by_unique_id(
    items: list[Any],
    *,
    uid_of,
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for item in items:
        uid = str(uid_of(item) or "").strip()
        if uid:
            out[uid] = item
    return out


def _index_by_player_name(
    items: list[Any],
    *,
    name_of,
) -> dict[str, list[Any]]:
    """Group file rows/players by casefolded name (legacy fallback)."""
    out: dict[str, list[Any]] = {}
    for item in items:
        name = _norm_player_name(name_of(item))
        if not name:
            continue
        out.setdefault(name, []).append(item)
    return out


def _pick_name_match(
    candidates: list[Any],
    *,
    preferred_club: str = "",
    club_of,
) -> Any | None:
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    club = _norm_player_name(preferred_club)
    if club:
        for item in candidates:
            if _norm_player_name(club_of(item)) == club:
                return item
    return candidates[0]


def _match_file_player(
    profile: dict[str, Any],
    *,
    by_uid: dict[str, Any],
    by_name: dict[str, list[Any]],
    club_of,
) -> Any | None:
    uid = _profile_unique_id(profile)
    if uid and uid in by_uid:
        return by_uid[uid]
    name, club = profile_identity(profile)
    name_key = _norm_player_name(name)
    if not name_key:
        return None
    return _pick_name_match(
        by_name.get(name_key) or [],
        preferred_club=club,
        club_of=club_of,
    )


def profile_identity(profile: dict[str, Any]) -> tuple[str, str]:
    row = profile.get("row") or {}
    name = str(row.get("Name") or "").strip()
    club = str(row.get("Club") or "").strip()
    if name:
        return name, club
    name, rest = split_player_key(profile.get("player_key") or "")
    if rest.isdigit():
        return name, club
    return name, rest or club


def profile_upsert_key(entry: dict[str, Any]) -> tuple[str, str]:
    """Dedup by player + role (role blank for stats/percentile saves)."""
    return (
        entry.get("player_key") or "",
        entry.get("role_column") or "",
    )


def _clean_cell(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (int, float, bool)):
        return value
    # Nested multi-year maps / lists must not be stringified.
    if isinstance(value, (dict, list, tuple)):
        return value
    text = str(value).strip()
    if text in ("", "-", "—"):
        return None
    return text


def _clean_snapshot_dict(row: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(row, dict):
        return {}
    return {key: _clean_cell(value) for key, value in row.items()}


_MULTI_YEAR_ROW_KEYS = (
    "multi_year",
    "multi_year_status",
    "years_present",
    "role_scores_by_year",
    "role_scores_combined",
)


def _attach_multi_year_row_fields(
    out: dict[str, Any],
    scored_row: dict[str, Any],
    role_column: str,
) -> None:
    """Copy multi-year presence / growth fields onto a role snapshot row."""
    for key in _MULTI_YEAR_ROW_KEYS:
        if key not in scored_row:
            continue
        val = scored_row.get(key)
        if key in ("role_scores_by_year", "role_scores_combined", "years_present"):
            if isinstance(val, (dict, list)):
                out[key] = val
            continue
        out[key] = val
    if not role_column:
        return
    for suffix in ("Y1", "Y2", "Y3", "Combined"):
        stamp_key = f"{role_column} ({suffix})"
        if stamp_key in scored_row:
            out[stamp_key] = scored_row.get(stamp_key)


def build_role_row_snapshot(
    scored_row: dict[str, Any],
    role_column: str,
    *,
    percentiles: dict[str, Any] | None = None,
    minutes: Any = None,
) -> dict[str, Any]:
    """Preserve the computed row and add normalized role snapshot fields."""
    out = _clean_snapshot_dict(scored_row)
    _attach_multi_year_row_fields(out, scored_row, role_column)
    score = scored_row.get(role_column)
    try:
        score_f = float(score) if score not in (None, "", "-", "—") else None
    except (TypeError, ValueError):
        score_f = None
    out["Role"] = role_column
    out["Score"] = score_f
    out["Eligible"] = is_fully_eligible(scored_row.get(f"{role_column} eligible"))
    pct_keys = (
        "overall",
        "overall_color",
        "defending",
        "defending_color",
        "defending_label",
        "final_third",
        "final_third_color",
        "final_third_label",
        "possession",
        "possession_color",
        "possession_label",
        "Minutes",
    )
    if percentiles:
        for key in pct_keys:
            if key in percentiles:
                out[key] = percentiles.get(key)
    if minutes is not None and out.get("Minutes") in (None, ""):
        out["Minutes"] = minutes
    return out


def percentile_fields_from_stats_player(
    player: dict[str, Any] | None,
    *,
    settings=None,
    metric_p100: dict[str, float] | None = None,
    metric_p0: dict[str, float] | None = None,
    cohort_players: list[dict[str, Any]] | None = None,
    banding_ctx=None,
    pos_group: str | None = None,
) -> dict[str, Any]:
    """Subset of ``build_stats_row_snapshot`` used when enriching role saves."""
    if not player:
        return {}
    snap = build_stats_row_snapshot(
        player,
        settings=settings,
        metric_p100=metric_p100,
        metric_p0=metric_p0,
        cohort_players=cohort_players,
        banding_ctx=banding_ctx,
        pos_group=pos_group,
    )
    keys = (
        "Minutes",
        "overall",
        "overall_color",
        "defending",
        "defending_color",
        "defending_label",
        "final_third",
        "final_third_color",
        "final_third_label",
        "possession",
        "possession_color",
        "possession_label",
        "percentile_phase",
        "percentile_phase_label",
    )
    return {k: snap[k] for k in keys if k in snap}


def build_stats_row_snapshot(
    player: dict[str, Any],
    *,
    settings=None,
    metric_p100: dict[str, float] | None = None,
    metric_p0: dict[str, float] | None = None,
    cohort_players: list[dict[str, Any]] | None = None,
    banding_ctx=None,
    pos_group: str | None = None,
) -> dict[str, Any]:
    """One shortlist-style row: identity + overall / category percentiles.

    Optional ``pos_group`` forces banding phase (gk/def/mid/fwd) — used when a
    role-profile row should be scored against the *role* slot, not Best Pos.
    """
    import services.ui_settings as us
    from scoring.stats_scorer import (
        adaptive_bound_options,
        adaptive_metric_bound_maps,
        category_average_band,
        coerce_stats_pos_group,
        labeled_view_categories,
        overall_average_band,
        pos_group_label,
        resolve_player_pos_group,
        scoring_stats,
    )

    settings = us.normalize(settings)
    identity_cols = us.shortlist_columns_for("player_stats", settings)
    out: dict[str, Any] = {
        "Name": _clean_cell(player.get("name")),
        "Unique ID": _clean_cell(player.get("unique_id")),
        "Age": player.get("age"),
        "Club": _clean_cell(player.get("club")),
        "Division": _clean_cell(player.get("division")),
        "Nation": _clean_cell(player.get("nation")),
        "Second Nation": _clean_cell(player.get("second_nation")),
        "Position": _clean_cell(player.get("position")),
        "Best Pos": _clean_cell(player.get("best_pos")),
        "Height": _clean_cell(player.get("height")),
        "Left Foot": _clean_cell(player.get("left_foot")),
        "Right Foot": _clean_cell(player.get("right_foot")),
        "Injury": _clean_cell(player.get("injury")),
        "Injured On": _clean_cell(player.get("injured_on")),
        "Time Missed": _clean_cell(player.get("time_missed")),
        "Minutes": player.get("minutes"),
    }
    # Keep only configured identity columns + core fields.
    keep = set(identity_cols) | {
        "Name",
        "Unique ID",
        "Club",
        "Nation",
        "Second Nation",
        "Minutes",
        "Injured On",
        "Time Missed",
        "overall",
        "defending",
        "final_third",
        "possession",
        "percentile_phase",
        "percentile_phase_label",
    }
    out = {
        k: v
        for k, v in out.items()
        if k in keep or k in ("Name", "Unique ID", "Club")
    }

    stats = scoring_stats(player)
    forced = coerce_stats_pos_group(pos_group)
    group = forced or resolve_player_pos_group(player)
    out["percentile_phase"] = group
    out["percentile_phase_label"] = pos_group_label(group)
    out["stats_limited_tracking"] = bool(player.get("stats_limited_tracking"))
    thresh = settings.get("stats_thresholds")
    if banding_ctx is not None:
        thresh, metric_p0, metric_p100 = us.banding_for_player(banding_ctx, player)
    bound_opts = adaptive_bound_options(settings)
    if (
        banding_ctx is None
        and (metric_p100 is None or metric_p0 is None)
        and cohort_players is not None
    ):
        auto_p0, auto_p100 = adaptive_metric_bound_maps(
            cohort_players, thresh, **bound_opts
        )
        if metric_p0 is None:
            metric_p0 = auto_p0
        if metric_p100 is None:
            metric_p100 = auto_p100
    overall = overall_average_band(
        group,
        stats,
        threshold_overrides=thresh,
        metric_p100=metric_p100,
        metric_p0=metric_p0,
    )
    out["overall"] = overall.get("percentile")
    out["overall_color"] = overall.get("color")
    for section in labeled_view_categories(group=group, dual_final_third=False):
        cat_id = section["id"]
        band = category_average_band(
            group,
            cat_id,
            stats,
            threshold_overrides=thresh,
            metric_p100=metric_p100,
            metric_p0=metric_p0,
        )
        out[cat_id] = band.get("percentile")
        out[f"{cat_id}_color"] = band.get("color")
        out[f"{cat_id}_label"] = section.get("abbr") or section.get("label") or cat_id
    return out


def _profile_save_source_file_id(
    player: dict[str, Any] | None,
    stats_player: dict[str, Any] | None,
    fallback: str = "",
) -> str:
    for blob in (stats_player, player):
        if not isinstance(blob, dict):
            continue
        fid = str(blob.get("_source_file_id") or blob.get("file_id") or "").strip()
        if fid:
            return fid
    return str(fallback or "").strip()


def cohorts_for_profile_save(
    squad_players: list[dict[str, Any]] | None,
    scout_players: list[dict[str, Any]] | None = None,
    *,
    squad_file_id: str = "",
    scout_file_id: str = "",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Merge squad + scouting role/stats rows for a Role-scores profile save.

    Marked transfer targets live only on the scouting upload. Saving them from
    the squad store alone drops the player/stats snapshots and stamps the
    squad ``file_id``, so Profiles cannot reload charts or refresh the row.
    """
    from scoring.export_sources import merge_squad_and_scouting

    squad_file_id = str(squad_file_id or "").strip()
    scout_file_id = str(scout_file_id or "").strip()
    role_players = merge_squad_and_scouting(
        list(squad_players or []),
        list(scout_players or []),
        squad_file_id=squad_file_id,
        scouting_file_id=scout_file_id,
    )
    squad_stats = (
        load_stats_players_for_file(squad_file_id) if squad_file_id else []
    )
    scout_stats = (
        load_stats_players_for_file(scout_file_id)
        if scout_file_id and scout_file_id != squad_file_id
        else []
    )
    stats_players = merge_squad_and_scouting(
        squad_stats,
        scout_stats,
        key_fn=stats_player_key,
        squad_file_id=squad_file_id,
        scouting_file_id=scout_file_id,
    )
    return role_players, stats_players


def expand_role_profile_rows(
    player_keys: list[str],
    payload: dict[str, Any] | None,
    *,
    focus_roles,
    hybrids_only: bool,
    eligible_only: bool = True,
    role_players: list[dict[str, Any]] | None = None,
    stats_players: list[dict[str, Any]] | None = None,
    file_id: str = "",
    settings=None,
) -> list[dict[str, Any]]:
    """Build one snapshot entry dict per (player, role) for saving.

    When ``eligible_only`` is True (default), skip roles the player cannot play.

    Each item includes ``row`` (shortlist fields + percentiles) and ``player``
    (single parsed role player for the Role scores modal). Per-row ``file_id``
    follows the upload that sourced the player so scouting saves stay attached
    to the transfer-target export.
    """
    from scoring.role_scorer import (
        combo_column_labels,
        expand_view_role_columns,
        is_fully_eligible,
        normalize_combos,
    )
    from scoring.stats_scorer import stats_group_for_role_column

    if not player_keys:
        return []
    labels = list((payload or {}).get("roles") or [])
    if not labels:
        return []

    focused: list[str] = []
    if focus_roles is None or focus_roles == "":
        focused = []
    elif isinstance(focus_roles, str):
        text = focus_roles.strip()
        focused = [text] if text else []
    else:
        for item in focus_roles:
            text = str(item or "").strip()
            if text and text not in focused:
                focused.append(text)
    view_roles = [role for role in focused if role in labels] or labels

    combos = normalize_combos((payload or {}).get("combos"))
    if hybrids_only:
        combo_cols = combo_column_labels(combos)
        if combo_cols:
            allowed = set(combo_cols)
            view_roles = [role for role in view_roles if role in allowed] or combo_cols

    role_columns = expand_view_role_columns(
        view_roles, combos, include_parts=not hybrids_only
    )
    try:
        from services.role_scores_view_cache import rows_from_payload
    except Exception:  # pragma: no cover - import safety
        rows_from_payload = lambda p: list((p or {}).get("rows") or [])  # type: ignore
    rows_by_key = {
        player_row_key(row): row
        for row in rows_from_payload(payload if isinstance(payload, dict) else None)
        if player_row_key(row)
    }
    role_by_key = {
        player_row_key(
            {
                "Name": p.get("name"),
                "Unique ID": p.get("unique_id"),
                "Club": p.get("club"),
            }
        ): p
        for p in (role_players or [])
        if player_row_key(
            {
                "Name": p.get("name"),
                "Unique ID": p.get("unique_id"),
                "Club": p.get("club"),
            }
        )
    }
    stats_by_key = {
        stats_player_key(p): p
        for p in (stats_players or [])
        if stats_player_key(p)
    }
    import services.export_library as lib
    import services.ui_settings as us

    settings = us.normalize(settings)
    banding_by_file: dict[str, Any] = {}

    def _banding_for(source_file_id: str):
        cache_key = str(source_file_id or "").strip()
        if cache_key in banding_by_file:
            return banding_by_file[cache_key]
        cohort = [
            row
            for row in (stats_players or [])
            if isinstance(row, dict)
            and (
                not cache_key
                or str(row.get("_source_file_id") or "").strip() in ("", cache_key)
            )
        ]
        if not cohort:
            cohort = list(stats_players or [])
        limited = (
            lib.list_limited_tracking_divisions(file_id=cache_key)
            if cache_key
            else None
        )
        banding_by_file[cache_key] = us.build_stats_banding_context(
            settings,
            cohort,
            limited_divisions=limited or None,
        )
        return banding_by_file[cache_key]

    out: list[dict[str, Any]] = []
    for key in player_keys:
        scored = rows_by_key.get(key)
        if scored is None:
            continue
        player = role_by_key.get(key)
        stats_player = stats_by_key.get(key)
        item_file_id = _profile_save_source_file_id(player, stats_player, file_id)
        minutes = stats_player.get("minutes") if stats_player else None
        banding_ctx = _banding_for(item_file_id)
        for role_col in role_columns:
            if eligible_only and not is_fully_eligible(scored.get(f"{role_col} eligible")):
                continue
            pct = percentile_fields_from_stats_player(
                stats_player,
                settings=settings,
                banding_ctx=banding_ctx,
                pos_group=stats_group_for_role_column(role_col),
            )
            out.append(
                {
                    "player_key": key,
                    "role_column": role_col,
                    "row": build_role_row_snapshot(
                        scored,
                        role_col,
                        percentiles=pct or None,
                        minutes=minutes,
                    ),
                    "player": player,
                    "stats_player": stats_player,
                    "file_id": item_file_id,
                }
            )
    return out


def _stamp_multi_year_onto_scored_rows(
    scored: list[dict[str, Any]],
    role_players: list[dict[str, Any]],
) -> None:
    """Copy multi-year presence / growth maps from merged players onto scored rows."""
    by_key = {
        player_row_key(
            {
                "Name": p.get("name"),
                "Unique ID": p.get("unique_id"),
                "Club": p.get("club"),
            }
        ): p
        for p in role_players
        if player_row_key(
            {
                "Name": p.get("name"),
                "Unique ID": p.get("unique_id"),
                "Club": p.get("club"),
            }
        )
    }
    for row in scored:
        src = by_key.get(player_row_key(row))
        if not src or not src.get("multi_year"):
            continue
        row["multi_year"] = True
        row["multi_year_status"] = src.get("multi_year_status")
        row["years_present"] = list(src.get("years_present") or [])
        row["role_scores_by_year"] = src.get("role_scores_by_year") or {}
        row["role_scores_combined"] = src.get("role_scores_combined") or {}


def _load_role_players_from_library(
    file_id: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]] | None]:
    """Return ``(role_players, cached_scored_rows_or_None)`` for a library file.

    Multi-year packs have no single CSV — compute the upload cache on miss
    (same pattern as scouting_shell library load).
    """
    import services.upload_cache as upload_cache
    from scoring.role_scorer import parse_export

    hit = upload_cache.try_role_players(file_id)
    if hit:
        return hit[0], upload_cache.cached_role_rows(file_id)

    entry = lib.get_file(file_id)
    if not entry:
        raise FileNotFoundError("Saved file not found.")
    if not entry.get("role_scores"):
        return [], None

    if lib.is_multi_year(entry):
        upload_cache.compute_file(file_id)
        hit = upload_cache.try_role_players(file_id)
        if not hit:
            raise ValueError(
                "Multi-year pack could not be computed for role scores. "
                "Open Uploads and Compute the pack, then try again."
            )
        return hit[0], upload_cache.cached_role_rows(file_id)

    text, _ = lib.read_text(file_id)
    return parse_export(text), None


def load_stats_players_for_file(
    file_id: str,
    *,
    compute_if_missing: bool = True,
) -> list[dict[str, Any]]:
    """Best-effort stats players for enriching role-score saves with percentiles.

    When ``compute_if_missing`` is False, skip synchronous multi-year recompute
    (Profiles depth/auto-rank **and modal open** hot paths) and return [] if the
    upload cache is cold — callers fall back to embedded ``stats_player``
    snapshots. Default True is for Uploads / save / explicit refresh only.
    """
    if not file_id:
        return []
    try:
        import services.upload_cache as upload_cache

        hit = upload_cache.try_stats_players(file_id)
        if hit:
            return hit[0]
        entry = lib.get_file(file_id)
        if not entry:
            return []
        if lib.is_multi_year(entry):
            if not compute_if_missing:
                return []
            upload_cache.compute_file(file_id)
            hit = upload_cache.try_stats_players(file_id)
            return hit[0] if hit else []
        text, loaded = lib.read_text(file_id)
        if not text:
            return []
        # Try parsing even when the library flag is stale — combined exports
        # often include Minutes + per-90 columns for role-score saves.
        try:
            return upload_cache.parse_stats_csv_for_upload(text, loaded or entry)
        except ValueError:
            if not entry.get("stats"):
                return []
            raise
    except Exception:
        return []


def _entry_looks_like_gk(entry: dict[str, Any] | None) -> bool:
    """True when a saved profile is a goalkeeper (stats group or position text)."""
    from scoring.stats_scorer import is_gk_group

    if not isinstance(entry, dict):
        return False
    for key in ("stats_player", "player"):
        blob = entry.get(key)
        if isinstance(blob, dict) and is_gk_group(blob.get("pos_group")):
            return True
    row = entry.get("row") or {}
    for field in ("Position", "Best Pos"):
        text = str(row.get(field) or "").strip().upper()
        if not text:
            continue
        if text == "GK" or text.startswith("GK ") or text.startswith("GK/"):
            return True
    return False


def refresh_profile_percentiles(settings=None) -> int:
    """Recompute stored overall/category percentiles with adaptive p0/p100 bounds.

    Profiles keep snapshot percentiles from save time; after adaptive floors /
    ceilings or phase scoping change, those snapshots stay stale until
    refreshed. Returns how many profiles were updated.
    """
    import services.export_library as lib
    import services.ui_settings as us
    from scoring.stats_scorer import resolve_player_pos_group, stats_group_for_role_column

    settings = us.normalize(settings)
    library_id = _resolve_library_id()
    index = _read_index(library_id)
    if not index:
        return 0

    by_file: dict[str, list[dict[str, Any]]] = {}
    orphan: list[dict[str, Any]] = []
    for entry in index:
        if not isinstance(entry, dict):
            continue
        file_id = str(entry.get("file_id") or "").strip()
        if file_id:
            by_file.setdefault(file_id, []).append(entry)
        else:
            orphan.append(entry)

    cohort_cache: dict[str, list[dict[str, Any]]] = {}
    banding_cache: dict[str, dict[str, Any]] = {}
    patches: dict[str, dict[str, Any]] = {}
    updated = 0

    def _cohort(
        file_id: str,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        if file_id not in cohort_cache:
            players = load_stats_players_for_file(
                file_id, compute_if_missing=False
            )
            cohort_cache[file_id] = players
            limited = lib.list_limited_tracking_divisions(file_id=file_id)
            banding_cache[file_id] = us.build_stats_banding_context(
                settings,
                players,
                limited_divisions=limited or None,
            )
        return cohort_cache[file_id], banding_cache[file_id]

    def _stats_for(
        entry: dict[str, Any],
        cohort: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        by_key = {
            stats_player_key(player): player
            for player in cohort
            if stats_player_key(player)
        }
        hit = by_key.get(str(entry.get("player_key") or "").strip())
        if isinstance(hit, dict):
            return hit
        embedded = entry.get("stats_player")
        if isinstance(embedded, dict) and (
            embedded.get("stats") is not None or embedded.get("pos_group")
        ):
            return embedded
        return None

    def _apply(
        entry: dict[str, Any],
        cohort: list[dict[str, Any]],
        banding_ctx: dict[str, Any],
    ) -> bool:
        stats_player = _stats_for(entry, cohort)
        if not isinstance(stats_player, dict):
            return False
        band_player = dict(stats_player)
        row = entry.get("row") or {}
        # Always re-resolve phase so Ovr/Def/F3/Poss use the right benchmark block.
        if not band_player.get("best_pos") and row.get("Best Pos"):
            band_player["best_pos"] = row.get("Best Pos")
        if not band_player.get("position") and row.get("Position"):
            band_player["position"] = row.get("Position")
        # Keep natural Best Pos group on the embedded stats player; band against
        # the profile's role column when this is a role save.
        band_player["pos_group"] = resolve_player_pos_group(band_player)
        role_col = str(
            entry.get("role_column") or row.get("Role") or ""
        ).strip()
        eval_group = (
            stats_group_for_role_column(role_col) if role_col else None
        )
        pct = percentile_fields_from_stats_player(
            band_player,
            settings=settings,
            banding_ctx=banding_ctx,
            pos_group=eval_group,
        )
        if not pct:
            return False
        next_row = dict(row)
        changed = False
        for key, value in pct.items():
            if next_row.get(key) != value:
                next_row[key] = value
                changed = True
        if not changed:
            entry["stats_player"] = band_player
            patches[str(entry.get("id") or "")] = {
                "stats_player": band_player,
            }
            return True
        entry["row"] = next_row
        entry["stats_player"] = band_player
        patches[str(entry.get("id") or "")] = {
            "pct": dict(pct),
            "stats_player": band_player,
        }
        return True

    def _apply_embedded_only(entry: dict[str, Any]) -> bool:
        """Recompute from the snapshot alone when the upload cohort is gone."""
        stats_player = entry.get("stats_player")
        if not isinstance(stats_player, dict):
            return False
        banding_ctx = us.build_stats_banding_context(settings, [stats_player])
        return _apply(entry, [stats_player], banding_ctx)

    for file_id, entries in by_file.items():
        cohort, banding_ctx = _cohort(file_id)
        if not cohort:
            for entry in entries:
                if _apply_embedded_only(entry):
                    updated += 1
            continue
        for entry in entries:
            if _stats_for(entry, cohort) is not None:
                if _apply(entry, cohort, banding_ctx):
                    updated += 1
            elif _apply_embedded_only(entry):
                updated += 1

    for entry in orphan:
        if _apply_embedded_only(entry):
            updated += 1

    if updated:
        with _INDEX_LOCK:
            fresh = _read_index(library_id)
            by_id = {
                str(entry.get("id") or ""): entry
                for entry in fresh
                if isinstance(entry, dict) and str(entry.get("id") or "")
            }
            for entry_id, patch in patches.items():
                if not entry_id:
                    continue
                live = by_id.get(entry_id)
                if live is None:
                    continue
                pct = patch.get("pct")
                if isinstance(pct, dict) and pct:
                    live_row = dict(live.get("row") or {})
                    live_row.update(pct)
                    live["row"] = live_row
                if "stats_player" in patch:
                    live["stats_player"] = patch["stats_player"]
            _write_index(fresh, library_id)
    return updated


def _column_to_role_id() -> dict[str, str]:
    import config.role_weights.fm26_role_weight_config as pc
    from scoring.role_scorer import column_label, encode_role_ref, role_groups, role_meta

    out: dict[str, str] = {}
    for role_id in pc.all_positions:
        out[column_label(role_id)] = role_id
        for group in role_groups(role_id):
            ref = encode_role_ref(role_id, group)
            if ref == role_id:
                continue
            out[role_meta(ref)["column"]] = ref
    return out


def _resolve_profile_role_column(
    role_column: str,
    *,
    column_map: dict[str, str] | None = None,
) -> tuple[list[str], dict[str, str] | None]:
    """Map a stored Role column to base role ids and an optional hybrid combo."""
    from scoring.role_scorer import combo_column

    col = str(role_column or "").strip()
    if not col:
        return [], None
    by_col = column_map if column_map is not None else _column_to_role_id()
    role_id = by_col.get(col)
    if role_id:
        return [role_id], None
    if "+" not in col:
        return [], None
    left, _, right = col.partition("+")
    ip = by_col.get(left.strip())
    oop = by_col.get(right.strip())
    if not ip or not oop:
        return [], None
    # Prefer the canonical combo column label when rebuilding scores.
    expected = combo_column(ip, oop)
    if expected != col and expected not in by_col:
        # Still accept the stored label; apply_combos writes meta["column"].
        pass
    return [ip, oop], {"ip": ip, "oop": oop}


def _load_role_score_bundle(
    file_id: str,
    *,
    role_ids: list[str],
    combos: list[dict[str, str]],
    settings,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return ``(role_players, scored_rows)`` for the library file."""
    import services.ui_settings as us
    from scoring.role_scorer import (
        apply_combos,
        has_bucket_role_refs,
        score_players,
    )

    settings = us.normalize(settings)
    hybrid_w = us.hybrid_weights(settings)
    needed = list(dict.fromkeys(role_ids))
    for item in combos:
        for rid in (item.get("ip"), item.get("oop")):
            if rid and rid not in needed:
                needed.append(rid)
    if not needed:
        import config.role_weights.fm26_role_weight_config as pc

        needed = list(pc.all_positions.keys())

    use_cached_rows = not has_bucket_role_refs(needed)
    role_players, cached_rows = _load_role_players_from_library(file_id)
    if not role_players:
        return [], []

    scored: list[dict[str, Any]] | None = (
        cached_rows if use_cached_rows and cached_rows is not None else None
    )
    if scored is None:
        scored = score_players(
            role_players,
            needed,
            tier_weights=us.tier_weights(settings),
            set_piece_profiles=us.set_piece_profiles(settings),
            partial_adjacency=default_partial_adjacency(),
        )
        _stamp_multi_year_onto_scored_rows(scored, role_players)

    if combos:
        scored = apply_combos(
            [dict(row) for row in scored],
            combos,
            ip_weight=hybrid_w["ip"],
            oop_weight=hybrid_w["oop"],
        )
    return role_players, scored or []


def replace_profiles_from_saved_file(
    file_id: str,
    *,
    settings=None,
    library_id: str | None = None,
) -> dict[str, Any]:
    """Replace profile personal info, role scores, and percentiles from a library file.

    Matches existing profiles by FM **Unique ID** when present (stable across club
    transfers). Falls back to player name (+ club when names collide) for older
    snapshots that lack Unique ID.
    Role profiles keep their ``role_column`` and profile ``id`` (depth/slots stay valid).
    Only profiles actively listed in the library formation's squad depth are updated.
    Players missing from the file are left unchanged and reported under ``missing``.
    Does not stage exports or change slot membership — use Role-scores save + Refresh
    exports to add players to slots.
    """
    import services.ui_settings as us

    file_id = str(file_id or "").strip()
    if not file_id:
        raise ValueError("Choose a saved file.")
    entry = lib.get_file(file_id)
    if not entry:
        raise FileNotFoundError("Saved file not found.")
    if not lib.file_eligible_for(file_id, "stats"):
        raise ValueError(lib.STATS_REQUIRED_MSG)

    settings = us.normalize(settings)
    source_label = lib.display_label(entry)
    # Pin the library for the whole refresh. Scoring can take long enough for a
    # Profiles library switch to land the upsert on the newly active pack.
    library_id = _resolve_library_id(library_id)
    if not list_role_profiles(library_id) and not list_percentile_profiles(library_id):
        raise ValueError("No saved profiles to update.")

    meta = get_library(library_id)
    formation_id = str((meta or {}).get("formation_id") or "").strip()
    active_ids = profile_ids_in_slot_depth(
        library_id=library_id, formation_id=formation_id or None
    )
    role_entries = [
        prof
        for prof in list_role_profiles(library_id)
        if str(prof.get("id") or "").strip() in active_ids
    ]
    active_name_keys = {
        _norm_player_name(name)
        for prof in role_entries
        if (name := profile_identity(prof)[0])
    }
    pct_entries = [
        prof
        for prof in list_percentile_profiles(library_id)
        if _norm_player_name(profile_identity(prof)[0]) in active_name_keys
    ]
    if not role_entries and not pct_entries:
        raise ValueError(
            "No players in squad depth to update. Add players to formation slots first."
        )

    column_map = _column_to_role_id()
    role_ids: list[str] = []
    combos: list[dict[str, str]] = []
    combo_seen: set[tuple[str, str]] = set()
    unresolved_roles: list[str] = []
    for prof in role_entries:
        col = str(prof.get("role_column") or (prof.get("row") or {}).get("Role") or "").strip()
        ids, combo = _resolve_profile_role_column(col, column_map=column_map)
        if not ids:
            if col:
                unresolved_roles.append(col)
            continue
        for rid in ids:
            if rid not in role_ids:
                role_ids.append(rid)
        if combo:
            key = (combo["ip"], combo["oop"])
            if key not in combo_seen:
                combo_seen.add(key)
                combos.append(combo)

    role_players, scored_rows = _load_role_score_bundle(
        file_id,
        role_ids=role_ids,
        combos=combos,
        settings=settings,
    )
    stats_players = load_stats_players_for_file(file_id)

    scored_by_uid = _index_by_unique_id(
        scored_rows,
        uid_of=lambda row: row.get("Unique ID"),
    )
    role_by_uid = _index_by_unique_id(
        role_players,
        uid_of=lambda player: player.get("unique_id"),
    )
    stats_by_uid = _index_by_unique_id(
        stats_players,
        uid_of=lambda player: player.get("unique_id"),
    )
    scored_by_name = _index_by_player_name(
        scored_rows,
        name_of=lambda row: row.get("Name"),
    )
    role_by_name = _index_by_player_name(
        role_players,
        name_of=lambda player: player.get("name"),
    )
    stats_by_name = _index_by_player_name(
        stats_players,
        name_of=lambda player: player.get("name"),
    )
    limited = lib.list_limited_tracking_divisions(file_id=file_id)
    banding_ctx = us.build_stats_banding_context(
        settings,
        stats_players,
        limited_divisions=limited or None,
    )
    from scoring.stats_scorer import stats_group_for_role_column

    items: list[dict[str, Any]] = []
    missing: list[str] = []
    seen_missing: set[str] = set()

    def _mark_missing(label: str) -> None:
        text = str(label or "").strip()
        if text and text not in seen_missing:
            seen_missing.add(text)
            missing.append(text)

    for prof in role_entries:
        player_key_value = str(prof.get("player_key") or "").strip()
        role_col = str(
            prof.get("role_column") or (prof.get("row") or {}).get("Role") or ""
        ).strip()
        if not player_key_value or not role_col:
            continue
        name, _club = profile_identity(prof)
        if not _norm_player_name(name) and not _profile_unique_id(prof):
            continue
        scored = _match_file_player(
            prof,
            by_uid=scored_by_uid,
            by_name=scored_by_name,
            club_of=lambda row: row.get("Club"),
        )
        player = _match_file_player(
            prof,
            by_uid=role_by_uid,
            by_name=role_by_name,
            club_of=lambda p: p.get("club"),
        )
        stats_player = _match_file_player(
            prof,
            by_uid=stats_by_uid,
            by_name=stats_by_name,
            club_of=lambda p: p.get("club"),
        )
        if scored is None:
            _mark_missing(name or player_key_value)
            continue
        if role_col not in scored:
            continue
        scored_row = dict(scored)
        if player and player.get("personality") not in (None, "", "-"):
            scored_row["Personality"] = player.get("personality")
        if player and player.get("media_handling") not in (None, "", "-"):
            scored_row["Media Handling"] = player.get("media_handling")
        pct = percentile_fields_from_stats_player(
            stats_player,
            settings=settings,
            banding_ctx=banding_ctx,
            cohort_players=stats_players,
            pos_group=stats_group_for_role_column(role_col),
        )
        minutes = stats_player.get("minutes") if stats_player else None
        items.append(
            {
                "player_key": player_key_value,
                "role_column": role_col,
                "row": build_role_row_snapshot(
                    scored_row,
                    role_col,
                    percentiles=pct or None,
                    minutes=minutes,
                ),
                "player": player,
                "stats_player": stats_player,
                "file_id": file_id,
            }
        )

    for prof in pct_entries:
        player_key_value = str(prof.get("player_key") or "").strip()
        if not player_key_value:
            continue
        name, _club = profile_identity(prof)
        if not _norm_player_name(name) and not _profile_unique_id(prof):
            continue
        stats_player = _match_file_player(
            prof,
            by_uid=stats_by_uid,
            by_name=stats_by_name,
            club_of=lambda p: p.get("club"),
        )
        if stats_player is None:
            _mark_missing(name or player_key_value)
            continue
        items.append(
            {
                "player_key": player_key_value,
                "role_column": "",
                "row": build_stats_row_snapshot(
                    stats_player,
                    settings=settings,
                    metric_p100=metric_p100,
                    metric_p0=metric_p0,
                    cohort_players=stats_players,
                ),
                "player": _match_file_player(
                    prof,
                    by_uid=role_by_uid,
                    by_name=role_by_name,
                    club_of=lambda p: p.get("club"),
                ),
                "stats_player": stats_player,
                "file_id": file_id,
            }
        )

    if not items:
        raise ValueError(
            "No squad-depth players matched players in that file by Unique ID or name. "
            "Renamed players without Unique ID will not match."
        )

    saved_from = "role_scores" if role_entries else "stats"
    saved = save_profile_rows(
        items,
        saved_from=saved_from,
        source_label=source_label,
        library_id=library_id,
        reinstate_slots=False,
        stage_exports=False,
        touch_saved_at=False,
    )
    return {
        "updated": len(saved),
        "missing": missing,
        "unresolved_roles": sorted(set(unresolved_roles)),
        "source_label": source_label,
        "file_id": file_id,
    }


def list_profiles(library_id: str | None = None) -> list[dict[str, Any]]:
    if library_id is None:
        if not active_library_id():
            return []
        lid = None
    else:
        lid = normalize_library_id(library_id)
        if not lid:
            return []
    try:
        entries = _read_index(lid)
    except ValueError:
        return []
    entries.sort(key=lambda item: item.get("saved_at") or "", reverse=True)
    return entries


def list_role_profiles(library_id: str | None = None) -> list[dict[str, Any]]:
    return [
        entry
        for entry in list_profiles(library_id)
        if entry.get("role_column") or (entry.get("row") or {}).get("Role")
    ]


def list_percentile_profiles(library_id: str | None = None) -> list[dict[str, Any]]:
    """Stats / percentile snapshots (no role_column)."""
    return [
        entry
        for entry in list_profiles(library_id)
        if not entry.get("role_column") and not (entry.get("row") or {}).get("Role")
    ]


def get_profile(
    profile_id: str, library_id: str | None = None
) -> dict[str, Any] | None:
    for entry in list_profiles(library_id):
        if entry.get("id") == profile_id:
            return entry
    return None


def save_profile_rows(
    items: list[dict[str, Any]],
    *,
    saved_from: str,
    source_label: str = "",
    note: str | None = None,
    library_id: str | None = None,
    reinstate_slots: bool = True,
    stage_exports: bool = True,
    touch_saved_at: bool = True,
) -> list[dict[str, Any]]:
    """Upsert profile entries that already include a ``row`` snapshot.

    ``stage_exports`` queues Role-scores exports for Refresh exports on Profiles.
    ``touch_saved_at`` bumps ``saved_at`` (and ``saved_from``); leave false for
    data-only refreshes so slot removals stay excluded until a real re-export.
    """
    if saved_from not in SAVED_FROM_LABELS:
        raise ValueError(f"Invalid saved_from: {saved_from}")
    note_text = str(note or "").strip()
    if len(note_text) > 500:
        raise ValueError("Note is too long (max 500 characters).")
    if not items:
        raise ValueError("No profile rows to save.")
    target = _resolve_library_id(library_id)

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _INDEX_LOCK:
        return _save_profile_rows_locked(
            items,
            saved_from=saved_from,
            source_label=source_label,
            note=note,
            note_text=note_text,
            target=target,
            now=now,
            reinstate_slots=reinstate_slots,
            stage_exports=stage_exports,
            touch_saved_at=touch_saved_at,
        )


def _save_profile_rows_locked(
    items: list[dict[str, Any]],
    *,
    saved_from: str,
    source_label: str,
    note: str | None,
    note_text: str,
    target: str,
    now: str,
    reinstate_slots: bool,
    stage_exports: bool,
    touch_saved_at: bool,
) -> list[dict[str, Any]]:
    index = _read_index(target)
    by_key: dict[tuple[str, str], dict[str, Any]] = {
        profile_upsert_key(entry): entry for entry in index
    }
    saved: list[dict[str, Any]] = []
    for item in items:
        player_key_value = str(item.get("player_key") or "").strip()
        role_column = str(item.get("role_column") or "").strip()
        row = item.get("row")
        player = item.get("player")
        stats_player = item.get("stats_player")
        file_id = str(item.get("file_id") or "").strip()
        if not player_key_value or not isinstance(row, dict):
            continue
        pair = (player_key_value, role_column)
        existing = by_key.get(pair)
        if existing:
            if touch_saved_at:
                existing["saved_at"] = now
                existing["saved_from"] = saved_from
            existing["row"] = row
            # Keep player_key aligned with Name|Unique ID (stable across transfers).
            refreshed_key = player_row_key(row)
            if refreshed_key and refreshed_key != existing.get("player_key"):
                by_key.pop(pair, None)
                existing["player_key"] = refreshed_key
                by_key[(refreshed_key, role_column)] = existing
            if isinstance(player, dict):
                existing["player"] = player
            if isinstance(stats_player, dict):
                existing["stats_player"] = stats_player
            elif "stats_player" in existing and stats_player is None:
                existing.pop("stats_player", None)
            existing["source_label"] = source_label or existing.get("source_label") or ""
            if note is not None:
                existing["note"] = note_text
            if file_id:
                existing["file_id"] = file_id
            saved.append(dict(existing))
            continue
        entry = {
            "id": uuid.uuid4().hex[:12],
            "player_key": player_key_value,
            "role_column": role_column,
            "row": row,
            "source_label": source_label or "",
            "saved_from": saved_from,
            "saved_at": now,
            "note": note_text,
        }
        if isinstance(player, dict):
            entry["player"] = player
        if isinstance(stats_player, dict):
            entry["stats_player"] = stats_player
        if file_id:
            entry["file_id"] = file_id
        index.append(entry)
        by_key[pair] = entry
        saved.append(dict(entry))
    _write_index(index, target)
    meta = get_library(target)
    if meta:
        meta["updated_at"] = now
        _write_json(_meta_path(target), meta)
    if stage_exports and saved_from == "role_scores":
        for entry in saved:
            pid = str(entry.get("id") or "").strip()
            role_col = str(entry.get("role_column") or "").strip()
            if pid and role_col:
                stage_role_export(pid, role_col, library_id=target, saved_at=now)
    if reinstate_slots and saved_from == "role_scores":
        for entry in saved:
            pid = str(entry.get("id") or "").strip()
            if not pid or not str(entry.get("role_column") or "").strip():
                continue
            reinstate_exported_profile_on_slots(pid, library_id=target)
    return saved


def delete_profile(profile_id: str, library_id: str | None = None) -> bool:
    return bool(pop_profile(profile_id, library_id=library_id))


def pop_profile(
    profile_id: str, library_id: str | None = None
) -> dict[str, Any] | None:
    """Remove one profile and return a copy for undo."""
    pid = str(profile_id or "").strip()
    if not pid:
        return None
    library_id = _resolve_library_id(library_id)
    with _INDEX_LOCK:
        return _pop_profile_locked(pid, library_id)


def _pop_profile_locked(pid: str, library_id: str) -> dict[str, Any] | None:
    index = _read_index(library_id)
    removed: dict[str, Any] | None = None
    kept: list[dict[str, Any]] = []
    for entry in index:
        if str(entry.get("id") or "").strip() == pid:
            removed = dict(entry)
            continue
        kept.append(entry)
    if removed is None:
        return None
    _write_index(kept, library_id)
    role = _entry_role(removed)
    if role:
        compact_depth_ranks(role, library_id=library_id)
    return removed


def restore_profiles_at_depth_bottom(
    entries: list[dict[str, Any]],
    library_id: str | None = None,
) -> list[dict[str, Any]]:
    """Re-insert profiles and place each at the bottom of its role depth chart."""
    if not entries:
        return []
    library_id = _resolve_library_id(library_id)
    with _INDEX_LOCK:
        return _restore_profiles_at_depth_bottom_locked(entries, library_id)


def _restore_profiles_at_depth_bottom_locked(
    entries: list[dict[str, Any]],
    library_id: str,
) -> list[dict[str, Any]]:
    index = _read_index(library_id)
    by_key = {profile_upsert_key(entry): entry for entry in index}
    existing_ids = {str(entry.get("id") or "") for entry in index}
    restored: list[dict[str, Any]] = []
    bottom_by_role: dict[str, list[str]] = {}

    for raw in entries:
        if not isinstance(raw, dict):
            continue
        entry = dict(raw)
        entry.pop("depth_excluded", None)
        entry.pop("depth_rank", None)
        player_key = str(entry.get("player_key") or "").strip()
        if not player_key or not isinstance(entry.get("row"), dict):
            continue
        key = profile_upsert_key(entry)
        existing = by_key.get(key)
        if existing is not None:
            # Refresh snapshot but keep living id for rank updates.
            for field in (
                "row",
                "player",
                "stats_player",
                "source_label",
                "saved_from",
                "saved_at",
                "note",
                "file_id",
                "role_column",
            ):
                if field in entry:
                    existing[field] = entry[field]
            existing.pop("depth_excluded", None)
            existing.pop("depth_rank", None)
            live = existing
        else:
            eid = str(entry.get("id") or "").strip()
            if not eid or eid in existing_ids:
                entry["id"] = uuid.uuid4().hex[:12]
            index.append(entry)
            by_key[key] = entry
            existing_ids.add(str(entry["id"]))
            live = entry
        restored.append(dict(live))
        role = _entry_role(live)
        if role:
            bottom_by_role.setdefault(role, []).append(str(live.get("id") or ""))

    if restored:
        _write_index(index, library_id)
    for role, append_ids in bottom_by_role.items():
        ordered = ordered_profiles_for_role(role, library_id=library_id)
        ids = [
            str(entry.get("id") or "")
            for entry in ordered
            if str(entry.get("id") or "") and str(entry.get("id") or "") not in append_ids
        ]
        for pid in append_ids:
            if pid and pid not in ids:
                ids.append(pid)
        set_depth_ranks(role, ids, library_id=library_id)
    return restored


def _entry_role(entry: dict[str, Any]) -> str:
    return str(
        entry.get("role_column") or (entry.get("row") or {}).get("Role") or ""
    ).strip()


def _parse_depth_rank(entry: dict[str, Any]) -> int | None:
    raw = entry.get("depth_rank")
    if raw in (None, "", "-", "—"):
        return None
    try:
        rank = int(raw)
    except (TypeError, ValueError):
        return None
    return rank if rank > 0 else None


def _score_name_sort_key(entry: dict[str, Any]) -> tuple:
    """Sort key: Score desc, then overall % desc, then name. Missing values last."""
    row = entry.get("row") or {}
    score = row.get("Score")
    try:
        score_f = float(score) if score not in (None, "", "-", "—") else None
    except (TypeError, ValueError):
        score_f = None
    overall = row.get("overall")
    try:
        overall_f = (
            float(overall) if overall not in (None, "", "-", "—") else None
        )
    except (TypeError, ValueError):
        overall_f = None
    name, _club = profile_identity(entry)
    return (
        0 if score_f is not None else 1,
        -(score_f or 0.0),
        0 if overall_f is not None else 1,
        -(overall_f or 0.0),
        name.casefold(),
    )


def ordered_profiles_for_role(
    role_column: str,
    *,
    entries: list[dict[str, Any]] | None = None,
    library_id: str | None = None,
) -> list[dict[str, Any]]:
    """Ranked profiles first (by depth_rank), then unranked by Score desc."""
    role = str(role_column or "").strip()
    if not role:
        return []
    source = entries if entries is not None else list_role_profiles(library_id)
    role_entries = [entry for entry in source if _entry_role(entry) == role]
    ranked: list[tuple[int, dict[str, Any]]] = []
    unranked: list[dict[str, Any]] = []
    for entry in role_entries:
        rank = _parse_depth_rank(entry)
        if rank is None:
            unranked.append(entry)
        else:
            ranked.append((rank, entry))
    ranked.sort(key=lambda item: (item[0], *_score_name_sort_key(item[1])))
    unranked.sort(key=_score_name_sort_key)
    return [entry for _rank, entry in ranked] + unranked


def set_depth_ranks(
    role_column: str,
    ordered_profile_ids: list[str],
    *,
    library_id: str | None = None,
) -> None:
    """Rewrite contiguous 1…n for ``role_column``; clear ranks for omitted ids."""
    role = str(role_column or "").strip()
    if not role:
        return
    ordered_ids = [str(pid).strip() for pid in ordered_profile_ids if str(pid or "").strip()]
    id_to_rank = {pid: index + 1 for index, pid in enumerate(ordered_ids)}
    library_id = _resolve_library_id(library_id)
    with _INDEX_LOCK:
        index = _read_index(library_id)
        for entry in index:
            if _entry_role(entry) != role:
                continue
            eid = str(entry.get("id") or "").strip()
            if eid in id_to_rank:
                entry["depth_rank"] = id_to_rank[eid]
            else:
                entry.pop("depth_rank", None)
        _write_index(index, library_id)


def compact_depth_ranks(
    role_column: str, *, library_id: str | None = None
) -> None:
    """Renumber existing ranked entries for a role to contiguous 1…n."""
    role = str(role_column or "").strip()
    if not role:
        return
    lid = _resolve_library_id(library_id)
    ranked = [
        entry
        for entry in list_role_profiles(lid)
        if _entry_role(entry) == role and _parse_depth_rank(entry) is not None
    ]
    if not ranked:
        return
    ranked.sort(key=lambda entry: (_parse_depth_rank(entry) or 0, *_score_name_sort_key(entry)))
    set_depth_ranks(
        role, [str(entry.get("id") or "") for entry in ranked], library_id=lid
    )


def auto_rank_role_by_score(
    role_column: str, *, library_id: str | None = None
) -> int:
    """Set depth_rank 1…n by Score desc, then overall % desc, then name."""
    role = str(role_column or "").strip()
    if not role:
        return 0
    lid = _resolve_library_id(library_id)
    entries = [entry for entry in list_role_profiles(lid) if _entry_role(entry) == role]
    if not entries:
        return 0
    ordered = sorted(entries, key=_score_name_sort_key)
    set_depth_ranks(
        role, [str(entry.get("id") or "") for entry in ordered], library_id=lid
    )
    return len(ordered)


def auto_rank_all_roles_by_score(
    role_columns: list[str] | None = None, *, library_id: str | None = None
) -> int:
    lid = _resolve_library_id(library_id)
    if role_columns is not None:
        roles = [str(role).strip() for role in role_columns if str(role or "").strip()]
    else:
        roles = sorted(
            {
                role
                for entry in list_role_profiles(lid)
                if (role := _entry_role(entry))
            }
        )
    total = 0
    for role in roles:
        total += auto_rank_role_by_score(role, library_id=lid)
    return total


def role_score_from_profile(profile: dict[str, Any]) -> dict[str, Any]:
    row = profile.get("row") or {}
    role = profile.get("role_column") or row.get("Role") or ""
    score = row.get("Score")
    try:
        score_f = float(score) if score not in (None, "", "-") else None
    except (TypeError, ValueError):
        score_f = None
    return {
        "role": role,
        "score": score_f,
        "eligible": bool(row.get("Eligible")),
    }


