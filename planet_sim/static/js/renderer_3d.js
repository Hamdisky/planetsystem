/**
 * planet_sim/static/js/renderer_3d.js
 * 100% Offline Multi-Scale WebGL Planetary Surface Renderer (with 2D Canvas Fallback).
 *
 * Features:
 *  - Shining, Twinkling Multi-Spectral 3D Starfield + Galactic Band
 *  - Planet-Centered Spin-on-Axis Camera (the active planet stays dead-center at (0,0,0)
 *    and spins cleanly around its polar axis in globe view, never around a binary barycenter,
 *    blending smoothly to surface-point floating-origin only when zooming into a settlement!)
 *  - `PlanetLODManager` (Cube-Sphere Quadtree LOD + specular seas + city lights + cloud layer)
 *  - `SurfacePropsManager` (Visible 3D building skylines & domes on EVERY settlement)
 *  - Orbiting Binary Companion World & Active Space/Asteroid Freighters in background sky
 */

class PlanetRenderer3D {
    constructor(canvas) {
        this.canvas = canvas;
        this.renderer = new THREE.WebGLRenderer({ canvas });
        this.webglReady = this.renderer.available;

        this.scene = new THREE.Scene();
        this.camera = new THREE.PerspectiveCamera(44, 1.5, 0.0002, 55.0);

        this.lod = this.webglReady ? new PlanetLODManager() : null;
        this.props = this.webglReady ? new SurfacePropsManager() : null;
        this.starfieldMesh = null;
        this.companionMesh = null;
        this.spaceCargoMesh = null;

        if (this.webglReady) {
            this.renderer.gl.clearColor(0.008, 0.012, 0.025, 1.0);
            this._initStarfield();
            this._initBinaryCompanionAndCargo();
        }

        // Active body & smooth camera spherical state
        this.activeBodyId = 'homeworld';
        this.focusLat = 0.16;
        this.focusLon = 0.25;
        this.altitude = 1.65;       // Distance above surface in planet radii R (2.8 -> 0.004)
        this.targetLat = 0.16;
        this.targetLon = 0.25;
        this.targetAlt = 1.65;

        this.isDragging = false;
        this.wasDragged = false;
        this.lastMouseX = 0;
        this.lastMouseY = 0;
        this.lastState = null;
        this.startTime = performance.now();

        this._bindEvents();
    }

    _bindEvents() {
        const c = this.canvas;
        if (!c) return;

        c.addEventListener('mousedown', (e) => {
            this.isDragging = true;
            this.wasDragged = false;
            this.lastMouseX = e.clientX;
            this.lastMouseY = e.clientY;
        });

        window.addEventListener('mousemove', (e) => {
            if (window.app && window.app.renderer3D !== this) return;
            if (!this.isDragging) return;
            const dx = e.clientX - this.lastMouseX;
            const dy = e.clientY - this.lastMouseY;
            if (Math.hypot(dx, dy) > 2) this.wasDragged = true;
            this.lastMouseX = e.clientX;
            this.lastMouseY = e.clientY;

            const panScale = Math.max(0.00008, Math.min(0.0042, this.altitude * 0.0022));
            this.targetLon = (this.targetLon - dx * panScale * 0.45 + 1.0) % 1.0;
            this.targetLat = Math.max(-1.38, Math.min(1.38, this.targetLat + dy * panScale));
        });

        window.addEventListener('mouseup', () => {
            if (window.app && window.app.renderer3D !== this) return;
            this.isDragging = false;
        });

        c.addEventListener('wheel', (e) => {
            e.preventDefault();
            const factor = e.deltaY < 0 ? 0.78 : 1.28;
            this.targetAlt = Math.max(0.0038, Math.min(3.2, this.targetAlt * factor));
        }, { passive: false });

        c.addEventListener('click', () => {
            if (this.wasDragged || !this.lastState || !this.props) return;
            const bodyParams = this._buildBodyParams(this.lastState);
            const settlements = this.props.getActiveSettlements(this.lastState, bodyParams);
            if (!settlements.length) return;

            const fVec = TerrainMath.latLonToUnitVec(this.focusLat, this.focusLon);
            let bestSettlement = null;
            let bestDot = 0.80;
            for (const s of settlements) {
                const cVec = TerrainMath.latLonToUnitVec(s.lat, s.lon);
                const dot = fVec.x * cVec.x + fVec.y * cVec.y + fVec.z * cVec.z;
                if (dot > bestDot && Math.abs(s.lat - this.focusLat) + Math.abs(s.lon - this.focusLon) > 0.012) {
                    bestDot = dot;
                    bestSettlement = s;
                }
            }
            if (bestSettlement && this.altitude > 0.14) {
                this.focusOnLatLon(bestSettlement.lat, bestSettlement.lon, 0.075);
            }
        });
    }

