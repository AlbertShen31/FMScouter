"""Schedule results, youth teams, and starting XI from the last match."""
import os
from datetime import date, time
from types import SimpleNamespace

from services.schedule_roster import (
    build_player_rows,
    collect_results,
    draw_from_pool,
    is_friendly_competition,
    match_result,
    resolve_save_name,
    result_table_rows,
    roster_pool,
    starters_by_team,
    team_labels,
    visible_opponents,
    without_removed,
)


def _fx(**kwargs):
    base = dict(
        home_club_uid=1,
        away_club_uid=2,
        home_club_name="Us",
        away_club_name="Them",
        home_team_slot=0,
        away_team_slot=0,
        home_goals=1,
        away_goals=0,
        played=True,
        date=date(2026, 12, 1),
        kick_off_time=None,
        competition_name="League",
    )
    base.update(kwargs)
    return SimpleNamespace(**base)


def _team(slot, club_uid, affiliate=False):
    return SimpleNamespace(slot=slot, club_uid=club_uid, is_affiliate=affiliate)


def test_friendly_name_match():
    assert is_friendly_competition("Friendly")
    assert is_friendly_competition("Pre-Season Friendly")
    assert not is_friendly_competition("LaLiga")
    assert not is_friendly_competition(None)


def test_match_result_from_our_score():
    assert match_result(2, 1) == "W"
    assert match_result(0, 5) == "L"
    assert match_result(1, 1) == "D"
    assert match_result(None, 1) == ""


def test_team_labels_first_youth_and_affiliate():
    teams = [
        _team(0, 1),
        _team(1, 1),
        _team(2, 50, affiliate=True),
        _team(3, 51, affiliate=True),
    ]
    labels = team_labels(teams, {50: "Castilla", 51: "C team"})
    assert labels == {0: "First team", 1: "Youth", 2: "Castilla", 3: "C team"}


def test_results_are_first_team_only_and_drop_friendlies():
    fixtures = [
        _fx(away_club_uid=10, away_club_name="League FC", home_goals=3, away_goals=1),
        _fx(
            away_club_uid=11,
            away_club_name="Friendly FC",
            competition_name="Friendly",
            date=date(2026, 12, 2),
        ),
        _fx(
            away_club_uid=12,
            away_club_name="Youth FC",
            home_team_slot=1,
            away_team_slot=1,
            home_goals=0,
            away_goals=2,
            competition_name="U19 League",
            date=date(2026, 11, 20),
        ),
        _fx(
            home_club_uid=13,
            home_club_name="Cup FC",
            away_club_uid=1,
            away_club_name="Us",
            home_goals=0,
            away_goals=5,
            competition_name="Cup",
            date=date(2026, 12, 5),
        ),
        _fx(played=False, away_club_uid=14, away_club_name="Future FC", date=date(2026, 12, 9)),
        _fx(
            played=False,
            away_club_uid=15,
            away_club_name="Soon FC",
            date=date(2026, 12, 8),
            kick_off_time=time(21, 0),
            competition_name="Cup",
        ),
        _fx(
            played=False,
            home_club_uid=16,
            home_club_name="Away FC",
            away_club_uid=1,
            away_club_name="Us",
            date=date(2026, 12, 12),
        ),
        _fx(
            played=False,
            away_club_uid=17,
            away_club_name="Fourth FC",
            date=date(2026, 12, 20),
        ),
        _fx(
            played=False,
            home_team_slot=1,
            away_club_uid=18,
            away_club_name="Youth Future",
            date=date(2026, 12, 7),
        ),
        _fx(
            played=False,
            competition_name="Friendly",
            away_club_uid=19,
            away_club_name="Friendly Future",
            date=date(2026, 12, 6),
        ),
        _fx(
            played=False,
            away_club_uid=20,
            away_club_name="Old FC",
            date=date(2026, 11, 1),
        ),
    ]
    labels = {1: {0: "First team", 1: "Youth"}}
    schedule, last, upcoming = collect_results(fixtures, {1}, labels, today=date(2026, 12, 5))
    assert [(row["opponent"], row["result"], row["score"], row["team"]) for row in schedule] == [
        ("Cup FC", "W", "5–0", "First team"),
        ("League FC", "W", "3–1", "First team"),
    ]
    assert last[(1, 0)]["opponent_uid"] == 13
    assert last[(10, 0)]["opponent_uid"] == 1
    assert (1, 1) in last
    assert all(row["opponent"] != "Friendly FC" for row in schedule)
    assert [(row["opponent"], row["venue"], row["kickoff"], row["team"]) for row in upcoming] == [
        ("Soon FC", "Home", "21:00", "First team"),
        ("Future FC", "Home", "", "First team"),
        ("Away FC", "Away", "", "First team"),
    ]
    assert [row["opponent_uid"] for row in upcoming] == [15, 14, 16]


