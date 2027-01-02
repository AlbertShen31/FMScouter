"""fmsave exports skip limited-tracking detection."""
from __future__ import annotations

import services.export_library as lib
import services.player_profiles as profiles
import services.upload_cache as upload_cache


GK_SAVE_EXPORT_CSV = (
    "Player,Unique ID,Age,Club,Division,Based In,Best Pos,Position,Minutes,"
    "Passes Attempted,Passes Attempted per 90,Goals Allowed,xGP,xGP/90,"
    "Interceptions,Interceptions per 90,Key Passes,Key Passes per 90,"
    "Progressive Passes per 90,Clearances,Clearances per 90,Possession Won per 90\n"
    "Nic,9,28,FCSB,Liga I,Romania,GK,GK,2700,"
    "800,26.7,30,2.4,0.08,"
    "0,0,1,0.03,"
    "0.4,0,0,0.2\n"
)


LIMITED_MONEYBALL_CSV = (
    "Name,Division,Best Pos,Position,Minutes,Passes Attempted,"
    "Passes Attempted per 90,Shots,Shot/90,Tackles Attempted,Goals,"
    "Goals per 90 minutes,xA,Interceptions,Interceptions per 90,"
    "Key Passes,Key Passes per 90,Progressive Passes per 90,"
    "Clearances,Clearances per 90,Possession Won per 90\n"
    "Ada,Ligat Ha'Al,MC,M (C),900,80,8,4,0.4,6,2,0.2,0.2,0,0,0,0,0,0,0,0\n"
    "Bea,Ligat Ha'Al,MC,M (C),900,80,8,4,0.4,6,2,0.2,0.2,0,0,0,0,0,0,0,0\n"
)


def _patch_uploads(monkeypatch, tmp_path):
    uploads = tmp_path / "uploads"
    cache = tmp_path / "cache"
    uploads.mkdir()
    cache.mkdir()
    monkeypatch.setattr(lib, "UPLOADS_DIR", uploads)
    monkeypatch.setattr(lib, "UPLOADS_INDEX_PATH", uploads / "index.json")
    monkeypatch.setattr(upload_cache, "UPLOAD_CACHE_DIR", cache)
    (uploads / "index.json").write_text("[]\n", encoding="utf-8")
    return uploads


def test_is_fmsave_export_by_tag():
    assert lib.is_fmsave_export({"export_source": "fmsave"})
    assert lib.is_fmsave_export({"export_source": "FMSAVE"})
    assert not lib.is_fmsave_export({"export_source": "moneyball"})
    assert not lib.is_fmsave_export({})


def test_is_fmsave_export_by_filename():
    assert lib.is_fmsave_export(
        {"original_name": "fmsave_all_Leicester_Beta_2027-04.csv"}
    )
    assert lib.is_fmsave_export(
        {
            "stored_name": "f6d9b76b5982_fmsave_all_Leicester_Beta_2027-04.csv",
            "original_name": "other.csv",
        }
    )
    assert not lib.is_fmsave_export({"original_name": "Romania_2029-11.csv"})


def test_list_limited_tracking_skips_fmsave(monkeypatch):
    entries = [
        {
            "id": "a",
            "original_name": "Romania.csv",
            "limited_tracking_divisions": ["Ligat Ha'Al", "CSL"],
        },
        {
            "id": "b",
            "export_source": "fmsave",
            "original_name": "fmsave_all_X.csv",
            "limited_tracking_divisions": ["Premier League", "EFL Championship"],
        },
    ]
    monkeypatch.setattr(lib, "list_files", lambda: entries)
    monkeypatch.setattr(
        lib, "get_file", lambda fid: next((e for e in entries if e["id"] == fid), None)
    )
    assert lib.list_limited_tracking_divisions() == ["CSL", "Ligat Ha'Al"]
    assert lib.list_limited_tracking_divisions(file_id="b") == []
    assert lib.list_limited_tracking_divisions(file_id="a") == ["CSL", "Ligat Ha'Al"]


