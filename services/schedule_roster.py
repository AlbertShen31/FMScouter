"""Managed squad and non-friendly schedule opponents from an FM save."""
from __future__ import annotations

import threading
import time
import warnings
from pathlib import Path
from typing import Any, Iterable

from services.fmsave_export import competition_name_map, default_save_path

_cache_lock = threading.Lock()
_cache: dict[str, Any] | None = None


def is_friendly_competition(name: str | None) -> bool:
    """True when a fixture competition is a friendly."""
    return "friendly" in (name or "").casefold()


def _managed_team_slot(fixture: Any, managed_club_uid: int) -> int | None:
    """Team slot of the managed club in this fixture, or None when it is not playing."""
    home = getattr(fixture, "home_club_uid", None)
    away = getattr(fixture, "away_club_uid", None)
    if home is not None and int(home) == managed_club_uid:
        return getattr(fixture, "home_team_slot", None)
    if away is not None and int(away) == managed_club_uid:
        return getattr(fixture, "away_team_slot", None)
    return None


def _opponent_side(fixture: Any, managed_club_uid: int) -> tuple[int, str] | None:
    home = getattr(fixture, "home_club_uid", None)
    away = getattr(fixture, "away_club_uid", None)
    if home is not None and int(home) == managed_club_uid:
        if away is None:
            return None
        uid = int(away)
        name = str(getattr(fixture, "away_club_name", None) or "").strip()
    elif away is not None and int(away) == managed_club_uid:
        if home is None:
            return None
        uid = int(home)
        name = str(getattr(fixture, "home_club_name", None) or "").strip()
    else:
        return None
    if uid == managed_club_uid:
        return None
    return uid, name


def opponent_clubs_from_fixtures(
    fixtures: Iterable[Any],
    managed_club_uid: int,
) -> dict[int, dict[str, Any]]:
    """First-team opponents, friendlies removed.

    When the managed club has any slot-0 fixture, only that team counts (the
    senior schedule). Otherwise every non-friendly fixture for the club counts.
    """
    managed = int(managed_club_uid)
    pending: list[tuple[Any, int | None]] = []
    has_slot0 = False
    for fixture in fixtures:
        slot = _managed_team_slot(fixture, managed)
        if slot is None and _opponent_side(fixture, managed) is None:
            continue
        if is_friendly_competition(getattr(fixture, "competition_name", None)):
            continue
        if slot == 0:
            has_slot0 = True
        pending.append((fixture, slot))

    clubs: dict[int, dict[str, Any]] = {}
    for fixture, slot in pending:
        if has_slot0 and slot != 0:
            continue
        side = _opponent_side(fixture, managed)
        if side is None:
            continue
        uid, name = side
        entry = clubs.get(uid)
        if entry is None:
            entry = {"uid": uid, "name": name, "competitions": set()}
            clubs[uid] = entry
        elif name and not entry["name"]:
            entry["name"] = name
        label = str(getattr(fixture, "competition_name", None) or "").strip()
        if label:
            entry["competitions"].add(label)
    return clubs


def _player_name(player: Any) -> str:
    for attr in ("name", "common_name", "full_name"):
        text = str(getattr(player, attr, None) or "").strip()
        if text:
            return text
    first = str(getattr(player, "first_name", None) or "").strip()
    last = str(getattr(player, "last_name", None) or "").strip()
    return f"{first} {last}".strip()


def _player_id(player: Any) -> str:
    unique_id = getattr(player, "unique_id", None)
    if unique_id is None:
        return ""
    return str(unique_id)