def test_starters_are_players_who_began_the_last_match():
    last = {
        (1, 0): {"date": date(2026, 12, 5), "opponent_uid": 13, "opponent_slot": 0},
    }
    stats = [
        SimpleNamespace(
            player_uid=7,
            has_stats=True,
            entered_at_minute=None,
            date=date(2026, 12, 5),
            opponent_club_uid=13,
            opponent_team_slot=0,
        ),
        SimpleNamespace(
            player_uid=8,
            has_stats=True,
            entered_at_minute=60,
            date=date(2026, 12, 5),
            opponent_club_uid=13,
            opponent_team_slot=0,
        ),
        SimpleNamespace(
            player_uid=9,
            has_stats=False,
            entered_at_minute=None,
            date=date(2026, 12, 5),
            opponent_club_uid=13,
            opponent_team_slot=0,
        ),
    ]
    found = starters_by_team(stats, last)
    assert found[(1, 0)] == {7}


def test_players_keep_youth_and_starting_label():
    players = [
        SimpleNamespace(name="Keeper", unique_id=1, club_uid=1, club_name="Us", uid=7, team_slot=0),
        SimpleNamespace(name="Bench", unique_id=2, club_uid=1, club_name="Us", uid=8, team_slot=0),
        SimpleNamespace(name="Kid", unique_id=3, club_uid=1, club_name="Us", uid=9, team_slot=1),
        SimpleNamespace(name="Opp XI", unique_id=4, club_uid=10, club_name="League FC", uid=20, team_slot=0),
        SimpleNamespace(name="Opp Kid", unique_id=5, club_uid=10, club_name="League FC", uid=21, team_slot=1),
        SimpleNamespace(name="Elsewhere", unique_id=6, club_uid=99, club_name="Other", uid=30, team_slot=0),
    ]
    labels = {1: {0: "First team", 1: "Youth"}, 10: {0: "First team", 1: "Youth"}}
    teams = {1: [(0, 1, False), (1, 1, False)], 10: [(0, 10, False), (1, 10, False)]}
    starters = {(1, 0): {7}, (1, 1): {9}, (10, 0): {20}, (10, 1): {21}}
    squad, opponents = build_player_rows(
        players,
        managed_club_uid=1,
        our_club_uids={1},
        opponent_uids={10},
        labels_by_club=labels,
        teams_by_club=teams,
        parent_of={},
        starters=starters,
        club_names={1: "Us", 10: "League FC"},
    )
    assert [(row["name"], row["team"], row["lineup"]) for row in squad] == [
        ("Keeper", "First team", "Starting XI"),
        ("Bench", "First team", ""),
        ("Kid", "Youth", ""),
    ]
    assert [(row["name"], row["team"], row["lineup"]) for row in opponents] == [
        ("Opp XI", "First team", "Starting XI"),
        ("Opp Kid", "Youth", ""),
    ]


