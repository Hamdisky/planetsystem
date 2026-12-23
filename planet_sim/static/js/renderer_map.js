/**
 * planet_sim/static/js/renderer_map.js
 * 100% Offline Multi-Planet & Multi-Scale 2D Surface Map Renderer.
 *
 * Features:
 * - Dedicated 2D Surface Map for EVERY celestial body (`homeworld`, golden `thurayya`,
 *   `ares_basin`, `cislunar_depot`, `vulcan_forge`, `belt_transfer_hub`, `jovian_titan`,
 *   `helios_ice_moon`, and orbital/Lagrange hubs), synced with `#surface-body-select`.
 * - High-resolution directional NW sun hillshading, ocean bathymetry contours,
 *   coastal surf shorelines, crater relief, and magma/cryo fracture textures.
 * - Zero living underwater settlements (`abandoned` / `flooded` cities filtered out).
 * - Visible 2D Building Skylines, Geodesic Domes, Spaceports, Solar Arrays, & ISRU Rigs
 *   on EVERY settlement across Homeworld and Off-World Colonies, scaling into full
 *   3D-extruded isometric urban districts with lit windows & moving trade convoys on zoom!
 */

class MapRenderer2D {
    constructor(canvas, onAgentSelectCallback, onCitySelectCallback) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.onAgentSelect = onAgentSelectCallback;
        this.onCitySelect = onCitySelectCallback;

        // Active celestial body ('homeworld', 'thurayya', 'ares_basin', ...)
        this.activeBodyId = 'homeworld';

        // Transform state
        this.zoom = 1.0;
        this.panX = 0.0;
        this.panY = 0.0;
        this.isDragging = false;
        this.wasDragged = false;
        this.dragStartX = 0;
        this.dragStartY = 0;

        // Active view layers
        this.showBorders = true;
        this.showCities = true;
        this.showAgents = true;
        this.showTrade = true;
        this.heatmapMode = 'none';
        this.showCityMorphology = true;

        // Hover & Selection
        this.lastState = null;
        this.selectedAgentId = null;
        this.selectedCityId = null;
        this.cityMorphCache = {};
        this.pendingMorphFetches = new Set();
        this.dryCoordCache = new Map();

        // Offscreen cached high-res hillshaded terrain & heatmap canvases
        this.terrainCanvas = document.createElement('canvas');
        this.heatmapCanvas = document.createElement('canvas');
        this.cachedTerrainSig = '';

