from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import signal
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import parse_qs, urlparse

from app import __version__
from app.arr_client import ArrClient
from app.plex_client import PlexClient
from app.config import (
    AppConfig,
    DEFAULT_EXCLUDE_DIRS,
    DEFAULT_VIDEO_EXTS,
    InstanceConfig,
    PathMapping,
    PlexServerConfig,
    load_config,
    save_config,
)
from app.scanner import is_ignored_dir, is_movie_subfolder, is_sample_file, is_series_subfolder
from app.sync import import_single_item, remove_single_item, sync_instance
from app.ui import UI_HTML

logger = logging.getLogger("recursivarr")

SYSTEM_ROOT_SKIP = frozenset(
    {
        "bin", "boot", "dev", "etc", "lib", "lib64", "proc", "root",
        "run", "sbin", "src", "srv", "sys", "tmp", "usr", "var",
    }
)


def browse_directory(target: str) -> dict[str, Any]:
    """List subdirectories inside the container for the Web UI folder picker."""
    raw = (target or "/").strip() or "/"
    p = Path(raw)
    if not p.is_absolute():
        p = Path("/") / p
    if not p.exists() or not p.is_dir():
        raise ValueError(f"Directory not found inside container: {raw}")

    entries: list[dict[str, Any]] = []
    try:
        for child in sorted(p.iterdir(), key=lambda c: c.name.lower()):
            if not child.is_dir():
                continue
            if str(p) == "/" and child.name in SYSTEM_ROOT_SKIP:
                continue
            if child.name.startswith("."):
                continue
            entries.append(
                {
                    "name": child.name,
                    "path": str(child),
                    "has_tag_file": (child / ".recursivarr-tags").is_file(),
                }
            )
    except PermissionError as exc:
        raise ValueError(f"Permission denied reading {raw}: {exc}") from exc

    parent = str(p.parent) if str(p) != "/" else None
    return {"path": str(p), "parent": parent, "directories": entries}


def suggest_libraries(base_path: str) -> dict[str, Any]:
    """Inspect a mounted media root 1-2 levels deep and suggest Plex-style libraries."""
    base = Path(base_path or "/").resolve()
    if not base.exists() or not base.is_dir():
        return {"base_path": str(base), "suggestions": [], "error": f"Path not found: {base}"}

    skip = {"@eadir", "#recycle", "$recycle.bin", ".recycle", "lost+found", ".stfolder", "__macosx"}
    suggestions: list[dict[str, Any]] = []

    def _title(name: str) -> str:
        return " ".join(w.capitalize() for w in name.replace("_", " ").replace("-", " ").split())

    def _tag(name: str) -> str:
        return name.strip().lower().replace(" ", "-").replace("_", "-")

    top_dirs = sorted(
        [d for d in base.iterdir() if d.is_dir() and not d.name.startswith(".") and d.name.lower() not in skip],
        key=lambda p: p.name.lower(),
    )
    for d in top_dirs[:20]:
        sub_dirs = sorted(
            [s for s in d.iterdir() if s.is_dir() and not s.name.startswith(".") and s.name.lower() not in skip],
            key=lambda p: p.name.lower(),
        )
        has_direct_video = any(
            f.is_file() and f.suffix.lower() in (".mkv", ".mp4", ".avi", ".mov", ".m4v", ".ts")
            for f in d.iterdir()
        )
        if not has_direct_video and 1 <= len(sub_dirs) <= 5 and d.name.lower() in ("animation", "animated", "anime", "4k", "collections"):
            for s in sub_dirs:
                suggestions.append(
                    {
                        "library": _title(s.name),
                        "scan_path": str(s),
                        "arr_path": str(s),
                        "root_folder": str(base),
                        "tags": [_tag(s.name)],
                    }
                )
        else:
            suggestions.append(
                {
                    "library": _title(d.name),
                    "scan_path": str(d),
                    "arr_path": str(d),
                    "root_folder": str(base),
                    "tags": [_tag(d.name)],
                }
            )
    return {"base_path": str(base), "suggestions": suggestions}


def list_mounted_paths(root_dir: str = "/", max_depth: int = 2) -> dict[str, Any]:
    """Discover non-system mounted directories inside the container (up to max_depth)."""
    base = Path(root_dir)
    skip_top = SYSTEM_ROOT_SKIP | {"config", "app", "tests", "home", "mnt", "opt", "media_tmp"}
    skip_sub = {"@eadir", "#recycle", "$recycle.bin", ".recycle", "lost+found", ".stfolder", "__macosx"}
    roots: list[str] = []
    paths: list[str] = []

    if not base.exists() or not base.is_dir():
        return {"roots": [], "paths": []}

    def _walk(cur: Path, depth: int) -> None:
        if depth > max_depth or len(paths) >= 200:
            return
        try:
            children = sorted(
                [c for c in cur.iterdir() if c.is_dir() and not c.name.startswith(".") and c.name.lower() not in skip_sub],
                key=lambda p: p.name.lower(),
            )
        except OSError:
            return
        for child in children:
            paths.append(str(child))
            if depth < max_depth:
                _walk(child, depth + 1)

    try:
        top_children = sorted(
            [c for c in base.iterdir() if c.is_dir() and not c.name.startswith(".")],
            key=lambda p: p.name.lower(),
        )
    except OSError:
        top_children = []

    for child in top_children:
        if str(base) == "/" and child.name.lower() in skip_top:
            continue
        roots.append(str(child))
        paths.append(str(child))
        _walk(child, 1)

    return {"roots": roots, "paths": paths}


def simulate_paths(paths: list[str], base_path: str, arr_type: str) -> dict[str, Any]:
    """Run Recursivarr's folder-resolution logic on an arbitrary list of virtual paths."""
    base = PurePosixPath(base_path.rstrip("/") or "/")
    is_sub = is_movie_subfolder if arr_type == "radarr" else is_series_subfolder
    discovered: dict[str, str] = {}
    loose_files: list[str] = []

    for raw in paths:
        cleaned = raw.strip().replace("\\", "/")
        if not cleaned:
            continue
        p = PurePosixPath(cleaned)
        if any(is_ignored_dir(part, DEFAULT_EXCLUDE_DIRS) for part in p.parts[1:]):
            continue

        if p.name.lower().endswith(DEFAULT_VIDEO_EXTS):
            if is_sample_file(p.name):
                continue
            current = p.parent
        else:
            current = p

        while current != base and current != current.parent and is_sub(current.name):
            current = current.parent

        if current == base:
            loose_files.append(str(p))
            continue

        try:
            current.relative_to(base)
        except ValueError:
            continue

        discovered[str(current)] = current.name

    return {
        "base_path": str(base),
        "arr_type": arr_type,
        "discovered": [
            {"path": path, "folder_name": name}
            for path, name in sorted(discovered.items())
        ],
        "loose_files": sorted(loose_files),
    }


