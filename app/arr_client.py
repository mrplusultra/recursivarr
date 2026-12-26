from __future__ import annotations

import logging
import re
import time
from typing import Any

import requests

from app.config import ArrType

logger = logging.getLogger(__name__)

TAG_CLEAN_RE = re.compile(r"[^a-z0-9-]+")


def normalize_tag_label(raw: str) -> str:
    """Normalize a tag to Radarr/Sonarr v3 format (lowercase alphanumeric + hyphens)."""
    cleaned = raw.strip().lower().replace("_", "-").replace(" ", "-")
    cleaned = TAG_CLEAN_RE.sub("-", cleaned)
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-")
    return cleaned


def normalize_arr_path(path: str) -> str:
    cleaned = path.replace("\\", "/").rstrip("/")
    return cleaned or "/"


class ArrClient:
    """Thin client for Radarr v3 and Sonarr v3 APIs."""

    def __init__(
        self,
        url: str,
        api_key: str,
        arr_type: ArrType,
        timeout: int = 30,
    ) -> None:
        self.base_url = url.rstrip("/")
        self.arr_type = arr_type
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-Api-Key": api_key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self.base_url}/api/v3/{endpoint.lstrip('/')}"
        retry_statuses = {429, 502, 503, 504}
        resp = None
        for attempt in range(4):
            try:
                resp = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    json=json_body,
                    timeout=self.timeout,
                )
            except (requests.ConnectionError, requests.Timeout) as exc:
                if method.upper() != "GET" or attempt == 3:
                    raise
                delay = min(1.0 * (2 ** attempt), 6.0)
                logger.warning(
                    "%s from %s (attempt %d/4) — retrying in %.1fs",
                    type(exc).__name__,
                    url,
                    attempt + 1,
                    delay,
                )
                time.sleep(delay)
                continue
            if resp.status_code not in retry_statuses or attempt == 3:
                break
            delay = min(1.0 * (2 ** attempt), 6.0)
            logger.warning(
                "Transient HTTP %s from %s (attempt %d/4) — retrying in %.1fs",
                resp.status_code,
                url,
                attempt + 1,
                delay,
            )
            time.sleep(delay)
        assert resp is not None
        if resp.status_code >= 400:
            detail = ""
            try:
                err_body = resp.json()
                if isinstance(err_body, list):
                    msgs = [
                        f"{e.get('propertyName', '')}: {e.get('errorMessage', '')}".strip(": ")
                        for e in err_body
                        if isinstance(e, dict) and (e.get("errorMessage") or e.get("message"))
                    ]
                    detail = "; ".join(msgs)
                elif isinstance(err_body, dict):
                    detail = str(err_body.get("message") or err_body.get("errorMessage") or "")
            except Exception:
                detail = (resp.text or "").strip()[:300]
            msg = f"{resp.status_code} {resp.reason} for {url}"
            if detail:
                msg = f"{msg} — {detail}"
            raise requests.HTTPError(msg, response=resp)
        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    def get_status(self) -> dict[str, Any]:
        return self._request("GET", "system/status")

    def get_root_folders(self) -> list[dict[str, Any]]:
        return self._request("GET", "rootfolder")

    def add_root_folder(self, path: str) -> dict[str, Any]:
        return self._request("POST", "rootfolder", json_body={"path": path})

    def delete_root_folder(self, folder_id: int) -> None:
        self._request("DELETE", f"rootfolder/{folder_id}")

    def get_quality_profiles(self) -> list[dict[str, Any]]:
        return self._request("GET", "qualityprofile")

    def get_tags(self) -> list[dict[str, Any]]:
        return self._request("GET", "tag")

    def create_tag(self, label: str) -> dict[str, Any]:
        return self._request("POST", "tag", json_body={"label": label})

    def ensure_tags(
        self,
        labels: list[str],
        tag_cache: dict[str, int] | None = None,
    ) -> list[int]:
        if not labels:
            return []
        if tag_cache is None:
            tag_cache = {
                str(t.get("label", "")).lower(): int(t["id"])
                for t in self.get_tags()
                if t.get("label") and t.get("id") is not None
            }
        tag_ids: list[int] = []
        for raw_label in labels:
            label = normalize_tag_label(raw_label)
            if not label:
                continue
            if label not in tag_cache:
                created = self.create_tag(label)
                tag_cache[label] = int(created["id"])
            if tag_cache[label] not in tag_ids:
                tag_ids.append(tag_cache[label])
        return tag_ids

    def get_existing_media(self) -> list[dict[str, Any]]:
        endpoint = "movie" if self.arr_type == "radarr" else "series"
        return self._request("GET", endpoint)

    def lookup_media(self, term: str) -> list[dict[str, Any]]:
        endpoint = "movie/lookup" if self.arr_type == "radarr" else "series/lookup"
        return self._request("GET", endpoint, params={"term": term})

    def add_movie(
        self,
        lookup_item: dict[str, Any],
        path: str,
        root_folder_path: str,
        quality_profile_id: int,
        monitored: bool = True,
        search_on_add: bool = False,
        tags: list[int] | None = None,
    ) -> dict[str, Any]:
        payload = dict(lookup_item)
        for k in ("id", "movieFile", "statistics", "hasFile", "sizeOnDisk", "added"):
            payload.pop(k, None)
        payload.update(
            {
                "title": lookup_item["title"],
                "tmdbId": lookup_item["tmdbId"],
                "qualityProfileId": quality_profile_id,
                "path": path,
                "rootFolderPath": root_folder_path,
                "monitored": monitored,
                "minimumAvailability": "released",
                "tags": tags or [],
                "addOptions": {
                    "monitor": "movieOnly",
                    "searchForMovie": search_on_add,
                },
            }
        )
        return self._request("POST", "movie", json_body=payload)

    def add_series(
        self,
        lookup_item: dict[str, Any],
        path: str,
        root_folder_path: str,
        quality_profile_id: int,
        monitored: bool = True,
        search_on_add: bool = False,
        tags: list[int] | None = None,
    ) -> dict[str, Any]:
        payload = dict(lookup_item)
        for k in ("id", "statistics", "nextAiring", "previousAiring", "added"):
            payload.pop(k, None)
        payload.setdefault("languageProfileId", 1)
        if not payload.get("seriesType"):
            payload["seriesType"] = "standard"
        payload.update(
            {
                "title": lookup_item["title"],
                "tvdbId": lookup_item["tvdbId"],
                "qualityProfileId": quality_profile_id,
                "path": path,
                "rootFolderPath": root_folder_path,
                "monitored": monitored,
                "seasonFolder": True,
                "tags": tags or [],
                "addOptions": {
                    "monitor": "all",
                    "searchForMissingEpisodes": search_on_add,
                    "searchForCutoffUnmetEpisodes": False,
                },
            }
        )
        return self._request("POST", "series", json_body=payload)

    def delete_movie(self, movie_id: int) -> None:
        """Unregister a movie from Radarr without deleting files on disk."""
        self._request(
            "DELETE",
            f"movie/{movie_id}",
            params={"deleteFiles": "false", "addImportExclusion": "false"},
        )

    def delete_series(self, series_id: int) -> None:
        """Unregister a series from Sonarr without deleting files on disk."""
        self._request(
            "DELETE",
            f"series/{series_id}",
            params={"deleteFiles": "false", "addImportListExclusion": "false"},
        )

    def update_media_path(
        self,
        item: dict[str, Any],
        new_path: str,
        new_root_folder: str | None = None,
    ) -> dict[str, Any]:
        """Update a movie/series path in Radarr/Sonarr without moving files on disk."""
        endpoint = "movie" if self.arr_type == "radarr" else "series"
        media_id = item["id"]
        payload = dict(item)
        payload["path"] = new_path
        if new_root_folder:
            payload["rootFolderPath"] = new_root_folder
        return self._request(
            "PUT",
            f"{endpoint}/{media_id}",
            params={"moveFiles": "false"},
            json_body=payload,
        )

    def refresh_media(self, media_id: int) -> dict[str, Any]:
        """Trigger RefreshMovie / RefreshSeries & disk rescan in Radarr/Sonarr."""
        if self.arr_type == "radarr":
            body: dict[str, Any] = {"name": "RefreshMovie", "movieIds": [media_id]}
        else:
            body = {"name": "RefreshSeries", "seriesId": media_id}
        return self._request("POST", "command", json_body=body)

    def get_rename_preview(self, media_id: int) -> list[dict[str, Any]]:
        """Preview native Radarr/Sonarr file renames using the user's configured Arr naming rules."""
        param_key = "movieId" if self.arr_type == "radarr" else "seriesId"
        return self._request("GET", "rename", params={param_key: media_id}) or []

    def run_rename_files(self, media_id: int, file_ids: list[int]) -> dict[str, Any]:
        """Trigger native Radarr/Sonarr RenameFiles command for the given file IDs."""
        id_key = "movieId" if self.arr_type == "radarr" else "seriesId"
        return self._request(
            "POST",
            "command",
            json_body={
                "name": "RenameFiles",
                id_key: media_id,
                "files": file_ids,
            },
        )

    def get_episodes(self, series_id: int) -> list[dict[str, Any]]:
        """List all episodes for a Sonarr series (for Manual Episode Mapping)."""
        return self._request("GET", "episode", params={"seriesId": series_id}) or []

    def get_manual_import(
        self, folder: str, series_id: int | None = None
    ) -> list[dict[str, Any]]:
        """Inspect video files in a folder via Sonarr's ManualImport API."""
        params: dict[str, Any] = {
            "folder": folder,
            "filterExistingFiles": "false",
        }
        if series_id is not None:
            params["seriesId"] = series_id
        return self._request("GET", "manualimport", params=params) or []

    def run_manual_import(
        self, files: list[dict[str, Any]], import_mode: str = "auto"
    ) -> dict[str, Any]:
        """Apply explicit file-to-episode mappings in Sonarr without requiring manual file renames."""
        return self._request(
            "POST",
            "command",
            json_body={
                "name": "ManualImport",
                "files": files,
                "importMode": import_mode,
            },
        )

