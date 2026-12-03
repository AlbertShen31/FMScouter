"""Managed squad, youth teams, and non-friendly results from an FM save."""
from __future__ import annotations

import threading
import time
import warnings
from datetime import date, time as clock_time
from pathlib import Path
from typing import Any, Iterable

from services.fmsave_export import (
    competition_name_map,
    default_fm_games_dirs,
    default_save_path,
)

_cache_lock = threading.Lock()
_cache: dict[str, Any] | None = None

_STARTING = "Starting XI"
_FIRST = "First team"
_YOUTH = "Youth"


def is_friendly_competition(name: str | None) -> bool:
    """True when a fixture competition is a friendly."""
    return "friendly" in (name or "").casefold()


def match_result(goals_for: int | None, goals_against: int | None) -> str:
    """W, L, or D from the managed side's score. Blank when the score is missing."""
    if goals_for is None or goals_against is None:
        return ""
    if goals_for > goals_against:
        return "W"
    if goals_for < goals_against:
        return "L"
    return "D"


def _as_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _slot(value: Any) -> int:
    slot = _as_int(value)
    return 0 if slot is None else slot


def _team_parts(team: Any) -> tuple[int, int, bool]:
    if isinstance(team, tuple):
        slot, club_uid, affiliate = team
        return _slot(slot), _as_int(club_uid) or 0, bool(affiliate)
    return (
        _slot(getattr(team, "slot", None)),
        _as_int(getattr(team, "club_uid", None)) or 0,
        bool(getattr(team, "is_affiliate", False)),
    )


def team_labels(
    teams: Iterable[Any],
    names_by_uid: dict[int, str],
    *,
    force_name: str | None = None,
) -> dict[int, str]:
    """Map a club's team slot to First team, a youth-team name, or Youth.

    ``force_name`` labels every slot of an affiliate club (Castilla, C team)
    with that club's name. Their own slot 0 is not the managed first team.
    """
    parsed = [_team_parts(team) for team in teams]
    if force_name:
        if not parsed:
            return {0: force_name}
        return {slot: force_name for slot, _uid, _aff in parsed}

    labels: dict[int, str] = {}
    youth_slots: list[int] = []
    for slot, club_uid, affiliate in parsed:
        if affiliate:
            labels[slot] = names_by_uid.get(club_uid) or _YOUTH
        elif slot == 0:
            labels[slot] = _FIRST
        else:
            youth_slots.append(slot)
    if len(youth_slots) == 1:
        labels[youth_slots[0]] = _YOUTH
    else:
        for index, slot in enumerate(sorted(youth_slots), start=1):
            labels[slot] = f"{_YOUTH} {index}"
    return labels


def _kick(value: Any) -> clock_time:
    if isinstance(value, clock_time):
        return value
    return clock_time.min


def _later(candidate: tuple, current: tuple | None) -> bool:
    if current is None:
        return True
    return candidate[:2] >= current[:2]