class ScannerRunner:
    def __init__(self, config: AppConfig, config_file: str | None = None) -> None:
        self.config = config
        self.config_file = config_file
        self._lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._trigger_event = threading.Event()
        self._pending_dry_run: bool | None = None
        self._pending_selected: dict[str, set[str]] | None = None
        self._pending_library: str | None = None
        self._cancel_event = threading.Event()
        self.last_run_at: str | None = None
        self.next_run_at: str | None = None
        self.last_results: list[dict[str, Any]] = []
        self.is_scanning: bool = False
        self.scan_progress: dict[str, Any] | None = None
        self.scan_progress_by_instance: dict[str, dict[str, Any]] = {}
        self._live_summaries: dict[str, Any] = {}
        self.activity_log: list[dict[str, str]] = []
        self._reschedule_only: bool = False
        self._once_mode: bool = False
        self._folder_snapshot: dict[str, set[str]] | None = None
        self._load_scan_cache()

    def _cache_path(self) -> Path:
        cfg_path = Path(self.config_file or os.environ.get("CONFIG_FILE", "/config/config.yml"))
        return cfg_path.parent / "scan_cache.json"

    def _load_scan_cache(self) -> None:
        cp = self._cache_path()
        if not cp.is_file():
            return
        try:
            data = json.loads(cp.read_text(encoding="utf-8"))
            if isinstance(data.get("last_results"), list):
                self.last_results = data["last_results"]
            if data.get("last_run_at"):
                self.last_run_at = str(data["last_run_at"])
            if isinstance(data.get("activity_log"), list):
                self.activity_log = data["activity_log"][-30:]
            logger.info("Loaded cached scan results (%d instance(s)) from %s", len(self.last_results), cp)
        except Exception as exc:
            logger.warning("Could not load scan cache %s: %s", cp, exc)

    def _save_scan_cache(self) -> None:
        cp = self._cache_path()
        try:
            cp.parent.mkdir(parents=True, exist_ok=True)
            tmp = cp.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(
                    {
                        "last_run_at": self.last_run_at,
                        "last_results": self.last_results,
                        "activity_log": self.activity_log[-30:],
                    }
                ),
                encoding="utf-8",
            )
            os.replace(tmp, cp)
        except Exception as exc:
            logger.warning("Could not save scan cache %s: %s", cp, exc)

    def _snapshot_folders(self) -> dict[str, set[str]]:
        """Lightweight per-library snapshot of subdirectories under configured scan paths for Auto-Watch."""
        by_lib: dict[str, set[str]] = {}
        for inst in self.config.instances:
            for pm in inst.paths:
                lib = pm.library or inst.name
                base = pm.scan_path
                if not os.path.isdir(base):
                    continue
                bucket = by_lib.setdefault(lib, set())
                try:
                    for root, dirs, _files in os.walk(base):
                        dirs[:] = [
                            d for d in dirs
                            if not d.startswith(".") and d.lower() not in ("_unpack", "_failed", "_inter", "@eadir", "#recycle")
                        ]
                        bucket.add(root)
                except OSError:
                    continue
        return by_lib

    def _compute_next_run(self, now: datetime | None = None) -> datetime | None:
        import calendar
        now_local = now or datetime.now().astimezone()
        mode = (self.config.schedule_mode or "interval").lower()
        if mode == "off":
            return None
        if mode == "interval":
            mins = int(self.config.scan_interval_minutes or 0)
            if mins <= 0:
                return None
            return now_local + timedelta(minutes=mins)

        try:
            hh_s, mm_s = (self.config.schedule_time or "03:00").split(":", 1)
            hh, mm = max(0, min(23, int(hh_s))), max(0, min(59, int(mm_s)))
        except Exception:
            hh, mm = 3, 0

        if mode == "daily":
            cand = now_local.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if cand <= now_local:
                cand += timedelta(days=1)
            return cand

        if mode == "weekly":
            days = sorted({int(d) for d in (self.config.schedule_days or []) if 0 <= int(d) <= 6})
            if not days:
                return None
            for offset in range(0, 8):
                cand = (now_local + timedelta(days=offset)).replace(hour=hh, minute=mm, second=0, microsecond=0)
                if cand.weekday() in days and cand > now_local:
                    return cand
            return None

        if mode == "monthly":
            dom = max(1, min(31, int(self.config.schedule_day_of_month or 1)))
            y, m = now_local.year, now_local.month
            for _ in range(0, 14):
                last_day = calendar.monthrange(y, m)[1]
                cand = now_local.replace(year=y, month=m, day=min(dom, last_day), hour=hh, minute=mm, second=0, microsecond=0)
                if cand > now_local:
                    return cand
                m += 1
                if m > 12:
                    m = 1
                    y += 1
            return None

        if mode == "once":
            ds = (self.config.schedule_date or "").strip()
            if not ds:
                return None
            try:
                y, m, d = (int(x) for x in ds.split("-"))
                cand = now_local.replace(year=y, month=m, day=d, hour=hh, minute=mm, second=0, microsecond=0)
                return cand if cand > now_local else None
            except Exception:
                return None

        return None

    def _log_event(self, level: str, message: str) -> None:
        self.activity_log.append(
            {
                "at": datetime.now(timezone.utc).isoformat(),
                "level": level,
                "message": message,
            }
        )
        if len(self.activity_log) > 30:
            self.activity_log = self.activity_log[-30:]

    def run_once(
        self,
        dry_run_override: bool | None = None,
        selected_by_instance: dict[str, set[str]] | None = None,
        library_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        if not self.config.instances:
            return []
        if not self._lock.acquire(blocking=False):
            logger.info("Scan already in progress; skipping overlapping trigger.")
            return self.last_results

        self._cancel_event.clear()
        effective_dry_run = self.config.dry_run if dry_run_override is None else dry_run_override
        all_instances = list(self.config.instances)
        if library_filter:
            lf_low = library_filter.strip().lower()
            instances = [
                inst for inst in all_instances
                if any((pm.library or inst.name).lower() == lf_low for pm in inst.paths)
            ] or all_instances
        else:
            instances = all_instances
        self.is_scanning = True
        with self._state_lock:
            self._live_summaries = {}
            self.scan_progress_by_instance = {
                inst.name: {
                    "instance": inst.name,
                    "arr_type": inst.type,
                    "library": library_filter or "",
                    "phase": "starting",
                    "current": 0,
                    "total": 0,
                    "item": "",
                }
                for inst in instances
            }
        self.scan_progress = {"phase": "starting", "current": 0, "total": 0, "item": "", "instance": "", "library": library_filter or ""}
        scope_msg = f"library '{library_filter}'" if library_filter else f"{len(instances)} app(s)"
        self._log_event(
            "info",
            f"Started {'Dry Run' if effective_dry_run else 'Live'} scan across {scope_msg}.",
        )

        def _on_progress(info: dict[str, Any]) -> None:
            inst_name = str(info.get("instance", ""))
            entry = {
                "instance": inst_name,
                "library": info.get("library", ""),
                "phase": info.get("phase", ""),
                "current": int(info.get("current", 0)),
                "total": int(info.get("total", 0)),
                "item": str(info.get("item", "")),
            }
            with self._state_lock:
                self.scan_progress = entry
                if inst_name:
                    prev = self.scan_progress_by_instance.get(inst_name, {})
                    entry["arr_type"] = prev.get("arr_type", "")
                    self.scan_progress_by_instance[inst_name] = entry
                    if info.get("summary") is not None:
                        self._live_summaries[inst_name] = info["summary"]
            if info.get("log"):
                self._log_event("info", str(info["log"]))

        plex_indexes_all: list[tuple[PlexServerConfig, Any]] = []
        for srv in self._active_plex_servers():
            try:
                pclient = PlexClient(srv.url, srv.token, timeout=min(self.config.request_timeout, 20))
                plex_indexes_all.append((srv, pclient.build_index()))
            except Exception as exc:
                logger.warning("Pre-scan Plex index skipped for '%s': %s", srv.name, exc)

        def _scan_one(instance: InstanceConfig) -> dict[str, Any]:
            try:
                sel = None
                if selected_by_instance is not None:
                    sel = selected_by_instance.get(instance.name, set())
                linked_plex = [idx for srv, idx in plex_indexes_all if srv.links_to(instance.name)]
                summary = sync_instance(
                    instance=instance,
                    dry_run=effective_dry_run,
                    request_timeout=self.config.request_timeout,
                    selected_paths=sel,
                    library_filter=library_filter,
                    ignored_paths=set(self.config.ignored_paths),
                    progress_cb=_on_progress,
                    cancel_event=self._cancel_event,
                    plex_indexes=linked_plex or None,
                )
                res_dict = summary.to_dict()
                with self._state_lock:
                    self._live_summaries[instance.name] = res_dict
                    self.scan_progress_by_instance[instance.name] = {
                        "instance": instance.name,
                        "arr_type": instance.type,
                        "library": "Done",
                        "phase": "done",
                        "current": res_dict.get("discovered_media", 0),
                        "total": res_dict.get("discovered_media", 0),
                        "item": "",
                    }
                if res_dict.get("errors"):
                    self._log_event(
                        "error",
                        f"[{instance.name}] Finished with {len(res_dict['errors'])} error(s): {res_dict['errors'][0]}",
                    )
                else:
                    self._log_event(
                        "ok",
                        f"[{instance.name}] Found {res_dict.get('discovered_media', 0)} item(s) "
                        f"({len(res_dict.get('imported_media', []))} ready/imported, "
                        f"{res_dict.get('already_in_arr_count', 0)} already in Arr, "
                        f"{len(res_dict.get('skipped_media', []))} skipped).",
                    )
                return res_dict
            except Exception as exc:
                logger.exception("[%s] Scan failed: %s", instance.name, exc)
                self._log_event("error", f"[{instance.name}] Scan failed: {exc}")
                err_dict = {
                    "instance": instance.name,
                    "arr_type": instance.type,
                    "mode": instance.mode,
                    "dry_run": effective_dry_run,
                    "scan_paths": [pm.scan_path for pm in instance.paths],
                    "errors": [str(exc)],
                }
                with self._state_lock:
                    self._live_summaries[instance.name] = err_dict
                    self.scan_progress_by_instance[instance.name] = {
                        "instance": instance.name,
                        "arr_type": instance.type,
                        "library": "Error",
                        "phase": "error",
                        "current": 0,
                        "total": 0,
                        "item": str(exc),
                    }
                return err_dict

        results: list[dict[str, Any]] = []
        try:
            if len(instances) <= 1:
                results = [_scan_one(inst) for inst in instances]
            else:
                with ThreadPoolExecutor(max_workers=min(4, len(instances))) as pool:
                    results = list(pool.map(_scan_one, instances))
            self.last_run_at = datetime.now(timezone.utc).isoformat()
            if self._cancel_event.is_set():
                self._log_event("warn", "Scan cancelled by user (partial results kept).")
            if library_filter and self.last_results:
                # Merge the rescanned library's items into existing results so other libraries stay visible
                by_name = {r.get("instance"): r for r in results}
                merged: list[dict[str, Any]] = []
                lf_low = library_filter.strip().lower()
                for prev in self.last_results:
                    inst_name = prev.get("instance")
                    if inst_name in by_name:
                        new_r = dict(by_name.pop(inst_name))
                        kept_items = [
                            it for it in prev.get("items", [])
                            if (it.get("library") or inst_name or "").lower() != lf_low
                        ]
                        new_r["items"] = kept_items + list(new_r.get("items", []))
                        new_r["discovered_media"] = len(new_r["items"])
                        merged.append(new_r)
                    else:
                        merged.append(prev)
                merged.extend(by_name.values())
                self._annotate_with_plex(merged, prebuilt_indexes=plex_indexes_all or None)
                self.last_results = merged
                self._save_scan_cache()
                return merged
            self._annotate_with_plex(results, prebuilt_indexes=plex_indexes_all or None)
            self.last_results = results
            self._save_scan_cache()
            return results
        finally:
            self.is_scanning = False
            self.scan_progress = None
            with self._state_lock:
                self.scan_progress_by_instance = {}
                self._live_summaries = {}
            self._lock.release()

    def upsert_instance(self, data: dict[str, Any]) -> tuple[InstanceConfig, bool]:
        name = str(data.get("name") or data.get("type") or "").strip()
        if not name:
            raise ValueError("Instance name is required")
        arr_type = str(data.get("type", "")).strip().lower()
        url = str(data.get("url", "")).strip()
        api_key = str(data.get("api_key", "")).strip()

        existing = next((i for i in self.config.instances if i.name.lower() == name.lower()), None)
        if not api_key and existing is not None:
            api_key = existing.api_key
        if not url or not api_key:
            raise ValueError("URL and API key are required")

        existing_by_scan: dict[str, PathMapping] = (
            {pm.scan_path.rstrip("/"): pm for pm in existing.paths} if existing is not None else {}
        )
        raw_paths = data.get("paths") or []
        mappings: list[PathMapping] = []
        if isinstance(raw_paths, list) and raw_paths:
            for entry in raw_paths:
                if isinstance(entry, str) and entry.strip():
                    sp = entry.strip()
                    prev = existing_by_scan.get(sp.rstrip("/"))
                    mappings.append(
                        PathMapping(
                            scan_path=sp,
                            arr_path=prev.arr_path if prev else sp,
                            library=prev.library if prev else "",
                            root_folder=prev.root_folder if prev else "",
                            quality_profile=prev.quality_profile if prev else None,
                            tags=prev.tags if prev else (),
                        )
                    )
                elif isinstance(entry, dict) and str(entry.get("scan_path", "")).strip():
                    sp = str(entry["scan_path"]).strip()
                    prev = existing_by_scan.get(sp.rstrip("/"))
                    ap = str(entry.get("arr_path") or sp).strip()
                    lib = str(entry.get("library", "")).strip() or (prev.library if prev and "library" not in entry else "")
                    rf = str(entry.get("root_folder", "")).strip() or (prev.root_folder if prev and "root_folder" not in entry else "")
                    qp_raw = entry.get("quality_profile")
                    qp: str | int | None = prev.quality_profile if (prev and "quality_profile" not in entry) else None
                    if qp_raw not in (None, ""):
                        s_qp = str(qp_raw).strip()
                        qp = int(s_qp) if s_qp.isdigit() else s_qp
                    if "tags" not in entry and prev:
                        p_tags = prev.tags
                    else:
                        raw_t = entry.get("tags") or ()
                        if isinstance(raw_t, str):
                            p_tags = tuple(t.strip() for t in raw_t.split(",") if t.strip())
                        else:
                            p_tags = tuple(str(t).strip() for t in raw_t if str(t).strip())
                    mappings.append(
                        PathMapping(
                            scan_path=sp,
                            arr_path=ap,
                            library=lib,
                            root_folder=rf,
                            quality_profile=qp,
                            tags=p_tags,
                        )
                    )

        scan_path_str = str(data.get("scan_path", "")).strip()
        arr_path_str = str(data.get("arr_path", "")).strip()

        raw_profile = data.get("quality_profile")
        quality_profile: str | int | None = None
        if raw_profile not in (None, ""):
            s = str(raw_profile).strip()
            quality_profile = int(s) if s.isdigit() else s

        raw_tags = data.get("tags")
        parsed_tags: tuple[str, ...] = ()
        if isinstance(raw_tags, list):
            parsed_tags = tuple(str(t).strip() for t in raw_tags if str(t).strip())
        elif isinstance(raw_tags, str):
            parsed_tags = tuple(t.strip() for t in raw_tags.split(",") if t.strip())

        inst = InstanceConfig(
            name=name,
            type=arr_type,  # type: ignore[arg-type]
            url=url,
            api_key=api_key,
            scan_path=scan_path_str,
            arr_path=arr_path_str,
            paths=mappings,
            mode=str(data.get("mode", "direct_import")).strip().lower(),  # type: ignore[arg-type]
            ensure_base_root=bool(data.get("ensure_base_root", True)),
            quality_profile=quality_profile,
            monitored=bool(data.get("monitored", True)),
            search_on_add=bool(data.get("search_on_add", False)),
            auto_tag_from_folders=bool(data.get("auto_tag_from_folders", False)),
            tag_file_name=str(data.get("tag_file_name", ".recursivarr-tags")).strip(),
            tags=parsed_tags,
        )

        self.config.instances = [
            i for i in self.config.instances if i.name.lower() != inst.name.lower()
        ]
        self.config.instances.append(inst)

        persisted = False
        try:
            save_config(self.config, config_file=self.config_file)
            persisted = True
        except OSError as exc:
            logger.warning("Could not persist config to disk (mount /config rw to persist): %s", exc)
        return inst, persisted

    def delete_instance(self, name: str) -> tuple[bool, bool]:
        before = len(self.config.instances)
        self.config.instances = [
            i for i in self.config.instances if i.name.lower() != name.lower()
        ]
        removed = len(self.config.instances) < before
        persisted = False
        if removed:
            try:
                save_config(self.config, config_file=self.config_file)
                persisted = True
            except OSError as exc:
                logger.warning("Could not persist config deletion: %s", exc)
        return removed, persisted

    def verify_library(self, data: dict[str, Any]) -> dict[str, Any]:
        instance_name = str(data.get("instance", "")).strip()
        inst = next((i for i in self.config.instances if i.name.lower() == instance_name.lower()), None)
        arr_url = str(data.get("url", "")).strip() or (inst.url if inst else "")
        arr_key = str(data.get("api_key", "")).strip() or (inst.api_key if inst else "")
        arr_type = str(data.get("type", "")).strip().lower() or (inst.type if inst else ("sonarr" if "sonarr" in instance_name.lower() else "radarr"))
        label = (inst.name if inst else instance_name or "ARR").upper()
        if not arr_url or not arr_key:
            raise ValueError(f"Instance '{instance_name}' not found and no URL/API key provided")
        sp = str(data.get("scan_path", "")).strip().rstrip("/")
        ap = str(data.get("arr_path", "")).strip().rstrip("/") or sp
        rf = str(data.get("root_folder", "")).strip().rstrip("/") or ap
        qp = str(data.get("quality_profile", "")).strip()

        checks: list[dict[str, str]] = []
        # 1. Scan Path inside Recursivarr
        if sp and os.path.isdir(sp):
            try:
                entries = [e for e in os.listdir(sp) if not e.startswith(".")]
                checks.append({"level": "ok", "text": f"Scan Path exists in Recursivarr: {sp} ({len(entries)} entries)"})
            except OSError as exc:
                checks.append({"level": "err", "text": f"Scan Path unreadable: {sp} ({exc})"})
        else:
            checks.append({"level": "err", "text": f"Scan Path does not exist inside Recursivarr: {sp or '(blank)'}"})

        # 2. Arr Path inside Arr Root Folder (and check for accidental duplicated suffix)
        if rf and ap and (ap == rf or ap.startswith(rf + "/")):
            ap_parts = [p.lower() for p in ap.split("/") if p]
            dup_suffix = False
            for k in (1, 2, 3):
                if len(ap_parts) >= 2 * k and ap_parts[-2 * k : -k] == ap_parts[-k:]:
                    dup_suffix = True
                    break
            if dup_suffix:
                checks.append({"level": "warn", "text": f"Arr Path looks like it has a duplicated folder suffix: {ap}"})
            else:
                checks.append({"level": "ok", "text": f"Arr Path ({ap}) is inside Root Folder ({rf})"})
        else:
            checks.append({"level": "err", "text": f"Arr Path ({ap or '(blank)'}) is NOT inside Root Folder ({rf or '(blank)'})"})

        # 3. Live check against Sonarr/Radarr root folders & quality profiles
        arr_roots: list[str] = []
        suggested_root = ""
        suggested_arr_path = ""
        try:
            client = ArrClient(arr_url, arr_key, arr_type, timeout=min(self.config.request_timeout, 15))
            rfs = client.get_root_folders()
            arr_roots = [str(r.get("path", "")).rstrip("/") for r in rfs if r.get("path")]
            if rf in arr_roots:
                checks.append({"level": "ok", "text": f"Root Folder '{rf}' exists in {label}"})
            elif arr_roots:
                checks.append({
                    "level": "err",
                    "text": f"Root Folder '{rf}' is NOT registered in {label} (registered: {', '.join(arr_roots)})",
                })
                # Suggest matching Arr root + Arr path without duplicating overlapping suffixes
                sp_parts = [p for p in sp.split("/") if p]
                if sp_parts:
                    sp_low = [p.lower() for p in sp_parts]
                    best_root = ""
                    best_arr_path = ""
                    best_overlap = 0
                    for r in arr_roots:
                        r_parts = [p for p in r.split("/") if p]
                        r_low = [p.lower() for p in r_parts]
                        # Find longest overlap where r_low ends with a prefix of sp_low
                        max_k = min(len(r_low), len(sp_low))
                        overlap = 0
                        for k in range(max_k, 0, -1):
                            if r_low[-k:] == sp_low[:k]:
                                overlap = k
                                break
                        if overlap > best_overlap:
                            best_overlap = overlap
                            best_root = r
                            rem = sp_parts[overlap:]
                            best_arr_path = f"{r}/{'/'.join(rem)}" if rem else r
                    if not best_root:
                        best_root = arr_roots[0]
                        rem = sp_parts[1:]
                        best_arr_path = f"{best_root}/{'/'.join(rem)}" if rem else best_root
                    suggested_root = best_root
                    suggested_arr_path = best_arr_path
            else:
                checks.append({"level": "warn", "text": f"No root folders registered in {label} yet"})

            if qp:
                profs = client.get_quality_profiles()
                p_names = {str(p.get("name", "")).lower(): str(p.get("name", "")) for p in profs}
                p_ids = {str(p.get("id", "")) for p in profs}
                if qp.lower() in p_names or qp in p_ids:
                    checks.append({"level": "ok", "text": f"Quality Profile '{qp}' exists in {label}"})
                else:
                    checks.append({"level": "err", "text": f"Quality Profile '{qp}' not found in {label}"})
        except Exception as exc:
            checks.append({"level": "err", "text": f"Could not reach {label} ({arr_url}): {exc}"})

        all_good = all(c["level"] == "ok" for c in checks)
        clean_url = arr_url.rstrip("/")
        return {
            "all_good": all_good,
            "checks": checks,
            "arr_roots": arr_roots,
            "suggested_root": suggested_root,
            "suggested_arr_path": suggested_arr_path,
            "arr_url": clean_url,
            "media_management_url": f"{clean_url}/settings/mediamanagement" if clean_url else "",
            "instance_label": label,
        }

    def rewrite_arr_paths(
        self,
        instance_name: str,
        old_prefix: str,
        new_prefix: str,
        new_root_folder: str = "",
        dry_run: bool = True,
    ) -> dict[str, Any]:
        inst = next((i for i in self.config.instances if i.name.lower() == instance_name.lower()), None)
        if inst is None:
            raise ValueError(f"Instance '{instance_name}' not found")
        old_p = old_prefix.strip().rstrip("/")
        new_p = new_prefix.strip().rstrip("/")
        new_rf = new_root_folder.strip().rstrip("/")
        if not old_p or not new_p:
            raise ValueError("Both old_prefix and new_prefix are required")
        if old_p == new_p:
            raise ValueError("old_prefix and new_prefix must be different")

        client = ArrClient(inst.url, inst.api_key, inst.type, timeout=self.config.request_timeout)
        all_items = client.get_existing_media()
        matches: list[tuple[dict[str, Any], str, str]] = []
        for item in all_items:
            cur = str(item.get("path", "")).rstrip("/")
            if cur == old_p or cur.startswith(old_p + "/"):
                updated_path = new_p + cur[len(old_p):]
                matches.append((item, cur, updated_path))

        changes = [
            {
                "id": item.get("id"),
                "title": str(item.get("title", "")),
                "from": old_path,
                "to": new_path,
            }
            for item, old_path, new_path in matches
        ]

        if dry_run:
            return {
                "instance": inst.name,
                "dry_run": True,
                "count": len(changes),
                "updated": 0,
                "changes": changes,
                "errors": [],
            }

        updated = 0
        errors: list[str] = []
        for item, old_path, new_path in matches:
            try:
                client.update_media_path(item, new_path, new_root_folder=new_rf or None)
                updated += 1
            except Exception as exc:
                errors.append(f"{item.get('title', old_path)}: {exc}")

        self._log_event(
            "info",
            f"[{inst.name}] Rewrote {updated}/{len(matches)} Arr path(s): {old_p} -> {new_p} (moveFiles=false)",
        )
        return {
            "instance": inst.name,
            "dry_run": False,
            "count": len(changes),
            "updated": updated,
            "changes": changes,
            "errors": errors,
        }

    def add_library_path(self, data: dict[str, Any]) -> tuple[InstanceConfig, bool]:
        instance_name = str(data.get("instance", "")).strip()
        inst = next((i for i in self.config.instances if i.name.lower() == instance_name.lower()), None)
        if inst is None:
            raise ValueError(f"Instance '{instance_name}' not found")
        sp = str(data.get("scan_path", "")).strip()
        if not sp:
            raise ValueError("scan_path is required")
        ap = str(data.get("arr_path") or sp).strip()
        lib = str(data.get("library", "")).strip()
        rf = str(data.get("root_folder", "")).strip()
        qp_raw = data.get("quality_profile")
        qp: str | int | None = None
        if qp_raw not in (None, ""):
            s_qp = str(qp_raw).strip()
            qp = int(s_qp) if s_qp.isdigit() else s_qp
        raw_t = data.get("tags") or ()
        if isinstance(raw_t, str):
            p_tags = tuple(t.strip() for t in raw_t.split(",") if t.strip())
        else:
            p_tags = tuple(str(t).strip() for t in raw_t if str(t).strip())

        pm = PathMapping(
            scan_path=sp,
            arr_path=ap,
            library=lib,
            root_folder=rf,
            quality_profile=qp,
            tags=p_tags,
        )
        # Replace existing mapping with same scan_path (or original_scan_path on rename) or append
        orig_sp = str(data.get("original_scan_path", "")).strip()
        replace_targets = {pm.scan_path}
        if orig_sp:
            replace_targets.add(orig_sp)
        inst.paths = [p for p in inst.paths if p.scan_path not in replace_targets]
        inst.paths.append(pm)
        persisted = False
        try:
            save_config(self.config, config_file=self.config_file)
            persisted = True
        except OSError as exc:
            logger.warning("Could not persist library update: %s", exc)
        return inst, persisted

    def remove_library_path(self, instance_name: str, scan_path: str) -> tuple[bool, bool]:
        inst = next((i for i in self.config.instances if i.name.lower() == instance_name.lower()), None)
        if inst is None:
            return False, False
        if len(inst.paths) <= 1:
            raise ValueError("An instance must keep at least one scan path")
        before = len(inst.paths)
        inst.paths = [p for p in inst.paths if p.scan_path != scan_path]
        removed = len(inst.paths) < before
        persisted = False
        if removed:
            try:
                save_config(self.config, config_file=self.config_file)
                persisted = True
            except OSError as exc:
                logger.warning("Could not persist library removal: %s", exc)
        return removed, persisted

    def run_manual_path(
        self, instance_name: str, scan_path: str, arr_path: str, dry_run: bool
    ) -> dict[str, Any]:
        base_inst = next(
            (i for i in self.config.instances if i.name.lower() == instance_name.lower()),
            None,
        )
        if base_inst is None:
            raise ValueError(f"Instance '{instance_name}' not found")
        temp_inst = InstanceConfig(
            name=base_inst.name,
            type=base_inst.type,
            url=base_inst.url,
            api_key=base_inst.api_key,
            paths=[PathMapping(scan_path=scan_path, arr_path=arr_path or scan_path)],
            mode=base_inst.mode,
            ensure_base_root=base_inst.ensure_base_root,
            quality_profile=base_inst.quality_profile,
            monitored=base_inst.monitored,
            search_on_add=base_inst.search_on_add,
            auto_tag_from_folders=base_inst.auto_tag_from_folders,
            tag_file_name=base_inst.tag_file_name,
            tags=base_inst.tags,
        )
        summary = sync_instance(
            instance=temp_inst,
            dry_run=dry_run,
            request_timeout=self.config.request_timeout,
        )
        return summary.to_dict()

    def lookup_media(self, instance_name: str, term: str) -> dict[str, Any]:
        inst = next(
            (i for i in self.config.instances if i.name.lower() == instance_name.lower()),
            None,
        )
        if inst is None:
            raise ValueError(f"Instance '{instance_name}' not found")
        clean_term = term.strip()
        if not clean_term:
            return {"arr_type": inst.type, "results": []}
        client = ArrClient(
            url=inst.url,
            api_key=inst.api_key,
            arr_type=inst.type,
            timeout=self.config.request_timeout,
        )
        raw = client.lookup_media(clean_term) or []
        id_field = "tmdbId" if inst.type == "radarr" else "tvdbId"
        results: list[dict[str, Any]] = []
        seen: set[int] = set()
        for item in raw:
            ext_id = item.get(id_field)
            if not ext_id or int(ext_id) in seen:
                continue
            seen.add(int(ext_id))
            poster = ""
            for img in item.get("images") or []:
                if isinstance(img, dict) and img.get("coverType") == "poster":
                    poster = str(img.get("remoteUrl") or img.get("url") or "")
                    break
            overview = str(item.get("overview") or "").strip()
            if len(overview) > 220:
                overview = overview[:217].rstrip() + "..."
            results.append(
                {
                    "id": int(ext_id),
                    "title": str(item.get("title") or ""),
                    "year": item.get("year"),
                    "overview": overview,
                    "status": str(item.get("status") or ""),
                    "network": str(item.get("network") or item.get("studio") or ""),
                    "poster": poster,
                }
            )
            if len(results) >= 15:
                break
        return {"arr_type": inst.type, "results": results}

    def fix_match(
        self,
        instance_name: str,
        arr_path: str,
        root_folder: str,
        external_id: str,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        inst = next(
            (i for i in self.config.instances if i.name.lower() == instance_name.lower()),
            None,
        )
        if inst is None:
            raise ValueError(f"Instance '{instance_name}' not found")
        res = import_single_item(
            instance=inst,
            arr_path=arr_path,
            root_folder=root_folder,
            external_id=external_id,
            tags=tags,
            request_timeout=self.config.request_timeout,
        )
        if res.get("duplicate"):
            return res
        # Update cached item status in last_results immediately
        new_status = "already_in_arr" if res.get("already_tracked") else "imported"
        for summary in self.last_results:
            if summary.get("instance", "").lower() == instance_name.lower():
                for item in summary.get("items", []):
                    if item.get("arr_path") == res["arr_path"]:
                        item["title"] = res["title"]
                        item["year"] = res["year"]
                        item["external_id"] = res["external_id"]
                        item["status"] = new_status
                        item["reason"] = ""
        self._save_scan_cache()
        return res

    def resolve_duplicate(
        self,
        instance_name: str,
        action: str,
        source_arr_path: str,
        existing_path: str,
        existing_id: int | None = None,
        root_folder: str = "",
        dry_run: bool = True,
    ) -> dict[str, Any]:
        inst = next((i for i in self.config.instances if i.name.lower() == instance_name.lower()), None)
        if inst is None:
            raise ValueError(f"Instance '{instance_name}' not found")

        if action == "switch_path":
            client = ArrClient(inst.url, inst.api_key, inst.type, timeout=self.config.request_timeout)
            all_items = client.get_existing_media()
            target = next(
                (x for x in all_items if (existing_id is not None and x.get("id") == existing_id) or str(x.get("path", "")).rstrip("/") == existing_path.rstrip("/")),
                None,
            )
            if target is None:
                raise ValueError(f"Existing Arr entry not found at '{existing_path}'")
            client.update_media_path(target, source_arr_path, new_root_folder=root_folder or None)
            for summary in self.last_results:
                if summary.get("instance", "").lower() == instance_name.lower():
                    for item in summary.get("items", []):
                        if item.get("arr_path") == source_arr_path:
                            item["status"] = "already_in_arr"
                            item["title"] = target.get("title") or item.get("title")
                            item["year"] = target.get("year") or item.get("year")
                            item["reason"] = ""
            self._log_event("info", f"[{inst.name}] Switched '{target.get('title')}' path -> {source_arr_path} (moveFiles=false)")
            return {"switched": True, "new_path": source_arr_path}

        # action == "merge": move files from duplicate folder into existing_path
        src_local = self._arr_to_local_path(inst, source_arr_path)
        dst_local = self._arr_to_local_path(inst, existing_path)
        if not os.path.isdir(src_local):
            raise ValueError(f"Source folder not found: {src_local}")
        files = [f for f in sorted(os.listdir(src_local)) if os.path.isfile(os.path.join(src_local, f))]
        read_only = not os.access(src_local, os.W_OK) or (os.path.isdir(dst_local) and not os.access(dst_local, os.W_OK))
        cmd_lines = [f'mv -n "{src_local}/{f}" "{dst_local}/{f}"' for f in files]
        cmd_lines.append(f'rmdir "{src_local}" 2>/dev/null || true')
        command = "\n".join(cmd_lines)
        if dry_run or read_only:
            return {
                "merged": False,
                "read_only": read_only,
                "count": len(files),
                "files": files,
                "source": src_local,
                "target": dst_local,
                "command": command,
            }
        os.makedirs(dst_local, exist_ok=True)
        moved = 0
        for f in files:
            src_f = os.path.join(src_local, f)
            dst_f = os.path.join(dst_local, f)
            if not os.path.exists(dst_f):
                shutil.move(src_f, dst_f)
                moved += 1
        try:
            if not os.listdir(src_local):
                os.rmdir(src_local)
        except OSError:
            pass
        # Drop merged folder from cached results
        for summary in self.last_results:
            if summary.get("instance", "").lower() == instance_name.lower():
                summary["items"] = [it for it in summary.get("items", []) if it.get("arr_path") != source_arr_path]
        self._log_event("info", f"[{inst.name}] Merged {moved} file(s) from {src_local} -> {dst_local}")
        return {"merged": True, "read_only": False, "moved": moved, "source": src_local, "target": dst_local}

    def _arr_to_local_path(self, inst: InstanceConfig, arr_path: str) -> str:
        ap = arr_path.rstrip("/")
        for pm in inst.paths:
            pm_ap = (pm.arr_path or pm.scan_path).rstrip("/")
            pm_sp = pm.scan_path.rstrip("/")
            if ap == pm_ap or ap.startswith(pm_ap + "/"):
                return pm_sp + ap[len(pm_ap):]
        return ap

    def _active_plex_servers(self) -> list[PlexServerConfig]:
        if self.config.plex_servers:
            return list(self.config.plex_servers)
        if self.config.plex_url and self.config.plex_token:
            return [PlexServerConfig(name="Plex", url=self.config.plex_url, token=self.config.plex_token)]
        return []

    def _annotate_with_plex(
        self,
        results: list[dict[str, Any]],
        prebuilt_indexes: list[tuple[PlexServerConfig, Any]] | None = None,
    ) -> dict[str, Any] | None:
        servers = self._active_plex_servers()
        if not servers:
            return None
        indexes: list[tuple[PlexServerConfig, Any]] = []
        errors: list[str] = []
        if prebuilt_indexes is not None:
            indexes = list(prebuilt_indexes)
        else:
            for srv in servers:
                try:
                    client = PlexClient(srv.url, srv.token, timeout=min(self.config.request_timeout, 20))
                    indexes.append((srv, client.build_index()))
                except Exception as exc:
                    logger.warning("Plex sync check skipped for '%s': %s", srv.name, exc)
                    errors.append(f"{srv.name}: {exc}")
        if not indexes:
            return {"error": "; ".join(errors) or "Could not reach any Plex server"}
        matched = 0
        missing = 0
        for r in results:
            inst_name = str(r.get("instance", ""))
            arr_type = r.get("arr_type", "radarr")
            linked = [(srv, idx) for srv, idx in indexes if srv.links_to(inst_name)]
            if not linked:
                continue
            for it in (r.get("items") or []):
                if it.get("status") == "extras":
                    continue
                found_on: list[str] = []
                missing_on: list[str] = []
                first_title = ""
                plex_ext_id = ""
                for srv, idx in linked:
                    ok, ptitle = idx.match_item(
                        arr_type=arr_type,
                        external_id=it.get("external_id"),
                        folder_name=str(it.get("folder_name", "")),
                        title=it.get("title"),
                    )
                    if ok:
                        found_on.append(srv.name)
                        if not first_title and ptitle:
                            first_title = ptitle
                        if not plex_ext_id:
                            f_id = idx.lookup_id_by_folder(arr_type, str(it.get("folder_name", "")))
                            if f_id and f_id[0]:
                                plex_ext_id = f_id[0]
                    else:
                        missing_on.append(srv.name)
                it["in_plex"] = len(found_on) > 0
                it["plex_title"] = first_title
                it["plex_servers"] = found_on
                it["plex_missing_servers"] = missing_on
                if plex_ext_id:
                    it["plex_external_id"] = plex_ext_id
                if found_on:
                    matched += 1
                else:
                    missing += 1
        return {
            "server_name": ", ".join(srv.name for srv, _ in indexes),
            "servers_checked": [srv.name for srv, _ in indexes],
            "errors": errors,
            "matched": matched,
            "missing": missing,
        }

    def test_plex_connection(self, url: str = "", token: str = "", name: str = "") -> dict[str, Any]:
        u = (url or "").strip()
        t = (token or "").strip()
        if name:
            existing = next((s for s in self._active_plex_servers() if s.name.lower() == name.strip().lower()), None)
            if existing:
                u = u or existing.url
                t = t or existing.token
        if not u and not t and self._active_plex_servers():
            u = self._active_plex_servers()[0].url
            t = self._active_plex_servers()[0].token
        if not u or not t:
            raise ValueError("Plex URL and X-Plex-Token are required")
        client = PlexClient(u, t, timeout=min(self.config.request_timeout, 15))
        return client.test_connection()

    def upsert_plex_server(
        self,
        name: str,
        url: str,
        token: str = "",
        instances: list[str] | None = None,
        original_name: str = "",
    ) -> dict[str, Any]:
        clean_name = (name or "").strip() or "Plex"
        clean_url = (url or "").strip().rstrip("/")
        clean_token = (token or "").strip()
        if not clean_url:
            raise ValueError("Plex Server URL is required")
        lookup = (original_name or clean_name).strip().lower()
        existing_idx = next(
            (i for i, s in enumerate(self.config.plex_servers) if s.name.lower() == lookup),
            None,
        )
        if not clean_token and existing_idx is not None:
            clean_token = self.config.plex_servers[existing_idx].token
        if not clean_token:
            raise ValueError("X-Plex-Token is required for a new Plex server")
        srv = PlexServerConfig(
            name=clean_name,
            url=clean_url,
            token=clean_token,
            instances=list(instances or []),
        )
        if existing_idx is not None:
            self.config.plex_servers[existing_idx] = srv
        else:
            self.config.plex_servers.append(srv)
        # Keep legacy fields synced to first server for backwards compatibility
        self.config.plex_url = self.config.plex_servers[0].url
        self.config.plex_token = self.config.plex_servers[0].token
        save_config(self.config, self.config_file)
        self._log_event("info", f"Saved Plex server '{srv.name}' ({srv.url})")
        return srv.to_public_dict()

    def delete_plex_server(self, name: str) -> bool:
        target = (name or "").strip().lower()
        before = len(self.config.plex_servers)
        self.config.plex_servers = [s for s in self.config.plex_servers if s.name.lower() != target]
        if len(self.config.plex_servers) == before:
            raise ValueError(f"Plex server '{name}' not found")
        if self.config.plex_servers:
            self.config.plex_url = self.config.plex_servers[0].url
            self.config.plex_token = self.config.plex_servers[0].token
        else:
            self.config.plex_url = ""
            self.config.plex_token = ""
        save_config(self.config, self.config_file)
        self._log_event("info", f"Removed Plex server '{name}'")
        return True

    def run_plex_sync_check(self) -> dict[str, Any]:
        if not self._active_plex_servers():
            raise ValueError("Add at least one Plex server first")
        res = self._annotate_with_plex(self.last_results)
        if not res or res.get("error"):
            raise ValueError((res or {}).get("error", "Plex sync check failed"))
        self._save_scan_cache()
        self._log_event("info", f"Plex sync check ({res['server_name']}): {res['matched']} in Plex, {res['missing']} missing")
        return res

    def refresh_plex_libraries(
        self, arr_type: str = "", instance_name: str = "", server_name: str = ""
    ) -> dict[str, Any]:
        servers = self._active_plex_servers()
        if not servers:
            raise ValueError("Add at least one Plex server first")
        if server_name:
            servers = [s for s in servers if s.name.lower() == server_name.strip().lower()]
        elif instance_name:
            servers = [s for s in servers if s.links_to(instance_name)]
        if not servers:
            raise ValueError("No matching Plex server linked to that Arr instance")
        media_type = "movie" if arr_type == "radarr" else ("show" if arr_type == "sonarr" else None)
        refreshed: list[str] = []
        for srv in servers:
            client = PlexClient(srv.url, srv.token, timeout=min(self.config.request_timeout, 15))
            secs = client.refresh_sections(media_type=media_type)
            for s in secs:
                refreshed.append(f"{srv.name}: {s}" if len(servers) > 1 else s)
        self._log_event("info", f"Triggered Plex library scan on: {', '.join(refreshed) or 'all sections'}")
        return {"sections": refreshed}

    def refresh_arr_item(self, instance_name: str, arr_path: str) -> dict[str, Any]:
        inst, client, item = self._find_arr_media(instance_name, arr_path)
        client.refresh_media(int(item["id"]))
        self._log_event("info", f"[{inst.name}] Triggered Refresh & Disk Scan for '{item.get('title')}'")
        return {"refreshed": True, "title": item.get("title"), "media_id": item.get("id")}

    def _find_arr_media(self, instance_name: str, arr_path: str) -> tuple[InstanceConfig, ArrClient, dict[str, Any]]:
        inst = next(
            (i for i in self.config.instances if i.name.lower() == instance_name.lower()),
            None,
        )
        if inst is None:
            raise ValueError(f"Instance '{instance_name}' not found")
        client = ArrClient(
            url=inst.url,
            api_key=inst.api_key,
            arr_type=inst.type,
            timeout=self.config.request_timeout,
        )
        norm = arr_path.rstrip("/") or "/"
        existing = client.get_existing_media() or []
        media = next(
            (m for m in existing if str(m.get("path", "")).rstrip("/") == norm),
            None,
        )
        if media is None:
            raise ValueError(
                f"Item is not registered in {inst.name} yet — import it first before using Arr Rename or Episode Mapper."
            )
        return inst, client, media

    def rename_preview(self, instance_name: str, arr_path: str) -> dict[str, Any]:
        inst, client, media = self._find_arr_media(instance_name, arr_path)
        media_id = int(media["id"])
        raw = client.get_rename_preview(media_id)
        changes: list[dict[str, Any]] = []
        for item in raw:
            fid = item.get("movieFileId") if inst.type == "radarr" else item.get("episodeFileId")
            if fid is None:
                continue
            changes.append(
                {
                    "file_id": int(fid),
                    "existing_path": str(item.get("existingPath") or ""),
                    "new_path": str(item.get("newPath") or ""),
                }
            )
        return {
            "arr_type": inst.type,
            "media_id": media_id,
            "title": str(media.get("title") or ""),
            "changes": changes,
        }

    def rename_apply(
        self, instance_name: str, arr_path: str, file_ids: list[int]
    ) -> dict[str, Any]:
        inst, client, media = self._find_arr_media(instance_name, arr_path)
        if not file_ids:
            raise ValueError("No files selected to rename")
        cmd = client.run_rename_files(int(media["id"]), [int(x) for x in file_ids])
        self._log_event(
            "ok",
            f"[{inst.name}] Triggered native RenameFiles for '{media.get('title')}' ({len(file_ids)} file(s)).",
        )
        return {"command_id": cmd.get("id") if isinstance(cmd, dict) else None, "count": len(file_ids)}

    def manual_import_preview(self, instance_name: str, arr_path: str) -> dict[str, Any]:
        inst, client, media = self._find_arr_media(instance_name, arr_path)
        if inst.type != "sonarr":
            raise ValueError("Manual Episode Mapper is for Sonarr TV series")
        series_id = int(media["id"])
        episodes_raw = client.get_episodes(series_id)
        episodes = [
            {
                "id": int(ep["id"]),
                "season": int(ep.get("seasonNumber", 0)),
                "episode": int(ep.get("episodeNumber", 0)),
                "title": str(ep.get("title") or ""),
                "has_file": bool(ep.get("hasFile", False)),
            }
            for ep in episodes_raw
            if ep.get("id") is not None
        ]
        episodes.sort(key=lambda e: (e["season"], e["episode"]))

        files_raw = client.get_manual_import(arr_path, series_id=series_id)
        files = []
        for f in files_raw:
            matched_eps = [int(e["id"]) for e in (f.get("episodes") or []) if e.get("id") is not None]
            rejections = [
                str(r.get("reason") or r) if isinstance(r, dict) else str(r)
                for r in (f.get("rejections") or [])
            ]
            files.append(
                {
                    "path": str(f.get("path") or ""),
                    "relative_path": str(f.get("relativePath") or f.get("name") or ""),
                    "size": int(f.get("size") or 0),
                    "quality": f.get("quality") or {},
                    "languages": f.get("languages") or [],
                    "release_group": str(f.get("releaseGroup") or ""),
                    "episode_ids": matched_eps,
                    "rejections": rejections,
                }
            )
        return {
            "series_id": series_id,
            "title": str(media.get("title") or ""),
            "episodes": episodes,
            "files": files,
        }

    def manual_import_apply(
        self,
        instance_name: str,
        series_id: int,
        mappings: list[dict[str, Any]],
    ) -> dict[str, Any]:
        inst = next(
            (i for i in self.config.instances if i.name.lower() == instance_name.lower()),
            None,
        )
        if inst is None:
            raise ValueError(f"Instance '{instance_name}' not found")
        if not mappings:
            raise ValueError("Select at least one file-to-episode mapping")
        client = ArrClient(
            url=inst.url,
            api_key=inst.api_key,
            arr_type=inst.type,
            timeout=self.config.request_timeout,
        )
        payload_files: list[dict[str, Any]] = []
        for m in mappings:
            ep_ids = [int(x) for x in (m.get("episode_ids") or []) if str(x).isdigit()]
            if not ep_ids or not m.get("path"):
                continue
            payload_files.append(
                {
                    "path": str(m["path"]),
                    "seriesId": int(series_id),
                    "episodeIds": ep_ids,
                    "quality": m.get("quality") or {"quality": {"id": 0, "name": "Unknown"}},
                    "languages": m.get("languages") or [{"id": 1, "name": "English"}],
                    "releaseGroup": str(m.get("release_group") or ""),
                }
            )
        if not payload_files:
            raise ValueError("No valid episode mappings provided")
        cmd = client.run_manual_import(payload_files)
        self._log_event(
            "ok",
            f"[{inst.name}] Mapped {len(payload_files)} episode file(s) via ManualImport.",
        )
        return {"command_id": cmd.get("id") if isinstance(cmd, dict) else None, "mapped": len(payload_files)}

    def flatten_folder(self, folder_path: str, dry_run: bool = True) -> dict[str, Any]:
        """Flatten un-extracted release subfolders (e.g. Season 04/Release.S04E04/ep.mkv -> Season 04/ep.mkv)."""
        root = Path(folder_path.strip())
        if not root.exists() or not root.is_dir():
            raise ValueError(f"Folder does not exist in container: {root}")
        keep_exts = DEFAULT_VIDEO_EXTS + (".srt", ".ass", ".ssa", ".sub", ".idx", ".vtt", ".sup", ".nfo")
        actions: list[dict[str, str]] = []
        dirs_to_prune: list[Path] = []
        shell_lines: list[str] = []

        for current_root, _dirs, files in os.walk(root):
            cur = Path(current_root)
            if cur == root or is_series_subfolder(cur.name) or is_movie_subfolder(cur.name):
                continue
            # Determine target parent: nearest Season/Specials ancestor if any, else show/movie root
            target_parent = root
            probe = cur.parent
            while probe != root and probe.parent != probe:
                if is_series_subfolder(probe.name):
                    target_parent = probe
                    break
                probe = probe.parent

            moved_any = False
            for fname in sorted(files):
                if not fname.lower().endswith(keep_exts):
                    continue
                if is_sample_file(fname):
                    continue
                src_file = cur / fname
                dst_file = target_parent / fname
                if src_file.resolve() == dst_file.resolve():
                    continue
                actions.append({"from": str(src_file), "to": str(dst_file)})
                shell_lines.append(f'mv -n "{src_file}" "{target_parent}/"')
                moved_any = True
            if moved_any:
                dirs_to_prune.append(cur)

        for d in sorted(dirs_to_prune, key=lambda p: len(p.parts), reverse=True):
            shell_lines.append(f'rmdir "{d}" 2>/dev/null || true')

        writable = os.access(root, os.W_OK)
        command = "\n".join(shell_lines)
        if dry_run or not actions:
            return {
                "flattened": False,
                "dry_run": True,
                "read_only": not writable,
                "count": len(actions),
                "actions": actions,
                "command": command,
            }
        if not writable:
            return {
                "flattened": False,
                "dry_run": False,
                "read_only": True,
                "count": len(actions),
                "actions": actions,
                "command": command,
            }

        moved_count = 0
        for act in actions:
            src_f = Path(act["from"])
            dst_f = Path(act["to"])
            if dst_f.exists():
                continue
            shutil.move(str(src_f), str(dst_f))
            moved_count += 1
        for d in sorted(dirs_to_prune, key=lambda p: len(p.parts), reverse=True):
            try:
                if d.exists() and not any(d.iterdir()):
                    d.rmdir()
            except OSError:
                pass
        self._log_event("ok", f"Flattened {moved_count} file(s) inside '{root}'.")
        return {
            "flattened": True,
            "dry_run": False,
            "read_only": False,
            "count": moved_count,
            "actions": actions,
            "command": command,
        }

    def split_movie_folder(
        self,
        folder_path: str,
        dry_run: bool = True,
        custom_actions: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """Split loose movie files in a collection folder into per-movie subfolders (with matching subtitles/NFO)."""
        import re as _re
        from app.sync import STACKED_PART_RE, YEAR_RE, _EDITION_NOISE_RE, _clean_lookup_term, _detect_quality

        root = Path(folder_path.strip())
        if not root.exists() or not root.is_dir():
            raise ValueError(f"Folder does not exist in container: {root}")

        sidecar_exts = (".srt", ".ass", ".ssa", ".sub", ".idx", ".vtt", ".sup", ".nfo", ".jpg", ".jpeg", ".png")
        direct_files = sorted([p for p in root.iterdir() if p.is_file()], key=lambda p: p.name.lower())
        video_files = [
            p for p in direct_files
            if p.suffix.lower() in DEFAULT_VIDEO_EXTS and not is_sample_file(p.name)
        ]

        def _parse_video_meta(vpath: Path) -> tuple[str, str, str, str]:
            raw = STACKED_PART_RE.sub("", vpath.stem).strip()
            cleaned = _EDITION_NOISE_RE.sub("", raw).strip()
            cleaned = _clean_lookup_term(cleaned)
            ym = YEAR_RE.search(cleaned)
            year_str = (ym.group(1) or ym.group(2)) if ym else ""
            title_part = YEAR_RE.sub("", cleaned) if ym else cleaned
            title_part = _re.sub(r'[\\/:*?"<>|]+', " ", title_part).strip(" -._()")
            title_part = " ".join(title_part.split()) or vpath.stem
            quality = _detect_quality([vpath.name])
            if quality == "Unknown":
                quality = ""
            sub_name = f"{title_part} ({year_str})" if year_str else title_part
            return title_part, year_str, quality, sub_name

        actions: list[dict[str, str]] = []
        subfolders_ordered: list[str] = []
        seen_subs: set[str] = set()

        if custom_actions:
            for item in custom_actions:
                src_p = Path(str(item.get("from", "")).strip())
                sub_name = _re.sub(r'[\\/:*?"<>|]+', " ", str(item.get("subfolder", "")).strip()).strip(" .")
                fname = _re.sub(r'[\\/:*?"<>|]+', " ", str(item.get("filename", "")).strip()).strip()
                if not src_p.is_file() or src_p.parent.resolve() != root.resolve():
                    continue
                if not sub_name or sub_name in (".", "..") or not fname or fname in (".", ".."):
                    continue
                if sub_name not in seen_subs:
                    seen_subs.add(sub_name)
                    subfolders_ordered.append(sub_name)
                actions.append({
                    "from": str(src_p),
                    "to": str(root / sub_name / fname),
                    "subfolder": sub_name,
                    "filename": fname,
                    "orig_filename": src_p.name,
                })
        else:
            assigned: set[Path] = set()
            for vf in video_files:
                title_part, year_str, quality, sub_name = _parse_video_meta(vf)
                if sub_name not in seen_subs:
                    seen_subs.add(sub_name)
                    subfolders_ordered.append(sub_name)
                target_dir = root / sub_name
                actions.append({
                    "from": str(vf),
                    "to": str(target_dir / vf.name),
                    "subfolder": sub_name,
                    "filename": vf.name,
                    "orig_filename": vf.name,
                    "title": title_part,
                    "year": year_str,
                    "quality": quality,
                    "suffix": vf.suffix,
                })
                assigned.add(vf)
                v_stem_lower = vf.stem.lower()
                for sf in direct_files:
                    if sf in assigned or sf.suffix.lower() not in sidecar_exts:
                        continue
                    if sf.stem.lower() == v_stem_lower or sf.stem.lower().startswith(v_stem_lower + "."):
                        sidecar_suffix = sf.name[len(vf.stem):]
                        actions.append({
                            "from": str(sf),
                            "to": str(target_dir / sf.name),
                            "subfolder": sub_name,
                            "filename": sf.name,
                            "orig_filename": sf.name,
                            "title": title_part,
                            "year": year_str,
                            "quality": quality,
                            "suffix": sidecar_suffix,
                        })
                        assigned.add(sf)

        shell_lines: list[str] = []
        for sub_name in subfolders_ordered:
            shell_lines.append(f'mkdir -p "{root / sub_name}"')
        for act in actions:
            shell_lines.append(f'mv -n "{act["from"]}" "{act["to"]}"')

        writable = os.access(root, os.W_OK)
        command = "\n".join(shell_lines)
        if dry_run or not actions:
            return {
                "split": False,
                "dry_run": True,
                "read_only": not writable,
                "root": str(root),
                "movie_count": len(subfolders_ordered),
                "count": len(actions),
                "subfolders": subfolders_ordered,
                "actions": actions,
                "command": command,
            }
        if not writable:
            return {
                "split": False,
                "dry_run": False,
                "read_only": True,
                "root": str(root),
                "movie_count": len(subfolders_ordered),
                "count": len(actions),
                "subfolders": subfolders_ordered,
                "actions": actions,
                "command": command,
            }

        moved_count = 0
        for sub_name in subfolders_ordered:
            (root / sub_name).mkdir(parents=True, exist_ok=True)
        for act in actions:
            src_f = Path(act["from"])
            dst_f = Path(act["to"])
            if dst_f.exists():
                continue
            shutil.move(str(src_f), str(dst_f))
            moved_count += 1
        self._log_event("ok", f"Split {moved_count} file(s) into {len(subfolders_ordered)} subfolder(s) inside '{root}'.")
        return {
            "split": True,
            "dry_run": False,
            "read_only": False,
            "root": str(root),
            "movie_count": len(subfolders_ordered),
            "count": moved_count,
            "subfolders": subfolders_ordered,
            "actions": actions,
            "command": command,
        }

    def move_item(
        self,
        source_path: str,
        dest_parent: str,
    ) -> dict[str, Any]:
        src = Path(source_path.strip())
        dst_dir = Path(dest_parent.strip())
        if not src.exists() or not src.is_dir():
            raise ValueError(f"Source folder does not exist in container: {src}")
        if not dst_dir.exists() or not dst_dir.is_dir():
            raise ValueError(f"Destination folder does not exist in container: {dst_dir}")
        target = dst_dir / src.name
        if target.resolve() == src.resolve():
            raise ValueError("Source and destination are the same folder")
        if target.exists():
            raise ValueError(f"Destination already exists: {target}")
        shell_cmd = f'mv "{src}" "{dst_dir}/"'
        if not os.access(src.parent, os.W_OK) or not os.access(dst_dir, os.W_OK):
            return {
                "moved": False,
                "read_only": True,
                "command": shell_cmd,
                "source": str(src),
                "target": str(target),
            }
        try:
            shutil.move(str(src), str(target))
        except OSError as exc:
            return {
                "moved": False,
                "read_only": True,
                "error": str(exc),
                "command": shell_cmd,
                "source": str(src),
                "target": str(target),
            }
        self._log_event("ok", f"Moved folder '{src}' -> '{target}'.")
        return {
            "moved": True,
            "read_only": False,
            "source": str(src),
            "target": str(target),
        }

    def remove_item(
        self, instance_name: str, arr_path: str, ignore: bool = True
    ) -> dict[str, Any]:
        inst = next(
            (i for i in self.config.instances if i.name.lower() == instance_name.lower()),
            None,
        )
        if inst is None:
            raise ValueError(f"Instance '{instance_name}' not found")
        res = remove_single_item(
            instance=inst,
            arr_path=arr_path,
            request_timeout=self.config.request_timeout,
        )
        norm = arr_path.rstrip("/") or "/"
        if ignore and norm not in self.config.ignored_paths:
            self.config.ignored_paths.append(norm)
            try:
                save_config(self.config, config_file=self.config_file)
            except OSError as exc:
                logger.warning("Could not persist ignored path: %s", exc)
        for summary in self.last_results:
            if summary.get("instance", "").lower() == instance_name.lower():
                if ignore:
                    summary["items"] = [
                        it for it in summary.get("items", []) if it.get("arr_path") != norm
                    ]
                else:
                    for it in summary.get("items", []):
                        if it.get("arr_path") == norm:
                            it["status"] = "would_import"
        return {**res, "ignored": ignore}

    def update_settings(self, data: dict[str, Any]) -> bool:
        if "scan_interval_minutes" in data:
            self.config.scan_interval_minutes = max(0, int(data["scan_interval_minutes"]))
        if "dry_run" in data:
            self.config.dry_run = bool(data["dry_run"])
        if "log_level" in data and str(data["log_level"]).strip():
            self.config.log_level = str(data["log_level"]).strip().upper()
        if "ignored_paths" in data and isinstance(data["ignored_paths"], list):
            self.config.ignored_paths = [
                str(p).strip().rstrip("/") for p in data["ignored_paths"] if str(p).strip()
            ]
        if "schedule_mode" in data:
            sm = str(data["schedule_mode"]).strip().lower()
            if sm in ("off", "interval", "daily", "weekly", "monthly", "once"):
                self.config.schedule_mode = sm
        if "schedule_time" in data and str(data["schedule_time"]).strip():
            self.config.schedule_time = str(data["schedule_time"]).strip()
        if "schedule_days" in data and isinstance(data["schedule_days"], list):
            self.config.schedule_days = sorted({int(d) for d in data["schedule_days"] if 0 <= int(d) <= 6})
        if "schedule_day_of_month" in data:
            self.config.schedule_day_of_month = max(1, min(31, int(data["schedule_day_of_month"] or 1)))
        if "schedule_date" in data:
            self.config.schedule_date = str(data["schedule_date"] or "").strip()
        if "watch_new_content" in data:
            self.config.watch_new_content = bool(data["watch_new_content"])
            if self.config.watch_new_content and self._folder_snapshot is None:
                self._folder_snapshot = self._snapshot_folders()
        if "watch_interval_seconds" in data:
            self.config.watch_interval_seconds = max(15, int(data["watch_interval_seconds"] or 60))
        if "skip_startup_scan_if_cached" in data:
            self.config.skip_startup_scan_if_cached = bool(data["skip_startup_scan_if_cached"])
        if "plex_url" in data:
            self.config.plex_url = str(data["plex_url"] or "").strip().rstrip("/")
        if "plex_token" in data and str(data["plex_token"] or "").strip():
            self.config.plex_token = str(data["plex_token"]).strip()
        if data.get("clear_plex"):
            self.config.plex_url = ""
            self.config.plex_token = ""

        nxt = self._compute_next_run()
        self.next_run_at = nxt.isoformat() if nxt else None
        self._reschedule_only = True
        self._trigger_event.set()
        try:
            save_config(self.config, config_file=self.config_file)
            return True
        except OSError as exc:
            logger.warning("Could not persist settings: %s", exc)
            return False

    def trigger_scan(
        self,
        dry_run_override: bool | None = None,
        selected_by_instance: dict[str, set[str]] | None = None,
        library_filter: str | None = None,
    ) -> None:
        self._pending_dry_run = dry_run_override
        self._pending_selected = selected_by_instance
        self._pending_library = library_filter
        self._trigger_event.set()

    def cancel_scan(self) -> bool:
        if not self.is_scanning:
            return False
        self._cancel_event.set()
        self._log_event("warn", "Cancelling active scan...")
        return True

    def stop(self) -> None:
        self._stop_event.set()
        self._trigger_event.set()

    def status_payload(self) -> dict[str, Any]:
        libraries: list[str] = []
        for inst in self.config.instances:
            for pm in inst.paths:
                label = pm.library or inst.name
                if label not in libraries:
                    libraries.append(label)
        with self._state_lock:
            if self.is_scanning and self._live_summaries:
                ordered_names = [i.name for i in self.config.instances if i.name in self._live_summaries]
                live_results = [
                    self._live_summaries[n].to_dict()
                    if hasattr(self._live_summaries[n], "to_dict")
                    else self._live_summaries[n]
                    for n in ordered_names
                ]
            else:
                live_results = self.last_results
            progress_map = dict(self.scan_progress_by_instance)
        return {
            "version": __version__,
            "scanning": self.is_scanning,
            "dry_run": self.config.dry_run,
            "scan_interval_minutes": self.config.scan_interval_minutes,
            "schedule_mode": self.config.schedule_mode,
            "schedule_time": self.config.schedule_time,
            "schedule_days": list(self.config.schedule_days),
            "schedule_day_of_month": self.config.schedule_day_of_month,
            "schedule_date": self.config.schedule_date,
            "watch_new_content": self.config.watch_new_content,
            "watch_interval_seconds": self.config.watch_interval_seconds,
            "skip_startup_scan_if_cached": self.config.skip_startup_scan_if_cached,
            "plex_url": self.config.plex_url,
            "plex_servers": [p.to_public_dict() for p in self._active_plex_servers()],
            "plex_configured": bool(self._active_plex_servers()),
            "server_timezone": datetime.now().astimezone().tzname() or "UTC",
            "log_level": self.config.log_level,
            "ignored_paths": list(self.config.ignored_paths),
            "instances": [inst.name for inst in self.config.instances],
            "instance_configs": [inst.to_public_dict() for inst in self.config.instances],
            "libraries": libraries,
            "last_run_at": self.last_run_at,
            "next_run_at": self.next_run_at,
            "last_results": live_results,
            "scan_progress": self.scan_progress,
            "scan_progress_by_instance": progress_map,
            "activity_log": list(reversed(self.activity_log[-20:])),
        }

    def run_forever(self) -> None:
        if self._once_mode:
            if self.config.instances:
                self.run_once()
            return

        if self.config.watch_new_content:
            self._folder_snapshot = self._snapshot_folders()

        skip_initial = bool(self.config.skip_startup_scan_if_cached and self.last_results)
        if skip_initial:
            logger.info("Using cached scan results from %s — skipping startup rescan.", self.last_run_at or "disk")
        elif self.config.instances:
            self.run_once()
            if self.config.watch_new_content:
                self._folder_snapshot = self._snapshot_folders()

        while not self._stop_event.is_set():
            nxt = self._compute_next_run()
            self.next_run_at = nxt.isoformat() if nxt else None
            if nxt:
                logger.info("Next scheduled scan at %s (%s).", nxt.strftime("%Y-%m-%d %H:%M %Z"), self.config.schedule_mode)

            # Wait in bounded slices so auto-watch and schedule edits respond promptly
            should_scan = False
            watch_changed_libs: list[str] = []
            while not self._stop_event.is_set():
                now_local = datetime.now().astimezone()
                if nxt is not None and now_local >= nxt:
                    should_scan = True
                    if self.config.schedule_mode == "once":
                        self.config.schedule_mode = "off"
                        try:
                            save_config(self.config, config_file=self.config_file)
                        except OSError:
                            pass
                    break

                wait_secs = 60.0
                if nxt is not None:
                    wait_secs = min(wait_secs, max(1.0, (nxt - now_local).total_seconds()))
                if self.config.watch_new_content:
                    wait_secs = min(wait_secs, float(max(15, self.config.watch_interval_seconds)))

                self._trigger_event.clear()
                triggered = self._trigger_event.wait(timeout=wait_secs)
                if self._stop_event.is_set():
                    return
                if triggered:
                    if self._reschedule_only:
                        self._reschedule_only = False
                        nxt = self._compute_next_run()
                        self.next_run_at = nxt.isoformat() if nxt else None
                        continue
                    should_scan = True
                    break

                if self.config.watch_new_content and self.config.instances and not self.is_scanning:
                    cur_snap = self._snapshot_folders()
                    if self._folder_snapshot is None:
                        self._folder_snapshot = cur_snap
                    else:
                        changed_libs: list[str] = []
                        total_new = 0
                        for lib, cur_dirs in cur_snap.items():
                            prev_dirs = self._folder_snapshot.get(lib, set())
                            new_dirs = cur_dirs - prev_dirs
                            if new_dirs:
                                changed_libs.append(lib)
                                total_new += len(new_dirs)
                        if changed_libs:
                            self._folder_snapshot = cur_snap
                            libs_str = ", ".join(changed_libs)
                            self._log_event("info", f"Auto-Watch detected {total_new} new folder(s) in [{libs_str}] — scanning changed library only")
                            logger.info("Auto-Watch detected %d new folder(s) in [%s] — scanning changed library only.", total_new, libs_str)
                            watch_changed_libs = changed_libs
                            should_scan = True
                            break

            if should_scan and not self._stop_event.is_set():
                override = self._pending_dry_run
                selected = self._pending_selected
                lib_filter = self._pending_library
                self._pending_dry_run = None
                self._pending_selected = None
                self._pending_library = None
                if self.config.instances:
                    if watch_changed_libs and lib_filter is None and selected is None:
                        for changed_lib in watch_changed_libs:
                            if self._stop_event.is_set():
                                break
                            self.run_once(dry_run_override=override, library_filter=changed_lib)
                    else:
                        self.run_once(
                            dry_run_override=override,
                            selected_by_instance=selected,
                            library_filter=lib_filter,
                        )
                    if self.config.watch_new_content:
                        self._folder_snapshot = self._snapshot_folders()


def _start_http_server(runner: ScannerRunner, port: int) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            return json.loads(raw)

        def _send_json(self, code: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, code: int, html: str) -> None:
            body = html.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/index.html"):
                self._send_html(200, UI_HTML)
            elif parsed.path in ("/favicon.svg", "/icon.png"):
                asset_name = "icon.svg" if parsed.path == "/favicon.svg" else "icon.png"
                ctype = "image/svg+xml" if asset_name.endswith(".svg") else "image/png"
                asset_file = Path(__file__).resolve().parent.parent / "assets" / asset_name
                if asset_file.is_file():
                    body = asset_file.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self._send_json(404, {"error": "icon not found"})
            elif parsed.path == "/health":
                self._send_json(200, {"status": "ok", "version": __version__})
            elif parsed.path == "/status":
                self._send_json(200, runner.status_payload())
            elif parsed.path == "/api/instances":
                self._send_json(
                    200,
                    {"instances": [i.to_public_dict() for i in runner.config.instances]},
                )
            elif parsed.path == "/api/browse":
                target = parse_qs(parsed.query).get("path", ["/"])[0]
                try:
                    self._send_json(200, browse_directory(target))
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
            elif parsed.path == "/api/suggest-libraries":
                target = parse_qs(parsed.query).get("path", ["/movies"])[0]
                self._send_json(200, suggest_libraries(target))
            elif parsed.path == "/api/mounted-paths":
                self._send_json(200, list_mounted_paths())
            else:
                self._send_json(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            try:
                if parsed.path == "/scan":
                    qs = parse_qs(parsed.query)
                    dry_param = qs.get("dry_run", [None])[0]
                    body = self._read_json() if int(self.headers.get("Content-Length", "0")) > 0 else {}
                    dry_override: bool | None = None
                    if dry_param is not None:
                        dry_override = dry_param.lower() in ("1", "true", "yes")
                    elif "dry_run" in body:
                        dry_override = bool(body["dry_run"])

                    selected_by_instance: dict[str, set[str]] | None = None
                    if isinstance(body.get("selected_paths"), dict):
                        selected_by_instance = {
                            str(k): {str(p) for p in v}
                            for k, v in body["selected_paths"].items()
                            if isinstance(v, list)
                        }
                    library_filter = qs.get("library", [None])[0] or body.get("library") or None
                    if isinstance(library_filter, str):
                        library_filter = library_filter.strip() or None
                    runner.trigger_scan(
                        dry_run_override=dry_override,
                        selected_by_instance=selected_by_instance,
                        library_filter=library_filter,
                    )
                    self._send_json(
                        202,
                        {"status": "scan triggered", "dry_run": dry_override, "library": library_filter},
                    )
                elif parsed.path == "/api/cancel-scan":
                    cancelled = runner.cancel_scan()
                    self._send_json(200, {"ok": True, "cancelled": cancelled})
                elif parsed.path == "/api/verify-library":
                    data = self._read_json()
                    res = runner.verify_library(data)
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/plex/test":
                    data = self._read_json()
                    res = runner.test_plex_connection(
                        url=str(data.get("url", "")),
                        token=str(data.get("token", "")),
                        name=str(data.get("name", "")),
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/plex/servers":
                    data = self._read_json()
                    srv = runner.upsert_plex_server(
                        name=str(data.get("name", "")),
                        url=str(data.get("url", "")),
                        token=str(data.get("token", "")),
                        instances=list(data.get("instances") or []),
                        original_name=str(data.get("original_name", "")),
                    )
                    self._send_json(200, {"ok": True, "server": srv})
                elif parsed.path == "/api/plex/servers/delete":
                    data = self._read_json()
                    runner.delete_plex_server(name=str(data.get("name", "")))
                    self._send_json(200, {"ok": True})
                elif parsed.path == "/api/plex/sync-check":
                    res = runner.run_plex_sync_check()
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/plex/refresh":
                    data = self._read_json()
                    res = runner.refresh_plex_libraries(
                        arr_type=str(data.get("arr_type", "")),
                        instance_name=str(data.get("instance", "")),
                        server_name=str(data.get("server_name", "")),
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/refresh-arr-item":
                    data = self._read_json()
                    res = runner.refresh_arr_item(
                        instance_name=str(data.get("instance", "")),
                        arr_path=str(data.get("arr_path", "")),
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/rewrite-arr-paths":
                    data = self._read_json()
                    res = runner.rewrite_arr_paths(
                        instance_name=str(data.get("instance", "")),
                        old_prefix=str(data.get("old_prefix", "")),
                        new_prefix=str(data.get("new_prefix", "")),
                        new_root_folder=str(data.get("new_root_folder", "")),
                        dry_run=bool(data.get("dry_run", True)),
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/lookup":
                    data = self._read_json()
                    res = runner.lookup_media(
                        instance_name=str(data.get("instance", "")),
                        term=str(data.get("term", "")),
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/fix-match":
                    data = self._read_json()
                    res = runner.fix_match(
                        instance_name=str(data.get("instance", "")),
                        arr_path=str(data.get("arr_path", "")),
                        root_folder=str(data.get("root_folder", "")),
                        external_id=str(data.get("external_id", "")),
                        tags=data.get("tags") or [],
                    )
                    if res.get("duplicate"):
                        self._send_json(200, {"ok": False, "duplicate": True, **res})
                    else:
                        self._send_json(200, {"ok": True, "imported": res})
                elif parsed.path == "/api/resolve-duplicate":
                    data = self._read_json()
                    res = runner.resolve_duplicate(
                        instance_name=str(data.get("instance", "")),
                        action=str(data.get("action", "merge")),
                        source_arr_path=str(data.get("source_arr_path", "")),
                        existing_path=str(data.get("existing_path", "")),
                        existing_id=data.get("existing_id"),
                        root_folder=str(data.get("root_folder", "")),
                        dry_run=bool(data.get("dry_run", True)),
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/rename-preview":
                    data = self._read_json()
                    res = runner.rename_preview(
                        instance_name=str(data.get("instance", "")),
                        arr_path=str(data.get("arr_path", "")),
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/rename-apply":
                    data = self._read_json()
                    res = runner.rename_apply(
                        instance_name=str(data.get("instance", "")),
                        arr_path=str(data.get("arr_path", "")),
                        file_ids=data.get("file_ids") or [],
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/manual-import-preview":
                    data = self._read_json()
                    res = runner.manual_import_preview(
                        instance_name=str(data.get("instance", "")),
                        arr_path=str(data.get("arr_path", "")),
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/manual-import-apply":
                    data = self._read_json()
                    res = runner.manual_import_apply(
                        instance_name=str(data.get("instance", "")),
                        series_id=int(data.get("series_id", 0)),
                        mappings=data.get("mappings") or [],
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/flatten-folder":
                    data = self._read_json()
                    res = runner.flatten_folder(
                        folder_path=str(data.get("folder_path", "")),
                        dry_run=bool(data.get("dry_run", True)),
                    )
                    if res.get("flattened"):
                        runner.trigger_scan(dry_run_override=True)
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/split-folder":
                    data = self._read_json()
                    res = runner.split_movie_folder(
                        folder_path=str(data.get("folder_path", "")),
                        dry_run=bool(data.get("dry_run", True)),
                        custom_actions=data.get("custom_actions"),
                    )
                    if res.get("split"):
                        runner.trigger_scan()
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/move-item":
                    data = self._read_json()
                    res = runner.move_item(
                        source_path=str(data.get("source_path", "")),
                        dest_parent=str(data.get("dest_parent", "")),
                    )
                    if res.get("moved"):
                        runner.trigger_scan(dry_run_override=True)
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/remove-item":
                    data = self._read_json()
                    res = runner.remove_item(
                        instance_name=str(data.get("instance", "")),
                        arr_path=str(data.get("arr_path", "")),
                        ignore=bool(data.get("ignore", True)),
                    )
                    self._send_json(200, {"ok": True, **res})
                elif parsed.path == "/api/settings":
                    data = self._read_json()
                    persisted = runner.update_settings(data)
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "persisted": persisted,
                            "dry_run": runner.config.dry_run,
                            "scan_interval_minutes": runner.config.scan_interval_minutes,
                            "log_level": runner.config.log_level,
                            "ignored_paths": list(runner.config.ignored_paths),
                        },
                    )
                elif parsed.path == "/api/simulate":
                    data = self._read_json()
                    result = simulate_paths(
                        paths=data.get("paths", []),
                        base_path=data.get("base_path", "/movies"),
                        arr_type=data.get("arr_type", "radarr"),
                    )
                    self._send_json(200, result)
                elif parsed.path == "/api/test-connection":
                    data = self._read_json()
                    arr_type = str(data.get("type", "radarr")).lower()
                    url = str(data.get("url", "")).strip()
                    api_key = str(data.get("api_key", "")).strip()
                    if not api_key and data.get("name"):
                        existing = next(
                            (i for i in runner.config.instances if i.name.lower() == str(data["name"]).lower()),
                            None,
                        )
                        if existing:
                            api_key = existing.api_key
                    client = ArrClient(url=url, api_key=api_key, arr_type=arr_type, timeout=10)  # type: ignore[arg-type]
                    status = client.get_status()
                    profiles = client.get_quality_profiles()
                    roots = client.get_root_folders()
                    try:
                        tags = [t.get("label") for t in client.get_tags() if t.get("label")]
                    except Exception:
                        tags = []
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "appName": status.get("appName", arr_type.title()),
                            "version": status.get("version", "unknown"),
                            "quality_profiles": [
                                {"id": p["id"], "name": p["name"]} for p in profiles
                            ],
                            "root_folders": [rf["path"] for rf in roots],
                            "tags": tags,
                        },
                    )
                elif parsed.path == "/api/instances":
                    data = self._read_json()
                    inst, persisted = runner.upsert_instance(data)
                    if data.get("scan_now", True):
                        runner.trigger_scan(dry_run_override=True)
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "instance": inst.to_public_dict(),
                            "persisted": persisted,
                        },
                    )
                elif parsed.path == "/api/libraries":
                    data = self._read_json()
                    inst, persisted = runner.add_library_path(data)
                    if data.get("scan_now", True):
                        runner.trigger_scan()
                    self._send_json(
                        200,
                        {"ok": True, "instance": inst.to_public_dict(), "persisted": persisted},
                    )
                elif parsed.path == "/api/manual-scan":
                    data = self._read_json()
                    res = runner.run_manual_path(
                        instance_name=str(data.get("instance", "")),
                        scan_path=str(data.get("scan_path", "")),
                        arr_path=str(data.get("arr_path", "")),
                        dry_run=bool(data.get("dry_run", True)),
                    )
                    self._send_json(200, res)
                else:
                    self._send_json(404, {"error": "not found"})
            except Exception as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})

        def do_DELETE(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/api/instances":
                name = parse_qs(parsed.query).get("name", [""])[0]
                removed, persisted = runner.delete_instance(name)
                if removed:
                    self._send_json(200, {"ok": True, "removed": name, "persisted": persisted})
                else:
                    self._send_json(404, {"ok": False, "error": f"Instance '{name}' not found"})
            elif parsed.path == "/api/libraries":
                qs = parse_qs(parsed.query)
                inst_name = qs.get("instance", [""])[0]
                scan_path = qs.get("scan_path", [""])[0]
                try:
                    removed, persisted = runner.remove_library_path(inst_name, scan_path)
                    if removed:
                        runner.trigger_scan(dry_run_override=True)
                        self._send_json(200, {"ok": True, "persisted": persisted})
                    else:
                        self._send_json(404, {"ok": False, "error": "Library path not found"})
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
            else:
                self._send_json(404, {"error": "not found"})

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            logger.debug("HTTP %s - " + format, self.address_string(), *args)

    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info("Recursivarr Web UI & API listening on port %d", port)
    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Recursivarr: recursively discover deeply nested media folders and import them into Radarr/Sonarr."
    )
    parser.add_argument("--config", help="Path to config.yml (default: $CONFIG_FILE or /config/config.yml)")
    parser.add_argument("--once", action="store_true", help="Run a single scan and exit")
    parser.add_argument("--dry-run", action="store_true", help="Log planned changes without calling Arr write APIs")
    args = parser.parse_args(argv)

    config = load_config(config_file=args.config)
    if args.dry_run:
        config.dry_run = True
    if args.once:
        config.scan_interval_minutes = 0

    logging.basicConfig(
        level=getattr(logging, config.log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    if not config.instances and config.scan_interval_minutes == 0:
        logger.error(
            "No Radarr or Sonarr instances configured for --once run. "
            "Set RADARR_URL/RADARR_API_KEY, SONARR_URL/SONARR_API_KEY, or mount /config/config.yml."
        )
        return 1
    if not config.instances:
        logger.info(
            "No instances configured yet — open the Recursivarr Web UI on port %d to add Radarr/Sonarr.",
            config.health_port,
        )

    runner = ScannerRunner(config, config_file=args.config)
    if args.once:
        runner._once_mode = True

    def _handle_signal(signum: int, _frame: Any) -> None:
        logger.info("Received signal %d; shutting down...", signum)
        runner.stop()

    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    server: ThreadingHTTPServer | None = None
    if not args.once and config.health_port > 0:
        server = _start_http_server(runner, config.health_port)

    try:
        runner.run_forever()
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()

    has_errors = any(r.get("errors") for r in runner.last_results)
    return 1 if (args.once and has_errors) else 0


if __name__ == "__main__":
    sys.exit(main())
