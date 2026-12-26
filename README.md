# Recursivarr

A lightweight Docker container that recursively scans deeply nested media libraries (movies and TV shows at any subfolder depth) and automatically imports them into **Radarr** and **Sonarr** using your API keys—**without creating extra root folders**.

## How It Works

Radarr and Sonarr's UI Library Import only looks 1 level deep inside a Root Folder, which forces users with nested folders (e.g., `/movies/Genre/Action/90s/Die Hard (1988)/` or `/tv/Anime/Shonen/Attack on Titan/Season 01/`) to either flatten their library or add dozens/hundreds of Root Folders.

Their v3 APIs, however, accept an explicit deep `path` for each movie or series while keeping a single top-level Root Folder (`/movies` or `/tv`):

1. Mounts your media library **read-only** (`:ro`) so it can never touch your files.
2. Recursively walks your folders to any depth for both **Movies (Radarr)** and **TV Shows (Sonarr)**, skipping hidden/NAS dirs (`@eaDir`, `#recycle`, `.recycle`) and sample files.
3. Resolves the true movie/series folder by walking above nested extras (`Featurettes`, `Extras`, `Trailers`, `BDMV`, `VIDEO_TS`) and season folders (`Season 01`, `S01`, `Specials`, etc.).
4. **Default mode (`direct_import`)**:
   - Keeps **only your single top-level root folder** (`/movies` or `/tv`)—never registers subfolders as root folders.
   - Looks up each discovered movie/show via Radarr/Sonarr's API (supporting `{tmdb-...}`, `{tvdb-...}`, `{imdb-...}` tags, `Title (Year)`, and release-named folders).
   - Skips anything already in Radarr/Sonarr (by path or TMDB/TVDB ID).
   - Imports each new movie/show directly at its exact deep path (`POST /api/v3/movie` or `POST /api/v3/series`), which triggers Radarr/Sonarr to scan and link the existing video files automatically.
5. **Optional mode (`register_roots`)**: If you prefer clicking through Radarr/Sonarr's Library Import UI instead of auto-importing, set `RADARR_MODE=register_roots` / `SONARR_MODE=register_roots`.

## Quick Start (Docker Compose)

1. Edit `docker-compose.yml` with your Radarr/Sonarr URLs, API keys, quality profile, and host media paths.
2. Start with `DRY_RUN=true` first to verify matched movies/shows in the logs without making any changes:
   ```bash
   docker compose up --build
   ```
3. Once the logs look right, set `DRY_RUN=false` and run in the background:
   ```bash
   docker compose up -d
   ```

## Unraid Setup

Install **Recursivarr** from the **Apps** tab (Community Applications), or add the template manually from `unraid/recursivarr.xml`. It uses the published image `ghcr.io/mrplusultra/recursivarr:latest` and starts in Dry Run mode.

To set the container up by hand instead:

1. Pull the image (or build it locally with `docker build -t recursivarr:local .`).
2. Add a new Docker container in Unraid with:
   - **Repository**: `ghcr.io/mrplusultra/recursivarr:latest`
   - **Paths** (Read Only):
     - `/mnt/user/data/media/movies` -> `/movies` (`ro`)
     - `/mnt/user/data/media/tv` -> `/tv` (`ro`)
   - **Variables**:
     - `RADARR_URL`: `http://<unraid-ip>:7878`
     - `RADARR_API_KEY`: `<your Radarr API key>`
     - `RADARR_SCAN_PATH`: `/movies`
     - `RADARR_ARR_PATH`: `/movies` *(must match the path inside your Radarr container)*
     - `RADARR_QUALITY_PROFILE`: `HD-1080p` *(optional; defaults to first profile)*
     - `SONARR_URL`: `http://<unraid-ip>:8989`
     - `SONARR_API_KEY`: `<your Sonarr API key>`
     - `SONARR_SCAN_PATH`: `/tv`
     - `SONARR_ARR_PATH`: `/tv`
     - `SONARR_QUALITY_PROFILE`: `HD-1080p`
     - `DRY_RUN`: `true` *(switch to `false` after checking logs)*
     - `SCAN_INTERVAL_MINUTES`: `60` *(or `0` for one-shot)*

## Multiple Instances (YAML Config)

Mount `config.yml` (see `config.example.yml`) to `/config/config.yml` to configure multiple Radarr/Sonarr instances (e.g., Radarr + Radarr 4K + Sonarr Anime).

## HTTP Endpoints

When running on a schedule (`SCAN_INTERVAL_MINUTES > 0`, `HEALTH_PORT=8787`):
- `GET /health` — container health check
- `GET /status` — last scan timestamp and per-instance results
- `POST /scan` — trigger an immediate scan on demand:
  ```bash
  curl -X POST http://localhost:8787/scan
  ```

## One-Shot CLI Run

```bash
docker run --rm \
  -v /mnt/user/data/media/movies:/movies:ro \
  -v /mnt/user/data/media/tv:/tv:ro \
  -e RADARR_URL=http://YOUR-SERVER-IP:7878 \
  -e RADARR_API_KEY=your_radarr_key \
  -e SONARR_URL=http://YOUR-SERVER-IP:8989 \
  -e SONARR_API_KEY=your_sonarr_key \
  recursivarr:local --once --dry-run
```

## License

[MIT](LICENSE)
