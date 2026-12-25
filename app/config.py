from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import yaml

DEFAULT_VIDEO_EXTS: tuple[str, ...] = (
    ".mkv",
    ".mp4",
    ".avi",
    ".mov",
    ".m4v",
    ".ts",
    ".wmv",
    ".webm",
    ".mpg",
    ".mpeg",
    ".m2ts",
    ".iso",
)

DEFAULT_EXCLUDE_DIRS: tuple[str, ...] = (
    "@eadir",
    "#recycle",
    "$recycle.bin",
    ".recycle",
    "lost+found",
    ".stfolder",
    "system volume information",
    "__macosx",
)

ArrType = Literal["radarr", "sonarr"]
SyncMode = Literal["direct_import", "register_roots"]


@dataclass
class PathMapping:
    scan_path: str
    arr_path: str = ""
    library: str = ""
    root_folder: str = ""
    quality_profile: str | int | None = None
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        self.scan_path = str(Path(self.scan_path))
        if not self.arr_path:
            self.arr_path = self.scan_path
        self.arr_path = self.arr_path.rstrip("/") or "/"
        self.library = (self.library or "").strip()
        self.root_folder = (self.root_folder or "").strip().rstrip("/") or ""
        if isinstance(self.tags, str):
            self.tags = tuple(t.strip() for t in self.tags.split(",") if t.strip())
        else:
            self.tags = tuple(str(t).strip() for t in (self.tags or ()) if str(t).strip())

    def to_dict(self) -> dict:
        data: dict = {
            "scan_path": self.scan_path,
            "arr_path": self.arr_path,
        }
        if self.library:
            data["library"] = self.library
        if self.root_folder:
            data["root_folder"] = self.root_folder
        if self.quality_profile is not None:
            data["quality_profile"] = self.quality_profile
        if self.tags:
            data["tags"] = list(self.tags)
        return data


@dataclass
class InstanceConfig:
    name: str
    type: ArrType
    url: str
    api_key: str
    scan_path: str = ""
    arr_path: str = ""
    paths: list[PathMapping] = field(default_factory=list)
    mode: SyncMode = "direct_import"
    ensure_base_root: bool = True
    auto_import: bool = False
    quality_profile: str | int | None = None
    monitored: bool = True
    search_on_add: bool = False
    prune_empty_roots: bool = False
    auto_tag_from_folders: bool = False
    tag_file_name: str = ".recursivarr-tags"
    tags: tuple[str, ...] = ()
    video_extensions: tuple[str, ...] = DEFAULT_VIDEO_EXTS
    exclude_dirs: tuple[str, ...] = DEFAULT_EXCLUDE_DIRS
    ignore_samples: bool = True

    def __post_init__(self) -> None:
        self.url = self.url.rstrip("/")
        if not self.paths and self.scan_path:
            scan_list = [p.strip() for p in self.scan_path.split(",") if p.strip()]
            arr_list = [p.strip() for p in self.arr_path.split(",") if p.strip()] if self.arr_path else []
            self.paths = [
                PathMapping(
                    scan_path=sp,
                    arr_path=arr_list[idx] if idx < len(arr_list) else sp,
                )
                for idx, sp in enumerate(scan_list)
            ]
        if not self.paths:
            raise ValueError(f"At least one scan_path is required for instance '{self.name}'")
        # Keep primary scan_path / arr_path populated for convenience
        self.scan_path = self.paths[0].scan_path
        self.arr_path = self.paths[0].arr_path

        self.video_extensions = tuple(
            ext.lower() if ext.startswith(".") else f".{ext.lower()}"
            for ext in self.video_extensions
        )
        self.exclude_dirs = tuple(d.lower() for d in self.exclude_dirs)
        self.tags = tuple(t.strip() for t in self.tags if str(t).strip())
        self.tag_file_name = (self.tag_file_name or "").strip()
        if self.type not in ("radarr", "sonarr"):
            raise ValueError(f"Unsupported instance type '{self.type}' for '{self.name}'")
        if self.mode not in ("direct_import", "register_roots"):
            raise ValueError(
                f"Unsupported mode '{self.mode}' for '{self.name}' "
                "(expected 'direct_import' or 'register_roots')"
            )

    def to_public_dict(self) -> dict:
        masked = f"••••{self.api_key[-4:]}" if len(self.api_key) > 4 else "••••"
        return {
            "name": self.name,
            "type": self.type,
            "url": self.url,
            "api_key_masked": masked,
            "paths": [pm.to_dict() for pm in self.paths],
            "mode": self.mode,
            "ensure_base_root": self.ensure_base_root,
            "quality_profile": self.quality_profile,
            "monitored": self.monitored,
            "search_on_add": self.search_on_add,
            "auto_tag_from_folders": self.auto_tag_from_folders,
            "tag_file_name": self.tag_file_name,
            "tags": list(self.tags),
        }

    def to_yaml_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.type,
            "url": self.url,
            "api_key": self.api_key,
            "paths": [pm.to_dict() for pm in self.paths],
            "mode": self.mode,
            "ensure_base_root": self.ensure_base_root,
            "auto_import": self.auto_import,
            "quality_profile": self.quality_profile,
            "monitored": self.monitored,
            "search_on_add": self.search_on_add,
            "prune_empty_roots": self.prune_empty_roots,
            "auto_tag_from_folders": self.auto_tag_from_folders,
            "tag_file_name": self.tag_file_name,
            "tags": list(self.tags),
        }


