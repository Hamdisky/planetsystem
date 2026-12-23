---
name: offline-multi-scale-ui
description: Enforces 100% offline-only (zero CDN) WebGL 3D, 2D map, Solar System Orrery, and BranchedMenu UI conventions in planet_sim/static/ and templates/index.html. Use when editing frontend JS/CSS/HTML, shaders, LOD, instancing, or Flask UI routes. Do not use for backend ODE/SAT logic (use terraform-sim-invariants).
---

# Offline Multi-Scale UI

## Goal
Keep the entire web interface in `planet_sim/templates/index.html` and `planet_sim/static/` **100% offline** (zero external CDN links), smooth across orbital-to-ground scales, and synchronized with `PlanetSimulator.get_tick_state()`.

## Architectural Rules
1. **100% Offline Assets:**
   - Never add `<script src="https://...">` or external CSS/font CDNs. All WebGL, math, charting, and UI components (`three_offline.js`, `branched_menu.js`, etc.) live locally in `planet_sim/static/`.
2. **Shared Terrain & LOD Budgets:**
   - `terrain_math.js` (`TerrainMath.getTerrainHeight(lat, lon, bodyParams)`) is the single source of truth shared between `planet_lod.js` (6-face cube-sphere quadtree, `MAX_CACHED_PATCHES = 190`) and `surface_props.js` (`THREE.InstancedMesh` skylines, domes, roads, buildings, trees).
   - When planetary visual state changes significantly (e.g., `seaLevel`, `biomass`, `ecumenopolis.active`), include it in `stateSignature` / `cachedTerrainSig` so `planet_lod.js` and `renderer_map.js` invalidate cached terrain.
3. **Sidebar & Telemetry Formatting:**
   - Sidebar navigation uses `BranchedMenu` (`#sidebar-branched-menu` in `index.html`, wired in `controls.js`).
   - Format large populations/GDPs cleanly across `K`, `M`, `B` (Billion), and `T` (Trillion).
   - Do **not** add header event pop-up banners.
4. **Always Update `LOG.md` & Relevant Domain Docs Per Prompt:** Whenever frontend JS/CSS/HTML or Flask UI routes are substantively modified, update `LOG.md` AND the matching domain docs (`master_project_details/MASTER_PROJECT_DETAILS.md`, `ARCHITECTURE.md`, `README.md`) in the same prompt even if the user does not explicitly ask for it.

## Verification
```powershell
Get-ChildItem -Path "planet_sim\static\js\*.js" | ForEach-Object { node --check $_.FullName; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }; Write-Output "JS_SYNTAX_OK"
```
Verify `GET /` returns `200` via `server.app.test_client()`.
