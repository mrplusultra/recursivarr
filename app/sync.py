from __future__ import annotations

import logging
import posixpath
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import requests

from app.arr_client import ArrClient, normalize_arr_path, normalize_tag_label
from app.config import InstanceConfig, PathMapping
from app.scanner import scan_library, to_arr_path

logger = logging.getLogger(__name__)

YEAR_RE = re.compile(r"(?:\((\d{4})\)|\b((?:19|20)\d{2})\b)")
NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
TRAILING_YEAR_RE = re.compile(r"\s*\((?:19|20)\d{2}\)\s*$")
TAG_ID_RE = re.compile(r"[\[{]\s*(tmdb|tvdb|imdb|tv)[-_:]?\s*(tt\d+|\d+)\s*[\]}]", re.IGNORECASE)
STACKED_PART_RE = re.compile(r"[\s._-]+(?:cd|disc|disk|dvd|part|pt)[\s._-]*\d+$", re.IGNORECASE)
RELEASE_NOISE_RE = re.compile(
    r"\b(?:2160p|1080p|720p|480p|4k|uhd|bluray|blu-ray|bdrip|brrip|web-dl|webdl|webrip|"
    r"hdtv|dvdrip|remux|x264|x265|h\.?264|h\.?265|hevc|av1|aac|ac3|dts|atmos|truehd|"
    r"10bit|hdr|hdr10|dv|proper|repack|extended|unrated|directors\.?cut)\b.*",
    re.IGNORECASE,
)


@dataclass
class SyncSummary:
    instance: str
    arr_type: str
    mode: str
    dry_run: bool
    scan_paths: list[str] = field(default_factory=list)
    arr_roots: list[str] = field(default_factory=list)
    discovered_roots: int = 0
    discovered_media: int = 0
    added_roots: list[str] = field(default_factory=list)
    existing_roots: list[str] = field(default_factory=list)
    pruned_roots: list[str] = field(default_factory=list)
    imported_media: list[str] = field(default_factory=list)
    already_in_arr: list[str] = field(default_factory=list)
    skipped_media: list[str] = field(default_factory=list)
    loose_files: list[str] = field(default_factory=list)
    items: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "instance": self.instance,
            "arr_type": self.arr_type,
            "mode": self.mode,
            "dry_run": self.dry_run,
            "scan_paths": list(self.scan_paths),
            "arr_roots": list(self.arr_roots),
            "discovered_roots": self.discovered_roots,
            "discovered_media": self.discovered_media,
            "added_roots": list(self.added_roots),
            "existing_roots": list(self.existing_roots),
            "pruned_roots": list(self.pruned_roots),
            "imported_media": list(self.imported_media),
            "already_in_arr_count": len(self.already_in_arr),
            "skipped_media": list(self.skipped_media),
            "loose_files_count": len(self.loose_files),
            "items": list(self.items),
            "errors": list(self.errors),
        }


def _normalize_title(text: str) -> str:
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return NON_ALNUM_RE.sub(" ", text.lower().replace("&", " and ")).strip()


def _candidate_title(item: dict[str, Any]) -> str:
    """Lookup titles like 'Urusei Yatsura (2022)' carry the year; compare on the bare title."""
    return TRAILING_YEAR_RE.sub("", item.get("title", "") or "")


def _extract_id_lookup_term(folder_name: str, arr_type: str) -> str | None:
    """Extract explicit {tmdb-123}, [tvdb-123], {tv-123}, or {imdb-tt123} tags if present."""
    match = TAG_ID_RE.search(folder_name)
    if not match:
        return None
    provider = match.group(1).lower()
    value = match.group(2)
    if arr_type == "radarr" and provider in ("tmdb", "imdb"):
        return f"{provider}:{value}"
    if arr_type == "sonarr" and provider in ("tvdb", "tv", "imdb"):
        norm_provider = "tvdb" if provider == "tv" else provider
        return f"{norm_provider}:{value}"
    return None


def _format_bytes(num_bytes: int) -> str:
    if num_bytes <= 0:
        return "0 B"
    units = ("B", "KB", "MB", "GB", "TB")
    val = float(num_bytes)
    for unit in units:
        if val < 1024.0 or unit == units[-1]:
            return f"{val:.1f} {unit}" if unit not in ("B", "KB") else f"{int(val)} {unit}"
        val /= 1024.0
    return f"{num_bytes} B"


def _detect_quality(names: list[str]) -> str:
    """Parse resolution, source/tier (Remux, WEB-DL, BluRay), and HDR from filenames/folder."""
    hay = " ".join(names).lower()
    res = ""
    if re.search(r"\b(?:2160p|4k|uhd)\b", hay):
        res = "2160p"
    elif re.search(r"\b1080p\b", hay):
        res = "1080p"
    elif re.search(r"\b720p\b", hay):
        res = "720p"
    elif re.search(r"\b(?:480p|576p|sd)\b", hay):
        res = "480p"

    source = ""
    if re.search(r"\bremux\b", hay):
        source = "Remux"
    elif re.search(r"\b(?:web[-_. ]?dl|webdl)\b", hay):
        source = "WEB-DL"
    elif re.search(r"\bweb[-_. ]?rip\b", hay):
        source = "WEBRip"
    elif re.search(r"\b(?:blu[-_. ]?ray|bdrip|brrip)\b", hay):
        source = "BluRay"
    elif re.search(r"\bhdtv\b", hay):
        source = "HDTV"
    elif re.search(r"\bdvd[-_. ]?rip\b", hay):
        source = "DVDRip"

    hdr = ""
    if re.search(r"\b(?:dv|dovi|dolby[ ._-]?vision)\b", hay):
        hdr = "DV"
    elif re.search(r"\bhdr10\+\b", hay):
        hdr = "HDR10+"
    elif re.search(r"\bhdr10?\b", hay):
        hdr = "HDR"

    parts = [p for p in (res, source, hdr) if p]
    return " ".join(parts) if parts else "Unknown"