@dataclass
class PlexServerConfig:
    name: str
    url: str
    token: str
    instances: list[str] = field(default_factory=list)  # empty = all Arr instances

    def __post_init__(self) -> None:
        self.name = (self.name or "Plex").strip()
        self.url = (self.url or "").strip().rstrip("/")
        self.token = (self.token or "").strip()
        self.instances = [str(i).strip() for i in (self.instances or []) if str(i).strip()]

    def links_to(self, instance_name: str) -> bool:
        if not self.instances:
            return True
        low = (instance_name or "").strip().lower()
        return any(i.lower() == low for i in self.instances)

    def to_public_dict(self) -> dict:
        masked = f"••••{self.token[-4:]}" if len(self.token) > 4 else "••••"
        return {
            "name": self.name,
            "url": self.url,
            "token_masked": masked,
            "instances": list(self.instances),
        }

    def to_yaml_dict(self) -> dict:
        return {
            "name": self.name,
            "url": self.url,
            "token": self.token,
            "instances": list(self.instances),
        }


@dataclass
class AppConfig:
    instances: list[InstanceConfig] = field(default_factory=list)
    plex_servers: list[PlexServerConfig] = field(default_factory=list)
    scan_interval_minutes: int = 60
    dry_run: bool = False
    log_level: str = "INFO"
    health_port: int = 8787
    request_timeout: int = 30
    ignored_paths: list[str] = field(default_factory=list)
    schedule_mode: str = "interval"  # off | interval | daily | weekly | monthly | once
    schedule_time: str = "03:00"  # HH:MM (24h local TZ)
    schedule_days: list[int] = field(default_factory=lambda: [0, 1, 2, 3, 4, 5, 6])  # 0=Mon..6=Sun
    schedule_day_of_month: int = 1
    schedule_date: str = ""  # YYYY-MM-DD for 'once'
    watch_new_content: bool = False
    watch_interval_seconds: int = 60
    skip_startup_scan_if_cached: bool = True
    plex_url: str = ""
    plex_token: str = ""


