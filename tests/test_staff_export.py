"""Staff CSV parse, eligibility, and role ranking."""
from __future__ import annotations

import services.export_library as lib
from scoring import staff_scorer as ss
from scoring.staff_export import (
    STAFF_ATTR_HEADERS,
    parse_staff_export,
    score_staff_for_role,
)
from services.fmsave_export import _STAFF_ATTR_FIELD_TO_CSV, _staff_attrs_to_csv


SAMPLE_CSV = """Name;Unique ID;Age;Club;Nation;Job;Wage;Judging Player Ability;Judging Player Potential;Judging Staff Ability;Negotiating;Tactical Knowledge;Determination;Attacking;Physiotherapy;People Management;Motivating
Ada Scout;100;42;FC Test;ENG;Scout;$50K p/a;18;17;12;10;16;14;12;5;14;15
Bob Coach;101;38;FC Test;ENG;Coach;$40K p/a;12;11;8;6;9;12;18;4;13;12
Cara Blank;102;50;Free;WAL;Scout;;;18;17;;;;;;;
"""


def test_goalkeeping_maps_to_three_gk_columns():
    headers = _STAFF_ATTR_FIELD_TO_CSV["goalkeeping"]
    assert headers == ("GK Distribution", "GK Handling", "GK Shot Stopping")


def test_staff_attrs_to_csv_expands_goalkeeping():
    class _Attrs:
        goalkeeping = 14
        attacking = 11
        defending = None
        possession = 15
        authority = 9

        def to_display_scale(self):
            return self

    cells = _staff_attrs_to_csv(_Attrs())
    assert cells["GK Distribution"] == "14"
    assert cells["GK Handling"] == "14"
    assert cells["GK Shot Stopping"] == "14"
    assert cells["Attacking"] == "11"
    assert cells["Defending"] == ""
    assert cells["Mental"] == "15"
    assert cells["Level of Discipline"] == "9"


def test_parse_possession_authority_aliases():
    text = (
        "Name;Unique ID;Judging Player Ability;Judging Player Potential;"
        "Possession;Authority;Physiotherapy;Attacking\n"
        "Pat;1;12;11;16;8;5;10\n"
    )
    rows = parse_staff_export(text)
    assert len(rows) == 1
    assert rows[0]["attrs"]["mental"] == 16.0
    assert rows[0]["attrs"]["level_of_discipline"] == 8.0


def test_parse_staff_export_and_rank_scout():
    rows = parse_staff_export(SAMPLE_CSV)
    assert len(rows) == 3
    by_name = {r["name"]: r for r in rows}
    assert by_name["Ada Scout"]["attrs"]["judging_player_ability"] == 18.0
    assert "mental" not in by_name["Ada Scout"]["attrs"]
    scored = score_staff_for_role(rows, "scout")
    scores = {r["name"]: r["score"] for r in scored}
    assert scores["Ada Scout"] is not None
    assert scores["Ada Scout"] > scores["Bob Coach"]
    # Sparse high JPA/JPP can outrank fuller profiles when missing attrs are omitted.
    assert scores["Cara Blank"] is not None


def test_omit_missing_does_not_default_blanks_to_one():
    result = ss.score_role(
        "scout",
        {"judging_player_ability": 20, "judging_player_potential": 20},
        omit_missing=True,
    )
    assert result["score"] == 20.0
    assert "tactical_knowledge" in result["missing"]
    assert result["used_weight"] < result["total_weight"]


def test_manual_blank_still_defaults_to_one():
    result = ss.score_role("scout", {"judging_player_ability": 20})
    # Other weighted attrs default to 1 → pulls average down.
    assert result["score"] is not None
    assert result["score"] < 20.0
    assert not result["missing"]


def test_classify_eligibility_staff_not_role_scores():
    elig = lib.classify_eligibility(SAMPLE_CSV)
    assert elig["staff_scores"] is True
    assert elig["role_scores"] is False
    assert "staff_scores" in elig["pages"]


def test_staff_attr_headers_cover_scorer_labels():
    labels = {str(a["label"]) for a in ss.attributes()}
    # Possession / Authority are fmsave aliases for Mental / Level of Discipline.
    mapped = set(STAFF_ATTR_HEADERS) - {"Possession", "Authority"}
    assert mapped <= labels
    assert STAFF_ATTR_HEADERS["Possession"] == "mental"
    assert STAFF_ATTR_HEADERS["Authority"] == "level_of_discipline"
