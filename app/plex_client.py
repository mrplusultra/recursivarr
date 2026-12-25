from __future__ import annotations

import logging
import posixpath
import re
from dataclasses import dataclass, field
from typing import Any

import requests

logger = logging.getLogger(__name__)

_GUID_RE = re.compile(r"(tmdb|tvdb|imdb)://([^/?#]+)", re.IGNORECASE)


def _norm_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


@dataclass
class PlexIndex:
    server_name: str = ""
    sections: list[dict[str, Any]] = field(default_factory=list)
    movies_by_tmdb: dict[str, str] = field(default_factory=dict)
    shows_by_tvdb: dict[str, str] = field(default_factory=dict)
    movies_by_folder: dict[str, str] = field(default_factory=dict)
    shows_by_folder: dict[str, str] = field(default_factory=dict)
    movies_by_title: dict[str, str] = field(default_factory=dict)
    shows_by_title: dict[str, str] = field(default_factory=dict)
    movies_folder_to_tmdb: dict[str, tuple[str, str]] = field(default_factory=dict)
    shows_folder_to_tvdb: dict[str, tuple[str, str]] = field(default_factory=dict)

    def lookup_id_by_folder(self, arr_type: str, folder_name: str) -> tuple[str, str] | None:
        """Return (tmdb_or_tvdb_id, plex_title) if Plex matched this exact folder on disk."""
        fk = _norm_key(folder_name)
        if not fk:
            return None
        if arr_type == "radarr":
            return self.movies_folder_to_tmdb.get(fk)
        return self.shows_folder_to_tvdb.get(fk)

    def match_item(
        self,
        arr_type: str,
        external_id: Any = None,
        folder_name: str = "",
        title: str | None = None,
    ) -> tuple[bool, str]:
        ext_str = str(external_id).strip() if external_id is not None else ""
        if arr_type == "radarr":
            if ext_str and ext_str in self.movies_by_tmdb:
                return True, self.movies_by_tmdb[ext_str]
            fk = _norm_key(folder_name)
            if fk and fk in self.movies_by_folder:
                return True, self.movies_by_folder[fk]
            tk = _norm_key(title or "")
            if tk and tk in self.movies_by_title:
                return True, self.movies_by_title[tk]
        else:
            if ext_str and ext_str in self.shows_by_tvdb:
                return True, self.shows_by_tvdb[ext_str]
            fk = _norm_key(folder_name)
            if fk and fk in self.shows_by_folder:
                return True, self.shows_by_folder[fk]
            tk = _norm_key(title or "")
            if tk and tk in self.shows_by_title:
                return True, self.shows_by_title[tk]
        return False, ""


class PlexClient:
    """Lightweight Plex Media Server API client for verifying library sync status."""

    def __init__(self, url: str, token: str, timeout: int = 15) -> None:
        self.url = url.strip().rstrip("/")
        self.token = token.strip()
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-Plex-Token": self.token,
                "Accept": "application/json",
            }
        )

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        resp = self.session.get(
            f"{self.url}{path}",
            params=params,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def test_connection(self) -> dict[str, Any]:
        root = self._get("/").get("MediaContainer", {})
        sec_data = self._get("/library/sections").get("MediaContainer", {})
        dirs = sec_data.get("Directory") or []
        sections = [
            {
                "key": str(d.get("key", "")),
                "title": str(d.get("title", "")),
                "type": str(d.get("type", "")),
            }
            for d in dirs
            if d.get("type") in ("movie", "show")
        ]
        return {
            "server_name": str(root.get("friendlyName", "Plex Media Server")),
            "version": str(root.get("version", "")),
            "sections": sections,
        }

    def refresh_sections(self, media_type: str | None = None) -> list[str]:
        """Trigger a Plex library scan on matching sections ('movie', 'show', or all)."""
        info = self.test_connection()
        refreshed: list[str] = []
        for sec in info["sections"]:
            if media_type and sec["type"] != media_type:
                continue
            resp = self.session.get(
                f"{self.url}/library/sections/{sec['key']}/refresh",
                timeout=self.timeout,
            )
            resp.raise_for_status()
            refreshed.append(sec["title"])
        return refreshed

    def build_index(self) -> PlexIndex:
        info = self.test_connection()
        idx = PlexIndex(server_name=info["server_name"], sections=info["sections"])

        for sec in info["sections"]:
            sec_key = sec["key"]
            sec_type = sec["type"]
            try:
                data = self._get(
                    f"/library/sections/{sec_key}/all",
                    params={"includeGuids": 1},
                )
            except Exception as exc:
                logger.warning("Failed to read Plex section '%s': %s", sec["title"], exc)
                continue

            for item in (data.get("MediaContainer", {}).get("Metadata") or []):
                title = str(item.get("title", "")).strip()
                t_norm = _norm_key(title)

                # Extract TMDB / TVDB IDs from Guid list or legacy guid field
                guids: list[str] = []
                if item.get("guid"):
                    guids.append(str(item["guid"]))
                for g in (item.get("Guid") or []):
                    if isinstance(g, dict) and g.get("id"):
                        guids.append(str(g["id"]))

                tmdb_id = ""
                tvdb_id = ""
                for g_str in guids:
                    for m in _GUID_RE.finditer(g_str):
                        prov, val = m.group(1).lower(), m.group(2).strip()
                        if sec_type == "movie" and prov == "tmdb":
                            idx.movies_by_tmdb[val] = title
                            if not tmdb_id:
                                tmdb_id = val
                        elif sec_type == "show" and prov == "tvdb":
                            idx.shows_by_tvdb[val] = title
                            if not tvdb_id:
                                tvdb_id = val

                if sec_type == "movie":
                    if t_norm:
                        idx.movies_by_title[t_norm] = title
                    for media in (item.get("Media") or []):
                        for part in (media.get("Part") or []):
                            fp = str(part.get("file", "")).replace("\\", "/")
                            if fp:
                                folder = posixpath.basename(posixpath.dirname(fp))
                                fk = _norm_key(folder)
                                if fk:
                                    idx.movies_by_folder[fk] = title
                                    if tmdb_id:
                                        idx.movies_folder_to_tmdb[fk] = (tmdb_id, title)
                elif sec_type == "show":
                    if t_norm:
                        idx.shows_by_title[t_norm] = title
                    for loc in (item.get("Location") or []):
                        lp = str(loc.get("path", "")).replace("\\", "/").rstrip("/")
                        if lp:
                            fk = _norm_key(posixpath.basename(lp))
                            if fk:
                                idx.shows_by_folder[fk] = title
                                if tvdb_id:
                                    idx.shows_folder_to_tvdb[fk] = (tvdb_id, title)

        return idx