    setActiveBody(bodyId) {
        this.activeBodyId = bodyId || 'homeworld';
        if (this.lod) this.lod.stateSignature = '';
        if (this.props) {
            this.props.lastKey = '';
            this.props.lastGlobalKey = '';
            this.props.lastTradeKey = '';
        }
        this.focusLat = 0.16;
        this.targetLat = 0.16;
        this.targetAlt = 1.55;
    }

    focusOnLatLon(lat, lon, targetAlt = 0.075) {
        this.targetLat = Math.max(-1.38, Math.min(1.38, lat));
        this.targetLon = ((lon % 1.0) + 1.0) % 1.0;
        this.targetAlt = Math.max(0.0038, Math.min(3.2, targetAlt));
    }

    resetOrbit() {
        this.targetLat = 0.15;
        this.targetAlt = 1.65;
    }

    _initStarfield() {
        // 2,200 multi-spectral shining & twinkling stars baked into 1 static sky mesh
        const STAR_COUNT = 2200;
        const SKY_R = 26.0;
        const pos = new Float32Array(STAR_COUNT * 4 * 3);
        const col = new Float32Array(STAR_COUNT * 4 * 3);
        const meta = new Float32Array(STAR_COUNT * 4 * 3); // (u, v, twinkleSeed)
        const idx = new Uint16Array(STAR_COUNT * 6);

        let seed = 918273;
        const rand = () => {
            seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
            return seed / 4294967296.0;
        };

        const palettes = [
            [0.68, 0.82, 1.00], // O/B blue-white giant
            [0.92, 0.96, 1.00], // A pure white
            [1.00, 0.96, 0.86], // F/G solar cream
            [1.00, 0.84, 0.58], // K golden star
            [1.00, 0.68, 0.48], // M warm amber
            [0.82, 0.72, 1.00], // Violet binary
        ];

        for (let i = 0; i < STAR_COUNT; i++) {
            // Concentrate ~35% of stars gently along a tilted galactic band for realism
            let u = rand() * 2.0 - 1.0;
            if (i % 3 === 0) {
                u = (rand() - 0.5) * 0.34;
            }
            const theta = rand() * Math.PI * 2.0;
            const s = Math.sqrt(Math.max(0.0, 1.0 - u * u));
            // Tilt galactic plane by 28 deg
            const rawX = s * Math.cos(theta);
            const rawY = u;
            const rawZ = s * Math.sin(theta);
            const tilt = 0.48;
            const dx = rawX;
            const dy = rawY * Math.cos(tilt) - rawZ * Math.sin(tilt);
            const dz = rawY * Math.sin(tilt) + rawZ * Math.cos(tilt);

            // Tangent quad basis on sky sphere
            let tx = -dz, ty = 0.0, tz = dx;
            let tLen = Math.hypot(tx, ty, tz);
            if (tLen < 1e-4) { tx = 1; ty = 0; tz = 0; tLen = 1; }
            tx /= tLen; ty /= tLen; tz /= tLen;
            const bx = dy * tz - dz * ty;
            const by = dz * tx - dx * tz;
            const bz = dx * ty - dy * tx;

            const magRoll = rand();
            const isBeaconStar = magRoll > 0.94;
            const starSize = isBeaconStar ? (0.11 + rand() * 0.09) : (0.036 + Math.pow(magRoll, 2.0) * 0.055);
            const pal = palettes[Math.floor(rand() * palettes.length)];
            const bright = isBeaconStar ? 1.25 : (0.48 + 0.52 * magRoll);
            const phase = rand() * 6.28318;
            const freq = 1.2 + rand() * 3.8;

            const cx = dx * SKY_R, cy = dy * SKY_R, cz = dz * SKY_R;
            const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
            for (let c = 0; c < 4; c++) {
                const vi = (i * 4 + c) * 3;
                const cu = corners[c][0], cv = corners[c][1];
                pos[vi]     = cx + (tx * cu + bx * cv) * starSize;
                pos[vi + 1] = cy + (ty * cu + by * cv) * starSize;
                pos[vi + 2] = cz + (tz * cu + bz * cv) * starSize;
                col[vi]     = Math.min(1.0, pal[0] * bright);
                col[vi + 1] = Math.min(1.0, pal[1] * bright);
                col[vi + 2] = Math.min(1.0, pal[2] * bright);
                meta[vi]     = cu;
                meta[vi + 1] = cv;
                meta[vi + 2] = phase + Math.floor(freq * 10.0) * 10.0 + (isBeaconStar ? 1000.0 : 0.0);
            }
            const ii = i * 6;
            const b = i * 4;
            idx[ii] = b; idx[ii + 1] = b + 1; idx[ii + 2] = b + 2;
            idx[ii + 3] = b; idx[ii + 4] = b + 2; idx[ii + 5] = b + 3;
        }

        const geom = new THREE.BufferGeometry();
        geom.setAttribute('position', pos, 3);
        geom.setAttribute('color', col, 3);
        geom.setAttribute('normal', meta, 3);
        geom.setIndex(idx);

        const mat = new THREE.ShaderMaterial({
            vertexShader: `
                attribute vec3 position;
                attribute vec3 color;
                attribute vec3 normal;
                uniform mat4 modelMatrix;
                uniform mat4 viewMatrix;
                uniform mat4 projectionMatrix;
                varying vec3 vColor;
                varying vec3 vStarMeta;
                void main() {
                    vColor = color;
                    vStarMeta = normal;
                    gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0);
                }
            `,
            fragmentShader: `
                precision mediump float;
                uniform float uTime;
                varying vec3 vColor;
                varying vec3 vStarMeta;
                void main() {
                    vec2 uv = vStarMeta.xy;
                    float r = length(uv);
                    if (r > 1.0) discard;

                    float rawCode = vStarMeta.z;
                    float isBright = step(900.0, rawCode);
                    float rem = rawCode - isBright * 1000.0;
                    float freq = floor(rem / 10.0) * 0.1;
                    float phase = rem - floor(rem / 10.0) * 10.0;

                    float tw = 0.64 + 0.36 * sin(uTime * freq + phase) * cos(uTime * freq * 0.53 + phase * 1.9);
                    float core = exp(-r * r * 5.2);
                    // Crisp 4-point starlight diffraction cross on bright stars
                    float spikes = isBright * (exp(-abs(uv.x) * 10.0) * exp(-r * 2.2) + exp(-abs(uv.y) * 10.0) * exp(-r * 2.2)) * 0.65;
                    float alpha = clamp((core + spikes) * tw, 0.0, 1.0);
                    gl_FragColor = vec4(vColor * (1.0 + 0.45 * core), alpha);
                }
            `,
            uniforms: {
                uTime: { value: 0.0 },
            },
            transparent: true,
            depthWrite: false,
            cullFace: false,
            blending: 'additive',
        });

        this.starfieldMesh = new THREE.Mesh(geom, mat);
    }

