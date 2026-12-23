"""Uploads index.json must survive concurrent save + cache-status writes."""
from __future__ import annotations

import threading

import services.export_library as lib
import services.upload_cache as upload_cache


CSV = "Name,Club,Age\nAda,City,22\n"


def _patch_uploads(monkeypatch, tmp_path):
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    monkeypatch.setattr(lib, "UPLOADS_DIR", uploads)
    monkeypatch.setattr(lib, "UPLOADS_INDEX_PATH", uploads / "index.json")
    (uploads / "index.json").write_text("[]\n", encoding="utf-8")
    return uploads


def test_concurrent_save_and_cache_patch_keep_both_files(tmp_path, monkeypatch):
    _patch_uploads(monkeypatch, tmp_path)
    first = lib.save_upload("first.csv", CSV, precompute=False)
    errors: list[BaseException] = []

    def saver() -> None:
        try:
            lib.save_upload("second.csv", CSV, precompute=False)
        except BaseException as exc:  # noqa: BLE001 — collect for the main thread
            errors.append(exc)

    def patcher() -> None:
        try:
            upload_cache._patch_index_cache(
                first["id"],
                {"status": "ready", "role_scores": True, "stats": True},
            )
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    for _ in range(40):
        # Reset to a single library row so each trial starts from the same race window.
        index = [e for e in lib._read_index() if e.get("id") == first["id"]]
        lib._write_index(index)
        for path in lib.UPLOADS_DIR.glob("*_second.csv"):
            path.unlink()

        threads = [
            threading.Thread(target=saver),
            threading.Thread(target=patcher),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert not errors
        ids = {entry.get("id") for entry in lib._read_index()}
        assert first["id"] in ids
        assert len(ids) == 2
        patched = next(e for e in lib._read_index() if e.get("id") == first["id"])
        assert (patched.get("cache") or {}).get("status") == "ready"


def test_index_write_is_atomic_replace(tmp_path, monkeypatch):
    uploads = _patch_uploads(monkeypatch, tmp_path)
    lib.save_upload("solo.csv", CSV, precompute=False)
    assert (uploads / "index.json").is_file()
    assert not (uploads / "index.json.tmp").exists()
    loaded = lib._read_index()
    assert len(loaded) == 1
    assert loaded[0]["original_name"] == "solo.csv"