_EPISODE_FILE_RE = re.compile(r"\b(?:s\d{1,2}e\d{1,3}|\d{1,2}x\d{2})\b", re.IGNORECASE)
_EXTRAS_DIR_RE = re.compile(
    r"(?:^|\b)(?:extras?|blu-?ray\s+(?:extras?|menus?)|bd\s+(?:extras?|menu'?s?)|menus?|"
    r"no-?credit\s+(?:openings?|endings?)|creditless|ncop|nced|clean\s+(?:op|ed)|"
    r"featurettes?|bonus(?:\s+features?)?|special\s+features?|behind\s+the\s+scenes|"
    r"deleted\s+scenes|interviews?|trailers?|promos?|pv|cm|soundtrack|ost|scans|artbook)(?:\b|$)",
    re.IGNORECASE,
)
_SPECIAL_EP_RE = re.compile(
    r"(?:\bs00e\d{1,3}\b|\bova\s*\d*\b|\boad\s*\d*\b|\bspecial\s*\d*\b|\bsp\s*\d+\b|"
    r"\bpicture\s+drama\b|\bmini\s+episode\b|\bomake\b|\brecap\b|\bepisode\s*0\b)",
    re.IGNORECASE,
)
_PURE_MENU_NC_RE = re.compile(
    r"(?:blu-?ray\s+menus?|bd\s+menu'?s?|\bmenus?\b|no-?credit|creditless|\bncop\b|\bnced\b|"
    r"clean\s+(?:op|ed)|trailers?|promos?|\bpv\b|\bcm\b)",
    re.IGNORECASE,
)


def _classify_extras_folder(
    local_media_dir: str,
    arr_media_path: str,
    scan_root: str,
    folder_name: str,
) -> tuple[str, str] | None:
    """Detect TV/Movie extras, menus, NCOP/NCED, and bonus folders and check for special episodes."""
    import os
    from app.config import DEFAULT_VIDEO_EXTS

    rel = arr_media_path[len(scan_root.rstrip("/")):].strip("/") if arr_media_path.startswith(scan_root.rstrip("/")) else arr_media_path
    parts = [p for p in rel.split("/") if p]
    if not any(_EXTRAS_DIR_RE.search(p) for p in parts):
        return None

    special_hits: list[str] = []
    if _SPECIAL_EP_RE.search(folder_name):
        special_hits.append(folder_name)
    try:
        for fn in sorted(os.listdir(local_media_dir)):
            full = os.path.join(local_media_dir, fn)
            if not os.path.isfile(full):
                continue
            ext = os.path.splitext(fn)[1].lower()
            if ext not in DEFAULT_VIDEO_EXTS:
                continue
            if _SPECIAL_EP_RE.search(fn):
                special_hits.append(fn)
    except OSError:
        pass

    if special_hits and not _PURE_MENU_NC_RE.search(folder_name):
        sample = special_hits[0]
        return (
            "special_episodes",
            f"Contains possible special episodes / OVAs (e.g. '{sample}') — move to Season 00 / Specials or Ignore.",
        )
    return (
        "extras_bonus",
        "Blu-ray extras, menus, or NCOP/NCED (no special episodes detected) — safe to Ignore.",
    )


def _extract_arr_file_health(existing_obj: dict[str, Any] | None, arr_type: str) -> dict[str, Any]:
    """Check whether Radarr/Sonarr actually sees video files on disk for a tracked item."""
    if not existing_obj:
        return {}
    out: dict[str, Any] = {}
    if existing_obj.get("id") is not None:
        out["arr_media_id"] = existing_obj.get("id")
    if arr_type == "radarr":
        if "hasFile" in existing_obj or "movieFile" in existing_obj:
            has_file = bool(existing_obj.get("hasFile") or existing_obj.get("movieFile"))
            out["arr_files_detected"] = 1 if has_file else 0
            out["arr_file_status"] = "ok" if has_file else "missing_files"
            out["arr_file_label"] = "File detected" if has_file else "0 files in Radarr"
    else:
        stats = existing_obj.get("statistics")
        if isinstance(stats, dict) and "episodeFileCount" in stats:
            ep_files = int(stats.get("episodeFileCount") or 0)
            ep_total = int(stats.get("episodeCount") or stats.get("totalEpisodeCount") or 0)
            out["arr_files_detected"] = ep_files
            out["arr_total_episodes"] = ep_total
            out["arr_file_status"] = "ok" if ep_files > 0 else "missing_files"
            out["arr_file_label"] = (
                f"{ep_files}/{ep_total} eps" if ep_total > 0 else f"{ep_files} eps"
            ) if ep_files > 0 else "0 files in Sonarr"
    return out


def _detect_misplaced_warning(
    local_media_dir: str,
    arr_media_path: str,
    library_label: str,
    arr_type: str,
    instance: InstanceConfig,
    match: dict[str, Any] | None,
) -> str:
    """Detect likely misplaced content (TV show in Movies, Movie in TV, or Anime/Western/Live-Action mismatch)."""
    import os
    from app.scanner import MOVIE_SUBFOLDERS, is_sample_file, is_series_subfolder

    has_season_dir = False
    episode_files = 0
    total_video_files = 0
    try:
        for _root, dirs, files in os.walk(local_media_dir):
            if any(is_series_subfolder(d) and d.lower().strip() not in MOVIE_SUBFOLDERS for d in dirs):
                has_season_dir = True
            for fname in files:
                if not fname.lower().endswith(instance.video_extensions):
                    continue
                if instance.ignore_samples and is_sample_file(fname):
                    continue
                total_video_files += 1
                if _EPISODE_FILE_RE.search(fname):
                    episode_files += 1
    except OSError:
        pass

    if arr_type == "radarr" and (has_season_dir or episode_files >= 2):
        return "Possible TV show inside Movies folder (contains season/episode files)"

    if arr_type == "sonarr" and match is None and not has_season_dir and episode_files == 0 and total_video_files == 1:
        return "Possible movie inside TV folder (single non-episode file, no TV match)"

    if match:
        genres = {str(g).strip().lower() for g in (match.get("genres") or []) if g}
        series_type = str(match.get("seriesType") or "").strip().lower()
        orig_lang_raw = match.get("originalLanguage")
        if isinstance(orig_lang_raw, dict):
            orig_lang = str(orig_lang_raw.get("name") or orig_lang_raw.get("code") or "").strip().lower()
        else:
            orig_lang = str(orig_lang_raw or "").strip().lower()
        is_japanese = orig_lang in ("japanese", "ja", "jpn")
        is_anime_meta = ("anime" in genres) or (series_type == "anime") or (is_japanese and "animation" in genres)
        is_animation_meta = ("animation" in genres) or is_anime_meta

        ctx = f"{arr_media_path} {library_label}".lower()
        if "anime" in ctx and (genres or orig_lang):
            if not is_anime_meta and (not is_japanese):
                return "Category mismatch: inside Anime folder, but metadata is not Anime/Japanese"
        elif ("live action" in ctx or "live-action" in ctx) and genres:
            if is_animation_meta:
                return "Category mismatch: Animation/Anime title detected inside Live Action folder"
        elif "western animation" in ctx and (genres or orig_lang):
            if is_anime_meta:
                return "Category mismatch: Anime/Japanese title detected inside Western Animation folder"

    return ""