    _initBinaryCompanionAndCargo() {
        const verts = [], norms = [], cols = [], idx = [];
        const segU = 28, segV = 18;
        for (let iv = 0; iv <= segV; iv++) {
            const phi = (iv / segV) * Math.PI;
            for (let iu = 0; iu <= segU; iu++) {
                const theta = (iu / segU) * Math.PI * 2.0;
                const nx = -Math.cos(theta) * Math.sin(phi);
                const ny = Math.cos(phi);
                const nz = Math.sin(theta) * Math.sin(phi);
                verts.push(nx * 0.36, ny * 0.36, nz * 0.36);
                norms.push(nx, ny, nz);
                cols.push(1, 1, 1);
            }
        }
        for (let iv = 0; iv < segV; iv++) {
            for (let iu = 0; iu < segU; iu++) {
                const a = iv * (segU + 1) + iu;
                const b = a + segU + 1;
                idx.push(a, b, a + 1, b, b + 1, a + 1);
            }
        }
        const geom = new THREE.BufferGeometry();
        geom.setAttribute('position', new Float32Array(verts), 3);
        geom.setAttribute('normal', new Float32Array(norms), 3);
        geom.setAttribute('color', new Float32Array(cols), 3);
        geom.setIndex(new Uint16Array(idx));

        const mat = new THREE.ShaderMaterial({
            vertexShader: `
                attribute vec3 position;
                attribute vec3 normal;
                uniform mat4 modelMatrix;
                uniform mat4 viewMatrix;
                uniform mat4 projectionMatrix;
                varying vec3 vNormal;
                void main() {
                    vNormal = normal;
                    gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0);
                }
            `,
            fragmentShader: `
                precision mediump float;
                uniform vec3 uLightDir;
                uniform vec3 uTint;
                varying vec3 vNormal;
                void main() {
                    vec3 n = normalize(vNormal);
                    float rawNdotL = dot(n, normalize(uLightDir));
                    float d = max(0.08, rawNdotL);
                    float rim = pow(1.0 - abs(n.z), 2.5) * 0.25;
                    vec3 col = uTint * d + uTint * rim;
                    gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
                }
            `,
            uniforms: {
                uLightDir: { value: new THREE.Vector3(-0.58, 0.32, 0.75) },
                uTint: { value: new THREE.Color(0.96, 0.76, 0.20) },
            },
        });
        this.companionMesh = new THREE.Mesh(geom, mat);

        const cGeom = new THREE.BufferGeometry();
        const s = 0.022;
        cGeom.setAttribute('position', new Float32Array([
            -s, -s, s,  s, -s, s,  0, s * 1.5, 0,
            s, -s, s,  0, -s, -s,  0, s * 1.5, 0,
            0, -s, -s, -s, -s, s,  0, s * 1.5, 0,
        ]), 3);
        cGeom.setAttribute('normal', new Float32Array([
            0,0.4,0.8, 0,0.4,0.8, 0,0.4,0.8,
            0.8,0.4,0, 0.8,0.4,0, 0.8,0.4,0,
            -0.8,0.4,0, -0.8,0.4,0, -0.8,0.4,0,
        ]), 3);
        cGeom.setAttribute('color', new Float32Array(9 * 3).fill(1.0), 3);
        cGeom.setIndex(new Uint16Array([0,1,2, 3,4,5, 6,7,8]));
        this.spaceCargoMesh = new THREE.InstancedMesh(cGeom, this.props.matBuilding, 24);
    }

