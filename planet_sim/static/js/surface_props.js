/**
 * planet_sim/static/js/surface_props.js
 * Multi-Scale Surface Architecture & Ecological Props:
 *  - Visible 3D Building Skylines, Geodesic Domes, Spaceports, & ISRU Rigs on EVERY
 *    active dry settlement across Homeworld, Golden Planet Thurayya, and all Off-World Colonies!
 *  - Procedural architectural window-grid shader with night-side & dusk illumination
 *  - Deep District Roads, Dense Urban Blocks, Swaying Multi-Branch Trees & Vegetation
 *  - Animated Surface Trade Corridors & Moving Convoys
 */

(function (global) {
    'use strict';

    const BUILDING_VS = `
        attribute vec3 position;
        attribute vec3 normal;
        attribute vec3 color;
        attribute mat4 instanceMatrix;
        attribute vec3 instanceColor;
        uniform mat4 modelMatrix;
        uniform mat4 viewMatrix;
        uniform mat4 projectionMatrix;
        varying vec3 vNormal;
        varying vec3 vColor;
        varying vec3 vLocalPos;
        varying vec3 vWorldNormal;
        void main() {
            vLocalPos = position;
            vec4 worldPos = modelMatrix * instanceMatrix * vec4(position, 1.0);
            mat3 rotMat = mat3(instanceMatrix);
            vNormal = normalize(rotMat * normal);
            vWorldNormal = normalize(vec3(instanceMatrix[3][0], instanceMatrix[3][1], instanceMatrix[3][2]));
            vColor = color * instanceColor;
            gl_Position = projectionMatrix * viewMatrix * worldPos;
        }
    `;

    const BUILDING_FS = `
        precision mediump float;
        uniform vec3 uLightDir;
        uniform float uWindowsActive;
        varying vec3 vNormal;
        varying vec3 vColor;
        varying vec3 vLocalPos;
        varying vec3 vWorldNormal;
        void main() {
            vec3 n = normalize(vNormal);
            vec3 L = normalize(uLightDir);
            float diff = max(0.0, dot(n, L));
            float lit = 0.24 + 0.76 * diff;
            vec3 col = vColor * lit;

            // Procedural architectural floor bands & lit windows on vertical building facades
            if (uWindowsActive > 0.5 && abs(vLocalPos.y - 0.5) < 0.47) {
                float floors = fract(vLocalPos.y * 11.0);
                float colsX = fract((vLocalPos.x + 0.5) * 6.0);
                float colsZ = fract((vLocalPos.z + 0.5) * 6.0);
                float winMask = step(0.32, floors) * step(floors, 0.78)
                              * step(0.24, max(colsX, colsZ)) * step(min(colsX, colsZ), 0.76);
                float dayNight = smoothstep(0.35, -0.20, dot(vWorldNormal, L));
                vec3 winGlow = mix(vec3(0.75, 0.90, 1.0) * 0.22, vec3(1.0, 0.84, 0.44) * 0.85, dayNight);
                col += winGlow * winMask;
            }
            gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
        }
    `;

    const TREE_VS = `
        attribute vec3 position;
        attribute vec3 normal;
        attribute vec3 color;
        attribute mat4 instanceMatrix;
        attribute vec3 instanceColor;
        uniform mat4 modelMatrix;
        uniform mat4 viewMatrix;
        uniform mat4 projectionMatrix;
        uniform float uTime;
        uniform float uWindAmp;
        varying vec3 vNormal;
        varying vec3 vColor;
        void main() {
            vec3 pos = position;
            if (uWindAmp > 0.0) {
                float swayPhase = uTime * 1.9 + instanceMatrix[3][0] * 180.0 + instanceMatrix[3][2] * 140.0;
                float hFactor = max(0.0, pos.y);
                pos.x += sin(swayPhase) * uWindAmp * hFactor * hFactor;
                pos.z += cos(swayPhase * 0.83) * uWindAmp * 0.7 * hFactor * hFactor;
            }
            vec4 worldPos = modelMatrix * instanceMatrix * vec4(pos, 1.0);
            mat3 rotMat = mat3(instanceMatrix);
            vNormal = normalize(rotMat * normal);
            vColor = color * instanceColor;
            gl_Position = projectionMatrix * viewMatrix * worldPos;
        }
    `;

    const TREE_FS = `
        precision mediump float;
        uniform vec3 uLightDir;
        varying vec3 vNormal;
        varying vec3 vColor;
        void main() {
            vec3 n = normalize(vNormal);
            float diff = max(0.0, dot(n, normalize(uLightDir)));
            float lit = 0.24 + 0.76 * diff;
            gl_FragColor = vec4(vColor * lit, 1.0);
        }
    `;

    function _createBoxGeometry(baseAtZero = true) {
        const y0 = baseAtZero ? 0.0 : -0.5;
        const y1 = baseAtZero ? 1.0 : 0.5;
        const p = [
            -0.5, y0,  0.5,   0.5, y0,  0.5,   0.5, y1,  0.5,  -0.5, y1,  0.5,
             0.5, y0, -0.5,  -0.5, y0, -0.5,  -0.5, y1, -0.5,   0.5, y1, -0.5,
            -0.5, y1,  0.5,   0.5, y1,  0.5,   0.5, y1, -0.5,  -0.5, y1, -0.5,
            -0.5, y0, -0.5,   0.5, y0, -0.5,   0.5, y0,  0.5,  -0.5, y0,  0.5,
             0.5, y0,  0.5,   0.5, y0, -0.5,   0.5, y1, -0.5,   0.5, y1,  0.5,
            -0.5, y0, -0.5,  -0.5, y0,  0.5,  -0.5, y1,  0.5,  -0.5, y1, -0.5,
        ];
        const n = [
            0,0,1, 0,0,1, 0,0,1, 0,0,1,
            0,0,-1, 0,0,-1, 0,0,-1, 0,0,-1,
            0,1,0, 0,1,0, 0,1,0, 0,1,0,
            0,-1,0, 0,-1,0, 0,-1,0, 0,-1,0,
            1,0,0, 1,0,0, 1,0,0, 1,0,0,
            -1,0,0, -1,0,0, -1,0,0, -1,0,0,
        ];
        const col = new Float32Array(24 * 3).fill(1.0);
        const idx = [];
        for (let f = 0; f < 6; f++) {
            const b = f * 4;
            idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
        }
        const geom = new THREE.BufferGeometry();
        geom.setAttribute('position', new Float32Array(p), 3);
        geom.setAttribute('normal', new Float32Array(n), 3);
        geom.setAttribute('color', col, 3);
        geom.setIndex(new Uint16Array(idx));
        return geom;
    }

    function _createDomeGeometry(segU = 12, segV = 6) {
        const verts = [], norms = [], cols = [], idx = [];
        for (let iv = 0; iv <= segV; iv++) {
            const phi = (iv / segV) * (Math.PI * 0.5);
            for (let iu = 0; iu <= segU; iu++) {
                const theta = (iu / segU) * Math.PI * 2.0;
                const nx = Math.cos(theta) * Math.sin(phi);
                const ny = Math.cos(phi);
                const nz = Math.sin(theta) * Math.sin(phi);
                verts.push(nx * 0.5, ny * 0.85, nz * 0.5);
                norms.push(nx, ny, nz);
                const rim = 0.82 + 0.18 * ny;
                cols.push(rim, rim * 1.02, rim * 1.05);
            }
        }
        for (let iv = 0; iv < segV; iv++) {
            for (let iu = 0; iu < segU; iu++) {
                const a = iv * (segU + 1) + iu;
                const b = a + segU + 1;
                idx.push(a, a + 1, b, a + 1, b + 1, b);
            }
        }
        const geom = new THREE.BufferGeometry();
        geom.setAttribute('position', new Float32Array(verts), 3);
        geom.setAttribute('normal', new Float32Array(norms), 3);
        geom.setAttribute('color', new Float32Array(cols), 3);
        geom.setIndex(new Uint16Array(idx));
        return geom;
    }

    function _appendCone(verts, norms, cols, cx, cy, cz, rBot, rTop, h, segs, rgb, tiltX = 0, tiltZ = 0) {
        const baseIdx = verts.length / 3;
        const idxOut = [];
        for (let i = 0; i <= segs; i++) {
            const a = (i / segs) * Math.PI * 2.0;
            const ca = Math.cos(a), sa = Math.sin(a);
            verts.push(cx + ca * rBot, cy, cz + sa * rBot);
            norms.push(ca, 0.35, sa);
            cols.push(rgb[0], rgb[1], rgb[2]);
            verts.push(cx + tiltX + ca * rTop, cy + h, cz + tiltZ + sa * rTop);
            norms.push(ca, 0.55, sa);
            cols.push(rgb[0] * 1.08, rgb[1] * 1.08, rgb[2] * 1.08);
        }
        for (let i = 0; i < segs; i++) {
            const b = baseIdx + i * 2;
            idxOut.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
        }
        return idxOut;
    }

    function _createMultiBranchTreeGeometry() {
        const verts = [], norms = [], cols = [], idx = [];
        const bark = [0.42, 0.28, 0.18];
        const leafA = [0.22, 0.62, 0.28];
        const leafB = [0.28, 0.72, 0.34];
        idx.push(..._appendCone(verts, norms, cols, 0, 0, 0, 0.11, 0.06, 0.52, 6, bark, 0.02, 0.0));
        idx.push(..._appendCone(verts, norms, cols, 0.01, 0.30, 0, 0.05, 0.02, 0.30, 5, bark, 0.16, 0.10));
        idx.push(..._appendCone(verts, norms, cols, -0.01, 0.34, 0, 0.05, 0.02, 0.26, 5, bark, -0.15, -0.09));
        idx.push(..._appendCone(verts, norms, cols, 0.02, 0.46, 0.0, 0.36, 0.04, 0.48, 7, leafA));
        idx.push(..._appendCone(verts, norms, cols, 0.17, 0.52, 0.10, 0.24, 0.03, 0.34, 6, leafB));
        idx.push(..._appendCone(verts, norms, cols, -0.15, 0.50, -0.09, 0.22, 0.03, 0.32, 6, leafA));
        const geom = new THREE.BufferGeometry();
        geom.setAttribute('position', new Float32Array(verts), 3);
        geom.setAttribute('normal', new Float32Array(norms), 3);
        geom.setAttribute('color', new Float32Array(cols), 3);
        geom.setIndex(new Uint16Array(idx));
        return geom;
    }

    function _createVegetationGeometry() {
        const verts = [], norms = [], cols = [], idx = [];
        const g1 = [0.25, 0.68, 0.30];
        const g2 = [0.34, 0.76, 0.35];
        idx.push(..._appendCone(verts, norms, cols, 0.0, 0.0, 0.0, 0.24, 0.03, 0.38, 5, g1, 0.05, 0.02));
        idx.push(..._appendCone(verts, norms, cols, 0.12, 0.0, -0.06, 0.18, 0.02, 0.30, 4, g2, -0.06, 0.04));
        const geom = new THREE.BufferGeometry();
        geom.setAttribute('position', new Float32Array(verts), 3);
        geom.setAttribute('normal', new Float32Array(norms), 3);
        geom.setAttribute('color', new Float32Array(cols), 3);
        geom.setIndex(new Uint16Array(idx));
        return geom;
    }

    function _seededRand(seed) {
        let s = seed >>> 0;
        return () => {
            s = (Math.imul(1664525, s) + 1013904223) >>> 0;
            return s / 4294967296.0;
        };
    }

    function _hashId(idVal) {
        if (typeof idVal === 'number') return (idVal * 997 + 31) >>> 0;
        const s = String(idVal || 'S0');
        let h = 2166136261;
        for (let i = 0; i < s.length; i++) {
            h ^= s.charCodeAt(i);
            h = Math.imul(h, 16777619);
        }
        return h >>> 0;
    }

    class SurfacePropsManager {
        constructor() {
            this.matFacade = new THREE.ShaderMaterial({
                vertexShader: BUILDING_VS,
                fragmentShader: BUILDING_FS,
                uniforms: {
                    uLightDir: { value: new THREE.Vector3(-0.58, 0.32, 0.75) },
                    uWindowsActive: { value: 1.0 },
                },
            });
            this.matBuilding = new THREE.ShaderMaterial({
                vertexShader: BUILDING_VS,
                fragmentShader: BUILDING_FS,
                uniforms: {
                    uLightDir: { value: new THREE.Vector3(-0.58, 0.32, 0.75) },
                    uWindowsActive: { value: 0.0 },
                },
            });
            this.matTree = new THREE.ShaderMaterial({
                vertexShader: TREE_VS,
                fragmentShader: TREE_FS,
                uniforms: {
                    uLightDir: { value: new THREE.Vector3(-0.58, 0.32, 0.75) },
                    uTime: { value: 0.0 },
                    uWindAmp: { value: 0.065 },
                },
            });

            // Global settlement skylines & domes (visible on EVERY settlement from orbital right down to city view)
            this.globalSkylineMesh = new THREE.InstancedMesh(_createBoxGeometry(true), this.matFacade, 900);
            this.globalDomeMesh    = new THREE.InstancedMesh(_createDomeGeometry(12, 6), this.matBuilding, 220);

            // Local zoom-in city roads, dense buildings, multi-branch trees, and ground shrubs
            this.roadMesh     = new THREE.InstancedMesh(_createBoxGeometry(true), this.matBuilding, 140);
            this.buildingMesh = new THREE.InstancedMesh(_createBoxGeometry(true), this.matFacade, 320);
            this.treeMesh     = new THREE.InstancedMesh(_createMultiBranchTreeGeometry(), this.matTree, 420);
            this.vegMesh      = new THREE.InstancedMesh(_createVegetationGeometry(), this.matTree, 500);

            // Surface trade corridors & moving convoys
            this.tradeRouteMesh   = new THREE.InstancedMesh(_createBoxGeometry(true), this.matBuilding, 260);
            this.tradeCaravanMesh = new THREE.InstancedMesh(_createBoxGeometry(true), this.matBuilding, 120);

            this.cityMorphCache = {};
            this.pendingMorph = new Set();
            this.dryCoordCache = new Map();

            this.lastGlobalKey = '';
            this.globalSkylines = [];
            this.globalDomes = [];

            this.lastKey = '';
            this.tradeSegments = [];
            this.tradeRoutesList = [];
            this.lastTradeKey = '';
            this.localInstances = {
                roads: [],
                buildings: [],
                trees: [],
                veg: [],
            };

            // Optional local PBR manifest probe (offline-only /static/assets/textures/pbr/manifest.json);
            // legacy WebGL1 three_offline.js falls back cleanly to procedural GLSL shaders.
            this.pbrManifest = null;
            this.pbrAvailableSlots = 0;
            this._probeLocalPBRManifest();
        }

        _probeLocalPBRManifest() {
            if (typeof fetch !== 'function') return;
            fetch('/static/assets/textures/pbr/manifest.json', { cache: 'force-cache' })
                .then(res => (res.ok ? res.json() : null))
                .then(data => {
                    if (!data || !data.slots) return;
                    const valid = {};
                    for (const [slotName, slot] of Object.entries(data.slots)) {
                        if (!slot || !slot.maps) continue;
                        const allLocal = Object.values(slot.maps).every(
                            m => m && typeof m.url === 'string' && m.url.startsWith('/static/')
                        );
                        if (allLocal) valid[slotName] = slot;
                    }
                    this.pbrManifest = valid;
                    this.pbrAvailableSlots = Object.keys(valid).length;
                })
                .catch(() => {
                    // Clean procedural GLSL fallback when manifest is absent
                    this.pbrManifest = null;
                    this.pbrAvailableSlots = 0;
                });
        }

        _ensureDryCoord(idKey, lat, lon, bodyParams) {
            if (!bodyParams.hasLiquid) return { lat, lon };
            const cacheKey = `${bodyParams.bodyId}|${idKey}|${Math.round(bodyParams.seaLevel * 40)}`;
            if (this.dryCoordCache.has(cacheKey)) return this.dryCoordCache.get(cacheKey);

            let h0 = TerrainMath.getTerrainHeight(lat, lon, bodyParams);
            if (h0 >= bodyParams.seaLevel + 0.015) {
                const res = { lat, lon };
                this.dryCoordCache.set(cacheKey, res);
                return res;
            }
            // Spiral search for nearest dry coastal ridge
            for (let step = 1; step <= 18; step++) {
                const rad = step * 0.032;
                for (let a = 0; a < 8; a++) {
                    const ang = (a / 8) * Math.PI * 2.0 + step * 0.4;
                    const cLat = Math.max(-1.32, Math.min(1.32, lat + Math.sin(ang) * rad));
                    const cLon = ((lon + (Math.cos(ang) * rad) / (Math.PI * 2.0)) % 1.0 + 1.0) % 1.0;
                    const ch = TerrainMath.getTerrainHeight(cLat, cLon, bodyParams);
                    if (ch >= bodyParams.seaLevel + 0.018) {
                        const res = { lat: cLat, lon: cLon };
                        this.dryCoordCache.set(cacheKey, res);
                        return res;
                    }
                }
            }
            return { lat, lon };
        }

        getActiveSettlements(simState, bodyParams) {
            if (!simState) return [];
            if (bodyParams.bodyId === 'homeworld') {
                const out = [];
                for (const c of (simState.cities || [])) {
                    if (c.abandoned || c.flooded) continue;
                    if (bodyParams.hasLiquid && c.elevation < bodyParams.seaLevel) continue;
                    out.push({
                        id: c.id,
                        name: c.name,
                        lat: c.lat,
                        lon: c.lon,
                        state_id: c.state_id,
                        population: c.population || 50,
                        development: c.development || 0.15,
                        role: 'city',
                        isOffworld: false,
                    });
                }
                return out;
            }
            // Off-world body: return live colony surface settlements
            const cols = (simState.solar_system && simState.solar_system.colonies) || [];
            const col = cols.find(c => c.body_id === bodyParams.bodyId);
            if (!col || !col.settlements) return [];
            return col.settlements.map(s => {
                const dry = this._ensureDryCoord(s.id, s.lat, s.lon, bodyParams);
                return {
                    id: s.id,
                    name: s.name,
                    lat: dry.lat,
                    lon: dry.lon,
                    state_id: s.sponsor_polity_id || 0,
                    population: s.population || 400,
                    development: s.development || 0.25,
                    role: s.role || 'dome_capital',
                    buildings_count: s.buildings_count || 10,
                    isOffworld: true,
                };
            });
        }

        _fetchMorph(cityId) {
            if (cityId == null || typeof cityId !== 'number' || this.cityMorphCache[cityId] || this.pendingMorph.has(cityId)) return;
            this.pendingMorph.add(cityId);
            fetch(`/api/city_morphology/${cityId}`)
                .then(r => r.json())
                .then(d => { if (d && d.metrics) this.cityMorphCache[cityId] = d.metrics; })
                .catch(() => {})
                .finally(() => this.pendingMorph.delete(cityId));
        }

        _findNearestSettlement(settlements, focusLat, focusLon) {
            if (!settlements || settlements.length === 0) return null;
            let best = null;
            let bestD = Infinity;
            for (const c of settlements) {
                const dLat = c.lat - focusLat;
                let dLon = Math.abs(c.lon - focusLon);
                if (dLon > 0.5) dLon = 1.0 - dLon;
                const d = Math.hypot(dLat, dLon * Math.PI * 2.0);
                if (d < bestD) {
                    bestD = d;
                    best = c;
                }
            }
            return { settlement: best, distRad: bestD };
        }

        _rebuildGlobalSettlementSkylines(simState, settlements, alt, bodyParams) {
            const skylines = [];
            const domes = [];
            const isThurayya = bodyParams.bodyId === 'thurayya';
            const habPct = (simState.planetary && simState.planetary.habitability_pct) || 0;
            const needsDome = bodyParams.bodyId !== 'homeworld' || habPct < 42.0;

            // Smooth altitude-adaptive scale so miniature 3D buildings & domes are clearly visible from orbit
            // while scaling down cleanly to physical city proportions as camera descends!
            const scaleMult = alt > 0.45
                ? (2.6 + Math.min(2.4, (alt - 0.45) * 1.4))
                : (alt > 0.12 ? (1.0 + (alt - 0.12) * 4.8) : 1.0);

            for (const s of settlements) {
                const rng = _seededRand(_hashId(s.id) + 109);
                const dev = Math.max(0.12, Math.min(1.0, s.development || 0.2));
                const centerInfo = TerrainMath.getSurfacePointAndNormal(s.lat, s.lon, bodyParams);
                if (bodyParams.hasLiquid && centerInfo.height < bodyParams.seaLevel) continue;

                // 1. Central Habitat Dome / Capitol Rotunda
                if (needsDome || s.role === 'dome_capital' || s.role === 'research_spire') {
                    const dRad = (0.0022 + 0.0020 * dev) * scaleMult;
                    const domeCol = isThurayya
                        ? [1.0, 0.86, 0.34]
                        : (s.isOffworld ? [0.76, 0.90, 0.98] : [0.82, 0.92, 0.98]);
                    domes.push({
                        pos: centerInfo.position,
                        normal: centerInfo.normal,
                        sx: dRad, sy: dRad * 0.72, sz: dRad,
                        color: domeCol,
                    });
                }

                // 2. Cluster of visible 3D Buildings / Towers / Extraction Rigs around every settlement!
                const numBld = Math.min(16, Math.max(6, Math.round(6 + dev * 9)));
                const clusterSpan = (0.0036 + dev * 0.0032) * Math.min(2.2, 0.75 + scaleMult * 0.35);

                for (let bi = 0; bi < numBld; bi++) {
                    if (skylines.length >= 890) break;
                    const ang = (bi / numBld) * Math.PI * 2.0 + rng() * 0.38;
                    const rDist = (0.26 + 0.74 * Math.sqrt((bi + 0.5) / numBld)) * clusterSpan;
                    const bLat = Math.max(-1.42, Math.min(1.42, s.lat + Math.sin(ang) * rDist));
                    const bLon = ((s.lon + (Math.cos(ang) * rDist) / (Math.PI * 2.0)) % 1.0 + 1.0) % 1.0;
                    const bInfo = TerrainMath.getSurfacePointAndNormal(bLat, bLon, bodyParams);
                    if (bodyParams.hasLiquid && bInfo.height < bodyParams.seaLevel) continue;

                    const wFoot = (0.0011 + rng() * 0.0008 * (0.7 + dev)) * scaleMult;
                    const isSpire = (bi % 4 === 0);
                    const bHeight = (0.0018 + (isSpire ? 0.0048 : 0.0024) * (0.45 + dev) * (0.7 + 0.6 * rng())) * scaleMult;

                    let bCol;
                    if (isThurayya) {
                        bCol = [0.98, 0.76 + 0.16 * rng(), 0.18 + 0.14 * rng()];
                    } else if (s.role === 'isru_mine') {
                        bCol = [0.85, 0.54 + 0.12 * rng(), 0.26];
                    } else if (s.role === 'solar_array') {
                        bCol = [0.24, 0.56 + 0.18 * rng(), 0.92];
                    } else if (s.role === 'spaceport') {
                        bCol = [0.84, 0.88, 0.94];
                    } else {
                        bCol = [0.62 + 0.20 * rng(), 0.72 + 0.16 * rng(), 0.84 + 0.12 * rng()];
                    }

                    skylines.push({
                        pos: bInfo.position,
                        normal: bInfo.normal,
                        sx: wFoot,
                        sy: s.role === 'solar_array' && !isSpire ? bHeight * 0.35 : bHeight,
                        sz: s.role === 'solar_array' && !isSpire ? wFoot * 1.8 : wFoot,
                        color: bCol,
                    });
                }
            }

            // 3. Global Ecumenopolis Megatower Lattice across dry landmasses when active
            if (bodyParams.bodyId === 'homeworld' && simState.ecumenopolis && simState.ecumenopolis.active) {
                const ecuRng = _seededRand(7741);
                for (let gi = 0; gi < 260 && skylines.length < 895; gi++) {
                    const gLat = (ecuRng() - 0.5) * 2.55;
                    const gLon = ecuRng();
                    const gInfo = TerrainMath.getSurfacePointAndNormal(gLat, gLon, bodyParams);
                    if (bodyParams.hasLiquid && gInfo.height < bodyParams.seaLevel + 0.015) continue;
                    const wF = (0.0014 + ecuRng() * 0.0012) * scaleMult;
                    const bH = (0.0028 + ecuRng() * 0.0056) * scaleMult;
                    skylines.push({
                        pos: gInfo.position,
                        normal: gInfo.normal,
                        sx: wF, sy: bH, sz: wF,
                        color: gi % 5 === 0 ? [0.95, 0.80, 0.34] : [0.58 + 0.18 * ecuRng(), 0.70 + 0.14 * ecuRng(), 0.86],
                    });
                }
            }

            this.globalSkylines = skylines;
            this.globalDomes = domes;
        }

        _rebuildDistrictAndGroundProps(simState, settlements, focusLat, focusLon, alt, bodyParams) {
            const listB = [];
            const listR = [];
            const listT = [];
            const listV = [];

            const seaLevel = bodyParams.seaLevel;
            const hasLiquid = bodyParams.hasLiquid;
            const nearest = this._findNearestSettlement(settlements, focusLat, focusLon);
            const city = nearest ? nearest.settlement : null;
            if (city && !city.isOffworld) this._fetchMorph(city.id);
            const morph = (city && !city.isOffworld) ? this.cityMorphCache[city.id] : null;

            const dev = city ? (city.development || 0.18) : 0.15;
            const stateObj = (city && simState.states) ? simState.states[city.state_id] : null;
            const psi = stateObj ? (stateObj.instability || 0.05) : 0.05;
            const phaseId = simState.era ? simState.era.era_id : 'outpost_pods';

            let orgArchetype = 'commons_league';
            if (simState.orgs_and_geniuses && simState.orgs_and_geniuses.organizations && stateObj) {
                const org = simState.orgs_and_geniuses.organizations.find(o => o.hq_state_id === stateObj.id);
                if (org) orgArchetype = org.archetype;
            }

            const isEcumenopolisHome = bodyParams.bodyId === 'homeworld' && simState.ecumenopolis && simState.ecumenopolis.active;

            // 1. Mid / City & Colony Approach: Dense Street Grid & Urban Blocks (everywhere on dry land in Ecumenopolis!)
            if (alt <= 0.38 && (city || isEcumenopolisHome)) {
                const centerLat = (nearest && nearest.distRad < 0.22 && !isEcumenopolisHome) ? city.lat : (nearest && nearest.distRad < 0.10 ? city.lat : focusLat);
                const centerLon = (nearest && nearest.distRad < 0.22 && !isEcumenopolisHome) ? city.lon : (nearest && nearest.distRad < 0.10 ? city.lon : focusLon);
                const rng = _seededRand(_hashId(city ? city.id : 'ECU') + 17);

                const isPodPhase = !isEcumenopolisHome && city && !city.isOffworld && phaseId === 'outpost_pods' && dev < 0.12;
                const gridSpan = isPodPhase ? 0.0028 : (isEcumenopolisHome ? 0.0085 : 0.0062);
                const numRoads = isPodPhase ? 2 : 5;

                for (let ri = -numRoads; ri <= numRoads; ri++) {
                    if (listR.length >= 130) break;
                    const d = (ri / Math.max(1, numRoads)) * gridSpan;
                    const infoH = TerrainMath.getSurfacePointAndNormal(centerLat + d, centerLon, bodyParams);
                    if (!hasLiquid || infoH.height >= seaLevel) {
                        listR.push({
                            pos: infoH.position,
                            normal: infoH.normal,
                            sx: gridSpan * 1.95, sy: 0.00018, sz: 0.00034,
                            color: bodyParams.bodyId === 'thurayya' ? [0.62, 0.46, 0.14] : [0.24, 0.28, 0.34],
                        });
                    }
                    const infoV = TerrainMath.getSurfacePointAndNormal(centerLat, centerLon + d / (Math.PI * 2.0), bodyParams);
                    if (!hasLiquid || infoV.height >= seaLevel) {
                        listR.push({
                            pos: infoV.position,
                            normal: infoV.normal,
                            sx: 0.00034, sy: 0.00018, sz: gridSpan * 1.95,
                            color: bodyParams.bodyId === 'thurayya' ? [0.62, 0.46, 0.14] : [0.24, 0.28, 0.34],
                        });
                    }
                }

                const targetCount = isPodPhase
                    ? 22
                    : Math.min(300, Math.floor(48 + dev * 190 + (morph ? Math.min(45, morph.momepy_nodes || 0) : 0)));

                for (let bi = 0; bi < targetCount; bi++) {
                    const ang = rng() * Math.PI * 2.0;
                    const rad = Math.pow(rng(), 0.72) * gridSpan;
                    const bLat = centerLat + Math.sin(ang) * rad;
                    const bLon = centerLon + (Math.cos(ang) * rad) / (Math.PI * 2.0);
                    const info = TerrainMath.getSurfacePointAndNormal(bLat, bLon, bodyParams);
                    if (hasLiquid && info.height < seaLevel) continue;
                    if (info.slope > 0.34) continue;

                    const distRatio = rad / gridSpan;
                    const footprint = isPodPhase
                        ? (0.00048 + rng() * 0.00036)
                        : (0.00042 + rng() * 0.00050 * (0.65 + dev));
                    const height = isPodPhase
                        ? (0.00045 + rng() * 0.00035)
                        : (0.00065 + (1.0 - distRatio * 0.62) * (0.0016 + dev * 0.0058) * (0.6 + rng() * 0.95));

                    let col;
                    if (bodyParams.bodyId === 'thurayya') {
                        col = [0.98, 0.78 + 0.15 * rng(), 0.20 + 0.12 * rng()];
                    } else if (city.isOffworld) {
                        col = city.role === 'isru_mine'
                            ? [0.86, 0.56 + 0.14 * rng(), 0.28]
                            : [0.76 + 0.14 * rng(), 0.84 + 0.12 * rng(), 0.94];
                    } else if (isPodPhase) {
                        col = [0.86, 0.89, 0.94];
                    } else if (orgArchetype === 'commons_league' || orgArchetype === 'religious_order') {
                        col = [0.34 + 0.16 * rng(), 0.70 + 0.14 * rng(), 0.54];
                    } else if (orgArchetype === 'capitalist_syndicate') {
                        col = [0.32, 0.68 + 0.2 * rng(), 0.90];
                    } else {
                        col = [0.78, 0.66 + 0.16 * rng(), 0.46];
                    }
                    if (psi > 0.50) {
                        const sTint = Math.min(0.42, (psi - 0.50) * 0.75);
                        col = [Math.min(1, col[0] + sTint), col[1] * (1 - sTint * 0.35), col[2] * (1 - sTint * 0.45)];
                    }

                    listB.push({
                        pos: info.position,
                        normal: info.normal,
                        sx: footprint, sy: height, sz: footprint,
                        color: col,
                    });
                }
            }

            // 2. Near / Ground Band: Multi-branch Trees & Vegetation
            if (alt <= 0.085) {
                const biomass = bodyParams.biomass || 0.0;
                const vegDensity = bodyParams.bodyId === 'homeworld'
                    ? Math.min(1.0, biomass * 2.2 + (orgArchetype === 'commons_league' ? 0.15 : 0.0))
                    : (bodyParams.bodyId === 'thurayya' ? 0.22 : 0.0);

                if (vegDensity > 0.03) {
                    const rngV = _seededRand(Math.floor((focusLat + 2) * 10000) ^ Math.floor((focusLon + 2) * 10000));
                    const radiusRad = 0.0098;
                    const nTrees = Math.min(400, Math.floor(80 + 320 * vegDensity));
                    const nVeg = Math.min(480, Math.floor(120 + 360 * vegDensity));
                    const isGold = bodyParams.bodyId === 'thurayya';

                    for (let ti = 0; ti < nTrees; ti++) {
                        const a = rngV() * Math.PI * 2.0;
                        const d = Math.sqrt(rngV()) * radiusRad;
                        const tLat = focusLat + Math.sin(a) * d;
                        const tLon = focusLon + (Math.cos(a) * d) / (Math.PI * 2.0);
                        const info = TerrainMath.getSurfacePointAndNormal(tLat, tLon, bodyParams);
                        if ((hasLiquid && info.height < seaLevel + 0.005) || info.slope > 0.35) continue;

                        const scale = 0.00055 + rngV() * 0.00065;
                        listT.push({
                            pos: info.position,
                            normal: info.normal,
                            sx: scale, sy: scale * (0.9 + 0.35 * rngV()), sz: scale,
                            color: isGold ? [1.2, 0.95, 0.32] : [0.85 + 0.25 * rngV(), 0.90 + 0.18 * rngV(), 0.80],
                        });
                    }

                    for (let vi = 0; vi < nVeg; vi++) {
                        const a = rngV() * Math.PI * 2.0;
                        const d = Math.sqrt(rngV()) * (radiusRad * 0.85);
                        const vLat = focusLat + Math.sin(a) * d;
                        const vLon = focusLon + (Math.cos(a) * d) / (Math.PI * 2.0);
                        const info = TerrainMath.getSurfacePointAndNormal(vLat, vLon, bodyParams);
                        if ((hasLiquid && info.height < seaLevel + 0.002) || info.slope > 0.40) continue;

                        const scale = 0.00030 + rngV() * 0.00030;
                        listV.push({
                            pos: info.position,
                            normal: info.normal,
                            sx: scale, sy: scale, sz: scale,
                            color: isGold ? [1.2, 0.92, 0.28] : [0.8 + 0.3 * rngV(), 0.95, 0.75],
                        });
                    }
                }
            }

            this.localInstances.roads = listR;
            this.localInstances.buildings = listB;
            this.localInstances.trees = listT;
            this.localInstances.veg = listV;
        }

        _uploadFloatingInstances(instMesh, items, floatingOrigin) {
            const upRef = new THREE.Vector3(0, 1, 0);
            const nVec = new THREE.Vector3();
            const q = new THREE.Quaternion();
            const pos = new THREE.Vector3();
            const scl = new THREE.Vector3();
            const mat = new THREE.Matrix4();
            const col = new THREE.Color();

            const n = Math.min(items.length, instMesh.maxCount);
            instMesh.count = n;
            for (let i = 0; i < n; i++) {
                const it = items[i];
                pos.set(
                    it.pos.x - floatingOrigin.x,
                    it.pos.y - floatingOrigin.y,
                    it.pos.z - floatingOrigin.z
                );
                nVec.set(it.normal.x, it.normal.y, it.normal.z).normalize();
                q.setFromUnitVectors(upRef, nVec);
                scl.set(it.sx, it.sy, it.sz);
                mat.compose(pos, q, scl);
                instMesh.setMatrixAt(i, mat);
                col.setRGB(it.color[0], it.color[1], it.color[2]);
                instMesh.setColorAt(i, col);
            }
        }

        update(scene, simState, focusLat, focusLon, alt, floatingOrigin, bodyParams, timeSec) {
            this.matTree.uniforms.uTime.value = timeSec;
            const settlements = this.getActiveSettlements(simState, bodyParams);

            // 1. Global Settlement Skylines & Domes (visible on EVERY settlement across all altitudes!)
            const altBucket = Math.round(Math.log(Math.max(0.01, alt)) * 8);
            const globalKey = `${bodyParams.bodyId}|${settlements.length}|${altBucket}|${Math.floor((simState.year || 0) / 4)}|${Math.round(bodyParams.seaLevel * 40)}`;
            if (globalKey !== this.lastGlobalKey) {
                this.lastGlobalKey = globalKey;
                this._rebuildGlobalSettlementSkylines(simState, settlements, alt, bodyParams);
            }
            this._uploadFloatingInstances(this.globalSkylineMesh, this.globalSkylines, floatingOrigin);
            this._uploadFloatingInstances(this.globalDomeMesh, this.globalDomes, floatingOrigin);

            for (const gm of [this.globalSkylineMesh, this.globalDomeMesh]) {
                if (gm.count > 0) {
                    gm.visible = true;
                    scene.add(gm);
                } else {
                    gm.visible = false;
                    scene.remove(gm);
                }
            }

            // 2. Focused City / Street-Level Props
            const band = alt <= 0.085 ? 'GROUND' : (alt <= 0.38 ? 'CITY' : 'ORBITAL');
            const key = `${bodyParams.bodyId}|${band}|${settlements.length}|${Math.round(focusLat * 180)}|${Math.round(focusLon * 360)}|${Math.floor((simState.year || 0) / 3)}|${Math.round((bodyParams.biomass || 0) * 20)}`;
            if (key !== this.lastKey) {
                this.lastKey = key;
                this._rebuildDistrictAndGroundProps(simState, settlements, focusLat, focusLon, alt, bodyParams);
            }

            this._uploadFloatingInstances(this.roadMesh, this.localInstances.roads, floatingOrigin);
            this._uploadFloatingInstances(this.buildingMesh, this.localInstances.buildings, floatingOrigin);
            this._uploadFloatingInstances(this.treeMesh, this.localInstances.trees, floatingOrigin);
            this._uploadFloatingInstances(this.vegMesh, this.localInstances.veg, floatingOrigin);

            for (const m of [this.roadMesh, this.buildingMesh, this.treeMesh, this.vegMesh]) {
                if (m.count > 0) {
                    m.visible = true;
                    scene.add(m);
                } else {
                    m.visible = false;
                    scene.remove(m);
                }
            }

            // 3. Surface Trade Routes & Moving Convoys
            const tradeKey = `${bodyParams.bodyId}|${settlements.length}|${Math.floor((simState.year || 0) / 5)}`;
            if (tradeKey !== this.lastTradeKey) {
                this.lastTradeKey = tradeKey;
                this._rebuildSurfaceTradeRoutes(simState, settlements, bodyParams);
            }
            this._uploadFloatingInstances(this.tradeRouteMesh, this.tradeSegments, floatingOrigin);
            if (this.tradeRouteMesh.count > 0) {
                this.tradeRouteMesh.visible = true;
                scene.add(this.tradeRouteMesh);
            } else {
                this.tradeRouteMesh.visible = false;
                scene.remove(this.tradeRouteMesh);
            }

            const caravans = [];
            for (let ri = 0; ri < this.tradeRoutesList.length; ri++) {
                const rt = this.tradeRoutesList[ri];
                const u = ((timeSec * 0.14 + ri * 0.23) % 1.0);
                const lat = rt.latA + (rt.latB - rt.latA) * u;
                let dLon = rt.lonB - rt.lonA;
                if (dLon > 0.5) dLon -= 1.0;
                if (dLon < -0.5) dLon += 1.0;
                const lon = (rt.lonA + dLon * u + 1.0) % 1.0;
                const info = TerrainMath.getSurfacePointAndNormal(lat, lon, bodyParams);
                const cSz = alt > 0.35 ? 0.0055 : (alt > 0.08 ? 0.0026 : 0.0009);
                caravans.push({
                    pos: info.position,
                    normal: info.normal,
                    sx: cSz, sy: cSz * 0.7, sz: cSz * 1.4,
                    color: bodyParams.bodyId === 'thurayya' ? [1.0, 0.90, 0.35] : [0.22, 0.95, 0.72],
                });
            }
            this._uploadFloatingInstances(this.tradeCaravanMesh, caravans, floatingOrigin);
            if (this.tradeCaravanMesh.count > 0) {
                this.tradeCaravanMesh.visible = true;
                scene.add(this.tradeCaravanMesh);
            } else {
                this.tradeCaravanMesh.visible = false;
                scene.remove(this.tradeCaravanMesh);
            }

            return {
                beacons: this.globalDomeMesh.count,
                roads: this.roadMesh.count,
                buildings: this.globalSkylineMesh.count + this.buildingMesh.count,
                trees: this.treeMesh.count,
                veg: this.vegMesh.count,
                tradeCaravans: this.tradeCaravanMesh.count,
            };
        }

        _rebuildSurfaceTradeRoutes(simState, settlements, bodyParams) {
            this.tradeSegments = [];
            this.tradeRoutesList = [];

            const pairs = [];
            if (bodyParams.bodyId === 'homeworld' && settlements.length >= 2) {
                const edges = (simState.spatial_network && simState.spatial_network.trade_edges) || [];
                const byState = {};
                for (const c of settlements) {
                    if (!byState[c.state_id]) byState[c.state_id] = [];
                    byState[c.state_id].push(c);
                }
                for (const e of edges.slice(0, 14)) {
                    const cA = byState[e.source] && byState[e.source][0];
                    const cB = byState[e.target] && byState[e.target][0];
                    if (cA && cB) pairs.push({ latA: cA.lat, lonA: cA.lon, latB: cB.lat, lonB: cB.lon });
                }
                for (const sid in byState) {
                    const arr = byState[sid];
                    for (let i = 0; i < Math.min(3, arr.length - 1); i++) {
                        pairs.push({ latA: arr[i].lat, lonA: arr[i].lon, latB: arr[i + 1].lat, lonB: arr[i + 1].lon });
                    }
                }
            } else if (settlements.length >= 2) {
                for (let i = 0; i < settlements.length; i++) {
                    const a = settlements[i];
                    const b = settlements[(i + 1) % settlements.length];
                    pairs.push({ latA: a.lat, lonA: a.lon, latB: b.lat, lonB: b.lon });
                }
            }

            const steps = 11;
            for (const rt of pairs.slice(0, 22)) {
                this.tradeRoutesList.push(rt);
                let dLon = rt.lonB - rt.lonA;
                if (dLon > 0.5) dLon -= 1.0;
                if (dLon < -0.5) dLon += 1.0;
                for (let s = 0; s < steps; s++) {
                    if (this.tradeSegments.length >= 250) break;
                    const u = (s + 0.5) / steps;
                    const lat = rt.latA + (rt.latB - rt.latA) * u;
                    const lon = (rt.lonA + dLon * u + 1.0) % 1.0;
                    const info = TerrainMath.getSurfacePointAndNormal(lat, lon, bodyParams);
                    if (bodyParams.hasLiquid && info.height < bodyParams.seaLevel) continue;
                    this.tradeSegments.push({
                        pos: info.position,
                        normal: info.normal,
                        sx: 0.0028, sy: 0.00032, sz: 0.0028,
                        color: bodyParams.bodyId === 'thurayya' ? [1.0, 0.86, 0.24] : [0.98, 0.76, 0.20],
                    });
                }
            }
        }
    }

    global.SurfacePropsManager = SurfacePropsManager;
})(window);