def collect_results(
    fixtures: Iterable[Any],
    our_club_uids: set[int],
    team_name_for: dict[int, dict[int, str]],
    *,
    today: date | None = None,
    upcoming_limit: int = 3,
) -> tuple[list[dict[str, Any]], dict[tuple[int, int], dict[str, Any]], list[dict[str, Any]]]:
    """Played first-team results, each club's last match, and the next fixtures.

    ``team_name_for`` maps club uid → slot → label for clubs on our side.
    The last-match map covers every club in the fixture list so an opponent's
    starting XI can use their own last result, not only matches against us.
    Upcoming rows are the soonest unplayed, non-friendly first-team fixtures.
    When ``today`` is set, only fixtures on or after that date are upcoming.
    """
    ours = {int(uid) for uid in our_club_uids}
    schedule: list[dict[str, Any]] = []
    upcoming_rows: list[tuple] = []
    last: dict[tuple[int, int], tuple] = {}
    for fixture in fixtures:
        if is_friendly_competition(getattr(fixture, "competition_name", None)):
            continue
        played_on = getattr(fixture, "date", None)
        if not isinstance(played_on, date):
            continue
        played = bool(getattr(fixture, "played", False))
        home_uid = _as_int(getattr(fixture, "home_club_uid", None))
        away_uid = _as_int(getattr(fixture, "away_club_uid", None))
        if home_uid is None or away_uid is None or home_uid == away_uid:
            continue
        home_slot = _slot(getattr(fixture, "home_team_slot", None))
        away_slot = _slot(getattr(fixture, "away_team_slot", None))
        home_name = str(getattr(fixture, "home_club_name", None) or "").strip()
        away_name = str(getattr(fixture, "away_club_name", None) or "").strip()
        home_goals = _as_int(getattr(fixture, "home_goals", None))
        away_goals = _as_int(getattr(fixture, "away_goals", None))
        competition = str(getattr(fixture, "competition_name", None) or "").strip()
        kick_raw = getattr(fixture, "kick_off_time", None)
        kick = _kick(kick_raw)
        sides = (
            (home_uid, home_slot, home_name, home_goals, away_uid, away_slot, away_name, away_goals, "Home"),
            (away_uid, away_slot, away_name, away_goals, home_uid, home_slot, home_name, home_goals, "Away"),
        )
        for club_uid, slot, _name, goals_for, opp_uid, opp_slot, opp_name, goals_against, venue in sides:
            if played:
                marker = (played_on, kick, opp_uid, opp_slot, opp_name)
                key = (club_uid, slot)
                if _later(marker, last.get(key)):
                    last[key] = marker
            if club_uid not in ours or opp_uid in ours:
                continue
            labels = team_name_for.get(club_uid) or {}
            if labels.get(slot) != _FIRST:
                continue
            if not played:
                if today is not None and played_on < today:
                    continue
                kickoff = kick.strftime("%H:%M") if isinstance(kick_raw, clock_time) else ""
                row_id = f"{played_on.isoformat()}|{club_uid}|{slot}|{opp_uid}|{opp_slot}|{competition}"
                upcoming_rows.append(
                    (
                        played_on,
                        kick,
                        {
                            "id": row_id,
                            "date": played_on.isoformat(),
                            "kickoff": kickoff,
                            "team": _FIRST,
                            "opponent": opp_name,
                            "opponent_uid": opp_uid,
                            "competition": competition,
                            "venue": venue,
                        },
                    )
                )
                continue
            row_id = f"{played_on.isoformat()}|{club_uid}|{slot}|{opp_uid}|{opp_slot}|{competition}"
            schedule.append(
                {
                    "id": row_id,
                    "date": played_on.isoformat(),
                    "team": labels.get(slot, _YOUTH),
                    "opponent": opp_name,
                    "opponent_uid": opp_uid,
                    "competition": competition,
                    "score": (
                        f"{goals_for}–{goals_against}"
                        if goals_for is not None and goals_against is not None
                        else ""
                    ),
                    "result": match_result(goals_for, goals_against),
                }
            )
    schedule.sort(key=lambda row: row["team"].casefold())
    schedule.sort(key=lambda row: row["date"], reverse=True)
    upcoming_rows.sort(key=lambda item: (item[0], item[1], item[2]["opponent"].casefold()))
    upcoming = [row for _day, _kick, row in upcoming_rows[: max(upcoming_limit, 0)]]
    last_matches = {
        key: {
            "date": marker[0],
            "opponent_uid": marker[2],
            "opponent_slot": marker[3],
            "opponent_name": marker[4],
        }
        for key, marker in last.items()
    }
    return schedule, last_matches, upcoming


def starters_by_team(
    stats: Iterable[Any],
    last_matches: dict[tuple[int, int], dict[str, Any]],
) -> dict[tuple[int, int], set[int]]:
    """Player uids who started each team's last competitive match.

    A starter has match statistics and no substitute minute. The match is the
    one stored on ``last_matches`` for that club and team slot.
    """
    lookup: dict[tuple, list[tuple[int, int]]] = {}
    for key, match in last_matches.items():
        token = (match["date"], match["opponent_uid"], match["opponent_slot"])
        lookup.setdefault(token, []).append(key)
    found: dict[tuple[int, int], set[int]] = {key: set() for key in last_matches}
    if not lookup:
        return found
    for record in stats:
        if not getattr(record, "has_stats", False):
            continue
        if getattr(record, "entered_at_minute", None) is not None:
            continue
        player_uid = _as_int(getattr(record, "player_uid", None))
        opponent_uid = _as_int(getattr(record, "opponent_club_uid", None))
        if player_uid is None or opponent_uid is None:
            continue
        token = (
            getattr(record, "date", None),
            opponent_uid,
            _slot(getattr(record, "opponent_team_slot", None)),
        )
        for key in lookup.get(token, ()):
            found[key].add(player_uid)
    return found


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