def _inspect_media_files(local_media_dir: str, instance: InstanceConfig) -> dict[str, Any]:
    """Collect total video file size, file count, and detected quality for a media folder."""
    import os
    from app.scanner import is_sample_file

    total_bytes = 0
    file_count = 0
    names: list[str] = [Path(local_media_dir).name]
    try:
        for _root, _dirs, files in os.walk(local_media_dir):
            for fname in files:
                if not fname.lower().endswith(instance.video_extensions):
                    continue
                if instance.ignore_samples and is_sample_file(fname):
                    continue
                fpath = Path(_root) / fname
                try:
                    total_bytes += fpath.stat().st_size
                except OSError:
                    pass
                file_count += 1
                if len(names) < 8:
                    names.append(fname)
    except OSError:
        pass
    return {
        "size_bytes": total_bytes,
        "size_human": _format_bytes(total_bytes),
        "file_count": file_count,
        "quality": _detect_quality(names),
    }


_EDITION_NOISE_RE = re.compile(
    r"\b(?:extended|unrated|theatrical|director'?s?\s*cut|final\s*cut|ultimate\s*edition|"
    r"special\s*edition|collector'?s?\s*edition|imax|open\s*matte|remastered|restored|"
    r"criterion|uncut|hybrid|repack|proper|multi|dual\s*audio|dubbed|subbed|3d|h?sbs|ou|"
    r"4k|uhd|hdr10\+?|dv|dovi|dolby\s*vision|atmos|truehd|dts[\s-]*hd|ma|ddp\d[\d.]*|"
    r"x264|x265|h\.?264|h\.?265|hevc|av1|10bit|8bit|remux)\b.*",
    re.IGNORECASE,
)


def _count_distinct_movie_files(local_media_dir: str, instance: InstanceConfig) -> int:
    """Count genuinely different movies directly inside a folder (allowing multiple versions/editions of the same movie)."""
    from app.scanner import is_sample_file

    media_path = Path(local_media_dir)
    if not media_path.is_dir():
        return 0
    folder_title, folder_year = _parse_folder_title_year(media_path.name)
    distinct_keys: set[tuple[str, int | None]] = set()
    try:
        for child in media_path.iterdir():
            if not child.is_file():
                continue
            if child.suffix.lower() not in instance.video_extensions:
                continue
            if instance.ignore_samples and is_sample_file(child.name):
                continue
            raw_stem = STACKED_PART_RE.sub("", child.stem).strip()
            base_stem = _EDITION_NOISE_RE.sub("", raw_stem).strip()
            file_title, file_year = _parse_folder_title_year(base_stem)
            # If the file title matches the folder's movie title (with compatible or omitted year),
            # treat multiple qualities/editions (e.g. 4K Remux + 1080p, Theatrical + Unrated) as ONE movie.
            if (
                folder_title
                and file_title
                and (file_title == folder_title or file_title.startswith(folder_title + " "))
                and _year_compatible(folder_year, file_year)
            ):
                distinct_keys.add((folder_title, folder_year))
            else:
                distinct_keys.add((file_title or raw_stem.lower(), file_year))
    except OSError:
        return 0
    return len(distinct_keys)


def _clean_lookup_term(folder_name: str) -> str:
    cleaned = re.sub(r"[\[{].*?[\]}]", " ", folder_name)
    cleaned = cleaned.replace(".", " ").replace("_", " ")
    cleaned = RELEASE_NOISE_RE.sub("", cleaned)
    return " ".join(cleaned.split()).strip()


def _parse_folder_title_year(folder_name: str) -> tuple[str, int | None]:
    cleaned = _clean_lookup_term(folder_name)
    match = YEAR_RE.search(cleaned)
    year = int(match.group(1) or match.group(2)) if match else None
    title_part = YEAR_RE.sub("", cleaned)
    return _normalize_title(title_part), year


def _format_candidates(results: list[dict[str, Any]], arr_type: str, limit: int = 5) -> list[dict[str, Any]]:
    id_key = "tmdbId" if arr_type == "radarr" else "tvdbId"
    out: list[dict[str, Any]] = []
    seen: set[Any] = set()
    for item in results:
        ext_id = item.get(id_key)
        if ext_id is None or ext_id in seen:
            continue
        seen.add(ext_id)
        out.append(
            {
                "id": ext_id,
                "title": item.get("title", ""),
                "year": item.get("year"),
            }
        )
        if len(out) >= limit:
            break
    return out


def _year_compatible(target_year: int | None, item_year: Any) -> bool:
    if target_year is None or item_year is None:
        return True
    try:
        return abs(int(item_year) - target_year) <= 1
    except (TypeError, ValueError):
        return True


