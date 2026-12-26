from __future__ import annotations

import os
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path

from app.config import ArrType, DEFAULT_EXCLUDE_DIRS, DEFAULT_VIDEO_EXTS

MOVIE_SUBFOLDERS: frozenset[str] = frozenset(
    {
        "extras",
        "extra",
        "featurettes",
        "featureettes",
        "bonus",
        "bonus features",
        "special features",
        "previews",
        "bd menus",
        "bd menu's",
        "menus",
        "trailers",
        "behind the scenes",
        "deleted scenes",
        "interviews",
        "scenes",
        "shorts",
        "other",
        "sample",
        "samples",
        "subs",
        "subtitles",
        "bdmv",
        "stream",
        "video_ts",
        "audio_ts",
        "certificate",
        "playlist",
        "clipinf",
        "backup",
    }
)

SERIES_EXTRA_SUBFOLDERS: frozenset[str] = MOVIE_SUBFOLDERS | frozenset(
    {
        "specials",
        "bonus",
        "ova",
        "ovas",
        "oad",
        "sp",
        "sps",
        "nc",
        "ncop",
        "nced",
        "oped",
        "op ed",
        "creditless",
        "movies",
    }
)

SEASON_FOLDER_RE = re.compile(
    r"^(?:\d{1,2}\s*[.\-)]\s*)?(?:(?:season|staffel|temporada|saison|stagione|сезон)\s*0*\d+(?:(?:\s*[-–:(]|\s+)[^/]*)?"
    r"|s0*\d{1,3}(?:\s*[-–:(][^/]*)?)$",
    re.IGNORECASE,
)
EMBEDDED_SEASON_RE = re.compile(r"\b(?:(?:season|staffel|temporada|saison|stagione|сезон)\s*0*\d+|s\d{1,3})\b", re.IGNORECASE)
NUMBERED_ARC_DIR_RE = re.compile(r"^\d{1,2}\s*[.\-)]\s+\S+")
EPISODE_RELEASE_RE = re.compile(r"\bS\d{1,2}E\d{1,3}\b", re.IGNORECASE)

SAMPLE_STEM_RE = re.compile(r"(?:^sample$|[._\-\s]sample$|^sample[._\-\s])", re.IGNORECASE)
SERIES_EXTRA_DIR_RE = re.compile(r"^(?:specials?\s*\(.*\)|vol(?:ume)?\.?\s*\d{1,2})$", re.IGNORECASE)


@dataclass
class ScanResult:
    root_folders: list[str] = field(default_factory=list)
    media_folders: dict[str, list[str]] = field(default_factory=dict)
    loose_files: list[str] = field(default_factory=list)
    skipped_dirs: int = 0


def is_ignored_dir(dirname: str, exclude_dirs: tuple[str, ...]) -> bool:
    low = dirname.lower()
    if dirname.startswith(".") or low in ("_unpack", "_failed", "_inter"):
        return True
    return low in exclude_dirs


def is_sample_file(filename: str) -> bool:
    stem = Path(filename).stem
    return bool(SAMPLE_STEM_RE.search(stem))


def is_movie_subfolder(dirname: str) -> bool:
    return dirname.lower().strip() in MOVIE_SUBFOLDERS


def is_series_subfolder(dirname: str) -> bool:
    cleaned = dirname.lower().strip()
    if cleaned in SERIES_EXTRA_SUBFOLDERS or SERIES_EXTRA_DIR_RE.match(cleaned):
        return True
    return bool(SEASON_FOLDER_RE.match(cleaned))


def is_show_season_folder(dirname: str, show_name: str) -> bool:
    """'I Am Weasel - Season 1' or 'Show Season 2 S02 1080p WEB' inside the 'I Am Weasel' / 'Show' folder."""
    show = re.sub(r"[^a-z0-9]+", " ", show_name.lower()).strip()
    name = re.sub(r"[^a-z0-9]+", " ", dirname.lower()).strip()
    if len(show) < 3 or not name.startswith(show + " "):
        return False
    rest = re.sub(r"^(?:19|20)\d{2} ", "", name[len(show):].strip())
    return bool(EMBEDDED_SEASON_RE.match(rest))