    _buildBodyParams(state) {
        if (this.activeBodyId !== 'homeworld' && state.solar_system && state.solar_system.bodies) {
            const b = state.solar_system.bodies.find(x => x.body_id === this.activeBodyId);
            if (b) {
                const isThurayya = b.body_id === 'thurayya';
                const isTitan = b.body_id === 'jovian_titan';
                return {
                    bodyId: b.body_id,
                    bodyClass: b.body_class,
                    seed: isThurayya ? 777 : 1337,
                    seaLevel: isThurayya ? 0.33 : (isTitan ? 0.38 : 0.35),
                    hasLiquid: isThurayya || isTitan,
                    biomass: 0.0,
                    temperatureK: isThurayya ? 286.0 : (b.body_id === 'vulcan_forge' ? 420.0 : 140.0),
                    pressureAtm: isThurayya ? 0.65 : (isTitan ? 1.25 : (b.body_id === 'ares_basin' ? 0.16 : 0.02)),
                    reliefAmp: 0.052,
                };
            }
        }
        return {
            bodyId: 'homeworld',
            bodyClass: 'terrestrial',
            seed: 42,
            seaLevel: state.planetary.sea_level,
            hasLiquid: true,
            biomass: (state.planetary.biomass_pct || 0) / 100.0,
            temperatureK: state.planetary.temperature_k || 215.0,
            pressureAtm: state.planetary.pressure_atm || 0.08,
            reliefAmp: 0.045,
            elevGrid: state.world_meta ? state.world_meta.elevation : null,
            gridW: state.world_meta ? state.world_meta.w : 0,
            gridH: state.world_meta ? state.world_meta.h : 0,
        };
    }

    _getAltitudeBand(alt) {
        if (alt > 0.45) return 'ORBITAL';
        if (alt > 0.14) return 'REGIONAL';
        if (alt > 0.032) return 'CITY / DISTRICT';
        return 'GROUND / STREET';
    }