        this._bindEvents();
    }

    setActiveBody(bodyId) {
        const nextId = bodyId || 'homeworld';
        if (nextId !== this.activeBodyId) {
            this.activeBodyId = nextId;
            this.selectedCityId = null;
            this.selectedAgentId = null;
            this.cachedTerrainSig = '';
            this.resetView();
        }
    }

    _bindEvents() {
        const c = this.canvas;
        if (!c) return;

        c.addEventListener('mousedown', (e) => {
            this.isDragging = true;
            this.wasDragged = false;
            this.dragStartX = e.clientX - this.panX;
            this.dragStartY = e.clientY - this.panY;
        });

        window.addEventListener('mousemove', (e) => {
            if (this.isDragging) {
                const dx = e.clientX - this.dragStartX;
                const dy = e.clientY - this.dragStartY;
                if (Math.hypot(dx - this.panX, dy - this.panY) > 3) {
                    this.wasDragged = true;
                }
                this.panX = dx;
                this.panY = dy;
            }
        });

        window.addEventListener('mouseup', () => {
            this.isDragging = false;
        });

        c.addEventListener('wheel', (e) => {
            e.preventDefault();
            const rect = c.getBoundingClientRect();
            const mouseX = e.clientX - rect.left;
            const mouseY = e.clientY - rect.top;

            const zoomFactor = e.deltaY < 0 ? 1.24 : 0.81;
            const newZoom = Math.max(1.0, Math.min(36.0, this.zoom * zoomFactor));

            this.panX = mouseX - (mouseX - this.panX) * (newZoom / this.zoom);
            this.panY = mouseY - (mouseY - this.panY) * (newZoom / this.zoom);
            this.zoom = newZoom;

            this._updateZoomLabel();
        }, { passive: false });

        c.addEventListener('click', (e) => {
            if (this.wasDragged || !this.lastState) return;
            const rect = c.getBoundingClientRect();
            const sx = e.clientX - rect.left;
            const sy = e.clientY - rect.top;

            const mx = (sx - this.panX) / this.zoom;
            const my = (sy - this.panY) / this.zoom;
            const mapW = c.width;
            const mapH = c.height;

            // 1. Check agents on Homeworld if zoomed in
            if (this.activeBodyId === 'homeworld' && this.zoom >= 5.5 && this.lastState.agents) {
                let bestAgent = null;
                let bestDist = 10.0 / this.zoom;
                for (const a of this.lastState.agents) {
                    const ax = a.lon * mapW;
                    const ay = (a.lat / Math.PI + 0.5) * mapH;
                    const d = Math.hypot(mx - ax, my - ay);
                    if (d < bestDist) {
                        bestDist = d;
                        bestAgent = a;
                    }
                }
                if (bestAgent) {
                    this.selectedAgentId = bestAgent.id;
                    if (this.onAgentSelect) this.onAgentSelect(bestAgent);
                    return;
                }
            }

            // 2. Check active settlements on the current planet/moon
            const settlements = this._getActiveSettlements(this.lastState);
            let bestCity = null;
            let bestDist = 18.0 / Math.sqrt(this.zoom);
            for (const city of settlements) {
                const cx = city.lon * mapW;
                const cy = (city.lat / Math.PI + 0.5) * mapH;
                const d = Math.hypot(mx - cx, my - cy);
                if (d < bestDist) {
                    bestDist = d;
                    bestCity = city;
                }
            }
            if (bestCity) {
                this.selectedCityId = bestCity.id;
                this.focusOnCity(bestCity);
                if (!bestCity.isOffworld && typeof bestCity.id === 'number') {
                    this._fetchCityMorphology(bestCity.id);
                    if (this.onCitySelect) this.onCitySelect(bestCity);
                }
            }
        });
    }

    _updateZoomLabel() {
        const zoomLabel = document.getElementById('zoom-level-text');
        if (zoomLabel) {
            let scaleDesc = "Planetary Surface Scale";
            if (this.zoom >= 14.0) scaleDesc = "Street & Building Block Scale";
            else if (this.zoom >= 8.0) scaleDesc = "Urban District & Dome Architecture Scale";
            else if (this.zoom >= 5.0) scaleDesc = "Metropolitan Skyline Scale";
            else if (this.zoom >= 2.2) scaleDesc = "Regional Corridor & Basin Scale";
            zoomLabel.textContent = `2D [${this.activeBodyId}] ${this.zoom.toFixed(1)}x — ${scaleDesc}`;
        }
    }

    focusOnCity(city) {
        if (!city) return;
        const w = this.canvas.width;
        const h = this.canvas.height;
        const targetZoom = Math.max(this.zoom, 9.5);
        const cx = city.lon * w;
        const cy = (city.lat / Math.PI + 0.5) * h;
        this.zoom = targetZoom;
        this.panX = w * 0.5 - cx * targetZoom;
        this.panY = h * 0.5 - cy * targetZoom;
        this._updateZoomLabel();
    }

    resetView() {
        this.zoom = 1.0;
        this.panX = 0;
        this.panY = 0;
        this._updateZoomLabel();
    }

    _fetchCityMorphology(cityId) {
        if (this.pendingMorphFetches.has(cityId)) return;
        this.pendingMorphFetches.add(cityId);
        fetch(`/api/city_morphology/${cityId}`)
            .then(r => r.json())
            .then(data => {
                if (data && data.city) {
                    this.cityMorphCache[cityId] = data;
                    if (window.app && window.app.updateCityMorphInspector) {
                        window.app.updateCityMorphInspector(data);
                    }
                }
            })
            .catch(() => {})
            .finally(() => this.pendingMorphFetches.delete(cityId));
    }

    _buildBodyParams(state) {
        if (this.activeBodyId !== 'homeworld' && state.solar_system && state.solar_system.bodies) {
            const b = state.solar_system.bodies.find(x => x.body_id === this.activeBodyId);
            if (b) {
                const isThurayya = b.body_id === 'thurayya';
                const isTitan = b.body_id === 'jovian_titan';
                return {
                    bodyId: b.body_id,
                    bodyName: b.name,
                    bodyClass: b.body_class,
                    seed: isThurayya ? 777 : 1337,
                    seaLevel: isThurayya ? 0.33 : (isTitan ? 0.38 : 0.35),
                    hasLiquid: isThurayya || isTitan,
                    biomass: 0.0,
                    temperatureK: isThurayya ? 286.0 : (b.body_id === 'vulcan_forge' ? 420.0 : 140.0),
                };
            }
        }
        return {
            bodyId: 'homeworld',
            bodyName: 'Qamar',
            bodyClass: 'terrestrial',
            seed: 42,
            seaLevel: state.planetary.sea_level,
            hasLiquid: true,
            biomass: (state.planetary.biomass_pct || 0) / 100.0,
            temperatureK: state.planetary.temperature_k || 215.0,
            elevGrid: state.world_meta ? state.world_meta.elevation : null,
            gridW: state.world_meta ? state.world_meta.w : 0,
            gridH: state.world_meta ? state.world_meta.h : 0,
        };
    }

    _ensureDryCoord(idKey, lat, lon, bodyParams) {
        if (!bodyParams.hasLiquid) return { lat, lon };
        const cacheKey = `${bodyParams.bodyId}|${idKey}|${Math.round(bodyParams.seaLevel * 40)}`;
        if (this.dryCoordCache.has(cacheKey)) return this.dryCoordCache.get(cacheKey);

        const h0 = TerrainMath.getTerrainHeight(lat, lon, bodyParams);
        if (h0 >= bodyParams.seaLevel + 0.015) {
            const res = { lat, lon };
            this.dryCoordCache.set(cacheKey, res);
            return res;
        }
        for (let step = 1; step <= 18; step++) {
            const rad = step * 0.032;
            for (let a = 0; a < 8; a++) {
                const ang = (a / 8) * Math.PI * 2.0 + step * 0.4;
                const cLat = Math.max(-1.32, Math.min(1.32, lat + Math.sin(ang) * rad));
                const cLon = ((lon + (Math.cos(ang) * rad) / (Math.PI * 2.0)) % 1.0 + 1.0) % 1.0;
                if (TerrainMath.getTerrainHeight(cLat, cLon, bodyParams) >= bodyParams.seaLevel + 0.018) {
                    const res = { lat: cLat, lon: cLon };
                    this.dryCoordCache.set(cacheKey, res);
                    return res;
                }
            }
        }
        return { lat, lon };
    }

    _getActiveSettlements(state) {
        const bodyParams = this._buildBodyParams(state);
        if (this.activeBodyId === 'homeworld') {
            const out = [];
            for (const c of (state.cities || [])) {
                if (c.abandoned || c.flooded) continue;
                if (c.elevation < state.planetary.sea_level) continue;
                out.push({
                    ...c,
                    role: 'city',
                    isOffworld: false,
                });
            }
            return out;
        }
        const cols = (state.solar_system && state.solar_system.colonies) || [];
        const col = cols.find(x => x.body_id === this.activeBodyId);
        if (!col || !col.settlements) return [];
        return col.settlements.map(s => {
            const dry = this._ensureDryCoord(s.id, s.lat, s.lon, bodyParams);
            return {
                id: s.id,
                name: s.name,
                lon: dry.lon,
                lat: dry.lat,
                state_id: s.sponsor_polity_id || 0,
                population: s.population || 400,
                development: s.development || 0.25,
                role: s.role || 'dome_capital',
                buildings_count: s.buildings_count || 10,
                flooded: false,
                abandoned: false,
                isOffworld: true,
            };
        });
    }

    render(state) {
        if (!state || !state.world_meta) return;
        this.lastState = state;

        const ctx = this.ctx;
        const w = this.canvas.width;
        const h = this.canvas.height;
        if (w === 0 || h === 0) return;

        ctx.fillStyle = '#050811';
        ctx.fillRect(0, 0, w, h);

        const bodyParams = this._buildBodyParams(state);
        const ecuActive = this.activeBodyId === 'homeworld' && Boolean(state.ecumenopolis && state.ecumenopolis.active);
        const ecuSprawl = (this.activeBodyId === 'homeworld' && state.ecumenopolis) ? (state.ecumenopolis.sprawl_coverage || 0) : 0;
        const sig = `${bodyParams.bodyId}|${Math.round(bodyParams.seaLevel * 50)}|${Math.round(bodyParams.biomass * 30)}|${Math.round(bodyParams.temperatureK / 5)}|${ecuActive ? 1 : 0}|${Math.round(ecuSprawl * 6)}`;
        if (sig !== this.cachedTerrainSig) {
            this._updateTerrainBuffer(state, bodyParams);
            this.cachedTerrainSig = sig;
        }

        const settlements = this._getActiveSettlements(state);

        ctx.save();
        ctx.translate(this.panX, this.panY);
        ctx.scale(this.zoom, this.zoom);

        const mapW = w;
        const mapH = h;

        // 1. High-resolution hillshaded planetary terrain
        ctx.imageSmoothingEnabled = this.zoom < 6.0;
        ctx.drawImage(this.terrainCanvas, 0, 0, mapW, mapH);

        // Subtle cartographic lat/lon graticule grid
        this._drawGraticule(ctx, mapW, mapH, bodyParams);

        if (this.activeBodyId === 'homeworld') {
            // 2. Spatial Econometrics Heatmap Overlay (Homeworld)
            if (this.heatmapMode !== 'none' && state.states) {
                this._drawSpatialHeatmap(ctx, state, mapW, mapH);
            }
            // 3. Sovereign State Borders Overlay (Homeworld)
            if (this.showBorders && state.states) {
                this._drawStateTerritories(ctx, state, mapW, mapH);
            }
            // 4. NetworkX Inter-State Trade & Alliance Topology + Animated Convoys
            if (this.showTrade && state.spatial_network) {
                this._drawNetworkOverlay(ctx, state, settlements, mapW, mapH);
            }
            // 5B. Ecumenopolis Planetary Transit & Megacity Web on Homeworld
            if (state.ecumenopolis && state.ecumenopolis.active && settlements.length >= 2) {
                this._drawEcumenopolisGrid(ctx, settlements, mapW, mapH);
            }
            // 5. Deep City Morphology (momepy + urbansim)
            if (this.showCityMorphology && (this.zoom >= 7.5 || this.selectedCityId !== null)) {
                this._drawDeepCityMorphology(ctx, state, settlements, mapW, mapH);
            }
        } else {
            // Off-world colony surface transport corridors & moving rover convoys
            if (this.showTrade && settlements.length >= 2) {
                this._drawOffworldCorridors(ctx, settlements, bodyParams, mapW, mapH);
            }
        }

        // 6. Active Settlements & Visible 2D Building Skylines / Domes on EVERY planet!
        if (this.showCities) {
            this._drawSettlementsAndBuildings(ctx, state, settlements, bodyParams, mapW, mapH);
        }

        // 7. Individual Agents (Homeworld Zoom >= 5.5)
        if (this.activeBodyId === 'homeworld' && this.showAgents && this.zoom >= 5.5 && state.agents) {
            this._drawAgents(ctx, state, mapW, mapH);
        }

        ctx.restore();

        // 8. Top-left Planet Surface Banner HUD
        this._drawBodyBannerHUD(ctx, state, bodyParams, settlements, w);
    }

    _updateTerrainBuffer(state, bodyParams) {
        const bufW = 360;
        const bufH = 180;
        this.terrainCanvas.width = bufW;
        this.terrainCanvas.height = bufH;

        const tCtx = this.terrainCanvas.getContext('2d');
        const img = tCtx.createImageData(bufW, bufH);
        const data = img.data;

        const isOrbitalStation = bodyParams.bodyClass === 'orbital_hub' || bodyParams.bodyClass === 'lagrange_hub';
        if (isOrbitalStation) {
            // Technical orbital ring / station deck blueprint over starry space
            tCtx.fillStyle = '#050913';
            tCtx.fillRect(0, 0, bufW, bufH);
            for (let i = 0; i < 160; i++) {
                const sx = ((i * 97 + 13) % bufW);
                const sy = ((i * 53 + 29) % bufH);
                tCtx.fillStyle = i % 5 === 0 ? '#fde68a' : '#cbd5e1';
                tCtx.fillRect(sx, sy, 1, 1);
            }
            // Station structural habitat ring & solar collector wings
            tCtx.fillStyle = '#162133';
            tCtx.fillRect(18, 52, bufW - 36, 76);
            tCtx.strokeStyle = '#38bdf8';
            tCtx.lineWidth = 1.5;
            tCtx.strokeRect(18, 52, bufW - 36, 76);
            for (let gx = 32; gx < bufW - 24; gx += 22) {
                tCtx.fillStyle = 'rgba(56, 189, 248, 0.14)';
                tCtx.fillRect(gx, 22, 14, 28);
                tCtx.fillRect(gx, 130, 14, 28);
                tCtx.strokeStyle = 'rgba(148, 163, 184, 0.25)';
                tCtx.beginPath();
                tCtx.moveTo(gx, 52);
                tCtx.lineTo(gx, 128);
                tCtx.stroke();
            }
            return;
        }

        // Precompute heightfield for fast NW directional sun hillshading
        const heights = new Float32Array(bufW * bufH);
        for (let y = 0; y < bufH; y++) {
            const lat = ((y + 0.5) / bufH - 0.5) * Math.PI;
            for (let x = 0; x < bufW; x++) {
                const lon = (x + 0.5) / bufW;
                heights[y * bufW + x] = TerrainMath.getTerrainHeight(lat, lon, bodyParams);
            }
        }

        const worldMeta = state.world_meta;
        const biomes = worldMeta.biome_grid;
        const gw = worldMeta.w;
        const gh = worldMeta.h;
        const seaLevel = bodyParams.seaLevel;
        const hasLiquid = bodyParams.hasLiquid;

        for (let y = 0; y < bufH; y++) {
            const lat = ((y + 0.5) / bufH - 0.5) * Math.PI;
            const polar = Math.abs(lat) / (Math.PI * 0.5);
            const ym = Math.max(0, y - 1), yp = Math.min(bufH - 1, y + 1);
            const gy = Math.min(gh - 1, Math.max(0, Math.floor((y / bufH) * gh)));

            for (let x = 0; x < bufW; x++) {
                const xm = (x - 1 + bufW) % bufW, xp = (x + 1) % bufW;
                const hgt = heights[y * bufW + x];
                const dzdx = (heights[y * bufW + xp] - heights[y * bufW + xm]) * 6.5;
                const dzdy = (heights[yp * bufW + x] - heights[ym * bufW + x]) * 6.5;
                // Directional NW sun hillshade
                const shade = Math.max(0.54, Math.min(1.36, 0.96 + (-dzdx * 0.72 - dzdy * 0.62)));

                let r = 110, g = 100, b = 88;
                const idx = (y * bufW + x) * 4;

                if (hasLiquid && hgt < seaLevel) {
                    const depth = Math.min(1.0, (seaLevel - hgt) / 0.34);
                    const shelf = Math.pow(1.0 - depth, 2.8);
                    // Bathymetric contour band modulation
                    const bathyBand = 0.96 + 0.04 * Math.sin(depth * 26.0);
                    if (bodyParams.bodyId === 'thurayya') {
                        r = (95 + 145 * shelf) * bathyBand;
                        g = (58 + 115 * shelf) * bathyBand;
                        b = (10 + 38 * shelf) * bathyBand;
                    } else if (bodyParams.bodyId === 'jovian_titan') {
                        r = (14 + 28 * shelf) * bathyBand;
                        g = (34 + 58 * shelf) * bathyBand;
                        b = (52 + 68 * shelf) * bathyBand;
                    } else {
                        r = (10 + 22 * (1 - depth) + 34 * shelf) * bathyBand;
                        g = (28 + 64 * (1 - depth) + 76 * shelf) * bathyBand;
                        b = (74 + 90 * (1 - depth) + 52 * shelf) * bathyBand;
                    }
                    // Crisp bright shoreline surf foam
                    if (seaLevel - hgt < 0.008) {
                        r = r * 0.65 + (bodyParams.bodyId === 'thurayya' ? 255 : 210) * 0.35;
                        g = g * 0.65 + (bodyParams.bodyId === 'thurayya' ? 225 : 240) * 0.35;
                        b = b * 0.65 + (bodyParams.bodyId === 'thurayya' ? 120 : 250) * 0.35;
                    }
                } else {
                    if (bodyParams.bodyId === 'homeworld') {
                        const gx = Math.min(gw - 1, Math.max(0, Math.floor((x / bufW) * gw)));
                        const biome = biomes[gy][gx];
                        if (hgt < seaLevel + 0.012) {
                            r = 198; g = 182; b = 136; // Sandy beach shoreline
                        } else {
                            switch (biome) {
                                case 2:  r = 228; g = 240; b = 252; break;
                                case 3:  r = 148; g = 162; b = 154; break;
                                case 4:  r = 44;  g = 94;  b = 62;  break;
                                case 5:  r = 52;  g = 132; b = 60;  break;
                                case 6:  r = 24;  g = 112; b = 42;  break;
                                case 7:  r = 174; g = 158; b = 82;  break;
                                case 8:  r = 104; g = 156; b = 70;  break;
                                case 9:  r = 204; g = 172; b = 114; break;
                                default: r = 126; g = 110; b = 94;  break;
                            }
                        }
                        if (hgt > seaLevel + 0.21) {
                            const m = Math.min(1.0, (hgt - seaLevel - 0.21) / 0.18);
                            r = r + (236 - r) * m;
                            g = g + (242 - g) * m;
                            b = b + (250 - b) * m;
                        }
                        const ecuSprawl2D = state.ecumenopolis ? (state.ecumenopolis.sprawl_coverage || 0) : 0;
                        if (ecuSprawl2D > 0.05) {
                            const ave = ((x % 6 === 0) || (y % 6 === 0)) ? 1.0 : 0.0;
                            const sp = ecuSprawl2D * 0.78;
                            r = r * (1.0 - sp) + (74 + 90 * ave) * sp;
                            g = g * (1.0 - sp) + (86 + 74 * ave) * sp;
                            b = b * (1.0 - sp) + (108 + 24 * ave) * sp;
                        }
                    } else if (bodyParams.bodyId === 'thurayya') {
                        const gTone = Math.max(0.0, Math.min(1.0, (hgt - seaLevel) / 0.52));
                        r = 178 + 75 * gTone;
                        g = 128 + 98 * gTone;
                        b = 26 + 82 * gTone;
                    } else if (bodyParams.bodyId === 'ares_basin') {
                        const t = Math.max(0.0, Math.min(1.0, (hgt - 0.20) / 0.62));
                        r = 132 + 88 * t;
                        g = 62 + 56 * t;
                        b = 38 + 38 * t;
                        if (polar > 0.80) {
                            const pIce = (polar - 0.80) / 0.20;
                            r += (235 - r) * pIce; g += (230 - g) * pIce; b += (228 - b) * pIce;
                        }
                    } else if (bodyParams.bodyId === 'vulcan_forge') {
                        const lava = Math.max(0.0, 1.0 - (hgt - 0.20) * 3.4);
                        r = 58 + 195 * lava;
                        g = 46 + 86 * lava;
                        b = 42 + 18 * lava;
                    } else if (bodyParams.bodyId === 'helios_ice_moon') {
                        const t = Math.max(0.0, Math.min(1.0, (hgt - 0.22) / 0.58));
                        const stripe = Math.abs(Math.sin(x * 0.16 + y * 0.11)) < 0.08 ? 1.0 : 0.0;
                        r = (162 + 82 * t) * (1 - 0.45 * stripe) + 45 * stripe;
                        g = (202 + 48 * t) * (1 - 0.20 * stripe) + 175 * stripe;
                        b = 232 + 22 * t;
                    } else if (bodyParams.bodyId === 'jovian_titan') {
                        const t = Math.max(0.0, Math.min(1.0, (hgt - seaLevel) / 0.50));
                        r = 118 + 78 * t;
                        g = 96 + 72 * t;
                        b = 58 + 64 * t;
                    } else {
                        // Cratered Moon & Asteroid Belt Dwarf Hub
                        const t = Math.max(0.0, Math.min(1.0, (hgt - 0.18) / 0.64));
                        r = 82 + 118 * t;
                        g = 84 + 116 * t;
                        b = 90 + 114 * t;
                    }

                    r *= shade;
                    g *= shade;
                    b *= shade;
                }

                data[idx]     = Math.max(0, Math.min(255, Math.round(r)));
                data[idx + 1] = Math.max(0, Math.min(255, Math.round(g)));
                data[idx + 2] = Math.max(0, Math.min(255, Math.round(b)));
                data[idx + 3] = 255;
            }
        }
        tCtx.putImageData(img, 0, 0);
    }

    _drawGraticule(ctx, mapW, mapH, bodyParams) {
        ctx.save();
        ctx.strokeStyle = bodyParams.bodyId === 'thurayya'
            ? 'rgba(253, 230, 138, 0.10)'
            : 'rgba(148, 163, 184, 0.09)';
        ctx.lineWidth = 0.7 / this.zoom;
        for (let i = 1; i < 6; i++) {
            const y = (i / 6) * mapH;
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.lineTo(mapW, y);
            ctx.stroke();
        }
        for (let j = 1; j < 12; j++) {
            const x = (j / 12) * mapW;
            ctx.beginPath();
            ctx.moveTo(x, 0);
            ctx.lineTo(x, mapH);
            ctx.stroke();
        }
        ctx.restore();
    }

    _drawSpatialHeatmap(ctx, state, mapW, mapH) {
        const worldMeta = state.world_meta;
        const gridW = worldMeta.w;
        const gridH = worldMeta.h;
        this.heatmapCanvas.width = gridW;
        this.heatmapCanvas.height = gridH;
        const hCtx = this.heatmapCanvas.getContext('2d');
        const img = hCtx.createImageData(gridW, gridH);
        const data = img.data;

        const elev = worldMeta.elevation;
        const stateGrid = worldMeta.state_grid;
        const seaLevel = state.planetary.sea_level;

        const metricByState = {};
        for (const s of state.states) {
            if (this.heatmapMode === 'instability') metricByState[s.id] = Math.min(1.0, s.instability);
            else if (this.heatmapMode === 'development') metricByState[s.id] = Math.min(1.0, s.development);
            else metricByState[s.id] = Math.min(1.0, s.awareness);
        }

        for (let y = 0; y < gridH; y++) {
            const row = y * gridW * 4;
            for (let x = 0; x < gridW; x++) {
                const idx = row + x * 4;
                if (elev[y][x] < seaLevel) {
                    data[idx + 3] = 0;
                    continue;
                }
                const val = metricByState[stateGrid[y][x]] || 0.0;
                if (this.heatmapMode === 'instability') {
                    data[idx] = 244; data[idx + 1] = Math.floor(200 * (1 - val)); data[idx + 2] = 60;
                    data[idx + 3] = Math.floor(60 + 130 * val);
                } else if (this.heatmapMode === 'development') {
                    data[idx] = 40; data[idx + 1] = Math.floor(120 + 135 * val); data[idx + 2] = 248;
                    data[idx + 3] = Math.floor(60 + 130 * val);
                } else {
                    data[idx] = 52; data[idx + 1] = 211; data[idx + 2] = 153;
                    data[idx + 3] = Math.floor(40 + 150 * val);
                }
            }
        }
        hCtx.putImageData(img, 0, 0);
        ctx.drawImage(this.heatmapCanvas, 0, 0, mapW, mapH);
    }

    _drawStateTerritories(ctx, state, mapW, mapH) {
        const worldMeta = state.world_meta;
        const stateGrid = worldMeta.state_grid;
        const elev = worldMeta.elevation;
        const seaLevel = state.planetary.sea_level;
        const gridW = worldMeta.w;
        const gridH = worldMeta.h;

        const cellW = mapW / gridW;
        const cellH = mapH / gridH;

        ctx.lineWidth = 1.2 / this.zoom;
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.35)';

        ctx.beginPath();
        for (let y = 0; y < gridH - 1; y++) {
            for (let x = 0; x < gridW - 1; x++) {
                if (elev[y][x] < seaLevel) continue;
                const s = stateGrid[y][x];
                if (elev[y][x + 1] >= seaLevel && stateGrid[y][x + 1] !== s) {
                    ctx.moveTo((x + 1) * cellW, y * cellH);
                    ctx.lineTo((x + 1) * cellW, (y + 1) * cellH);
                }
                if (elev[y + 1][x] >= seaLevel && stateGrid[y + 1][x] !== s) {
                    ctx.moveTo(x * cellW, (y + 1) * cellH);
                    ctx.lineTo((x + 1) * cellW, (y + 1) * cellH);
                }
            }
        }
        ctx.stroke();

        if (this.zoom < 6.0) {
            ctx.font = `bold ${Math.max(8, 11 / this.zoom)}px 'Segoe UI', sans-serif`;
            ctx.textAlign = 'center';
            for (const s of state.states) {
                const capCity = (state.cities || []).find(c => c.state_id === s.id && !c.abandoned && !c.flooded);
                if (capCity) {
                    const cx = capCity.lon * mapW;
                    const cy = (capCity.lat / Math.PI + 0.5) * mapH;
                    ctx.fillStyle = 'rgba(0,0,0,0.68)';
                    ctx.fillText(s.name.toUpperCase(), cx + 1 / this.zoom, cy - 11 / this.zoom + 1 / this.zoom);
                    ctx.fillStyle = s.color;
                    ctx.fillText(s.name.toUpperCase(), cx, cy - 11 / this.zoom);
                }
            }
        }
    }

    _drawNetworkOverlay(ctx, state, settlements, mapW, mapH) {
        const net = state.spatial_network;
        if (!net || !settlements.length) return;

        const statePos = {};
        for (const s of state.states) {
            const cap = settlements.find(c => c.state_id === s.id);
            if (cap) {
                statePos[s.id] = { x: cap.lon * mapW, y: (cap.lat / Math.PI + 0.5) * mapH };
            }
        }

        const nowSec = performance.now() * 0.001;
        if (net.trade_edges) {
            net.trade_edges.forEach((e, idx) => {
                const p1 = statePos[e.source];
                const p2 = statePos[e.target];
                if (!p1 || !p2 || Math.abs(p1.x - p2.x) > mapW * 0.6) return;
                ctx.beginPath();
                ctx.moveTo(p1.x, p1.y);
                ctx.lineTo(p2.x, p2.y);
                ctx.strokeStyle = 'rgba(56, 189, 248, 0.45)';
                ctx.lineWidth = Math.min(3.5, Math.max(0.8, e.volume * 0.5)) / this.zoom;
                ctx.setLineDash([4 / this.zoom, 3 / this.zoom]);
                ctx.stroke();
                ctx.setLineDash([]);

                // Moving trade packet along corridor
                const u = (nowSec * 0.18 + idx * 0.21) % 1.0;
                const px = p1.x + (p2.x - p1.x) * u;
                const py = p1.y + (p2.y - p1.y) * u;
                ctx.beginPath();
                ctx.arc(px, py, 2.2 / this.zoom, 0, Math.PI * 2);
                ctx.fillStyle = '#38bdf8';
                ctx.fill();
            });
        }

        if (net.alliance_edges) {
            for (const e of net.alliance_edges) {
                const p1 = statePos[e.source];
                const p2 = statePos[e.target];
                if (!p1 || !p2 || Math.abs(p1.x - p2.x) > mapW * 0.6) continue;
                ctx.beginPath();
                ctx.moveTo(p1.x, p1.y);
                ctx.lineTo(p2.x, p2.y);
                ctx.strokeStyle = e.kind === 'alliance' ? 'rgba(52, 211, 153, 0.55)' : 'rgba(244, 63, 94, 0.72)';
                ctx.lineWidth = (e.kind === 'war' ? 2.2 : 1.3) / this.zoom;
                ctx.stroke();
            }
        }
    }

    _drawEcumenopolisGrid(ctx, settlements, mapW, mapH) {
        const nowSec = performance.now() * 0.001;
        ctx.save();
        for (let i = 0; i < settlements.length; i++) {
            const a = settlements[i];
            const b = settlements[(i + 1) % settlements.length];
            const c = settlements[(i + 3) % settlements.length];
            const x1 = a.lon * mapW, y1 = (a.lat / Math.PI + 0.5) * mapH;
            for (const nbr of [b, c]) {
                const x2 = nbr.lon * mapW, y2 = (nbr.lat / Math.PI + 0.5) * mapH;
                if (Math.abs(x2 - x1) > mapW * 0.55) continue;
                ctx.beginPath();
                ctx.moveTo(x1, y1);
                ctx.lineTo(x2, y2);
                ctx.strokeStyle = 'rgba(251, 191, 36, 0.35)';
                ctx.lineWidth = 1.1 / this.zoom;
                ctx.stroke();

                const u = (nowSec * 0.25 + i * 0.19) % 1.0;
                ctx.beginPath();
                ctx.arc(x1 + (x2 - x1) * u, y1 + (y2 - y1) * u, 1.5 / this.zoom, 0, Math.PI * 2);
                ctx.fillStyle = '#fde68a';
                ctx.fill();
            }
        }
        ctx.restore();
    }

    _drawOffworldCorridors(ctx, settlements, bodyParams, mapW, mapH) {
        const nowSec = performance.now() * 0.001;
        const isGold = bodyParams.bodyId === 'thurayya';
        for (let i = 0; i < settlements.length; i++) {
            const a = settlements[i];
            const b = settlements[(i + 1) % settlements.length];
            const x1 = a.lon * mapW, y1 = (a.lat / Math.PI + 0.5) * mapH;
            const x2 = b.lon * mapW, y2 = (b.lat / Math.PI + 0.5) * mapH;
            if (Math.abs(x2 - x1) > mapW * 0.65) continue;

            ctx.beginPath();
            ctx.moveTo(x1, y1);
            ctx.lineTo(x2, y2);
            ctx.strokeStyle = isGold ? 'rgba(253, 224, 71, 0.55)' : 'rgba(56, 189, 248, 0.50)';
            ctx.lineWidth = 1.4 / this.zoom;
            ctx.setLineDash([5 / this.zoom, 3 / this.zoom]);
            ctx.stroke();
            ctx.setLineDash([]);

            const u = (nowSec * 0.22 + i * 0.27) % 1.0;
            const rx = x1 + (x2 - x1) * u;
            const ry = y1 + (y2 - y1) * u;
            ctx.beginPath();
            ctx.arc(rx, ry, 2.5 / this.zoom, 0, Math.PI * 2);
            ctx.fillStyle = isGold ? '#fef08a' : '#34d399';
            ctx.fill();
        }
    }

    _drawDeepCityMorphology(ctx, state, settlements, mapW, mapH) {
        const parcelColors = {
            'Residential': 'rgba(56, 189, 248, 0.70)',
            'Industrial': 'rgba(249, 115, 22, 0.75)',
            'HighTech': 'rgba(168, 85, 247, 0.80)',
            'Agriculture': 'rgba(52, 211, 153, 0.65)',
            'Flooded': 'rgba(239, 68, 68, 0.75)',
        };

        for (const city of settlements) {
            if (city.isOffworld) continue;
            const isSelected = city.id === this.selectedCityId;
            if (!isSelected && this.zoom < 7.5) continue;

            const morph = this.cityMorphCache[city.id];
            if (!morph) {
                this._fetchCityMorphology(city.id);
                continue;
            }

            const cx = city.lon * mapW;
            const cy = (city.lat / Math.PI + 0.5) * mapH;
            const cityScale = 10.5;

            for (const p of morph.parcels) {
                if (p.zone === 'Flooded') continue;
                const px = cx + p.dx * cityScale;
                const py = cy + p.dy * cityScale;
                const sz = (0.9 + p.density * 0.7);
                ctx.fillStyle = parcelColors[p.zone] || 'rgba(148,163,184,0.6)';
                ctx.fillRect(px - sz * 0.5, py - sz * 0.5, sz, sz);
            }

            ctx.strokeStyle = 'rgba(226, 232, 240, 0.55)';
            ctx.lineWidth = 0.35;
            ctx.beginPath();
            for (const st of morph.streets) {
                ctx.moveTo(cx + st.x1 * cityScale, cy + st.y1 * cityScale);
                ctx.lineTo(cx + st.x2 * cityScale, cy + st.y2 * cityScale);
            }
            ctx.stroke();
        }
    }

    _drawSettlementsAndBuildings(ctx, state, settlements, bodyParams, mapW, mapH) {
        const isThurayya = bodyParams.bodyId === 'thurayya';
        const habPct = (state.planetary && state.planetary.habitability_pct) || 0;
        const needsDome = this.activeBodyId !== 'homeworld' || habPct < 42.0;

        for (const city of settlements) {
            const cx = city.lon * mapW;
            const cy = (city.lat / Math.PI + 0.5) * mapH;
            const dev = Math.max(0.12, Math.min(1.0, city.development || 0.20));
            const isSel = city.id === this.selectedCityId;

            // Scale unit in map coordinates so buildings look crisp at 1x AND expand cleanly on zoom!
            const u = 1.0 / Math.pow(this.zoom, 0.62);
            const padR = (6.5 + dev * 5.0) * u;

            // 1. Urban Perimeter Pad / Foundation Ring
            ctx.beginPath();
            ctx.ellipse(cx, cy + 1.2 * u, padR * 1.25, padR * 0.65, 0, 0, Math.PI * 2);
            ctx.fillStyle = isThurayya ? 'rgba(120, 82, 14, 0.62)' : 'rgba(15, 23, 42, 0.62)';
            ctx.fill();
            ctx.strokeStyle = isSel
                ? '#38bdf8'
                : (isThurayya ? 'rgba(253, 224, 71, 0.85)' : (city.isOffworld ? 'rgba(52, 211, 153, 0.80)' : 'rgba(251, 191, 36, 0.70)'));
            ctx.lineWidth = (isSel ? 1.8 : 1.0) / this.zoom;
            ctx.stroke();

            // 2. Pressurized Geodesic Bio-Dome (for hostile atmospheres & off-world colonies)
            if (needsDome || city.role === 'dome_capital' || city.role === 'research_spire') {
                const domeR = padR * 0.78;
                const dGrad = ctx.createRadialGradient(cx - domeR * 0.25, cy - domeR * 0.35, domeR * 0.1, cx, cy, domeR);
                if (isThurayya) {
                    dGrad.addColorStop(0, 'rgba(254, 249, 195, 0.75)');
                    dGrad.addColorStop(1, 'rgba(217, 119, 6, 0.22)');
                } else {
                    dGrad.addColorStop(0, 'rgba(224, 242, 254, 0.68)');
                    dGrad.addColorStop(1, 'rgba(56, 189, 248, 0.16)');
                }
                ctx.beginPath();
                ctx.arc(cx, cy + 0.5 * u, domeR, Math.PI, 0, false);
                ctx.closePath();
                ctx.fillStyle = dGrad;
                ctx.fill();
                ctx.strokeStyle = isThurayya ? 'rgba(254, 240, 138, 0.75)' : 'rgba(186, 230, 253, 0.70)';
                ctx.lineWidth = 0.8 / this.zoom;
                ctx.stroke();
            }

            // 3. Visible Miniature Building Skyline Towers on EVERY Settlement!
            let seed = 131;
            const sStr = String(city.id);
            for (let k = 0; k < sStr.length; k++) seed = (seed * 31 + sStr.charCodeAt(k)) >>> 0;
            const rand = () => {
                seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
                return seed / 4294967296.0;
            };

            const bCount = this.zoom >= 6.0
                ? Math.min(22, Math.round(9 + dev * 13))
                : Math.min(9, Math.round(4 + dev * 5));

            const buildings = [];
            for (let bi = 0; bi < bCount; bi++) {
                const spread = (bi / Math.max(1, bCount - 1) - 0.5) * 2.0;
                const bx = cx + spread * padR * 0.88 + (rand() - 0.5) * 1.4 * u;
                const by = cy + (rand() - 0.35) * padR * 0.42;
                const bw = (1.5 + rand() * 1.4 * (0.7 + dev)) * u;
                const isCenterTower = Math.abs(spread) < 0.32;
                const bh = (2.8 + (isCenterTower ? 5.8 : 3.2) * (0.45 + dev) * (0.65 + 0.6 * rand())) * u;
                buildings.push({ bx, by, bw, bh, isCenterTower });
            }
            buildings.sort((a, b) => a.by - b.by);

            for (const bld of buildings) {
                const left = bld.bx - bld.bw * 0.5;
                const top = bld.by - bld.bh;

                // Main lit front facade
                if (isThurayya) {
                    ctx.fillStyle = bld.isCenterTower ? '#fbbf24' : '#d97706';
                } else if (city.role === 'isru_mine') {
                    ctx.fillStyle = '#ea580c';
                } else if (city.role === 'solar_array') {
                    ctx.fillStyle = '#2563eb';
                } else {
                    ctx.fillStyle = bld.isCenterTower ? '#94a3b8' : '#64748b';
                }
                ctx.fillRect(left, top, bld.bw, bld.bh);

                // Shaded side bevel & bright roof cap
                ctx.fillStyle = isThurayya ? '#92400e' : '#334155';
                ctx.fillRect(left + bld.bw * 0.72, top, bld.bw * 0.28, bld.bh);
                ctx.fillStyle = isThurayya ? '#fef08a' : '#e2e8f0';
                ctx.fillRect(left, top, bld.bw, Math.max(0.45 * u, bld.bh * 0.10));

                // Glowing lit windows on buildings!
                ctx.fillStyle = isThurayya ? '#fef9c3' : '#fde68a';
                const rows = Math.max(2, Math.min(6, Math.floor(bld.bh / (1.3 * u))));
                for (let rw = 0; rw < rows; rw++) {
                    const wy = top + (0.22 + (rw / rows) * 0.70) * bld.bh;
                    ctx.fillRect(left + bld.bw * 0.18, wy, bld.bw * 0.22, 0.45 * u);
                    ctx.fillRect(left + bld.bw * 0.50, wy, bld.bw * 0.18, 0.45 * u);
                }
            }

            // Spaceport antenna spire or ISRU gantry marker
            if (city.role === 'spaceport' || dev > 0.55) {
                ctx.strokeStyle = isThurayya ? '#fef08a' : '#38bdf8';
                ctx.lineWidth = 0.85 / this.zoom;
                ctx.beginPath();
                ctx.moveTo(cx, cy - padR * 0.85);
                ctx.lineTo(cx, cy - padR * 1.45);
                ctx.stroke();
            }

            // 4. Settlement Name & Population Label
            if (this.zoom >= 1.8 || city.isOffworld || dev > 0.30 || isSel) {
                const fontPx = Math.max(7.5, 10.0 / Math.pow(this.zoom, 0.72));
                ctx.font = `600 ${fontPx}px 'Segoe UI', sans-serif`;
                ctx.textAlign = 'center';
                const popVal = city.population || 0;
                const popTag = popVal >= 1e12
                    ? ` (${(popVal / 1e12).toFixed(2)}T)`
                    : (popVal >= 1e9
                        ? ` (${(popVal / 1e9).toFixed(2)}B)`
                        : (popVal >= 1e6
                            ? ` (${(popVal / 1e6).toFixed(1)}M)`
                            : (popVal >= 1e3 ? ` (${(popVal / 1e3).toFixed(1)}K)` : (popVal > 0 ? ` (${popVal})` : ''))));
                const label = city.name + (this.zoom >= 3.2 || city.isOffworld ? popTag : '');
                const ly = cy + padR * 0.85 + fontPx * 0.95;
                ctx.fillStyle = 'rgba(4, 7, 15, 0.82)';
                ctx.fillText(label, cx + 0.8 / this.zoom, ly + 0.8 / this.zoom);
                ctx.fillStyle = isThurayya ? '#fef08a' : (city.isOffworld ? '#a7f3d0' : '#f8fafc');
                ctx.fillText(label, cx, ly);
            }
        }
    }

    _drawAgents(ctx, state, mapW, mapH) {
        const actionColors = {
            'farming': '#34d399',
            'mining': '#f59e0b',
            'manufacturing': '#f97316',
            'researching': '#38bdf8',
            'trading': '#a855f7',
            'governing': '#eab308',
            'socializing': '#ec4899',
            'eating': '#84cc16',
            'resting': '#94a3b8'
        };

        for (const a of state.agents) {
            const ax = a.lon * mapW;
            const ay = (a.lat / Math.PI + 0.5) * mapH;
            const r = (a.id === this.selectedAgentId ? 4.5 : 2.6) / this.zoom;

            ctx.beginPath();
            ctx.arc(ax, ay, r, 0, Math.PI * 2);
            ctx.fillStyle = actionColors[a.action] || '#ffffff';
            ctx.fill();

            if (a.id === this.selectedAgentId) {
                ctx.strokeStyle = '#ffffff';
                ctx.lineWidth = 1.2 / this.zoom;
                ctx.stroke();
            }

            if (this.zoom >= 13.0) {
                ctx.font = `${8 / this.zoom}px 'Segoe UI', sans-serif`;
                ctx.fillStyle = '#e2e8f0';
                ctx.textAlign = 'left';
                ctx.fillText(`${a.name.split(' ')[0]} [${a.action}]`, ax + r + 2 / this.zoom, ay + 2 / this.zoom);
            }
        }
    }

    _drawBodyBannerHUD(ctx, state, bodyParams, settlements, canvasW) {
        ctx.save();
        const isOff = this.activeBodyId !== 'homeworld';
        const cols = (state.solar_system && state.solar_system.colonies) || [];
        const col = isOff ? cols.find(x => x.body_id === this.activeBodyId) : null;

        const boxW = Math.min(440, canvasW - 24);
        ctx.fillStyle = 'rgba(8, 13, 24, 0.84)';
        ctx.strokeStyle = this.activeBodyId === 'thurayya' ? '#fbbf24' : '#38bdf8';
        ctx.lineWidth = 1;
        ctx.fillRect(12, 12, boxW, isOff && !col ? 44 : 34);
        ctx.strokeRect(12, 12, boxW, isOff && !col ? 44 : 34);

        ctx.fillStyle = this.activeBodyId === 'thurayya' ? '#fde68a' : '#e2e8f0';
        ctx.font = 'bold 11px Consolas, monospace';
        const popTotal = isOff
            ? (col ? col.population.toLocaleString() : '0')
            : (state.cliodynamics.population_exact || 0).toLocaleString();
        const ecu = (!isOff && state.ecumenopolis && state.ecumenopolis.active) ? state.ecumenopolis : null;
        const titleBody = ecu ? `${ecu.megacity_name.toUpperCase()} (${ecu.district_count} DISTRICTS)` : `${bodyParams.bodyName.toUpperCase()} | Settlements: ${settlements.length}`;
        ctx.fillText(
            `2D SURFACE: ${titleBody} | Pop: ${popTotal}`,
            20, 28
        );
        if (isOff && !col) {
            ctx.fillStyle = '#94a3b8';
            ctx.font = '10px Consolas, monospace';
            ctx.fillText('Uncolonized Surface — Unlock Rocketry or use God Mode -> Commission Off-World Colony', 20, 46);
        }
        ctx.restore();
    }
}