def _resolve_media_folder(file_dir: Path, base_dir: Path, arr_type: ArrType) -> Path:
    """Walk upward from the directory holding video files past extras/season/release folders."""
    current = file_dir
    is_sub = is_movie_subfolder if arr_type == "radarr" else is_series_subfolder

    # For TV series, if ANY ancestor below base_dir is a Season/Specials folder,
    # collapse un-flattened episode release subfolders (e.g. Show/Season 04/Release.S04E04/file.mkv)
    # straight up to the parent show folder.
    if arr_type == "sonarr":
        probe = current
        while probe != base_dir and probe.parent != probe:
            if is_series_subfolder(probe.name) or is_show_season_folder(probe.name, probe.parent.name):
                current = probe.parent
            probe = probe.parent
        # Also collapse an episode-release subfolder directly inside a show folder
        # when the parent folder's name appears inside the release folder name
        if (
            current != base_dir
            and current.parent != base_dir
            and EPISODE_RELEASE_RE.search(current.name)
        ):
            parent_norm = re.sub(r"[^a-z0-9]+", " ", current.parent.name.lower()).strip()
            curr_norm = re.sub(r"[^a-z0-9]+", " ", current.name.lower()).strip()
            if len(parent_norm) >= 3 and parent_norm in curr_norm:
                current = current.parent

        # Collapse numbered multi-arc show folders (e.g. Monogatari Series/01. Bakemonogatari, 02. Kizumonogatari)
        # up to their parent show when the parent contains 2+ numbered arc folders and no regular show siblings.
        if (
            current != base_dir
            and current.parent != base_dir
            and NUMBERED_ARC_DIR_RE.match(current.name)
        ):
            try:
                siblings = [
                    d.name for d in current.parent.iterdir()
                    if d.is_dir() and not d.name.startswith(".") and not is_series_subfolder(d.name)
                ]
                numbered_siblings = [s for s in siblings if NUMBERED_ARC_DIR_RE.match(s)]
                if len(numbered_siblings) >= 2 and len(numbered_siblings) == len(siblings):
                    current = current.parent
            except OSError:
                pass

    if arr_type == "radarr":
        probe = current
        while probe != base_dir and probe.parent != probe:
            if is_movie_subfolder(probe.name):
                current = probe.parent
            probe = probe.parent

    while current != base_dir and is_sub(current.name):
        current = current.parent
    return current


def to_arr_path(local_path: str, scan_path: str, arr_path: str) -> str:
    """Translate a local container path under scan_path to its Arr container path."""
    rel = os.path.relpath(local_path, scan_path)
    arr_base = arr_path.rstrip("/") or "/"
    if rel == ".":
        return arr_base
    rel_posix = rel.replace(os.sep, "/")
    return posixpath.join(arr_base, rel_posix)


def scan_library(
    scan_path: str,
    arr_type: ArrType,
    video_extensions: tuple[str, ...] = DEFAULT_VIDEO_EXTS,
    exclude_dirs: tuple[str, ...] = DEFAULT_EXCLUDE_DIRS,
    ignore_samples: bool = True,
) -> ScanResult:
    """Recursively discover parent directories to register as Root Folders in Radarr/Sonarr."""
    base_dir = Path(scan_path).resolve()
    if not base_dir.is_dir():
        raise FileNotFoundError(f"Scan path does not exist or is not a directory: {scan_path}")

    media_by_root: dict[str, set[str]] = {}
    loose_files: list[str] = []
    skipped_dirs = 0

    for root, dirs, files in os.walk(base_dir):
        kept_dirs: list[str] = []
        for d in dirs:
            if is_ignored_dir(d, exclude_dirs):
                skipped_dirs += 1
            else:
                kept_dirs.append(d)
        dirs[:] = kept_dirs

        video_files = [
            f
            for f in files
            if f.lower().endswith(video_extensions)
            and not f.startswith(".")
            and not (ignore_samples and is_sample_file(f))
        ]
        if not video_files:
            continue

        current_dir = Path(root)
        media_dir = _resolve_media_folder(current_dir, base_dir, arr_type)

        if media_dir == base_dir:
            for vf in video_files:
                loose_files.append(str(current_dir / vf))
            continue

        root_candidate = str(media_dir.parent)
        media_by_root.setdefault(root_candidate, set()).add(str(media_dir))

    sorted_roots = sorted(media_by_root.keys())
    sorted_media = {r: sorted(media_by_root[r]) for r in sorted_roots}

    return ScanResult(
        root_folders=sorted_roots,
        media_folders=sorted_media,
        loose_files=sorted(loose_files),
        skipped_dirs=skipped_dirs,
    )