    render(state) {
        if (!state || !state.world_meta) return;
        this.lastState = state;
        const w = this.canvas.width;
        const h = this.canvas.height;
        if (w === 0 || h === 0) return;

        if (!this.webglReady) {
            this._renderFallback2D(state, w, h);
            return;
        }

        // Smooth camera interpolation
        this.focusLat += (this.targetLat - this.focusLat) * 0.14;
        let dLon = this.targetLon - this.focusLon;
        if (dLon > 0.5) dLon -= 1.0;
        if (dLon < -0.5) dLon += 1.0;
        this.focusLon = (this.focusLon + dLon * 0.14 + 1.0) % 1.0;
        this.altitude += (this.targetAlt - this.altitude) * 0.14;

        // Spin cleanly around the planet's polar axis at orbital altitudes (never orbiting binary barycenter!)
        if (!this.isDragging && this.altitude > 0.65) {
            const rotRate = state.running ? 0.00055 * Math.min(2.2, 0.5 + state.speed / 8.0) : 0.00022;
            this.targetLon = (this.targetLon + rotRate) % 1.0;
            this.focusLon = (this.focusLon + rotRate) % 1.0;
        }

        const bodyParams = this._buildBodyParams(state);
        const surfInfo = TerrainMath.getSurfacePointAndNormal(this.focusLat, this.focusLon, bodyParams);
        const surfPos = new THREE.Vector3(surfInfo.position.x, surfInfo.position.y, surfInfo.position.z);
        const upVec = new THREE.Vector3(surfInfo.up.x, surfInfo.up.y, surfInfo.up.z).normalize();

        const polarY = new THREE.Vector3(0, 1, 0);
        const east = new THREE.Vector3().crossVectors(polarY, upVec);
        if (east.length() < 1e-4) east.set(1, 0, 0);
        east.normalize();
        const north = new THREE.Vector3().crossVectors(upVec, east).normalize();

        // Planet-Centered Camera at Orbital/Regional Altitudes -> Smooth Surface Focus at City/Street Zoom!
        // surfaceBlend == 0 in orbital globe view: camera target is strictly planet center (0,0,0) and up is polarY (0,1,0)!
        const surfaceBlend = Math.max(0.0, Math.min(1.0, (0.28 - this.altitude) / 0.20));
        const streetTiltBlend = Math.max(0.0, Math.min(1.0, (0.11 - this.altitude) / 0.09));

        const orbitalCamPos = upVec.clone().multiplyScalar(1.0 + this.altitude);
        const closeCamPos = surfPos.clone()
            .add(upVec.clone().multiplyScalar(this.altitude))
            .sub(north.clone().multiplyScalar(streetTiltBlend * this.altitude * 0.92));

        const camWorldPos = orbitalCamPos.clone().lerp(closeCamPos, surfaceBlend);

        // Floating origin stays at (0,0,0) in orbital view, shifting smoothly to surfPos near surface
        const floatingOrigin = new THREE.Vector3(0, 0, 0).lerp(surfPos, surfaceBlend);

        // World target point: strictly planet center (0,0,0) in orbital view, blending to surfPos + lookAhead near ground
        const closeTargetWorld = surfPos.clone().add(north.clone().multiplyScalar(streetTiltBlend * this.altitude * 0.60));
        const targetWorldPos = new THREE.Vector3(0, 0, 0).lerp(closeTargetWorld, surfaceBlend);

        // Camera Up: strictly polar spin axis (0,1,0) in globe view so spinning never wobbles; local surface normal at street level
        const camUp = polarY.clone().lerp(upVec, streetTiltBlend).normalize();

        this.camera.aspect = w / Math.max(1, h);
        this.camera.near = Math.max(0.00015, this.altitude * 0.018);
        this.camera.far = 65.0;
        this.camera.updateProjectionMatrix();

        this.camera.position.subVectors(camWorldPos, floatingOrigin);
        this.camera.up.copy(camUp);
        const targetRelPos = new THREE.Vector3().subVectors(targetWorldPos, floatingOrigin);
        this.camera.lookAt(targetRelPos);

        const tSec = (performance.now() - this.startTime) * 0.001;

        // 1. Shining background starfield centered around camera
        if (this.starfieldMesh) {
            this.starfieldMesh.material.uniforms.uTime.value = tSec;
            this.starfieldMesh.matrixWorld.identity();
            this.starfieldMesh.matrixWorld.elements[12] = this.camera.position.x;
            this.starfieldMesh.matrixWorld.elements[13] = this.camera.position.y;
            this.starfieldMesh.matrixWorld.elements[14] = this.camera.position.z;
            this.scene.add(this.starfieldMesh);
        }

        // 2. LOD Terrain + Atmosphere + Cloud Shell + Settlement Skylines/Props
        const lodStats = this.lod.update(this.scene, camWorldPos, floatingOrigin, bodyParams, state, tSec, this.altitude);
        const propStats = this.props.update(
            this.scene, state, this.focusLat, this.focusLon, this.altitude, floatingOrigin, bodyParams, tSec
        );

        // 3. Background Binary Companion World & Interplanetary Cargo Ships (orbiting around active planet in sky)
        if (this.companionMesh && (bodyParams.bodyId === 'homeworld' || bodyParams.bodyId === 'thurayya')) {
            const compAng = tSec * 0.28 + 0.8;
            const compPos = new THREE.Vector3(Math.cos(compAng) * 5.2, 0.55, Math.sin(compAng) * 5.2);

            this.companionMesh.material.uniforms.uTint.value = bodyParams.bodyId === 'homeworld'
                ? new THREE.Color(0.98, 0.78, 0.22)
                : new THREE.Color(0.26, 0.60, 0.96);
            this.companionMesh.matrixWorld.identity();
            this.companionMesh.matrixWorld.elements[12] = compPos.x - floatingOrigin.x;
            this.companionMesh.matrixWorld.elements[13] = compPos.y - floatingOrigin.y;
            this.companionMesh.matrixWorld.elements[14] = compPos.z - floatingOrigin.z;
            this.companionMesh.visible = this.altitude > 0.20;
            if (this.companionMesh.visible) this.scene.add(this.companionMesh);
            else this.scene.remove(this.companionMesh);

            const hasSpaceTraffic = (state.solar_system && state.solar_system.colonized_count > 0)
                || (state.technology && (state.technology.unlocked || []).includes('rocketry'));
            if (this.spaceCargoMesh && this.altitude > 0.20 && hasSpaceTraffic) {
                const nShips = 8;
                this.spaceCargoMesh.count = nShips;
                const mat4 = new THREE.Matrix4();
                const q = new THREE.Quaternion();
                const scl = new THREE.Vector3(1, 1, 1);
                const colGold = new THREE.Color(1.0, 0.86, 0.28);
                const p = new THREE.Vector3();
                for (let si = 0; si < nShips; si++) {
                    const u = 0.22 + 0.68 * ((tSec * 0.18 + si / nShips) % 1.0);
                    const arcY = Math.sin(u * Math.PI) * 0.38;
                    p.set(
                        compPos.x * u - floatingOrigin.x,
                        compPos.y * u + arcY - floatingOrigin.y,
                        compPos.z * u - floatingOrigin.z
                    );
                    mat4.compose(p, q, scl);
                    this.spaceCargoMesh.setMatrixAt(si, mat4);
                    this.spaceCargoMesh.setColorAt(si, colGold);
                }
                this.spaceCargoMesh.visible = true;
                this.scene.add(this.spaceCargoMesh);
            } else if (this.spaceCargoMesh) {
                this.spaceCargoMesh.visible = false;
                this.scene.remove(this.spaceCargoMesh);
            }
        } else if (this.companionMesh) {
            this.scene.remove(this.companionMesh);
            if (this.spaceCargoMesh) this.scene.remove(this.spaceCargoMesh);
        }

        this.renderer.setSize(w, h);
        this.renderer.render(this.scene, this.camera);

        this._updateTelemetryHUD(bodyParams, surfInfo, lodStats, propStats);
    }