def _pick_best_match(
    folder_name: str, results: list[dict[str, Any]], arr_type: str
) -> tuple[dict[str, Any] | None, str, str | None]:
    """Return (match, confidence, skip_reason)."""
    if not results:
        return None, "", "No lookup results found"

    target_title, target_year = _parse_folder_title_year(folder_name)
    exact_matches: list[dict[str, Any]] = []
    year_matches: list[dict[str, Any]] = []
    year_mismatches: list[dict[str, Any]] = []

    for item in results:
        item_title = _normalize_title(_candidate_title(item))
        item_year = item.get("year")
        if item_title == target_title:
            if target_year is not None:
                if _year_compatible(target_year, item_year):
                    year_matches.append(item)
                else:
                    year_mismatches.append(item)
            else:
                exact_matches.append(item)

    if year_matches:
        exact_year = [m for m in year_matches if str(m.get("year")) == str(target_year)]
        return (exact_year or year_matches)[0], "title_year", None

    if target_year is not None and year_mismatches:
        years = ", ".join(str(m.get("year")) for m in year_mismatches if m.get("year"))
        return None, "", f"Year mismatch: folder has {target_year}, lookup returned {years or 'different year'}"

    if len(exact_matches) == 1:
        return exact_matches[0], "title_only", None

    if len(exact_matches) > 1:
        years = ", ".join(str(m.get("year")) for m in exact_matches[:4] if m.get("year"))
        return None, "", f"Multiple shows/movies share this title ({years or len(exact_matches)}) — pick the right one"

    # Folder named after one side of a "Main: Subtitle" lookup title, e.g. "Higehiro" or "Infinite Stratos"
    if len(target_title.replace(" ", "")) >= 3 and any(c.isalpha() for c in target_title):
        part_matches = [
            item
            for item in results
            if _year_compatible(target_year, item.get("year"))
            and target_title in {_normalize_title(p) for p in _candidate_title(item).split(":")}
        ]
        if len(part_matches) == 1:
            part = part_matches[0]
            conf = "title_year" if (target_year is not None and str(part.get("year")) == str(target_year)) else "title_only"
            return part, conf, None

    if len(results) == 1:
        only = results[0]
        only_title = _normalize_title(_candidate_title(only))
        only_year = only.get("year")
        if not _year_compatible(target_year, only_year):
            return None, "", f"Year mismatch: folder has {target_year}, candidate is {only_year}"
        if target_title and (target_title in only_title or only_title in target_title):
            conf = "title_year" if (target_year is not None and only_year is not None) else "title_only"
            return only, conf, None
        return None, "", f"Uncertain match: folder '{folder_name}' vs '{only.get('title')}'"

    return None, "", f"Ambiguous match ({len(results)} candidates) — pick the right one"


def _lookup_folder(
    client: ArrClient,
    folder_name: str,
    arr_type: str,
    plex_indexes: list[Any] | None = None,
) -> tuple[dict[str, Any] | None, str, str | None, list[dict[str, Any]]]:
    """Try explicit ID tag, then Plex-verified folder ID, then raw folder name, then cleaned release name."""
    id_term = _extract_id_lookup_term(folder_name, arr_type)
    if id_term:
        results = client.lookup_media(id_term)
        if results:
            return results[0], "exact_id", None, []

    # Plex-Assisted Matching: if a connected Plex server already matched this exact folder to a TMDB/TVDB ID, use it!
    if plex_indexes:
        prefix = "tmdb" if arr_type == "radarr" else "tvdb"
        for pidx in plex_indexes:
            found = pidx.lookup_id_by_folder(arr_type, folder_name)
            if found and found[0]:
                plex_results = client.lookup_media(f"{prefix}:{found[0]}")
                if plex_results:
                    return plex_results[0], "exact_id", None, []

    results = client.lookup_media(folder_name)
    match, conf, reason = _pick_best_match(folder_name, results, arr_type)
    if match:
        cands = _format_candidates(results, arr_type) if conf == "title_only" else []
        return match, conf, None, cands

    cleaned = _clean_lookup_term(folder_name)
    if cleaned and cleaned != folder_name:
        cleaned_results = client.lookup_media(cleaned)
        match2, conf2, reason2 = _pick_best_match(folder_name, cleaned_results, arr_type)
        if match2:
            cands2 = _format_candidates(cleaned_results, arr_type) if conf2 == "title_only" else []
            return match2, conf2, None, cands2
        if cleaned_results and not results:
            results = cleaned_results
            reason = reason2

    return None, "", reason, _format_candidates(results, arr_type)


def _resolve_quality_profile_id(
    client: ArrClient, requested: str | int | None
) -> int:
    profiles = client.get_quality_profiles()
    if not profiles:
        raise RuntimeError("No quality profiles found in Arr instance")
    if requested is None:
        return int(profiles[0]["id"])
    if isinstance(requested, int):
        for p in profiles:
            if int(p["id"]) == requested:
                return requested
        raise ValueError(f"Quality profile ID {requested} not found")
    requested_lower = requested.lower()
    for p in profiles:
        if str(p.get("name", "")).lower() == requested_lower:
            return int(p["id"])
    raise ValueError(f"Quality profile '{requested}' not found")


def _nesting_depth(arr_media_path: str, arr_base: str) -> int:
    rel = posixpath.relpath(arr_media_path, arr_base)
    if rel in (".", ""):
        return 0
    return len([part for part in rel.split("/") if part])


def _read_tag_file(tag_file: Path) -> list[str]:
    if not tag_file.is_file():
        return []
    tags: list[str] = []
    try:
        for raw_line in tag_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.split("#", 1)[0].strip()
            if not line:
                continue
            for part in line.split(","):
                label = normalize_tag_label(part)
                if label and label not in tags:
                    tags.append(label)
    except OSError:
        return []
    return tags


def collect_item_tags(
    local_media_dir: str,
    scan_base_resolved: str,
    instance: InstanceConfig,
    extra_tags: tuple[str, ...] = (),
) -> list[str]:
    """Collect normalized Arr tags from static config, library tags, parent category folders, and tag files."""
    labels: list[str] = []

    def add(raw: str) -> None:
        label = normalize_tag_label(raw)
        if label and label not in labels:
            labels.append(label)

    for t in instance.tags:
        add(t)
    for t in extra_tags:
        add(t)

    base_path = Path(scan_base_resolved)
    media_path = Path(local_media_dir).resolve()
    try:
        rel_parts = media_path.relative_to(base_path).parts
    except ValueError:
        rel_parts = ()

    # Parent category folders (all parts between scan_base and the media folder itself)
    category_parts = rel_parts[:-1] if len(rel_parts) > 1 else ()
    if instance.auto_tag_from_folders:
        for part in category_parts:
            add(part)

    # Walk ancestor directories from scan_base down to media_path reading tag_file_name
    if instance.tag_file_name:
        current = base_path
        for t in _read_tag_file(current / instance.tag_file_name):
            add(t)
        for part in rel_parts:
            current = current / part
            for t in _read_tag_file(current / instance.tag_file_name):
                add(t)

    return labels


