"""Profile libraries, identity matching, and role depth ranking."""
from __future__ import annotations

import pytest

import services.formations as fm
import services.player_profiles as pp


def _isolate_profiles(monkeypatch, tmp_path):
    root = tmp_path / "profiles"
    packs = root / "packs"
    backups = root / "backups"
    packs.mkdir(parents=True)
    monkeypatch.setattr(pp, "PROFILES_DIR", root)
    monkeypatch.setattr(pp, "PROFILES_PACKS_DIR", packs)
    monkeypatch.setattr(pp, "PROFILES_ACTIVE_PATH", root / "active.json")
    monkeypatch.setattr(pp, "PROFILES_BACKUPS_DIR", backups)
    monkeypatch.setattr(pp, "PROFILES_INDEX_PATH", root / "index.json")
    monkeypatch.setattr(pp, "_LEGACY_SLOT_DEPTH_PATH", root / "slot_depth.json")
    monkeypatch.setattr(fm, "exists", lambda _fid: True)
    monkeypatch.setattr(fm, "load", lambda _fid, persist=False: {"name": "5-1-4-0 Dracula"})
    monkeypatch.setattr(fm, "active_id", lambda: "5-1-4-0-dracula")
    return root


def _role_item(name: str, uid: str, role: str, score: float, *, overall: float = 80):
    return {
        "player_key": f"{name}|{uid}",
        "role_column": role,
        "row": {
            "Name": name,
            "Unique ID": uid,
            "Club": "City",
            "Role": role,
            "Score": score,
            "overall": overall,
        },
    }


def test_identity_helpers_prefer_unique_id():
    assert pp.split_player_key("Ada|1844") == ("Ada", "1844")
    assert pp.split_player_key("Ada") == ("Ada", "")
    profile = {
        "player_key": "Ada|1844",
        "row": {"Name": "Ada Popescu", "Unique ID": "1844", "Club": "CFR"},
    }
    assert pp.profile_identity(profile) == ("Ada Popescu", "CFR")
    assert pp._profile_unique_id(profile) == "1844"
    legacy = {"player_key": "Ada|CFR", "row": {}}
    assert pp.profile_identity(legacy) == ("Ada", "CFR")
    assert pp.profile_upsert_key({"player_key": "Ada|1", "role_column": "BPD"}) == (
        "Ada|1",
        "BPD",
    )
    assert pp._slugify("5-1-4-0 Dracula!") == "5-1-4-0-dracula"