    _updateTelemetryHUD(bodyParams, surfInfo, lodStats, propStats) {
        const el = document.getElementById('webgl-lod-telemetry');
        if (!el) return;
        const band = this._getAltitudeBand(this.altitude);
        const altKm = Math.round(this.altitude * 6371);
        const altStr = altKm >= 100 ? `${altKm.toLocaleString()} km` : `${Math.max(15, Math.round(this.altitude * 6371000)).toLocaleString()} m`;
        const instTotal = propStats.buildings + propStats.roads + propStats.trees + propStats.veg + propStats.beacons;
        el.textContent =
            `Backend: WEBGL | Body: ${bodyParams.bodyId} | ${band} (${altStr}) | ` +
            `LOD L${lodStats.maxLevel} (${lodStats.activePatches} patches) | ` +
            `Instances: ${instTotal} (B:${propStats.buildings} D:${propStats.beacons} T:${propStats.trees}) | ` +
            `Elev: ${surfInfo.height.toFixed(3)}`;
    }

    _renderFallback2D(state, w, h) {
        const ctx = this.canvas.getContext('2d');
        if (!ctx) return;
        ctx.fillStyle = '#04060a';
        ctx.fillRect(0, 0, w, h);
        ctx.fillStyle = '#38bdf8';
        ctx.font = '13px Consolas, monospace';
        ctx.fillText('WebGL unavailable — switched to 2D Multi-Scale Map fallback.', 24, 42);
        const el = document.getElementById('webgl-lod-telemetry');
        if (el) el.textContent = 'WebGL Fallback Active (Use 2D Multi-Scale Map)';
    }
}
