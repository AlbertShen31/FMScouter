"""First-team schedule opponents, with friendlies removed."""
from types import SimpleNamespace

from services.schedule_roster import (
    is_friendly_competition,
    opponent_clubs_from_fixtures,
    split_roster_players,
)


def _fx(**kwargs):
    base = dict(
        home_club_uid=1,
        away_club_uid=2,
        home_club_name="Us",
        away_club_name="Them",
        home_team_slot=0,
        away_team_slot=0,
        competition_name="League",
    )
    base.update(kwargs)
    return SimpleNamespace(**base)


def test_friendly_name_match():
    assert is_friendly_competition("Friendly")
    assert is_friendly_competition("Pre-Season Friendly")
    assert not is_friendly_competition("LaLiga")
    assert not is_friendly_competition(None)


def test_senior_schedule_skips_friendlies_and_youth():
    fixtures = [
        _fx(away_club_uid=10, away_club_name="League FC", competition_name="LaLiga"),
        _fx(away_club_uid=11, away_club_name="Friendly FC", competition_name="Friendly"),
        _fx(
            away_club_uid=12,
            away_club_name="Youth FC",
            home_team_slot=1,
            competition_name="U19 League",
        ),
        _fx(
            home_club_uid=13,
            home_club_name="Cup FC",
            away_club_uid=1,
            away_club_name="Us",
            away_team_slot=0,
            home_team_slot=0,
            competition_name="Cup",
        ),
    ]
    clubs = opponent_clubs_from_fixtures(fixtures, 1)
    assert set(clubs) == {10, 13}
    assert clubs[10]["name"] == "League FC"
    assert clubs[13]["competitions"] == {"Cup"}


def test_without_slot0_keeps_other_teams():
    fixtures = [
        _fx(home_team_slot=1, away_club_uid=20, away_club_name="Only", competition_name="League"),
        _fx(home_team_slot=1, away_club_uid=21, away_club_name="Pal", competition_name="Friendly"),
    ]
    clubs = opponent_clubs_from_fixtures(fixtures, 1)
    assert set(clubs) == {20}


def test_split_players_by_club():
    players = [
        SimpleNamespace(name="A", unique_id=1, club_uid=1, club_name="Us", uid=100, team_slot=0),
        SimpleNamespace(name="Youth", unique_id=9, club_uid=1, club_name="Us", uid=109, team_slot=1),
        SimpleNamespace(name="B", unique_id=2, club_uid=10, club_name="League FC", uid=101, team_slot=2),
        SimpleNamespace(name="C", unique_id=3, club_uid=99, club_name="Other", uid=102, team_slot=0),
        SimpleNamespace(name="", common_name="Dee", unique_id=None, club_uid=1, club_name="Us", uid=103, team_slot=0),
    ]
    clubs = {10: {"uid": 10, "name": "League FC", "competitions": {"LaLiga"}}}
    squad, opponents = split_roster_players(
        players,
        managed_club_uid=1,
        opponent_clubs=clubs,
    )
    assert [row["name"] for row in squad] == ["A", "Dee"]
    assert squad[0]["id"] == "1"
    assert squad[1]["id"] == ""
    assert opponents == [{"club": "League FC", "name": "B", "id": "2"}]


def test_squad_falls_back_when_no_senior_slot():
    players = [
        SimpleNamespace(name="Only", unique_id=4, club_uid=1, club_name="Us", uid=1, team_slot=2),
    ]
    squad, opponents = split_roster_players(
        players,
        managed_club_uid=1,
        opponent_clubs={},
    )
    assert squad == [{"name": "Only", "id": "4"}]
    assert opponents == []
