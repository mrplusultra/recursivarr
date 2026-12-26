from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from app.config import InstanceConfig, load_config
from app.sync import sync_instance


class MockArrServer:
    def __init__(self, arr_type: str = "radarr") -> None:
        self.arr_type = arr_type
        self.root_folders: list[dict[str, Any]] = []
        self.next_rf_id = 1
        self.tags: list[dict[str, Any]] = []
        self.next_tag_id = 1
        self.movies: list[dict[str, Any]] = []
        self.series: list[dict[str, Any]] = []
        self.lookup_map: dict[str, list[dict[str, Any]]] = {}
        self.requests_log: list[tuple[str, str]] = []

        parent = self

        class Handler(BaseHTTPRequestHandler):
            def _send(self, code: int, payload: Any = None) -> None:
                body = b"" if payload is None else json.dumps(payload).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if body:
                    self.wfile.write(body)

            def do_GET(self) -> None:  # noqa: N802
                parsed = urlparse(self.path)
                parent.requests_log.append(("GET", parsed.path))
                if parsed.path == "/api/v3/system/status":
                    self._send(200, {"appName": parent.arr_type.title(), "version": "5.0.0"})
                elif parsed.path == "/api/v3/rootfolder":
                    self._send(200, parent.root_folders)
                elif parsed.path == "/api/v3/qualityprofile":
                    self._send(200, [{"id": 1, "name": "Any"}, {"id": 4, "name": "HD-1080p"}])
                elif parsed.path == "/api/v3/tag":
                    self._send(200, parent.tags)
                elif parsed.path == "/api/v3/movie":
                    self._send(200, parent.movies)
                elif parsed.path == "/api/v3/series":
                    self._send(200, parent.series)
                elif parsed.path in ("/api/v3/movie/lookup", "/api/v3/series/lookup"):
                    term = parse_qs(parsed.query).get("term", [""])[0]
                    self._send(200, parent.lookup_map.get(term, []))
                else:
                    self._send(404, {"error": "not found"})

            def do_POST(self) -> None:  # noqa: N802
                parsed = urlparse(self.path)
                parent.requests_log.append(("POST", parsed.path))
                length = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
                if parsed.path == "/api/v3/rootfolder":
                    rf = {"id": parent.next_rf_id, "path": data["path"]}
                    parent.next_rf_id += 1
                    parent.root_folders.append(rf)
                    self._send(201, rf)
                elif parsed.path == "/api/v3/tag":
                    tag = {"id": parent.next_tag_id, "label": data["label"]}
                    parent.next_tag_id += 1
                    parent.tags.append(tag)
                    self._send(201, tag)
                elif parsed.path == "/api/v3/movie":
                    parent.movies.append(data)
                    self._send(201, data)
                elif parsed.path == "/api/v3/series":
                    parent.series.append(data)
                    self._send(201, data)
                else:
                    self._send(404, {"error": "not found"})

            def do_DELETE(self) -> None:  # noqa: N802
                parsed = urlparse(self.path)
                parent.requests_log.append(("DELETE", parsed.path))
                if parsed.path.startswith("/api/v3/rootfolder/"):
                    rf_id = int(parsed.path.rsplit("/", 1)[-1])
                    parent.root_folders = [rf for rf in parent.root_folders if rf["id"] != rf_id]
                    self._send(204)
                elif parsed.path.startswith("/api/v3/movie/"):
                    m_id = int(parsed.path.rsplit("/", 1)[-1])
                    parent.movies = [m for m in parent.movies if m.get("id") != m_id]
                    self._send(200, {})
                elif parsed.path.startswith("/api/v3/series/"):
                    s_id = int(parsed.path.rsplit("/", 1)[-1])
                    parent.series = [s for s in parent.series if s.get("id") != s_id]
                    self._send(200, {})
                else:
                    self._send(404, {"error": "not found"})

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def _touch(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")


def test_radarr_direct_import_deep_without_extra_root_folders(tmp_path: Path) -> None:
    movies = tmp_path / "movies"
    # 5 levels deep + tag lookup + release-named folder + duplicate already in Radarr
    _touch(movies / "Franchises" / "MCU" / "Phase 1" / "Iron Man {tmdb-1726}" / "Iron.Man.mkv")
    _touch(movies / "Genre" / "SciFi" / "2020s" / "Dune.2021.2160p.BluRay.x265" / "Dune.mkv")
    _touch(movies / "AlreadyAdded" / "Inception (2010)" / "Inception.mkv")

    mock = MockArrServer("radarr")
    try:
        # Single top-level root folder already exists
        mock.root_folders.append({"id": 1, "path": "/movies"})
        mock.movies.append({"title": "Inception", "tmdbId": 27205, "path": "/movies/Elsewhere/Inception (2010)"})
        mock.lookup_map["tmdb:1726"] = [{"title": "Iron Man", "year": 2008, "tmdbId": 1726}]
        mock.lookup_map["Dune 2021"] = [
            {"title": "Dune", "year": 1984, "tmdbId": 841},
            {"title": "Dune", "year": 2021, "tmdbId": 438631},
        ]
        mock.lookup_map["Inception (2010)"] = [{"title": "Inception", "year": 2010, "tmdbId": 27205}]

        inst = InstanceConfig(
            name="radarr",
            type="radarr",
            url=mock.url,
            api_key="test-key",
            scan_path=str(movies),
            arr_path="/movies",
            quality_profile="HD-1080p",
        )
        assert inst.mode == "direct_import"

        # Dry run makes zero POST/DELETE requests
        dry = sync_instance(inst, dry_run=True)
        assert len(dry.imported_media) == 2
        assert len(dry.already_in_arr) == 1
        assert not any(m in ("POST", "DELETE") for m, _ in mock.requests_log)

        # Real run imports deep paths directly while keeping ONLY the single /movies root folder
        summary = sync_instance(inst, dry_run=False)
        assert summary.errors == []
        assert [rf["path"] for rf in mock.root_folders] == ["/movies"]
        assert len(summary.imported_media) == 2
        assert len(summary.already_in_arr) == 1

        by_title = {m["title"]: m for m in mock.movies}
        assert by_title["Iron Man"]["path"] == "/movies/Franchises/MCU/Phase 1/Iron Man {tmdb-1726}"
        assert by_title["Iron Man"]["rootFolderPath"] == "/movies"
        assert by_title["Dune"]["tmdbId"] == 438631
        assert by_title["Dune"]["path"] == "/movies/Genre/SciFi/2020s/Dune.2021.2160p.BluRay.x265"
        assert by_title["Dune"]["rootFolderPath"] == "/movies"
        assert by_title["Dune"]["qualityProfileId"] == 4
    finally:
        mock.close()


def test_sonarr_direct_import_deep_without_extra_root_folders(tmp_path: Path) -> None:
    tv = tmp_path / "tv"
    _touch(tv / "World" / "Japan" / "Anime" / "2010s" / "Attack on Titan" / "Season 01" / "S01E01.mkv")
    _touch(tv / "World" / "Japan" / "Anime" / "2010s" / "Attack on Titan" / "Specials" / "S00E01.mkv")
    _touch(tv / "Drama" / "HBO" / "Chernobyl" / "Chernobyl.S01E01.mkv")

    mock = MockArrServer("sonarr")
    try:
        mock.root_folders.append({"id": 1, "path": "/tv"})
        mock.lookup_map["Attack on Titan"] = [{"title": "Attack on Titan", "year": 2013, "tvdbId": 267440}]
        mock.lookup_map["Chernobyl"] = [{"title": "Chernobyl", "year": 2019, "tvdbId": 360893}]

        inst = InstanceConfig(
            name="sonarr",
            type="sonarr",
            url=mock.url,
            api_key="test-key",
            scan_path=str(tv),
            arr_path="/tv",
            quality_profile="HD-1080p",
        )
        summary = sync_instance(inst, dry_run=False)
        assert summary.errors == []
        # Still only 1 root folder!
        assert [rf["path"] for rf in mock.root_folders] == ["/tv"]
        assert len(mock.series) == 2

        by_title = {s["title"]: s for s in mock.series}
        assert by_title["Attack on Titan"]["path"] == "/tv/World/Japan/Anime/2010s/Attack on Titan"
        assert by_title["Attack on Titan"]["rootFolderPath"] == "/tv"
        assert by_title["Chernobyl"]["path"] == "/tv/Drama/HBO/Chernobyl"
        assert by_title["Chernobyl"]["rootFolderPath"] == "/tv"
    finally:
        mock.close()


def test_register_roots_mode_with_prune(tmp_path: Path) -> None:
    movies = tmp_path / "movies"
    _touch(movies / "Marvel" / "Iron Man (2008)" / "Iron Man (2008).mkv")

    mock = MockArrServer("radarr")
    try:
        mock.root_folders.append({"id": 99, "path": "/movies/OldEmptyCollection"})
        mock.root_folders.append({"id": 100, "path": "/other-library"})

        inst = InstanceConfig(
            name="radarr",
            type="radarr",
            url=mock.url,
            api_key="test-key",
            scan_path=str(movies),
            arr_path="/movies",
            mode="register_roots",
            prune_empty_roots=True,
        )
        summary = sync_instance(inst, dry_run=False)
        assert summary.errors == []
        assert sorted(rf["path"] for rf in mock.root_folders) == [
            "/movies/Marvel",
            "/other-library",
        ]
    finally:
        mock.close()


def test_load_config_from_yaml(tmp_path: Path) -> None:
    cfg_file = tmp_path / "config.yml"
    cfg_file.write_text(
        """
global:
  scan_interval_minutes: 30
  dry_run: true
instances:
  - name: sonarr-anime
    type: sonarr
    url: http://sonarr:8989
    api_key: abc123
    scan_path: /anime
    arr_path: /data/anime
    mode: direct_import
""",
        encoding="utf-8",
    )
    cfg = load_config(str(cfg_file))
    assert cfg.scan_interval_minutes == 30
    assert cfg.dry_run is True
    assert len(cfg.instances) == 1
    assert cfg.instances[0].name == "sonarr-anime"
    assert cfg.instances[0].arr_path == "/data/anime"
    assert cfg.instances[0].mode == "direct_import"


def test_multi_path_scan_and_simulator(tmp_path: Path) -> None:
    from app.main import simulate_paths

    m1 = tmp_path / "movies"
    m2 = tmp_path / "movies-4k"
    _touch(m1 / "Action" / "Die Hard (1988)" / "Die Hard.mkv")
    _touch(m2 / "SciFi" / "2020s" / "Dune (2021)" / "Dune.mkv")

    mock = MockArrServer("radarr")
    try:
        mock.root_folders.append({"id": 1, "path": "/movies"})
        mock.root_folders.append({"id": 2, "path": "/movies-4k"})
        mock.lookup_map["Die Hard (1988)"] = [{"title": "Die Hard", "year": 1988, "tmdbId": 562}]
        mock.lookup_map["Dune (2021)"] = [{"title": "Dune", "year": 2021, "tmdbId": 438631}]

        inst = InstanceConfig(
            name="radarr",
            type="radarr",
            url=mock.url,
            api_key="test-key",
            scan_path=f"{m1},{m2}",
            arr_path="/movies,/movies-4k",
        )
        assert len(inst.paths) == 2
        summary = sync_instance(inst, dry_run=False)
        assert summary.errors == []
        assert len(mock.movies) == 2
        assert sorted(rf["path"] for rf in mock.root_folders) == ["/movies", "/movies-4k"]
    finally:
        mock.close()

    sim = simulate_paths(
        [
            "/tv/World/Japan/Anime/Attack on Titan/Season 01/S01E01.mkv",
            "/tv/World/Japan/Anime/Attack on Titan/Specials/S00E01.mkv",
            "/tv/Drama/Chernobyl/Chernobyl.S01E01.mkv",
        ],
        base_path="/tv",
        arr_type="sonarr",
    )
    assert [d["path"] for d in sim["discovered"]] == [
        "/tv/Drama/Chernobyl",
        "/tv/World/Japan/Anime/Attack on Titan",
    ]


def test_folder_tags_tag_files_selective_import_and_fix_match(tmp_path: Path) -> None:
    from app.sync import import_single_item

    movies = tmp_path / "movies"
    _touch(movies / "animation" / "anime" / "Akira (1988)" / "Akira.mkv")
    _touch(movies / "live action" / "sci-fi" / "Dune (2021)" / "Dune.mkv")
    _touch(movies / "live action" / "action" / "WeirdFolderName" / "movie.mkv")
    (movies / "animation" / "anime" / ".recursivarr-tags").write_text(
        "# custom tag file\njapanese, classic-anime\n", encoding="utf-8"
    )

    mock = MockArrServer("radarr")
    try:
        mock.root_folders.append({"id": 1, "path": "/movies"})
        mock.lookup_map["Akira (1988)"] = [{"title": "Akira", "year": 1988, "tmdbId": 149}]
        mock.lookup_map["Dune (2021)"] = [{"title": "Dune", "year": 2021, "tmdbId": 438631}]
        mock.lookup_map["tmdb:562"] = [{"title": "Die Hard", "year": 1988, "tmdbId": 562}]

        inst = InstanceConfig(
            name="radarr",
            type="radarr",
            url=mock.url,
            api_key="test-key",
            scan_path=str(movies),
            arr_path="/movies",
            auto_tag_from_folders=True,
            tag_file_name=".recursivarr-tags",
            tags=("recursivarr",),
        )

        # Selective import: only import Akira, leave Dune unselected
        summary = sync_instance(
            inst,
            dry_run=False,
            selected_paths={"/movies/animation/anime/Akira (1988)"},
        )
        assert summary.errors == []
        assert len(mock.movies) == 1
        assert mock.movies[0]["title"] == "Akira"
        created_labels = {t["label"] for t in mock.tags}
        assert {"recursivarr", "animation", "anime", "japanese", "classic-anime"} <= created_labels
        assert len(mock.movies[0]["tags"]) == 5

        # Dune should remain would_import, WeirdFolderName should be skipped
        by_path = {it["arr_path"]: it for it in summary.items}
        assert by_path["/movies/live action/sci-fi/Dune (2021)"]["status"] == "would_import"
        assert "live-action" in by_path["/movies/live action/sci-fi/Dune (2021)"]["tags"]
        assert "sci-fi" in by_path["/movies/live action/sci-fi/Dune (2021)"]["tags"]
        assert by_path["/movies/live action/action/WeirdFolderName"]["status"] == "skipped"

        # Inline fix-match on the skipped folder
        fixed = import_single_item(
            instance=inst,
            arr_path="/movies/live action/action/WeirdFolderName",
            root_folder="/movies",
            external_id="562",
            tags=["live-action", "action"],
        )
        assert fixed["title"] == "Die Hard"
        assert len(mock.movies) == 2
    finally:
        mock.close()


def test_tv_short_id_tag_and_multi_movie_collection_warning(tmp_path: Path) -> None:
    # 1. Sonarr {tv-248947} shorthand maps to tvdb:248947
    tv = tmp_path / "tv"
    _touch(tv / "animation" / "anime" / "Fairy Tail 100 Years Quest (2025) {tv-248947}" / "Season 01" / "S01E01.mkv")

    mock_sonarr = MockArrServer("sonarr")
    try:
        mock_sonarr.root_folders.append({"id": 1, "path": "/tv"})
        mock_sonarr.lookup_map["tvdb:248947"] = [
            {"title": "Fairy Tail: 100 Years Quest", "year": 2024, "tvdbId": 248947}
        ]
        inst_s = InstanceConfig(
            name="sonarr",
            type="sonarr",
            url=mock_sonarr.url,
            api_key="test-key",
            scan_path=str(tv),
            arr_path="/tv",
        )
        res_s = sync_instance(inst_s, dry_run=False)
        assert res_s.errors == []
        assert len(mock_sonarr.series) == 1
        assert mock_sonarr.series[0]["tvdbId"] == 248947
    finally:
        mock_sonarr.close()

    # 2. Radarr collection folder with 2 loose movies inside gets skipped with a clear reason,
    #    while a collection folder with per-movie subfolders imports every movie cleanly.
    movies = tmp_path / "movies"
    _touch(movies / "live action" / "sci-fi" / "Back to the Future Collection" / "Back to the Future (1985)" / "bttf1.mkv")
    _touch(movies / "live action" / "sci-fi" / "Back to the Future Collection" / "Back to the Future Part II (1989)" / "bttf2.mkv")
    _touch(movies / "live action" / "sci-fi" / "Dune Collection" / "Dune (2021).mkv")
    _touch(movies / "live action" / "sci-fi" / "Dune Collection" / "Dune Part Two (2024).mkv")

    mock_radarr = MockArrServer("radarr")
    try:
        mock_radarr.root_folders.append({"id": 1, "path": "/movies"})
        mock_radarr.lookup_map["Back to the Future (1985)"] = [{"title": "Back to the Future", "year": 1985, "tmdbId": 105}]
        mock_radarr.lookup_map["Back to the Future Part II (1989)"] = [{"title": "Back to the Future Part II", "year": 1989, "tmdbId": 165}]

        inst_r = InstanceConfig(
            name="radarr",
            type="radarr",
            url=mock_radarr.url,
            api_key="test-key",
            scan_path=str(movies),
            arr_path="/movies",
        )
        res_r = sync_instance(inst_r, dry_run=False)
        assert len(mock_radarr.movies) == 2
        by_path = {it["arr_path"]: it for it in res_r.items}
        dune_col = by_path["/movies/live action/sci-fi/Dune Collection"]
        assert dune_col["status"] == "skipped"
        assert "separate movie files" in dune_col["reason"]
    finally:
        mock_radarr.close()


def test_plex_style_libraries_and_quality_size_detection(tmp_path: Path) -> None:
    from app.config import PathMapping

    movies = tmp_path / "movies"
    anime_file = movies / "animation" / "anime" / "Akira (1988)" / "Akira.1988.2160p.UHD.BluRay.Remux.DV.mkv"
    scifi_file = movies / "live action" / "sci-fi" / "Dune (2021)" / "Dune.2021.1080p.WEB-DL.mkv"
    anime_file.parent.mkdir(parents=True, exist_ok=True)
    scifi_file.parent.mkdir(parents=True, exist_ok=True)
    anime_file.write_bytes(b"0" * (2 * 1024 * 1024))  # 2 MB
    scifi_file.write_bytes(b"0" * (1024 * 1024))      # 1 MB

    mock = MockArrServer("radarr")
    try:
        mock.root_folders.append({"id": 1, "path": "/movies"})
        mock.lookup_map["Akira (1988)"] = [{"title": "Akira", "year": 1988, "tmdbId": 149}]
        mock.lookup_map["Dune (2021)"] = [{"title": "Dune", "year": 2021, "tmdbId": 438631}]

        inst = InstanceConfig(
            name="radarr",
            type="radarr",
            url=mock.url,
            api_key="test-key",
            paths=[
                PathMapping(
                    scan_path=str(movies / "animation" / "anime"),
                    arr_path="/movies/animation/anime",
                    library="Anime",
                    root_folder="/movies",
                    quality_profile="HD-1080p",
                    tags=("anime",),
                ),
                PathMapping(
                    scan_path=str(movies / "live action"),
                    arr_path="/movies/live action",
                    library="Live Action",
                    root_folder="/movies",
                ),
            ],
        )

        # Scan only the Anime library
        anime_only = sync_instance(inst, dry_run=True, library_filter="Anime")
        assert len(anime_only.items) == 1
        akira = anime_only.items[0]
        assert akira["library"] == "Anime"
        assert akira["root_folder"] == "/movies"
        assert akira["quality"] == "2160p Remux DV"
        assert akira["size_human"] == "2.0 MB"
        assert "anime" in akira["tags"]

        # Full scan discovers both libraries with their own quality/size metadata
        full = sync_instance(inst, dry_run=True)
        by_lib = {it["library"]: it for it in full.items}
        assert set(by_lib.keys()) == {"Anime", "Live Action"}
        assert by_lib["Live Action"]["quality"] == "1080p WEB-DL"
        assert by_lib["Live Action"]["size_human"] == "1.0 MB"
    finally:
        mock.close()


def test_suggest_libraries_for_setup_wizard(tmp_path: Path) -> None:
    from app.main import suggest_libraries

    movies = tmp_path / "movies"
    (movies / "animation" / "anime").mkdir(parents=True)
    (movies / "animation" / "western animation").mkdir(parents=True)
    (movies / "live action" / "sci-fi").mkdir(parents=True)

    res = suggest_libraries(str(movies))
    names = [s["library"] for s in res["suggestions"]]
    assert names == ["Anime", "Western Animation", "Live Action"]
    assert all(s["root_folder"] == str(movies.resolve()) for s in res["suggestions"])


def test_remove_item_from_arr_and_ignored_paths(tmp_path: Path) -> None:
    from app.sync import remove_single_item

    movies = tmp_path / "movies"
    m1 = movies / "live action" / "sci-fi" / "Dune (2021)" / "Dune.2021.2160p.mkv"
    m2 = movies / "live action" / "action" / "Heat (1995)" / "Heat.1995.1080p.mkv"
    m1.parent.mkdir(parents=True, exist_ok=True)
    m2.parent.mkdir(parents=True, exist_ok=True)
    m1.write_text("x", encoding="utf-8")
    m2.write_text("x", encoding="utf-8")

    mock = MockArrServer("radarr")
    try:
        mock.root_folders.append({"id": 1, "path": "/movies"})
        mock.movies.append(
            {"id": 42, "title": "Dune", "tmdbId": 438631, "path": "/movies/live action/sci-fi/Dune (2021)"}
        )
        mock.lookup_map["Heat (1995)"] = [{"title": "Heat", "year": 1995, "tmdbId": 949}]

        inst = InstanceConfig(
            name="radarr",
            type="radarr",
            url=mock.url,
            api_key="test-key",
            scan_path=str(movies),
            arr_path="/movies",
        )

        # Remove Dune from Radarr (deleteFiles=false)
        removed = remove_single_item(inst, "/movies/live action/sci-fi/Dune (2021)")
        assert removed["removed"] is True
        assert removed["arr_id"] == 42
        assert len(mock.movies) == 0
        assert ("DELETE", "/api/v3/movie/42") in mock.requests_log

        # Re-scanning with Dune in ignored_paths skips it completely
        res = sync_instance(
            inst,
            dry_run=True,
            ignored_paths={"/movies/live action/sci-fi/Dune (2021)"},
        )
        paths = [it["arr_path"] for it in res.items]
        assert "/movies/live action/sci-fi/Dune (2021)" not in paths
        assert "/movies/live action/action/Heat (1995)" in paths
    finally:
        mock.close()


def test_list_mounted_paths_discovers_roots_and_subfolders(tmp_path: Path) -> None:
    from app.main import list_mounted_paths

    (tmp_path / "movies" / "animation" / "anime").mkdir(parents=True)
    (tmp_path / "tv" / "live action").mkdir(parents=True)

    res = list_mounted_paths(root_dir=str(tmp_path), max_depth=2)
    assert str(tmp_path / "movies") in res["roots"]
    assert str(tmp_path / "tv") in res["roots"]
    assert str(tmp_path / "movies" / "animation" / "anime") in res["paths"]


def test_reboot_and_year_mismatch_protection_with_candidates(tmp_path: Path) -> None:
    from app.sync import _pick_best_match

    # Year mismatch must NOT auto-match Dune (1984) to Dune (2021)
    match, conf, reason = _pick_best_match(
        "Dune (1984)",
        [{"title": "Dune", "year": 2021, "tmdbId": 438631}],
        "radarr",
    )
    assert match is None
    assert "Year mismatch" in (reason or "")

    # Reboot conflict without year must NOT guess between 2001 and 2019
    match2, conf2, reason2 = _pick_best_match(
        "Fruits Basket",
        [
            {"title": "Fruits Basket", "year": 2001, "tvdbId": 78915},
            {"title": "Fruits Basket", "year": 2019, "tvdbId": 359272},
        ],
        "sonarr",
    )
    assert match2 is None
    assert "2001" in (reason2 or "") and "2019" in (reason2 or "")

    # Same reboot WITH year matches cleanly with title_year confidence
    match3, conf3, reason3 = _pick_best_match(
        "Fruits Basket (2019)",
        [
            {"title": "Fruits Basket", "year": 2001, "tvdbId": 78915},
            {"title": "Fruits Basket", "year": 2019, "tvdbId": 359272},
        ],
        "sonarr",
    )
    assert match3 is not None and match3["tvdbId"] == 359272
    assert conf3 == "title_year"

    # Title without year returning 1 exact match gets title_only (verify) confidence
    match4, conf4, _ = _pick_best_match(
        "Attack on Titan",
        [{"title": "Attack on Titan", "year": 2013, "tvdbId": 267440}],
        "sonarr",
    )
    assert match4 is not None and conf4 == "title_only"


def test_nested_season_release_folders_and_misplaced_detection(tmp_path: Path) -> None:
    from app.config import AppConfig, PathMapping
    from app.scanner import scan_library
    from app.sync import _detect_misplaced_warning

    # Nested episode release folders inside Season 04 must roll up to Ted Lasso
    tv = tmp_path / "tv"
    ep1 = tv / "live action" / "drama" / "Ted Lasso" / "Season 04" / "www.UIndex.org - Ted Lasso S04E04 2160p" / "ep.mkv"
    ep2 = tv / "live action" / "drama" / "Ted Lasso" / "Season 04" / "www.UIndex.org - Ted Lasso S04E08 2160p" / "ep.mkv"
    ep1.parent.mkdir(parents=True)
    ep2.parent.mkdir(parents=True)
    ep1.write_text("x", encoding="utf-8")
    ep2.write_text("x", encoding="utf-8")

    scan = scan_library(str(tv), "sonarr")
    all_media = [m for ms in scan.media_folders.values() for m in ms]
    assert len(all_media) == 1
    assert all_media[0].endswith("/Ted Lasso")

    # TV show inside /movies triggers misplaced warning
    movies = tmp_path / "movies"
    jet = movies / "action" / "Jet Storm" / "Season 01" / "Jet.Storm.S01E01.mkv"
    jet.parent.mkdir(parents=True)
    jet.write_text("x", encoding="utf-8")
    inst_radarr = InstanceConfig(
        name="radarr", type="radarr", url="http://localhost:7878", api_key="k",
        paths=(PathMapping(scan_path=str(movies), arr_path="/movies"),),
    )
    warn_tv = _detect_misplaced_warning(
        str(movies / "action" / "Jet Storm"), "/movies/action/Jet Storm", "Movies", "radarr", inst_radarr, None
    )
    assert "TV show inside Movies" in warn_tv

    # A movie with a standard extras folder (Featurettes) is not flagged as a TV show
    die_hard = movies / "action" / "Die Hard (1988)"
    (die_hard / "Featurettes").mkdir(parents=True)
    (die_hard / "Die.Hard.1988.1080p.mkv").write_text("x", encoding="utf-8")
    (die_hard / "Featurettes" / "making-of.mkv").write_text("x", encoding="utf-8")
    warn_extras = _detect_misplaced_warning(
        str(die_hard), "/movies/action/Die Hard (1988)", "Movies", "radarr", inst_radarr, None
    )
    assert "TV show inside Movies" not in warn_extras

    # Western cartoon (Ben 10) inside /tv/anime triggers category mismatch warning
    inst_sonarr = InstanceConfig(
        name="sonarr", type="sonarr", url="http://localhost:8989", api_key="k",
        paths=(PathMapping(scan_path=str(tv), arr_path="/tv"),),
    )
    warn_cat = _detect_misplaced_warning(
        str(tv), "/tv/anime/Ben 10", "Anime (TV)", "sonarr", inst_sonarr,
        {"title": "Ben 10", "genres": ["Animation", "Action"], "originalLanguage": {"name": "English"}},
    )
    assert "inside Anime folder" in warn_cat

    # Flatten nested Season release folders moves video+sub up into Season 04 and removes empty release dir
    from app.main import ScannerRunner
    runner = ScannerRunner(AppConfig(instances=[]))
    ted_dir = tv / "live action" / "drama" / "Ted Lasso"
    preview = runner.flatten_folder(str(ted_dir), dry_run=True)
    assert preview["count"] == 2
    applied = runner.flatten_folder(str(ted_dir), dry_run=False)
    assert applied["flattened"] is True
    assert (ted_dir / "Season 04" / "ep.mkv").is_file()

    # Multiple editions/qualities of the SAME movie in one folder are allowed (count == 1)
    from app.sync import _count_distinct_movie_files
    bb_dir = movies / "action" / "Bad Boys" / "Bad Boys for Life (2020)"
    bb_dir.mkdir(parents=True)
    (bb_dir / "Bad Boys for Life (2020) 2160p Remux DV.mkv").write_text("x", encoding="utf-8")
    (bb_dir / "Bad Boys for Life (2020) 1080p BluRay Extended.mkv").write_text("x", encoding="utf-8")
    assert _count_distinct_movie_files(str(bb_dir), inst_radarr) == 1

    # Nested movie extras subfolder (Featureettes/BD Menu's) rolls up to parent movie folder
    kuroko_extra = movies / "anime" / "Kuroko's Basketball - Last Game [2017]" / "Featureettes" / "BD Menu's" / "menu.mkv"
    kuroko_extra.parent.mkdir(parents=True)
    kuroko_extra.write_text("x", encoding="utf-8")
    radarr_scan = scan_library(str(movies / "anime"), "radarr")
    radarr_media = [m for ms in radarr_scan.media_folders.values() for m in ms]
    assert len(radarr_media) == 1
    assert radarr_media[0].endswith("/Kuroko's Basketball - Last Game [2017]")

    # Split loose multi-movie collection folder into per-movie subfolders (moving matching .srt sidecars)
    bond = movies / "action" / "007 James Bond Collection"
    bond.mkdir(parents=True)
    (bond / "Dr. No (1962) 1080p BluRay.mkv").write_text("x", encoding="utf-8")
    (bond / "Dr. No (1962) 1080p BluRay.en.srt").write_text("s", encoding="utf-8")
    (bond / "Goldfinger (1964) 1080p BluRay.mkv").write_text("x", encoding="utf-8")
    sp_prev = runner.split_movie_folder(str(bond), dry_run=True)
    assert sp_prev["movie_count"] == 2
    assert sp_prev["count"] == 3
    assert "Goldfinger (1964)" in sp_prev["subfolders"]
    # Apply with custom edited folder + filename
    custom = [
        {"from": str(bond / "Dr. No (1962) 1080p BluRay.mkv"), "subfolder": "Dr. No (1962)", "filename": "Dr. No (1962).mkv"},
        {"from": str(bond / "Dr. No (1962) 1080p BluRay.en.srt"), "subfolder": "Dr. No (1962)", "filename": "Dr. No (1962).en.srt"},
        {"from": str(bond / "Goldfinger (1964) 1080p BluRay.mkv"), "subfolder": "Goldfinger (1964)", "filename": "Goldfinger (1964).mkv"},
    ]
    sp_done = runner.split_movie_folder(str(bond), dry_run=False, custom_actions=custom)
    assert sp_done["split"] is True
    assert (bond / "Dr. No (1962)" / "Dr. No (1962).mkv").is_file()
    assert (bond / "Dr. No (1962)" / "Dr. No (1962).en.srt").is_file()
    assert (bond / "Goldfinger (1964)" / "Goldfinger (1964).mkv").is_file()

    # Guard against unescaped '\n' inside non-raw Python HTML template breaking JS strings
    from app.ui import UI_HTML
    assert ".join('\n')" not in UI_HTML
    assert '.join("\n")' not in UI_HTML


def test_arr_file_health_and_plex_index_matching() -> None:
    from app.plex_client import PlexIndex
    from app.sync import _extract_arr_file_health

    radarr_ok = _extract_arr_file_health({"id": 10, "hasFile": True}, "radarr")
    assert radarr_ok["arr_file_status"] == "ok"
    assert radarr_ok["arr_files_detected"] == 1

    radarr_missing = _extract_arr_file_health({"id": 11, "hasFile": False}, "radarr")
    assert radarr_missing["arr_file_status"] == "missing_files"
    assert radarr_missing["arr_file_label"] == "0 files in Radarr"

    sonarr_ok = _extract_arr_file_health(
        {"id": 20, "statistics": {"episodeFileCount": 12, "episodeCount": 12}}, "sonarr"
    )
    assert sonarr_ok["arr_file_status"] == "ok"
    assert sonarr_ok["arr_file_label"] == "12/12 eps"

    sonarr_missing = _extract_arr_file_health(
        {"id": 21, "statistics": {"episodeFileCount": 0, "episodeCount": 24}}, "sonarr"
    )
    assert sonarr_missing["arr_file_status"] == "missing_files"
    assert sonarr_missing["arr_file_label"] == "0 files in Sonarr"

    idx = PlexIndex(
        server_name="Unraid Plex",
        movies_by_tmdb={"299534": "Avengers: Endgame"},
        shows_by_tvdb={"102261": "Monogatari"},
        movies_by_folder={"the matrix 1999": "The Matrix"},
    )
    assert idx.match_item("radarr", external_id=299534, folder_name="Endgame")[0] is True
    assert idx.match_item("radarr", external_id=None, folder_name="The Matrix (1999)")[0] is True
    assert idx.match_item("radarr", external_id=999999, folder_name="Unmatched Movie")[0] is False
    assert idx.match_item("sonarr", external_id="102261", folder_name="Monogatari Series")[0] is True

    # Multi-Plex server linking & config persistence
    from app.config import PlexServerConfig
    srv_all = PlexServerConfig(name="Main Plex", url="http://plex1:32400/", token="secret-tok-1234", instances=[])
    srv_4k = PlexServerConfig(name="4K Plex", url="http://plex2:32400", token="secret-tok-9999", instances=["radarr-4k"])
    assert srv_all.links_to("radarr") is True
    assert srv_all.links_to("sonarr") is True
    assert srv_4k.links_to("radarr-4k") is True
    assert srv_4k.links_to("sonarr") is False
    assert srv_all.to_public_dict()["token_masked"] == "••••1234"
    assert "secret-tok" not in str(srv_all.to_public_dict())

    # Plex-Assisted Matching resolves misspelled/ambiguous folder names via Plex's TMDB ID
    from app.sync import _lookup_folder
    pidx = PlexIndex(
        server_name="Main Plex",
        movies_folder_to_tmdb={"101 dalmations 1961": ("12230", "One Hundred and One Dalmatians")},
    )
    class _FakeClient:
        def lookup_media(self, term: str):
            if term == "tmdb:12230":
                return [{"title": "One Hundred and One Dalmatians", "year": 1961, "tmdbId": 12230}]
            return []
    m, conf, reason, _cands = _lookup_folder(_FakeClient(), "101 Dalmations (1961)", "radarr", plex_indexes=[pidx])  # type: ignore[arg-type]
    assert m is not None
    assert m["tmdbId"] == 12230
    assert conf == "exact_id"
    assert reason is None












def test_transient_lookup_failure_does_not_abort_scan(tmp_path: Path, monkeypatch: Any) -> None:
    import requests

    from app import arr_client

    tv = tmp_path / "tv"
    _touch(tv / "Anime" / "Attack on Titan" / "Season 01" / "S01E01.mkv")
    _touch(tv / "Drama" / "Chernobyl" / "Chernobyl.S01E01.mkv")

    monkeypatch.setattr(arr_client.time, "sleep", lambda _s: None)
    real_request = requests.Session.request
    calls: dict[str, int] = {}

    def flaky_request(self: Any, method: str, url: str, **kwargs: Any) -> Any:
        term = (kwargs.get("params") or {}).get("term", "")
        if term:
            calls[term] = calls.get(term, 0) + 1
            if term == "Attack on Titan":
                raise requests.ReadTimeout("read timed out")
            if term == "Chernobyl" and calls[term] == 1:
                raise requests.ConnectionError("connection reset")
        return real_request(self, method, url, **kwargs)

    mock = MockArrServer("sonarr")
    try:
        mock.root_folders.append({"id": 1, "path": "/tv"})
        mock.lookup_map["Chernobyl"] = [{"title": "Chernobyl", "year": 2019, "tvdbId": 360893}]
        monkeypatch.setattr(requests.Session, "request", flaky_request)
        inst = InstanceConfig(
            name="sonarr",
            type="sonarr",
            url=mock.url,
            api_key="test-key",
            scan_path=str(tv),
            arr_path="/tv",
            quality_profile="HD-1080p",
        )
        summary = sync_instance(inst, dry_run=False)
        assert calls["Attack on Titan"] == 4
        assert calls["Chernobyl"] == 2
        assert len(summary.errors) == 1 and "Attack on Titan" in summary.errors[0]
        assert [s["title"] for s in mock.series] == ["Chernobyl"]
    finally:
        mock.close()


def test_pick_best_match_handles_accents_year_suffix_and_subtitles() -> None:
    from app.sync import _pick_best_match

    match, conf, _ = _pick_best_match(
        "Pokemon Origins",
        [
            {"title": "Pokémon: Origins", "year": 2013, "tvdbId": 273616},
            {"title": "Pokémon Evolutions", "year": 2021, "tvdbId": 409490},
        ],
        "sonarr",
    )
    assert match is not None and match["tvdbId"] == 273616 and conf == "title_only"

    match, conf, _ = _pick_best_match(
        "Urusei Yatsura (2022)",
        [
            {"title": "Urusei Yatsura (2022)", "year": 2022, "tvdbId": 414096},
            {"title": "Killer Women (2022)", "year": 2022, "tvdbId": 426739},
        ],
        "sonarr",
    )
    assert match is not None and match["tvdbId"] == 414096 and conf == "title_year"

    match, conf, reason = _pick_best_match(
        "Digimon Adventure (1999)",
        [
            {"title": "Digimon Adventure: (2020)", "year": 2020, "tvdbId": 376003},
            {"title": "Digimon: Digital Monsters", "year": 1999, "tvdbId": 72241},
        ],
        "sonarr",
    )
    assert match is None and "Year mismatch" in (reason or "")

    for folder, wanted in (("Higehiro", 390306), ("Infinite Stratos", 219131)):
        match, conf, _ = _pick_best_match(
            folder,
            [
                {"title": "Higehiro: After Being Rejected, I Shaved and Took in a High School Runaway", "year": 2021, "tvdbId": 390306},
                {"title": "IS: Infinite Stratos", "year": 2011, "tvdbId": 219131},
                {"title": "Infinite Ryvius", "year": 1999, "tvdbId": 72393},
            ],
            "sonarr",
        )
        assert match is not None and match["tvdbId"] == wanted and conf == "title_only"

    match, _, _ = _pick_best_match(
        "Lilo and Stitch",
        [{"title": "Lilo & Stitch", "year": 2002, "tvdbId": 1}, {"title": "Stitch!", "year": 2008, "tvdbId": 2}],
        "sonarr",
    )
    assert match is not None and match["tvdbId"] == 1


def test_curly_apostrophe_matches_straight_apostrophe() -> None:
    from app.sync import _normalize_title

    assert _normalize_title("Don\u2019t Look Up") == _normalize_title("Don't Look Up")
    assert _normalize_title("Pok\u00e9mon") == "pokemon"


def test_exact_year_preferred_over_adjacent_year() -> None:
    from app.sync import _pick_best_match

    match, conf, _ = _pick_best_match(
        "Show (2022)",
        [{"title": "Show (2021)", "year": 2021, "tvdbId": 1}, {"title": "Show (2022)", "year": 2022, "tvdbId": 2}],
        "sonarr",
    )
    assert match is not None and match["tvdbId"] == 2 and conf == "title_year"


def test_year_confirmed_subtitle_match_is_title_year() -> None:
    from app.sync import _pick_best_match

    match, conf, _ = _pick_best_match(
        "Infinite Stratos (2011)",
        [{"title": "IS: Infinite Stratos", "year": 2011, "tvdbId": 219131}, {"title": "Infinite Ryvius", "year": 1999, "tvdbId": 72393}],
        "sonarr",
    )
    assert match is not None and match["tvdbId"] == 219131 and conf == "title_year"


def test_adjacent_year_subtitle_match_stays_title_only() -> None:
    from app.sync import _pick_best_match

    match, conf, _ = _pick_best_match(
        "Infinite Stratos (2012)",
        [{"title": "IS: Infinite Stratos", "year": 2011, "tvdbId": 219131}, {"title": "Infinite Ryvius", "year": 1999, "tvdbId": 72393}],
        "sonarr",
    )
    assert match is not None and conf == "title_only"


def test_subtitle_match_ignores_trivial_folder_titles() -> None:
    from app.sync import _pick_best_match

    match, _, _ = _pick_best_match(
        "\u0421\u0435\u0437\u043e\u043d 1",
        [{"title": "Until the Break 0:1", "year": 2013, "tvdbId": 277487}, {"title": "Other", "year": 2010, "tvdbId": 2}],
        "sonarr",
    )
    assert match is None