def test_uncached_fmsave_gk_export_keeps_xg_prevented(tmp_path, monkeypatch):
    _patch_uploads(monkeypatch, tmp_path)
    entry = lib.save_upload(
        "fmsave_squad_gk.csv",
        GK_SAVE_EXPORT_CSV,
        export_source=lib.EXPORT_SOURCE_FMSAVE,
        precompute=False,
    )
    players = upload_cache.parse_stats_csv_for_upload(
        GK_SAVE_EXPORT_CSV, entry
    )
    gk = players[0]
    assert gk["stats_limited_tracking"] is False
    assert gk["stats_unavailable"] == []
    assert gk["stats"]["xg_prevented"] == 0.08

    loaded = profiles.load_stats_players_for_file(
        entry["id"], compute_if_missing=False
    )
    assert loaded[0]["stats"]["xg_prevented"] == 0.08
    assert loaded[0]["stats_unavailable"] == []


def test_uncached_moneyball_csv_still_applies_limited_tracking(tmp_path, monkeypatch):
    _patch_uploads(monkeypatch, tmp_path)
    entry = lib.save_upload(
        "Romania_limited.csv",
        LIMITED_MONEYBALL_CSV,
        precompute=False,
    )
    players = upload_cache.parse_stats_csv_for_upload(
        LIMITED_MONEYBALL_CSV, entry
    )
    assert players[0]["stats_limited_tracking"] is True
    assert "key_passes" in players[0]["stats_unavailable"]


def test_merged_save_export_not_limited_by_scouting_league():
    from scoring.stats_availability import limited_divisions_for_players
    from scoring.stats_detail_transform import engine_detail_level_for_player
    from scoring.stats_scorer import parse_stats_export, player_in_limited_league

    save_csv = (
        "Player,Unique ID,Age,Club,Division,Based In,Best Pos,Position,Minutes,"
        "Passes Attempted,Passes Attempted per 90,Shots,Shot/90,Tackles Attempted,"
        "Goals,Goals per 90 minutes,xA,Interceptions,Interceptions per 90,"
        "Key Passes,Key Passes per 90,Progressive Passes per 90,"
        "Clearances,Clearances per 90,Possession Won per 90\n"
        "Dana,11,26,Maccabi,Ligat Ha'Al,Israel,MC,M (C),1800,"
        "900,45,20,1.0,30,4,0.2,1.5,40,2.0,25,1.25,8.0,20,1.0,6.0\n"
    )
    squad = parse_stats_export(save_csv, apply_limited_tracking=False)
    scout = parse_stats_export(LIMITED_MONEYBALL_CSV)
    merged = [*squad, *scout]
    limited = limited_divisions_for_players(merged, ["Ligat Ha'Al"])
    dana = squad[0]
    ada = scout[0]
    assert dana["stats"]["interceptions"] == 2.0
    assert limited == []
    assert player_in_limited_league(dana, limited) is False
    assert player_in_limited_league(ada, limited) is True
    assert engine_detail_level_for_player(dana, limited_divisions=limited) == "no_detail"
    assert engine_detail_level_for_player(ada, limited_divisions=limited) == "inactive"


LIMITED_MONEYBALL_PACK_CSV = (
    "Name,Unique ID,Age,Club,Division,Best Pos,Position,Minutes,Passes Attempted,"
    "Passes Attempted per 90,Shots,Shot/90,Tackles Attempted,Goals,"
    "Goals per 90 minutes,xA,Interceptions,Interceptions per 90,"
    "Key Passes,Key Passes per 90,Progressive Passes per 90,"
    "Clearances,Clearances per 90,Possession Won per 90\n"
    "Ada,1,25,Maccabi,Ligat Ha'Al,MC,M (C),900,80,8,4,0.4,6,2,0.2,0.2,0,0,0,0,0,0,0,0\n"
    "Bea,2,24,Maccabi,Ligat Ha'Al,MC,M (C),900,80,8,4,0.4,6,2,0.2,0.2,0,0,0,0,0,0,0,0\n"
)