def _club_uid(player: Any) -> int | None:
    raw = getattr(player, "club_uid", None)
    if raw is None:
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def split_roster_players(
    players: Iterable[Any],
    *,
    managed_club_uid: int,
    opponent_clubs: dict[int, dict[str, Any]],
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """First-team squad rows (name, id) and opponent rows (club, name, id).

    The managed list is team slot 0 when that squad exists. Opponent clubs
    include every player at the club.
    """
    managed = int(managed_club_uid)
    senior: list[dict[str, str]] = []
    other_squad: list[dict[str, str]] = []
    opponents: list[dict[str, str]] = []
    seen_squad: set[str] = set()
    seen_opp: set[tuple[int, str]] = set()
    for player in players:
        club_uid = _club_uid(player)
        if club_uid is None:
            continue
        name = _player_name(player)
        player_id = _player_id(player)
        if club_uid == managed:
            key = player_id or f"uid:{getattr(player, 'uid', name)}"
            if key in seen_squad:
                continue
            seen_squad.add(key)
            row = {"name": name, "id": player_id}
            if getattr(player, "team_slot", None) == 0:
                senior.append(row)
            else:
                other_squad.append(row)
            continue
        club = opponent_clubs.get(club_uid)
        if club is None:
            continue
        key = (club_uid, player_id or f"uid:{getattr(player, 'uid', name)}")
        if key in seen_opp:
            continue
        seen_opp.add(key)
        club_name = str(getattr(player, "club_name", None) or "").strip() or club["name"]
        opponents.append({"club": club_name, "name": name, "id": player_id})
    squad = senior or other_squad
    squad.sort(key=lambda row: row["name"].casefold())
    opponents.sort(key=lambda row: (row["club"].casefold(), row["name"].casefold()))
    return squad, opponents


def _public_result(result: dict[str, Any]) -> dict[str, Any]:
    out = dict(result)
    clubs = []
    for club in result.get("clubs") or []:
        item = dict(club)
        comps = item.get("competitions") or []
        item["competitions"] = list(comps)
        clubs.append(item)
    out["clubs"] = clubs
    out["competitions"] = list(result.get("competitions") or [])
    return out


def load_schedule_roster(
    save_path: str | None = None,
    *,
    refresh: bool = False,
) -> dict[str, Any]:
    """Read the newest default ``.fm`` (or ``save_path``) into squad + opponent rows.

    Friendlies are dropped. Opponent clubs come from the managed club's
    first-team fixtures. The managed list is that first-team squad. Opponent
    rows include every player at those clubs. Returns name / id only (plus
    club for opponents) — not full player records.
    """
    global _cache
    raw = (save_path if save_path is not None else default_save_path()).strip()
    path = Path(raw).expanduser() if raw else None
    if path is None or not path.is_file():
        where = str(path) if path is not None else "the default games folder"
        return {"ok": False, "error": f"No save file found at {where}."}

    key = (str(path.resolve()), int(path.stat().st_mtime_ns))
    if not refresh:
        with _cache_lock:
            cached = _cache
        if cached and cached.get("key") == key:
            return _public_result(cached["result"])

    result = _read_schedule_roster(path)
    if result.get("ok"):
        with _cache_lock:
            _cache = {"key": key, "result": result}
    return _public_result(result)


def _read_schedule_roster(path: Path) -> dict[str, Any]:
    import fmsave

    started = time.perf_counter()
    names = competition_name_map() or None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with fmsave.open(path, competition_names=names) as career_save:
                info = career_save.info
                managed_rows = list(career_save.managed_clubs() or [])
                if not managed_rows:
                    return {
                        "ok": False,
                        "error": "This save has no managed club.",
                        "save_path": str(path),
                    }
                managed = managed_rows[0]
                managed_uid = int(managed.club_uid)
                managed_name = str(
                    getattr(managed, "club_name", None) or ""
                ).strip()
                clubs = opponent_clubs_from_fixtures(career_save.fixtures(), managed_uid)
                squad, opponents = split_roster_players(
                    career_save.players(),
                    managed_club_uid=managed_uid,
                    opponent_clubs=clubs,
                )
                game_date = getattr(info, "game_date", None)
                game_label = str(getattr(info, "game", "") or "")
    except FileNotFoundError:
        return {"ok": False, "error": f"Save file not found: {path}"}
    except Exception as exc:
        return {"ok": False, "error": str(exc) or exc.__class__.__name__, "save_path": str(path)}

    competitions = sorted(
        {name for club in clubs.values() for name in club["competitions"]},
        key=str.casefold,
    )
    club_rows = [
        {
            "uid": uid,
            "name": entry["name"],
            "competitions": sorted(entry["competitions"], key=str.casefold),
        }
        for uid, entry in sorted(clubs.items(), key=lambda item: item[1]["name"].casefold())
    ]
    return {
        "ok": True,
        "save_path": str(path.resolve()),
        "save_name": path.name,
        "game": game_label or None,
        "game_date": game_date.isoformat() if game_date else None,
        "managed_club_uid": managed_uid,
        "managed_club_name": managed_name or None,
        "competitions": competitions,
        "clubs": club_rows,
        "squad": squad,
        "opponents": opponents,
        "elapsed_ms": int((time.perf_counter() - started) * 1000),
    }
