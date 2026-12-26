"""Raw save-export mode: skip Moneyball normalization, basic calcs only."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import services.export_library as lib
import services.fmsave_export as fms
from tests.test_fmsave_season_columns import _sample_stats


def test_normalize_export_mode():
    assert fms._normalize_export_mode("raw") == "raw"
    assert fms._normalize_export_mode("BASIC") == "raw"
    assert fms._normalize_export_mode("moneyball") == "moneyball"
    assert fms._normalize_export_mode(None) == "moneyball"


def test_season_columns_raw_uses_basic_per90_only():
    cols = fms._season_columns(_sample_stats(), mode="raw")
    assert cols["Appearances"] == "12"
    assert cols["Goals"] == "5"
    assert cols["Goals per 90 minutes"] == "0.5"
    assert cols["xG-OP"] == "-1.5"
    assert cols["Fouls Made per 90"] == "0.9"
    # Conv % is unused by Player stats; keep it blank in raw mode.
    assert cols["Conv %"] == ""
    # Player stats scores these rates; raw mode must still emit them.
    assert cols["Pass Completion Ratio"] == "85"
    assert cols["Possession Won per 90"] == "5"
    assert cols["Possession Lost per 90"] == "7.5"
    assert cols["Headers Won Percentage"] == "50"
    assert cols["Tackle Completion Percentage"] == "70"


def test_identity_and_finance_raw_skip_moneyball_formatting(monkeypatch):
    monkeypatch.setattr(fms, "nation_name_map", lambda: {164: "Romania"})
    monkeypatch.setattr(
        "services.division_catalog.nation_abbreviation",
        lambda label: "ROU" if label == "Romania" else label,
    )
    player = SimpleNamespace(
        name="Ada",
        unique_id=99,
        age=24,
        club_name="FC Rapid",
        on_loan=False,
        loan_parent_club_name=None,
        nation_id=164,
        club_fa_nation_id=164,
        club_nation_id=164,
        second_nation_ids=(),
        natural_positions=("DC", "DL"),
        accomplished_positions=("WBL",),
        height_cm=180,
        left_foot=20,
        right_foot=12,
        ability=SimpleNamespace(current=140, potential=160),
        reputation=SimpleNamespace(world=5000),
        contract=SimpleNamespace(
            wage=10_000,
            end=date(2030, 6, 30),
            clauses=(),
        ),
        transfer_value=2_500_000,
        attributes=SimpleNamespace(),
    )
    identity = fms._identity_columns(player, division="Liga I", mode="raw")
    assert identity["Division"] == "Liga I"
    assert identity["Based In"] == "Romania"
    assert identity["Height"] == "180"
    assert identity["Left Foot"] == "20"
    assert identity["Best Pos"] == "DC"
    assert identity["Position"] == "DC, DL, WBL"
    assert "D (" not in identity["Position"]

    finance = fms._finance_columns(player, mode="raw")
    assert finance["Salary"] == "10000 p/w"
    assert finance["Transfer Value"] == "2500000"
    assert finance["Expires"] == "2030-06-30"
    assert finance["Minimum Fee Release Clause"] == ""


def test_raw_upload_excludes_squad_finance(tmp_path, monkeypatch):
    monkeypatch.setattr(lib, "UPLOADS_DIR", tmp_path)
    monkeypatch.setattr(lib, "UPLOADS_INDEX_PATH", tmp_path / "index.json")
    (tmp_path / "index.json").write_text("[]", encoding="utf-8")

    csv_text = (
        "Player;Age;Club;Position;Best Pos;Salary;Appearance Fee;"
        "Unused Substitute Fee;Minutes;Goals\n"
        "Ada;20;FC;ST;ST;10000 p/w;100;50;900;5\n"
    )
    elig = lib.classify_eligibility(csv_text)
    assert elig["squad_finance"] is True
    entry = lib.save_upload(
        "fmsave_raw_squad_test.csv",
        csv_text,
        export_source=lib.EXPORT_SOURCE_FMSAVE,
        export_mode=lib.EXPORT_MODE_RAW,
        eligibility=elig,
        player_count=1,
        precompute=False,
    )
    assert entry["export_mode"] == "raw"
    assert entry["squad_finance"] is False
    assert "squad_finance" not in (entry.get("pages") or [])
    assert lib.is_raw_fmsave_export(entry) is True
    assert lib.has_shortlist_finance(entry["id"]) is False


def test_export_filename_raw_prefix():
    name = fms._export_filename(
        "squad",
        Path("My Save.fm"),
        date(2027, 3, 15),
        mode="raw",
    )
    assert name.startswith("fmsave_raw_squad_")
    assert name.endswith("2027-03.csv")


def test_player_row_raw_wires_mode():
    player = SimpleNamespace(
        name="Ada",
        unique_id=1,
        age=22,
        club_name="A",
        on_loan=False,
        loan_parent_club_name=None,
        nation_id=None,
        club_fa_nation_id=None,
        club_nation_id=None,
        second_nation_ids=(),
        natural_positions=("ST",),
        accomplished_positions=(),
        height_cm=175,
        left_foot=10,
        right_foot=15,
        ability=None,
        reputation=None,
        contract=None,
        transfer_value=None,
        attributes=SimpleNamespace(**{field: 10 for field in fms.ATTR_FIELD_TO_CSV}),
    )
    row = fms._player_row(player, _sample_stats(), division="X", mode="raw")
    assert row["Division"] == "X"
    assert row["Height"] == "175"
    assert row["Appearances"] == "12"
    assert row["Conv %"] == ""
    assert row["Possession Won per 90"] == "5"
    assert row["Pass Completion Ratio"] == "85"


def test_export_moneyball_csv_raw_skips_divisions_and_history(tmp_path, monkeypatch):
    save = tmp_path / "career.fm"
    save.write_bytes(b"fm")
    fms.clear_preload_cache()

    attrs = SimpleNamespace(**{field: 12 for field in fms.ATTR_FIELD_TO_CSV})
    player = SimpleNamespace(
        uid=1,
        unique_id=101,
        name="Ada",
        age=24,
        club_uid=50,
        club_name="FC",
        on_loan=False,
        loan_parent_club_name=None,
        nation_id=164,
        club_fa_nation_id=164,
        club_nation_id=164,
        second_nation_ids=(),
        natural_positions=("ST",),
        accomplished_positions=(),
        height_cm=180,
        left_foot=15,
        right_foot=15,
        ability=SimpleNamespace(current=120, potential=140),
        reputation=SimpleNamespace(world=1000),
        contract=None,
        transfer_value=None,
        attributes=attrs,
    )

    season = _sample_stats()
    season.player_uid = 1
    season.club_uid = 50

    class _StatsTable:
        def where(self, **_kwargs):
            return [season]

    history = mock.Mock(
        side_effect=AssertionError("history should not run in raw mode")
    )

    career = SimpleNamespace(
        info=SimpleNamespace(
            game_date=date(2027, 1, 1),
            game="FM27",
            build="1",
            known_build=True,
        ),
        managed_clubs=lambda: [SimpleNamespace(club_uid=50)],
        player_season_stats=lambda: _StatsTable(),
        player_season_history=history,
    )

    class _OpenCM:
        def __enter__(self):
            return career

        def __exit__(self, *args):
            return False

    # Seed preload so export reuses players and skips the fmsave decode hook.
    key = fms._preload_cache_key(save)
    fms._preload_cache = {
        "key": key,
        "players": [player],
        "by_scope": {"all": [player], "squad": [player]},
        "export_ready": True,
        "managed_club_uid": 50,
        "meta": {"ok": True, "save_total": 1, "squad_total": 1},
    }

    import types
    import sys

    fake_fmsave = types.ModuleType("fmsave")
    fake_fmsave.open = lambda *a, **k: _OpenCM()
    fake_fmsave.ReaderCheckError = type("ReaderCheckError", (Exception,), {})
    fake_fmsave.UnsupportedGameError = type("UnsupportedGameError", (Exception,), {})
    fake_models = types.ModuleType("fmsave.models")
    fake_season = types.ModuleType("fmsave.models.season_stats")
    fake_season.SeasonStatsKind = SimpleNamespace(OVERALL="OVERALL")
    monkeypatch.setitem(sys.modules, "fmsave", fake_fmsave)
    monkeypatch.setitem(sys.modules, "fmsave.models", fake_models)
    monkeypatch.setitem(sys.modules, "fmsave.models.season_stats", fake_season)

    monkeypatch.setattr(fms, "competition_name_map", lambda: {})
    monkeypatch.setattr(fms, "nation_name_map", lambda: {164: "Romania"})
    div_mock = mock.Mock(return_value={50: "Liga I"})
    monkeypatch.setattr(fms, "_build_club_divisions", div_mock)
    monkeypatch.setattr(
        "services.export_library.classify_eligibility",
        lambda _text: {
            "role_scores": True,
            "stats": True,
            "squad_finance": False,
            "staff_scores": False,
        },
    )

    csv_text, meta = fms.export_moneyball_csv(
        str(save),
        scope="squad",
        mode="raw",
    )
    assert meta["mode"] == "raw"
    assert meta["players_from_preload"] is True
    assert "fmsave_raw_squad_" in meta["filename"]
    assert "Ada" in csv_text
    assert "180" in csv_text
    assert "Liga I" in csv_text
    div_mock.assert_called_once()
    history.assert_not_called()