SAVE_HAAL_PACK_CSV = (
    "Player,Unique ID,Age,Club,Division,Based In,Best Pos,Position,Minutes,"
    "Passes Attempted,Passes Attempted per 90,Shots,Shot/90,Tackles Attempted,"
    "Goals,Goals per 90 minutes,xA,Interceptions,Interceptions per 90,"
    "Key Passes,Key Passes per 90,Progressive Passes per 90,"
    "Clearances,Clearances per 90,Possession Won per 90\n"
    "Ada,1,26,Maccabi,Ligat Ha'Al,Israel,MC,M (C),1800,"
    "900,45,20,1.0,30,4,0.2,1.5,40,2.0,25,1.25,8.0,20,1.0,6.0\n"
    "Dana,11,26,Maccabi,Ligat Ha'Al,Israel,MC,M (C),1800,"
    "900,45,20,1.0,30,4,0.2,1.5,40,2.0,25,1.25,8.0,20,1.0,6.0\n"
)

SAVE_HAAL_UNUSED_BENCH_CSV = (
    "Player,Unique ID,Age,Club,Division,Based In,Best Pos,Position,Minutes,"
    "Passes Attempted,Passes Attempted per 90,Shots,Shot/90,Tackles Attempted,"
    "Goals,Goals per 90 minutes,xA,Interceptions,Interceptions per 90,"
    "Key Passes,Key Passes per 90,Progressive Passes per 90,"
    "Clearances,Clearances per 90,Possession Won per 90\n"
    "Ada,1,26,Maccabi,Ligat Ha'Al,Israel,MC,M (C),1800,"
    "900,45,20,1.0,30,4,0.2,1.5,40,2.0,25,1.25,8.0,20,1.0,6.0\n"
    "Bea,2,25,Maccabi,Ligat Ha'Al,Israel,MC,M (C),0,"
    "0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0\n"
)

SAVE_HAAL_CONTINUOUS_CSV = (
    "Player,Unique ID,Age,Club,Division,Based In,Best Pos,Position,Minutes,"
    "Passes Attempted,Passes Attempted per 90,Shots,Shot/90,Tackles Attempted,"
    "Goals,Goals per 90 minutes,xA,Interceptions,Interceptions per 90,"
    "Key Passes,Key Passes per 90,Progressive Passes per 90,"
    "Clearances,Clearances per 90,Possession Won per 90\n"
    "Ada,1,26,Maccabi,Ligat Ha'Al,Israel,MC,M (C),1800,"
    "900,45,20,1.0,30,4,0.2,1.5,40,2.0,25,1.25,8.0,20,1.0,6.0\n"
    "Bea,2,25,Maccabi,Ligat Ha'Al,Israel,MC,M (C),1800,"
    "900,45,20,1.0,30,4,0.2,1.5,40,2.0,25,1.25,8.0,20,1.0,6.0\n"
)


def test_mixed_multiyear_pack_keeps_save_export_full_tracking(tmp_path, monkeypatch):
    from scoring.stats_detail_transform import engine_detail_level_for_player
    from scoring.stats_scorer import player_in_limited_league

    _patch_uploads(monkeypatch, tmp_path)
    year1 = lib.save_upload(
        "haal_moneyball.csv", LIMITED_MONEYBALL_PACK_CSV, precompute=True
    )
    year3 = lib.save_upload(
        "fmsave_all_haal.csv",
        SAVE_HAAL_PACK_CSV,
        export_source=lib.EXPORT_SOURCE_FMSAVE,
        precompute=True,
    )
    pack = lib.save_multi_year_pack(
        display_name="HaAl pack",
        years={"1": year1["id"], "3": year3["id"]},
        recompute=True,
    )
    pack = lib.get_file(pack["id"])
    players, _cache = upload_cache.try_stats_players(pack["id"])
    by_name = {p["name"]: p for p in players}
    limited = list(pack.get("limited_tracking_divisions") or [])

    assert by_name["Ada"]["stats"]["interceptions"] == 2.0
    assert by_name["Ada"]["limited_division_tracking"] is False
    assert by_name["Dana"]["limited_division_tracking"] is False
    assert by_name["Bea"]["limited_division_tracking"] is True
    assert limited == []
    assert player_in_limited_league(by_name["Ada"], limited) is False
    assert player_in_limited_league(by_name["Dana"], limited) is False
    assert player_in_limited_league(by_name["Bea"], limited) is True
    assert (
        engine_detail_level_for_player(by_name["Ada"], limited_divisions=limited)
        == "no_detail"
    )
    assert (
        engine_detail_level_for_player(by_name["Dana"], limited_divisions=limited)
        == "no_detail"
    )
    assert (
        engine_detail_level_for_player(by_name["Bea"], limited_divisions=limited)
        == "inactive"
    )


