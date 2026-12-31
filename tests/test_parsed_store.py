"""Packed session stores must keep upload identity after unpack."""
from __future__ import annotations

import dash

from components.scouting_shell import pack_parsed, unpack_parsed
import services.export_library as lib


dash.Dash(__name__, use_pages=True, pages_folder="")
import pages.stats_page as stats_page  # noqa: E402


def _packed_store(file_id: str, players: list[dict], filename: str) -> dict:
    store = pack_parsed(players, filename)
    store["file_id"] = file_id
    store["from_cache"] = True
    return store


def test_unpack_parsed_keeps_outer_file_id():
    players = [{"name": "Dana", "division": "Ligat Ha'Al"}]
    store = _packed_store("save-haal", players, "save.csv")
    unpacked = unpack_parsed(store)
    assert unpacked is not None
    assert unpacked["file_id"] == "save-haal"
    assert unpacked["from_cache"] is True
    assert unpacked["players"][0]["name"] == "Dana"
    assert "payload" not in unpacked


def test_packed_save_export_uses_file_limited_list_not_library_union(monkeypatch):
    entries = {
        "save-haal": {
            "id": "save-haal",
            "export_source": "fmsave",
            "original_name": "fmsave_all_haal.csv",
            "limited_tracking_divisions": [],
        },
        "mb-haal": {
            "id": "mb-haal",
            "original_name": "haal_moneyball.csv",
            "limited_tracking_divisions": ["Ligat Ha'Al"],
        },
    }
    monkeypatch.setattr(lib, "get_file", lambda fid: entries.get(fid))
    monkeypatch.setattr(lib, "list_files", lambda: list(entries.values()))

    save_players = [
        {
            "name": "Dana",
            "unique_id": "1",
            "division": "Ligat Ha'Al",
            "limited_division_tracking": False,
        }
    ]
    mb_players = [
        {
            "name": "Ada",
            "unique_id": "2",
            "division": "Ligat Ha'Al",
            "limited_division_tracking": True,
        }
    ]
    save_store = _packed_store("save-haal", save_players, "save.csv")
    mb_store = _packed_store("mb-haal", mb_players, "mb.csv")

    assert stats_page._parsed_file_id(save_store) == "save-haal"
    assert stats_page._limited_divisions_for_parsed(save_store, save_players) == []
    merged, limited = stats_page._merge_export_players(save_store, None)
    assert limited == []
    assert merged[0]["_source_file_id"] == "save-haal"

    settings = {}
    limited_map = stats_page._sync_detail_level_map(
        None,
        file_id=stats_page._parsed_file_id(mb_store),
        settings=settings,
        players=mb_players,
        limited_divisions=["Ligat Ha'Al"],
    )
    assert limited_map["assignments"]["Ligat Ha'Al"] == "inactive"

    switched = stats_page._sync_detail_level_map(
        limited_map,
        file_id=stats_page._parsed_file_id(save_store),
        settings=settings,
        players=save_players,
        limited_divisions=[],
    )
    assert switched["file_id"] == "save-haal"
    assert switched["assignments"]["Ligat Ha'Al"] == "no_detail"
