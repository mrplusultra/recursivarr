from __future__ import annotations

UI_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Recursivarr — Recursive Media Importer for Radarr &amp; Sonarr</title>
  <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
  <link rel="apple-touch-icon" href="/icon.png" />
  <style>
    :root {
      --bg: #111318;
      --panel: #1a1d24;
      --panel-2: #222631;
      --border: #2c3140;
      --text: #e6e9f0;
      --muted: #939bb0;
      --radarr: #ffc230;
      --sonarr: #35c5f4;
      --accent: #7c6cf6;
      --green: #2ecc71;
      --amber: #f39c12;
      --red: #e74c3c;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
    }
    header {
      background: var(--panel);
      border-bottom: 1px solid var(--border);
      padding: 14px 24px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      position: sticky;
      top: 0;
      z-index: 20;
    }
    .brand { display: flex; align-items: center; gap: 12px; }
    .logo {
      width: 36px; height: 36px; border-radius: 9px;
      background: linear-gradient(135deg, var(--accent), var(--sonarr));
      display: grid; place-items: center;
      font-weight: 800; color: #0e1015; font-size: 18px;
    }
    .brand h1 { margin: 0; font-size: 18px; letter-spacing: 0.2px; }
    .brand .sub { font-size: 12px; color: var(--muted); }
    .actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
    button {
      background: var(--panel-2);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 7px 13px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.15s, border-color 0.15s, opacity 0.15s;
    }
    button:hover:not(:disabled) { background: #2b3040; border-color: #464e66; }
    button.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
    button.primary:hover:not(:disabled) { background: #6b5be6; }
    button.danger { background: rgba(231, 76, 60, 0.14); border-color: rgba(231, 76, 60, 0.4); color: #f58a7e; }
    button.danger:hover:not(:disabled) { background: rgba(231, 76, 60, 0.26); }
    button.sm { padding: 4px 10px; font-size: 12px; }
    button:disabled { opacity: 0.45; cursor: not-allowed; }
    .pill {
      display: inline-flex; align-items: center; gap: 5px;
      padding: 3px 9px; border-radius: 999px;
      font-size: 11px; font-weight: 700; letter-spacing: 0.2px;
      white-space: nowrap;
    }
    .pill.green { background: rgba(46, 204, 113, 0.15); color: var(--green); border: 1px solid rgba(46, 204, 113, 0.35); }
    .pill.amber { background: rgba(243, 156, 18, 0.15); color: var(--amber); border: 1px solid rgba(243, 156, 18, 0.35); }
    .pill.muted { background: rgba(147, 155, 176, 0.14); color: var(--muted); border: 1px solid var(--border); }
    .pill.red { background: rgba(231, 76, 60, 0.15); color: var(--red); border: 1px solid rgba(231, 76, 60, 0.35); }
    .pill.radarr { background: rgba(255, 194, 48, 0.14); color: var(--radarr); border: 1px solid rgba(255, 194, 48, 0.35); }
    .pill.sonarr { background: rgba(53, 197, 244, 0.14); color: var(--sonarr); border: 1px solid rgba(53, 197, 244, 0.35); }
    .pill.accent { background: rgba(124, 108, 246, 0.16); color: #b8afff; border: 1px solid rgba(124, 108, 246, 0.38); }
    .tag-chip {
      display: inline-block;
      padding: 1px 7px; border-radius: 5px;
      font-size: 11px; font-weight: 600;
      background: rgba(53, 197, 244, 0.12); color: #8adcf8;
      border: 1px solid rgba(53, 197, 244, 0.28);
      margin: 1px 3px 1px 0;
    }

    main { max-width: 1260px; margin: 0 auto; padding: 18px 24px 48px; }
    .status-strip {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
      gap: 10px; font-size: 12px; color: var(--muted);
      margin-bottom: 14px;
    }
    .grid-stats {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 12px; margin-bottom: 16px;
    }
    .card {
      background: var(--panel); border: 1px solid var(--border);
      border-radius: 10px; padding: 12px 16px;
    }
    .card .label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: var(--muted); }
    .card .value { font-size: 24px; font-weight: 700; margin-top: 2px; }
    .card .hint { font-size: 11px; color: var(--muted); margin-top: 2px; }

    .tabs-bar {
      display: flex; align-items: center; justify-content: space-between;
      gap: 8px; border-bottom: 1px solid var(--border);
      margin-bottom: 16px; flex-wrap: wrap;
    }
    .tabs { display: flex; gap: 4px; flex-wrap: wrap; }
    .tab {
      background: transparent; border: none; border-bottom: 2px solid transparent;
      border-radius: 0; padding: 9px 14px; color: var(--muted); font-size: 13px;
    }
    .tab.active { color: var(--text); border-bottom-color: var(--accent); }
    .tab-panel { display: none; }
    .tab-panel.active { display: block; }

    .search-bar {
      display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
      background: var(--panel); border: 1px solid var(--border);
      border-radius: 10px; padding: 10px 14px; margin-bottom: 14px;
    }
    .search-bar input[type="text"] { flex: 1; min-width: 240px; }
    .filter-group { display: flex; gap: 5px; flex-wrap: wrap; align-items: center; }
    .filter-btn {
      padding: 5px 11px; font-size: 12px; border-radius: 999px;
      background: var(--panel-2); color: var(--muted); border: 1px solid var(--border);
    }
    .filter-btn.active { background: var(--accent); border-color: var(--accent); color: #fff; }
    .filter-btn.active.radarr { background: rgba(255, 194, 48, 0.22); border-color: var(--radarr); color: var(--radarr); }
    .filter-btn.active.sonarr { background: rgba(53, 197, 244, 0.22); border-color: var(--sonarr); color: var(--sonarr); }

    .panel {
      background: var(--panel); border: 1px solid var(--border);
      border-radius: 10px; margin-bottom: 16px; overflow: hidden;
    }
    .panel-header {
      padding: 11px 16px; background: var(--panel-2);
      border-bottom: 1px solid var(--border);
      display: flex; flex-wrap: wrap; align-items: center;
      justify-content: space-between; gap: 10px;
    }
    .panel-title { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 14px; }
    .panel-body { padding: 14px 16px; }

    .root-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; align-items: center; }
    .chip {
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 12px; background: #14171f; border: 1px solid var(--border);
      padding: 3px 9px; border-radius: 6px; color: #c7d0e6;
    }

    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    .table-scroll {
      max-height: 62vh; overflow-y: auto; overflow-x: auto;
      border: 1px solid var(--border); border-radius: 8px;
    }
    .table-scroll thead th {
      position: sticky; top: 0; z-index: 2;
      background: var(--panel-2);
      box-shadow: inset 0 -1px 0 var(--border);
    }
    th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }
    th {
      font-size: 11px; text-transform: uppercase; letter-spacing: 0.45px;
      color: var(--muted); font-weight: 600;
    }
    tr:last-child td { border-bottom: none; }
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; color: #c7d0e6; word-break: break-all; }
    .depth { font-size: 11px; padding: 2px 7px; border-radius: 999px; background: rgba(124, 108, 246, 0.16); color: #b8afff; white-space: nowrap; }

    .arr-mock { border-radius: 10px; border: 1px solid var(--border); overflow: hidden; background: #181a20; margin-bottom: 16px; }
    .arr-topbar { padding: 10px 16px; display: flex; align-items: center; justify-content: space-between; font-weight: 700; font-size: 14px; }
    .arr-topbar.radarr { background: #262115; border-bottom: 2px solid var(--radarr); color: var(--radarr); }
    .arr-topbar.sonarr { background: #13232b; border-bottom: 2px solid var(--sonarr); color: var(--sonarr); }
    .arr-section { padding: 14px 16px; border-bottom: 1px solid var(--border); }
    .arr-section:last-child { border-bottom: none; }
    .arr-section h4 { margin: 0 0 8px; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; color: var(--muted); }

    .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 12px; margin-bottom: 12px; }
    .field { display: flex; flex-direction: column; gap: 5px; }
    .field.full { grid-column: 1 / -1; }
    .field label { font-size: 12px; color: var(--muted); font-weight: 600; }
    .field .help { font-size: 11px; color: var(--muted); }
    .input-row { display: flex; gap: 6px; align-items: center; }
    .input-row input { flex: 1; }
    .check-row { display: flex; align-items: center; gap: 8px; font-size: 13px; cursor: pointer; }
    .check-row input[type="checkbox"] { width: 15px; height: 15px; accent-color: var(--accent); cursor: pointer; }

    .tab:focus { outline: none; }
    .tab:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
    .dry-toggle {
      display: inline-flex; align-items: center; gap: 7px; padding: 5px 10px;
      border-radius: 999px; border: 1px solid var(--border); background: var(--panel-2);
      font-size: 12px; font-weight: 600; cursor: pointer; user-select: none;
    }
    .dry-toggle input { display: none; }
    .dry-toggle .track {
      width: 30px; height: 16px; border-radius: 999px; background: #2c3244;
      position: relative; transition: background 0.15s;
    }
    .dry-toggle .track::after {
      content: ''; position: absolute; top: 2px; left: 2px; width: 12px; height: 12px;
      border-radius: 50%; background: #cbd5e1; transition: transform 0.15s, background 0.15s;
    }
    .dry-toggle input:checked + .track { background: rgba(245, 176, 65, 0.35); }
    .dry-toggle input:checked + .track::after { transform: translateX(14px); background: var(--amber); }
    .dry-toggle.live { border-color: rgba(46, 204, 113, 0.45); color: var(--green); }
    .dry-toggle.dry { border-color: rgba(245, 176, 65, 0.45); color: var(--amber); }
    textarea, input[type="text"], input[type="password"], input[type="url"], input[type="number"], select {
      background: #14171f; color: var(--text); border: 1px solid var(--border);
      border-radius: 7px; padding: 8px 10px; font-size: 13px;
    }
    textarea { width: 100%; min-height: 150px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; }
    .notice {
      padding: 10px 14px; border-radius: 8px; font-size: 13px; margin-bottom: 12px;
      background: rgba(124, 108, 246, 0.12); border: 1px solid rgba(124, 108, 246, 0.35); color: #d5d0ff;
    }
    .notice.ok { background: rgba(46, 204, 113, 0.12); border-color: rgba(46, 204, 113, 0.35); color: #9ff0bf; }
    .notice.err { background: rgba(231, 76, 60, 0.12); border-color: rgba(231, 76, 60, 0.35); color: #f7a69d; }
    .empty { color: var(--muted); font-size: 13px; padding: 14px 0; }
    .wizard {
      background: linear-gradient(135deg, rgba(124,108,246,0.14), rgba(53,197,244,0.08));
      border: 1px solid rgba(124,108,246,0.4); border-radius: 12px; padding: 20px; margin-bottom: 16px;
    }
    .wizard-steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-top: 14px; }
    .wizard-step { background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 12px; }
    .wizard-step strong { display: block; font-size: 13px; margin-bottom: 4px; }
    .wizard-step span { font-size: 12px; color: var(--muted); }

    /* Modal */
    .modal-backdrop {
      position: fixed; inset: 0; background: rgba(0, 0, 0, 0.68);
      display: none; align-items: center; justify-content: center; z-index: 50; padding: 20px;
    }
    .modal-backdrop.open { display: flex; }
    .modal {
      background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
      width: 100%; max-width: 560px; max-height: 82vh; display: flex; flex-direction: column; overflow: hidden;
    }
    .modal-head {
      padding: 14px 18px; background: var(--panel-2); border-bottom: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between; font-weight: 700; font-size: 15px;
    }
    .modal-body { padding: 16px 18px; overflow-y: auto; font-size: 13px; }
    .modal-foot {
      padding: 12px 18px; border-top: 1px solid var(--border); background: var(--panel-2);
      display: flex; justify-content: flex-end; gap: 8px;
    }
    .dir-item {
      display: flex; align-items: center; justify-content: space-between;
      padding: 8px 10px; border-radius: 7px; cursor: pointer;
      border: 1px solid transparent; margin-bottom: 4px;
    }
    .dir-item:hover { background: var(--panel-2); border-color: var(--border); }
    .fix-inline { display: flex; gap: 6px; align-items: center; margin-top: 6px; }
    .fix-inline input { padding: 4px 8px; font-size: 12px; width: 145px; }

    /* Setup Wizard */
    .modal.wide { max-width: 720px; }
    .wiz-steps { display: flex; gap: 8px; margin-bottom: 16px; }
    .wiz-step {
      flex: 1; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--border);
      background: var(--bg); font-size: 12px; color: var(--muted); display: flex; align-items: center; gap: 8px;
    }
    .wiz-step .num {
      width: 20px; height: 20px; border-radius: 50%; background: var(--panel-2);
      display: inline-flex; align-items: center; justify-content: center; font-weight: 700; font-size: 11px;
    }
    .wiz-step.active { border-color: var(--accent); color: var(--text); background: rgba(124, 108, 246, 0.12); }
    .wiz-step.active .num { background: var(--accent); color: #fff; }
    .wiz-step.done { border-color: rgba(46, 204, 113, 0.4); color: var(--green); }
    .wiz-step.done .num { background: rgba(46, 204, 113, 0.25); color: var(--green); }
    .wiz-pane { display: none; }
    .wiz-pane.active { display: block; }
    .wiz-lib-row {
      display: grid; grid-template-columns: 0.9fr 1fr 1.5fr 0.9fr 0.8fr auto; gap: 8px; align-items: center;
      padding: 8px; border: 1px solid var(--border); border-radius: 8px; background: var(--bg); margin-bottom: 8px;
    }
    .wiz-lib-row input, .wiz-lib-row select { width: 100%; padding: 6px 8px; font-size: 12px; }
    .wiz-tip {
      background: rgba(124, 108, 246, 0.08); border: 1px solid rgba(124, 108, 246, 0.25);
      border-radius: 8px; padding: 10px 12px; font-size: 12px; color: var(--text); margin-bottom: 14px;
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <div class="logo">R</div>
      <div>
        <h1>Recursivarr</h1>
        <div class="sub">Deep recursive importer for Radarr &amp; Sonarr — zero extra root folders</div>
      </div>
    </div>
    <div class="actions">
      <label id="hdr-dry-wrap" class="dry-toggle dry" title="Toggle Dry Run preview mode vs Live auto-import">
        <input type="checkbox" id="hdr-dry-toggle" checked onchange="toggleDryRunMode(this.checked)" />
        <span class="track"></span>
        <span id="hdr-dry-label">Dry Run: ON</span>
      </label>
      <button id="btn-setup-wizard" style="display:none;" onclick="openSetupWizard()">Setup Wizard</button>
      <button id="btn-scan" onclick="triggerScan()">Scan Now</button>
      <button id="btn-cancel-scan" class="danger" style="display:none;" onclick="cancelActiveScan()">Cancel Scan</button>
      <button id="btn-import-sel" class="primary" style="display:none;" onclick="openImportModal()" disabled>Import Selected (0)</button>
    </div>
  </header>

  <main>
    <div class="status-strip">
      <div id="scan-timestamps">Waiting for first scan...</div>
      <div id="scan-live-indicator"></div>
    </div>

    <div id="scan-outcome-banner"></div>

    <div id="onboarding-wizard"></div>

    <div class="grid-stats" id="kpi-strip">
      <div class="card">
        <div class="label">Configured Apps</div>
        <div class="value" id="stat-apps">—</div>
        <div class="hint" id="stat-apps-hint">Radarr / Sonarr</div>
      </div>
      <div class="card">
        <div class="label">Scan Paths</div>
        <div class="value" id="stat-paths">—</div>
        <div class="hint">Walked recursively to any depth</div>
      </div>
      <div class="card">
        <div class="label">Media Folders Found</div>
        <div class="value" id="stat-media">—</div>
        <div class="hint" id="stat-media-hint">Ready / imported</div>
      </div>
      <div class="card">
        <div class="label">Root Folders in Arr</div>
        <div class="value" id="stat-roots">—</div>
        <div class="hint">Zero extra subfolder roots</div>
      </div>
    </div>

    <div class="tabs-bar">
      <div class="tabs">
        <button class="tab active" data-tab="discovered" onclick="switchTab('discovered', this)">Discover &amp; Import</button>
        <button class="tab" data-tab="radarr-preview" onclick="switchTab('radarr-preview', this)">Radarr Preview</button>
        <button class="tab" data-tab="sonarr-preview" onclick="switchTab('sonarr-preview', this)">Sonarr Preview</button>
        <button class="tab" data-tab="connections" onclick="switchTab('connections', this)">Connections &amp; Tags</button>
        <button class="tab" data-tab="settings" onclick="switchTab('settings', this)">Settings</button>
      </div>
      <button class="tab" data-tab="simulator" onclick="switchTab('simulator', this)" style="font-size:12px;">Tools: Path Tester</button>
    </div>

    <!-- TAB 1: DISCOVER & IMPORT -->
    <section id="tab-discovered" class="tab-panel active">
      <div class="search-bar">
        <input id="search-input" type="text" placeholder="Search across Radarr &amp; Sonarr by title, path, tag, quality (4k/remux/web-dl), or ID..." oninput="renderDiscovered()" />
        <div class="filter-group">
          <button class="filter-btn active" id="filter-all" onclick="setArrFilter('all')">All Arrs</button>
          <button class="filter-btn radarr" id="filter-radarr" onclick="setArrFilter('radarr')">Radarr</button>
          <button class="filter-btn sonarr" id="filter-sonarr" onclick="setArrFilter('sonarr')">Sonarr</button>
        </div>
        <select id="status-filter" onchange="renderDiscovered()">
          <option value="all">All Statuses</option>
          <option value="missing">Not in Arr (Ready + Needs Match)</option>
          <option value="would_import">Ready to Import</option>
          <option value="verify">Title Only — Verify</option>
          <option value="misplaced">Possible Misplaced</option>
          <option value="arr_missing_files">Arr: 0 Files Detected</option>
          <option value="missing_in_plex">Missing in Plex</option>
          <option value="in_plex_not_arr">In Plex, Not in Arr</option>
          <option value="extras">Extras / Specials</option>
          <option value="skipped">Needs Match (Skipped)</option>
          <option value="already_in_arr">Already in Arr</option>
          <option value="imported">Imported</option>
        </select>
        <select id="sort-by" onchange="renderDiscovered()">
          <option value="status_first">Sort: Action Needed First</option>
          <option value="title_asc">Sort: Title (A &rarr; Z)</option>
          <option value="title_desc">Sort: Title (Z &rarr; A)</option>
          <option value="year_desc">Sort: Year (Newest)</option>
          <option value="year_asc">Sort: Year (Oldest)</option>
          <option value="size_desc">Sort: Size (Largest)</option>
          <option value="size_asc">Sort: Size (Smallest)</option>
        </select>
        <span id="search-count" style="font-size:12px;color:var(--muted);"></span>
      </div>
      <div id="status-pills-bar" class="root-chips" style="margin-bottom:8px;"></div>
      <div id="library-filter-bar" class="root-chips" style="margin-bottom:14px;"></div>
      <div id="discovered-container"><div class="empty">Loading scan results...</div></div>
    </section>

    <!-- TAB 2: RADARR PREVIEW -->
    <section id="tab-radarr-preview" class="tab-panel">
      <div class="notice">
        Preview of how <strong>Radarr</strong> looks after Recursivarr runs: only your top-level Root Folder(s), with every nested movie tracked at its exact on-disk path and tagged automatically.
      </div>
      <div id="radarr-preview-container"></div>
    </section>

    <!-- TAB 3: SONARR PREVIEW -->
    <section id="tab-sonarr-preview" class="tab-panel">
      <div class="notice">
        Preview of how <strong>Sonarr</strong> looks after Recursivarr runs: only your top-level Root Folder(s), with every nested TV show tracked at its exact on-disk path and tagged automatically.
      </div>
      <div id="sonarr-preview-container"></div>
    </section>

    <!-- TAB 4: CONNECTIONS, TAGS & MANUAL ENTRY -->
    <section id="tab-connections" class="tab-panel">
      <div class="panel">
        <div class="panel-header">
          <div class="panel-title">Plex-Style Libraries</div>
          <span style="font-size:12px;color:var(--muted);">Add new libraries below, or click <strong>Edit</strong> on any row to update in a popup</span>
        </div>
        <div class="panel-body">
          <div id="lib-feedback"></div>
          <div id="lib-path-warning"></div>
          <div style="border:1px solid var(--border);border-radius:10px;padding:12px 14px;background:var(--panel-2);margin-bottom:16px;">
            <div style="font-weight:700;font-size:12px;text-transform:uppercase;letter-spacing:.4px;color:var(--muted);margin-bottom:10px;">Add New Library</div>
            <div class="form-grid">
              <div class="field">
                <label>Library Name</label>
                <input id="lib-name" type="text" placeholder="e.g. Anime, Live Action, 4K" />
              </div>
              <div class="field">
                <label>Target Arr Instance</label>
                <select id="lib-instance"></select>
              </div>
              <div class="field">
                <label>Scan Path</label>
                <div class="input-row">
                  <input id="lib-scan-path" type="text" list="mounted-paths-list" placeholder="/movies/animation/anime" oninput="checkLibPathWarning()" />
                  <button type="button" class="sm" onclick="openFolderBrowser('lib-scan-path')">Browse...</button>
                </div>
              </div>
              <div class="field">
                <label>Arr Root Folder</label>
                <input id="lib-root-folder" type="text" list="mounted-roots-list" placeholder="e.g. /movies or /tv" oninput="checkLibPathWarning()" />
              </div>
              <div class="field">
                <label>Quality Profile Override (optional)</label>
                <input id="lib-profile" type="text" placeholder="blank = instance default" />
              </div>
              <div class="field">
                <label>Library Tags (optional)</label>
                <input id="lib-tags" type="text" placeholder="e.g. anime, subbed" />
              </div>
            </div>
            <div>
              <button class="primary" onclick="addLibrary()">+ Add Library &amp; Scan</button>
            </div>
          </div>
          <div id="libraries-list"></div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div class="panel-title">Configured Connections</div>
          <div style="display:flex;align-items:center;gap:10px;">
            <span id="conn-count" style="font-size:12px;color:var(--muted);"></span>
            <button class="sm primary" onclick="toggleAddConnPanel()">+ Add Connection</button>
          </div>
        </div>
        <div class="panel-body">
          <div id="add-conn-wrap" style="display:none;border:1px solid var(--border);border-radius:10px;padding:14px;background:var(--panel-2);margin-bottom:16px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
              <div style="font-weight:700;font-size:13px;">Add New Radarr / Sonarr Connection</div>
              <button class="sm" onclick="toggleAddConnPanel(false)">Close</button>
            </div>
            <div id="conn-feedback"></div>
            <div class="form-grid">
              <div class="field">
                <label>App Type</label>
                <select id="cfg-type" onchange="onTypeChange()">
                  <option value="radarr">Radarr (Movies)</option>
                  <option value="sonarr">Sonarr (TV Shows)</option>
                </select>
              </div>
              <div class="field">
                <label>Instance Name</label>
                <input id="cfg-name" type="text" placeholder="radarr" value="radarr" />
              </div>
              <div class="field">
                <label>Arr URL (Server IP + Port)</label>
                <input id="cfg-url" type="url" placeholder="http://YOUR-SERVER-IP:7878" />
              </div>
              <div class="field">
                <label>API Key (Settings &rarr; General in Arr)</label>
                <input id="cfg-apikey" type="password" placeholder="Paste API key" />
              </div>
              <div class="field">
                <label>Scan Path(s) inside Recursivarr</label>
                <div class="input-row">
                  <input id="cfg-scan-paths" type="text" list="mounted-paths-list" placeholder="/movies" value="/movies" />
                  <button type="button" class="sm" onclick="openFolderBrowser('cfg-scan-paths')">Browse...</button>
                </div>
              </div>
              <div class="field">
                <label>Matching Path(s) inside Radarr / Sonarr</label>
                <input id="cfg-arr-paths" type="text" list="mounted-roots-list" placeholder="/movies (blank = same as scan path)" />
              </div>
              <div class="field">
                <label>Quality Profile</label>
                <select id="cfg-profile-select" onchange="syncProfileInput()">
                  <option value="">(Test Connection to load profiles, or type below)</option>
                </select>
                <input id="cfg-profile" type="text" placeholder="e.g. HD-1080p (blank = Arr default)" />
              </div>
              <div class="field">
                <label>Import Mode</label>
                <select id="cfg-mode">
                  <option value="direct_import">Direct Import (Recommended — 0 extra roots)</option>
                  <option value="register_roots">Register Subfolder Roots (Legacy)</option>
                </select>
              </div>
            </div>
            <div style="border-top:1px solid var(--border);padding-top:12px;margin-top:4px;margin-bottom:12px;">
              <div style="font-weight:700;font-size:13px;margin-bottom:10px;">Tagging &amp; Tag File Settings</div>
              <div class="form-grid">
                <div class="field">
                  <label class="check-row" style="margin-top:4px;">
                    <input id="cfg-auto-tag" type="checkbox" checked />
                    <span>Auto-tag from parent category folders</span>
                  </label>
                </div>
                <div class="field">
                  <label>Tag File Name (optional)</label>
                  <input id="cfg-tag-file" type="text" value=".recursivarr-tags" placeholder=".recursivarr-tags (blank to disable)" />
                </div>
                <div class="field">
                  <label>Default Static Tags (optional)</label>
                  <input id="cfg-tags" type="text" placeholder="e.g. recursivarr, imported" />
                </div>
              </div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button onclick="testConnection()">Test Connection &amp; Load Profiles</button>
              <button class="primary" onclick="saveInstance()">Add Connection &amp; Scan</button>
              <button onclick="resetConnForm()">Clear Form</button>
            </div>
          </div>
          <div id="connections-list"></div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div class="panel-title">Manual One-Off Folder Scan</div>
          <span style="font-size:12px;color:var(--muted);">Scan a single subfolder on demand</span>
        </div>
        <div class="panel-body">
          <div class="form-grid">
            <div class="field">
              <label>Target Instance</label>
              <select id="man-instance"></select>
            </div>
            <div class="field">
              <label>Folder Path to Scan</label>
              <div class="input-row">
                <input id="man-scan-path" type="text" placeholder="/movies/animation/anime" />
                <button type="button" class="sm" onclick="openFolderBrowser('man-scan-path')">Browse...</button>
              </div>
            </div>
            <div class="field">
              <label>Arr Path (blank = same)</label>
              <input id="man-arr-path" type="text" placeholder="/movies/animation/anime" />
            </div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;">
            <button onclick="runManualScan(true)">Dry Run This Path</button>
            <button class="primary" onclick="runManualScan(false)">Import This Path Now</button>
          </div>
          <div id="man-result"></div>
        </div>
      </div>
    </section>

    <!-- TAB 5: SETTINGS & IGNORED PATHS -->
    <section id="tab-settings" class="tab-panel">
      <div class="panel">
        <div class="panel-header">
          <div class="panel-title">Arr Instances &amp; Setup</div>
          <span style="font-size:12px;color:var(--muted);">Add Radarr/Sonarr connections or re-run guided setup</span>
        </div>
        <div class="panel-body" style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;">
          <div style="font-size:13px;color:var(--muted);">Manage existing Radarr &amp; Sonarr instances, add a second instance (e.g. 4K), or launch the guided Setup Wizard anytime.</div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button class="primary" onclick="openAddInstanceFromSettings()">+ Add Arr Instance</button>
            <button onclick="openSetupWizard()">Run Setup Wizard</button>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div class="panel-title">Scan Schedule, Auto-Watch &amp; Cache</div>
          <span id="next-run-pill" style="font-size:12px;color:var(--muted);">Saved to <code>/config/config.yml</code></span>
        </div>
        <div class="panel-body">
          <div id="settings-feedback"></div>
          <div class="form-grid">
            <div class="field">
              <label>Schedule Frequency</label>
              <select id="set-sched-mode" onchange="toggleScheduleFields()">
                <option value="off">Off (Manual / Auto-Watch only)</option>
                <option value="interval">Interval (Every N minutes)</option>
                <option value="daily">Daily (Exact Time)</option>
                <option value="weekly">Weekly (Exact Days &amp; Time)</option>
                <option value="monthly">Monthly (Exact Day &amp; Time)</option>
                <option value="once">One-Time (Exact Date &amp; Time)</option>
              </select>
            </div>
            <div class="field" id="sched-interval-wrap">
              <label>Interval (minutes)</label>
              <input id="set-interval" type="number" min="1" value="60" />
            </div>
            <div class="field" id="sched-time-wrap" style="display:none;">
              <label>Exact Time (24h, <span id="sched-tz-label">local</span>)</label>
              <input id="set-sched-time" type="time" value="03:00" />
            </div>
            <div class="field" id="sched-dom-wrap" style="display:none;">
              <label>Day of Month (1–31)</label>
              <input id="set-sched-dom" type="number" min="1" max="31" value="1" />
            </div>
            <div class="field" id="sched-date-wrap" style="display:none;">
              <label>Exact Date</label>
              <input id="set-sched-date" type="date" />
            </div>
            <div class="field">
              <label>Log Level</label>
              <select id="set-loglevel">
                <option value="INFO">INFO</option>
                <option value="DEBUG">DEBUG</option>
                <option value="WARNING">WARNING</option>
              </select>
            </div>
          </div>
          <div id="sched-days-wrap" style="display:none;margin-bottom:12px;">
            <label style="display:block;font-size:12px;color:var(--muted);margin-bottom:6px;">Days of Week</label>
            <div style="display:flex;gap:6px;flex-wrap:wrap;" id="sched-days-btns">
              <button type="button" class="filter-btn" data-dow="0" onclick="toggleSchedDay(0)">Mon</button>
              <button type="button" class="filter-btn" data-dow="1" onclick="toggleSchedDay(1)">Tue</button>
              <button type="button" class="filter-btn" data-dow="2" onclick="toggleSchedDay(2)">Wed</button>
              <button type="button" class="filter-btn" data-dow="3" onclick="toggleSchedDay(3)">Thu</button>
              <button type="button" class="filter-btn" data-dow="4" onclick="toggleSchedDay(4)">Fri</button>
              <button type="button" class="filter-btn" data-dow="5" onclick="toggleSchedDay(5)">Sat</button>
              <button type="button" class="filter-btn" data-dow="6" onclick="toggleSchedDay(6)">Sun</button>
            </div>
          </div>
          <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:14px;">
            <label class="checkbox-row">
              <input id="set-watch" type="checkbox" />
              <span><strong>Auto-Watch for New Content</strong> — automatically detect newly added folders every</span>
              <input id="set-watch-secs" type="number" min="15" value="60" style="width:70px;padding:3px 6px;" />
              <span>seconds and trigger a scan</span>
            </label>
            <label class="checkbox-row">
              <input id="set-skip-startup" type="checkbox" checked />
              <span><strong>Keep Cached Results Across Updates</strong> — load <code>/config/scan_cache.json</code> on restart instead of running a full rescan on boot</span>
            </label>
            <label class="checkbox-row"><input id="set-dryrun" type="checkbox" /> Default scheduled scans to Dry Run (safe preview mode — nothing written automatically)</label>
          </div>
          <button class="primary" onclick="saveSettings()">Save Schedule &amp; Settings</button>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div class="panel-title">Plex Servers &amp; Sync Verification (Optional)</div>
          <span id="plex-status-pill" style="font-size:12px;color:var(--muted);">No Plex servers</span>
        </div>
        <div class="panel-body">
          <div id="plex-feedback"></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;" id="plex-global-actions">
            <button type="button" class="primary" id="plex-sync-btn" style="display:none;" onclick="runPlexSyncCheck()">Run Plex Sync Check Now</button>
            <button type="button" id="plex-refresh-btn" style="display:none;" onclick="refreshPlexLibraries('')">Scan All Plex Libraries</button>
          </div>
          <div id="plex-servers-list" style="margin-bottom:14px;"></div>
          <div style="border:1px solid var(--border);border-radius:10px;padding:12px 14px;background:var(--panel-2);">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
              <div id="plex-form-title" style="font-weight:700;font-size:12px;text-transform:uppercase;letter-spacing:.4px;color:var(--muted);">Add Plex Server</div>
              <button type="button" class="sm" id="plex-cancel-edit-btn" style="display:none;" onclick="resetPlexForm()">Cancel Edit</button>
            </div>
            <input id="set-plex-orig-name" type="hidden" value="" />
            <div class="form-grid">
              <div class="field">
                <label>Server Name</label>
                <input id="set-plex-name" type="text" placeholder="e.g. Main Plex, 4K Plex, Anime Plex" />
              </div>
              <div class="field">
                <label>Plex Server URL</label>
                <input id="set-plex-url" type="text" placeholder="http://your-plex-ip:32400" />
              </div>
              <div class="field">
                <label>X-Plex-Token (leave blank to keep saved on edit)</label>
                <input id="set-plex-token" type="password" placeholder="Your X-Plex-Token" />
              </div>
            </div>
            <div style="margin-top:10px;">
              <label style="display:block;font-size:12px;color:var(--muted);margin-bottom:6px;">Linked Arr Instances (leave all unchecked to link to <strong>All Arr Instances</strong>)</label>
              <div id="plex-instance-checkboxes" style="display:flex;gap:8px;flex-wrap:wrap;"></div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;">
              <button type="button" onclick="testPlexConnection()">Test Connection</button>
              <button type="button" class="primary" onclick="savePlexServer()">Save Plex Server</button>
            </div>
          </div>
          <div style="font-size:11px;color:var(--muted);margin-top:8px;">
            Add one or more Plex servers and tie each to specific Radarr/Sonarr instances (or all). Recursivarr shows <strong>Plex &#10003;</strong> / <strong>Not in Plex</strong> badges and adds <strong>Missing in Plex</strong> &amp; <strong>In Plex, Not in Arr</strong> filter pills.
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div class="panel-title">Ignored / Excluded Media Paths</div>
          <span id="ignored-count" style="font-size:12px;color:var(--muted);">0 ignored</span>
        </div>
        <div class="panel-body">
          <p style="margin-top:0;font-size:13px;color:var(--muted);">
            Paths listed here are skipped by Recursivarr so Radarr &amp; Sonarr never re-import them. Your actual files on disk are never touched.
          </p>
          <div style="display:flex;gap:8px;margin-bottom:12px;">
            <input id="add-ignore-input" type="text" list="mounted-paths-list" placeholder="/movies/live action/action/Some Movie (2020)" style="flex:1;" />
            <button type="button" class="sm" onclick="openFolderBrowser('add-ignore-input')">Browse...</button>
            <button type="button" class="primary sm" onclick="addIgnoredPath()">Add to Ignore List</button>
          </div>
          <div id="ignored-list"></div>
        </div>
      </div>
      <div class="panel">
        <div class="panel-header">
          <div class="panel-title">Recent Scan Activity Log</div>
          <span style="font-size:12px;color:var(--muted);">Latest 20 events</span>
        </div>
        <div class="panel-body">
          <div id="activity-log-list"><div class="empty">No scan events yet.</div></div>
        </div>
      </div>
    </section>

    <!-- TAB 6: TOOLS - PATH TESTER -->
    <section id="tab-simulator" class="tab-panel">
      <div class="panel">
        <div class="panel-header">
          <div class="panel-title">Test Any Folder Layout (Dry Simulator)</div>
        </div>
        <div class="panel-body">
          <p style="margin-top:0;font-size:13px;color:var(--muted);">
            Paste paths from Unraid to confirm Recursivarr extracts the exact Movie or TV Show folders you expect—without touching Radarr or Sonarr.
          </p>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
            <select id="sim-type">
              <option value="radarr">Radarr (Movies)</option>
              <option value="sonarr">Sonarr (TV Shows)</option>
            </select>
            <input id="sim-base" type="text" value="/movies" style="min-width:220px;" />
            <button class="primary" onclick="runSimulator()">Test Paths</button>
          </div>
          <textarea id="sim-paths">/movies/animation/anime/Akira (1988)/Akira.mkv
/movies/animation/western animation/Toy Story (1995)/Toy Story.mkv
/movies/live action/sci-fi/Dune (2021)/Dune.2160p.mkv
/movies/live action/action/Die Hard (1988)/Featurettes/making-of.mkv</textarea>
          <div id="sim-output" style="margin-top:14px;"></div>
        </div>
      </div>
    </section>
  </main>

  <datalist id="mounted-paths-list"></datalist>
  <datalist id="mounted-roots-list"></datalist>

  <!-- EDIT LIBRARY MODAL -->
  <div class="modal-backdrop" id="edit-lib-modal">
    <div class="modal">
      <div class="modal-head">
        <span id="edit-lib-title">Edit Library</span>
        <button class="sm" onclick="closeModal('edit-lib-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div id="edit-lib-feedback"></div>
        <div id="edit-lib-path-warning"></div>
        <input type="hidden" id="edit-lib-instance" />
        <input type="hidden" id="edit-lib-orig-path" />
        <div class="form-grid" style="grid-template-columns:1fr 1fr;">
          <div class="field">
            <label>Library Name</label>
            <input id="edit-lib-name" type="text" placeholder="e.g. Anime (Movies)" />
          </div>
          <div class="field">
            <label>Arr Root Folder</label>
            <input id="edit-lib-root" type="text" list="mounted-roots-list" placeholder="/movies or /tv" oninput="checkEditLibPathWarning()" />
          </div>
          <div class="field" style="grid-column:1 / -1;">
            <label>Scan Path (inside Recursivarr)</label>
            <div class="input-row">
              <input id="edit-lib-scan" type="text" list="mounted-paths-list" oninput="checkEditLibPathWarning()" />
              <button type="button" class="sm" onclick="openFolderBrowser('edit-lib-scan')">Browse...</button>
            </div>
          </div>
          <div class="field" style="grid-column:1 / -1;">
            <label>Arr Path (as seen by Sonarr/Radarr — leave blank if identical to Scan Path)</label>
            <input id="edit-lib-arr" type="text" placeholder="e.g. /data/media/tv/animation/anime" oninput="checkEditLibPathWarning()" />
          </div>
          <div class="field">
            <label>Quality Profile Override (optional)</label>
            <input id="edit-lib-profile" type="text" placeholder="blank = instance default" />
          </div>
          <div class="field">
            <label>Library Tags (optional)</label>
            <input id="edit-lib-tags" type="text" placeholder="e.g. anime, subbed" />
          </div>
        </div>
      </div>
      <div class="modal-foot">
        <button type="button" onclick="verifyEditLibrary()">Verify Paths</button>
        <div style="flex:1;"></div>
        <button onclick="closeModal('edit-lib-modal')">Cancel</button>
        <button class="primary" onclick="saveEditLibrary()">Save Changes &amp; Scan</button>
      </div>
    </div>
  </div>

  <!-- EDIT CONNECTION MODAL -->
  <div class="modal-backdrop" id="edit-conn-modal">
    <div class="modal">
      <div class="modal-head">
        <span id="edit-conn-title">Edit Connection</span>
        <button class="sm" onclick="closeModal('edit-conn-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div id="edit-conn-feedback"></div>
        <input type="hidden" id="edit-conn-name" />
        <input type="hidden" id="edit-conn-type" />
        <div class="form-grid" style="grid-template-columns:1fr 1fr;">
          <div class="field">
            <label>Arr URL</label>
            <input id="edit-conn-url" type="url" />
          </div>
          <div class="field">
            <label>API Key (blank keeps existing)</label>
            <input id="edit-conn-apikey" type="password" placeholder="Leave blank to keep existing" />
          </div>
          <div class="field">
            <label>Default Quality Profile</label>
            <input id="edit-conn-profile" type="text" placeholder="e.g. HD-1080p" />
          </div>
          <div class="field">
            <label>Import Mode</label>
            <select id="edit-conn-mode">
              <option value="direct_import">Direct Import (0 extra roots)</option>
              <option value="register_roots">Register Subfolder Roots (Legacy)</option>
            </select>
          </div>
          <div class="field">
            <label>Tag File Name</label>
            <input id="edit-conn-tag-file" type="text" placeholder=".recursivarr-tags" />
          </div>
          <div class="field">
            <label>Default Static Tags</label>
            <input id="edit-conn-tags" type="text" placeholder="e.g. recursivarr" />
          </div>
          <div class="field" style="grid-column:1 / -1;">
            <label class="check-row">
              <input id="edit-conn-auto-tag" type="checkbox" />
              <span>Auto-tag from parent category folders</span>
            </label>
          </div>
        </div>
      </div>
      <div class="modal-foot">
        <button onclick="closeModal('edit-conn-modal')">Cancel</button>
        <button class="primary" onclick="saveEditConnection()">Save Connection &amp; Dry Run</button>
      </div>
    </div>
  </div>

  <!-- FLATTEN SUBFOLDERS MODAL -->
  <div class="modal-backdrop" id="flatten-modal">
    <div class="modal wide">
      <div class="modal-head">
        <span>Flatten Release Subfolders</span>
        <button class="sm" onclick="closeModal('flatten-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div id="fl-path" class="mono" style="font-size:12px;color:var(--muted);margin-bottom:10px;word-break:break-all;"></div>
        <div id="fl-body"></div>
      </div>
      <div class="modal-foot">
        <button onclick="closeModal('flatten-modal')">Close</button>
        <button class="primary" id="fl-apply-btn" style="display:none;" onclick="applyFlattenFolder()">Flatten Now</button>
      </div>
    </div>
  </div>

  <!-- DUPLICATE ALREADY-IN-ARR MODAL -->
  <div class="modal-backdrop" id="duplicate-modal">
    <div class="modal wide">
      <div class="modal-head">
        <span id="dup-title">Already in Radarr / Sonarr</span>
        <button class="sm" onclick="closeModal('duplicate-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div id="dup-body"></div>
      </div>
      <div class="modal-foot">
        <button onclick="closeModal('duplicate-modal')">Close</button>
      </div>
    </div>
  </div>

  <!-- BULK FIX ARR PATHS MODAL -->
  <div class="modal-backdrop" id="rewrite-paths-modal">
    <div class="modal wide">
      <div class="modal-head">
        <span id="rw-title">Bulk Fix Arr Paths</span>
        <button class="sm" onclick="closeModal('rewrite-paths-modal')">Close</button>
      </div>
      <div class="modal-body">
        <input type="hidden" id="rw-instance" />
        <div class="notice" style="margin-bottom:10px;">
          Updates saved paths inside Radarr/Sonarr with <code>moveFiles=false</code>—<strong>no files are moved or touched on disk</strong>. Always preview first.
        </div>
        <div class="form-grid" style="grid-template-columns:1fr 1fr 1fr;">
          <div class="field">
            <label>Old Path Prefix (in Arr)</label>
            <input id="rw-old" type="text" placeholder="/tv" />
          </div>
          <div class="field">
            <label>New Path Prefix (in Arr)</label>
            <input id="rw-new" type="text" placeholder="/data/media/tv" />
          </div>
          <div class="field">
            <label>Root Folder (optional)</label>
            <input id="rw-root" type="text" placeholder="/data/media/tv" />
          </div>
        </div>
        <div style="margin:8px 0 10px;">
          <button type="button" class="sm primary" onclick="previewRewriteArrPaths()">Preview Matching Items</button>
        </div>
        <div id="rw-body"></div>
      </div>
      <div class="modal-foot">
        <button onclick="closeModal('rewrite-paths-modal')">Close</button>
        <button class="primary" id="rw-apply-btn" style="display:none;" onclick="applyRewriteArrPaths()">Update Paths in Arr (No Files Moved)</button>
      </div>
    </div>
  </div>

  <!-- SPLIT MULTI-MOVIE COLLECTION MODAL -->
  <div class="modal-backdrop" id="split-modal">
    <div class="modal wide">
      <div class="modal-head">
        <span>Split Loose Movies into Subfolders</span>
        <button class="sm" onclick="closeModal('split-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div id="sp-path" class="mono" style="font-size:12px;color:var(--muted);margin-bottom:10px;word-break:break-all;"></div>
        <div id="sp-body"></div>
      </div>
      <div class="modal-foot">
        <button onclick="closeModal('split-modal')">Close</button>
        <button class="primary" id="sp-apply-btn" style="display:none;" onclick="applySplitFolder()">Split into Subfolders</button>
      </div>
    </div>
  </div>

  <!-- NATIVE ARR RENAME PREVIEW MODAL -->
  <div class="modal-backdrop" id="rename-modal">
    <div class="modal wide">
      <div class="modal-head">
        <span id="rn-title">Native Arr Rename Preview</span>
        <button class="sm" onclick="closeModal('rename-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div style="font-size:12px;color:var(--muted);margin-bottom:10px;">
          Uses your own Radarr/Sonarr naming template &mdash; nothing is renamed until you click <strong>Run Rename</strong>.
        </div>
        <div id="rn-body" style="max-height:420px;overflow-y:auto;"></div>
      </div>
      <div class="modal-foot">
        <button onclick="closeModal('rename-modal')">Close</button>
        <button class="primary" id="rn-apply-btn" style="display:none;" onclick="applyArrRename()">Run Rename</button>
      </div>
    </div>
  </div>

  <!-- MANUAL EPISODE MAPPER MODAL (SONARR) -->
  <div class="modal-backdrop" id="episode-mapper-modal">
    <div class="modal wide">
      <div class="modal-head">
        <span id="em-title">Manual Episode Mapper</span>
        <button class="sm" onclick="closeModal('episode-mapper-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div style="font-size:12px;color:var(--muted);margin-bottom:10px;">
          Map any file directly to the exact Season &amp; Episode in Sonarr regardless of filename or order &mdash; no manual renaming required.
        </div>
        <div id="em-body" style="max-height:430px;overflow-y:auto;"></div>
      </div>
      <div class="modal-foot">
        <button onclick="closeModal('episode-mapper-modal')">Close</button>
        <button class="primary" id="em-apply-btn" style="display:none;" onclick="applyEpisodeMappings()">Apply Mappings in Sonarr</button>
      </div>
    </div>
  </div>

  <!-- MOVE FOLDER MODAL (WORKS LIVE IF :rw, OR GIVES COPYABLE MV COMMAND IF :ro) -->
  <div class="modal-backdrop" id="move-item-modal">
    <div class="modal">
      <div class="modal-head">
        <span>Move Media Folder</span>
        <button class="sm" onclick="closeModal('move-item-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div class="field" style="margin-bottom:10px;">
          <label>Current Folder Path</label>
          <div id="mv-src-display" class="mono" style="font-size:12px;color:var(--text);word-break:break-all;"></div>
        </div>
        <div class="field" style="margin-bottom:10px;">
          <label>Destination Category / Parent Folder</label>
          <div class="input-row">
            <input id="mv-dest" type="text" list="mounted-paths-list" placeholder="/tv/animation/western animation or /movies/action" />
            <button type="button" class="sm" onclick="openFolderBrowser('mv-dest')">Browse...</button>
          </div>
          <div class="help">Moves the folder directly if mounted <code>:rw</code>, or generates a safe Unraid <code>mv</code> command if mounted <code>:ro</code>.</div>
        </div>
        <div id="mv-feedback"></div>
      </div>
      <div class="modal-foot">
        <button onclick="closeModal('move-item-modal')">Cancel</button>
        <button class="primary" onclick="submitMoveItem()">Move Folder</button>
      </div>
    </div>
  </div>

  <!-- SEARCH & MATCH MODAL (USES RADARR/SONARR LOOKUP — NO EXTRA API KEYS) -->
  <div class="modal-backdrop" id="search-match-modal">
    <div class="modal wide">
      <div class="modal-head">
        <span id="sm-title">Search &amp; Match</span>
        <button class="sm" onclick="closeModal('search-match-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div id="sm-path" class="mono" style="font-size:12px;color:var(--muted);margin-bottom:10px;word-break:break-all;"></div>
        <div style="display:flex;gap:8px;margin-bottom:12px;">
          <input id="sm-query" type="text" style="flex:1;" placeholder="Search by title, alternate/Japanese name, year, or tmdb:/tvdb:/imdb: ID..." onkeydown="if(event.key==='Enter') runManualLookup()" />
          <button class="primary" onclick="runManualLookup()">Search</button>
        </div>
        <div style="font-size:11px;color:var(--muted);margin-bottom:10px;">
          Powered directly by your connected Radarr/Sonarr lookup API &mdash; no TMDB or TVDB API key required.
        </div>
        <div id="sm-results" style="max-height:420px;overflow-y:auto;display:flex;flex-direction:column;gap:8px;"></div>
      </div>
      <div class="modal-foot">
        <button onclick="closeModal('search-match-modal')">Cancel</button>
      </div>
    </div>
  </div>

  <!-- CONFIRM IMPORT MODAL -->
  <div class="modal-backdrop" id="import-modal">
    <div class="modal">
      <div class="modal-head">
        <span>Confirm Live Import</span>
        <button class="sm" onclick="closeModal('import-modal')">Close</button>
      </div>
      <div class="modal-body" id="import-modal-body"></div>
      <div class="modal-foot">
        <button onclick="closeModal('import-modal')">Cancel</button>
        <button class="primary" id="btn-confirm-import" onclick="confirmLiveImport()">Import Now</button>
      </div>
    </div>
  </div>

  <!-- FOLDER BROWSER MODAL -->
  <div class="modal-backdrop" id="browse-modal">
    <div class="modal">
      <div class="modal-head">
        <span>Browse Mounted Folders</span>
        <button class="sm" onclick="closeModal('browse-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:10px;">
          <code id="browse-current" class="mono" style="font-size:13px;">/</code>
          <button class="sm" id="browse-up" onclick="browseUp()">Up One Level</button>
        </div>
        <div id="browse-list"></div>
      </div>
      <div class="modal-foot">
        <button onclick="closeModal('browse-modal')">Cancel</button>
        <button class="primary" onclick="selectCurrentBrowsePath()">Use Current Folder</button>
      </div>
    </div>
  </div>

  <!-- FIRST-TIME SETUP WIZARD MODAL -->
  <div class="modal-backdrop" id="setup-wizard-modal">
    <div class="modal wide">
      <div class="modal-head">
        <span>First-Time Setup Wizard</span>
        <button class="sm" onclick="closeModal('setup-wizard-modal')">Close</button>
      </div>
      <div class="modal-body">
        <div class="wiz-steps">
          <div class="wiz-step active" id="wiz-ind-1"><span class="num">1</span>Connect Arr</div>
          <div class="wiz-step" id="wiz-ind-2"><span class="num">2</span>Libraries</div>
          <div class="wiz-step" id="wiz-ind-3"><span class="num">3</span>Tags &amp; Rules</div>
          <div class="wiz-step" id="wiz-ind-4"><span class="num">4</span>Finish</div>
        </div>

        <!-- STEP 1: CONNECT -->
        <div class="wiz-pane active" id="wiz-step-1">
          <div class="wiz-tip">
            <strong>How to connect:</strong> In Radarr or Sonarr, open <strong>Settings &rarr; General &rarr; Security</strong> and copy your <strong>API Key</strong>. Use your Unraid server IP (e.g. <code>http://YOUR-SERVER-IP:7878</code> for Radarr or <code>:8989</code> for Sonarr).
          </div>
          <div id="wiz-staged-apps" class="root-chips" style="margin-bottom:10px;"></div>
          <div id="wiz-conn-feedback"></div>
          <div class="form-grid">
            <div class="field">
              <label>Which App Are You Connecting?</label>
              <select id="wiz-type" onchange="onWizTypeChange()">
                <option value="radarr">Radarr (Movies)</option>
                <option value="sonarr">Sonarr (TV Shows)</option>
              </select>
            </div>
            <div class="field">
              <label>Connection Name</label>
              <input id="wiz-name" type="text" value="radarr" placeholder="e.g. radarr, sonarr, sonarr-anime" />
            </div>
            <div class="field">
              <label>App URL</label>
              <input id="wiz-url" type="url" placeholder="http://YOUR-SERVER-IP:7878" />
            </div>
            <div class="field">
              <label>API Key</label>
              <input id="wiz-apikey" type="password" placeholder="Paste your Arr API key" />
            </div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
            <button type="button" onclick="wizTestConnection()">Test Connection &amp; Load Profiles</button>
            <button type="button" class="primary" onclick="wizAddAnotherOnStep1()">+ Add Another Arr (Sonarr / Radarr)</button>
          </div>
        </div>

        <!-- STEP 2: LIBRARIES -->
        <div class="wiz-pane" id="wiz-step-2">
          <div class="wiz-tip">
            <strong>Organize like Plex:</strong> Either scan your whole root folder (<code>/movies</code> or <code>/tv</code>) as one library, or split it into named libraries like <strong>Anime</strong>, <strong>Western Animation</strong>, and <strong>Live Action</strong>—while keeping a single top-level Root Folder in Radarr/Sonarr.
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px;">
            <select id="wiz-root-select" onchange="onWizRootSelect()" style="min-width:170px;">
              <option value="">Pick mounted root...</option>
            </select>
            <input id="wiz-base-path" type="text" list="mounted-paths-list" value="/movies" style="flex:1;min-width:160px;" placeholder="/movies or /tv" />
            <button type="button" class="sm" onclick="openFolderBrowser('wiz-base-path')">Browse...</button>
            <button type="button" class="sm primary" onclick="wizAutoDetectLibraries()">Auto-Detect Libraries</button>
            <button type="button" class="sm" onclick="wizUseSingleRoot()">Use Single Root</button>
          </div>
          <div id="wiz-lib-feedback"></div>
          <div style="display:grid;grid-template-columns:0.9fr 1fr 1.5fr 0.9fr 0.8fr auto;gap:8px;font-size:11px;color:var(--muted);padding:0 8px 4px;text-transform:uppercase;letter-spacing:0.04em;">
            <div>App</div><div>Library Name</div><div>Scan Path</div><div>Arr Root</div><div>Tags</div><div></div>
          </div>
          <div id="wiz-libs-container"></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:8px;">
            <button type="button" class="sm" onclick="wizAddLibraryRow('', '', '', '')">+ Add Another Library</button>
            <button type="button" class="sm primary" onclick="wizVerifyAllLibraries()">Verify All Paths</button>
          </div>
        </div>

        <!-- STEP 3: TAGS & DEFAULTS -->
        <div class="wiz-pane" id="wiz-step-3">
          <div class="wiz-tip">
            <strong>Smart Tags:</strong> Recursivarr can automatically tag imported movies/shows from their parent folders (e.g. <code>/movies/animation/anime/</code> &rarr; <code>animation</code>, <code>anime</code>) and any <code>.recursivarr-tags</code> file you drop inside a folder.
          </div>
          <div class="form-grid">
            <div class="field">
              <label>Default Quality Profile</label>
              <select id="wiz-profile-select" onchange="document.getElementById('wiz-profile').value=this.value">
                <option value="">(Use Arr default, or type below)</option>
              </select>
              <input id="wiz-profile" type="text" placeholder="e.g. HD-1080p (optional)" />
            </div>
            <div class="field">
              <label>Tag File Name</label>
              <input id="wiz-tag-file" type="text" value=".recursivarr-tags" />
              <div class="help">Optional text file inside any folder with comma/newline tags</div>
            </div>
          </div>
          <div style="display:flex;flex-direction:column;gap:10px;margin-top:6px;">
            <label class="checkbox-row"><input id="wiz-auto-tag" type="checkbox" checked /> Auto-tag items from parent category folders (recommended)</label>
            <label class="checkbox-row"><input id="wiz-monitored" type="checkbox" checked /> Mark imported movies &amp; shows as Monitored in Radarr/Sonarr</label>
          </div>
        </div>

        <!-- STEP 4: REVIEW & FINISH -->
        <div class="wiz-pane" id="wiz-step-4">
          <div class="wiz-tip">
            <strong>Safe First Scan:</strong> Finishing setup runs a <strong>Dry Run</strong> first—nothing is written to Radarr or Sonarr until you review matches and click <strong>Import Selected</strong>.
          </div>
          <div id="wiz-summary"></div>
          <div id="wiz-finish-feedback" style="margin-top:10px;"></div>
        </div>
      </div>
      <div class="modal-foot" style="justify-content:space-between;">
        <button id="wiz-btn-back" onclick="wizStep(-1)" style="visibility:hidden;">Back</button>
        <div style="display:flex;gap:8px;">
          <button id="wiz-btn-another" onclick="wizSave(true)" style="display:none;">Save &amp; Add Another App</button>
          <button id="wiz-btn-next" class="primary" onclick="wizStep(1)">Next</button>
          <button id="wiz-btn-finish" class="primary" onclick="wizSave(false)" style="display:none;">Finish &amp; Run Dry Run</button>
        </div>
      </div>
    </div>
  </div>

  <script>
    let latestStatus = null;
    let activeArrFilter = 'all';
    let activeLibraryFilter = 'all';
    let selectedMap = {}; // { instanceName: Set(arr_path) }
    let seenPathsMap = {}; // { instanceName: Map(arr_path -> last match_confidence) } for incremental streaming auto-select
    let browseTargetInput = null;
    let browseCurrentPath = '/';
    let browseParentPath = null;
    let pollTimer = null;

    function esc(s) {
      return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }

    function fmtTime(iso) {
      if (!iso) return 'Never';
      try { return new Date(iso).toLocaleTimeString([], {hour:'2-digit', minute:'2-digit', second:'2-digit'}); }
      catch { return iso; }
    }

    function switchTab(id, btn) {
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
      if (btn) btn.classList.add('active');
      document.getElementById('tab-' + id).classList.add('active');
      // Keep KPI strip visible only on Discover & Import to save vertical space on secondary tabs
      document.getElementById('kpi-strip').style.display = (id === 'discovered') ? 'grid' : 'none';
    }

    function openModal(id) { document.getElementById(id).classList.add('open'); }
    function closeModal(id) { document.getElementById(id).classList.remove('open'); }

    function setArrFilter(val) {
      activeArrFilter = val;
      ['all', 'radarr', 'sonarr'].forEach(k => {
        document.getElementById('filter-' + k).classList.toggle('active', k === val);
      });
      renderDiscovered();
    }

    function setLibraryFilter(val) {
      activeLibraryFilter = val;
      renderLibraryBar();
      renderDiscovered();
    }

    function renderLibraryBar() {
      const libs = (latestStatus && latestStatus.libraries) || [];
      const bar = document.getElementById('library-filter-bar');
      if (libs.length <= 1) { bar.innerHTML = ''; return; }
      const scanLibBtn = activeLibraryFilter !== 'all'
        ? `<button class="sm primary" style="margin-left:6px;" onclick="triggerScan('${esc(activeLibraryFilter)}')" ${latestStatus?.scanning ? 'disabled' : ''}>Scan "${esc(activeLibraryFilter)}"</button>`
        : '';
      bar.innerHTML = '<span style="font-size:12px;color:var(--muted);margin-right:4px;">Libraries:</span>' +
        `<button class="filter-btn ${activeLibraryFilter === 'all' ? 'active' : ''}" onclick="setLibraryFilter('all')">All Libraries</button>` +
        libs.map(l => `<button class="filter-btn ${activeLibraryFilter === l ? 'active' : ''}" onclick="setLibraryFilter('${esc(l)}')">${esc(l)}</button>`).join('') +
        scanLibBtn;
    }

    function syncSelectedDefaults(results) {
      // Auto-select newly arriving high-confidence would_import items; leave title_only unchecked and respect manual unchecks
      for (const r of results) {
        if (!selectedMap[r.instance]) selectedMap[r.instance] = new Set();
        if (!seenPathsMap[r.instance]) seenPathsMap[r.instance] = new Map();
        for (const it of (r.items || [])) {
          const conf = it.match_confidence || '';
          if (seenPathsMap[r.instance].get(it.arr_path) !== conf) {
            seenPathsMap[r.instance].set(it.arr_path, conf);
            if (it.status === 'would_import' && it.match_confidence !== 'title_only') {
              selectedMap[r.instance].add(it.arr_path);
            } else {
              selectedMap[r.instance].delete(it.arr_path);
            }
          }
        }
        if (latestStatus && latestStatus.scanning) continue;
        const valid = new Set((r.items || []).filter(i => i.status === 'would_import').map(i => i.arr_path));
        for (const p of [...selectedMap[r.instance]]) {
          if (!valid.has(p)) selectedMap[r.instance].delete(p);
        }
      }
      updateImportButton();
    }

    function totalSelectedCount() {
      return Object.values(selectedMap).reduce((sum, s) => sum + s.size, 0);
    }

    function updateImportButton() {
      const count = totalSelectedCount();
      const btn = document.getElementById('btn-import-sel');
      btn.textContent = `Import Selected (${count})`;
      btn.style.display = count > 0 ? 'inline-flex' : 'none';
      btn.disabled = count === 0 || (latestStatus && latestStatus.scanning);
    }

    function openAddInstanceFromSettings() {
      const tabBtn = document.querySelector('.tab[data-tab="connections"]');
      switchTab('connections', tabBtn);
      const wrap = document.getElementById('add-conn-wrap');
      if (wrap) wrap.style.display = 'block';
      wrap?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    function toggleItem(instanceName, arrPath, checked) {
      if (!selectedMap[instanceName]) selectedMap[instanceName] = new Set();
      if (checked) selectedMap[instanceName].add(arrPath);
      else selectedMap[instanceName].delete(arrPath);
      updateImportButton();
    }

    function selectAllForInstance(instanceName, selectAll) {
      const r = (latestStatus?.last_results || []).find(x => x.instance === instanceName);
      if (!r) return;
      selectedMap[instanceName] = new Set();
      if (selectAll) {
        for (const it of (r.items || [])) {
          if (it.status === 'would_import') selectedMap[instanceName].add(it.arr_path);
        }
      }
      renderDiscovered();
      updateImportButton();
    }

    function statusPill(status) {
      if (status === 'imported') return '<span class="pill green">Imported</span>';
      if (status === 'would_import') return '<span class="pill amber">Ready (Dry Run)</span>';
      if (status === 'already_in_arr') return '<span class="pill muted">Already in Arr</span>';
      if (status === 'extras') return '<span class="pill" style="background:rgba(167,139,250,0.16);color:#c4b5fd;border:1px solid rgba(167,139,250,0.35);">Extras / Specials</span>';
      return '<span class="pill red">Needs Match</span>';
    }

    function renderTags(tags) {
      if (!tags || !tags.length) return '<span style="color:var(--muted);font-size:11px;">—</span>';
      return tags.map(t => `<span class="tag-chip">${esc(t)}</span>`).join('');
    }

    function renderOnboarding(configs) {
      const el = document.getElementById('onboarding-wizard');
      if (configs.length > 0) { el.innerHTML = ''; return; }
      el.innerHTML = `
        <div class="wizard">
          <div style="font-size:16px;font-weight:700;">Welcome to Recursivarr — 3-Step Unraid Setup</div>
          <div style="font-size:13px;color:var(--muted);margin-top:4px;">Connect Radarr or Sonarr below to scan deeply nested libraries without creating extra root folders.</div>
          <div class="wizard-steps">
            <div class="wizard-step"><strong>1. Connect Radarr / Sonarr</strong><span>Enter your Unraid IP + API key and click Test Connection to auto-load profiles.</span></div>
            <div class="wizard-step"><strong>2. Pick Mounted Folders &amp; Tags</strong><span>Browse mounted paths and enable folder auto-tags or <code>.recursivarr-tags</code> files.</span></div>
            <div class="wizard-step"><strong>3. Review Dry Run &amp; Import</strong><span>Check matched movies/shows, uncheck any exceptions, and import safely.</span></div>
          </div>
          <div style="margin-top:14px;display:flex;gap:8px;flex-wrap:wrap;">
            <button class="primary" onclick="openSetupWizard()">Launch First-Time Setup Wizard &rarr;</button>
            <button onclick="switchTab('connections', document.querySelector('[data-tab=connections]'))">Configure Manually</button>
          </div>
        </div>
      `;
      if (!window._wizAutoOpened) {
        window._wizAutoOpened = true;
        openSetupWizard();
      }
    }

    function setStatusFilter(val) {
      const sel = document.getElementById('status-filter');
      if (sel) sel.value = val;
      renderDiscovered();
    }

    function resetAllFilters() {
      const q = document.getElementById('search-input');
      if (q) q.value = '';
      const st = document.getElementById('status-filter');
      if (st) st.value = 'all';
      activeArrFilter = 'all';
      activeLibraryFilter = 'all';
      ['all', 'radarr', 'sonarr'].forEach(k => {
        document.getElementById('filter-' + k)?.classList.toggle('active', k === 'all');
      });
      renderLibraryBar();
      renderDiscovered();
    }

    function selectFilteredForInstance(instanceName) {
      const r = (latestStatus?.last_results || []).find(x => x.instance === instanceName);
      if (!r) return;
      const filtered = getFilteredItemsForResult(r);
      if (!selectedMap[instanceName]) selectedMap[instanceName] = new Set();
      for (const it of filtered) {
        if (it.status === 'would_import') selectedMap[instanceName].add(it.arr_path);
      }
      renderDiscovered();
      updateImportButton();
    }

    function getFilteredItemsForResult(r) {
      const query = (document.getElementById('search-input')?.value || '').trim().toLowerCase();
      const statusFilter = document.getElementById('status-filter')?.value || 'all';
      const sortBy = document.getElementById('sort-by')?.value || 'status_first';
      const items = r.items || [];
      const filtered = items.filter(it => {
        if (statusFilter === 'missing') {
          if (it.status !== 'would_import' && it.status !== 'skipped') return false;
        } else if (statusFilter === 'verify') {
          if (it.match_confidence !== 'title_only') return false;
        } else if (statusFilter === 'misplaced') {
          if (!it.misplaced_warning) return false;
        } else if (statusFilter === 'arr_missing_files') {
          if (it.arr_file_status !== 'missing_files') return false;
        } else if (statusFilter === 'missing_in_plex') {
          if (it.in_plex !== false) return false;
        } else if (statusFilter === 'in_plex_not_arr') {
          if (!(it.in_plex === true && (it.status === 'would_import' || it.status === 'skipped'))) return false;
        } else if (statusFilter !== 'all' && it.status !== statusFilter) {
          return false;
        }
        if (activeLibraryFilter !== 'all' && (it.library || r.instance) !== activeLibraryFilter) return false;
        if (!query) return true;
        const hay = [
          r.instance, r.arr_type, it.library, it.title, it.folder_name, it.arr_path,
          it.root_folder, it.external_id, it.year, it.quality, it.size_human, ...(it.tags || [])
        ].join(' ').toLowerCase();
        return hay.includes(query);
      });
      const statusRank = { would_import: 0, skipped: 1, extras: 2, imported: 3, already_in_arr: 4 };
      const titleOf = x => String(x.title || x.folder_name || '').toLowerCase();
      filtered.sort((a, b) => {
        if (sortBy === 'status_first') {
          const ra = statusRank[a.status] ?? 9, rb = statusRank[b.status] ?? 9;
          if (ra !== rb) return ra - rb;
          return titleOf(a).localeCompare(titleOf(b));
        }
        if (sortBy === 'title_asc') return titleOf(a).localeCompare(titleOf(b));
        if (sortBy === 'title_desc') return titleOf(b).localeCompare(titleOf(a));
        if (sortBy === 'year_desc') return (Number(b.year) || 0) - (Number(a.year) || 0);
        if (sortBy === 'year_asc') return (Number(a.year) || 9999) - (Number(b.year) || 9999);
        if (sortBy === 'size_desc') return (Number(b.size_bytes) || 0) - (Number(a.size_bytes) || 0);
        if (sortBy === 'size_asc') return (Number(a.size_bytes) || 0) - (Number(b.size_bytes) || 0);
        return 0;
      });
      return filtered;
    }

    let lastDiscoveredSig = '';
    let tablePointerDown = false;
    let lastTableScrollTs = 0;
    let scrollResumeTimer = null;
    const tablePageLimitMap = {};
    window.addEventListener('pointerup', () => { tablePointerDown = false; });
    window.addEventListener('mouseup', () => { tablePointerDown = false; });

    function showMoreTableRows(instName, delta) {
      const cur = tablePageLimitMap[instName] || 100;
      tablePageLimitMap[instName] = delta < 0 ? 1000000 : (cur + delta);
      renderDiscovered(true);
    }

    function renderDiscovered(force) {
      const results = (latestStatus && latestStatus.last_results) || [];
      const statusFilter = document.getElementById('status-filter')?.value || 'all';
      const searchQ = (document.getElementById('search-input')?.value || '').trim().toLowerCase();
      const sortBy = document.getElementById('sort-select')?.value || 'action';
      const el = document.getElementById('discovered-container');
      const pillsEl = document.getElementById('status-pills-bar');
      // Never wipe table DOM while user is interacting with a dropdown/input, dragging a scrollbar, actively scrolling, or scrolled down mid-scan
      const active = document.activeElement;
      if (!force && active && el.contains(active) && (active.tagName === 'SELECT' || active.tagName === 'INPUT')) {
        return;
      }
      if (!force && (tablePointerDown || (Date.now() - lastTableScrollTs < 1500))) {
        return;
      }
      if (!force && latestStatus && latestStatus.scanning) {
        const anyScrolled = Array.from(el.querySelectorAll('.table-scroll[data-inst]')).some(s => s.scrollTop > 10);
        if (anyScrolled) return;
      }
      const sig = JSON.stringify([
        activeArrFilter, activeLibraryFilter, statusFilter, searchQ, sortBy, latestStatus ? latestStatus.last_run_at : '',
        results.map(r => {
          const items = r.items || [];
          const last = items.length ? items[items.length - 1] : null;
          return [r.instance, items.length, (r.errors || []).length, last ? (last.arr_path || last.title) : '', selectedMap[r.instance] ? selectedMap[r.instance].size : 0, tablePageLimitMap[r.instance] || 100];
        })
      ]);
      if (!force && sig === lastDiscoveredSig) {
        return;
      }
      lastDiscoveredSig = sig;
      const prevScrolls = {};
      el.querySelectorAll('.table-scroll[data-inst]').forEach(s => {
        prevScrolls[s.getAttribute('data-inst')] = s.scrollTop;
      });

      if (!results.length) {
        document.getElementById('search-count').textContent = '';
        if (pillsEl) pillsEl.innerHTML = '';
        el.innerHTML = '<div class="empty">No scan results yet. Add a connection or click Scan Now.</div>';
        return;
      }

      // Compute quick status counts across currently selected Arr & Library filters
      const counts = { all: 0, missing: 0, would_import: 0, verify: 0, misplaced: 0, arr_missing_files: 0, missing_in_plex: 0, in_plex_not_arr: 0, extras: 0, skipped: 0, already_in_arr: 0 };
      for (const r of results) {
        if (activeArrFilter !== 'all' && r.arr_type !== activeArrFilter) continue;
        for (const it of (r.items || [])) {
          if (activeLibraryFilter !== 'all' && (it.library || r.instance) !== activeLibraryFilter) continue;
          counts.all++;
          if (it.status === 'would_import') { counts.would_import++; counts.missing++; }
          if (it.status === 'skipped') { counts.skipped++; counts.missing++; }
          if (it.status === 'extras') { counts.extras++; }
          if (it.status === 'already_in_arr') counts.already_in_arr++;
          if (it.match_confidence === 'title_only') counts.verify++;
          if (it.misplaced_warning) counts.misplaced++;
          if (it.arr_file_status === 'missing_files') counts.arr_missing_files++;
          if (it.in_plex === false) counts.missing_in_plex++;
          if (it.in_plex === true && (it.status === 'would_import' || it.status === 'skipped')) counts.in_plex_not_arr++;
        }
      }
      if (pillsEl) {
        const pillDef = [
          ['all', `All (${counts.all})`],
          ['missing', `Not in Arr (${counts.missing})`],
          ['would_import', `Ready to Import (${counts.would_import})`],
          ['skipped', `Needs Match (${counts.skipped})`],
          ...(counts.arr_missing_files > 0 ? [['arr_missing_files', `Arr 0 Files (${counts.arr_missing_files})`]] : []),
          ...(counts.missing_in_plex > 0 ? [['missing_in_plex', `Missing in Plex (${counts.missing_in_plex})`]] : []),
          ...(counts.in_plex_not_arr > 0 ? [['in_plex_not_arr', `In Plex, Not in Arr (${counts.in_plex_not_arr})`]] : []),
          ...(counts.extras > 0 ? [['extras', `Extras / Specials (${counts.extras})`]] : []),
          ['verify', `Verify (${counts.verify})`],
          ...(counts.misplaced > 0 ? [['misplaced', `Misplaced (${counts.misplaced})`]] : []),
          ['already_in_arr', `Already in Arr (${counts.already_in_arr})`],
        ];
        pillsEl.innerHTML = '<span style="font-size:12px;color:var(--muted);margin-right:4px;">Status:</span>' +
          pillDef.map(([k, lbl]) => `<button class="filter-btn ${statusFilter === k ? 'active' : ''}" onclick="setStatusFilter('${k}')">${lbl}</button>`).join('');
      }

      let totalMatched = 0, totalItems = 0, html = '';
      for (const r of results) {
        if (activeArrFilter !== 'all' && r.arr_type !== activeArrFilter) continue;
        const items = r.items || [];
        totalItems += items.length;
        const filtered = getFilteredItemsForResult(r);
        totalMatched += filtered.length;

        const readyCount = items.filter(i => i.status === 'would_import').length;
        const filteredReadyCount = filtered.filter(i => i.status === 'would_import').length;
        const pureExtrasCount = filtered.filter(i => i.status === 'extras' && i.extras_kind === 'extras_bonus').length;
        const selSet = selectedMap[r.instance] || new Set();
        const badge = r.arr_type === 'radarr' ? '<span class="pill radarr">RADARR</span>' : '<span class="pill sonarr">SONARR</span>';
        const modeLabel = r.mode === 'direct_import' ? 'Direct Import (0 extra roots)' : 'Register Subfolder Roots';

        html += `<div class="panel">
          <div class="panel-header">
            <div class="panel-title">${badge} ${esc(r.instance)} <span style="color:var(--muted);font-weight:400;font-size:12px;">${modeLabel}</span></div>
            <div style="display:flex;align-items:center;gap:8px;font-size:12px;color:var(--muted);flex-wrap:wrap;">
              ${pureExtrasCount > 0 ? `<button class="sm" onclick="ignorePureExtrasForInstance('${esc(r.instance)}')">Ignore Pure Extras (${pureExtrasCount})</button>` : ''}
              ${filteredReadyCount > 0 ? `<button class="sm primary" onclick="selectFilteredForInstance('${esc(r.instance)}')">Select Filtered (${filteredReadyCount})</button>` : ''}
              ${readyCount > 0 ? `
                <button class="sm" onclick="selectAllForInstance('${esc(r.instance)}', true)">Select All (${readyCount})</button>
                <button class="sm" onclick="selectAllForInstance('${esc(r.instance)}', false)">None</button>
              ` : ''}
              <span>${filtered.length} of ${items.length} items &bull; ${(r.arr_roots || []).length} root(s)</span>
            </div>
          </div>
          <div class="panel-body">
            <div class="root-chips">
              <span style="font-size:12px;color:var(--muted);">Scan Paths:</span>
              ${(r.scan_paths || []).map(p => `<span class="chip">${esc(p)}</span>`).join('')}
            </div>
            ${(r.errors || []).length ? (() => {
              const cfgInst = ((latestStatus && latestStatus.instance_configs) || []).find(i => i.name === r.instance);
              const errUrl = cfgInst && cfgInst.url ? cfgInst.url.replace(/\\/+$/, '') + '/settings/mediamanagement' : '';
              return `<div class="notice err" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
                <div>${r.errors.map(esc).join('<br/>')}</div>
                ${errUrl ? `<a href="${esc(errUrl)}" target="_blank" rel="noopener" style="display:inline-flex;align-items:center;gap:4px;padding:5px 10px;border:1px solid var(--border);border-radius:6px;background:var(--panel-2);color:var(--text);text-decoration:none;font-size:12px;white-space:nowrap;">Open ${esc(r.instance.toUpperCase())} Settings &#8599;</a>` : ''}
              </div>`;
            })() : ''}
            ${filtered.length ? `<div class="table-scroll" data-inst="${esc(r.instance)}"><table>
              <thead><tr>
                <th style="width:30px;"></th>
                <th>Matched Title</th>
                <th>Discovered Deep Path</th>
                <th>Quality &amp; Size</th>
                <th>Tags</th>
                <th>Status</th>
              </tr></thead>
              <tbody>
                ${filtered.slice(0, tablePageLimitMap[r.instance] || 100).map((it, idx) => {
                  const canSelect = it.status === 'would_import';
                  const isChecked = canSelect && selSet.has(it.arr_path);
                  const fixId = `fix-${r.instance}-${idx}`;
                  const candSelId = `cand-${r.instance}-${idx}`;
                  const extUrl = it.external_id
                    ? (r.arr_type === 'radarr'
                        ? `https://www.themoviedb.org/movie/${encodeURIComponent(it.external_id)}`
                        : `https://thetvdb.com/dereferrer/series/${encodeURIComponent(it.external_id)}`)
                    : null;
                  const confBadge = it.match_confidence === 'exact_id'
                    ? '<span class="pill green" style="font-size:10px;">Exact ID</span>'
                    : (it.match_confidence === 'title_year'
                        ? '<span class="pill green" style="font-size:10px;">Title + Year</span>'
                        : (it.match_confidence === 'title_only'
                            ? '<span class="pill amber" style="font-size:10px;">Title Only &mdash; Verify</span>'
                            : ''));
                  const cands = it.candidates || [];
                  const showFixControls = it.status === 'skipped';
                  const isMultiMovieWarn = it.reason && it.reason.includes('separate movie files');
                  const searchBtnLabel = it.status === 'skipped' ? 'Search...' : 'Change Match...';
                  return `<tr>
                    <td>${canSelect ? `<input type="checkbox" ${isChecked ? 'checked' : ''} onchange="toggleItem('${esc(r.instance)}', '${esc(it.arr_path)}', this.checked)" />` : ''}</td>
                    <td>
                      <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                        <strong>${esc(it.title || it.folder_name)}</strong>
                        ${it.year ? `<span style="color:var(--muted);">(${esc(it.year)})</span>` : ''}
                        ${confBadge}
                        ${it.status === 'extras' && it.extras_kind === 'special_episodes' ? '<span class="pill amber" style="font-size:10px;">Possible Special Episodes</span>' : ''}
                        ${it.status === 'extras' && it.extras_kind === 'extras_bonus' ? '<span class="pill muted" style="font-size:10px;">Bonus / Menus / NCOP</span>' : ''}
                        ${it.arr_file_status === 'missing_files' ? `<span class="pill red" style="font-size:10px;" title="Tracked in Arr but 0 files detected on disk">${esc(it.arr_file_label || '0 files in Arr')}</span><button class="sm" style="padding:1px 6px;font-size:10px;" onclick="refreshArrItem('${esc(r.instance)}', '${esc(it.arr_path)}', this)">Refresh Arr</button>` : ''}
                        ${it.arr_file_status === 'ok' && it.arr_file_label ? `<span class="pill green" style="font-size:10px;">${esc(it.arr_file_label)}</span>` : ''}
                        ${it.in_plex === true ? `<span class="pill" style="font-size:10px;background:rgba(229,160,13,0.16);color:#f5c542;border:1px solid rgba(229,160,13,0.35);" title="Verified in Plex${it.plex_title ? ': ' + esc(it.plex_title) : ''}${it.plex_servers && it.plex_servers.length ? ' (' + esc(it.plex_servers.join(', ')) + ')' : ''}">Plex &#10003;${(latestStatus?.plex_servers?.length || 0) > 1 && it.plex_servers?.length ? ' (' + esc(it.plex_servers.join(', ')) + ')' : ''}</span>` : ''}
                        ${it.in_plex === true && it.plex_missing_servers && it.plex_missing_servers.length > 0 ? `<span class="pill muted" style="font-size:10px;" title="Missing from linked Plex server(s)">Missing: ${esc(it.plex_missing_servers.join(', '))}</span>` : ''}
                        ${it.in_plex === false ? `<span class="pill muted" style="font-size:10px;" title="Not found in linked Plex server(s)">Not in Plex</span><button class="sm" style="padding:1px 6px;font-size:10px;" onclick="refreshPlexLibraries('${esc(r.arr_type)}', this, '${esc(r.instance)}')">Scan Plex</button>` : ''}
                        ${extUrl ? `<a href="${extUrl}" target="_blank" rel="noopener" style="font-size:11px;color:var(--accent);text-decoration:none;">${r.arr_type === 'radarr' ? 'TMDB' : 'TVDB'}:${esc(it.external_id)} &#8599;</a>` : ''}
                        ${(it.status !== 'imported' && it.status !== 'already_in_arr' && !isMultiMovieWarn) ? `<button class="sm" style="padding:2px 7px;font-size:11px;" onclick="openSearchMatchModal('${esc(r.instance)}', '${esc(r.arr_type)}', '${esc(it.folder_name)}', '${esc(it.arr_path)}', '${esc(it.root_folder)}', ${esc(JSON.stringify(it.tags || []))})">${searchBtnLabel}</button>` : ''}
                      </div>
                      ${it.misplaced_warning ? `<div style="font-size:11px;color:#f5b942;margin-top:3px;">&#9888; ${esc(it.misplaced_warning)} <button class="sm" style="padding:1px 6px;font-size:10px;margin-left:4px;" onclick="openMoveModal('${esc(it.arr_path)}')">Move...</button></div>` : ''}
                      ${it.reason ? `<div style="font-size:11px;color:${it.status === 'extras' ? (it.extras_kind === 'special_episodes' ? '#f5b942' : 'var(--muted)') : '#f58a7e'};margin-top:3px;">${esc(it.reason)}</div>` : ''}
                      ${showFixControls && !isMultiMovieWarn ? `
                        <div class="fix-inline" style="flex-wrap:wrap;">
                          ${cands.length ? `<select id="${candSelId}" style="font-size:12px;padding:4px 6px;max-width:240px;" onchange="if(this.value) document.getElementById('${fixId}').value = this.value;">
                            <option value="">Pick candidate (${cands.length})...</option>
                            ${cands.map(c => `<option value="${esc(c.id)}">${esc(c.title)} ${c.year ? '(' + esc(c.year) + ')' : ''} — ${r.arr_type === 'radarr' ? 'TMDB' : 'TVDB'}:${esc(c.id)}</option>`).join('')}
                          </select>` : ''}
                          <input id="${fixId}" type="text" style="width:125px;" value="${esc(it.plex_external_id || '')}" placeholder="${r.arr_type === 'radarr' ? 'TMDB ID' : 'TVDB ID'}" />
                          <button class="sm primary" onclick="submitFixMatch('${esc(r.instance)}', '${esc(it.arr_path)}', '${esc(it.root_folder)}', '${fixId}', ${esc(JSON.stringify(it.tags || []))})">${it.status === 'skipped' ? 'Fix &amp; Import' : 'Override &amp; Import'}</button>
                        </div>
                      ` : ''}
                    </td>
                    <td class="mono">${esc(it.arr_path)}</td>
                    <td style="white-space:nowrap;">
                      ${it.quality && it.quality !== 'Unknown' ? `<span class="pill accent">${esc(it.quality)}</span>` : '<span style="color:var(--muted);font-size:11px;">Unknown</span>'}
                      <div style="font-size:11px;color:var(--muted);margin-top:2px;">${esc(it.size_human || '0 B')}${it.file_count > 1 ? ` &bull; ${it.file_count} files` : ''}</div>
                    </td>
                    <td>${renderTags(it.tags)}</td>
                    <td style="white-space:nowrap;">
                      ${statusPill(it.status)}
                      <div style="margin-top:5px;display:flex;gap:4px;flex-wrap:wrap;">
                        ${(it.status === 'imported' || it.status === 'already_in_arr')
                          ? `${r.arr_type === 'sonarr' ? `<button class="sm" onclick="openEpisodeMapper('${esc(r.instance)}', '${esc(it.arr_path)}')">Map Episodes</button>` : ''}<button class="sm" onclick="openRenameModal('${esc(r.instance)}', '${esc(it.arr_path)}')">Rename</button><button class="sm" onclick="openFlattenModal('${esc(it.arr_path)}')">Flatten</button><button class="sm danger" onclick="removeItemFromArr('${esc(r.instance)}', '${esc(it.arr_path)}', '${esc(it.title || it.folder_name)}', true)">Remove</button>`
                          : `${isMultiMovieWarn ? `<button class="sm primary" onclick="openSplitModal('${esc(it.arr_path)}')">Split Subfolders</button>` : ''}<button class="sm" onclick="openFlattenModal('${esc(it.arr_path)}')">Flatten</button><button class="sm" onclick="openMoveModal('${esc(it.arr_path)}')">Move...</button><button class="sm" onclick="ignoreSingleItem('${esc(r.instance)}', '${esc(it.arr_path)}')">Ignore</button>`}
                      </div>
                    </td>
                  </tr>`;
                }).join('')}
                ${filtered.length > (tablePageLimitMap[r.instance] || 100) ? `
                  <tr><td colspan="6" style="text-align:center;padding:12px;">
                    <span style="font-size:12px;color:var(--muted);margin-right:10px;">Showing ${Math.min(filtered.length, tablePageLimitMap[r.instance] || 100)} of ${filtered.length} items</span>
                    <button type="button" class="sm primary" onclick="showMoreTableRows('${esc(r.instance)}', 100)">Show 100 More</button>
                    <button type="button" class="sm" style="margin-left:6px;" onclick="showMoreTableRows('${esc(r.instance)}', -1)">Show All (${filtered.length})</button>
                  </td></tr>` : ''}
              </tbody>
            </table></div>` : `<div class="empty">No items in <strong>${esc(r.instance)}</strong> match your active filter${activeLibraryFilter !== 'all' ? ' (Library: <strong>' + esc(activeLibraryFilter) + '</strong>)' : ''}. <button class="sm" style="margin-left:8px;" onclick="resetAllFilters()">Show All Items</button></div>`}
          </div>
        </div>`;
      }
      document.getElementById('search-count').textContent = `Showing ${totalMatched} of ${totalItems}`;
      el.innerHTML = html || '<div class="empty">No instances match the selected Arr filter.</div>';
      el.querySelectorAll('.table-scroll[data-inst]').forEach(s => {
        const key = s.getAttribute('data-inst');
        if (prevScrolls[key]) s.scrollTop = prevScrolls[key];
        s.addEventListener('pointerdown', () => { tablePointerDown = true; }, { passive: true });
        s.addEventListener('scroll', () => {
          lastTableScrollTs = Date.now();
          if (scrollResumeTimer) clearTimeout(scrollResumeTimer);
          scrollResumeTimer = setTimeout(() => {
            if (!tablePointerDown && Date.now() - lastTableScrollTs >= 1500) renderDiscovered(false);
          }, 1600);
        }, { passive: true });
      });
    }

    function renderArrPreview(arrType, containerId) {
      const results = ((latestStatus && latestStatus.last_results) || []).filter(r => r.arr_type === arrType);
      const el = document.getElementById(containerId);
      if (!results.length) {
        el.innerHTML = `<div class="empty">No ${arrType} instance configured yet. Add one under <strong>Connections &amp; Tags</strong>.</div>`;
        return;
      }
      const label = arrType === 'radarr' ? 'Radarr' : 'Sonarr';
      const itemLabel = arrType === 'radarr' ? 'Movies' : 'Series';
      el.innerHTML = results.map(r => `
        <div class="arr-mock">
          <div class="arr-topbar ${arrType}">
            <span>${label} &mdash; ${esc(r.instance)}</span>
            <span style="font-size:12px;font-weight:500;">${(r.arr_roots || []).length} Root Folder(s) &bull; ${(r.items || []).length} ${itemLabel}</span>
          </div>
          <div class="arr-section">
            <h4>Settings &rarr; Media Management &rarr; Root Folders</h4>
            <div class="root-chips">
              ${(r.arr_roots || []).map(rf => `<span class="chip">${esc(rf)}</span>`).join('') || '<span class="empty">None yet</span>'}
            </div>
          </div>
          <div class="arr-section">
            <h4>${itemLabel} Library (Tracked in Place)</h4>
            <div class="table-scroll"><table>
              <thead><tr><th>Title</th><th>Path on Disk</th><th>Tags</th><th>Root Folder</th><th>State</th></tr></thead>
              <tbody>
                ${(r.items || []).map(it => `<tr>
                  <td><strong>${esc(it.title || it.folder_name)}</strong> ${it.year ? `<span style="color:var(--muted);">(${esc(it.year)})</span>` : ''}</td>
                  <td class="mono">${esc(it.arr_path)}</td>
                  <td>${renderTags(it.tags)}</td>
                  <td class="mono">${esc(it.root_folder)}</td>
                  <td>${statusPill(it.status)}</td>
                </tr>`).join('')}
              </tbody>
            </table></div>
          </div>
        </div>
      `).join('');
    }

    function renderConnections(configs) {
      document.getElementById('conn-count').textContent = `${configs.length} configured`;
      const el = document.getElementById('connections-list');
      const manSel = document.getElementById('man-instance');
      const libSel = document.getElementById('lib-instance');
      const libsEl = document.getElementById('libraries-list');
      if (!configs.length) {
        el.innerHTML = '<div class="empty">No Radarr or Sonarr connections configured yet. Use the form above to add one.</div>';
        manSel.innerHTML = '<option value="">No instances configured</option>';
        libSel.innerHTML = '<option value="">Add a connection first</option>';
        libsEl.innerHTML = '<div class="empty">No libraries configured yet.</div>';
        return;
      }
      const sortedConfigs = [...configs].sort((a, b) => (a.type === b.type ? a.name.localeCompare(b.name) : (a.type === 'radarr' ? -1 : 1)));
      const prevLibVal = libSel.value;
      const prevManVal = manSel.value;
      const opts = sortedConfigs.map(c => {
        const label = c.name.toLowerCase() === c.type.toLowerCase() ? `${c.type.toUpperCase()}` : `${c.name} (${c.type})`;
        return `<option value="${esc(c.name)}">${esc(label)}</option>`;
      }).join('');
      manSel.innerHTML = opts;
      libSel.innerHTML = opts;
      if (prevLibVal && sortedConfigs.some(c => c.name === prevLibVal)) libSel.value = prevLibVal;
      if (prevManVal && sortedConfigs.some(c => c.name === prevManVal)) manSel.value = prevManVal;
      libsEl.innerHTML = sortedConfigs.map(inst => {
        const pill = inst.type === 'radarr' ? '<span class="pill radarr">RADARR</span>' : '<span class="pill sonarr">SONARR</span>';
        const showName = inst.name.toLowerCase() !== inst.type.toLowerCase() ? ` <strong>${esc(inst.name)}</strong>` : '';
        const paths = inst.paths || [];
        return `<div style="margin-bottom:16px;border:1px solid var(--border);border-radius:10px;overflow:hidden;">
          <div style="display:flex;justify-content:space-between;align-items:center;padding:9px 14px;background:var(--panel-2);border-bottom:1px solid var(--border);">
            <div style="display:flex;align-items:center;gap:8px;">${pill}${showName} <span style="font-size:12px;color:var(--muted);">${inst.type === 'radarr' ? 'Movies' : 'TV Shows'} &middot; ${paths.length} librar${paths.length === 1 ? 'y' : 'ies'}</span></div>
            <div style="display:flex;align-items:center;gap:10px;">
              <button type="button" class="sm" onclick="openRewritePathsModal('${esc(inst.name)}', '${esc(inst.type)}', '${esc((paths[0] && paths[0].root_folder) || '')}')">Bulk Fix Paths</button>
              <a href="${esc(inst.url)}" target="_blank" rel="noopener" class="mono" style="font-size:11px;color:var(--accent);text-decoration:none;">${esc(inst.url)} &#8599;</a>
            </div>
          </div>
          <table>
            <thead><tr><th>Library</th><th>Scan Path</th><th>Root Folder</th><th>Profile / Tags</th><th></th></tr></thead>
            <tbody>
              ${paths.map(p => {
                const effArr = p.arr_path || p.scan_path || '';
                const effRoot = p.root_folder || effArr;
                const warn = getLibraryPathWarning(effArr, effRoot);
                const arrDiff = p.arr_path && p.arr_path !== p.scan_path;
                return `<tr>
                  <td><strong>${esc(p.library || p.scan_path)}</strong></td>
                  <td class="mono">
                    ${esc(p.scan_path)}
                    ${arrDiff ? `<div style="font-size:11px;color:var(--muted);margin-top:2px;">Arr: ${esc(p.arr_path)}</div>` : ''}
                  </td>
                  <td class="mono">
                    ${esc(effRoot)}
                    ${warn ? `<div style="margin-top:4px;font-family:inherit;font-size:11px;display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                      <span class="pill ${warn.level === 'err' ? 'red' : 'amber'}">${esc(warn.msg)}</span>
                      <button class="sm" onclick='quickFixLibraryRoot(${esc(JSON.stringify(inst.name))}, ${esc(JSON.stringify(p))}, ${esc(JSON.stringify(warn.fix))})'>Fix &rarr; ${esc(warn.fix)}</button>
                    </div>` : ''}
                  </td>
                  <td style="font-size:12px;">
                    ${p.quality_profile ? `<span class="chip">${esc(p.quality_profile)}</span> ` : ''}
                    ${(p.tags || []).length ? renderTags(p.tags) : '<span style="color:var(--muted);">—</span>'}
                  </td>
                  <td style="white-space:nowrap;">
                    <button class="sm" onclick="triggerScan('${esc(p.library || inst.name)}')">Scan</button>
                    <button class="sm" onclick='editLibrary(${esc(JSON.stringify(inst.name))}, ${esc(JSON.stringify(p))})'>Edit</button>
                    ${paths.length > 1 ? `<button class="sm danger" onclick="removeLibrary('${esc(inst.name)}', '${esc(p.scan_path)}')">Remove</button>` : ''}
                  </td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>
        </div>`;
      }).join('');
      el.innerHTML = `<table>
        <thead><tr><th>Instance</th><th>URL</th><th>Scan Paths</th><th>Tagging</th><th>Actions</th></tr></thead>
        <tbody>
          ${sortedConfigs.map(c => {
            const pill = c.type === 'radarr' ? '<span class="pill radarr">RADARR</span>' : '<span class="pill sonarr">SONARR</span>';
            const extraName = c.name.toLowerCase() !== c.type.toLowerCase() ? ` <strong>${esc(c.name)}</strong>` : '';
            return `<tr>
            <td>${pill}${extraName}</td>
            <td class="mono">${esc(c.url)}</td>
            <td class="mono">${(c.paths || []).map(p => p.scan_path === p.arr_path ? p.scan_path : `${p.scan_path} -> ${p.arr_path}`).map(esc).join('<br/>')}</td>
            <td style="font-size:12px;">
              ${c.auto_tag_from_folders ? '<span class="pill accent">Folder Tags</span> ' : ''}
              ${c.tag_file_name ? `<span class="chip">${esc(c.tag_file_name)}</span>` : ''}
              ${(c.tags || []).length ? '<div style="margin-top:4px;">' + renderTags(c.tags) + '</div>' : ''}
            </td>
            <td style="white-space:nowrap;">
              <button class="sm" onclick='editInstance(${JSON.stringify(c)})'>Edit</button>
              <button class="sm danger" onclick="deleteInstance('${esc(c.name)}')">Remove</button>
            </td>
          </tr>`;
          }).join('')}
        </tbody>
      </table>`;
    }

    function onTypeChange() {
      const t = document.getElementById('cfg-type').value;
      const nameEl = document.getElementById('cfg-name');
      const scanEl = document.getElementById('cfg-scan-paths');
      if (nameEl.value === 'radarr' || nameEl.value === 'sonarr') nameEl.value = t;
      if (scanEl.value === '/movies' || scanEl.value === '/tv') scanEl.value = t === 'radarr' ? '/movies' : '/tv';
    }

    function syncProfileInput() {
      const v = document.getElementById('cfg-profile-select').value;
      if (v) document.getElementById('cfg-profile').value = v;
    }

    function toggleAddConnPanel(force) {
      const w = document.getElementById('add-conn-wrap');
      if (!w) return;
      const show = force === undefined ? w.style.display === 'none' : !!force;
      w.style.display = show ? 'block' : 'none';
      if (show) document.getElementById('cfg-url').focus();
    }

    function editInstance(c) {
      document.getElementById('edit-conn-title').textContent = `Edit ${c.type.toUpperCase()} Connection (${c.name})`;
      document.getElementById('edit-conn-name').value = c.name;
      document.getElementById('edit-conn-type').value = c.type;
      document.getElementById('edit-conn-url').value = c.url || '';
      document.getElementById('edit-conn-apikey').value = '';
      document.getElementById('edit-conn-profile').value = c.quality_profile || '';
      document.getElementById('edit-conn-mode').value = c.mode || 'direct_import';
      document.getElementById('edit-conn-auto-tag').checked = !!c.auto_tag_from_folders;
      document.getElementById('edit-conn-tag-file').value = c.tag_file_name ?? '.recursivarr-tags';
      document.getElementById('edit-conn-tags').value = (c.tags || []).join(', ');
      document.getElementById('edit-conn-feedback').innerHTML = `<div class="notice">Existing API key (${esc(c.api_key_masked)}) is kept unless you enter a new one. Your Plex-Style Libraries are preserved automatically.</div>`;
      openModal('edit-conn-modal');
    }

    async function saveEditConnection() {
      const fb = document.getElementById('edit-conn-feedback');
      const name = document.getElementById('edit-conn-name').value;
      const existing = ((latestStatus && latestStatus.instance_configs) || []).find(c => c.name === name);
      const paths = existing ? (existing.paths || []) : [];
      const payload = {
        name,
        type: document.getElementById('edit-conn-type').value,
        url: document.getElementById('edit-conn-url').value.trim(),
        api_key: document.getElementById('edit-conn-apikey').value.trim(),
        paths,
        quality_profile: document.getElementById('edit-conn-profile').value.trim() || null,
        mode: document.getElementById('edit-conn-mode').value,
        auto_tag_from_folders: document.getElementById('edit-conn-auto-tag').checked,
        tag_file_name: document.getElementById('edit-conn-tag-file').value.trim(),
        tags: document.getElementById('edit-conn-tags').value.trim(),
        ensure_base_root: existing ? existing.ensure_base_root : true,
        monitored: existing ? existing.monitored : true,
        search_on_add: existing ? existing.search_on_add : false,
        scan_now: true,
      };
      const resp = await fetch('/api/instances', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload),
      });
      const data = await resp.json();
      if (data.ok) {
        closeModal('edit-conn-modal');
        startPolling();
      } else {
        fb.innerHTML = `<div class="notice err">${esc(data.error || 'Could not save connection')}</div>`;
      }
    }

    function resetConnForm() {
      document.getElementById('cfg-type').value = 'radarr';
      document.getElementById('cfg-name').value = 'radarr';
      document.getElementById('cfg-url').value = '';
      document.getElementById('cfg-apikey').value = '';
      document.getElementById('cfg-scan-paths').value = '/movies';
      document.getElementById('cfg-arr-paths').value = '';
      document.getElementById('cfg-profile').value = '';
      document.getElementById('cfg-profile-select').innerHTML = '<option value="">(Test Connection to load profiles, or type below)</option>';
      document.getElementById('cfg-mode').value = 'direct_import';
      document.getElementById('cfg-auto-tag').checked = true;
      document.getElementById('cfg-tag-file').value = '.recursivarr-tags';
      document.getElementById('cfg-tags').value = '';
      document.getElementById('conn-feedback').innerHTML = '';
    }

    async function testConnection() {
      const fb = document.getElementById('conn-feedback');
      fb.innerHTML = '<div class="notice">Testing connection...</div>';
      const resp = await fetch('/api/test-connection', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          name: document.getElementById('cfg-name').value.trim(),
          type: document.getElementById('cfg-type').value,
          url: document.getElementById('cfg-url').value.trim(),
          api_key: document.getElementById('cfg-apikey').value.trim(),
        })
      });
      const data = await resp.json();
      if (data.ok) {
        const profiles = data.quality_profiles || [];
        const sel = document.getElementById('cfg-profile-select');
        sel.innerHTML = '<option value="">Select Quality Profile...</option>' +
          profiles.map(p => `<option value="${esc(p.name)}">${esc(p.name)} (ID ${p.id})</option>`).join('');
        if (profiles.length && !document.getElementById('cfg-profile').value) {
          sel.value = profiles[0].name;
          document.getElementById('cfg-profile').value = profiles[0].name;
        }
        const roots = (data.root_folders || []).join(', ') || 'none yet';
        const tags = (data.tags || []).join(', ') || 'none yet';
        fb.innerHTML = `<div class="notice ok">Connected to <strong>${esc(data.appName)} v${esc(data.version)}</strong>!<br/>Loaded ${profiles.length} quality profile(s) &bull; Root folders: <code>${esc(roots)}</code> &bull; Existing tags: <code>${esc(tags)}</code></div>`;
      } else {
        fb.innerHTML = `<div class="notice err">Connection failed: ${esc(data.error)}</div>`;
      }
    }

    async function saveInstance() {
      const fb = document.getElementById('conn-feedback');
      const payload = {
        name: document.getElementById('cfg-name').value.trim(),
        type: document.getElementById('cfg-type').value,
        url: document.getElementById('cfg-url').value.trim(),
        api_key: document.getElementById('cfg-apikey').value.trim(),
        scan_path: document.getElementById('cfg-scan-paths').value.trim(),
        arr_path: document.getElementById('cfg-arr-paths').value.trim(),
        quality_profile: document.getElementById('cfg-profile').value.trim() || null,
        mode: document.getElementById('cfg-mode').value,
        auto_tag_from_folders: document.getElementById('cfg-auto-tag').checked,
        tag_file_name: document.getElementById('cfg-tag-file').value.trim(),
        tags: document.getElementById('cfg-tags').value.trim(),
        scan_now: true,
      };
      const resp = await fetch('/api/instances', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload)
      });
      const data = await resp.json();
      if (data.ok) {
        const persistNote = data.persisted
          ? 'Saved to <code>/config/config.yml</code>.'
          : 'Active in memory (mount <code>/config</code> read-write in Unraid to persist across restarts).';
        fb.innerHTML = `<div class="notice ok">Saved <strong>${esc(data.instance.name)}</strong> and triggered a dry-run scan. ${persistNote}</div>`;
        startPolling();
      } else {
        fb.innerHTML = `<div class="notice err">Could not save: ${esc(data.error)}</div>`;
      }
    }

    async function deleteInstance(name) {
      if (!confirm(`Remove connection "${name}"?`)) return;
      await fetch('/api/instances?name=' + encodeURIComponent(name), {method: 'DELETE'});
      delete selectedMap[name];
      await refreshStatus();
    }

    async function addLibrary() {
      const fb = document.getElementById('lib-feedback');
      const resp = await fetch('/api/libraries', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          library: document.getElementById('lib-name').value.trim(),
          instance: document.getElementById('lib-instance').value,
          scan_path: document.getElementById('lib-scan-path').value.trim(),
          root_folder: document.getElementById('lib-root-folder').value.trim(),
          quality_profile: document.getElementById('lib-profile').value.trim() || null,
          tags: document.getElementById('lib-tags').value.trim(),
          scan_now: true,
        })
      });
      const data = await resp.json();
      if (data.ok) {
        fb.innerHTML = `<div class="notice ok">Added library path and triggered dry run.</div>`;
        document.getElementById('lib-name').value = '';
        document.getElementById('lib-scan-path').value = '';
        document.getElementById('lib-root-folder').value = '';
        document.getElementById('lib-profile').value = '';
        document.getElementById('lib-tags').value = '';
        startPolling();
      } else {
        fb.innerHTML = `<div class="notice err">Error: ${esc(data.error)}</div>`;
      }
    }

    function getTopLevelRoot(p) {
      const segs = String(p || '').trim().split('/').filter(Boolean);
      return segs.length ? '/' + segs[0] : '';
    }

    function getLibraryPathWarning(arrPath, rootFolder) {
      const ap = String(arrPath || '').trim().replace(/\\/+$/, '');
      const rf = String(rootFolder || '').trim().replace(/\\/+$/, '');
      if (!ap || !rf) return null;
      const top = getTopLevelRoot(ap);
      if (ap !== rf && !ap.startsWith(rf + '/')) {
        return { level: 'err', msg: `Root ${rf} does not contain ${ap}`, fix: top };
      }
      return null;
    }

    function checkLibPathWarning() {
      const el = document.getElementById('lib-path-warning');
      if (!el) return;
      const sp = document.getElementById('lib-scan-path').value.trim();
      const rf = document.getElementById('lib-root-folder').value.trim();
      const warn = getLibraryPathWarning(sp, rf);
      if (!warn) { el.innerHTML = ''; return; }
      el.innerHTML = `<div class="notice ${warn.level === 'err' ? 'err' : ''}" style="display:flex;justify-content:space-between;align-items:center;gap:10px;">
        <span><strong>Path check:</strong> ${esc(warn.msg)}. Radarr/Sonarr expect the top-level root (e.g. <code>${esc(warn.fix)}</code>).</span>
        <button type="button" class="sm" onclick="document.getElementById('lib-root-folder').value='${esc(warn.fix)}';checkLibPathWarning();">Use ${esc(warn.fix)}</button>
      </div>`;
    }

    async function quickFixLibraryRoot(instName, p, fixedRoot) {
      const fb = document.getElementById('lib-feedback');
      const resp = await fetch('/api/libraries', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          instance: instName,
          library: p.library || '',
          scan_path: p.scan_path,
          arr_path: p.arr_path || p.scan_path,
          root_folder: fixedRoot,
          quality_profile: p.quality_profile || '',
          tags: (p.tags || []).join(', '),
        }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        fb.innerHTML = `<div class="notice err">${esc(data.error || 'Fix failed')}</div>`;
      } else {
        fb.innerHTML = `<div class="notice ok">Updated <strong>${esc(p.library || p.scan_path)}</strong> Root Folder &rarr; <code>${esc(fixedRoot)}</code> and started a Dry Run.</div>`;
        startPolling();
      }
    }

    function checkEditLibPathWarning() {
      const el = document.getElementById('edit-lib-path-warning');
      if (!el) return;
      const sp = document.getElementById('edit-lib-scan').value.trim();
      const ap = (document.getElementById('edit-lib-arr')?.value || '').trim() || sp;
      const rf = document.getElementById('edit-lib-root').value.trim();
      const warn = getLibraryPathWarning(ap, rf);
      if (!warn) { el.innerHTML = ''; return; }
      el.innerHTML = `<div class="notice ${warn.level === 'err' ? 'err' : ''}" style="display:flex;justify-content:space-between;align-items:center;gap:10px;">
        <span><strong>Path check:</strong> ${esc(warn.msg)}.</span>
        <button type="button" class="sm" onclick="document.getElementById('edit-lib-root').value='${esc(warn.fix)}';checkEditLibPathWarning();">Use ${esc(warn.fix)}</button>
      </div>`;
    }

    function editLibrary(instName, p) {
      document.getElementById('edit-lib-title').textContent = `Edit Library (${instName.toUpperCase()})`;
      document.getElementById('edit-lib-instance').value = instName;
      document.getElementById('edit-lib-orig-path').value = p.scan_path || '';
      document.getElementById('edit-lib-name').value = p.library || '';
      document.getElementById('edit-lib-scan').value = p.scan_path || '';
      document.getElementById('edit-lib-arr').value = (p.arr_path && p.arr_path !== p.scan_path) ? p.arr_path : '';
      document.getElementById('edit-lib-root').value = p.root_folder || '';
      document.getElementById('edit-lib-profile').value = p.quality_profile || '';
      document.getElementById('edit-lib-tags').value = (p.tags || []).join(', ');
      document.getElementById('edit-lib-feedback').innerHTML = '';
      checkEditLibPathWarning();
      openModal('edit-lib-modal');
    }

    async function verifyEditLibrary() {
      const fb = document.getElementById('edit-lib-feedback');
      fb.innerHTML = '<div class="notice">Checking Scan Path and live Arr root folders...</div>';
      const sp = document.getElementById('edit-lib-scan').value.trim();
      const ap = (document.getElementById('edit-lib-arr')?.value || '').trim();
      const rf = document.getElementById('edit-lib-root').value.trim();
      const qp = document.getElementById('edit-lib-profile').value.trim();
      try {
        const resp = await fetch('/api/verify-library', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            instance: document.getElementById('edit-lib-instance').value,
            scan_path: sp,
            arr_path: ap,
            root_folder: rf,
            quality_profile: qp,
          }),
        });
        const data = await resp.json();
        if (!resp.ok || !data.ok) {
          fb.innerHTML = `<div class="notice err">${esc(data.error || 'Verification failed')}</div>`;
          return;
        }
        const rows = (data.checks || []).map(c => {
          const icon = c.level === 'ok' ? '&#10003;' : (c.level === 'warn' ? '&#9888;' : '&#10007;');
          const color = c.level === 'ok' ? 'var(--ok)' : (c.level === 'warn' ? 'var(--warn)' : 'var(--err)');
          return `<div style="margin:3px 0;color:${color};font-size:12px;"><strong>${icon}</strong> ${esc(c.text)}</div>`;
        }).join('');
        let fixHtml = '';
        const openArrLink = data.media_management_url
          ? `<a href="${esc(data.media_management_url)}" target="_blank" rel="noopener" class="btn sm" style="display:inline-flex;align-items:center;gap:4px;padding:5px 10px;border:1px solid var(--border);border-radius:6px;background:var(--panel-2);color:var(--text);text-decoration:none;font-size:12px;">Open ${esc(data.instance_label || 'Arr')} Media Management &#8599;</a>`
          : '';
        if (!data.all_good && data.suggested_root) {
          fixHtml = `<div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
            <button type="button" class="sm primary" onclick="applyVerifiedLibrarySuggestion(${esc(JSON.stringify(data.suggested_root))}, ${esc(JSON.stringify(data.suggested_arr_path || data.suggested_root))})">Auto-Fill Root (${esc(data.suggested_root)}) &amp; Arr Path</button>
            ${openArrLink}
          </div>`;
        } else if (!data.all_good) {
          const rootBtns = (data.arr_roots || []).length
            ? `<span style="font-size:11px;color:var(--muted);">Use Arr Root:</span>` +
              data.arr_roots.map(r => `<button type="button" class="sm" onclick="document.getElementById('edit-lib-root').value=${esc(JSON.stringify(r))};checkEditLibPathWarning();verifyEditLibrary();">${esc(r)}</button>`).join('')
            : '';
          fixHtml = `<div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap;align-items:center;">${rootBtns}${openArrLink}</div>`;
        }
        fb.innerHTML = `<div class="notice ${data.all_good ? 'ok' : 'err'}">
          <div style="font-weight:600;margin-bottom:4px;">${data.all_good ? 'All checks passed — ready to save &amp; scan!' : 'Path issues found:'}</div>
          ${rows}${fixHtml}
        </div>`;
      } catch (e) {
        fb.innerHTML = `<div class="notice err">Verify error: ${esc(String(e))}</div>`;
      }
    }

    function applyVerifiedLibrarySuggestion(rootPath, arrPath) {
      document.getElementById('edit-lib-root').value = rootPath || '';
      document.getElementById('edit-lib-arr').value = arrPath || '';
      checkEditLibPathWarning();
      verifyEditLibrary();
    }

    let rwPreviewCount = 0;

    function openRewritePathsModal(instName, instType, defaultRoot) {
      document.getElementById('rw-instance').value = instName;
      document.getElementById('rw-title').textContent = `Bulk Fix Arr Paths (${instName.toUpperCase()})`;
      const defOld = instType === 'sonarr' ? '/tv' : '/movies';
      const defNew = (defaultRoot && defaultRoot !== defOld) ? defaultRoot : (instType === 'sonarr' ? '/data/media/tv' : '/data/media/movies');
      document.getElementById('rw-old').value = defOld;
      document.getElementById('rw-new').value = defNew;
      document.getElementById('rw-root').value = defNew;
      document.getElementById('rw-body').innerHTML = '';
      document.getElementById('rw-apply-btn').style.display = 'none';
      rwPreviewCount = 0;
      openModal('rewrite-paths-modal');
    }

    async function previewRewriteArrPaths() {
      const box = document.getElementById('rw-body');
      const btn = document.getElementById('rw-apply-btn');
      btn.style.display = 'none';
      box.innerHTML = '<div class="notice">Loading items from Arr...</div>';
      try {
        const resp = await fetch('/api/rewrite-arr-paths', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            instance: document.getElementById('rw-instance').value,
            old_prefix: document.getElementById('rw-old').value.trim(),
            new_prefix: document.getElementById('rw-new').value.trim(),
            new_root_folder: document.getElementById('rw-root').value.trim(),
            dry_run: true,
          }),
        });
        const data = await resp.json();
        if (!resp.ok || !data.ok) {
          box.innerHTML = `<div class="notice err">${esc(data.error || 'Preview failed')}</div>`;
          return;
        }
        rwPreviewCount = data.count || 0;
        if (!rwPreviewCount) {
          box.innerHTML = '<div class="notice ok">No items found matching that Old Path Prefix—everything looks clean!</div>';
          return;
        }
        const rows = (data.changes || []).map(c => `
          <tr>
            <td><strong>${esc(c.title)}</strong></td>
            <td class="mono" style="font-size:11px;color:var(--err);word-break:break-all;">${esc(c.from)}</td>
            <td class="mono" style="font-size:11px;color:var(--ok);word-break:break-all;">${esc(c.to)}</td>
          </tr>`).join('');
        box.innerHTML = `<div class="notice">Found <strong>${rwPreviewCount}</strong> item(s) to update (no files will be moved on disk):</div>
          <div style="max-height:280px;overflow-y:auto;border:1px solid var(--border);border-radius:8px;margin-top:8px;">
            <table>
              <thead><tr><th>Title</th><th>Current Path in Arr</th><th>New Path in Arr</th></tr></thead>
              <tbody>${rows}</tbody>
            </table>
          </div>`;
        btn.textContent = `Update ${rwPreviewCount} Path(s) in Arr (No Files Moved)`;
        btn.style.display = 'inline-block';
      } catch (e) {
        box.innerHTML = `<div class="notice err">Error: ${esc(String(e))}</div>`;
      }
    }

    async function applyRewriteArrPaths() {
      if (!rwPreviewCount) return;
      if (!confirm(`Update ${rwPreviewCount} item path(s) in Arr (moveFiles=false, no files moved on disk)?`)) return;
      const box = document.getElementById('rw-body');
      const btn = document.getElementById('rw-apply-btn');
      btn.disabled = true;
      box.innerHTML = `<div class="notice">Updating ${rwPreviewCount} item(s) in Arr...</div>`;
      try {
        const resp = await fetch('/api/rewrite-arr-paths', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            instance: document.getElementById('rw-instance').value,
            old_prefix: document.getElementById('rw-old').value.trim(),
            new_prefix: document.getElementById('rw-new').value.trim(),
            new_root_folder: document.getElementById('rw-root').value.trim(),
            dry_run: false,
          }),
        });
        const data = await resp.json();
        btn.disabled = false;
        btn.style.display = 'none';
        if (!resp.ok || !data.ok) {
          box.innerHTML = `<div class="notice err">${esc(data.error || 'Update failed')}</div>`;
          return;
        }
        const errHtml = (data.errors || []).length
          ? `<div class="notice err" style="margin-top:8px;">${data.errors.map(esc).join('<br/>')}</div>`
          : '';
        box.innerHTML = `<div class="notice ok">Updated <strong>${data.updated}</strong> of ${data.count} item(s) in Arr (no files moved). Refresh System &rarr; Status in Sonarr/Radarr to clear the missing root folder alert!</div>${errHtml}`;
      } catch (e) {
        btn.disabled = false;
        box.innerHTML = `<div class="notice err">Error: ${esc(String(e))}</div>`;
      }
    }

    async function saveEditLibrary() {
      const fb = document.getElementById('edit-lib-feedback');
      const sp = document.getElementById('edit-lib-scan').value.trim();
      const ap = (document.getElementById('edit-lib-arr')?.value || '').trim() || sp;
      const resp = await fetch('/api/libraries', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          instance: document.getElementById('edit-lib-instance').value,
          original_scan_path: document.getElementById('edit-lib-orig-path').value,
          library: document.getElementById('edit-lib-name').value.trim(),
          scan_path: sp,
          arr_path: ap,
          root_folder: document.getElementById('edit-lib-root').value.trim(),
          quality_profile: document.getElementById('edit-lib-profile').value.trim() || null,
          tags: document.getElementById('edit-lib-tags').value.trim(),
          scan_now: true,
        }),
      });
      const data = await resp.json();
      if (data.ok) {
        closeModal('edit-lib-modal');
        document.getElementById('lib-feedback').innerHTML = `<div class="notice ok">Saved library changes and started a scan.</div>`;
        startPolling();
      } else {
        fb.innerHTML = `<div class="notice err">${esc(data.error || 'Could not save library')}</div>`;
      }
    }

    async function removeLibrary(instName, scanPath) {
      if (!confirm(`Remove library path "${scanPath}" from ${instName}?`)) return;
      const resp = await fetch(`/api/libraries?instance=${encodeURIComponent(instName)}&scan_path=${encodeURIComponent(scanPath)}`, {method: 'DELETE'});
      const data = await resp.json();
      if (!data.ok) alert(data.error || 'Could not remove library');
      else startPolling();
    }

    async function removeItemFromArr(instName, arrPath, title, ignoreAfter) {
      if (!confirm(`Remove "${title}" from ${instName} and add it to Recursivarr's Ignore List so it isn't re-imported?\\n\\nYour media files on disk will NOT be deleted (deleteFiles=false).`)) return;
      const resp = await fetch('/api/remove-item', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({instance: instName, arr_path: arrPath, ignore: ignoreAfter})
      });
      const data = await resp.json();
      if (!data.ok) alert(data.error || 'Could not remove item');
      else await refreshStatus();
    }

    async function ignorePureExtrasForInstance(instanceName) {
      const r = (latestStatus?.last_results || []).find(x => x.instance === instanceName);
      if (!r) return;
      const targets = getFilteredItemsForResult(r).filter(i => i.status === 'extras' && i.extras_kind === 'extras_bonus');
      if (!targets.length) return;
      if (!confirm(`Ignore ${targets.length} pure extras/menus/NCOP folder(s) in ${instanceName.toUpperCase()}? (Any folders flagged with possible special episodes will NOT be ignored.)`)) return;
      for (const it of targets) {
        await fetch('/api/ignore-item', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ instance: instanceName, arr_path: it.arr_path }),
        });
      }
      await refreshStatus();
    }

    async function ignoreSingleItem(instName, arrPath) {
      const resp = await fetch('/api/remove-item', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({instance: instName, arr_path: arrPath, ignore: true})
      });
      const data = await resp.json();
      if (!data.ok) alert(data.error || 'Could not ignore path');
      else await refreshStatus();
    }

    let schedSelectedDays = new Set([0, 1, 2, 3, 4, 5, 6]);
    let settingsInitialized = false;

    function toggleSchedDay(d) {
      if (schedSelectedDays.has(d)) schedSelectedDays.delete(d);
      else schedSelectedDays.add(d);
      renderSchedDayButtons();
    }

    function renderSchedDayButtons() {
      document.querySelectorAll('#sched-days-btns [data-dow]').forEach(btn => {
        const d = parseInt(btn.getAttribute('data-dow'), 10);
        btn.classList.toggle('active', schedSelectedDays.has(d));
      });
    }

    function toggleScheduleFields() {
      const mode = document.getElementById('set-sched-mode')?.value || 'interval';
      const show = (id, cond) => { const el = document.getElementById(id); if (el) el.style.display = cond ? '' : 'none'; };
      show('sched-interval-wrap', mode === 'interval');
      show('sched-time-wrap', ['daily', 'weekly', 'monthly', 'once'].includes(mode));
      show('sched-days-wrap', mode === 'weekly');
      show('sched-dom-wrap', mode === 'monthly');
      show('sched-date-wrap', mode === 'once');
    }

    function renderSettings(status) {
      const nr = document.getElementById('next-run-pill');
      if (nr) {
        if (status.next_run_at) {
          const d = new Date(status.next_run_at);
          nr.innerHTML = `Next run: <strong>${esc(d.toLocaleString())}</strong> (${esc(status.server_timezone || 'local')})`;
        } else {
          nr.innerHTML = status.watch_new_content
            ? 'Schedule: <strong>Auto-Watch only</strong>'
            : 'Schedule: <strong>Manual only</strong>';
        }
      }
      const tzLbl = document.getElementById('sched-tz-label');
      if (tzLbl && status.server_timezone) tzLbl.textContent = status.server_timezone;
      const plexSrvs = status.plex_servers || [];
      const pp = document.getElementById('plex-status-pill');
      if (pp) pp.innerHTML = plexSrvs.length ? `<span style="color:var(--green);">${plexSrvs.length} Plex server(s) connected</span>` : 'No Plex servers';
      const psb = document.getElementById('plex-sync-btn');
      if (psb) psb.style.display = plexSrvs.length ? '' : 'none';
      const prb = document.getElementById('plex-refresh-btn');
      if (prb) prb.style.display = plexSrvs.length ? '' : 'none';
      renderPlexServers(plexSrvs, status.instance_configs || []);

      if (!settingsInitialized) {
        settingsInitialized = true;
        const sm = document.getElementById('set-sched-mode');
        if (sm) sm.value = status.schedule_mode || 'interval';
        const iv = document.getElementById('set-interval');
        if (iv) iv.value = status.scan_interval_minutes ?? 60;
        const st = document.getElementById('set-sched-time');
        if (st) st.value = status.schedule_time || '03:00';
        const dom = document.getElementById('set-sched-dom');
        if (dom) dom.value = status.schedule_day_of_month ?? 1;
        const sd = document.getElementById('set-sched-date');
        if (sd) sd.value = status.schedule_date || '';
        schedSelectedDays = new Set(Array.isArray(status.schedule_days) ? status.schedule_days : [0,1,2,3,4,5,6]);
        renderSchedDayButtons();
        toggleScheduleFields();
        const w = document.getElementById('set-watch');
        if (w) w.checked = !!status.watch_new_content;
        const ws = document.getElementById('set-watch-secs');
        if (ws) ws.value = status.watch_interval_seconds ?? 60;
        const ss = document.getElementById('set-skip-startup');
        if (ss) ss.checked = status.skip_startup_scan_if_cached !== false;
        const ll = document.getElementById('set-loglevel');
        if (ll) ll.value = status.log_level || 'INFO';
        const dr = document.getElementById('set-dryrun');
        if (dr) dr.checked = !!status.dry_run;
      }
      const ignored = status.ignored_paths || [];
      document.getElementById('ignored-count').textContent = `${ignored.length} ignored`;
      const el = document.getElementById('ignored-list');
      if (!ignored.length) {
        el.innerHTML = '<div class="empty">No ignored paths yet.</div>';
        return;
      }
      el.innerHTML = `<table>
        <thead><tr><th>Ignored Path</th><th style="width:110px;"></th></tr></thead>
        <tbody>
          ${ignored.map(p => `<tr><td class="mono">${esc(p)}</td><td><button class="sm" onclick="restoreIgnoredPath('${esc(p)}')">Restore</button></td></tr>`).join('')}
        </tbody>
      </table>`;
    }

    async function refreshArrItem(instanceName, arrPath, btn) {
      if (btn) { btn.disabled = true; btn.textContent = 'Refreshing...'; }
      try {
        const resp = await fetch('/api/refresh-arr-item', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ instance: instanceName, arr_path: arrPath }),
        });
        const data = await resp.json();
        if (btn) btn.textContent = data.ok ? 'Queued ✓' : 'Failed';
      } catch (e) {
        if (btn) { btn.disabled = false; btn.textContent = 'Refresh Arr'; }
      }
    }

    let plexInstancesSig = '';
    function renderPlexServers(servers, instances) {
      const listEl = document.getElementById('plex-servers-list');
      if (listEl) {
        if (!servers.length) {
          listEl.innerHTML = '<div style="font-size:12px;color:var(--muted);">No Plex servers added yet. Add one below to enable cross-sync verification.</div>';
        } else {
          listEl.innerHTML = servers.map(s => {
            const linked = (s.instances && s.instances.length)
              ? s.instances.map(i => `<span class="pill blue" style="font-size:11px;">${esc(i)}</span>`).join(' ')
              : '<span class="pill green" style="font-size:11px;">All Arr Instances</span>';
            return `<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:10px 12px;border:1px solid var(--border);border-radius:10px;background:var(--panel-2);margin-bottom:8px;">
              <div>
                <div style="font-weight:700;font-size:13px;">${esc(s.name)} <span style="font-weight:400;color:var(--muted);font-size:12px;">${esc(s.url)}</span></div>
                <div style="margin-top:4px;display:flex;gap:6px;align-items:center;flex-wrap:wrap;font-size:11px;color:var(--muted);">
                  <span>Token: <code>${esc(s.token_masked || '••••')}</code></span>
                  <span>Linked to:</span> ${linked}
                </div>
              </div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">
                <button type="button" class="sm" onclick="testSavedPlexServer('${esc(s.name)}')">Test</button>
                <button type="button" class="sm" onclick="refreshPlexLibraries('', this, '', '${esc(s.name)}')">Scan</button>
                <button type="button" class="sm" onclick="editPlexServer('${esc(s.name)}')">Edit</button>
                <button type="button" class="sm danger" onclick="deletePlexServer('${esc(s.name)}')">Remove</button>
              </div>
            </div>`;
          }).join('');
        }
      }
      const cbEl = document.getElementById('plex-instance-checkboxes');
      const sig = instances.map(i => i.name).join('|');
      if (cbEl && sig !== plexInstancesSig) {
        plexInstancesSig = sig;
        cbEl.innerHTML = instances.length
          ? instances.map(i => `<label style="display:inline-flex;align-items:center;gap:5px;padding:4px 10px;border:1px solid var(--border);border-radius:8px;font-size:12px;cursor:pointer;"><input type="checkbox" class="plex-inst-cb" value="${esc(i.name)}" /> ${esc(i.name)} <span style="color:var(--muted);font-size:11px;">(${esc(i.type)})</span></label>`).join('')
          : '<span style="font-size:12px;color:var(--muted);">No Arr instances configured yet.</span>';
      }
    }

    function editPlexServer(name) {
      const srv = (latestStatus?.plex_servers || []).find(s => s.name === name);
      if (!srv) return;
      document.getElementById('set-plex-orig-name').value = srv.name;
      document.getElementById('set-plex-name').value = srv.name;
      document.getElementById('set-plex-url').value = srv.url;
      document.getElementById('set-plex-token').value = '';
      document.querySelectorAll('.plex-inst-cb').forEach(cb => {
        cb.checked = (srv.instances || []).includes(cb.value);
      });
      document.getElementById('plex-form-title').textContent = `Edit Plex Server: ${srv.name}`;
      document.getElementById('plex-cancel-edit-btn').style.display = '';
    }

    function resetPlexForm() {
      document.getElementById('set-plex-orig-name').value = '';
      document.getElementById('set-plex-name').value = '';
      document.getElementById('set-plex-url').value = '';
      document.getElementById('set-plex-token').value = '';
      document.querySelectorAll('.plex-inst-cb').forEach(cb => cb.checked = false);
      document.getElementById('plex-form-title').textContent = 'Add Plex Server';
      document.getElementById('plex-cancel-edit-btn').style.display = 'none';
    }

    async function testSavedPlexServer(name) {
      const fb = document.getElementById('plex-feedback');
      fb.innerHTML = `<div class="notice">Testing ${esc(name)}...</div>`;
      const resp = await fetch('/api/plex/test', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ name }),
      });
      const data = await resp.json();
      if (data.ok) {
        const libs = (data.sections || []).map(s => `${s.title} (${s.type})`).join(', ');
        fb.innerHTML = `<div class="notice ok">Connected to <strong>${esc(data.server_name)}</strong> — libraries: ${esc(libs || 'none')}</div>`;
      } else {
        fb.innerHTML = `<div class="notice err">Plex test failed: ${esc(data.error || 'Unknown error')}</div>`;
      }
    }

    async function testPlexConnection() {
      const fb = document.getElementById('plex-feedback');
      fb.innerHTML = '<div class="notice">Testing Plex connection...</div>';
      const resp = await fetch('/api/plex/test', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          name: document.getElementById('set-plex-orig-name').value.trim(),
          url: document.getElementById('set-plex-url').value.trim(),
          token: document.getElementById('set-plex-token').value.trim(),
        }),
      });
      const data = await resp.json();
      if (data.ok) {
        const libs = (data.sections || []).map(s => `${s.title} (${s.type})`).join(', ');
        fb.innerHTML = `<div class="notice ok">Connected to <strong>${esc(data.server_name)}</strong> — libraries: ${esc(libs || 'none')}</div>`;
      } else {
        fb.innerHTML = `<div class="notice err">Plex test failed: ${esc(data.error || 'Unknown error')}</div>`;
      }
    }

    async function savePlexServer() {
      const fb = document.getElementById('plex-feedback');
      const origName = document.getElementById('set-plex-orig-name').value.trim();
      const name = document.getElementById('set-plex-name').value.trim() || 'Plex';
      const url = document.getElementById('set-plex-url').value.trim();
      const token = document.getElementById('set-plex-token').value.trim();
      const instances = Array.from(document.querySelectorAll('.plex-inst-cb:checked')).map(cb => cb.value);
      const resp = await fetch('/api/plex/servers', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ name, url, token, instances, original_name: origName }),
      });
      const data = await resp.json();
      if (data.ok) {
        fb.innerHTML = `<div class="notice ok">Saved Plex server <strong>${esc(name)}</strong>. Click <strong>Run Plex Sync Check Now</strong> to verify your library.</div>`;
        resetPlexForm();
        await refreshStatus();
      } else {
        fb.innerHTML = `<div class="notice err">Error: ${esc(data.error || 'Save failed')}</div>`;
      }
    }

    async function deletePlexServer(name) {
      if (!confirm(`Remove Plex server "${name}"?`)) return;
      const resp = await fetch('/api/plex/servers/delete', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ name }),
      });
      const data = await resp.json();
      const fb = document.getElementById('plex-feedback');
      if (fb) fb.innerHTML = data.ok ? `<div class="notice ok">Removed Plex server <strong>${esc(name)}</strong>.</div>` : `<div class="notice err">${esc(data.error || 'Delete failed')}</div>`;
      await refreshStatus();
    }

    async function runPlexSyncCheck() {
      const fb = document.getElementById('plex-feedback');
      fb.innerHTML = '<div class="notice">Cross-checking Plex libraries against your scan results...</div>';
      const resp = await fetch('/api/plex/sync-check', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}' });
      const data = await resp.json();
      if (data.ok) {
        fb.innerHTML = `<div class="notice ok">Plex check complete (<strong>${esc(data.server_name)}</strong>): <strong>${data.matched}</strong> verified in Plex, <strong>${data.missing}</strong> not found in Plex.</div>`;
        await refreshStatus();
      } else {
        fb.innerHTML = `<div class="notice err">${esc(data.error || 'Sync check failed')}</div>`;
      }
    }

    async function refreshPlexLibraries(arrType, btn, instanceName, serverName) {
      if (btn) { btn.disabled = true; btn.textContent = 'Scanning...'; }
      try {
        const resp = await fetch('/api/plex/refresh', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ arr_type: arrType || '', instance: instanceName || '', server_name: serverName || '' }),
        });
        const data = await resp.json();
        if (btn) btn.textContent = data.ok ? 'Plex Scan Started ✓' : 'Failed';
        const fb = document.getElementById('plex-feedback');
        if (fb && !btn) {
          fb.innerHTML = data.ok
            ? `<div class="notice ok">Triggered Plex library scan on: <strong>${esc((data.sections || []).join(', ') || 'all libraries')}</strong>. Re-run Plex Sync Check once Plex finishes.</div>`
            : `<div class="notice err">${esc(data.error || 'Plex scan failed')}</div>`;
        }
      } catch (e) {
        if (btn) { btn.disabled = false; btn.textContent = 'Scan Plex'; }
      }
    }

    async function saveSettings() {
      const fb = document.getElementById('settings-feedback');
      const mode = document.getElementById('set-sched-mode').value;
      const resp = await fetch('/api/settings', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          schedule_mode: mode,
          scan_interval_minutes: parseInt(document.getElementById('set-interval').value || '60', 10),
          schedule_time: document.getElementById('set-sched-time').value || '03:00',
          schedule_days: Array.from(schedSelectedDays).sort(),
          schedule_day_of_month: parseInt(document.getElementById('set-sched-dom').value || '1', 10),
          schedule_date: document.getElementById('set-sched-date').value || '',
          watch_new_content: document.getElementById('set-watch').checked,
          watch_interval_seconds: parseInt(document.getElementById('set-watch-secs').value || '60', 10),
          skip_startup_scan_if_cached: document.getElementById('set-skip-startup').checked,
          log_level: document.getElementById('set-loglevel').value,
          dry_run: document.getElementById('set-dryrun').checked,
        })
      });
      const data = await resp.json();
      fb.innerHTML = data.ok
        ? `<div class="notice ok">Schedule &amp; settings saved${data.persisted ? ' to <code>/config/config.yml</code>' : ''}.</div>`
        : `<div class="notice err">Error: ${esc(data.error)}</div>`;
      await refreshStatus();
    }

    async function addIgnoredPath() {
      const inp = document.getElementById('add-ignore-input');
      const val = inp.value.trim();
      if (!val) return;
      const cur = (latestStatus && latestStatus.ignored_paths) || [];
      const next = cur.includes(val) ? cur : [...cur, val];
      await fetch('/api/settings', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ignored_paths: next})
      });
      inp.value = '';
      await refreshStatus();
    }

    async function restoreIgnoredPath(path) {
      const cur = (latestStatus && latestStatus.ignored_paths) || [];
      const next = cur.filter(p => p !== path);
      await fetch('/api/settings', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ignored_paths: next})
      });
      await refreshStatus();
    }

    async function runManualScan(dryRun) {
      const out = document.getElementById('man-result');
      out.innerHTML = '<div class="notice">Scanning path...</div>';
      const resp = await fetch('/api/manual-scan', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          instance: document.getElementById('man-instance').value,
          scan_path: document.getElementById('man-scan-path').value.trim(),
          arr_path: document.getElementById('man-arr-path').value.trim(),
          dry_run: dryRun,
        })
      });
      const r = await resp.json();
      if (r.error) {
        out.innerHTML = `<div class="notice err">${esc(r.error)}</div>`;
        return;
      }
      const items = r.items || [];
      out.innerHTML = `
        <div class="notice ok">${dryRun ? 'Dry Run' : 'Live Import'} complete: found <strong>${items.length}</strong> folder(s).</div>
        ${items.length ? `<table>
          <thead><tr><th>Matched Title</th><th>Path</th><th>Tags</th><th>Status</th></tr></thead>
          <tbody>${items.map(it => `<tr>
            <td><strong>${esc(it.title || it.folder_name)}</strong></td>
            <td class="mono">${esc(it.arr_path)}</td>
            <td>${renderTags(it.tags)}</td>
            <td>${statusPill(it.status)}</td>
          </tr>`).join('')}</tbody>
        </table>` : '<div class="empty">No media folders found at that path.</div>'}
      `;
    }

    let flFolderPath = '';

    async function openFlattenModal(arrPath) {
      flFolderPath = arrPath;
      document.getElementById('fl-path').textContent = arrPath;
      document.getElementById('fl-apply-btn').style.display = 'none';
      document.getElementById('fl-body').innerHTML = '<div class="notice">Inspecting nested release subfolders...</div>';
      openModal('flatten-modal');
      const resp = await fetch('/api/flatten-folder', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ folder_path: arrPath, dry_run: true })
      });
      const data = await resp.json();
      const box = document.getElementById('fl-body');
      if (!data.ok) {
        box.innerHTML = `<div class="notice err">${esc(data.error || 'Failed to inspect folder')}</div>`;
        return;
      }
      const actions = data.actions || [];
      if (!actions.length) {
        box.innerHTML = '<div class="notice ok">Already clean! No nested release subfolders with video/subtitle files found.</div>';
        return;
      }
      const rows = actions.slice(0, 60).map(a =>
        `<div class="mono" style="font-size:11px;padding:4px 0;border-bottom:1px solid var(--border);word-break:break-all;">
          <span style="color:#f58a7e;">${esc(a.from)}</span><br/>&rarr; <span style="color:#4ade80;">${esc(a.to)}</span>
        </div>`
      ).join('');
      if (data.read_only) {
        box.innerHTML = `<div class="notice">
          Found <strong>${actions.length}</strong> file(s) inside nested release subfolders. Because your media mount is Read-Only (<code>:ro</code>), copy and run this safe command on Unraid (or switch mount to <code>:rw</code> for 1-click flatten):
          <pre class="mono" style="margin:8px 0 6px;padding:8px;background:var(--bg);border-radius:6px;overflow-x:auto;max-height:180px;font-size:11px;">${esc(data.command)}</pre>
          <button class="sm" onclick="navigator.clipboard?.writeText(${esc(JSON.stringify(data.command))})">Copy Command</button>
        </div><div style="max-height:200px;overflow-y:auto;margin-top:8px;">${rows}</div>`;
      } else {
        box.innerHTML = `<div class="notice">Found <strong>${actions.length}</strong> file(s) in nested release subfolders ready to flatten (existing files are never overwritten):</div>
          <div style="max-height:280px;overflow-y:auto;margin-top:8px;">${rows}</div>`;
        document.getElementById('fl-apply-btn').style.display = 'inline-block';
      }
    }

    async function applyFlattenFolder() {
      const btn = document.getElementById('fl-apply-btn');
      btn.disabled = true; btn.textContent = 'Flattening...';
      const resp = await fetch('/api/flatten-folder', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ folder_path: flFolderPath, dry_run: false })
      });
      const data = await resp.json();
      btn.disabled = false; btn.textContent = 'Flatten Now';
      if (data.ok && data.flattened) {
        closeModal('flatten-modal');
        pollUntilDone();
      } else {
        document.getElementById('fl-body').innerHTML = `<div class="notice err">${esc(data.error || 'Could not flatten folder')}</div>`;
      }
    }

    let spFolderPath = '';
    let spState = null;

    function formatSplitName(tpl, item) {
      let out = tpl
        .replace(/\\{Title\\}/gi, item.title || '')
        .replace(/\\{Year\\}/gi, item.year || '')
        .replace(/\\{Quality\\}/gi, item.quality || '');
      // Clean empty brackets/parens when Year or Quality is missing
      out = out.replace(/\\(\\s*\\)/g, '').replace(/\\[\\s*\\]/g, '').replace(/\\s{2,}/g, ' ').trim();
      return out.replace(/[\\\\/:*?"<>|]+/g, ' ').replace(/\\s{2,}/g, ' ').trim() || item.subfolder;
    }

    function applyBulkSplitFormat() {
      if (!spState) return;
      const tpl = (document.getElementById('sp-tpl-input')?.value || '{Title} ({Year})').trim();
      const renameFiles = !!document.getElementById('sp-rename-files')?.checked;
      for (const act of spState.actions) {
        const sub = formatSplitName(tpl, act);
        act.subfolder = sub;
        act.filename = renameFiles ? (sub + (act.suffix || '')) : act.orig_filename;
      }
      renderSplitModalBody();
    }

    function onSplitPresetChange(val) {
      const inp = document.getElementById('sp-tpl-input');
      if (inp && val) {
        inp.value = val;
        applyBulkSplitFormat();
      }
    }

    function updateSplitItemField(idx, field, value) {
      if (!spState || !spState.actions[idx]) return;
      spState.actions[idx][field] = value;
      refreshSplitScriptBox();
    }

    function buildSplitCommand() {
      if (!spState) return '';
      const root = (spState.root || spFolderPath).replace(/\\/+$/, '');
      const subs = [];
      const seen = new Set();
      for (const a of spState.actions) {
        const s = (a.subfolder || '').trim();
        if (s && !seen.has(s)) { seen.add(s); subs.push(s); }
      }
      const lines = subs.map(s => `mkdir -p "${root}/${s}"`);
      for (const a of spState.actions) {
        const s = (a.subfolder || '').trim();
        const f = (a.filename || a.orig_filename || '').trim();
        if (s && f) lines.push(`mv -n "${a.from}" "${root}/${s}/${f}"`);
      }
      return lines.join('\\n');
    }

    function refreshSplitScriptBox() {
      const pre = document.getElementById('sp-script-pre');
      if (pre) pre.textContent = buildSplitCommand();
    }

    function copySplitScript() {
      const cmd = buildSplitCommand();
      navigator.clipboard?.writeText(cmd);
    }

    function renderSplitModalBody() {
      const box = document.getElementById('sp-body');
      if (!spState || !spState.actions.length) {
        box.innerHTML = '<div class="notice ok">No loose movie files to split in this folder.</div>';
        return;
      }
      const curTpl = document.getElementById('sp-tpl-input')?.value || '{Title} ({Year})';
      const curRen = document.getElementById('sp-rename-files')?.checked || false;
      const cmd = buildSplitCommand();
      const rowsHtml = spState.actions.map((a, idx) => `
        <tr>
          <td class="mono" style="font-size:11px;word-break:break-all;color:var(--muted);">${esc(a.orig_filename || '')}</td>
          <td><input type="text" value="${esc(a.subfolder || '')}" style="width:100%;padding:5px 7px;font-size:12px;" oninput="updateSplitItemField(${idx}, 'subfolder', this.value)" /></td>
          <td><input type="text" value="${esc(a.filename || '')}" style="width:100%;padding:5px 7px;font-size:12px;" oninput="updateSplitItemField(${idx}, 'filename', this.value)" /></td>
        </tr>`).join('');

      const controlsHtml = `
        <div style="display:flex;gap:8px;align-items:end;flex-wrap:wrap;margin-bottom:10px;padding:10px;background:var(--bg);border:1px solid var(--border);border-radius:8px;">
          <div class="field" style="min-width:170px;">
            <label>Bulk Format Preset</label>
            <select onchange="onSplitPresetChange(this.value)">
              <option value="{Title} ({Year})" ${curTpl === '{Title} ({Year})' ? 'selected' : ''}>{Title} ({Year})</option>
              <option value="{Title} [{Year}]" ${curTpl === '{Title} [{Year}]' ? 'selected' : ''}>{Title} [{Year}]</option>
              <option value="{Title} ({Year}) [{Quality}]" ${curTpl === '{Title} ({Year}) [{Quality}]' ? 'selected' : ''}>{Title} ({Year}) [{Quality}]</option>
              <option value="{Title} {Year}" ${curTpl === '{Title} {Year}' ? 'selected' : ''}>{Title} {Year}</option>
              <option value="{Title}" ${curTpl === '{Title}' ? 'selected' : ''}>{Title}</option>
            </select>
          </div>
          <div class="field" style="flex:1;min-width:180px;">
            <label>Custom Template ({Title}, {Year}, {Quality})</label>
            <input id="sp-tpl-input" type="text" value="${esc(curTpl)}" oninput="applyBulkSplitFormat()" />
          </div>
          <label class="check-row" style="padding-bottom:6px;">
            <input type="checkbox" id="sp-rename-files" ${curRen ? 'checked' : ''} onchange="applyBulkSplitFormat()" />
            Also rename filenames to match
          </label>
        </div>`;

      const scriptHtml = spState.read_only
        ? `<div class="notice">
            Ready to split <strong>${spState.actions.length}</strong> file(s). Edit any folder or filename below—the script updates live. Copy and run on Unraid (or mount <code>:rw</code> for 1-click split):
            <pre id="sp-script-pre" class="mono" style="margin:8px 0 6px;padding:8px;background:var(--bg);border-radius:6px;overflow-x:auto;max-height:150px;font-size:11px;">${esc(cmd)}</pre>
            <button class="sm" onclick="copySplitScript()">Copy Script</button>
          </div>`
        : `<div class="notice">Ready to split <strong>${spState.actions.length}</strong> file(s) into per-movie subfolders. Edit the bulk format or any individual folder/filename below before splitting:</div>`;

      box.innerHTML = controlsHtml + scriptHtml + `
        <div style="max-height:260px;overflow-y:auto;border:1px solid var(--border);border-radius:8px;">
          <table>
            <thead><tr><th style="width:28%;">Original File</th><th style="width:34%;">Movie Subfolder</th><th style="width:38%;">Target Filename</th></tr></thead>
            <tbody>${rowsHtml}</tbody>
          </table>
        </div>`;

      document.getElementById('sp-apply-btn').style.display = spState.read_only ? 'none' : 'inline-block';
    }

    async function openSplitModal(arrPath) {
      spFolderPath = arrPath;
      spState = null;
      document.getElementById('sp-path').textContent = arrPath;
      document.getElementById('sp-apply-btn').style.display = 'none';
      document.getElementById('sp-body').innerHTML = '<div class="notice">Inspecting loose movie files...</div>';
      openModal('split-modal');
      const resp = await fetch('/api/split-folder', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ folder_path: arrPath, dry_run: true })
      });
      const data = await resp.json();
      if (!data.ok) {
        document.getElementById('sp-body').innerHTML = `<div class="notice err">${esc(data.error || 'Failed to inspect folder')}</div>`;
        return;
      }
      spState = {
        root: data.root || arrPath,
        read_only: !!data.read_only,
        actions: (data.actions || []).map(a => ({...a})),
      };
      renderSplitModalBody();
    }

    async function applySplitFolder() {
      if (!spState) return;
      const btn = document.getElementById('sp-apply-btn');
      btn.disabled = true; btn.textContent = 'Splitting...';
      const custom_actions = spState.actions.map(a => ({
        from: a.from,
        subfolder: (a.subfolder || '').trim(),
        filename: (a.filename || a.orig_filename || '').trim(),
      }));
      const resp = await fetch('/api/split-folder', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ folder_path: spFolderPath, dry_run: false, custom_actions })
      });
      const data = await resp.json();
      btn.disabled = false; btn.textContent = 'Split into Subfolders';
      if (data.ok && data.split) {
        closeModal('split-modal');
        pollUntilDone();
      } else {
        document.getElementById('sp-body').innerHTML = `<div class="notice err">${esc(data.error || 'Could not split folder')}</div>`;
      }
    }

    let rnContext = null;

    async function openRenameModal(instanceName, arrPath) {
      rnContext = { instanceName, arrPath, fileIds: [] };
      document.getElementById('rn-title').textContent = `Native Rename Preview (${instanceName})`;
      document.getElementById('rn-apply-btn').style.display = 'none';
      document.getElementById('rn-body').innerHTML = '<div class="notice">Loading rename preview from Arr...</div>';
      openModal('rename-modal');
      const resp = await fetch('/api/rename-preview', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ instance: instanceName, arr_path: arrPath })
      });
      const data = await resp.json();
      const box = document.getElementById('rn-body');
      if (!data.ok) {
        box.innerHTML = `<div class="notice err">${esc(data.error || 'Rename preview failed')}</div>`;
        return;
      }
      const changes = data.changes || [];
      if (!changes.length) {
        box.innerHTML = `<div class="notice ok">All files for <strong>${esc(data.title)}</strong> already match your ${esc(instanceName)} naming format.</div>`;
        return;
      }
      rnContext.fileIds = changes.map(c => c.file_id);
      box.innerHTML = `<div class="notice"><strong>${changes.length}</strong> file(s) will be renamed by ${esc(instanceName)} for <strong>${esc(data.title)}</strong>:</div>` +
        changes.map(c => `<div class="mono" style="font-size:11px;padding:6px 0;border-bottom:1px solid var(--border);word-break:break-all;">
          <span style="color:#f58a7e;">${esc(c.existing_path)}</span><br/>&rarr; <span style="color:#4ade80;">${esc(c.new_path)}</span>
        </div>`).join('');
      document.getElementById('rn-apply-btn').style.display = 'inline-block';
    }

    async function applyArrRename() {
      if (!rnContext || !rnContext.fileIds.length) return;
      const btn = document.getElementById('rn-apply-btn');
      btn.disabled = true; btn.textContent = 'Running...';
      const resp = await fetch('/api/rename-apply', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ instance: rnContext.instanceName, arr_path: rnContext.arrPath, file_ids: rnContext.fileIds })
      });
      const data = await resp.json();
      btn.disabled = false; btn.textContent = 'Run Rename';
      if (data.ok) {
        document.getElementById('rn-body').innerHTML = `<div class="notice ok">Triggered native rename for <strong>${data.count}</strong> file(s) in ${esc(rnContext.instanceName)}.</div>`;
        btn.style.display = 'none';
      } else {
        document.getElementById('rn-body').innerHTML = `<div class="notice err">${esc(data.error || 'Rename failed')}</div>`;
      }
    }

    let emContext = null;

    async function openEpisodeMapper(instanceName, arrPath) {
      emContext = { instanceName, arrPath, seriesId: 0, files: [] };
      document.getElementById('em-title').textContent = `Manual Episode Mapper (${instanceName})`;
      document.getElementById('em-apply-btn').style.display = 'none';
      document.getElementById('em-body').innerHTML = '<div class="notice">Loading files &amp; episode list from Sonarr...</div>';
      openModal('episode-mapper-modal');
      const resp = await fetch('/api/manual-import-preview', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ instance: instanceName, arr_path: arrPath })
      });
      const data = await resp.json();
      const box = document.getElementById('em-body');
      if (!data.ok) {
        box.innerHTML = `<div class="notice err">${esc(data.error || 'Failed to load files from Sonarr')}</div>`;
        return;
      }
      emContext.seriesId = data.series_id;
      emContext.files = data.files || [];
      document.getElementById('em-title').textContent = `Manual Episode Mapper — ${data.title}`;
      const eps = data.episodes || [];
      if (!emContext.files.length) {
        box.innerHTML = '<div class="empty">Sonarr did not return any video files in this folder.</div>';
        return;
      }
      const epOptions = eps.map(e => {
        const code = `S${String(e.season).padStart(2,'0')}E${String(e.episode).padStart(2,'0')}`;
        return `<option value="${e.id}">${code} — ${esc(e.title)}${e.has_file ? ' ✓' : ''}</option>`;
      }).join('');
      box.innerHTML = emContext.files.map((f, i) => {
        const pre = (f.episode_ids && f.episode_ids[0]) ? String(f.episode_ids[0]) : '';
        return `<div style="display:flex;gap:10px;align-items:center;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border);flex-wrap:wrap;">
          <div style="flex:1;min-width:220px;">
            <div class="mono" style="font-size:11px;word-break:break-all;">${esc(f.relative_path || f.path)}</div>
            ${(f.rejections || []).length ? `<div style="font-size:11px;color:#f5b942;margin-top:2px;">${esc(f.rejections.join('; '))}</div>` : ''}
          </div>
          <select id="em-sel-${i}" style="max-width:300px;font-size:12px;">
            <option value="">(Skip this file)</option>
            ${epOptions.replace(`value="${pre}"`, `value="${pre}" selected`)}
          </select>
        </div>`;
      }).join('');
      document.getElementById('em-apply-btn').style.display = 'inline-block';
    }

    async function applyEpisodeMappings() {
      if (!emContext) return;
      const mappings = [];
      emContext.files.forEach((f, i) => {
        const val = document.getElementById(`em-sel-${i}`)?.value;
        if (val) {
          mappings.push({
            path: f.path,
            episode_ids: [Number(val)],
            quality: f.quality,
            languages: f.languages,
            release_group: f.release_group,
          });
        }
      });
      if (!mappings.length) return alert('Pick at least one episode to map.');
      const btn = document.getElementById('em-apply-btn');
      btn.disabled = true; btn.textContent = 'Applying...';
      const resp = await fetch('/api/manual-import-apply', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          instance: emContext.instanceName,
          series_id: emContext.seriesId,
          mappings,
        })
      });
      const data = await resp.json();
      btn.disabled = false; btn.textContent = 'Apply Mappings in Sonarr';
      if (data.ok) {
        document.getElementById('em-body').innerHTML = `<div class="notice ok">Sent <strong>${data.mapped}</strong> episode mapping(s) to Sonarr!</div>`;
        btn.style.display = 'none';
      } else {
        alert('Mapping failed: ' + (data.error || 'Unknown error'));
      }
    }

    let mvSourcePath = '';

    function openMoveModal(arrPath) {
      mvSourcePath = arrPath;
      document.getElementById('mv-src-display').textContent = arrPath;
      document.getElementById('mv-dest').value = '';
      document.getElementById('mv-feedback').innerHTML = '';
      openModal('move-item-modal');
      setTimeout(() => document.getElementById('mv-dest').focus(), 60);
    }

    async function submitMoveItem() {
      const dest = document.getElementById('mv-dest').value.trim();
      const fb = document.getElementById('mv-feedback');
      if (!dest) { fb.innerHTML = '<div class="notice err">Pick or enter a destination parent folder.</div>'; return; }
      fb.innerHTML = '<div class="notice">Moving folder...</div>';
      const resp = await fetch('/api/move-item', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ source_path: mvSourcePath, dest_parent: dest })
      });
      const data = await resp.json();
      if (!data.ok) {
        fb.innerHTML = `<div class="notice err">${esc(data.error || 'Move failed')}</div>`;
        return;
      }
      if (data.moved) {
        closeModal('move-item-modal');
        pollUntilDone();
      } else if (data.read_only) {
        fb.innerHTML = `<div class="notice">
          <strong>Media volume is mounted Read-Only (<code>:ro</code>)</strong> for safety. Run this command on Unraid (or change <code>:ro</code> to <code>:rw</code> on your container mounts to enable 1-click moves):
          <pre class="mono" style="margin:8px 0 6px;padding:8px;background:var(--bg);border-radius:6px;overflow-x:auto;font-size:11px;">${esc(data.command)}</pre>
          <button class="sm" onclick="navigator.clipboard?.writeText(${esc(JSON.stringify(data.command))})">Copy Command</button>
        </div>`;
      }
    }

    let smContext = null;

    function openSearchMatchModal(instanceName, arrType, folderName, arrPath, rootFolder, tags) {
      smContext = { instanceName, arrType, folderName, arrPath, rootFolder, tags: tags || [] };
      document.getElementById('sm-title').textContent = `Search ${arrType === 'radarr' ? 'Radarr (TMDB)' : 'Sonarr (TVDB)'} — ${folderName}`;
      document.getElementById('sm-path').textContent = arrPath;
      document.getElementById('sm-query').value = folderName;
      document.getElementById('sm-results').innerHTML = '';
      openModal('search-match-modal');
      runManualLookup();
      setTimeout(() => document.getElementById('sm-query').focus(), 60);
    }

    async function runManualLookup() {
      if (!smContext) return;
      const term = document.getElementById('sm-query').value.trim();
      const box = document.getElementById('sm-results');
      if (!term) { box.innerHTML = '<div class="empty">Type a title, year, or ID to search.</div>'; return; }
      box.innerHTML = '<div class="notice">Searching via your ' + esc(smContext.instanceName) + ' instance...</div>';
      try {
        const resp = await fetch('/api/lookup', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ instance: smContext.instanceName, term })
        });
        const data = await resp.json();
        if (!data.ok) {
          box.innerHTML = `<div class="notice err">${esc(data.error || 'Search failed')}</div>`;
          return;
        }
        const results = data.results || [];
        if (!results.length) {
          box.innerHTML = '<div class="empty">No results found. Try a shorter title, alternate/romaji name, or an ID like <code>tmdb:12345</code> / <code>tvdb:12345</code> / <code>imdb:tt1234567</code>.</div>';
          return;
        }
        const idLabel = data.arr_type === 'radarr' ? 'TMDB' : 'TVDB';
        box.innerHTML = results.map(r => {
          const link = data.arr_type === 'radarr'
            ? `https://www.themoviedb.org/movie/${encodeURIComponent(r.id)}`
            : `https://thetvdb.com/dereferrer/series/${encodeURIComponent(r.id)}`;
          return `<div style="display:flex;gap:12px;align-items:flex-start;justify-content:space-between;padding:10px 12px;border:1px solid var(--border);border-radius:8px;background:var(--panel-2);">
            <div style="display:flex;gap:10px;min-width:0;flex:1;">
              ${r.poster ? `<img src="${esc(r.poster)}" alt="" style="width:44px;height:66px;object-fit:cover;border-radius:4px;flex-shrink:0;background:var(--bg);" onerror="this.style.display='none'" />` : ''}
              <div style="min-width:0;">
                <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                  <strong>${esc(r.title)}</strong>
                  ${r.year ? `<span style="color:var(--muted);">(${esc(r.year)})</span>` : ''}
                  <a href="${link}" target="_blank" rel="noopener" style="font-size:11px;color:var(--accent);text-decoration:none;">${idLabel}:${esc(r.id)} &#8599;</a>
                  ${r.network ? `<span class="chip">${esc(r.network)}</span>` : ''}
                </div>
                ${r.overview ? `<div style="font-size:12px;color:var(--muted);margin-top:4px;line-height:1.4;">${esc(r.overview)}</div>` : ''}
              </div>
            </div>
            <button class="sm primary" style="flex-shrink:0;" onclick="selectSearchMatch('${esc(r.id)}', this)">Select &amp; Import</button>
          </div>`;
        }).join('');
      } catch (e) {
        box.innerHTML = `<div class="notice err">Search error: ${esc(e.message)}</div>`;
      }
    }

    async function selectSearchMatch(extId, btn) {
      if (!smContext) return;
      if (btn) { btn.disabled = true; btn.textContent = 'Importing...'; }
      const resp = await fetch('/api/fix-match', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          instance: smContext.instanceName,
          arr_path: smContext.arrPath,
          root_folder: smContext.rootFolder,
          external_id: String(extId),
          tags: smContext.tags || [],
        })
      });
      const data = await resp.json();
      if (data.ok) {
        closeModal('search-match-modal');
        await refreshStatus();
      } else if (data.duplicate) {
        if (btn) { btn.disabled = false; btn.textContent = 'Select & Import'; }
        closeModal('search-match-modal');
        openDuplicateModal(smContext.instanceName, data);
      } else {
        if (btn) { btn.disabled = false; btn.textContent = 'Select & Import'; }
        alert('Import failed: ' + (data.error || 'Unknown error'));
      }
    }

    async function submitFixMatch(instanceName, arrPath, rootFolder, inputId, tags) {
      const extId = document.getElementById(inputId).value.trim();
      if (!extId) return alert('Enter a TMDB, TVDB, or IMDb ID first.');
      const resp = await fetch('/api/fix-match', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          instance: instanceName,
          arr_path: arrPath,
          root_folder: rootFolder,
          external_id: extId,
          tags: tags || [],
        })
      });
      const data = await resp.json();
      if (data.ok) {
        await refreshStatus();
      } else if (data.duplicate) {
        openDuplicateModal(instanceName, data);
      } else {
        alert('Fix failed: ' + (data.error || 'Unknown error'));
      }
    }

    let dupState = null;

    function openDuplicateModal(instanceName, data) {
      dupState = { instanceName, ...data };
      document.getElementById('dup-title').textContent = `Already in ${instanceName.toUpperCase()}: ${data.existing_title || ''}${data.existing_year ? ' (' + data.existing_year + ')' : ''}`;
      document.getElementById('dup-body').innerHTML = `
        <div class="notice">
          <strong>${esc(data.existing_title || '')}</strong> is already tracked in <strong>${esc(instanceName.toUpperCase())}</strong> at:<br/>
          <code class="mono">${esc(data.existing_path || '')}</code><br/><br/>
          This duplicate/edition folder is:<br/>
          <code class="mono">${esc(data.arr_path || '')}</code>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin:12px 0;">
          <button type="button" class="primary" onclick="dupIgnoreFolder()">Ignore This Folder (Keep for Plex)</button>
          <button type="button" onclick="dupPreviewMerge()">Merge Files into Existing Folder</button>
          <button type="button" onclick="dupSwitchArrPath()">Point ${esc(instanceName.toUpperCase())} to This Folder</button>
        </div>
        <div id="dup-action-box"></div>`;
      openModal('duplicate-modal');
    }

    async function dupIgnoreFolder() {
      if (!dupState) return;
      await ignoreSingleItem(dupState.instanceName, dupState.arr_path);
      closeModal('duplicate-modal');
    }

    async function dupPreviewMerge() {
      if (!dupState) return;
      const box = document.getElementById('dup-action-box');
      box.innerHTML = '<div class="notice">Checking files to merge...</div>';
      const resp = await fetch('/api/resolve-duplicate', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          instance: dupState.instanceName,
          action: 'merge',
          source_arr_path: dupState.arr_path,
          existing_path: dupState.existing_path,
          dry_run: true,
        }),
      });
      const data = await resp.json();
      if (!resp.ok || !data.ok) {
        box.innerHTML = `<div class="notice err">${esc(data.error || 'Merge preview failed')}</div>`;
        return;
      }
      if (data.read_only) {
        box.innerHTML = `<div class="notice">
          Media mount is read-only (<code>:ro</code>). Copy &amp; run this command on Unraid to move ${data.count} file(s) into the existing folder:
          <pre id="dup-cmd-pre" class="mono" style="margin:8px 0 6px;padding:8px;background:var(--bg);border-radius:6px;overflow-x:auto;font-size:11px;">${esc(data.command || '')}</pre>
          <button type="button" class="sm" onclick="navigator.clipboard?.writeText(document.getElementById('dup-cmd-pre').textContent)">Copy Command</button>
        </div>`;
      } else {
        box.innerHTML = `<div class="notice">
          Ready to move <strong>${data.count}</strong> file(s) into <code>${esc(data.target)}</code>:
          <div style="margin-top:8px;"><button type="button" class="sm primary" onclick="dupRunMerge()">Merge ${data.count} File(s) Now</button></div>
        </div>`;
      }
    }

    async function dupRunMerge() {
      if (!dupState) return;
      const box = document.getElementById('dup-action-box');
      const resp = await fetch('/api/resolve-duplicate', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          instance: dupState.instanceName,
          action: 'merge',
          source_arr_path: dupState.arr_path,
          existing_path: dupState.existing_path,
          dry_run: false,
        }),
      });
      const data = await resp.json();
      if (data.ok && data.merged) {
        closeModal('duplicate-modal');
        await refreshStatus();
      } else {
        box.innerHTML = `<div class="notice err">${esc(data.error || 'Merge failed')}</div>`;
      }
    }

    async function dupSwitchArrPath() {
      if (!dupState) return;
      if (!confirm(`Update ${dupState.instanceName.toUpperCase()} to track '${dupState.arr_path}' instead of '${dupState.existing_path}' (no files moved)?`)) return;
      const box = document.getElementById('dup-action-box');
      const resp = await fetch('/api/resolve-duplicate', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          instance: dupState.instanceName,
          action: 'switch_path',
          source_arr_path: dupState.arr_path,
          existing_path: dupState.existing_path,
          existing_id: dupState.existing_id,
          root_folder: dupState.root_folder || '',
          dry_run: false,
        }),
      });
      const data = await resp.json();
      if (data.ok && data.switched) {
        closeModal('duplicate-modal');
        await refreshStatus();
      } else {
        box.innerHTML = `<div class="notice err">${esc(data.error || 'Switch failed')}</div>`;
      }
    }

    function openImportModal() {
      const results = (latestStatus && latestStatus.last_results) || [];
      let total = 0;
      const lines = [];
      const allTags = new Set();
      for (const r of results) {
        const sel = selectedMap[r.instance] || new Set();
        if (!sel.size) continue;
        total += sel.size;
        for (const it of (r.items || [])) {
          if (sel.has(it.arr_path)) (it.tags || []).forEach(t => allTags.add(t));
        }
        lines.push(`<li><strong>${esc(r.instance)}</strong> (${r.arr_type}): <strong>${sel.size}</strong> item(s)</li>`);
      }
      document.getElementById('import-modal-body').innerHTML = `
        <p style="margin-top:0;">Ready to import <strong>${total} selected item(s)</strong> into your Arr instances:</p>
        <ul style="margin:8px 0 12px 18px;padding:0;">${lines.join('')}</ul>
        <div class="notice ok" style="margin-bottom:10px;">
          <strong>Zero extra root folders</strong> will be created. Files stay at their exact nested paths on disk.
        </div>
        ${allTags.size ? `<div style="font-size:12px;color:var(--muted);">Tags to apply: ${renderTags([...allTags])}</div>` : ''}
      `;
      openModal('import-modal');
    }

    async function confirmLiveImport() {
      closeModal('import-modal');
      const selectedPaths = {};
      for (const [inst, set] of Object.entries(selectedMap)) {
        selectedPaths[inst] = [...set];
      }
      await fetch('/scan?dry_run=false', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({dry_run: false, selected_paths: selectedPaths})
      });
      startPolling();
    }

    function buildLiveVerificationSummary() {
      const configs = (latestStatus && latestStatus.instance_configs) || [];
      const lines = [];
      const warnings = [];
      for (const inst of configs) {
        for (const p of (inst.paths || [])) {
          const ap = p.arr_path || p.scan_path;
          const rf = p.root_folder || '(auto)';
          lines.push(`• [${inst.type.toUpperCase()}] ${p.library || p.scan_path}: ${p.scan_path} → Arr: ${ap} (Root: ${rf})`);
          const w = getLibraryPathWarning(ap, p.root_folder || '');
          if (w && w.level === 'err') {
            warnings.push(`⚠ ${p.library || p.scan_path}: ${w.msg}`);
          }
        }
      }
      return { lines, warnings };
    }

    async function toggleDryRunMode(isDry) {
      const chk = document.getElementById('hdr-dry-toggle');
      if (!isDry) {
        const { lines, warnings } = buildLiveVerificationSummary();
        const warnText = warnings.length ? `\\n\\nPATH WARNINGS:\\n${warnings.join('\\n')}\\n` : '';
        const msg = `Switch to LIVE AUTO-IMPORT mode?\\n\\nHigh-confidence matches (Exact ID & Title + Year) will be imported into Radarr/Sonarr automatically on scans. Title-only & ambiguous items still require manual review.\\n\\nConfigured libraries (${lines.length}):\\n${lines.join('\\n')}${warnText}\\nConfirm these paths & root folders are correct?`;
        if (!confirm(msg)) {
          if (chk) chk.checked = true;
          return;
        }
      }
      const resp = await fetch('/api/settings', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ dry_run: !!isDry })
      });
      const data = await resp.json();
      if (!data.ok) {
        alert(data.error || 'Could not update Dry Run setting');
        if (chk) chk.checked = !isDry;
        return;
      }
      await refreshStatus();
    }

    async function triggerScan(libraryName) {
      const isDry = latestStatus ? !!latestStatus.dry_run : true;
      const scope = libraryName ? `library "${libraryName}"` : 'all libraries';
      if (!isDry) {
        const { warnings } = buildLiveVerificationSummary();
        const warnMsg = warnings.length ? `\\n\\nWarnings found:\\n${warnings.join('\\n')}\\n` : '';
        if (!confirm(`Run LIVE scan on ${scope} & auto-import high-confidence matches into Radarr/Sonarr?${warnMsg}`)) {
          return;
        }
      }
      const url = libraryName ? ('/scan?library=' + encodeURIComponent(libraryName)) : '/scan';
      await fetch(url, {method: 'POST'});
      startPolling();
    }

    async function cancelActiveScan() {
      const btn = document.getElementById('btn-cancel-scan');
      if (btn) { btn.disabled = true; btn.textContent = 'Cancelling...'; }
      await fetch('/api/cancel-scan', {method: 'POST'});
    }

    async function openFolderBrowser(targetInputId) {
      browseTargetInput = targetInputId;
      const cur = (document.getElementById(targetInputId).value || '/').split(',')[0].trim() || '/';
      openModal('browse-modal');
      await loadBrowsePath(cur);
    }

    async function loadBrowsePath(path) {
      const listEl = document.getElementById('browse-list');
      listEl.innerHTML = '<div class="empty">Loading folders...</div>';
      let resp = await fetch('/api/browse?path=' + encodeURIComponent(path));
      if (!resp.ok && path !== '/') {
        resp = await fetch('/api/browse?path=/');
      }
      const data = await resp.json();
      if (data.error) {
        listEl.innerHTML = `<div class="notice err">${esc(data.error)}</div>`;
        return;
      }
      browseCurrentPath = data.path;
      browseParentPath = data.parent;
      document.getElementById('browse-current').textContent = data.path;
      document.getElementById('browse-up').disabled = !data.parent;
      const dirs = data.directories || [];
      if (!dirs.length) {
        listEl.innerHTML = '<div class="empty">No subdirectories here. Click "Use Current Folder" to select this path.</div>';
        return;
      }
      listEl.innerHTML = dirs.map(d => `
        <div class="dir-item" onclick="loadBrowsePath('${esc(d.path)}')">
          <div><strong>&#128193; ${esc(d.name)}</strong> <span class="mono" style="margin-left:6px;color:var(--muted);">${esc(d.path)}</span></div>
          <div>${d.has_tag_file ? '<span class="pill accent">tag file</span>' : ''}</div>
        </div>
      `).join('');
    }

    function browseUp() { if (browseParentPath) loadBrowsePath(browseParentPath); }

    function selectCurrentBrowsePath() {
      if (browseTargetInput) {
        const el = document.getElementById(browseTargetInput);
        el.value = browseCurrentPath;
      }
      closeModal('browse-modal');
    }

    // ---- First-Time Setup Wizard ----
    let wizCurrentStep = 1;
    let wizApps = [];
    let wizLibraries = [];
    let wizDetectedProfiles = [];
    let wizDetectedRoots = [];

    function openSetupWizard() {
      wizCurrentStep = 1;
      wizApps = [];
      wizLibraries = [];
      wizDetectedProfiles = [];
      wizDetectedRoots = [];
      document.getElementById('wiz-conn-feedback').innerHTML = '';
      document.getElementById('wiz-lib-feedback').innerHTML = '';
      document.getElementById('wiz-finish-feedback').innerHTML = '';
      document.getElementById('wiz-url').value = '';
      document.getElementById('wiz-apikey').value = '';
      onWizTypeChange();
      renderWizStagedApps();
      renderWizStep();
      openModal('setup-wizard-modal');
    }

    function onWizTypeChange() {
      const t = document.getElementById('wiz-type').value;
      document.getElementById('wiz-name').value = t;
      document.getElementById('wiz-url').placeholder = t === 'radarr' ? 'http://YOUR-SERVER-IP:7878' : 'http://YOUR-SERVER-IP:8989';
      document.getElementById('wiz-base-path').value = t === 'radarr' ? '/movies' : '/tv';
    }

    function renderWizStagedApps() {
      const el = document.getElementById('wiz-staged-apps');
      if (!wizApps.length) { el.innerHTML = ''; return; }
      el.innerHTML = '<span style="font-size:12px;color:var(--muted);margin-right:4px;">Apps in this setup:</span>' +
        wizApps.map((a, i) => `
          <span class="chip" style="display:inline-flex;align-items:center;gap:6px;border-color:rgba(46,204,113,0.4);">
            ${a.type === 'radarr' ? '<span class="pill radarr">RADARR</span>' : '<span class="pill sonarr">SONARR</span>'}
            <strong>${esc(a.name)}</strong> (${esc(a.url)})
            <a href="#" onclick="wizRemoveStagedApp(${i});return false;" style="color:#f58a7e;text-decoration:none;font-weight:700;">&times;</a>
          </span>
        `).join('');
    }

    function wizRemoveStagedApp(idx) {
      wizApps.splice(idx, 1);
      renderWizStagedApps();
    }

    function wizStageCurrentForm() {
      const name = document.getElementById('wiz-name').value.trim();
      const type = document.getElementById('wiz-type').value;
      const url = document.getElementById('wiz-url').value.trim();
      const api_key = document.getElementById('wiz-apikey').value.trim();
      if (!url || !api_key) return false;
      const entry = {
        name: name || type,
        type,
        url,
        api_key,
        profiles: [...wizDetectedProfiles],
        roots: [...wizDetectedRoots],
      };
      wizApps = wizApps.filter(a => a.name.toLowerCase() !== entry.name.toLowerCase());
      wizApps.push(entry);
      renderWizStagedApps();
      return true;
    }

    function wizAddAnotherOnStep1() {
      const fb = document.getElementById('wiz-conn-feedback');
      if (!wizStageCurrentForm()) {
        fb.innerHTML = '<div class="notice err">Enter the App URL and API Key for the current app before adding another.</div>';
        return;
      }
      const justAdded = wizApps[wizApps.length - 1];
      const nextType = justAdded.type === 'radarr' ? 'sonarr' : 'radarr';
      document.getElementById('wiz-type').value = nextType;
      document.getElementById('wiz-name').value = wizApps.some(a => a.name.toLowerCase() === nextType) ? `${nextType}-2` : nextType;
      document.getElementById('wiz-url').value = '';
      document.getElementById('wiz-url').placeholder = nextType === 'radarr' ? 'http://YOUR-SERVER-IP:7878' : 'http://YOUR-SERVER-IP:8989';
      document.getElementById('wiz-apikey').value = '';
      wizDetectedProfiles = [];
      wizDetectedRoots = [];
      fb.innerHTML = `<div class="notice ok">Added <strong>${esc(justAdded.name)}</strong>! Now enter your next app (e.g. ${nextType === 'sonarr' ? 'Sonarr' : 'Radarr'}), or click <strong>Next</strong>.</div>`;
    }

    function wizEnsureDefaultLibraries() {
      if (wizLibraries.length) return;
      wizLibraries = wizApps.map(a => {
        const defPath = a.type === 'radarr' ? '/movies' : '/tv';
        return {
          app: a.name,
          library: a.type === 'radarr' ? 'Movies' : 'TV Shows',
          scan_path: defPath,
          root_folder: defPath,
          tags: ''
        };
      });
      renderWizLibraries();
    }

    function renderWizStep() {
      for (let i = 1; i <= 4; i++) {
        document.getElementById('wiz-step-' + i).classList.toggle('active', i === wizCurrentStep);
        const ind = document.getElementById('wiz-ind-' + i);
        ind.classList.toggle('active', i === wizCurrentStep);
        ind.classList.toggle('done', i < wizCurrentStep);
      }
      document.getElementById('wiz-btn-back').style.visibility = wizCurrentStep > 1 ? 'visible' : 'hidden';
      document.getElementById('wiz-btn-next').style.display = wizCurrentStep < 4 ? 'inline-block' : 'none';
      document.getElementById('wiz-btn-another').style.display = 'none';
      document.getElementById('wiz-btn-finish').style.display = wizCurrentStep === 4 ? 'inline-block' : 'none';
      if (wizCurrentStep === 2) wizEnsureDefaultLibraries();
      if (wizCurrentStep === 4) renderWizSummary();
    }

    function wizStep(delta) {
      if (delta > 0 && wizCurrentStep === 1) {
        wizStageCurrentForm();
        if (!wizApps.length) {
          document.getElementById('wiz-conn-feedback').innerHTML = '<div class="notice err">Please enter your Radarr or Sonarr URL and API Key first.</div>';
          return;
        }
        const allProfiles = [];
        wizApps.forEach(a => (a.profiles || []).forEach(p => { if (!allProfiles.includes(p)) allProfiles.push(p); }));
        const sel = document.getElementById('wiz-profile-select');
        sel.innerHTML = '<option value="">(Use Arr default)</option>' +
          allProfiles.map(p => `<option value="${esc(p)}">${esc(p)}</option>`).join('');
      }
      if (delta > 0 && wizCurrentStep === 2) {
        collectWizLibraries();
        if (!wizLibraries.length) {
          document.getElementById('wiz-lib-feedback').innerHTML = '<div class="notice err">Add at least one library or scan path.</div>';
          return;
        }
      }
      wizCurrentStep = Math.max(1, Math.min(4, wizCurrentStep + delta));
      renderWizStep();
    }

    async function wizTestConnection() {
      const fb = document.getElementById('wiz-conn-feedback');
      fb.innerHTML = '<div class="notice">Testing connection...</div>';
      const resp = await fetch('/api/test-connection', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          type: document.getElementById('wiz-type').value,
          name: document.getElementById('wiz-name').value.trim(),
          url: document.getElementById('wiz-url').value.trim(),
          api_key: document.getElementById('wiz-apikey').value.trim(),
        })
      });
      const data = await resp.json();
      if (data.ok) {
        const profiles = data.quality_profiles || [];
        wizDetectedProfiles = profiles.map(p => p.name);
        wizDetectedRoots = data.root_folders || [];
        const sel = document.getElementById('wiz-profile-select');
        sel.innerHTML = '<option value="">(Use Arr default)</option>' +
          profiles.map(p => `<option value="${esc(p.name)}">${esc(p.name)}</option>`).join('');
        fb.innerHTML = `<div class="notice ok">Connected to <strong>${esc(data.appName)}</strong> v${esc(data.version)}! Loaded ${profiles.length} quality profile(s). Click <strong>+ Add Another Arr</strong> to connect Sonarr/Radarr too, or click <strong>Next</strong>.</div>`;
      } else {
        fb.innerHTML = `<div class="notice err">Connection failed: ${esc(data.error)}</div>`;
      }
    }

    function renderWizLibraries() {
      const el = document.getElementById('wiz-libs-container');
      const appNames = wizApps.map(a => a.name);
      el.innerHTML = wizLibraries.map((lib, idx) => `
        <div class="wiz-lib-row">
          <select data-k="app" data-i="${idx}">
            ${appNames.map(n => `<option value="${esc(n)}" ${lib.app === n ? 'selected' : ''}>${esc(n)}</option>`).join('')}
          </select>
          <input type="text" data-k="library" data-i="${idx}" value="${esc(lib.library)}" placeholder="e.g. Anime" />
          <input type="text" list="mounted-paths-list" data-k="scan_path" data-i="${idx}" value="${esc(lib.scan_path)}" placeholder="/movies/animation/anime" />
          <input type="text" list="mounted-roots-list" data-k="root_folder" data-i="${idx}" value="${esc(lib.root_folder)}" placeholder="/movies" />
          <input type="text" data-k="tags" data-i="${idx}" value="${esc(lib.tags)}" placeholder="anime" />
          <button type="button" class="sm danger" onclick="wizRemoveLibrary(${idx})">&times;</button>
        </div>
      `).join('');
    }

    function collectWizLibraries() {
      const rows = document.querySelectorAll('#wiz-libs-container .wiz-lib-row');
      const out = [];
      rows.forEach(r => {
        const app = r.querySelector('[data-k=app]').value;
        const lib = r.querySelector('[data-k=library]').value.trim();
        const sp = r.querySelector('[data-k=scan_path]').value.trim();
        const rf = r.querySelector('[data-k=root_folder]').value.trim();
        const tags = r.querySelector('[data-k=tags]').value.trim();
        if (sp) out.push({app, library: lib || sp.split('/').pop(), scan_path: sp, root_folder: rf || sp, tags});
      });
      wizLibraries = out;
    }

    function wizAddLibraryRow(library, scan_path, root_folder, tags) {
      collectWizLibraries();
      const defApp = wizApps.length ? wizApps[0].name : 'radarr';
      const defRoot = document.getElementById('wiz-base-path').value.trim() || '/movies';
      wizLibraries.push({app: defApp, library, scan_path, root_folder: root_folder || defRoot, tags});
      renderWizLibraries();
    }

    function wizRemoveLibrary(idx) {
      collectWizLibraries();
      wizLibraries.splice(idx, 1);
      renderWizLibraries();
    }

    function wizUseSingleRoot() {
      wizLibraries = wizApps.map(a => {
        const p = a.type === 'radarr' ? '/movies' : '/tv';
        return {app: a.name, library: a.type === 'radarr' ? 'Movies' : 'TV Shows', scan_path: p, root_folder: p, tags: ''};
      });
      document.getElementById('wiz-lib-feedback').innerHTML = '<div class="notice ok">Reset to single top-level root folder per app.</div>';
      renderWizLibraries();
    }

    async function wizAutoDetectLibraries() {
      collectWizLibraries();
      const base = document.getElementById('wiz-base-path').value.trim() || '/movies';
      const fb = document.getElementById('wiz-lib-feedback');
      fb.innerHTML = '<div class="notice">Inspecting mounted folders...</div>';
      const resp = await fetch('/api/suggest-libraries?path=' + encodeURIComponent(base));
      const data = await resp.json();
      if (data.error || !(data.suggestions || []).length) {
        fb.innerHTML = `<div class="notice err">${esc(data.error || 'No category subfolders found under ' + base + '. You can use Single Root or add libraries manually.')}</div>`;
        return;
      }
      const isTv = base.toLowerCase().includes('/tv');
      const targetApp = (wizApps.find(a => a.type === (isTv ? 'sonarr' : 'radarr')) || wizApps[0] || {name: 'radarr'}).name;
      // Replace existing rows for targetApp, keep rows for other apps
      wizLibraries = wizLibraries.filter(l => l.app !== targetApp);
      data.suggestions.forEach(s => {
        wizLibraries.push({
          app: targetApp,
          library: s.library,
          scan_path: s.scan_path,
          root_folder: s.root_folder,
          tags: (s.tags || []).join(', ')
        });
      });
      fb.innerHTML = `<div class="notice ok">Detected <strong>${data.suggestions.length}</strong> library folder(s) under <code>${esc(base)}</code> for <strong>${esc(targetApp)}</strong>.</div>`;
      renderWizLibraries();
    }

    function renderWizSummary() {
      collectWizLibraries();
      const autoTag = document.getElementById('wiz-auto-tag').checked;
      const profile = document.getElementById('wiz-profile').value.trim() || 'Arr Default';
      document.getElementById('wiz-summary').innerHTML = `
        <div style="border:1px solid var(--border);border-radius:8px;padding:12px;background:var(--bg);font-size:13px;">
          <div style="margin-bottom:8px;"><strong>Apps (${wizApps.length}):</strong> ${wizApps.map(a => `<strong>${esc(a.name)}</strong> (${esc(a.type)})`).join(', ')}</div>
          <div style="margin-bottom:8px;"><strong>Quality Profile:</strong> ${esc(profile)} &bull; <strong>Auto-Tag Folders:</strong> ${autoTag ? 'Enabled' : 'Disabled'}</div>
          <div><strong>Libraries (${wizLibraries.length}):</strong></div>
          <ul style="margin:6px 0 0 18px;padding:0;">
            ${wizLibraries.map(l => `<li><strong>[${esc(l.app)}] ${esc(l.library)}</strong>: <code>${esc(l.scan_path)}</code> &rarr; root <code>${esc(l.root_folder)}</code>${l.tags ? ' (tags: ' + esc(l.tags) + ')' : ''}</li>`).join('')}
          </ul>
        </div>
      `;
    }

    let wizLastSuggestions = [];

    async function wizVerifyAllLibraries() {
      collectWizLibraries();
      const fb = document.getElementById('wiz-lib-feedback');
      if (!wizLibraries.length) {
        fb.innerHTML = '<div class="notice err">Add at least one library row first.</div>';
        return;
      }
      fb.innerHTML = '<div class="notice">Verifying all library paths against Radarr/Sonarr...</div>';
      wizLastSuggestions = [];
      const htmlLines = [];
      let allOk = true;
      const openLinks = [];
      const seenOpenUrls = new Set();
      for (let i = 0; i < wizLibraries.length; i++) {
        const lib = wizLibraries[i];
        const app = wizApps.find(a => a.name === lib.app) || wizApps[0] || {};
        try {
          const resp = await fetch('/api/verify-library', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
              instance: lib.app || app.name || '',
              type: app.type || '',
              url: app.url || '',
              api_key: app.api_key || '',
              scan_path: lib.scan_path || '',
              arr_path: lib.arr_path || '',
              root_folder: lib.root_folder || '',
            }),
          });
          const data = await resp.json();
          if (!data.all_good) {
            allOk = false;
            if (data.media_management_url && !seenOpenUrls.has(data.media_management_url)) {
              seenOpenUrls.add(data.media_management_url);
              openLinks.push(`<a href="${esc(data.media_management_url)}" target="_blank" rel="noopener" style="display:inline-flex;align-items:center;gap:4px;padding:5px 10px;border:1px solid var(--border);border-radius:6px;background:var(--panel-2);color:var(--text);text-decoration:none;font-size:12px;">Open ${esc(data.instance_label || 'Arr')} Media Management &#8599;</a>`);
            }
          }
          if (!data.all_good && data.suggested_root) {
            wizLastSuggestions.push({ idx: i, root: data.suggested_root, arr_path: data.suggested_arr_path || data.suggested_root });
          }
          const badge = data.all_good ? '<span style="color:var(--ok);">&#10003;</span>' : '<span style="color:var(--err);">&#10007;</span>';
          const detail = (data.checks || []).filter(c => c.level !== 'ok').map(c => esc(c.text)).join(' · ') || 'All checks passed';
          htmlLines.push(`<div style="margin:3px 0;font-size:12px;">${badge} <strong>${esc(lib.library || lib.scan_path)}</strong> (${esc((lib.app || '').toUpperCase())}): ${detail}</div>`);
        } catch (e) {
          allOk = false;
          htmlLines.push(`<div style="margin:3px 0;font-size:12px;color:var(--err);">&#10007; <strong>${esc(lib.library || lib.scan_path)}</strong>: ${esc(String(e))}</div>`);
        }
      }
      const fixBtn = (wizLastSuggestions.length || openLinks.length)
        ? `<div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap;align-items:center;">${wizLastSuggestions.length ? `<button type="button" class="sm primary" onclick="wizApplySuggestedPaths()">Auto-Fill ${wizLastSuggestions.length} Mismatched Root(s) &amp; Arr Path(s)</button>` : ''}${openLinks.join('')}</div>`
        : '';
      fb.innerHTML = `<div class="notice ${allOk ? 'ok' : 'err'}">
        <div style="font-weight:600;margin-bottom:4px;">${allOk ? 'All library paths verified!' : 'Some library paths need adjustment:'}</div>
        ${htmlLines.join('')}${fixBtn}
      </div>`;
    }

    function wizApplySuggestedPaths() {
      for (const s of wizLastSuggestions) {
        if (wizLibraries[s.idx]) {
          wizLibraries[s.idx].root_folder = s.root;
          wizLibraries[s.idx].arr_path = s.arr_path;
        }
      }
      renderWizLibraries();
      wizVerifyAllLibraries();
    }

    async function wizSave(addAnother) {
      collectWizLibraries();
      const fb = document.getElementById('wiz-finish-feedback');
      fb.innerHTML = '<div class="notice">Saving configuration...</div>';
      for (let i = 0; i < wizApps.length; i++) {
        const app = wizApps[i];
        const appLibs = wizLibraries.filter(l => l.app === app.name);
        const paths = appLibs.length ? appLibs.map(l => ({
          library: l.library,
          scan_path: l.scan_path,
          arr_path: l.arr_path || l.scan_path,
          root_folder: l.root_folder,
          tags: l.tags ? l.tags.split(',').map(x => x.trim()).filter(Boolean) : []
        })) : [{
          library: app.type === 'radarr' ? 'Movies' : 'TV Shows',
          scan_path: app.type === 'radarr' ? '/movies' : '/tv',
          arr_path: app.type === 'radarr' ? '/movies' : '/tv',
          root_folder: app.type === 'radarr' ? '/movies' : '/tv',
          tags: []
        }];
        const payload = {
          name: app.name,
          type: app.type,
          url: app.url,
          api_key: app.api_key,
          paths,
          quality_profile: document.getElementById('wiz-profile').value.trim() || null,
          auto_tag_from_folders: document.getElementById('wiz-auto-tag').checked,
          tag_file_name: document.getElementById('wiz-tag-file').value.trim(),
          monitored: document.getElementById('wiz-monitored').checked,
          mode: 'direct_import',
          scan_now: i === wizApps.length - 1,
        };
        const resp = await fetch('/api/instances', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify(payload),
        });
        const data = await resp.json();
        if (!data.ok) {
          fb.innerHTML = `<div class="notice err">Error saving ${esc(app.name)}: ${esc(data.error)}</div>`;
          return;
        }
      }
      closeModal('setup-wizard-modal');
      switchTab('discovered', document.querySelector('[data-tab=discovered]'));
      startPolling();
    }

    async function runSimulator() {
      const paths = document.getElementById('sim-paths').value.split('\\n');
      const base_path = document.getElementById('sim-base').value.trim() || '/movies';
      const arr_type = document.getElementById('sim-type').value;
      const resp = await fetch('/api/simulate', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({paths, base_path, arr_type})
      });
      const data = await resp.json();
      const out = document.getElementById('sim-output');
      const rows = (data.discovered || []).map(d => `<tr>
        <td><strong>${esc(d.folder_name)}</strong></td>
        <td class="mono">${esc(d.path)}</td>
        <td class="mono">${esc(data.base_path)}</td>
      </tr>`).join('');
      out.innerHTML = `
        <div class="notice ok">Found <strong>${(data.discovered || []).length}</strong> ${arr_type === 'radarr' ? 'movie' : 'TV show'} folder(s) under <code>${esc(data.base_path)}</code> with <strong>0 extra root folders</strong>.</div>
        ${rows ? `<table><thead><tr><th>Folder Name to Match</th><th>Exact Path Sent to Arr</th><th>Root Folder</th></tr></thead><tbody>${rows}</tbody></table>` : ''}
      `;
    }

    function renderScanOutcomeBanner(status) {
      const el = document.getElementById('scan-outcome-banner');
      if (!el) return;
      const results = status.last_results || [];
      if (status.scanning) {
        const byInst = Object.values(status.scan_progress_by_instance || {});
        if (byInst.length > 0) {
          const rows = byInst.map(sp => {
            const pct = sp.total > 0 ? Math.min(100, Math.round((sp.current / sp.total) * 100)) : (sp.phase === 'done' ? 100 : 0);
            const detail = sp.phase === 'done'
              ? `Done (${sp.total} items)`
              : (sp.phase === 'error'
                  ? `Error: ${esc(sp.item || '')}`
                  : (sp.phase === 'matching' && sp.total > 0
                      ? `${esc(sp.library || '')}: matching <strong>${sp.current} / ${sp.total}</strong> &mdash; <span class="mono">${esc(sp.item || '')}</span>`
                      : (sp.phase === 'walking'
                          ? `Walking <span class="mono">${esc(sp.item || '')}</span>...`
                          : 'Connecting...')));
            return `<div style="margin-top:6px;">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:12px;">
                <span><span class="pill ${sp.arr_type === 'radarr' ? 'radarr' : 'sonarr'}" style="font-size:10px;margin-right:6px;">${esc((sp.instance || '').toUpperCase())}</span>${detail}</span>
                <span class="pill ${sp.phase === 'done' ? 'green' : 'accent'}" style="font-size:10px;">${sp.total > 0 || sp.phase === 'done' ? pct + '%' : 'Running'}</span>
              </div>
              ${(sp.total > 0 || sp.phase === 'done') ? `<div style="margin-top:4px;height:5px;background:var(--panel);border-radius:999px;overflow:hidden;"><div style="height:100%;width:${pct}%;background:${sp.phase === 'done' ? '#4ade80' : 'var(--accent)'};transition:width 0.25s ease;"></div></div>` : ''}
            </div>`;
          }).join('');
          el.innerHTML = `<div class="notice"><strong>Scanning in parallel...</strong>${rows}</div>`;
          return;
        }
        const sp = status.scan_progress || {};
        const pct = sp.total > 0 ? Math.min(100, Math.round((sp.current / sp.total) * 100)) : 0;
        const detail = sp.phase === 'matching' && sp.total > 0
          ? `[${esc(sp.instance || '')}] ${esc(sp.library || '')}: matching <strong>${sp.current} / ${sp.total}</strong> (${pct}%) &mdash; <span class="mono">${esc(sp.item || '')}</span>`
          : (sp.phase === 'walking'
              ? `[${esc(sp.instance || '')}] Walking <span class="mono">${esc(sp.item || '')}</span>...`
              : 'Checking your configured libraries against Radarr &amp; Sonarr...');
        el.innerHTML = `<div class="notice">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
            <span><strong>Scanning in progress...</strong> ${detail}</span>
            <span class="pill accent">${sp.total > 0 ? pct + '%' : 'Running'}</span>
          </div>
          ${sp.total > 0 ? `<div style="margin-top:8px;height:6px;background:var(--panel);border-radius:999px;overflow:hidden;"><div style="height:100%;width:${pct}%;background:var(--accent);transition:width 0.25s ease;"></div></div>` : ''}
        </div>`;
        return;
      }
      if (!results.length) { el.innerHTML = ''; return; }
      const allErrors = results.flatMap(r => (r.errors || []).map(e => `[${r.instance}] ${e}`));
      const totalMedia = results.reduce((a, r) => a + (r.discovered_media || 0), 0);
      const totalReady = results.reduce((a, r) => a + (r.imported_media || []).length, 0);
      const totalInArr = results.reduce((a, r) => a + (r.already_in_arr_count ?? (r.already_in_arr || []).length), 0);
      if (allErrors.length) {
        el.innerHTML = `<div class="notice err" style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
          <div><strong>Scan reported ${allErrors.length} error(s):</strong> ${esc(allErrors[0])}${allErrors.length > 1 ? ` (+${allErrors.length - 1} more)` : ''}</div>
          <button class="sm" onclick="switchTab('settings', document.querySelector('[data-tab=settings]'))">View Log</button>
        </div>`;
      } else {
        const modeText = results.every(r => r.dry_run) ? 'Dry Run succeeded' : 'Live Scan succeeded';
        el.innerHTML = `<div class="notice ok" style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
          <div><strong>${modeText}</strong> (${fmtTime(status.last_run_at)}): found <strong>${totalMedia}</strong> media folder(s) — <strong>${totalReady}</strong> ready/imported, <strong>${totalInArr}</strong> already in Arr, <strong>0</strong> errors.</div>
          <button class="sm" onclick="switchTab('discovered', document.querySelector('[data-tab=discovered]'))">View Results &rarr;</button>
        </div>`;
      }
    }

    function renderActivityLog(status) {
      const el = document.getElementById('activity-log-list');
      if (!el) return;
      const logs = status.activity_log || [];
      if (!logs.length) { el.innerHTML = '<div class="empty">No scan events yet.</div>'; return; }
      el.innerHTML = `<div class="table-scroll" style="max-height:320px;"><table>
        <thead><tr><th style="width:120px;">Time</th><th style="width:80px;">Status</th><th>Event</th></tr></thead>
        <tbody>
          ${logs.map(l => `<tr>
            <td style="font-size:12px;color:var(--muted);">${fmtTime(l.at)}</td>
            <td><span class="pill ${l.level === 'error' ? 'red' : (l.level === 'ok' ? 'green' : 'accent')}">${esc(l.level.toUpperCase())}</span></td>
            <td style="font-size:12px;">${esc(l.message)}</td>
          </tr>`).join('')}
        </tbody>
      </table></div>`;
    }

    function startPolling() {
      if (pollTimer) clearInterval(pollTimer);
      let ticks = 0;
      const prevRunAt = latestStatus ? latestStatus.last_run_at : null;
      refreshStatus();
      pollTimer = setInterval(async () => {
        ticks++;
        await refreshStatus();
        const finished = latestStatus && !latestStatus.scanning && (latestStatus.last_run_at !== prevRunAt || ticks >= 6);
        if (finished) {
          clearInterval(pollTimer);
          pollTimer = null;
        }
      }, 1500);
    }

    async function refreshStatus() {
      const resp = await fetch('/status');
      latestStatus = await resp.json();
      const results = latestStatus.last_results || [];
      const configs = latestStatus.instance_configs || [];

      const totalPaths = configs.reduce((acc, c) => acc + (c.paths || []).length, 0);
      const totalMedia = results.reduce((acc, r) => acc + (r.discovered_media || 0), 0);
      const totalImported = results.reduce((acc, r) => acc + (r.imported_media || []).length, 0);
      const totalRoots = results.reduce((acc, r) => acc + (r.arr_roots || []).length, 0);

      document.getElementById('stat-apps').textContent = configs.length;
      document.getElementById('stat-apps-hint').textContent = configs.map(c => c.name).join(', ') || 'None yet';
      document.getElementById('stat-paths').textContent = totalPaths;
      document.getElementById('stat-media').textContent = totalMedia;
      document.getElementById('stat-media-hint').textContent = `${totalImported} ready / imported this run`;
      document.getElementById('stat-roots').textContent = totalRoots;

      document.getElementById('scan-timestamps').innerHTML =
        `Last scan: <strong>${fmtTime(latestStatus.last_run_at)}</strong> &bull; Next scheduled: <strong>${fmtTime(latestStatus.next_run_at)}</strong>`;
      document.getElementById('scan-live-indicator').innerHTML = '';

      const isDry = !!latestStatus.dry_run;
      const scanBtn = document.getElementById('btn-scan');
      if (scanBtn) {
        scanBtn.textContent = latestStatus.scanning ? 'Scanning...' : 'Scan Now';
        scanBtn.disabled = !!latestStatus.scanning;
      }
      const cancelBtn = document.getElementById('btn-cancel-scan');
      if (cancelBtn) {
        cancelBtn.style.display = latestStatus.scanning ? 'inline-flex' : 'none';
        if (!latestStatus.scanning) {
          cancelBtn.disabled = false;
          cancelBtn.textContent = 'Cancel Scan';
        }
      }
      const wizBtn = document.getElementById('btn-setup-wizard');
      if (wizBtn) {
        wizBtn.style.display = configs.length === 0 ? 'inline-flex' : 'none';
      }
      const hdrChk = document.getElementById('hdr-dry-toggle');
      const hdrWrap = document.getElementById('hdr-dry-wrap');
      const hdrLbl = document.getElementById('hdr-dry-label');
      if (hdrChk && hdrWrap && hdrLbl) {
        hdrChk.checked = isDry;
        hdrWrap.className = 'dry-toggle ' + (isDry ? 'dry' : 'live');
        hdrLbl.textContent = isDry ? 'Dry Run: ON' : 'Live Mode';
      }

      syncSelectedDefaults(results);
      renderOnboarding(configs);
      renderLibraryBar();
      renderDiscovered();
      renderArrPreview('radarr', 'radarr-preview-container');
      renderArrPreview('sonarr', 'sonarr-preview-container');
      renderConnections(configs);
      renderSettings(latestStatus);
      renderScanOutcomeBanner(latestStatus);
      renderActivityLog(latestStatus);
      if (latestStatus.scanning && !pollTimer) {
        startPolling();
      }
    }

    function onWizRootSelect() {
      const val = document.getElementById('wiz-root-select').value;
      if (val) {
        document.getElementById('wiz-base-path').value = val;
      }
    }

    async function loadMountedPaths() {
      try {
        const resp = await fetch('/api/mounted-paths');
        const data = await resp.json();
        const roots = data.roots || [];
        const paths = data.paths || [];
        const dlPaths = document.getElementById('mounted-paths-list');
        const dlRoots = document.getElementById('mounted-roots-list');
        if (dlPaths) dlPaths.innerHTML = paths.map(p => `<option value="${esc(p)}"></option>`).join('');
        if (dlRoots) dlRoots.innerHTML = roots.map(r => `<option value="${esc(r)}"></option>`).join('');
        const wizSel = document.getElementById('wiz-root-select');
        if (wizSel) {
          wizSel.innerHTML = '<option value="">Pick mounted root...</option>' +
            roots.map(r => `<option value="${esc(r)}">${esc(r)}</option>`).join('');
        }
      } catch (e) {}
    }

    loadMountedPaths();
    refreshStatus();
  </script>
</body>
</html>
"""