def build_player_rows(
    players: Iterable[Any],
    *,
    managed_club_uid: int,
    our_club_uids: set[int],
    opponent_uids: set[int],
    labels_by_club: dict[int, dict[int, str]],
    teams_by_club: dict[int, list[tuple[int, int, bool]]],
    parent_of: dict[int, int],
    starters: dict[tuple[int, int], set[int]],
    club_names: dict[int, str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Squad rows and opponent rows with team and starting-XI labels.

    Opponent ``club_uids`` lists every club id that should reveal the player
    when that result is selected: their club, their parent, and an affiliate
    side they are assigned to.
    """
    managed = int(managed_club_uid)
    ours = {int(uid) for uid in our_club_uids}
    opponents = {int(uid) for uid in opponent_uids}
    squad: list[dict[str, Any]] = []
    opponent_rows: list[dict[str, Any]] = []
    seen_squad: set[int] = set()
    seen_opp: set[int] = set()

    for player in players:
        club_uid = _as_int(getattr(player, "club_uid", None))
        player_uid = _as_int(getattr(player, "uid", None))
        if club_uid is None or player_uid is None:
            continue
        slot = _slot(getattr(player, "team_slot", None))
        teams = teams_by_club.get(club_uid) or []
        parent = parent_of.get(club_uid)
        on_ours = club_uid in ours or parent == managed
        show_for: set[int] = set()
        if not on_ours:
            if club_uid in opponents:
                show_for.add(club_uid)
            if parent in opponents:
                show_for.add(parent)
                show_for.add(club_uid)
            for team_slot, team_club, affiliate in teams:
                if team_slot == slot and affiliate and team_club in opponents:
                    show_for.add(team_club)
                    show_for.add(club_uid)
            if not show_for:
                continue
        if on_ours and player_uid in seen_squad:
            continue
        if not on_ours and player_uid in seen_opp:
            continue

        labels = labels_by_club.get(club_uid) or {}
        team = labels.get(slot) or (_FIRST if slot == 0 else _YOUTH)
        # Starting XI is only the side that started the club's last first-team match.
        lineup = ""
        if team == _FIRST and player_uid in starters.get((club_uid, 0), ()):
            lineup = _STARTING
        row = {
            "key": str(player_uid),
            "name": _player_name(player),
            "id": _player_id(player),
            "team": team,
            "lineup": lineup,
            "slot": slot,
        }
        if on_ours:
            seen_squad.add(player_uid)
            squad.append(row)
            continue
        seen_opp.add(player_uid)
        show_for.add(club_uid)
        row["club"] = club_names.get(club_uid) or str(getattr(player, "club_name", None) or "").strip()
        row["club_uids"] = sorted(show_for)
        opponent_rows.append(row)

    squad.sort(key=lambda row: (row["slot"], row["lineup"] != _STARTING, row["name"].casefold()))
    opponent_rows.sort(
        key=lambda row: (
            row["club"].casefold(),
            row["slot"],
            row["lineup"] != _STARTING,
            row["name"].casefold(),
        )
    )
    return squad, opponent_rows


def without_removed(
    rows: list[dict[str, Any]],
    removed: Iterable[str] | None,
) -> list[dict[str, Any]]:
    """Drop players already taken off the list."""
    gone = {str(key) for key in (removed or []) if key}
    if not gone:
        return list(rows)
    return [row for row in rows if str(row.get("key") or "") not in gone]


def roster_pool(rows: Iterable[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    """Players in one random-draw group.

    Starting XI is only players marked from the first-team result. First team
    is the rest of that squad. All is every player still in the list.
    """
    if kind == "xi":
        return [row for row in rows if row.get("lineup") == _STARTING]
    if kind == "first":
        return [
            row
            for row in rows
            if row.get("team") == _FIRST and row.get("lineup") != _STARTING
        ]
    if kind == "all":
        return list(rows)
    return []


def draw_from_pool(
    rows: Iterable[dict[str, Any]],
    kind: str,
    rng: Any = None,
) -> dict[str, Any] | None:
    """One random player from ``kind``, or None when that group is empty."""
    pool = roster_pool(rows, kind)
    if not pool:
        return None
    if rng is None:
        import random

        return random.choice(pool)
    return rng.choice(pool)


def resolve_save_name(
    name: str | None,
    *,
    games_dirs: Iterable[Path] | None = None,
) -> tuple[str | None, str | None]:
    """Resolve a typed save name to a ``.fm`` path.

    A full path is used as given. A file name is matched in the FM games
    folders, with ``.fm`` added when it was left off. The newest match wins
    when more than one edition has that name. Returns ``(path, error)``.
    """
    raw = (name or "").strip().strip('"').strip("'")
    if not raw:
        return None, "Enter a save file name."
    path = Path(raw).expanduser()
    if path.is_file():
        return str(path.resolve()), None
    looks_like_path = (
        path.is_absolute() or "/" in raw or "\\" in raw or raw.startswith("~")
    )
    if looks_like_path:
        return None, f"No save file found at {path}."

    names = [path.name]
    if path.suffix.lower() != ".fm":
        names.append(f"{path.name}.fm")
    wanted = {item.casefold() for item in names}
    folders = list(games_dirs) if games_dirs is not None else list(default_fm_games_dirs())
    matches: list[Path] = []
    for folder in folders:
        if not folder.is_dir():
            continue
        for candidate in folder.glob("*.fm"):
            if candidate.is_file() and candidate.name.casefold() in wanted:
                matches.append(candidate)
    if not matches:
        return None, f"No save named {path.name} in the games folder."
    matches.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    return str(matches[0].resolve()), None


def result_table_rows(
    played: list[dict[str, Any]] | None,
    upcoming: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """Played and unplayed fixtures, latest date first.

    An unplayed fixture keeps its place by date. Venue fills Result until a
    score exists, and kickoff is shown on the date.
    """
    pending: list[tuple[tuple[str, str], dict[str, Any]]] = []
    for row in upcoming or []:
        when = " ".join(part for part in (row.get("date"), row.get("kickoff")) if part)
        pending.append(
            (
                (str(row.get("date") or ""), str(row.get("kickoff") or "")),
                {
                    "id": row.get("id"),
                    "date": when,
                    "team": row.get("team") or "First team",
                    "opponent": row.get("opponent") or "",
                    "opponent_uid": row.get("opponent_uid"),
                    "competition": row.get("competition") or "",
                    "score": "",
                    "result": row.get("venue") or "",
                },
            )
        )
    for row in played or []:
        pending.append(((str(row.get("date") or ""), ""), dict(row)))
    pending.sort(key=lambda item: item[0], reverse=True)
    return [row for _sort, row in pending]


def visible_opponents(
    opponents: list[dict[str, Any]],
    schedule: list[dict[str, Any]],
    selected_ids: list[str] | None,
) -> tuple[list[dict[str, Any]], str]:
    """Players for the selected results, or every schedule club when none are selected."""
    if not selected_ids:
        return opponents, f"Schedule clubs · {len(opponents)} players"
    selected = set(selected_ids)
    wanted: set[int] = set()
    names: list[str] = []
    seen: set[str] = set()
    for row in schedule:
        if row.get("id") not in selected:
            continue
        opp_uid = row.get("opponent_uid")
        if opp_uid is not None:
            wanted.add(int(opp_uid))
        name = str(row.get("opponent") or "")
        if name and name not in seen:
            seen.add(name)
            names.append(name)
    rows = [
        player
        for player in opponents
        if wanted.intersection(player.get("club_uids") or [])
    ]
    title = ", ".join(names) if names else "Selected"
    return rows, f"{title} · {len(rows)} players"


def _public_result(result: dict[str, Any]) -> dict[str, Any]:
    return dict(result)


def load_schedule_roster(
    save_path: str | None = None,
    *,
    refresh: bool = False,
) -> dict[str, Any]:
    """Read the newest default ``.fm`` (or ``save_path``).

    Friendlies are dropped. The results list is the first team only. Players
    still include youth and reserve sides, labeled First team, Youth, or the
    affiliate name. Starting XI is who started the first team's last
    competitive match. ``upcoming`` is the next three unplayed first-team
    fixtures on or after the in-game date.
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


def _slim_clubs(career_save: Any) -> dict[int, dict[str, Any]]:
    slim: dict[int, dict[str, Any]] = {}
    for club in career_save.clubs():
        uid = _as_int(getattr(club, "uid", None))
        if uid is None:
            continue
        teams = []
        for team in getattr(club, "teams", ()) or ():
            teams.append(
                (
                    _slot(getattr(team, "slot", None)),
                    _as_int(getattr(team, "club_uid", None)) or uid,
                    bool(getattr(team, "is_affiliate", False)),
                )
            )
        slim[uid] = {
            "name": str(getattr(club, "name", None) or "").strip(),
            "parent": _as_int(getattr(club, "parent_club_uid", None)),
            "teams": teams,
        }
    return slim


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
                managed_name = str(getattr(managed, "club_name", None) or "").strip()
                clubs = _slim_clubs(career_save)
                parent_of = {
                    uid: club["parent"]
                    for uid, club in clubs.items()
                    if club["parent"] is not None
                }
                names_by_uid = {uid: club["name"] for uid, club in clubs.items()}
                our_ids = {managed_uid}
                our_ids.update(uid for uid, parent in parent_of.items() if parent == managed_uid)
                managed_club = clubs.get(managed_uid) or {"teams": [], "name": managed_name}
                for _slot_n, team_club, affiliate in managed_club["teams"]:
                    if affiliate:
                        our_ids.add(team_club)

                labels_by_club: dict[int, dict[int, str]] = {
                    managed_uid: team_labels(managed_club["teams"], names_by_uid),
                }
                for uid in our_ids:
                    if uid == managed_uid:
                        continue
                    club = clubs.get(uid) or {"teams": [], "name": names_by_uid.get(uid, _YOUTH)}
                    labels_by_club[uid] = team_labels(
                        club["teams"],
                        names_by_uid,
                        force_name=club["name"] or _YOUTH,
                    )

                game_date = getattr(info, "game_date", None)
                if not isinstance(game_date, date):
                    game_date = None
                game_label = str(getattr(info, "game", "") or "")
                schedule, last_matches, upcoming = collect_results(
                    career_save.fixtures(),
                    our_ids,
                    labels_by_club,
                    today=game_date,
                )
                opponent_uids = {int(row["opponent_uid"]) for row in schedule}
                opponent_uids.update(
                    int(row["opponent_uid"])
                    for row in upcoming
                    if row.get("opponent_uid") is not None
                )
                relevant = set(our_ids)
                relevant.update(opponent_uids)
                for uid in list(relevant):
                    for _slot_n, team_club, affiliate in (clubs.get(uid) or {}).get("teams") or ():
                        if affiliate:
                            relevant.add(team_club)
                for uid in relevant:
                    if uid in labels_by_club:
                        continue
                    club = clubs.get(uid)
                    if club is None:
                        continue
                    force = None
                    parent = club["parent"]
                    if parent is not None and parent != uid:
                        force = club["name"] or _YOUTH
                    labels_by_club[uid] = team_labels(
                        club["teams"],
                        names_by_uid,
                        force_name=force,
                    )
                teams_by_club = {
                    uid: list((clubs.get(uid) or {}).get("teams") or [])
                    for uid in relevant
                }
                kept_last = {
                    key: match
                    for key, match in last_matches.items()
                    if key[0] in relevant
                }
                starters = starters_by_team(career_save.player_match_stats(), kept_last)
                squad, opponents = build_player_rows(
                    career_save.players(),
                    managed_club_uid=managed_uid,
                    our_club_uids=our_ids,
                    opponent_uids=opponent_uids,
                    labels_by_club=labels_by_club,
                    teams_by_club=teams_by_club,
                    parent_of=parent_of,
                    starters=starters,
                    club_names=names_by_uid,
                )
    except FileNotFoundError:
        return {"ok": False, "error": f"Save file not found: {path}"}
    except Exception as exc:
        return {
            "ok": False,
            "error": str(exc) or exc.__class__.__name__,
            "save_path": str(path),
        }

    competitions = sorted(
        {
            row["competition"]
            for row in (*schedule, *upcoming)
            if row.get("competition")
        },
        key=str.casefold,
    )
    return {
        "ok": True,
        "save_path": str(path.resolve()),
        "save_name": path.name,
        "game": game_label or None,
        "game_date": game_date.isoformat() if game_date else None,
        "managed_club_uid": managed_uid,
        "managed_club_name": managed_name or None,
        "competitions": competitions,
        "schedule": schedule,
        "upcoming": upcoming,
        "squad": squad,
        "opponents": opponents,
        "elapsed_ms": int((time.perf_counter() - started) * 1000),
    }