def sync_instance(
    instance: InstanceConfig,
    dry_run: bool = False,
    request_timeout: int = 30,
    selected_paths: set[str] | None = None,
    library_filter: str | None = None,
    ignored_paths: set[str] | None = None,
    progress_cb: Any = None,
    cancel_event: Any = None,
    plex_indexes: list[Any] | None = None,
) -> SyncSummary:
    summary = SyncSummary(
        instance=instance.name,
        arr_type=instance.type,
        mode=instance.mode,
        dry_run=dry_run,
        scan_paths=[pm.scan_path for pm in instance.paths],
    )

    client = ArrClient(
        url=instance.url,
        api_key=instance.api_key,
        arr_type=instance.type,
        timeout=request_timeout,
    )

    status = client.get_status()
    logger.info(
        "[%s] Connected to %s v%s (scanning %d path(s), mode=%s, dry_run=%s)",
        instance.name,
        status.get("appName", instance.type),
        status.get("version", "unknown"),
        len(instance.paths),
        instance.mode,
        dry_run,
    )

    existing_root_objs = client.get_root_folders()
    existing_by_path = {
        normalize_arr_path(rf["path"]): rf for rf in existing_root_objs
    }
    summary.arr_roots = sorted(existing_by_path.keys())

    # Fetch existing media once across all scan paths for deduplication
    existing_media = client.get_existing_media()
    existing_by_media_path = {
        normalize_arr_path(m["path"]): m for m in existing_media if m.get("path")
    }
    id_key = "tmdbId" if instance.type == "radarr" else "tvdbId"
    existing_ids = {m[id_key] for m in existing_media if m.get(id_key) is not None}

    profile_id: int | None = None
    if instance.mode == "direct_import" or instance.auto_import:
        profile_id = _resolve_quality_profile_id(client, instance.quality_profile)

    tag_cache: dict[str, int] = {}
    if not dry_run and (instance.tags or instance.auto_tag_from_folders or instance.tag_file_name):
        try:
            tag_cache = {
                str(t.get("label", "")).lower(): int(t["id"])
                for t in client.get_tags()
                if t.get("label") and t.get("id") is not None
            }
        except requests.HTTPError:
            tag_cache = {}

    for mapping in instance.paths:
        if cancel_event is not None and cancel_event.is_set():
            break
        if library_filter and (mapping.library or instance.name).lower() != library_filter.lower():
            continue
        mapping_profile_id = profile_id
        if mapping.quality_profile is not None and (instance.mode == "direct_import" or instance.auto_import):
            mapping_profile_id = _resolve_quality_profile_id(client, mapping.quality_profile)
        _sync_single_path(
            client=client,
            instance=instance,
            mapping=mapping,
            existing_by_path=existing_by_path,
            existing_by_media_path=existing_by_media_path,
            existing_ids=existing_ids,
            profile_id=mapping_profile_id,
            tag_cache=tag_cache,
            selected_paths=selected_paths,
            ignored_paths=ignored_paths,
            dry_run=dry_run,
            summary=summary,
            progress_cb=progress_cb,
            cancel_event=cancel_event,
            plex_indexes=plex_indexes,
        )

    # Refresh final root list for status reporting
    if not dry_run:
        summary.arr_roots = sorted(
            normalize_arr_path(rf["path"]) for rf in client.get_root_folders()
        )

    logger.info(
        "[%s] Done (mode=%s): %d media folders found (%d imported, %d already in %s, %d skipped), "
        "%d root(s) added, %d error(s)",
        instance.name,
        instance.mode,
        summary.discovered_media,
        len(summary.imported_media),
        len(summary.already_in_arr),
        instance.type,
        len(summary.skipped_media),
        len(summary.added_roots),
        len(summary.errors),
    )
    return summary


