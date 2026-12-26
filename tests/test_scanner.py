from pathlib import Path

from app.scanner import scan_library, to_arr_path


def _touch(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")


def test_radarr_nested_and_mixed_collections(tmp_path: Path) -> None:
    movies = tmp_path / "movies"
    # Flat movie directly under /movies
    _touch(movies / "Inception (2010)" / "Inception (2010).mkv")
    # 1-level collection
    _touch(movies / "Marvel Collection" / "Iron Man (2008)" / "Iron Man (2008).mp4")
    _touch(movies / "Marvel Collection" / "Thor (2011)" / "Thor (2011).mkv")
    # 2-level nested genre/decade
    _touch(movies / "Action" / "90s" / "Die Hard (1988)" / "Die Hard.mkv")
    # Extras inside a movie folder must NOT turn the movie folder into a root folder
    _touch(movies / "Marvel Collection" / "Iron Man (2008)" / "Featurettes" / "making_of.mkv")
    _touch(movies / "Marvel Collection" / "Iron Man (2008)" / "BDMV" / "STREAM" / "00001.m2ts")
    # Sample file in an otherwise empty dir should be ignored
    _touch(movies / "EmptyDir" / "movie-sample.mkv")
    # Ignored NAS system dirs
    _touch(movies / "@eaDir" / "Junk" / "junk.mkv")
    _touch(movies / ".recycle" / "Deleted (2000)" / "deleted.mkv")

    result = scan_library(str(movies), arr_type="radarr")

    assert result.root_folders == sorted(
        [
            str(movies.resolve()),
            str((movies / "Marvel Collection").resolve()),
            str((movies / "Action" / "90s").resolve()),
        ]
    )
    assert result.loose_files == []
    assert str((movies / "Marvel Collection" / "Iron Man (2008)").resolve()) in result.media_folders[
        str((movies / "Marvel Collection").resolve())
    ]


def test_radarr_loose_file_warning(tmp_path: Path) -> None:
    movies = tmp_path / "movies"
    _touch(movies / "loose_movie.mkv")
    _touch(movies / "SciFi" / "Dune (2021)" / "Dune.mkv")

    result = scan_library(str(movies), arr_type="radarr")

    assert result.root_folders == [str((movies / "SciFi").resolve())]
    assert len(result.loose_files) == 1
    assert result.loose_files[0].endswith("loose_movie.mkv")


def test_sonarr_nested_seasons_and_direct_episodes(tmp_path: Path) -> None:
    tv = tmp_path / "tv"
    # Nested genre + Season folder
    _touch(tv / "Anime" / "Attack on Titan" / "Season 01" / "S01E01.mkv")
    _touch(tv / "Anime" / "Attack on Titan" / "Specials" / "S00E01.mkv")
    # Short season folder name S01
    _touch(tv / "SciFi" / "Severance" / "S01" / "Severance.S01E01.mkv")
    # Episodes directly inside show folder (no season subfolder)
    _touch(tv / "Mini-Series" / "Chernobyl" / "Chernobyl.S01E01.mkv")
    # Flat show directly under /tv
    _touch(tv / "Breaking Bad" / "Season 1" / "Breaking.Bad.S01E01.mkv")

    result = scan_library(str(tv), arr_type="sonarr")

    assert result.root_folders == sorted(
        [
            str(tv.resolve()),
            str((tv / "Anime").resolve()),
            str((tv / "SciFi").resolve()),
            str((tv / "Mini-Series").resolve()),
        ]
    )
    assert result.media_folders[str((tv / "Anime").resolve())] == [
        str((tv / "Anime" / "Attack on Titan").resolve())
    ]
    assert result.media_folders[str((tv / "Mini-Series").resolve())] == [
        str((tv / "Mini-Series" / "Chernobyl").resolve())
    ]


def test_to_arr_path_translation() -> None:
    assert to_arr_path("/scan/movies", "/scan/movies", "/data/movies") == "/data/movies"
    assert (
        to_arr_path("/scan/movies/Marvel Collection", "/scan/movies", "/data/movies")
        == "/data/movies/Marvel Collection"
    )


def test_numbered_seasons_and_multi_arc_shows(tmp_path: Path) -> None:
    tv = tmp_path / "tv"
    # Numbered season folders like "01. Season 1 (2001)"
    _touch(tv / "Western" / "The ZETA Project" / "01. Season 1 (2001)" / "ep01.mkv")
    _touch(tv / "Western" / "The ZETA Project" / "02. Season 2 (2002)" / "ep01.mkv")
    # Multi-arc anime franchise like "Monogatari Series/01. Bakemonogatari"
    _touch(tv / "Anime" / "Monogatari Series" / "01. Bakemonogatari" / "ep01.mkv")
    _touch(tv / "Anime" / "Monogatari Series" / "02. Kizumonogatari" / "ep01.mkv")

    result = scan_library(str(tv), arr_type="sonarr")
    assert result.media_folders[str((tv / "Western").resolve())] == [
        str((tv / "Western" / "The ZETA Project").resolve())
    ]
    assert result.media_folders[str((tv / "Anime").resolve())] == [
        str((tv / "Anime" / "Monogatari Series").resolve())
    ]


def test_season_folders_with_titles_are_series_subfolders() -> None:
    from app.scanner import is_series_subfolder

    for name in (
        "Season 01",
        "Season 01 The Substitute Soul Reaper",
        "Season 2 - The Entry",
        "S01 (Blue Dragon Uncut)",
        "S02",
        "\u0421\u0435\u0437\u043e\u043d 1",
    ):
        assert is_series_subfolder(name), name
    for name in ("Seasons", "Season of the Witch", "Bleach", "S01 Something Else", "Sons of Anarchy"):
        assert not is_series_subfolder(name), name


def test_season_folders_prefixed_with_show_name_roll_up(tmp_path: Path) -> None:
    from app.scanner import is_show_season_folder

    tv = tmp_path / "tv"
    _touch(tv / "cartoons" / "I Am Weasel" / "I Am Weasel - Season 1" / "ep1.mkv")
    _touch(tv / "cartoons" / "I Am Weasel" / "I Am Weasel - Season 2" / "ep1.mkv")
    _touch(
        tv / "cartoons" / "Shaggy and Scooby-Doo Get a Clue"
        / "Shaggy and Scooby-Doo Get a Clue Season 1 S01 1080p AMZN WEB-DL" / "ep.mkv"
    )
    _touch(tv / "cartoons" / "Lone Show Season 1 S01 1080p" / "ep.mkv")

    result = scan_library(str(tv), arr_type="sonarr")
    found = {Path(p).name for paths in result.media_folders.values() for p in paths}
    assert found == {"I Am Weasel", "Shaggy and Scooby-Doo Get a Clue", "Lone Show Season 1 S01 1080p"}

    assert not is_show_season_folder("I Am Weasel Season Finale", "I Am Weasel")
    assert not is_show_season_folder("Season 1", "TV")
    assert is_show_season_folder("Doctor Who (2005) Season 1 1080p", "Doctor Who")
    assert not is_show_season_folder("Dragon Ball Z Season 1", "Dragon Ball")
    assert not is_show_season_folder("Star Wars The Clone Wars S01 1080p", "Star Wars")


def test_sample_prefix_and_extra_folders() -> None:
    from app.scanner import is_sample_file, is_series_subfolder

    assert is_sample_file("sample-forrest.gump.1994.1080p.mkv")
    assert is_sample_file("Movie.2014.sample.mkv")
    assert not is_sample_file("Samples.of.Life.2010.mkv")
    assert not is_sample_file("Sample.This.2012.1080p.mkv")
    for name in ("Special Features", "SPs", "NC", "OPED", "Previews", "Specials (1998-2003)", "Vol 3", "Stagione 1"):
        assert is_series_subfolder(name), name
    assert not is_series_subfolder("Kill Bill Vol 1")
    assert not is_series_subfolder("Movies")