def test_mixed_multiyear_pack_unused_save_row_keeps_limited_season(
    tmp_path, monkeypatch
):
    from scoring.stats_detail_transform import engine_detail_level_for_player
    from scoring.stats_scorer import player_in_limited_league

    _patch_uploads(monkeypatch, tmp_path)
    year1 = lib.save_upload(
        "haal_moneyball.csv", LIMITED_MONEYBALL_PACK_CSV, precompute=True
    )
    year3 = lib.save_upload(
        "fmsave_all_haal.csv",
        SAVE_HAAL_UNUSED_BENCH_CSV,
        export_source=lib.EXPORT_SOURCE_FMSAVE,
        precompute=True,
    )
    pack = lib.save_multi_year_pack(
        display_name="HaAl unused bench",
        years={"1": year1["id"], "3": year3["id"]},
        recompute=True,
    )
    pack = lib.get_file(pack["id"])
    players, _cache = upload_cache.try_stats_players(pack["id"])
    by_name = {p["name"]: p for p in players}
    limited = list(pack.get("limited_tracking_divisions") or [])

    assert by_name["Ada"]["limited_division_tracking"] is False
    assert by_name["Ada"]["stats"]["interceptions"] == 2.0
    assert by_name["Bea"]["minutes"] == 900
    assert by_name["Bea"]["limited_division_tracking"] is True
    assert by_name["Bea"]["stats_limited_tracking"] is True
    assert "interceptions" in (by_name["Bea"].get("stats_unavailable") or [])
    # Ada's Save-export season still drops the mixed Division name.
    assert limited == []
    assert player_in_limited_league(by_name["Ada"], limited) is False
    assert player_in_limited_league(by_name["Bea"], limited) is True
    assert (
        engine_detail_level_for_player(by_name["Ada"], limited_divisions=limited)
        == "no_detail"
    )
    assert (
        engine_detail_level_for_player(by_name["Bea"], limited_divisions=limited)
        == "inactive"
    )


def test_continuous_multiyear_pack_save_year_clears_limited_league(
    tmp_path, monkeypatch
):
    from scoring.multi_year import overlay_player_pct_basis
    from scoring.stats_detail_transform import engine_detail_level_for_player
    from scoring.stats_scorer import player_in_limited_league

    _patch_uploads(monkeypatch, tmp_path)
    year1 = lib.save_upload(
        "haal_moneyball.csv", LIMITED_MONEYBALL_PACK_CSV, precompute=True
    )
    year3 = lib.save_upload(
        "fmsave_all_haal.csv",
        SAVE_HAAL_CONTINUOUS_CSV,
        export_source=lib.EXPORT_SOURCE_FMSAVE,
        precompute=True,
    )
    pack = lib.save_multi_year_pack(
        display_name="HaAl continuous",
        years={"1": year1["id"], "3": year3["id"]},
        recompute=True,
    )
    pack = lib.get_file(pack["id"])
    players, _cache = upload_cache.try_stats_players(pack["id"])
    limited = list(pack.get("limited_tracking_divisions") or [])
    assert limited == []
    for player in players:
        assert player["limited_division_tracking"] is False
        assert player["stats"]["interceptions"] == 2.0
        assert player_in_limited_league(player, limited) is False
        assert (
            engine_detail_level_for_player(player, limited_divisions=limited)
            == "no_detail"
        )
        current = overlay_player_pct_basis(player, pct_basis="current")
        assert current["limited_division_tracking"] is False
        assert (
            engine_detail_level_for_player(current, limited_divisions=limited)
            == "no_detail"
        )