def _sync_single_path(
    client: ArrClient,
    instance: InstanceConfig,
    mapping: PathMapping,
    existing_by_path: dict[str, dict[str, Any]],
    existing_by_media_path: dict[str, dict[str, Any]],
    existing_ids: set[Any],
    profile_id: int | None,
    tag_cache: dict[str, int],
    selected_paths: set[str] | None,
    ignored_paths: set[str] | None,
    dry_run: bool,
    summary: SyncSummary,
    progress_cb: Any = None,
    cancel_event: Any = None,
    plex_indexes: list[Any] | None = None,
) -> None:
    if cancel_event is not None and cancel_event.is_set():
        return
    logger.info(
        "[%s] Scanning %s -> %s",
        instance.name,
        mapping.scan_path,
        mapping.arr_path,
    )
    if progress_cb:
        progress_cb({
            "instance": instance.name,
            "library": mapping.library or instance.name,
            "phase": "walking",
            "current": 0,
            "total": 0,
            "item": mapping.scan_path,
            "log": f"[{instance.name}] Walking {mapping.scan_path}...",
        })

    scan = scan_library(
        scan_path=mapping.scan_path,
        arr_type=instance.type,
        video_extensions=instance.video_extensions,
        exclude_dirs=instance.exclude_dirs,
        ignore_samples=instance.ignore_samples,
    )
    summary.discovered_roots += len(scan.root_folders)
    summary.discovered_media += sum(len(v) for v in scan.media_folders.values())
    summary.loose_files.extend(scan.loose_files)

    if scan.loose_files:
        logger.warning(
            "[%s] Found %d loose video file(s) directly inside %s; "
            "Radarr/Sonarr require each movie/show in its own folder (use Manual Import for loose files).",
            instance.name,
            len(scan.loose_files),
            mapping.scan_path,
        )

    scan_base_resolved = str(Path(mapping.scan_path).resolve())
    arr_base = normalize_arr_path(mapping.arr_path)
    effective_root = normalize_arr_path(mapping.root_folder or mapping.arr_path)

    if instance.mode == "direct_import":
        if instance.ensure_base_root:
            if effective_root in existing_by_path:
                if effective_root not in summary.existing_roots:
                    summary.existing_roots.append(effective_root)
            elif dry_run:
                logger.info("[%s] [DRY RUN] Would ensure base root folder: %s", instance.name, effective_root)
                if effective_root not in summary.added_roots:
                    summary.added_roots.append(effective_root)
            else:
                try:
                    rf = client.add_root_folder(effective_root)
                    existing_by_path[effective_root] = rf
                    summary.added_roots.append(effective_root)
                    logger.info("[%s] Added base root folder: %s", instance.name, effective_root)
                except requests.HTTPError as exc:
                    msg = f"Failed to add base root folder '{effective_root}': {exc}"
                    logger.error("[%s] %s", instance.name, msg)
                    summary.errors.append(msg)

        assert profile_id is not None
        _auto_import_media(
            client=client,
            instance=instance,
            mapping=mapping,
            media_folders=scan.media_folders,
            scan_base_resolved=scan_base_resolved,
            fixed_root_folder=effective_root,
            existing_by_media_path=existing_by_media_path,
            existing_ids=existing_ids,
            profile_id=profile_id,
            tag_cache=tag_cache,
            selected_paths=selected_paths,
            ignored_paths=ignored_paths,
            dry_run=dry_run,
            summary=summary,
            progress_cb=progress_cb,
            cancel_event=cancel_event,
            plex_indexes=plex_indexes,
        )
    else:
        discovered_arr_roots: set[str] = set()
        for local_root in scan.root_folders:
            arr_root = normalize_arr_path(
                to_arr_path(local_root, scan_base_resolved, mapping.arr_path)
            )
            discovered_arr_roots.add(arr_root)

            if arr_root in existing_by_path:
                summary.existing_roots.append(arr_root)
                logger.debug("[%s] Root folder already registered: %s", instance.name, arr_root)
                continue

            if dry_run:
                logger.info("[%s] [DRY RUN] Would add root folder: %s", instance.name, arr_root)
                summary.added_roots.append(arr_root)
                continue

            try:
                rf = client.add_root_folder(arr_root)
                existing_by_path[arr_root] = rf
                summary.added_roots.append(arr_root)
                logger.info("[%s] Added root folder: %s", instance.name, arr_root)
            except requests.HTTPError as exc:
                msg = f"Failed to add root folder '{arr_root}': {exc}"
                logger.error("[%s] %s", instance.name, msg)
                summary.errors.append(msg)

        if instance.prune_empty_roots:
            _prune_empty_roots(
                client, instance, arr_base, existing_by_path, discovered_arr_roots, dry_run, summary
            )

        if instance.auto_import and profile_id is not None:
            _auto_import_media(
                client=client,
                instance=instance,
                mapping=mapping,
                media_folders=scan.media_folders,
                scan_base_resolved=scan_base_resolved,
                fixed_root_folder=None,
                existing_by_media_path=existing_by_media_path,
                existing_ids=existing_ids,
                profile_id=profile_id,
                tag_cache=tag_cache,
                selected_paths=selected_paths,
                ignored_paths=ignored_paths,
                dry_run=dry_run,
                summary=summary,
            )


def _prune_empty_roots(
    client: ArrClient,
    instance: InstanceConfig,
    arr_base: str,
    existing_by_path: dict[str, dict[str, Any]],
    discovered_arr_roots: set[str],
    dry_run: bool,
    summary: SyncSummary,
) -> None:
    existing_media = client.get_existing_media()
    in_use_roots = {
        normalize_arr_path(m.get("rootFolderPath", ""))
        for m in existing_media
        if m.get("rootFolderPath")
    }

    for rf_path, rf_obj in list(existing_by_path.items()):
        if not (rf_path == arr_base or rf_path.startswith(arr_base + "/")):
            continue
        if rf_path in discovered_arr_roots or rf_path in in_use_roots:
            continue
        if dry_run:
            logger.info("[%s] [DRY RUN] Would prune empty root folder: %s", instance.name, rf_path)
            summary.pruned_roots.append(rf_path)
            continue
        try:
            client.delete_root_folder(int(rf_obj["id"]))
            existing_by_path.pop(rf_path, None)
            summary.pruned_roots.append(rf_path)
            logger.info("[%s] Pruned empty root folder: %s", instance.name, rf_path)
        except requests.HTTPError as exc:
            msg = f"Failed to prune root folder '{rf_path}': {exc}"
            logger.error("[%s] %s", instance.name, msg)
            summary.errors.append(msg)