def test_result_rows_put_latest_date_first_including_unplayed():
    played = [
        {
            "id": "p1",
            "date": "2026-12-05",
            "opponent": "Cup FC",
            "score": "5–0",
            "result": "W",
        },
        {
            "id": "p2",
            "date": "2026-12-01",
            "opponent": "League FC",
            "score": "3–1",
            "result": "W",
        },
    ]
    upcoming = [
        {
            "id": "u1",
            "date": "2026-12-08",
            "kickoff": "21:00",
            "opponent": "Soon FC",
            "venue": "Home",
        },
        {"id": "u2", "date": "2026-12-09", "kickoff": "", "opponent": "Future FC", "venue": "Home"},
        {"id": "u3", "date": "2026-12-12", "kickoff": "", "opponent": "Away FC", "venue": "Away"},
    ]
    rows = result_table_rows(played, upcoming)
    assert [row["opponent"] for row in rows] == [
        "Away FC",
        "Future FC",
        "Soon FC",
        "Cup FC",
        "League FC",
    ]
    assert rows[2]["date"] == "2026-12-08 21:00"
    assert rows[2]["result"] == "Home"
    assert rows[2]["score"] == ""
    assert rows[3]["result"] == "W"


def test_resolve_save_name_from_path_or_games_folder(tmp_path):
    older = tmp_path / "fm26"
    newer = tmp_path / "fm27"
    older.mkdir()
    newer.mkdir()
    old_save = older / "Career.fm"
    new_save = newer / "career.fm"
    other = newer / "Other.fm"
    old_save.write_bytes(b"old")
    new_save.write_bytes(b"new")
    other.write_bytes(b"other")
    os.utime(old_save, (1_700_000_000, 1_700_000_000))
    os.utime(new_save, (1_800_000_000, 1_800_000_000))
    dirs = [older, newer]
    found, error = resolve_save_name("Career", games_dirs=dirs)
    assert error is None
    assert found == str(new_save.resolve())
    found, error = resolve_save_name(str(other), games_dirs=dirs)
    assert error is None
    assert found == str(other.resolve())
    missing, error = resolve_save_name("Missing", games_dirs=dirs)
    assert missing is None
    assert error == "No save named Missing in the games folder."
    empty, error = resolve_save_name("  ", games_dirs=dirs)
    assert empty is None
    assert error == "Enter a save file name."


def test_selected_result_filters_opponent_players():
    opponents = [
        {"name": "A", "club": "League FC", "club_uids": [10]},
        {"name": "B", "club": "Cup FC", "club_uids": [13]},
    ]
    schedule = [
        {"id": "a", "opponent": "League FC", "opponent_uid": 10},
        {"id": "b", "opponent": "Cup FC", "opponent_uid": 13},
    ]
    all_rows, all_label = visible_opponents(opponents, schedule, None)
    assert len(all_rows) == 2
    assert "2 players" in all_label
    picked, label = visible_opponents(opponents, schedule, ["b"])
    assert [row["name"] for row in picked] == ["B"]
    assert label.startswith("Cup FC")


def test_pools_split_xi_first_team_and_everyone():
    rows = [
        {"key": "1", "name": "Starter", "team": "First team", "lineup": "Starting XI"},
        {"key": "2", "name": "Squad", "team": "First team", "lineup": ""},
        {"key": "3", "name": "Kid", "team": "Youth", "lineup": ""},
        {"key": "4", "name": "Castilla", "team": "Castilla", "lineup": ""},
    ]
    assert [row["name"] for row in roster_pool(rows, "xi")] == ["Starter"]
    assert [row["name"] for row in roster_pool(rows, "first")] == ["Squad"]
    assert [row["name"] for row in roster_pool(rows, "all")] == [
        "Starter",
        "Squad",
        "Kid",
        "Castilla",
    ]
    kept = without_removed(rows, ["2"])
    assert draw_from_pool(kept, "first") is None

    class _Last:
        @staticmethod
        def choice(pool):
            return pool[-1]

    picked = draw_from_pool(rows, "all", rng=_Last())
    assert picked["name"] == "Castilla"