def _parse_bool(value: str | bool | None, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return value.strip().lower() in ("1", "true", "yes", "on")


def _parse_csv(value: str | None) -> tuple[str, ...] | None:
    if not value:
        return None
    items = [item.strip() for item in value.split(",") if item.strip()]
    return tuple(items) if items else None


def _instance_from_env(prefix: str, arr_type: ArrType, default_scan_path: str) -> InstanceConfig | None:
    url = os.environ.get(f"{prefix}_URL", "").strip()
    api_key = os.environ.get(f"{prefix}_API_KEY", "").strip()
    if not url or not api_key:
        return None

    scan_path = (
        os.environ.get(f"{prefix}_SCAN_PATHS", "").strip()
        or os.environ.get(f"{prefix}_SCAN_PATH", default_scan_path).strip()
    )
    arr_path = (
        os.environ.get(f"{prefix}_ARR_PATHS", "").strip()
        or os.environ.get(f"{prefix}_ARR_PATH", "").strip()
    )
    video_exts = _parse_csv(os.environ.get(f"{prefix}_VIDEO_EXTENSIONS")) or DEFAULT_VIDEO_EXTS
    exclude_dirs = _parse_csv(os.environ.get(f"{prefix}_EXCLUDE_DIRS")) or DEFAULT_EXCLUDE_DIRS

    raw_profile = os.environ.get(f"{prefix}_QUALITY_PROFILE", "").strip()
    quality_profile: str | int | None = None
    if raw_profile:
        quality_profile = int(raw_profile) if raw_profile.isdigit() else raw_profile

    mode = os.environ.get(f"{prefix}_MODE", "direct_import").strip().lower()

    return InstanceConfig(
        name=prefix.lower(),
        type=arr_type,
        url=url,
        api_key=api_key,
        scan_path=scan_path,
        arr_path=arr_path,
        mode=mode,  # type: ignore[arg-type]
        ensure_base_root=_parse_bool(os.environ.get(f"{prefix}_ENSURE_BASE_ROOT"), default=True),
        auto_import=_parse_bool(os.environ.get(f"{prefix}_AUTO_IMPORT"), default=False),
        quality_profile=quality_profile,
        monitored=_parse_bool(os.environ.get(f"{prefix}_MONITORED"), default=True),
        search_on_add=_parse_bool(os.environ.get(f"{prefix}_SEARCH_ON_ADD"), default=False),
        prune_empty_roots=_parse_bool(os.environ.get(f"{prefix}_PRUNE_EMPTY_ROOTS"), default=False),
        auto_tag_from_folders=_parse_bool(
            os.environ.get(f"{prefix}_AUTO_TAG_FROM_FOLDERS"), default=False
        ),
        tag_file_name=os.environ.get(f"{prefix}_TAG_FILE", ".recursivarr-tags").strip(),
        tags=_parse_csv(os.environ.get(f"{prefix}_TAGS")) or (),
        video_extensions=video_exts,
        exclude_dirs=exclude_dirs,
        ignore_samples=_parse_bool(os.environ.get(f"{prefix}_IGNORE_SAMPLES"), default=True),
    )


def _parse_yaml_paths(item: dict) -> list[PathMapping]:
    if "paths" in item and item["paths"]:
        mappings: list[PathMapping] = []
        for entry in item["paths"]:
            if isinstance(entry, str):
                mappings.append(PathMapping(scan_path=entry, arr_path=entry))
            else:
                raw_tags = entry.get("tags") or ()
                if isinstance(raw_tags, str):
                    parsed_tags = tuple(t.strip() for t in raw_tags.split(",") if t.strip())
                else:
                    parsed_tags = tuple(str(t).strip() for t in raw_tags if str(t).strip())
                mappings.append(
                    PathMapping(
                        scan_path=entry["scan_path"],
                        arr_path=entry.get("arr_path", entry["scan_path"]),
                        library=str(entry.get("library", "")).strip(),
                        root_folder=str(entry.get("root_folder", "")).strip(),
                        quality_profile=entry.get("quality_profile"),
                        tags=parsed_tags,
                    )
                )
        return mappings
    if "scan_paths" in item and item["scan_paths"]:
        arr_paths = item.get("arr_paths") or []
        return [
            PathMapping(
                scan_path=sp,
                arr_path=arr_paths[i] if i < len(arr_paths) else sp,
            )
            for i, sp in enumerate(item["scan_paths"])
        ]
    return []


def load_config(config_file: str | None = None) -> AppConfig:
    """Load configuration from YAML file (if present) and/or environment variables."""
    cfg_path = Path(config_file or os.environ.get("CONFIG_FILE", "/config/config.yml"))
    raw: dict = {}
    if cfg_path.is_file():
        with cfg_path.open("r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}

    global_cfg = raw.get("global", {}) or {}
    instances: list[InstanceConfig] = []

    for item in raw.get("instances", []) or []:
        yaml_paths = _parse_yaml_paths(item)
        instances.append(
            InstanceConfig(
                name=item.get("name", item["type"]),
                type=item["type"].lower(),
                url=item["url"],
                api_key=str(item["api_key"]),
                scan_path=item.get("scan_path", ""),
                arr_path=item.get("arr_path", ""),
                paths=yaml_paths,
                mode=str(item.get("mode", "direct_import")).lower(),  # type: ignore[arg-type]
                ensure_base_root=_parse_bool(item.get("ensure_base_root"), default=True),
                auto_import=_parse_bool(item.get("auto_import"), default=False),
                quality_profile=item.get("quality_profile"),
                monitored=_parse_bool(item.get("monitored"), default=True),
                search_on_add=_parse_bool(item.get("search_on_add"), default=False),
                prune_empty_roots=_parse_bool(item.get("prune_empty_roots"), default=False),
                auto_tag_from_folders=_parse_bool(item.get("auto_tag_from_folders"), default=False),
                tag_file_name=str(item.get("tag_file_name", ".recursivarr-tags")).strip(),
                tags=tuple(item.get("tags", ()) or ()),
                video_extensions=tuple(item.get("video_extensions", DEFAULT_VIDEO_EXTS)),
                exclude_dirs=tuple(item.get("exclude_dirs", DEFAULT_EXCLUDE_DIRS)),
                ignore_samples=_parse_bool(item.get("ignore_samples"), default=True),
            )
        )

    existing_names = {inst.name.lower() for inst in instances}
    for prefix, arr_type, default_path in (
        ("RADARR", "radarr", "/movies"),
        ("SONARR", "sonarr", "/tv"),
    ):
        env_inst = _instance_from_env(prefix, arr_type, default_path)
        if env_inst and env_inst.name.lower() not in existing_names:
            instances.append(env_inst)

    scan_interval = int(
        os.environ.get("SCAN_INTERVAL_MINUTES", global_cfg.get("scan_interval_minutes", 60))
    )
    dry_run = _parse_bool(
        os.environ.get("DRY_RUN"), default=_parse_bool(global_cfg.get("dry_run"), default=False)
    )
    log_level = os.environ.get("LOG_LEVEL", global_cfg.get("log_level", "INFO")).upper()
    health_port = int(os.environ.get("HEALTH_PORT", global_cfg.get("health_port", 8787)))
    request_timeout = int(
        os.environ.get("REQUEST_TIMEOUT", global_cfg.get("request_timeout", 30))
    )

    raw_ignored = global_cfg.get("ignored_paths") or []
    ignored_paths = [str(p).strip().rstrip("/") for p in raw_ignored if str(p).strip()]

    default_sched_mode = "interval" if scan_interval > 0 else "off"
    schedule_mode = str(global_cfg.get("schedule_mode", default_sched_mode)).strip().lower()
    if schedule_mode not in ("off", "interval", "daily", "weekly", "monthly", "once"):
        schedule_mode = default_sched_mode
    schedule_time = str(global_cfg.get("schedule_time", "03:00")).strip() or "03:00"
    raw_days = global_cfg.get("schedule_days")
    if isinstance(raw_days, list):
        schedule_days = sorted({int(d) for d in raw_days if 0 <= int(d) <= 6})
    else:
        schedule_days = [0, 1, 2, 3, 4, 5, 6]
    schedule_day_of_month = max(1, min(31, int(global_cfg.get("schedule_day_of_month", 1))))
    schedule_date = str(global_cfg.get("schedule_date", "")).strip()
    watch_new_content = _parse_bool(global_cfg.get("watch_new_content"), default=False)
    watch_interval_seconds = max(15, int(global_cfg.get("watch_interval_seconds", 60)))
    skip_startup_scan_if_cached = _parse_bool(global_cfg.get("skip_startup_scan_if_cached"), default=True)
    plex_url = str(os.environ.get("PLEX_URL", global_cfg.get("plex_url", "")) or "").strip().rstrip("/")
    plex_token = str(os.environ.get("PLEX_TOKEN", global_cfg.get("plex_token", "")) or "").strip()
    plex_servers: list[PlexServerConfig] = []
    raw_plex = raw.get("plex_servers") or global_cfg.get("plex_servers") or []
    if isinstance(raw_plex, list):
        for entry in raw_plex:
            if not isinstance(entry, dict):
                continue
            u = str(entry.get("url", "") or "").strip().rstrip("/")
            t = str(entry.get("token", "") or "").strip()
            if not u or not t:
                continue
            plex_servers.append(
                PlexServerConfig(
                    name=str(entry.get("name", "Plex") or "Plex").strip(),
                    url=u,
                    token=t,
                    instances=list(entry.get("instances") or []),
                )
            )
    if not plex_servers and plex_url and plex_token:
        plex_servers.append(PlexServerConfig(name="Plex", url=plex_url, token=plex_token, instances=[]))

    return AppConfig(
        instances=instances,
        plex_servers=plex_servers,
        scan_interval_minutes=scan_interval,
        dry_run=dry_run,
        log_level=log_level,
        health_port=health_port,
        request_timeout=request_timeout,
        ignored_paths=ignored_paths,
        schedule_mode=schedule_mode,
        schedule_time=schedule_time,
        schedule_days=schedule_days,
        schedule_day_of_month=schedule_day_of_month,
        schedule_date=schedule_date,
        watch_new_content=watch_new_content,
        watch_interval_seconds=watch_interval_seconds,
        skip_startup_scan_if_cached=skip_startup_scan_if_cached,
        plex_url=plex_url,
        plex_token=plex_token,
    )


def save_config(config: AppConfig, config_file: str | None = None) -> Path:
    """Persist AppConfig to YAML so Web UI changes survive container restarts."""
    cfg_path = Path(config_file or os.environ.get("CONFIG_FILE", "/config/config.yml"))
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "global": {
            "scan_interval_minutes": config.scan_interval_minutes,
            "dry_run": config.dry_run,
            "log_level": config.log_level,
            "health_port": config.health_port,
            "request_timeout": config.request_timeout,
            "ignored_paths": list(config.ignored_paths),
            "schedule_mode": config.schedule_mode,
            "schedule_time": config.schedule_time,
            "schedule_days": list(config.schedule_days),
            "schedule_day_of_month": config.schedule_day_of_month,
            "schedule_date": config.schedule_date,
            "watch_new_content": config.watch_new_content,
            "watch_interval_seconds": config.watch_interval_seconds,
            "skip_startup_scan_if_cached": config.skip_startup_scan_if_cached,
            "plex_url": config.plex_url,
            "plex_token": config.plex_token,
        },
        "instances": [inst.to_yaml_dict() for inst in config.instances],
        "plex_servers": [p.to_yaml_dict() for p in config.plex_servers],
    }
    with cfg_path.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(payload, fh, sort_keys=False)
    return cfg_path
