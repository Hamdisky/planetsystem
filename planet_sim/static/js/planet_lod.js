/**
 * planet_sim/static/js/planet_lod.js
 * Cube-Sphere Quadtree LOD Planetary Surface + Specular Ocean Glint, Night-Side City Lights,
 * Procedural Micro-Relief, Fresnel Atmosphere, & Animated Cloud Shell.
 *
 * Uses `TerrainMath.getTerrainHeight(lat, lon, bodyParams)` and a floating-origin
 * patch anchor so orbital views and ground-level zooms both render with zero
 * Float32 jitter and bounded GPU memory (LRU patch cache).
 */

(function (global) {
    'use strict';

    const GRID_N = 17; // 16x16 quads per LOD patch
    const MAX_LOD_LEVEL = 8;
    const MAX_CACHED_PATCHES = 190;

    // 6 Cube-Sphere Face Bases: normal, tangentU, tangentV (all right-handed: u x v == n)
    const CUBE_FACES = [
        { name: '+X', n: [1, 0, 0],  u: [0, 0, -1], v: [0, 1, 0] },
        { name: '-X', n: [-1, 0, 0], u: [0, 0, 1],  v: [0, 1, 0] },
        { name: '+Y', n: [0, 1, 0],  u: [1, 0, 0],  v: [0, 0, -1] },
        { name: '-Y', n: [0, -1, 0], u: [1, 0, 0],  v: [0, 0, 1] },
        { name: '+Z', n: [0, 0, 1],  u: [1, 0, 0],  v: [0, 1, 0] },
        { name: '-Z', n: [0, 0, -1], u: [-1, 0, 0], v: [0, 1, 0] },
    ];

    function _cubeUVToUnitSphere(faceIdx, u, v) {
        const f = CUBE_FACES[faceIdx];
        const x = f.n[0] + u * f.u[0] + v * f.v[0];
        const y = f.n[1] + u * f.u[1] + v * f.v[1];
        const z = f.n[2] + u * f.u[2] + v * f.v[2];
        const len = Math.hypot(x, y, z) || 1.0;
        return { x: x / len, y: y / len, z: z / len };
    }

    function _hexToRgbNorm(colStr) {
        if (!colStr) return [0.3, 0.6, 0.8];
        if (colStr[0] === '#') {
            const v = parseInt(colStr.slice(1), 16);
            return [((v >> 16) & 255) / 255.0, ((v >> 8) & 255) / 255.0, (v & 255) / 255.0];
        }
        const m = colStr.match(/(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/);
        if (m) return [parseInt(m[1], 10) / 255, parseInt(m[2], 10) / 255, parseInt(m[3], 10) / 255];
        return [0.3, 0.6, 0.8];
    }

    const TERRAIN_VS = `
        attribute vec3 position;
        attribute vec3 normal;
        attribute vec3 color;
        attribute vec3 meta;
        uniform mat4 modelMatrix;
        uniform mat4 viewMatrix;
        uniform mat4 projectionMatrix;
        uniform vec3 uFloatingOrigin;
        varying vec3 vNormal;
        varying vec3 vColor;
        varying vec3 vViewRelPos;
        varying vec3 vPlanetPos;
        varying vec3 vMeta;
        void main() {
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vViewRelPos = wp.xyz;
            vPlanetPos = wp.xyz + uFloatingOrigin;
            vNormal = normal;
            vColor = color;
            vMeta = meta;
            gl_Position = projectionMatrix * viewMatrix * wp;
        }
    `;

    const TERRAIN_FS = `
        precision mediump float;
        uniform vec3 uLightDir;
        uniform vec3 uCamRelPos;
        uniform vec3 uAtmoColor;
        uniform vec3 uSpecColor;
        uniform vec3 uCityLightColor;
        uniform float uAtmoStrength;
        uniform float uAmbient;
        uniform float uTime;
        varying vec3 vNormal;
        varying vec3 vColor;
        varying vec3 vViewRelPos;
        varying vec3 vPlanetPos;
        varying vec3 vMeta;

        float hash31(vec3 p) {
            p = fract(p * 0.3183099 + vec3(0.1, 0.2, 0.3));
            p *= 17.0;
            return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
        }

        float microNoise(vec3 p) {
            vec3 i = floor(p);
            vec3 f = fract(p);
            f = f * f * (3.0 - 2.0 * f);
            float n000 = hash31(i);
            float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
            float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
            float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
            float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
            float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
            float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
            float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
            float nx00 = mix(n000, n100, f.x);
            float nx10 = mix(n010, n110, f.x);
            float nx01 = mix(n001, n101, f.x);
            float nx11 = mix(n011, n111, f.x);
            return mix(mix(nx00, nx10, f.y), mix(nx01, nx11, f.y), f.z);
        }

        void main() {
            vec3 n = normalize(vNormal);
            vec3 L = normalize(uLightDir);
            vec3 V = normalize(uCamRelPos - vViewRelPos);

            float isOcean = vMeta.x;
            float urbanGlow = vMeta.y;
            float elevFactor = vMeta.z;

            // Multi-scale procedural surface micro-granularity (rock strata, ripples, regolith grain)
            float g1 = microNoise(vPlanetPos * 46.0);
            float g2 = microNoise(vPlanetPos * 165.0);
            float grain = (g1 * 0.62 + g2 * 0.38) - 0.5;
            vec3 baseCol = vColor * (1.0 + grain * mix(0.16, 0.05, isOcean));

            // Ocean wave micro-shimmer & diffuse terminator lighting
            float rawNdotL = dot(n, L);
            float diff = max(0.0, rawNdotL);
            float terminatorWarmth = smoothstep(-0.12, 0.08, rawNdotL) * (1.0 - smoothstep(0.04, 0.30, rawNdotL));

            float lit = uAmbient + (1.0 - uAmbient) * pow(diff, 0.92);
            vec3 col = baseCol * lit;

            // Warm golden twilight scatter along sunset/sunrise terminator
            col += uAtmoColor * vec3(1.15, 0.72, 0.45) * terminatorWarmth * uAtmoStrength * 0.24;

            // Blinn-Phong specular ocean sun-glint & subtle metallic peak sheen
            vec3 H = normalize(L + V);
            float ndoth = max(0.0, dot(n, H));
            if (isOcean > 0.5) {
                float waveMod = 0.85 + 0.30 * sin(uTime * 1.4 + g2 * 18.0);
                float specBroad = pow(ndoth, 28.0) * 0.30;
                float specCore = pow(ndoth, 140.0) * 0.75;
                col += uSpecColor * (specBroad + specCore) * diff * waveMod;
            } else {
                float landSheen = pow(ndoth, 22.0) * (0.04 + 0.10 * elevFactor) * diff;
                col += uSpecColor * landSheen;
            }

            // Night-side glowing city lights
            float nightMask = smoothstep(0.18, -0.25, rawNdotL);
            if (nightMask > 0.01 && urbanGlow > 0.01) {
                float broadGlow = smoothstep(0.20, 0.85, microNoise(vPlanetPos * 24.0));
                col += uCityLightColor * urbanGlow * (0.35 + 0.65 * broadGlow) * nightMask * 0.85;
            }

            // Atmospheric Rayleigh limb haze
            float fresnel = pow(1.0 - max(0.0, dot(n, V)), 3.1);
            col = mix(col, uAtmoColor, clamp(fresnel * uAtmoStrength * (0.20 + 0.80 * diff), 0.0, 0.68));

            gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
        }
    `;

    const ATMO_VS = `
        attribute vec3 position;
        attribute vec3 normal;
        uniform mat4 modelMatrix;
        uniform mat4 viewMatrix;
        uniform mat4 projectionMatrix;
        varying vec3 vNormal;
        varying vec3 vViewRelPos;
        void main() {
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vViewRelPos = wp.xyz;
            vNormal = normal;
            gl_Position = projectionMatrix * viewMatrix * wp;
        }
    `;

    const ATMO_FS = `
        precision mediump float;
        uniform vec3 uAtmoColor;
        uniform vec3 uLightDir;
        uniform vec3 uCamRelPos;
        uniform float uOpacity;
        uniform float uTime;
        varying vec3 vNormal;
        varying vec3 vViewRelPos;
        void main() {
            vec3 n = normalize(vNormal);
            vec3 v = normalize(uCamRelPos - vViewRelPos);
            float ndotl = dot(n, normalize(uLightDir));
            float rim = pow(1.0 - max(0.0, dot(n, v)), 2.5);
            float sun = 0.18 + 0.82 * smoothstep(-0.18, 0.65, ndotl);
            float finalAlpha = clamp(rim * sun * uOpacity, 0.0, 0.90);
            gl_FragColor = vec4(uAtmoColor * 1.15, finalAlpha);
        }
    `;

    const CLOUD_VS = `
        attribute vec3 position;
        attribute vec3 normal;
        uniform mat4 modelMatrix;
        uniform mat4 viewMatrix;
        uniform mat4 projectionMatrix;
        varying vec3 vNormal;
        varying vec3 vUnitPos;
        void main() {
            vUnitPos = normalize(position);
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vNormal = normalize(mat3(modelMatrix) * normal);
            gl_Position = projectionMatrix * viewMatrix * wp;
        }
    `;

    const CLOUD_FS = `
        precision mediump float;
        uniform vec3 uLightDir;
        uniform vec3 uCloudColor;
        uniform float uOpacity;
        uniform float uTime;
        varying vec3 vNormal;
        varying vec3 vUnitPos;

        float h31(vec3 p) {
            p = fract(p * 0.3183099 + vec3(0.13, 0.27, 0.41));
            p *= 17.0;
            return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
        }

        float n3(vec3 p) {
            vec3 i = floor(p);
            vec3 f = fract(p);
            f = f * f * (3.0 - 2.0 * f);
            return mix(
                mix(mix(h31(i), h31(i + vec3(1,0,0)), f.x), mix(h31(i + vec3(0,1,0)), h31(i + vec3(1,1,0)), f.x), f.y),
                mix(mix(h31(i + vec3(0,0,1)), h31(i + vec3(1,0,1)), f.x), mix(h31(i + vec3(0,1,1)), h31(i + vec3(1,1,1)), f.x), f.y),
                f.z
            );
        }

        void main() {
            if (uOpacity <= 0.01) discard;
            vec3 p = vUnitPos * 3.6 + vec3(uTime * 0.012, 0.0, -uTime * 0.008);
            float f = 0.55 * n3(p) + 0.28 * n3(p * 2.3 + 4.1) + 0.17 * n3(p * 5.1 - 2.3);
            // Cyclonic latitude banding
            float band = 0.08 * cos(vUnitPos.y * 9.0 + f * 3.0);
            float wisp = smoothstep(0.49, 0.76, f + band);
            if (wisp < 0.02) discard;

            float sun = 0.16 + 0.84 * max(0.0, dot(normalize(vNormal), normalize(uLightDir)));
            gl_FragColor = vec4(uCloudColor * sun, wisp * uOpacity);
        }
    `;

    function createSphereGeometry(radius = 1.0, segU = 44, segV = 28) {
        const verts = [];
        const norms = [];
        const indices = [];
        for (let iv = 0; iv <= segV; iv++) {
            const v = iv / segV;
            const phi = v * Math.PI;
            for (let iu = 0; iu <= segU; iu++) {
                const u = iu / segU;
                const theta = u * Math.PI * 2.0;
                const nx = -Math.cos(theta) * Math.sin(phi);
                const ny = Math.cos(phi);
                const nz = Math.sin(theta) * Math.sin(phi);
                verts.push(nx * radius, ny * radius, nz * radius);
                norms.push(nx, ny, nz);
            }
        }
        for (let iv = 0; iv < segV; iv++) {
            for (let iu = 0; iu < segU; iu++) {
                const a = iv * (segU + 1) + iu;
                const b = a + segU + 1;
                indices.push(a, b, a + 1, b, b + 1, a + 1);
            }
        }
        const geom = new THREE.BufferGeometry();
        geom.setAttribute('position', new Float32Array(verts), 3);
        geom.setAttribute('normal', new Float32Array(norms), 3);
        geom.setIndex(new Uint16Array(indices));
        return geom;
    }

    class PlanetLODManager {
        constructor() {
            this.patchCache = new Map();
            this.activePatches = [];
            this.sharedIndex = this._buildPatchIndices();
            this.stateSignature = '';
            this.frameTick = 0;
            this.settlementVecs = [];

            this.terrainMaterial = new THREE.ShaderMaterial({
                vertexShader: TERRAIN_VS,
                fragmentShader: TERRAIN_FS,
                uniforms: {
                    uLightDir: { value: new THREE.Vector3(-0.58, 0.32, 0.75) },
                    uCamRelPos: { value: new THREE.Vector3(0, 0, 2.5) },
                    uFloatingOrigin: { value: new THREE.Vector3(0, 0, 0) },
                    uAtmoColor: { value: new THREE.Color(0.28, 0.58, 0.95) },
                    uSpecColor: { value: new THREE.Color(0.88, 0.94, 1.0) },
                    uCityLightColor: { value: new THREE.Color(1.0, 0.78, 0.34) },
                    uAtmoStrength: { value: 0.48 },
                    uAmbient: { value: 0.13 },
                    uTime: { value: 0.0 },
                },
            });

            this.atmoMaterial = new THREE.ShaderMaterial({
                vertexShader: ATMO_VS,
                fragmentShader: ATMO_FS,
                uniforms: {
                    uAtmoColor: { value: new THREE.Color(0.28, 0.62, 0.98) },
                    uLightDir: { value: new THREE.Vector3(-0.58, 0.32, 0.75) },
                    uCamRelPos: { value: new THREE.Vector3(0, 0, 2.5) },
                    uOpacity: { value: 0.52 },
                    uTime: { value: 0.0 },
                },
                transparent: true,
                depthWrite: false,
                cullFace: true,
                blending: 'additive',
            });

            this.cloudMaterial = new THREE.ShaderMaterial({
                vertexShader: CLOUD_VS,
                fragmentShader: CLOUD_FS,
                uniforms: {
                    uLightDir: { value: new THREE.Vector3(-0.58, 0.32, 0.75) },
                    uCloudColor: { value: new THREE.Color(0.96, 0.98, 1.0) },
                    uOpacity: { value: 0.34 },
                    uTime: { value: 0.0 },
                },
                transparent: true,
                depthWrite: false,
                cullFace: true,
            });

            this.cloudMesh = new THREE.Mesh(createSphereGeometry(1.015, 48, 30), this.cloudMaterial);
            this.atmoMesh = new THREE.Mesh(createSphereGeometry(1.036, 44, 28), this.atmoMaterial);
        }

        _buildPatchIndices() {
            const idx = [];
            for (let y = 0; y < GRID_N - 1; y++) {
                for (let x = 0; x < GRID_N - 1; x++) {
                    const a = y * GRID_N + x;
                    const b = a + 1;
                    const c = a + GRID_N;
                    const d = c + 1;
                    idx.push(a, b, c, b, d, c);
                }
            }
            const skirtBase = GRID_N * GRID_N;
            for (let x = 0; x < GRID_N - 1; x++) {
                const a = x, b = x + 1;
                const sa = skirtBase + x, sb = skirtBase + x + 1;
                idx.push(a, b, sa, b, sb, sa);
            }
            const sBot = skirtBase + GRID_N;
            for (let x = 0; x < GRID_N - 1; x++) {
                const a = (GRID_N - 1) * GRID_N + x, b = a + 1;
                const sa = sBot + x, sb = sBot + x + 1;
                idx.push(a, sa, b, b, sa, sb);
            }
            const sLeft = skirtBase + GRID_N * 2;
            for (let y = 0; y < GRID_N - 1; y++) {
                const a = y * GRID_N, b = (y + 1) * GRID_N;
                const sa = sLeft + y, sb = sLeft + y + 1;
                idx.push(a, sa, b, b, sa, sb);
            }
            const sRight = skirtBase + GRID_N * 3;
            for (let y = 0; y < GRID_N - 1; y++) {
                const a = y * GRID_N + (GRID_N - 1), b = (y + 1) * GRID_N + (GRID_N - 1);
                const sa = sRight + y, sb = sRight + y + 1;
                idx.push(a, b, sa, b, sb, sa);
            }
            return new Uint16Array(idx);
        }

        _refreshSettlementVecs(bodyParams, simState) {
            this.settlementVecs = [];
            if (!simState) return;
            if (bodyParams.bodyId === 'homeworld' && simState.cities) {
                for (const c of simState.cities) {
                    if (c.abandoned || c.flooded || c.elevation < bodyParams.seaLevel) continue;
                    const uv = TerrainMath.latLonToUnitVec(c.lat, c.lon);
                    this.settlementVecs.push({
                        x: uv.x, y: uv.y, z: uv.z,
                        radiusCos: Math.cos(0.032 + 0.040 * (c.development || 0.15)),
                        intensity: 0.45 + 0.55 * (c.development || 0.2),
                    });
                }
            } else if (simState.solar_system && simState.solar_system.colonies) {
                const col = simState.solar_system.colonies.find(x => x.body_id === bodyParams.bodyId);
                if (col && col.settlements) {
                    for (const s of col.settlements) {
                        const uv = TerrainMath.latLonToUnitVec(s.lat, s.lon);
                        this.settlementVecs.push({
                            x: uv.x, y: uv.y, z: uv.z,
                            radiusCos: Math.cos(0.038 + 0.035 * (s.development || 0.2)),
                            intensity: 0.65 + 0.35 * (s.development || 0.3),
                        });
                    }
                }
            }
        }

        _computeUrbanGlow(unitVec, isOcean) {
            if (isOcean) return 0.0;
            let glow = 0.0;
            for (let i = 0; i < this.settlementVecs.length; i++) {
                const sv = this.settlementVecs[i];
                const d = unitVec.x * sv.x + unitVec.y * sv.y + unitVec.z * sv.z;
                if (d > sv.radiusCos) {
                    const t = (d - sv.radiusCos) / Math.max(1e-5, 1.0 - sv.radiusCos);
                    glow = Math.max(glow, t * t * sv.intensity);
                }
            }
            if (this.ecumenopolisSprawl > 0.05) {
                const ave = 0.5 + 0.5 * Math.sin(unitVec.x * 58.0) * Math.cos(unitVec.z * 58.0);
                glow = Math.max(glow, this.ecumenopolisSprawl * (0.48 + 0.52 * ave));
            }
            return Math.min(1.0, glow);
        }

        _computeVertexColor(lat, lon, h, bodyParams, simState) {
            const seaLevel = bodyParams.seaLevel;
            const hasLiquid = bodyParams.hasLiquid;
            const biomass = bodyParams.biomass;
            const bodyClass = bodyParams.bodyClass || 'terrestrial';

            let r, g, b;
            if (hasLiquid && h < seaLevel) {
                const depth = Math.min(1.0, (seaLevel - h) / 0.32);
                if (bodyParams.bodyId === 'thurayya') {
                    // Molten-gold & liquid-amber seas on Planet Thurayya
                    const shelf = Math.pow(1.0 - depth, 2.2);
                    r = 0.44 + 0.48 * shelf;
                    g = 0.28 + 0.42 * shelf;
                    b = 0.04 + 0.14 * shelf;
                } else if (bodyParams.bodyId === 'jovian_titan') {
                    r = 0.06 + 0.10 * (1.0 - depth);
                    g = 0.14 + 0.22 * (1.0 - depth);
                    b = 0.20 + 0.24 * (1.0 - depth);
                } else {
                    // Deep abyssal sapphire -> turquoise continental shelf
                    const shelf = Math.pow(1.0 - depth, 2.6);
                    r = 0.03 + 0.08 * (1.0 - depth) + 0.10 * shelf;
                    g = 0.10 + 0.22 * (1.0 - depth) + 0.28 * shelf;
                    b = 0.28 + 0.34 * (1.0 - depth) + 0.18 * shelf;
                }
            } else {
                if (bodyParams.bodyId === 'thurayya') {
                    // Planet Thurayya: Gold-Everything Palette (burnished gold plains, gilded beaches, champagne peaks)
                    const gTone = Math.max(0.0, Math.min(1.0, (h - seaLevel) / 0.55));
                    r = 0.72 + 0.28 * gTone;
                    g = 0.52 + 0.38 * gTone;
                    b = 0.11 + 0.28 * gTone;
                } else if (bodyParams.bodyId === 'helios_ice_moon') {
                    const ice = Math.max(0.0, Math.min(1.0, (h - 0.25) / 0.55));
                    r = 0.62 + 0.32 * ice;
                    g = 0.78 + 0.19 * ice;
                    b = 0.88 + 0.11 * ice;
                } else if (bodyParams.bodyId === 'jovian_titan') {
                    const t = Math.max(0.0, Math.min(1.0, (h - seaLevel) / 0.50));
                    r = 0.46 + 0.26 * t;
                    g = 0.38 + 0.26 * t;
                    b = 0.24 + 0.28 * t;
                } else if (bodyIdIsRocky(bodyParams.bodyId, bodyClass)) {
                    const reg = 0.34 + 0.28 * (h - 0.28);
                    r = reg * 1.04; g = reg * 0.98; b = reg * 0.92;
                    if (bodyParams.bodyId === 'vulcan_forge') {
                        const hot = Math.max(0.0, 1.0 - (h - 0.22) * 2.4);
                        r = 0.28 + 0.62 * hot; g = 0.18 + 0.22 * hot; b = 0.14;
                    } else if (bodyParams.bodyId === 'ares_basin') {
                        r = 0.56 + 0.20 * h; g = 0.26 + 0.12 * h; b = 0.16 + 0.06 * h;
                    }
                } else {
                    // Earth-like Homeworld: coastal sand -> fertile plains/forest -> highland rock -> snow peaks
                    const aboveSea = Math.max(0.0, h - seaLevel);
                    const latAbs = Math.abs(lat) / (Math.PI * 0.5);
                    const veg = Math.min(1.0, (0.28 + biomass * 1.55) * (1.0 - 0.55 * latAbs));
                    if (aboveSea < 0.016) {
                        // Warm coastal beach / littoral zone
                        r = 0.74; g = 0.68; b = 0.50;
                    } else {
                        r = 0.55 + (0.14 - 0.55) * veg;
                        g = 0.47 + (0.52 - 0.47) * veg;
                        b = 0.33 + (0.19 - 0.33) * veg;
                    }
                }

                // Alpine rock & snow-capped ridges
                if (h > seaLevel + 0.18 && bodyParams.bodyId !== 'vulcan_forge') {
                    const m = Math.min(1.0, (h - seaLevel - 0.18) / 0.19);
                    if (bodyParams.bodyId === 'thurayya') {
                        r += (1.00 - r) * m * 0.70;
                        g += (0.91 - g) * m * 0.70;
                        b += (0.52 - b) * m * 0.70;
                    } else {
                        r += (0.90 - r) * m * 0.72;
                        g += (0.92 - g) * m * 0.72;
                        b += (0.96 - b) * m * 0.72;
                    }
                }
            }

            // Polar ice cap
            const polarDist = Math.abs(lat) / (Math.PI * 0.5);
            if (bodyParams.bodyId !== 'thurayya' && bodyParams.bodyId !== 'vulcan_forge' && polarDist > 0.75) {
                const ice = Math.min(1.0, (polarDist - 0.75) / 0.19);
                r += (0.93 - r) * ice;
                g += (0.96 - g) * ice;
                b += (0.99 - b) * ice;
            }

            // Subtle polity & PSI stress tint (plus Ecumenopolis planetary steel-grid urbanization) on Homeworld land
            if (bodyParams.bodyId === 'homeworld' && simState && simState.world_meta && simState.states) {
                const sg = simState.world_meta.state_grid;
                const gw = simState.world_meta.w;
                const gh = simState.world_meta.h;
                const gx = Math.min(gw - 1, Math.max(0, Math.floor((((lon % 1) + 1) % 1) * gw)));
                const gy = Math.min(gh - 1, Math.max(0, Math.floor((lat / Math.PI + 0.5) * gh)));
                const sid = sg[gy][gx];
                const st = simState.states[sid];
                if (st && (!hasLiquid || h >= seaLevel)) {
                    const rgb = _hexToRgbNorm(st.color);
                    const psiTint = Math.min(0.28, (st.instability || 0) * 0.20);
                    r = r * 0.88 + rgb[0] * 0.12 + psiTint * 0.35;
                    g = g * 0.88 + rgb[1] * 0.12 - psiTint * 0.12;
                    b = b * 0.88 + rgb[2] * 0.12 - psiTint * 0.12;
                }
                if ((!hasLiquid || h >= seaLevel) && this.ecumenopolisSprawl > 0.05) {
                    const gridLine = (Math.abs(Math.sin(lon * 190.0)) < 0.14 || Math.abs(Math.sin(lat * 95.0)) < 0.14) ? 1.0 : 0.0;
                    const urR = 0.28 + 0.36 * gridLine;
                    const urG = 0.33 + 0.28 * gridLine;
                    const urB = 0.41 + 0.10 * gridLine;
                    const sp = this.ecumenopolisSprawl * 0.82;
                    r = r * (1.0 - sp) + urR * sp;
                    g = g * (1.0 - sp) + urG * sp;
                    b = b * (1.0 - sp) + urB * sp;
                }
            }

            return [Math.max(0, Math.min(1, r)), Math.max(0, Math.min(1, g)), Math.max(0, Math.min(1, b))];
        }

        _buildPatch(key, faceIdx, level, u0, v0, size, bodyParams, simState) {
            const totalVerts = GRID_N * GRID_N + GRID_N * 4;
            const pos = new Float32Array(totalVerts * 3);
            const norm = new Float32Array(totalVerts * 3);
            const col = new Float32Array(totalVerts * 3);
            const meta = new Float32Array(totalVerts * 3);

            const cSphere = _cubeUVToUnitSphere(faceIdx, u0 + size * 0.5, v0 + size * 0.5);
            const cLL = TerrainMath.unitVecToLatLon(cSphere.x, cSphere.y, cSphere.z);
            const cR = TerrainMath.getRadialRadius(cLL.lat, cLL.lon, bodyParams);
            const anchor = { x: cSphere.x * cR, y: cSphere.y * cR, z: cSphere.z * cR };

            const skirtDrop = Math.max(0.0004, 0.018 / Math.pow(2, level));

            for (let iy = 0; iy < GRID_N; iy++) {
                const v = v0 + (iy / (GRID_N - 1)) * size;
                for (let ix = 0; ix < GRID_N; ix++) {
                    const u = u0 + (ix / (GRID_N - 1)) * size;
                    const sp = _cubeUVToUnitSphere(faceIdx, u, v);
                    const ll = TerrainMath.unitVecToLatLon(sp.x, sp.y, sp.z);
                    const info = TerrainMath.getSurfacePointAndNormal(ll.lat, ll.lon, bodyParams);
                    const rgb = this._computeVertexColor(ll.lat, ll.lon, info.height, bodyParams, simState);
                    const isOcean = (bodyParams.hasLiquid && info.height < bodyParams.seaLevel) ? 1.0 : 0.0;
                    const uGlow = this._computeUrbanGlow(sp, isOcean > 0.5);
                    const elevNorm = Math.max(0.0, Math.min(1.0, (info.height - bodyParams.seaLevel) / 0.45));

                    const vi = (iy * GRID_N + ix) * 3;
                    pos[vi]     = info.position.x - anchor.x;
                    pos[vi + 1] = info.position.y - anchor.y;
                    pos[vi + 2] = info.position.z - anchor.z;
                    norm[vi]     = info.normal.x;
                    norm[vi + 1] = info.normal.y;
                    norm[vi + 2] = info.normal.z;
                    col[vi]     = rgb[0];
                    col[vi + 1] = rgb[1];
                    col[vi + 2] = rgb[2];
                    meta[vi]     = isOcean;
                    meta[vi + 1] = uGlow;
                    meta[vi + 2] = elevNorm;
                }
            }

            const skirtBase = GRID_N * GRID_N;
            const copySkirt = (srcIdx, dstIdx) => {
                const s3 = srcIdx * 3, d3 = dstIdx * 3;
                const vx = pos[s3] + anchor.x, vy = pos[s3 + 1] + anchor.y, vz = pos[s3 + 2] + anchor.z;
                const len = Math.hypot(vx, vy, vz) || 1.0;
                pos[d3]     = pos[s3]     - (vx / len) * skirtDrop;
                pos[d3 + 1] = pos[s3 + 1] - (vy / len) * skirtDrop;
                pos[d3 + 2] = pos[s3 + 2] - (vz / len) * skirtDrop;
                norm[d3] = norm[s3]; norm[d3 + 1] = norm[s3 + 1]; norm[d3 + 2] = norm[s3 + 2];
                col[d3]  = col[s3];  col[d3 + 1]  = col[s3 + 1];  col[d3 + 2]  = col[s3 + 2];
                meta[d3] = meta[s3]; meta[d3 + 1] = meta[s3 + 1]; meta[d3 + 2] = meta[s3 + 2];
            };
            for (let i = 0; i < GRID_N; i++) {
                copySkirt(i, skirtBase + i);
                copySkirt((GRID_N - 1) * GRID_N + i, skirtBase + GRID_N + i);
                copySkirt(i * GRID_N, skirtBase + GRID_N * 2 + i);
                copySkirt(i * GRID_N + (GRID_N - 1), skirtBase + GRID_N * 3 + i);
            }

            const geom = new THREE.BufferGeometry();
            geom.setAttribute('position', pos, 3);
            geom.setAttribute('normal', norm, 3);
            geom.setAttribute('color', col, 3);
            geom.setAttribute('meta', meta, 3);
            geom.setIndex(this.sharedIndex);

            const mesh = new THREE.Mesh(geom, this.terrainMaterial);
            return { key, mesh, anchor, lastUsed: this.frameTick };
        }

        _evictIfNeeded() {
            if (this.patchCache.size <= MAX_CACHED_PATCHES) return;
            let oldestKey = null;
            let oldestTick = Infinity;
            for (const [k, entry] of this.patchCache.entries()) {
                if (entry.lastUsed < oldestTick) {
                    oldestTick = entry.lastUsed;
                    oldestKey = k;
                }
            }
            if (oldestKey) {
                this.patchCache.get(oldestKey).mesh.geometry.dispose();
                this.patchCache.delete(oldestKey);
            }
        }

        update(scene, cameraWorldPos, floatingOrigin, bodyParams, simState, timeSec = 0.0, altitude = 1.5) {
            this.frameTick++;

            const colCount = (simState && simState.solar_system && simState.solar_system.colonies)
                ? simState.solar_system.colonies.length : 0;
            const ecuInfo = (bodyParams.bodyId === 'homeworld' && simState && simState.ecumenopolis)
                ? simState.ecumenopolis : null;
            this.ecumenopolisActive = Boolean(ecuInfo && ecuInfo.active);
            this.ecumenopolisSprawl = ecuInfo ? (ecuInfo.sprawl_coverage || 0.0) : 0.0;
            const sig = `${bodyParams.bodyId}|${Math.round(bodyParams.seaLevel * 40)}|${Math.round(bodyParams.biomass * 25)}|${Math.round(bodyParams.temperatureK / 5)}|${colCount}|${this.ecumenopolisActive ? 1 : 0}|${Math.round(this.ecumenopolisSprawl * 8)}`;
            if (sig !== this.stateSignature) {
                this.stateSignature = sig;
                this._refreshSettlementVecs(bodyParams, simState);
                for (const entry of this.patchCache.values()) {
                    entry.mesh.geometry.dispose();
                }
                this.patchCache.clear();
            }

            const camRelX = cameraWorldPos.x - floatingOrigin.x;
            const camRelY = cameraWorldPos.y - floatingOrigin.y;
            const camRelZ = cameraWorldPos.z - floatingOrigin.z;

            // Update atmosphere, specular & city-light uniforms
            const pres = bodyParams.bodyId === 'homeworld'
                ? Math.max(0.75, bodyParams.pressureAtm || 0.75)
                : (bodyParams.pressureAtm || 0.0);
            const isThurayya = bodyParams.bodyId === 'thurayya';
            const atmoCol = isThurayya
                ? new THREE.Color(0.98, 0.78, 0.20)
                : (bodyParams.bodyId === 'ares_basin'
                    ? new THREE.Color(0.86, 0.46, 0.24)
                    : (bodyParams.bodyId === 'jovian_titan'
                        ? new THREE.Color(0.88, 0.65, 0.28)
                        : new THREE.Color(0.26, 0.60, 0.98)));

            this.terrainMaterial.uniforms.uCamRelPos.value.set(camRelX, camRelY, camRelZ);
            this.terrainMaterial.uniforms.uFloatingOrigin.value.set(floatingOrigin.x, floatingOrigin.y, floatingOrigin.z);
            this.terrainMaterial.uniforms.uAtmoColor.value = atmoCol;
            this.terrainMaterial.uniforms.uSpecColor.value = isThurayya
                ? new THREE.Color(1.0, 0.88, 0.35)
                : new THREE.Color(0.88, 0.95, 1.0);
            this.terrainMaterial.uniforms.uCityLightColor.value = isThurayya
                ? new THREE.Color(1.0, 0.92, 0.48)
                : new THREE.Color(1.0, 0.76, 0.32);
            this.terrainMaterial.uniforms.uAtmoStrength.value = Math.min(0.88, pres * 0.56);
            this.terrainMaterial.uniforms.uTime.value = timeSec;

            this.atmoMaterial.uniforms.uAtmoColor.value = atmoCol;
            this.atmoMaterial.uniforms.uCamRelPos.value.set(camRelX, camRelY, camRelZ);
            this.atmoMaterial.uniforms.uOpacity.value = Math.min(0.68, pres * 0.48);
            this.atmoMaterial.uniforms.uTime.value = timeSec;
            this.atmoMesh.visible = pres > 0.04;
            this.atmoMesh.matrixWorld.identity();
            this.atmoMesh.matrixWorld.elements[12] = -floatingOrigin.x;
            this.atmoMesh.matrixWorld.elements[13] = -floatingOrigin.y;
            this.atmoMesh.matrixWorld.elements[14] = -floatingOrigin.z;

            // Animated cloud layer (fades cleanly below alt 0.24 so close-up buildings stay crisp)
            const cloudFade = Math.max(0.0, Math.min(1.0, (altitude - 0.14) / 0.18));
            const hasClouds = pres >= 0.15 && bodyParams.bodyId !== 'vulcan_forge';
            this.cloudMaterial.uniforms.uTime.value = timeSec;
            this.cloudMaterial.uniforms.uCloudColor.value = isThurayya
                ? new THREE.Color(1.0, 0.88, 0.45)
                : (bodyParams.bodyId === 'ares_basin'
                    ? new THREE.Color(0.92, 0.68, 0.48)
                    : new THREE.Color(0.96, 0.98, 1.0));
            this.cloudMaterial.uniforms.uOpacity.value = hasClouds ? (Math.min(0.38, 0.16 + pres * 0.18) * cloudFade) : 0.0;
            this.cloudMesh.visible = hasClouds && cloudFade > 0.02;
            this.cloudMesh.matrixWorld.identity();
            this.cloudMesh.matrixWorld.elements[12] = -floatingOrigin.x;
            this.cloudMesh.matrixWorld.elements[13] = -floatingOrigin.y;
            this.cloudMesh.matrixWorld.elements[14] = -floatingOrigin.z;

            // Quadtree LOD selection across 6 cube-sphere faces
            const selectedLeaves = [];
            const camLen = cameraWorldPos.length() || 1.0;
            const camDirX = cameraWorldPos.x / camLen;
            const camDirY = cameraWorldPos.y / camLen;
            const camDirZ = cameraWorldPos.z / camLen;
            const splitRatio = 1.62;

            const visit = (faceIdx, level, u0, v0, size) => {
                const centerSp = _cubeUVToUnitSphere(faceIdx, u0 + size * 0.5, v0 + size * 0.5);
                const dx = cameraWorldPos.x - centerSp.x;
                const dy = cameraWorldPos.y - centerSp.y;
                const dz = cameraWorldPos.z - centerSp.z;
                const dist = Math.hypot(dx, dy, dz);

                if (level >= 3) {
                    const dotCam = camDirX * centerSp.x + camDirY * centerSp.y + camDirZ * centerSp.z;
                    if (dotCam < -0.35 && camLen > 1.08) {
                        return;
                    }
                }

                const patchWorldSize = size * 1.15;
                if (level < MAX_LOD_LEVEL && (patchWorldSize / Math.max(1e-4, dist)) > splitRatio && selectedLeaves.length < 135) {
                    const half = size * 0.5;
                    visit(faceIdx, level + 1, u0, v0, half);
                    visit(faceIdx, level + 1, u0 + half, v0, half);
                    visit(faceIdx, level + 1, u0, v0 + half, half);
                    visit(faceIdx, level + 1, u0 + half, v0 + half, half);
                } else {
                    selectedLeaves.push({ faceIdx, level, u0, v0, size });
                }
            };

            for (let f = 0; f < 6; f++) {
                visit(f, 0, -1.0, -1.0, 2.0);
            }

            for (const p of this.activePatches) scene.remove(p.mesh);
            this.activePatches = [];

            for (const leaf of selectedLeaves) {
                const key = `${leaf.faceIdx}_${leaf.level}_${leaf.u0.toFixed(5)}_${leaf.v0.toFixed(5)}`;
                let entry = this.patchCache.get(key);
                if (!entry) {
                    entry = this._buildPatch(key, leaf.faceIdx, leaf.level, leaf.u0, leaf.v0, leaf.size, bodyParams, simState);
                    this.patchCache.set(key, entry);
                    this._evictIfNeeded();
                }
                entry.lastUsed = this.frameTick;
                entry.mesh.matrixWorld.identity();
                entry.mesh.matrixWorld.elements[12] = entry.anchor.x - floatingOrigin.x;
                entry.mesh.matrixWorld.elements[13] = entry.anchor.y - floatingOrigin.y;
                entry.mesh.matrixWorld.elements[14] = entry.anchor.z - floatingOrigin.z;
                scene.add(entry.mesh);
                this.activePatches.push(entry);
            }

            if (this.cloudMesh.visible) scene.add(this.cloudMesh);
            else scene.remove(this.cloudMesh);

            if (this.atmoMesh.visible) scene.add(this.atmoMesh);
            else scene.remove(this.atmoMesh);

            return {
                activePatches: this.activePatches.length,
                maxLevel: selectedLeaves.reduce((m, l) => Math.max(m, l.level), 0),
                cachedPatches: this.patchCache.size,
            };
        }
    }

    function bodyIdIsRocky(bodyId, bodyClass) {
        if (!bodyId || bodyId === 'homeworld') return false;
        return bodyClass !== 'gas_giant' && bodyClass !== 'ice_giant';
    }

    global.PlanetLODManager = PlanetLODManager;
})(window);