def _auto_import_media(
    client: ArrClient,
    instance: InstanceConfig,
    mapping: PathMapping,
    media_folders: dict[str, list[str]],
    scan_base_resolved: str,
    fixed_root_folder: str | None,
    existing_by_media_path: dict[str, dict[str, Any]],
    existing_ids: set[Any],
    profile_id: int,
    tag_cache: dict[str, int],
    selected_paths: set[str] | None,
    ignored_paths: set[str] | None,
    dry_run: bool,
    summary: SyncSummary,
    progress_cb: Any = None,
    cancel_event: Any = None,
    plex_indexes: list[Any] | None = None,
) -> None:
    id_key = "tmdbId" if instance.type == "radarr" else "tvdbId"
    arr_base = normalize_arr_path(mapping.arr_path)
    library_label = mapping.library or instance.name
    total_dirs = sum(len(v) for v in media_folders.values())
    done_dirs = 0
    if progress_cb:
        progress_cb({
            "instance": instance.name,
            "library": library_label,
            "phase": "matching",
            "current": 0,
            "total": total_dirs,
            "item": mapping.scan_path,
            "log": f"[{instance.name}] Found {total_dirs} folder(s) in {library_label} ({mapping.scan_path}); matching...",
        })

    for local_root, local_media_dirs in media_folders.items():
        if cancel_event is not None and cancel_event.is_set():
            return
        arr_root = (
            fixed_root_folder
            if fixed_root_folder is not None
            else normalize_arr_path(to_arr_path(local_root, scan_base_resolved, mapping.arr_path))
        )
        for local_media_dir in local_media_dirs:
            if cancel_event is not None and cancel_event.is_set():
                return
            done_dirs += 1
            arr_media_path = normalize_arr_path(
                to_arr_path(local_media_dir, scan_base_resolved, mapping.arr_path)
            )
            if ignored_paths and arr_media_path in ignored_paths:
                continue
            folder_name = posixpath.basename(arr_media_path)
            if progress_cb:
                progress_cb({
                    "instance": instance.name,
                    "library": library_label,
                    "phase": "matching",
                    "current": done_dirs,
                    "total": total_dirs,
                    "item": folder_name,
                    "summary": summary,
                })
            depth = _nesting_depth(arr_media_path, arr_root)
            item_tags = collect_item_tags(
                local_media_dir, scan_base_resolved, instance, extra_tags=mapping.tags
            )
            media_meta = _inspect_media_files(local_media_dir, instance)

            if arr_media_path in existing_by_media_path:
                existing_obj = existing_by_media_path[arr_media_path]
                file_health = _extract_arr_file_health(existing_obj, instance.type)
                summary.already_in_arr.append(arr_media_path)
                summary.items.append(
                    {
                        "folder_name": folder_name, "library": library_label, **media_meta,
                        **file_health,
                        "arr_path": arr_media_path,
                        "root_folder": arr_root,
                        "depth": depth,
                        "title": existing_obj.get("title", folder_name),
                        "year": existing_obj.get("year"),
                        "external_id": existing_obj.get(id_key),
                        "id_key": id_key,
                        "tags": item_tags,
                        "status": "already_in_arr",
                    }
                )
                continue

            if instance.type == "radarr":
                movie_file_count = _count_distinct_movie_files(local_media_dir, instance)
                if movie_file_count >= 2:
                    reason = (
                        f"Contains {movie_file_count} separate movie files directly in one folder "
                        "— Radarr requires each movie in its own subfolder."
                    )
                    logger.warning("[%s] Skipping '%s': %s", instance.name, arr_media_path, reason)
                    summary.skipped_media.append(arr_media_path)
                    summary.items.append(
                        {
                            "folder_name": folder_name, "library": library_label, **media_meta,
                            "arr_path": arr_media_path,
                            "root_folder": arr_root,
                            "depth": depth,
                            "title": None,
                            "year": None,
                            "external_id": None,
                            "id_key": id_key,
                            "tags": item_tags,
                            "reason": reason,
                            "status": "skipped",
                        }
                    )
                    continue

            extras_info = _classify_extras_folder(
                local_media_dir=local_media_dir,
                arr_media_path=arr_media_path,
                scan_root=arr_root,
                folder_name=folder_name,
            )
            if extras_info is not None:
                extras_kind, extras_hint = extras_info
                logger.info("[%s] Classified extras/specials folder '%s' (%s)", instance.name, arr_media_path, extras_kind)
                summary.skipped_media.append(arr_media_path)
                summary.items.append(
                    {
                        "folder_name": folder_name, "library": library_label, **media_meta,
                        "arr_path": arr_media_path,
                        "root_folder": arr_root,
                        "depth": depth,
                        "title": folder_name,
                        "year": None,
                        "external_id": None,
                        "id_key": id_key,
                        "tags": item_tags,
                        "match_confidence": "",
                        "candidates": [],
                        "extras_kind": extras_kind,
                        "extras_hint": extras_hint,
                        "reason": extras_hint,
                        "status": "extras",
                    }
                )
                continue

            try:
                match, match_conf, skip_reason, candidates = _lookup_folder(
                    client, folder_name, instance.type, plex_indexes=plex_indexes
                )
                misplaced = _detect_misplaced_warning(
                    local_media_dir=local_media_dir,
                    arr_media_path=arr_media_path,
                    library_label=library_label,
                    arr_type=instance.type,
                    instance=instance,
                    match=match,
                )
                if not match:
                    logger.warning(
                        "[%s] %s for '%s' (%d candidates) — skipping import",
                        instance.name,
                        skip_reason or "Ambiguous or no match",
                        arr_media_path,
                        len(candidates),
                    )
                    summary.skipped_media.append(arr_media_path)
                    summary.items.append(
                        {
                            "folder_name": folder_name, "library": library_label, **media_meta,
                            "arr_path": arr_media_path,
                            "root_folder": arr_root,
                            "depth": depth,
                            "title": None,
                            "year": None,
                            "external_id": None,
                            "id_key": id_key,
                            "tags": item_tags,
                            "match_confidence": "",
                            "candidates": candidates,
                            "reason": skip_reason,
                            "misplaced_warning": misplaced,
                            "status": "skipped",
                        }
                    )
                    continue

                if match.get(id_key) in existing_ids:
                    logger.info(
                        "[%s] Already in %s by %s=%s: '%s' — skipping",
                        instance.name,
                        instance.type,
                        id_key,
                        match.get(id_key),
                        arr_media_path,
                    )
                    summary.already_in_arr.append(arr_media_path)
                    summary.items.append(
                        {
                            "folder_name": folder_name, "library": library_label, **media_meta,
                            "arr_path": arr_media_path,
                            "root_folder": arr_root,
                            "depth": depth,
                            "title": match.get("title"),
                            "year": match.get("year"),
                            "external_id": match.get(id_key),
                            "id_key": id_key,
                            "tags": item_tags,
                            "status": "already_in_arr",
                        }
                    )
                    continue

                if dry_run or (selected_paths is not None and arr_media_path not in selected_paths):
                    if dry_run:
                        logger.info(
                            "[%s] [DRY RUN] Would import '%s' as '%s' (%s=%s, root=%s, tags=%s)",
                            instance.name,
                            arr_media_path,
                            match.get("title"),
                            id_key,
                            match.get(id_key),
                            arr_root,
                            item_tags,
                        )
                        summary.imported_media.append(arr_media_path)
                        existing_ids.add(match.get(id_key))
                    summary.items.append(
                        {
                            "folder_name": folder_name, "library": library_label, **media_meta,
                            "arr_path": arr_media_path,
                            "root_folder": arr_root,
                            "depth": depth,
                            "title": match.get("title"),
                            "year": match.get("year"),
                            "external_id": match.get(id_key),
                            "id_key": id_key,
                            "tags": item_tags,
                            "match_confidence": match_conf,
                            "candidates": candidates,
                            "misplaced_warning": misplaced,
                            "status": "would_import",
                        }
                    )
                    continue

                tag_ids = client.ensure_tags(item_tags, tag_cache=tag_cache) if item_tags else []
                if instance.type == "radarr":
                    client.add_movie(
                        lookup_item=match,
                        path=arr_media_path,
                        root_folder_path=arr_root,
                        quality_profile_id=profile_id,
                        monitored=instance.monitored,
                        search_on_add=instance.search_on_add,
                        tags=tag_ids,
                    )
                else:
                    client.add_series(
                        lookup_item=match,
                        path=arr_media_path,
                        root_folder_path=arr_root,
                        quality_profile_id=profile_id,
                        monitored=instance.monitored,
                        search_on_add=instance.search_on_add,
                        tags=tag_ids,
                    )
                summary.imported_media.append(arr_media_path)
                existing_ids.add(match.get(id_key))
                existing_by_media_path[arr_media_path] = match
                summary.items.append(
                    {
                        "folder_name": folder_name, "library": library_label, **media_meta,
                        "arr_path": arr_media_path,
                        "root_folder": arr_root,
                        "depth": depth,
                        "title": match.get("title"),
                        "year": match.get("year"),
                        "external_id": match.get(id_key),
                        "id_key": id_key,
                        "tags": item_tags,
                        "match_confidence": match_conf,
                        "status": "imported",
                    }
                )
                logger.info(
                    "[%s] Imported '%s' as '%s' (%s=%s, tags=%s)",
                    instance.name,
                    arr_media_path,
                    match.get("title"),
                    id_key,
                    match.get(id_key),
                    item_tags,
                )
            except requests.RequestException as exc:
                msg = f"Failed to import '{arr_media_path}': {exc}"
                logger.error("[%s] %s", instance.name, msg)
                summary.errors.append(msg)