def test_create_list_switch_and_delete_libraries(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    pp.ensure_dirs()
    assert pp.active_library_id() == ""
    assert pp.select_value_for_active() == pp.NONE_LIBRARY_VALUE
    with pytest.raises(ValueError, match="profile name"):
        pp.create_library("", "4-3-3")
    with pytest.raises(ValueError, match="formation"):
        pp.create_library("Home", "")
    first = pp.create_library("Home", "4-3-3")
    assert first["name"] == "Home"
    assert first["formation_id"] == "4-3-3"
    assert pp.active_library_id() == first["id"]
    second = pp.create_library("Away", "4-4-2", activate=False)
    assert pp.active_library_id() == first["id"]
    pp.set_active_library(second["id"])
    assert pp.active_library_id() == second["id"]
    pp.set_active_library(None)
    assert pp.active_library_id() == ""
    assert pp.list_role_profiles() == []
    labels = [item["label"] for item in pp.library_options()]
    assert any("Home" in label and "Dracula" in label for label in labels)
    select_labels = [item["label"] for item in pp.library_select_options()]
    assert select_labels[0] == "No profile"
    assert pp.delete_library(first["id"]) is True
    with pytest.raises(ValueError, match="only"):
        pp.delete_library(second["id"])


def test_save_upsert_rank_and_delete_profiles(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    pp.create_library("Home", "4-3-3")
    saved = pp.save_profile_rows(
        [
            _role_item("Ada", "1", "BPD", 14.2, overall=70),
            _role_item("Ben", "2", "BPD", 16.1, overall=60),
            _role_item("Cara", "3", "VOL", 11.0),
        ],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    assert len(saved) == 3
    assert len(pp.list_role_profiles()) == 3
    ranked = pp.auto_rank_role_by_score("BPD")
    assert ranked == 2
    ordered = pp.ordered_profiles_for_role("BPD")
    assert [pp.profile_identity(entry)[0] for entry in ordered] == ["Ben", "Ada"]
    assert ordered[0]["depth_rank"] == 1
    updated = pp.save_profile_rows(
        [_role_item("Ada", "1", "BPD", 17.0, overall=90)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    assert updated[0]["id"] == saved[0]["id"]
    assert updated[0]["row"]["Score"] == 17.0
    assert pp.role_score_from_profile(updated[0])["score"] == pytest.approx(17.0)
    assert pp.delete_profile(saved[1]["id"]) is True
    assert len(pp.list_role_profiles()) == 2


def _stats_role_item(name: str, uid: str, role: str = "BPD"):
    item = _role_item(name, uid, role, 12.0, overall=70)
    item["stats_player"] = {
        "name": name,
        "unique_id": uid,
        "best_pos": "D (C)",
        "position": "D (C)",
        "minutes": 900,
        "pos_group": "def",
        "stats": {"tackles": 2.0},
    }
    return item


def test_refresh_percentiles_keeps_library_after_switch(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    away = pp.create_library("Away", "4-4-2", activate=False)
    pp.set_active_library(home["id"])
    pp.save_profile_rows(
        [_stats_role_item("Ada", "1")],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    pp.set_active_library(away["id"])
    pp.save_profile_rows(
        [_stats_role_item("Zed", "9")],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    pp.set_active_library(home["id"])

    import services.ui_settings as us

    orig = us.build_stats_banding_context

    def switch_during_refresh(*args, **kwargs):
        pp.set_active_library(away["id"])
        return orig(*args, **kwargs)

    monkeypatch.setattr(us, "build_stats_banding_context", switch_during_refresh)
    assert pp.refresh_profile_percentiles({}) >= 1
    away_keys = [
        entry.get("player_key")
        for entry in pp._read_index(away["id"])
    ]
    home_keys = [
        entry.get("player_key")
        for entry in pp._read_index(home["id"])
    ]
    assert home_keys == ["Ada|1"]
    assert away_keys == ["Zed|9"]


def test_refresh_percentiles_keeps_concurrent_save(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    pp.save_profile_rows(
        [_stats_role_item("Ada", "1")],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )

    import services.ui_settings as us

    orig = us.build_stats_banding_context

    def save_during_refresh(*args, **kwargs):
        pp.save_profile_rows(
            [_stats_role_item("Ben", "2")],
            saved_from="role_scores",
            stage_exports=False,
            reinstate_slots=False,
        )
        return orig(*args, **kwargs)

    monkeypatch.setattr(us, "build_stats_banding_context", save_during_refresh)
    assert pp.refresh_profile_percentiles({}) >= 1
    keys = [entry.get("player_key") for entry in pp.list_role_profiles()]
    assert keys == ["Ada|1", "Ben|2"] or set(keys) == {"Ada|1", "Ben|2"}


def test_slot_depth_keeps_other_library_after_switch(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    away = pp.create_library("Away", "4-3-3", activate=False)

    pp.set_active_library(home["id"])
    home_saved = pp.save_profile_rows(
        [_role_item("Ada", "1", "BPD", 14.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    home_pid = home_saved[0]["id"]
    pp.set_slot_order_ids("4-3-3", 0, [home_pid])

    pp.set_active_library(away["id"])
    away_saved = pp.save_profile_rows(
        [_role_item("Zed", "9", "BPD", 15.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    away_pid = away_saved[0]["id"]
    pp.set_slot_order_ids("4-3-3", 0, [away_pid])

    pp.set_active_library(home["id"])
    orig_read = pp._read_slot_depth

    def switch_after_read(library_id=None):
        data = orig_read(library_id)
        if library_id is None or library_id == home["id"]:
            pp.set_active_library(away["id"])
        return data

    monkeypatch.setattr(pp, "_read_slot_depth", switch_after_read)
    ids = pp.get_slot_order_ids("4-3-3", 0, "BPD", seed=True)
    monkeypatch.setattr(pp, "_read_slot_depth", orig_read)

    assert ids == [home_pid]
    assert orig_read(home["id"]).get("4-3-3", {}).get("0") == [home_pid]
    assert orig_read(away["id"]).get("4-3-3", {}).get("0") == [away_pid]


def test_set_slot_order_ids_pins_library_across_switch(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    away = pp.create_library("Away", "4-3-3", activate=False)

    pp.set_active_library(home["id"])
    home_saved = pp.save_profile_rows(
        [_role_item("Ada", "1", "BPD", 14.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    home_pid = home_saved[0]["id"]
    pp.set_slot_order_ids("4-3-3", 0, [home_pid])

    pp.set_active_library(away["id"])
    away_saved = pp.save_profile_rows(
        [_role_item("Zed", "9", "BPD", 15.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    away_pid = away_saved[0]["id"]
    pp.set_slot_order_ids("4-3-3", 0, [away_pid])

    pp.set_active_library(home["id"])
    orig_read = pp._read_slot_depth

    def switch_after_read(library_id=None):
        data = orig_read(library_id)
        pp.set_active_library(away["id"])
        return data

    monkeypatch.setattr(pp, "_read_slot_depth", switch_after_read)
    pp.set_slot_order_ids("4-3-3", 0, [home_pid])
    monkeypatch.setattr(pp, "_read_slot_depth", orig_read)

    assert orig_read(home["id"]).get("4-3-3", {}).get("0") == [home_pid]
    assert orig_read(away["id"]).get("4-3-3", {}).get("0") == [away_pid]


def _role_item_with_stats(name: str, uid: str, role: str, score: float):
    item = _role_item(name, uid, role, score)
    item["player"] = {"name": name, "unique_id": uid, "club": "City"}
    item["stats_player"] = {
        "name": name,
        "unique_id": uid,
        "best_pos": "D (C)",
        "position": "D (C)",
        "minutes": 900,
        "pos_group": "def",
        "stats": {"tackles": 2.0},
    }
    return item


def test_replace_from_file_keeps_other_library_after_switch(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    away = pp.create_library("Away", "4-3-3", activate=False)

    pp.set_active_library(home["id"])
    home_saved = pp.save_profile_rows(
        [_role_item_with_stats("Ada", "1", "BPD", 14.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    pp.set_slot_order_ids("4-3-3", 0, [home_saved[0]["id"]])

    pp.set_active_library(away["id"])
    away_saved = pp.save_profile_rows(
        [_role_item_with_stats("Ada", "1", "BPD", 11.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    pp.set_slot_order_ids("4-3-3", 0, [away_saved[0]["id"]])
    pp.set_active_library(home["id"])

    monkeypatch.setattr(
        pp.lib, "get_file", lambda fid: {"id": fid, "pages": ["stats"], "name": "file.csv"}
    )
    monkeypatch.setattr(pp.lib, "file_eligible_for", lambda fid, page: True)
    monkeypatch.setattr(pp.lib, "display_label", lambda entry: "file.csv")
    monkeypatch.setattr(pp.lib, "list_limited_tracking_divisions", lambda file_id=None: [])

    def switch_during_score(file_id, *, role_ids, combos, settings):
        pp.set_active_library(away["id"])
        players = [{"name": "Ada", "unique_id": "1", "club": "City"}]
        scored = [
            {
                "Name": "Ada",
                "Unique ID": "1",
                "Club": "City",
                "BPD": 18.5,
                "Score": 18.5,
                "overall": 90,
            }
        ]
        return players, scored

    monkeypatch.setattr(pp, "_load_role_score_bundle", switch_during_score)
    monkeypatch.setattr(
        pp,
        "load_stats_players_for_file",
        lambda file_id, compute_if_missing=True: [
            {
                "name": "Ada",
                "unique_id": "1",
                "club": "City",
                "best_pos": "D (C)",
                "position": "D (C)",
                "minutes": 900,
                "pos_group": "def",
                "stats": {"tackles": 3.0},
            }
        ],
    )

    result = pp.replace_profiles_from_saved_file("file-1", settings={})
    assert result["updated"] == 1
    home_scores = [
        (entry.get("row") or {}).get("Score") for entry in pp._read_index(home["id"])
    ]
    away_scores = [
        (entry.get("row") or {}).get("Score") for entry in pp._read_index(away["id"])
    ]
    assert home_scores == [18.5]
    assert away_scores == [11.0]


def test_remove_and_restore_keep_library_after_switch(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    away = pp.create_library("Away", "4-3-3", activate=False)

    pp.set_active_library(home["id"])
    home_saved = pp.save_profile_rows(
        [_role_item_with_stats("Ada", "1", "BPD", 14.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    home_pid = home_saved[0]["id"]
    pp.set_slot_order_ids("4-3-3", 0, [home_pid])

    pp.set_active_library(away["id"])
    away_saved = pp.save_profile_rows(
        [_role_item_with_stats("Ada", "1", "BPD", 11.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    away_pid = away_saved[0]["id"]
    pp.set_slot_order_ids("4-3-3", 0, [away_pid])
    pp.set_active_library(home["id"])

    orig_set = pp.set_slot_order_ids

    def switch_after_slot_write(*args, **kwargs):
        orig_set(*args, **kwargs)
        pp.set_active_library(away["id"])

    monkeypatch.setattr(pp, "set_slot_order_ids", switch_after_slot_write)
    removed = pp.remove_from_slot_depth("4-3-3", 0, home_pid, "BPD")
    monkeypatch.setattr(pp, "set_slot_order_ids", orig_set)

    assert removed and removed["deleted_from_table"] is True
    assert pp._read_index(home["id"]) == []
    assert [entry.get("id") for entry in pp._read_index(away["id"])] == [away_pid]
    assert (pp._read_index(away["id"])[0].get("row") or {}).get("Score") == 11.0

    pp.set_active_library(home["id"])
    orig_restore = pp.restore_profiles_at_depth_bottom

    def switch_then_restore(entries, library_id=None):
        pp.set_active_library(away["id"])
        return orig_restore(entries, library_id=library_id)

    monkeypatch.setattr(pp, "restore_profiles_at_depth_bottom", switch_then_restore)
    restored = pp.restore_to_slot_depth(removed)
    monkeypatch.setattr(pp, "restore_profiles_at_depth_bottom", orig_restore)

    assert restored
    home_index = pp._read_index(home["id"])
    away_index = pp._read_index(away["id"])
    assert [entry.get("player_key") for entry in home_index] == ["Ada|1"]
    assert (home_index[0].get("row") or {}).get("Score") == 14.0
    assert [entry.get("id") for entry in away_index] == [away_pid]
    assert (away_index[0].get("row") or {}).get("Score") == 11.0
    home_slot = (pp._read_slot_depth(home["id"]).get("4-3-3") or {}).get("0")
    away_slot = (pp._read_slot_depth(away["id"]).get("4-3-3") or {}).get("0")
    assert home_index[0]["id"] in (home_slot or [])
    assert away_slot == [away_pid]


def test_delete_with_slot_cleanup_keeps_library_after_switch(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    away = pp.create_library("Away", "4-3-3", activate=False)

    pp.set_active_library(home["id"])
    home_saved = pp.save_profile_rows(
        [_role_item("Ada", "1", "BPD", 14.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    home_pid = home_saved[0]["id"]
    pp.set_slot_order_ids("4-3-3", 0, [home_pid])

    pp.set_active_library(away["id"])
    away_saved = pp.save_profile_rows(
        [_role_item("Zed", "9", "BPD", 15.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    away_pid = away_saved[0]["id"]
    pp.set_slot_order_ids("4-3-3", 0, [away_pid])
    pp.set_active_library(home["id"])

    orig_set = pp.set_slot_order_ids

    def switch_after_slot_write(*args, **kwargs):
        orig_set(*args, **kwargs)
        pp.set_active_library(away["id"])

    monkeypatch.setattr(pp, "set_slot_order_ids", switch_after_slot_write)
    payload = pp.delete_profile_with_slot_cleanup(
        home_pid,
        formation_id="4-3-3",
        formation_slots=[{"index": 0, "column": "BPD"}],
    )
    monkeypatch.setattr(pp, "set_slot_order_ids", orig_set)

    assert payload and payload["deleted_from_table"] is True
    assert pp._read_index(home["id"]) == []
    assert [entry.get("id") for entry in pp._read_index(away["id"])] == [away_pid]


def test_match_file_player_by_uid_then_name_club():
    by_uid = {"1844": {"name": "Ada", "club": "CFR"}}
    by_name = {
        "ada": [
            {"name": "Ada", "club": "Rapid"},
            {"name": "Ada", "club": "CFR"},
        ]
    }
    club_of = lambda item: item["club"]
    hit = pp._match_file_player(
        {"row": {"Unique ID": "1844", "Name": "Ada", "Club": "CFR"}},
        by_uid=by_uid,
        by_name=by_name,
        club_of=club_of,
    )
    assert hit["club"] == "CFR"
    name_hit = pp._match_file_player(
        {"player_key": "Ada|CFR", "row": {"Name": "Ada", "Club": "CFR"}},
        by_uid={},
        by_name=by_name,
        club_of=club_of,
    )
    assert name_hit["club"] == "CFR"


def test_drag_reorder_keeps_library_after_switch(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    away = pp.create_library("Away", "4-3-3", activate=False)

    pp.set_active_library(home["id"])
    home_saved = pp.save_profile_rows(
        [
            _role_item("Ada", "1", "BPD", 14.0),
            _role_item("Bea", "2", "BPD", 13.0),
        ],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    home_ids = [entry["id"] for entry in home_saved]
    pp.set_slot_order_ids("4-3-3", 0, home_ids)

    pp.set_active_library(away["id"])
    away_saved = pp.save_profile_rows(
        [
            _role_item("Zed", "9", "BPD", 15.0),
            _role_item("Yan", "8", "BPD", 12.0),
        ],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    away_ids = [entry["id"] for entry in away_saved]
    pp.set_slot_order_ids("4-3-3", 0, away_ids)
    pp.set_active_library(home["id"])

    previous = pp.get_slot_order_ids(
        "4-3-3", 0, "BPD", seed=True, library_id=home["id"]
    )
    pp.set_active_library(away["id"])
    pp.set_slot_order_ids(
        "4-3-3", 0, list(reversed(previous)), library_id=home["id"]
    )

    assert pp.get_slot_order_ids(
        "4-3-3", 0, "BPD", seed=False, library_id=home["id"]
    ) == list(reversed(home_ids))
    assert pp.get_slot_order_ids(
        "4-3-3", 0, "BPD", seed=False, library_id=away["id"]
    ) == away_ids


def test_undo_save_and_restore_keep_library_after_switch(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    away = pp.create_library("Away", "4-3-3", activate=False)

    pp.set_active_library(home["id"])
    home_saved = pp.save_profile_rows(
        [_role_item("Ada", "1", "BPD", 14.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    home_pid = home_saved[0]["id"]
    pp.set_slot_order_ids("4-3-3", 0, [home_pid])
    pp.write_depth_undo(
        [{"undo_id": "home-keep", "entries": [{"id": home_pid}]}],
        library_id=home["id"],
    )

    pp.set_active_library(away["id"])
    away_saved = pp.save_profile_rows(
        [_role_item("Zed", "9", "BPD", 15.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    away_pid = away_saved[0]["id"]
    pp.set_slot_order_ids("4-3-3", 0, [away_pid])
    pp.write_depth_undo(
        [{"undo_id": "away-keep", "entries": [{"id": away_pid}]}],
        library_id=away["id"],
    )
    pp.set_active_library(home["id"])

    removed = pp.remove_from_slot_depth(
        "4-3-3", 0, home_pid, "BPD", library_id=home["id"]
    )
    assert removed and removed["deleted_from_table"] is True
    pp.set_active_library(away["id"])
    pp.write_depth_undo([removed], library_id=home["id"])

    assert [item.get("undo_id") for item in pp.read_depth_undo(away["id"])] == [
        "away-keep"
    ]
    home_undo = pp.read_depth_undo(home["id"])
    assert home_undo and home_undo[0].get("deleted_from_table") is True

    restored = pp.restore_to_slot_depth(removed, library_id=home["id"])
    assert [entry.get("player_key") for entry in restored] == ["Ada|1"]
    assert [entry.get("player_key") for entry in pp._read_index(home["id"])] == [
        "Ada|1"
    ]
    assert [entry.get("player_key") for entry in pp._read_index(away["id"])] == [
        "Zed|9"
    ]
    assert pp.get_slot_order_ids(
        "4-3-3", 0, "BPD", seed=False, library_id=away["id"]
    ) == [away_pid]


def test_replace_from_file_honors_library_id_after_switch(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    away = pp.create_library("Away", "4-3-3", activate=False)

    pp.set_active_library(home["id"])
    home_saved = pp.save_profile_rows(
        [_role_item_with_stats("Ada", "1", "BPD", 14.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    pp.set_slot_order_ids("4-3-3", 0, [home_saved[0]["id"]])

    pp.set_active_library(away["id"])
    away_saved = pp.save_profile_rows(
        [_role_item_with_stats("Ada", "1", "BPD", 11.0)],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    pp.set_slot_order_ids("4-3-3", 0, [away_saved[0]["id"]])

    monkeypatch.setattr(
        pp.lib, "get_file", lambda fid: {"id": fid, "pages": ["stats"], "name": "file.csv"}
    )
    monkeypatch.setattr(pp.lib, "file_eligible_for", lambda fid, page: True)
    monkeypatch.setattr(pp.lib, "display_label", lambda entry: "file.csv")
    monkeypatch.setattr(pp.lib, "list_limited_tracking_divisions", lambda file_id=None: [])
    monkeypatch.setattr(
        pp,
        "_load_role_score_bundle",
        lambda file_id, *, role_ids, combos, settings: (
            [{"name": "Ada", "unique_id": "1", "club": "City"}],
            [
                {
                    "Name": "Ada",
                    "Unique ID": "1",
                    "Club": "City",
                    "BPD": 18.5,
                    "Score": 18.5,
                    "overall": 90,
                }
            ],
        ),
    )
    monkeypatch.setattr(
        pp,
        "load_stats_players_for_file",
        lambda file_id, compute_if_missing=True: [
            {
                "name": "Ada",
                "unique_id": "1",
                "club": "City",
                "best_pos": "D (C)",
                "position": "D (C)",
                "minutes": 900,
                "pos_group": "def",
                "stats": {"tackles": 3.0},
            }
        ],
    )

    # Dropdown still says Home, but a library switch already landed on Away.
    result = pp.replace_profiles_from_saved_file(
        "file-1", settings={}, library_id=home["id"]
    )
    assert result["updated"] == 1
    home_scores = [
        (entry.get("row") or {}).get("Score") for entry in pp._read_index(home["id"])
    ]
    away_scores = [
        (entry.get("row") or {}).get("Score") for entry in pp._read_index(away["id"])
    ]
    assert home_scores == [18.5]
    assert away_scores == [11.0]


def test_auto_rank_honors_library_id_after_switch(tmp_path, monkeypatch):
    _isolate_profiles(monkeypatch, tmp_path)
    home = pp.create_library("Home", "4-3-3")
    away = pp.create_library("Away", "4-3-3", activate=False)

    pp.set_active_library(home["id"])
    home_saved = pp.save_profile_rows(
        [
            _role_item("Ada", "1", "BPD", 14.0),
            _role_item("Bea", "2", "BPD", 13.0),
        ],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    home_ids = [entry["id"] for entry in home_saved]
    pp.set_slot_order_ids("4-3-3", 0, list(reversed(home_ids)))

    pp.set_active_library(away["id"])
    away_saved = pp.save_profile_rows(
        [
            _role_item("Zed", "9", "BPD", 15.0),
            _role_item("Yan", "8", "BPD", 12.0),
        ],
        saved_from="role_scores",
        stage_exports=False,
        reinstate_slots=False,
    )
    away_ids = [entry["id"] for entry in away_saved]
    away_custom = list(reversed(away_ids))
    pp.set_slot_order_ids("4-3-3", 0, away_custom)

    ranked = pp.auto_rank_slot_by_score(
        "4-3-3", 0, "BPD", library_id=home["id"]
    )
    assert ranked == 2
    assert pp.get_slot_order_ids(
        "4-3-3", 0, "BPD", seed=False, library_id=home["id"]
    ) == home_ids
    assert pp.get_slot_order_ids(
        "4-3-3", 0, "BPD", seed=False, library_id=away["id"]
    ) == away_custom


def test_cohorts_for_profile_save_includes_scouting_snapshots(monkeypatch):
    squad_stats = [
        {
            "name": "Ada",
            "unique_id": "1",
            "club": "City",
            "minutes": 1800,
            "pos_group": "mid",
            "stats": {"goals": 0.2},
        }
    ]
    scout_stats = [
        {
            "name": "Ben",
            "unique_id": "2",
            "club": "Town",
            "minutes": 1600,
            "pos_group": "fwd",
            "stats": {"goals": 0.5},
        }
    ]
    monkeypatch.setattr(
        pp,
        "load_stats_players_for_file",
        lambda file_id, compute_if_missing=True: {
            "squad-a": squad_stats,
            "scout-b": scout_stats,
        }.get(file_id, []),
    )
    role_players, stats_players = pp.cohorts_for_profile_save(
        [{"name": "Ada", "unique_id": "1", "club": "City"}],
        [{"name": "Ben", "unique_id": "2", "club": "Town"}],
        squad_file_id="squad-a",
        scout_file_id="scout-b",
    )
    by_uid = {str(p.get("unique_id")): p for p in stats_players}
    assert set(by_uid) == {"1", "2"}
    assert by_uid["1"]["_source_file_id"] == "squad-a"
    assert by_uid["2"]["_source_file_id"] == "scout-b"
    assert {str(p.get("unique_id")) for p in role_players} == {"1", "2"}


def test_expand_scouting_profile_keeps_source_file_and_stats():
    from scoring.export_sources import merge_squad_and_scouting
    from scoring.stats_scorer import player_key as stats_player_key

    payload = {
        "roles": ["AF"],
        "rows": [
            {
                "Name": "Ada",
                "Unique ID": "1",
                "Club": "City",
                "AF": 80,
                "AF eligible": "natural",
            },
            {
                "Name": "Ben",
                "Unique ID": "2",
                "Club": "Town",
                "AF": 75,
                "AF eligible": "natural",
            },
        ],
    }
    role_players = merge_squad_and_scouting(
        [{"name": "Ada", "unique_id": "1", "club": "City", "best_pos": "MC"}],
        [{"name": "Ben", "unique_id": "2", "club": "Town", "best_pos": "ST"}],
        squad_file_id="squad-a",
        scouting_file_id="scout-b",
    )
    stats_players = merge_squad_and_scouting(
        [
            {
                "name": "Ada",
                "unique_id": "1",
                "club": "City",
                "minutes": 1800,
                "pos_group": "mid",
                "stats": {"goals": 0.2},
            }
        ],
        [
            {
                "name": "Ben",
                "unique_id": "2",
                "club": "Town",
                "minutes": 1600,
                "pos_group": "fwd",
                "stats": {"goals": 0.5},
            }
        ],
        key_fn=stats_player_key,
        squad_file_id="squad-a",
        scouting_file_id="scout-b",
    )
    items = pp.expand_role_profile_rows(
        ["Ben|2"],
        payload,
        focus_roles=["AF"],
        hybrids_only=False,
        eligible_only=False,
        role_players=role_players,
        stats_players=stats_players,
        file_id="squad-a",
    )
    assert len(items) == 1
    saved = items[0]
    assert saved["file_id"] == "scout-b"
    assert saved["player"]["name"] == "Ben"
    assert saved["stats_player"]["unique_id"] == "2"
    assert saved["stats_player"]["minutes"] == 1600
    assert saved["row"]["Minutes"] == 1600
    assert saved["row"]["Score"] == 75.0

    squad_items = pp.expand_role_profile_rows(
        ["Ada|1"],
        payload,
        focus_roles=["AF"],
        hybrids_only=False,
        eligible_only=False,
        role_players=role_players,
        stats_players=stats_players,
        file_id="squad-a",
    )
    assert squad_items[0]["file_id"] == "squad-a"
    assert squad_items[0]["stats_player"]["unique_id"] == "1"