def import_single_item(
    instance: InstanceConfig,
    arr_path: str,
    root_folder: str,
    external_id: str,
    tags: list[str] | None = None,
    request_timeout: int = 30,
) -> dict[str, Any]:
    """Manually match and import a single skipped folder using an explicit TMDB/TVDB/IMDb ID."""
    client = ArrClient(
        url=instance.url,
        api_key=instance.api_key,
        arr_type=instance.type,
        timeout=request_timeout,
    )
    cleaned_id = external_id.strip()
    if ":" not in cleaned_id:
        prefix = "imdb" if cleaned_id.lower().startswith("tt") else ("tmdb" if instance.type == "radarr" else "tvdb")
        lookup_term = f"{prefix}:{cleaned_id}"
    else:
        lookup_term = cleaned_id

    results = client.lookup_media(lookup_term)
    if not results:
        raise ValueError(f"No {instance.type} match found for '{lookup_term}'")

    match = results[0]
    id_key = "tmdbId" if instance.type == "radarr" else "tvdbId"
    match_ext_id = match.get(id_key)
    norm_path = normalize_arr_path(arr_path)
    norm_root = normalize_arr_path(root_folder) if root_folder else ""

    # Detect if this TMDB/TVDB ID is already in Radarr/Sonarr
    if match_ext_id is not None:
        try:
            for ex in client.get_existing_media():
                if ex.get(id_key) == match_ext_id:
                    ex_path = normalize_arr_path(str(ex.get("path", "")))
                    if ex_path.rstrip("/").lower() == norm_path.rstrip("/").lower():
                        return {
                            "already_tracked": True,
                            "title": ex.get("title") or match.get("title"),
                            "year": ex.get("year") or match.get("year"),
                            "external_id": match_ext_id,
                            "arr_path": norm_path,
                            "root_folder": norm_root,
                        }
                    return {
                        "duplicate": True,
                        "existing_id": ex.get("id"),
                        "existing_title": ex.get("title") or match.get("title"),
                        "existing_year": ex.get("year") or match.get("year"),
                        "existing_path": ex_path,
                        "external_id": match_ext_id,
                        "arr_path": norm_path,
                        "root_folder": norm_root,
                    }
        except Exception:
            pass

    profile_id = _resolve_quality_profile_id(client, instance.quality_profile)
    tag_ids = client.ensure_tags(tags or []) if tags else []
    try:
        arr_roots = [normalize_arr_path(rf["path"]) for rf in client.get_root_folders() if rf.get("path")]
    except Exception:
        arr_roots = []
    if arr_roots and (not norm_root or norm_root not in arr_roots):
        matching = [r for r in arr_roots if norm_path == r or norm_path.startswith(r.rstrip("/") + "/")]
        if matching:
            norm_root = max(matching, key=len)
        elif not norm_root:
            norm_root = arr_roots[0]

    if instance.type == "radarr":
        client.add_movie(
            lookup_item=match,
            path=norm_path,
            root_folder_path=norm_root,
            quality_profile_id=profile_id,
            monitored=instance.monitored,
            search_on_add=instance.search_on_add,
            tags=tag_ids,
        )
    else:
        client.add_series(
            lookup_item=match,
            path=norm_path,
            root_folder_path=norm_root,
            quality_profile_id=profile_id,
            monitored=instance.monitored,
            search_on_add=instance.search_on_add,
            tags=tag_ids,
        )
    id_key = "tmdbId" if instance.type == "radarr" else "tvdbId"
    return {
        "title": match.get("title"),
        "year": match.get("year"),
        "external_id": match.get(id_key),
        "arr_path": norm_path,
        "root_folder": norm_root,
        "tags": tags or [],
    }


def remove_single_item(
    instance: InstanceConfig,
    arr_path: str,
    request_timeout: int = 30,
) -> dict[str, Any]:
    """Unregister a single movie or series from Radarr/Sonarr (deleteFiles=false)."""
    client = ArrClient(
        url=instance.url,
        api_key=instance.api_key,
        arr_type=instance.type,
        timeout=request_timeout,
    )
    norm_path = normalize_arr_path(arr_path)
    items = client.get_existing_media()
    target = next(
        (m for m in items if m.get("path") and normalize_arr_path(m["path"]) == norm_path),
        None,
    )
    if target is None:
        return {"removed": False, "arr_path": norm_path, "reason": "Not currently in Arr"}
    arr_id = int(target["id"])
    if instance.type == "radarr":
        client.delete_movie(arr_id)
    else:
        client.delete_series(arr_id)
    return {
        "removed": True,
        "arr_id": arr_id,
        "title": target.get("title", ""),
        "arr_path": norm_path,
    }
