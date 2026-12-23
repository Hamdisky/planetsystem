/**
 * planet_sim/static/js/webgpu_planet_renderer.js
 * 100% Offline Multi-Scale Planetary Surface Renderer using Three.js WebGPURenderer + TSL
 * with automatic WebGL2 fallback (built into WebGPURenderer) and graceful 2D Canvas fallback.
 *
 * Altitude Bands (planet radii R above surface):
 *   - ORBITAL:         alt > 0.45  (planetary quadtree LOD, TSL PBR biomes, atmosphere, clouds, starfield)
 *   - REGIONAL:        0.14 < alt <= 0.45 (macro polity/PSI tint, settlement skylines, space traffic)
 *   - CITY / DISTRICT: 0.032 < alt <= 0.14 (terrain-snapped roads, instanced urban blocks, lit TSL facades)
 *   - GROUND / STREET: alt <= 0.032 (floating-origin frame, TSL wind-swaying multi-branch trees & vegetation)
 *
 * Shared Heightfield: Uses `window.TerrainMath.getTerrainHeight(lat, lon, bodyParams)` identically
 * for terrain meshes and all surface props so buildings, domes, roads, and trees never float or sink.
 */

import * as THREE from 'three/webgpu';
import {
    Fn,
    attribute,
    cameraPosition,
    clamp,
    cos,
    dot,
    exp,
    float,
    fract,
    max,
    min,
    mix,
    normalLocal,
    normalWorld,
    positionLocal,
    positionWorld,
    pow,
    sin,
    smoothstep,
    texture,
    triplanarTexture,
    uniform,
    uv,
    vec3,
} from 'three/tsl';

const GRID_N = 17;
const MAX_LOD_LEVEL = 8;
const MAX_CACHED_PATCHES = 185;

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

function _bodyIsRocky(bodyId, bodyClass) {
    return (
        bodyClass === 'moon' ||
        bodyClass === 'asteroid_belt' ||
        bodyClass === 'orbital_hub' ||
        bodyClass === 'lagrange_hub' ||
        bodyId === 'ares_basin' ||
        bodyId === 'vulcan_forge' ||
        bodyId === 'cislunar_depot'
    );
}

// =============================================================================
// Procedural Geometry Builders (Shared across WebGPU / WebGL2 InstancedMeshes)
// =============================================================================

function _createAnchoredBoxGeometry() {
    const geom = new THREE.BoxGeometry(1, 1, 1);
    geom.translate(0, 0.5, 0);
    return geom;
}

function _createDomeGeometry() {
    const geom = new THREE.SphereGeometry(0.5, 14, 8, 0, Math.PI * 2, 0, Math.PI * 0.5);
    geom.scale(1.0, 0.85, 1.0);
    return geom;
}

function _appendConePart(verts, norms, cols, idxOut, cx, cy, cz, rBot, rTop, h, segs, rgb, tiltX = 0, tiltZ = 0) {
    const baseIdx = verts.length / 3;
    for (let i = 0; i <= segs; i++) {
        const a = (i / segs) * Math.PI * 2.0;
        const ca = Math.cos(a), sa = Math.sin(a);
        verts.push(cx + ca * rBot, cy, cz + sa * rBot);
        norms.push(ca, 0.35, sa);
        cols.push(rgb[0], rgb[1], rgb[2]);

        verts.push(cx + tiltX + ca * rTop, cy + h, cz + tiltZ + sa * rTop);
        norms.push(ca, 0.55, sa);
        cols.push(Math.min(1, rgb[0] * 1.1), Math.min(1, rgb[1] * 1.1), Math.min(1, rgb[2] * 1.1));
    }
    for (let i = 0; i < segs; i++) {
        const b = baseIdx + i * 2;
        idxOut.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
    }
}

function _createMultiBranchTreeGeometry() {
    const verts = [], norms = [], cols = [], idx = [];
    const bark = [0.42, 0.28, 0.18];
    const leafA = [0.22, 0.62, 0.28];
    const leafB = [0.28, 0.72, 0.34];
    _appendConePart(verts, norms, cols, idx, 0, 0, 0, 0.11, 0.055, 0.54, 6, bark, 0.02, 0.0);
    _appendConePart(verts, norms, cols, idx, 0.01, 0.30, 0, 0.05, 0.02, 0.30, 5, bark, 0.16, 0.10);
    _appendConePart(verts, norms, cols, idx, -0.01, 0.34, 0, 0.05, 0.02, 0.26, 5, bark, -0.15, -0.09);
    _appendConePart(verts, norms, cols, idx, 0.02, 0.46, 0.0, 0.36, 0.04, 0.48, 7, leafA);
    _appendConePart(verts, norms, cols, idx, 0.17, 0.52, 0.10, 0.24, 0.03, 0.34, 6, leafB);
    _appendConePart(verts, norms, cols, idx, -0.15, 0.50, -0.09, 0.22, 0.03, 0.32, 6, leafA);

    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    geom.setAttribute('normal', new THREE.Float32BufferAttribute(norms, 3));
    geom.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
    geom.setIndex(idx);
    geom.computeVertexNormals();
    return geom;
}

function _createVegetationGeometry() {
    const verts = [], norms = [], cols = [], idx = [];
    const g1 = [0.25, 0.68, 0.30];
    const g2 = [0.34, 0.76, 0.35];
    _appendConePart(verts, norms, cols, idx, 0.0, 0.0, 0.0, 0.24, 0.03, 0.38, 5, g1, 0.05, 0.02);
    _appendConePart(verts, norms, cols, idx, 0.12, 0.0, -0.06, 0.18, 0.02, 0.30, 4, g2, -0.06, 0.04);

    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    geom.setAttribute('normal', new THREE.Float32BufferAttribute(norms, 3));
    geom.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
    geom.setIndex(idx);
    geom.computeVertexNormals();
    return geom;
}

// =============================================================================
// TSL Material Factories (Three.js Shading Language -> WGSL on WebGPU / GLSL on WebGL2)
// =============================================================================

function _createTerrainTSLMaterial(uLightDir, uFloatingOrigin, uTime, uCityLightColor, uIsGold, uUseRock, pbrSlots) {
    const mat = new THREE.MeshStandardNodeMaterial({
        vertexColors: true,
        roughness: 0.78,
        metalness: 0.06,
    });

    const aMeta = attribute('aMeta', 'vec3'); // x: isOcean, y: urbanGlow, z: elevFactor

    // Floating-origin invariant planet-centered coordinates for seamless triplanar projection
    const planetPos = positionWorld.add(uFloatingOrigin);
    const nW = normalWorld;
    const grainA = sin(planetPos.x.mul(72.0)).mul(cos(planetPos.y.mul(72.0))).mul(sin(planetPos.z.mul(72.0)));
    const grainB = sin(planetPos.x.mul(220.0).add(planetPos.z.mul(190.0))).mul(cos(planetPos.y.mul(210.0)));
    const procGrain = grainA.mul(0.6).add(grainB.mul(0.4)).mul(mix(float(0.085), float(0.025), aMeta.x));

    // Seamless triplanar PBR detail across biomes (zero cube-face seams)
    const gSlot = pbrSlots && pbrSlots.ground;
    const rSlot = pbrSlots && pbrSlots.rock;
    const vSlot = pbrSlots && pbrSlots.grass;
    const sSlot = pbrSlots && pbrSlots.sand;
    const wSlot = pbrSlots && pbrSlots.snow;

    let landDetail = vec3(1.0).add(procGrain);
    if (gSlot && gSlot.color) {
        const macroSoil = triplanarTexture(texture(gSlot.color), null, null, float(14.0), planetPos, nW).rgb;
        const fineSoil = triplanarTexture(texture(gSlot.color), null, null, float(190.0), planetPos, nW).rgb;
        const fineGrass = (vSlot && vSlot.color)
            ? triplanarTexture(texture(vSlot.color), null, null, float(220.0), planetPos, nW).rgb
            : fineSoil;
        const fineRock = (rSlot && rSlot.color)
            ? triplanarTexture(texture(rSlot.color), null, null, float(140.0), planetPos, nW).rgb
            : fineSoil;
        const fineSand = (sSlot && sSlot.color)
            ? triplanarTexture(texture(sSlot.color), null, null, float(175.0), planetPos, nW).rgb
            : fineSoil;
        const fineSnow = (wSlot && wSlot.color)
            ? triplanarTexture(texture(wSlot.color), null, null, float(165.0), planetPos, nW).rgb
            : vec3(0.95, 0.97, 1.0);

        const lowBlend = mix(fineSoil, fineGrass, float(0.55));
        const highRock = smoothstep(float(0.28), float(0.68), aMeta.z);
        const peakSnow = smoothstep(float(0.74), float(0.96), aMeta.z).mul(float(1.0).sub(uIsGold)).mul(float(1.0).sub(uUseRock));

        let biomeFine = mix(lowBlend, fineRock, highRock);
        biomeFine = mix(biomeFine, fineSnow, peakSnow);
        biomeFine = mix(biomeFine, mix(fineSand, fineRock, highRock), uIsGold);
        biomeFine = mix(biomeFine, fineRock, uUseRock);

        const combined = mix(macroSoil, biomeFine, float(0.68));
        const contrasted = clamp(vec3(0.64).add(combined.mul(0.84)), float(0.56), float(1.32));
        landDetail = contrasted.mul(float(1.0).add(procGrain.mul(0.45)));
    }
    // vertexColors:true automatically multiplies mat.colorNode by attribute('color')
    mat.colorNode = mix(landDetail, vec3(1.0), aMeta.x);

    // Ocean specular smoothness vs PBR roughness across soil/rock/gold
    const waveMod = float(0.04).mul(sin(uTime.mul(1.6).add(planetPos.x.mul(140.0))));
    const oceanRough = clamp(float(0.14).add(waveMod), float(0.08), float(0.24));
    let landRough = mix(float(0.84), float(0.46), uIsGold.mul(0.65).add(aMeta.y.mul(0.35)));
    if (gSlot && gSlot.roughness) {
        const gRough = triplanarTexture(texture(gSlot.roughness), null, null, float(175.0), planetPos, nW).r;
        const rRough = (rSlot && rSlot.roughness)
            ? triplanarTexture(texture(rSlot.roughness), null, null, float(140.0), planetPos, nW).r
            : gRough;
        const rockWeight = clamp(smoothstep(float(0.28), float(0.68), aMeta.z).add(uUseRock), float(0.0), float(1.0));
        const pbrRough = clamp(mix(gRough, rRough, rockWeight), float(0.38), float(0.96));
        landRough = mix(pbrRough, float(0.42), uIsGold.mul(0.55).add(aMeta.y.mul(0.35)));
    }
    mat.roughnessNode = mix(landRough, oceanRough, aMeta.x);

    if (gSlot && gSlot.ao) {
        const gAO = triplanarTexture(texture(gSlot.ao), null, null, float(175.0), planetPos, nW).r;
        const rAO = (rSlot && rSlot.ao)
            ? triplanarTexture(texture(rSlot.ao), null, null, float(140.0), planetPos, nW).r
            : gAO;
        const rockWeightAO = clamp(smoothstep(float(0.28), float(0.68), aMeta.z).add(uUseRock), float(0.0), float(1.0));
        mat.aoNode = mix(mix(gAO, rAO, rockWeightAO), float(1.0), aMeta.x);
    }

    const oceanMetal = mix(float(0.18), float(0.55), uIsGold);
    const landMetal = mix(float(0.04), float(0.52), clamp(uIsGold.add(aMeta.y.mul(0.45)), float(0.0), float(1.0)));
    mat.metalnessNode = mix(landMetal, oceanMetal, aMeta.x);

    // Night-side glowing city lights
    const rawNdotL = dot(normalWorld, uLightDir);
    const nightMask = smoothstep(float(0.16), float(-0.18), rawNdotL);
    const sparkle = smoothstep(float(-0.2), float(0.85), sin(planetPos.x.mul(360.0)).mul(cos(planetPos.z.mul(360.0))));
    mat.emissiveNode = uCityLightColor.mul(aMeta.y.mul(float(0.55).add(sparkle.mul(0.75))).mul(nightMask));

    return mat;
}

function _createAtmosphereTSLMaterial(uLightDir, uAtmoColor, uOpacity) {
    const mat = new THREE.MeshBasicNodeMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.FrontSide,
        blending: THREE.AdditiveBlending,
    });

    const viewDir = cameraPosition.sub(positionWorld).normalize();
    const fresnel = pow(float(1.0).sub(max(float(0.0), dot(normalWorld, viewDir))), float(3.0));
    const rawNdotL = dot(normalWorld, uLightDir);
    const sunMask = smoothstep(float(-0.25), float(0.55), rawNdotL);
    const twilight = smoothstep(float(-0.16), float(0.10), rawNdotL)
        .mul(float(1.0).sub(smoothstep(float(0.06), float(0.35), rawNdotL)));

    const rimCol = uAtmoColor.mul(float(0.75).add(sunMask.mul(0.55)))
        .add(vec3(1.0, 0.62, 0.34).mul(twilight).mul(0.55));
    mat.colorNode = rimCol;
    mat.opacityNode = clamp(fresnel.mul(uOpacity).mul(float(0.28).add(sunMask.mul(0.72))), float(0.0), float(0.82));
    return mat;
}

function _createCloudTSLMaterial(uLightDir, uCloudColor, uOpacity, uTime, weatherTex = null) {
    const mat = new THREE.MeshBasicNodeMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.FrontSide,
    });

    const p = normalLocal;
    // Multi-octave HD procedural cloud micro-detail
    const detail = sin(p.x.mul(14.0).add(uTime.mul(0.08))).mul(cos(p.z.mul(14.0).sub(uTime.mul(0.07))))
        .add(sin(p.y.mul(22.0).add(p.x.mul(16.0)).add(uTime.mul(0.11))).mul(0.45))
        .add(cos(p.z.mul(29.0).sub(p.y.mul(18.0))).mul(0.28));

    const swirl = sin(p.x.mul(5.2).add(uTime.mul(0.06))).mul(cos(p.z.mul(5.2).sub(uTime.mul(0.05))))
        .add(sin(p.y.mul(9.0).add(p.x.mul(6.5)).add(uTime.mul(0.09))).mul(0.55))
        .add(detail.mul(0.22));
    let cloudMask = smoothstep(float(0.32), float(1.12), swirl);
    let stormAmt = float(0.0);
    let lightningAmt = float(0.0);

    if (weatherTex) {
        const wSample = texture(weatherTex, uv());
        // R = Coriolis cloud cover, G = storm anvil intensity, B = convective lightning
        const gcmCloud = wSample.r;
        stormAmt = wSample.g;
        lightningAmt = wSample.b;
        cloudMask = clamp(gcmCloud.mul(0.72).add(cloudMask.mul(0.14)), float(0.0), float(1.0));
    }

    const lit = float(0.28).add(max(float(0.0), dot(normalWorld, uLightDir)).mul(0.85));
    // Subtle dark storm anvils and localized blue-white lightning flashes
    const anvilShade = mix(uCloudColor, vec3(0.30, 0.35, 0.44), clamp(stormAmt.mul(0.72), float(0.0), float(0.72)));
    const flashCol = vec3(0.82, 0.93, 1.0).mul(lightningAmt.mul(1.8));

    mat.colorNode = anvilShade.mul(lit).add(flashCol);
    mat.opacityNode = clamp(cloudMask.mul(uOpacity).add(stormAmt.mul(0.10)).add(lightningAmt.mul(0.35)), float(0.0), float(0.46));
    return mat;
}

function _createBuildingTSLMaterial(uLightDir, uFloatingOrigin, withWindows = true, pbrSlot = null, triplanarScale = 1600.0, directColor = false) {
    const mat = new THREE.MeshStandardNodeMaterial({
        roughness: withWindows ? 0.42 : 0.62,
        metalness: withWindows ? 0.34 : 0.15,
    });

    const planetPos = positionWorld.add(uFloatingOrigin);
    if (pbrSlot) {
        if (pbrSlot.color) {
            const cTex = triplanarTexture(texture(pbrSlot.color), null, null, float(triplanarScale), planetPos, normalWorld).rgb;
            mat.colorNode = directColor
                ? cTex
                : clamp(vec3(0.66).add(cTex.mul(0.64)), float(0.55), float(1.32));
        }
        if (pbrSlot.roughness) {
            mat.roughnessNode = clamp(
                triplanarTexture(texture(pbrSlot.roughness), null, null, float(triplanarScale), planetPos, normalWorld).r,
                float(0.18),
                float(0.95)
            );
        }
        if (pbrSlot.metalness) {
            mat.metalnessNode = clamp(
                triplanarTexture(texture(pbrSlot.metalness), null, null, float(triplanarScale), planetPos, normalWorld).r.mul(0.75).add(0.15),
                float(0.12),
                float(0.90)
            );
        }
        if (pbrSlot.ao) {
            mat.aoNode = triplanarTexture(texture(pbrSlot.ao), null, null, float(triplanarScale), planetPos, normalWorld).r;
        }
    }

    if (withWindows) {
        // Lit architectural window strips on building facades (stronger on night side)
        const nightMask = smoothstep(float(0.25), float(-0.20), dot(normalWorld, uLightDir));
        const winY = smoothstep(float(0.32), float(0.55), fract(positionLocal.y.mul(10.0)));
        const winX = smoothstep(float(0.28), float(0.52), fract(positionLocal.x.add(positionLocal.z).mul(8.0)));
        const sideMask = float(1.0).sub(smoothstep(float(0.70), float(0.95), normalLocal.y));
        const windowGlow = winY.mul(winX).mul(sideMask).mul(float(0.22).add(nightMask.mul(0.85)));
        mat.emissiveNode = vec3(1.0, 0.84, 0.46).mul(windowGlow);
    }
    return mat;
}

function _createTreeTSLMaterial(uTime, uWindAmp) {
    const mat = new THREE.MeshStandardNodeMaterial({
        vertexColors: true,
        roughness: 0.86,
        metalness: 0.02,
    });

    // TSL procedural wind sway applied to upper branches/foliage (positionLocal.y > 0)
    const swayPos = Fn(() => {
        const h = max(float(0.0), positionLocal.y);
        const phase = uTime.mul(1.85).add(positionWorld.x.mul(140.0)).add(positionWorld.z.mul(120.0));
        const dx = sin(phase).mul(uWindAmp).mul(h).mul(h);
        const dz = cos(phase.mul(0.82)).mul(uWindAmp).mul(h).mul(h).mul(0.65);
        return positionLocal.add(vec3(dx, float(0.0), dz));
    });
    mat.positionNode = swayPos();
    return mat;
}

// =============================================================================
// WebGPU + TSL Quadtree LOD Manager
// =============================================================================

class WebGPUPlanetLOD {
    constructor(terrainMat, atmoMat, cloudMat) {
        this.terrainMat = terrainMat;
        this.atmoMat = atmoMat;
        this.cloudMat = cloudMat;
        this.patchCache = new Map();
        this.activeMeshes = new Set();
        this.group = new THREE.Group();
        this.frameTick = 0;
        this.stateSignature = '';
        this.settlementVecs = [];
        this.ecumenopolisActive = false;
        this.ecumenopolisSprawl = 0.0;

        this.sharedIndex = this._buildPatchIndex();

        const atmoGeom = new THREE.SphereGeometry(1.072, 40, 28);
        this.atmoMesh = new THREE.Mesh(atmoGeom, this.atmoMat);
        this.atmoMesh.frustumCulled = false;

        const cloudGeom = new THREE.SphereGeometry(1.044, 128, 64);
        this.cloudMesh = new THREE.Mesh(cloudGeom, this.cloudMat);
        this.cloudMesh.frustumCulled = false;

        this.group.add(this.atmoMesh);
        this.group.add(this.cloudMesh);
    }

    _buildPatchIndex() {
        const idx = [];
        for (let y = 0; y < GRID_N - 1; y++) {
            for (let x = 0; x < GRID_N - 1; x++) {
                const a = y * GRID_N + x;
                const b = a + 1;
                const c = a + GRID_N;
                const d = c + 1;
                // (b - a) x (c - a) = u x v = +n (outward CCW front face)
                idx.push(a, b, c, b, d, c);
            }
        }
        const skirtBase = GRID_N * GRID_N;
        for (let x = 0; x < GRID_N - 1; x++) {
            const a = x, b = x + 1, sa = skirtBase + x, sb = skirtBase + x + 1;
            idx.push(a, sa, b, b, sa, sb);
        }
        const sBot = skirtBase + GRID_N;
        for (let x = 0; x < GRID_N - 1; x++) {
            const a = (GRID_N - 1) * GRID_N + x, b = a + 1, sa = sBot + x, sb = sBot + x + 1;
            idx.push(a, b, sa, b, sb, sa);
        }
        const sLeft = skirtBase + GRID_N * 2;
        for (let y = 0; y < GRID_N - 1; y++) {
            const a = y * GRID_N, b = (y + 1) * GRID_N, sa = sLeft + y, sb = sLeft + y + 1;
            idx.push(a, b, sa, b, sb, sa);
        }
        const sRight = skirtBase + GRID_N * 3;
        for (let y = 0; y < GRID_N - 1; y++) {
            const a = y * GRID_N + (GRID_N - 1), b = (y + 1) * GRID_N + (GRID_N - 1);
            const sa = sRight + y, sb = sRight + y + 1;
            idx.push(a, sa, b, b, sa, sb);
        }
        return idx;
    }

    _refreshSettlementVecs(bodyParams, simState) {
        this.settlementVecs = [];
        if (!simState || !window.TerrainMath) return;
        if (bodyParams.bodyId === 'homeworld' && simState.cities) {
            for (const c of simState.cities) {
                if (c.abandoned || c.flooded || c.elevation < bodyParams.seaLevel) continue;
                const uv = window.TerrainMath.latLonToUnitVec(c.lat, c.lon);
                this.settlementVecs.push({
                    x: uv.x, y: uv.y, z: uv.z,
                    radiusCos: Math.cos(0.032 + 0.042 * (c.development || 0.15)),
                    intensity: 0.48 + 0.52 * (c.development || 0.2),
                });
            }
        } else if (simState.solar_system && simState.solar_system.colonies) {
            const col = simState.solar_system.colonies.find(x => x.body_id === bodyParams.bodyId);
            if (col && col.settlements) {
                for (const s of col.settlements) {
                    const uv = window.TerrainMath.latLonToUnitVec(s.lat, s.lon);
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
                const shelf = Math.pow(1.0 - depth, 2.2);
                r = 0.44 + 0.48 * shelf; g = 0.28 + 0.42 * shelf; b = 0.04 + 0.14 * shelf;
            } else if (bodyParams.bodyId === 'jovian_titan') {
                r = 0.06 + 0.10 * (1.0 - depth); g = 0.14 + 0.22 * (1.0 - depth); b = 0.20 + 0.24 * (1.0 - depth);
            } else {
                const shelf = Math.pow(1.0 - depth, 2.6);
                r = 0.03 + 0.08 * (1.0 - depth) + 0.10 * shelf;
                g = 0.10 + 0.22 * (1.0 - depth) + 0.28 * shelf;
                b = 0.28 + 0.34 * (1.0 - depth) + 0.18 * shelf;
            }
        } else {
            if (bodyParams.bodyId === 'thurayya') {
                const gTone = Math.max(0.0, Math.min(1.0, (h - seaLevel) / 0.55));
                r = 0.72 + 0.28 * gTone; g = 0.52 + 0.38 * gTone; b = 0.11 + 0.28 * gTone;
            } else if (bodyParams.bodyId === 'helios_ice_moon') {
                const ice = Math.max(0.0, Math.min(1.0, (h - 0.25) / 0.55));
                r = 0.62 + 0.32 * ice; g = 0.78 + 0.19 * ice; b = 0.88 + 0.11 * ice;
            } else if (bodyParams.bodyId === 'jovian_titan') {
                const t = Math.max(0.0, Math.min(1.0, (h - seaLevel) / 0.50));
                r = 0.46 + 0.26 * t; g = 0.38 + 0.26 * t; b = 0.24 + 0.28 * t;
            } else if (_bodyIsRocky(bodyParams.bodyId, bodyClass)) {
                const reg = 0.34 + 0.28 * (h - 0.28);
                r = reg * 1.04; g = reg * 0.98; b = reg * 0.92;
                if (bodyParams.bodyId === 'vulcan_forge') {
                    const hot = Math.max(0.0, 1.0 - (h - 0.22) * 2.4);
                    r = 0.28 + 0.62 * hot; g = 0.18 + 0.22 * hot; b = 0.14;
                } else if (bodyParams.bodyId === 'ares_basin') {
                    r = 0.56 + 0.20 * h; g = 0.26 + 0.12 * h; b = 0.16 + 0.06 * h;
                }
            } else {
                const aboveSea = Math.max(0.0, h - seaLevel);
                const latAbs = Math.abs(lat) / (Math.PI * 0.5);
                const veg = Math.min(1.0, (0.28 + biomass * 1.55) * (1.0 - 0.55 * latAbs));
                if (aboveSea < 0.016) {
                    r = 0.74; g = 0.68; b = 0.50;
                } else {
                    r = 0.55 + (0.14 - 0.55) * veg;
                    g = 0.47 + (0.52 - 0.47) * veg;
                    b = 0.33 + (0.19 - 0.33) * veg;
                }
            }

            if (h > seaLevel + 0.18 && bodyParams.bodyId !== 'vulcan_forge') {
                const m = Math.min(1.0, (h - seaLevel - 0.18) / 0.19);
                if (bodyParams.bodyId === 'thurayya') {
                    r += (1.00 - r) * m * 0.70; g += (0.91 - g) * m * 0.70; b += (0.52 - b) * m * 0.70;
                } else {
                    r += (0.90 - r) * m * 0.72; g += (0.92 - g) * m * 0.72; b += (0.96 - b) * m * 0.72;
                }
            }
        }

        const polarDist = Math.abs(lat) / (Math.PI * 0.5);
        if (bodyParams.bodyId !== 'thurayya' && bodyParams.bodyId !== 'vulcan_forge' && polarDist > 0.75) {
            const ice = Math.min(1.0, (polarDist - 0.75) / 0.19);
            r += (0.93 - r) * ice; g += (0.96 - g) * ice; b += (0.99 - b) * ice;
        }

        if (bodyParams.bodyId === 'homeworld' && simState && simState.world_meta && simState.states) {
            const sg = simState.world_meta.state_grid;
            const gw = simState.world_meta.w;
            const gh = simState.world_meta.h;
            const gx = Math.min(gw - 1, Math.max(0, Math.floor((((lon % 1) + 1) % 1) * gw)));
            const gy = Math.min(gh - 1, Math.max(0, Math.floor((lat / Math.PI + 0.5) * gh)));
            const st = simState.states[sg[gy][gx]];
            if (st && (!hasLiquid || h >= seaLevel)) {
                const rgb = _hexToRgbNorm(st.color);
                const psiTint = Math.min(0.28, (st.instability || 0) * 0.20);
                r = r * 0.88 + rgb[0] * 0.12 + psiTint * 0.35;
                g = g * 0.88 + rgb[1] * 0.12 - psiTint * 0.12;
                b = b * 0.88 + rgb[2] * 0.12 - psiTint * 0.12;
            }
            if ((!hasLiquid || h >= seaLevel) && this.ecumenopolisSprawl > 0.05) {
                const gridLine = (Math.abs(Math.sin(lon * 190.0)) < 0.14 || Math.abs(Math.sin(lat * 95.0)) < 0.14) ? 1.0 : 0.0;
                const sp = this.ecumenopolisSprawl * 0.82;
                r = r * (1.0 - sp) + (0.28 + 0.36 * gridLine) * sp;
                g = g * (1.0 - sp) + (0.33 + 0.28 * gridLine) * sp;
                b = b * (1.0 - sp) + (0.41 + 0.10 * gridLine) * sp;
            }
        }
        return [Math.max(0, Math.min(1, r)), Math.max(0, Math.min(1, g)), Math.max(0, Math.min(1, b))];
    }

    _buildPatch(key, faceIdx, level, u0, v0, size, bodyParams, simState) {
        const TM = window.TerrainMath;
        const totalVerts = GRID_N * GRID_N + GRID_N * 4;
        const pos = new Float32Array(totalVerts * 3);
        const norm = new Float32Array(totalVerts * 3);
        const col = new Float32Array(totalVerts * 3);
        const meta = new Float32Array(totalVerts * 3);
        const uv = new Float32Array(totalVerts * 2);

        const cSphere = _cubeUVToUnitSphere(faceIdx, u0 + size * 0.5, v0 + size * 0.5);
        const cLL = TM.unitVecToLatLon(cSphere.x, cSphere.y, cSphere.z);
        const cR = TM.getRadialRadius(cLL.lat, cLL.lon, bodyParams);
        const anchor = new THREE.Vector3(cSphere.x * cR, cSphere.y * cR, cSphere.z * cR);

        const skirtDrop = Math.max(0.0004, 0.018 / Math.pow(2, level));

        for (let iy = 0; iy < GRID_N; iy++) {
            const v = v0 + (iy / (GRID_N - 1)) * size;
            for (let ix = 0; ix < GRID_N; ix++) {
                const u = u0 + (ix / (GRID_N - 1)) * size;
                const sp = _cubeUVToUnitSphere(faceIdx, u, v);
                const ll = TM.unitVecToLatLon(sp.x, sp.y, sp.z);
                const info = TM.getSurfacePointAndNormal(ll.lat, ll.lon, bodyParams);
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
                const uvi = (iy * GRID_N + ix) * 2;
                uv[uvi]     = (u + 1.0) * 240.0;
                uv[uvi + 1] = (v + 1.0) * 240.0;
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
            uv[dstIdx * 2] = uv[srcIdx * 2];
            uv[dstIdx * 2 + 1] = uv[srcIdx * 2 + 1];
        };
        for (let i = 0; i < GRID_N; i++) {
            copySkirt(i, skirtBase + i);
            copySkirt((GRID_N - 1) * GRID_N + i, skirtBase + GRID_N + i);
            copySkirt(i * GRID_N, skirtBase + GRID_N * 2 + i);
            copySkirt(i * GRID_N + (GRID_N - 1), skirtBase + GRID_N * 3 + i);
        }

        const geom = new THREE.BufferGeometry();
        geom.setAttribute('position', new THREE.BufferAttribute(pos, 3));
        geom.setAttribute('normal', new THREE.BufferAttribute(norm, 3));
        geom.setAttribute('color', new THREE.BufferAttribute(col, 3));
        geom.setAttribute('aMeta', new THREE.BufferAttribute(meta, 3));
        geom.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
        geom.setIndex(this.sharedIndex);

        const mesh = new THREE.Mesh(geom, this.terrainMat);
        mesh.frustumCulled = false;
        return { key, mesh, anchor, lastUsed: this.frameTick };
    }

    _evictIfNeeded() {
        if (this.patchCache.size <= MAX_CACHED_PATCHES) return;
        let oldestKey = null;
        let oldestTick = Infinity;
        for (const [k, entry] of this.patchCache.entries()) {
            if (!this.activeMeshes.has(entry.mesh) && entry.lastUsed < oldestTick) {
                oldestTick = entry.lastUsed;
                oldestKey = k;
            }
        }
        if (oldestKey) {
            const entry = this.patchCache.get(oldestKey);
            this.group.remove(entry.mesh);
            entry.mesh.geometry.dispose();
            this.patchCache.delete(oldestKey);
        }
    }

    update(cameraWorldPos, floatingOrigin, bodyParams, simState, altitude) {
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
                this.group.remove(entry.mesh);
                entry.mesh.geometry.dispose();
            }
            this.patchCache.clear();
            this.activeMeshes.clear();
        }

        // Atmosphere & cloud positions relative to floatingOrigin (uses actual pressureAtm — F-05)
        const pres = Math.max(0.0, Number(bodyParams.pressureAtm || 0.0));
        this.atmoMesh.visible = pres > 0.02;
        this.atmoMesh.position.set(-floatingOrigin.x, -floatingOrigin.y, -floatingOrigin.z);

        const cloudFade = Math.max(0.0, Math.min(1.0, (altitude - 0.14) / 0.18));
        const hasClouds = pres >= 0.03 && bodyParams.bodyId !== 'vulcan_forge';
        this.cloudMesh.visible = hasClouds && cloudFade > 0.02;
        this.cloudMesh.position.set(-floatingOrigin.x, -floatingOrigin.y, -floatingOrigin.z);
        if (simState && simState.running && !(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches)) {
            this.cloudMesh.rotation.y += 0.00055;
        }

        // Quadtree LOD selection
        const selected = [];
        const camLen = cameraWorldPos.length() || 1.0;
        const cdx = cameraWorldPos.x / camLen, cdy = cameraWorldPos.y / camLen, cdz = cameraWorldPos.z / camLen;
        const splitRatio = 1.60;

        const visit = (faceIdx, level, u0, v0, size) => {
            const sp = _cubeUVToUnitSphere(faceIdx, u0 + size * 0.5, v0 + size * 0.5);
            const dist = Math.hypot(cameraWorldPos.x - sp.x, cameraWorldPos.y - sp.y, cameraWorldPos.z - sp.z);
            const dotCam = sp.x * cdx + sp.y * cdy + sp.z * cdz;
            if (level >= 2 && dotCam < -0.18 && dist > 1.35) return;

            const arcLen = size * 1.12;
            const shouldSplit = level < MAX_LOD_LEVEL && (arcLen * splitRatio > dist || (level === 0 && dist < 4.5));
            if (shouldSplit) {
                const half = size * 0.5;
                visit(faceIdx, level + 1, u0, v0, half);
                visit(faceIdx, level + 1, u0 + half, v0, half);
                visit(faceIdx, level + 1, u0, v0 + half, half);
                visit(faceIdx, level + 1, u0 + half, v0 + half, half);
            } else {
                selected.push({ faceIdx, level, u0, v0, size });
            }
        };

        for (let f = 0; f < 6; f++) visit(f, 0, -1.0, -1.0, 2.0);

        const nextActive = new Set();
        let maxLevel = 0;
        for (const leaf of selected) {
            if (leaf.level > maxLevel) maxLevel = leaf.level;
            const key = `${leaf.faceIdx}_${leaf.level}_${leaf.u0.toFixed(5)}_${leaf.v0.toFixed(5)}`;
            let entry = this.patchCache.get(key);
            if (!entry) {
                entry = this._buildPatch(key, leaf.faceIdx, leaf.level, leaf.u0, leaf.v0, leaf.size, bodyParams, simState);
                this.patchCache.set(key, entry);
            }
            entry.lastUsed = this.frameTick;
            entry.mesh.position.set(
                entry.anchor.x - floatingOrigin.x,
                entry.anchor.y - floatingOrigin.y,
                entry.anchor.z - floatingOrigin.z
            );
            if (!this.activeMeshes.has(entry.mesh)) {
                this.group.add(entry.mesh);
            }
            nextActive.add(entry.mesh);
        }

        for (const m of this.activeMeshes) {
            if (!nextActive.has(m)) this.group.remove(m);
        }
        this.activeMeshes = nextActive;
        this._evictIfNeeded();

        return { activePatches: selected.length, maxLevel, cloudFade, pres };
    }
}

// =============================================================================
// WebGPU + TSL Multi-Scale Instanced Surface Props (Skylines, Roads, Trees)
// =============================================================================

class WebGPUSurfaceProps {
    constructor(matFacade, matSolid, matTree, matRoad = null) {
        this.group = new THREE.Group();

        this.globalSkylineMesh = new THREE.InstancedMesh(_createAnchoredBoxGeometry(), matFacade, 900);
        this.globalDomeMesh = new THREE.InstancedMesh(_createDomeGeometry(), matSolid, 220);
        this.roadMesh = new THREE.InstancedMesh(_createAnchoredBoxGeometry(), matRoad || matSolid, 140);
        this.buildingMesh = new THREE.InstancedMesh(_createAnchoredBoxGeometry(), matFacade, 320);
        this.treeMesh = new THREE.InstancedMesh(_createMultiBranchTreeGeometry(), matTree, 420);
        this.vegMesh = new THREE.InstancedMesh(_createVegetationGeometry(), matTree, 500);

        for (const m of [
            this.globalSkylineMesh, this.globalDomeMesh, this.roadMesh,
            this.buildingMesh, this.treeMesh, this.vegMesh,
        ]) {
            m.frustumCulled = false;
            m.count = 0;
            this.group.add(m);
        }

        this.globalSkylines = [];
        this.globalDomes = [];
        this.localBuildings = [];
        this.localRoads = [];
        this.localTrees = [];
        this.localVeg = [];

        this.lastGlobalKey = '';
        this.lastLocalKey = '';
        this._tmpMat = new THREE.Matrix4();
        this._tmpQuat = new THREE.Quaternion();
        this._tmpPos = new THREE.Vector3();
        this._tmpScale = new THREE.Vector3();
        this._tmpColor = new THREE.Color();
        this._upAxis = new THREE.Vector3(0, 1, 0);
        this._normVec = new THREE.Vector3();
    }

    getActiveSettlements(simState, bodyParams) {
        if (!simState) return [];
        if (bodyParams.bodyId === 'homeworld') {
            return (simState.cities || [])
                .filter(c => !c.abandoned && !c.flooded && c.elevation >= bodyParams.seaLevel)
                .map(c => ({
                    id: c.id,
                    name: c.name,
                    lat: c.lat,
                    lon: c.lon,
                    state_id: c.state_id,
                    population: c.population || 20,
                    development: c.development || 0.15,
                    role: c.is_district ? 'ecumenopolis_district' : 'city',
                    isOffworld: false,
                }));
        }
        const cols = (simState.solar_system && simState.solar_system.colonies) || [];
        const col = cols.find(x => x.body_id === bodyParams.bodyId);
        if (!col || !col.settlements) return [];
        return col.settlements.map(s => ({
            id: s.id,
            name: s.name,
            lat: s.lat,
            lon: s.lon,
            state_id: s.sponsor_polity_id || 0,
            population: s.population || 400,
            development: s.development || 0.25,
            role: s.role || 'dome_capital',
            isOffworld: true,
        }));
    }

    _findNearest(settlements, focusLat, focusLon) {
        if (!settlements.length) return null;
        let best = null, bestD = Infinity;
        for (const c of settlements) {
            let dLon = Math.abs(c.lon - focusLon);
            if (dLon > 0.5) dLon = 1.0 - dLon;
            const d = Math.hypot(c.lat - focusLat, dLon * Math.PI * 2.0);
            if (d < bestD) { bestD = d; best = c; }
        }
        return { settlement: best, distRad: bestD };
    }

    _rebuildGlobalSkylines(simState, settlements, alt, bodyParams) {
        const TM = window.TerrainMath;
        const skylines = [];
        const domes = [];
        const isThurayya = bodyParams.bodyId === 'thurayya';
        const habPct = (simState.planetary && simState.planetary.habitability_pct) || 0;
        const needsDome = bodyParams.bodyId !== 'homeworld' || habPct < 42.0;

        const scaleMult = alt > 0.45
            ? (2.5 + Math.min(2.3, (alt - 0.45) * 1.35))
            : (alt > 0.12 ? (1.0 + (alt - 0.12) * 4.5) : 1.0);

        for (const s of settlements) {
            const rng = _seededRand(_hashId(s.id) + 109);
            const dev = Math.max(0.12, Math.min(1.0, s.development || 0.2));
            const cInfo = TM.getSurfacePointAndNormal(s.lat, s.lon, bodyParams);
            if (bodyParams.hasLiquid && cInfo.height < bodyParams.seaLevel) continue;

            if (needsDome || s.role === 'dome_capital' || s.role === 'research_spire') {
                const dRad = (0.0022 + 0.0020 * dev) * scaleMult;
                domes.push({
                    pos: cInfo.position,
                    normal: cInfo.normal,
                    sx: dRad, sy: dRad * 0.72, sz: dRad,
                    color: isThurayya ? [1.0, 0.86, 0.34] : [0.80, 0.92, 0.98],
                });
            }

            const numBld = Math.min(16, Math.max(6, Math.round(6 + dev * 9)));
            const clusterSpan = (0.0036 + dev * 0.0032) * Math.min(2.2, 0.75 + scaleMult * 0.35);
            for (let bi = 0; bi < numBld && skylines.length < 890; bi++) {
                const ang = (bi / numBld) * Math.PI * 2.0 + rng() * 0.38;
                const rDist = (0.26 + 0.74 * Math.sqrt((bi + 0.5) / numBld)) * clusterSpan;
                const bLat = Math.max(-1.42, Math.min(1.42, s.lat + Math.sin(ang) * rDist));
                const bLon = ((s.lon + (Math.cos(ang) * rDist) / (Math.PI * 2.0)) % 1.0 + 1.0) % 1.0;
                const bInfo = TM.getSurfacePointAndNormal(bLat, bLon, bodyParams);
                if (bodyParams.hasLiquid && bInfo.height < bodyParams.seaLevel) continue;

                const wFoot = (0.0011 + rng() * 0.0008 * (0.7 + dev)) * scaleMult;
                const isSpire = (bi % 4 === 0);
                const bHeight = (0.0018 + (isSpire ? 0.0048 : 0.0024) * (0.45 + dev) * (0.7 + 0.6 * rng())) * scaleMult;
                const bCol = isThurayya
                    ? [0.98, 0.76 + 0.16 * rng(), 0.18 + 0.14 * rng()]
                    : [0.62 + 0.20 * rng(), 0.72 + 0.16 * rng(), 0.84 + 0.12 * rng()];

                skylines.push({ pos: bInfo.position, normal: bInfo.normal, sx: wFoot, sy: bHeight, sz: wFoot, color: bCol });
            }
        }

        if (bodyParams.bodyId === 'homeworld' && simState.ecumenopolis && simState.ecumenopolis.active) {
            const ecuRng = _seededRand(7741);
            for (let gi = 0; gi < 260 && skylines.length < 895; gi++) {
                const gLat = (ecuRng() - 0.5) * 2.55;
                const gLon = ecuRng();
                const gInfo = TM.getSurfacePointAndNormal(gLat, gLon, bodyParams);
                if (bodyParams.hasLiquid && gInfo.height < bodyParams.seaLevel + 0.015) continue;
                const wF = (0.0014 + ecuRng() * 0.0012) * scaleMult;
                const bH = (0.0028 + ecuRng() * 0.0056) * scaleMult;
                skylines.push({
                    pos: gInfo.position, normal: gInfo.normal, sx: wF, sy: bH, sz: wF,
                    color: gi % 5 === 0 ? [0.95, 0.80, 0.34] : [0.58 + 0.18 * ecuRng(), 0.70 + 0.14 * ecuRng(), 0.86],
                });
            }
        }

        this.globalSkylines = skylines;
        this.globalDomes = domes;
    }

    _rebuildLocalProps(simState, settlements, focusLat, focusLon, alt, bodyParams) {
        const TM = window.TerrainMath;
        const listB = [], listR = [], listT = [], listV = [];
        const seaLevel = bodyParams.seaLevel;
        const hasLiquid = bodyParams.hasLiquid;
        const nearest = this._findNearest(settlements, focusLat, focusLon);
        const city = nearest ? nearest.settlement : null;
        const dev = city ? (city.development || 0.18) : 0.15;
        const stateObj = (city && simState.states) ? simState.states[city.state_id] : null;
        const psi = stateObj ? (stateObj.instability || 0.05) : 0.05;
        const phaseId = simState.era ? simState.era.era_id : 'outpost_pods';
        const isEcu = bodyParams.bodyId === 'homeworld' && Boolean(simState.ecumenopolis && simState.ecumenopolis.active);

        let orgArch = 'commons_league';
        if (simState.orgs_and_geniuses && simState.orgs_and_geniuses.organizations && stateObj) {
            const org = simState.orgs_and_geniuses.organizations.find(o => o.hq_state_id === stateObj.id);
            if (org) orgArch = org.archetype;
        }

        // 1. District / City Approach: Terrain-Snapped Roads & Urban Blocks
        if (alt <= 0.38 && (city || isEcu)) {
            const centerLat = (nearest && nearest.distRad < 0.22 && !isEcu) ? city.lat : focusLat;
            const centerLon = (nearest && nearest.distRad < 0.22 && !isEcu) ? city.lon : focusLon;
            const rng = _seededRand(_hashId(city ? city.id : 'ECU') + 17);
            const isPod = !isEcu && city && !city.isOffworld && phaseId === 'outpost_pods' && dev < 0.12;
            const gridSpan = isPod ? 0.0028 : (isEcu ? 0.0085 : 0.0062);
            const numRoads = isPod ? 2 : 5;

            for (let ri = -numRoads; ri <= numRoads && listR.length < 130; ri++) {
                const d = (ri / Math.max(1, numRoads)) * gridSpan;
                const infoH = TM.getSurfacePointAndNormal(centerLat + d, centerLon, bodyParams);
                if (!hasLiquid || infoH.height >= seaLevel) {
                    listR.push({
                        pos: infoH.position, normal: infoH.normal,
                        sx: gridSpan * 1.95, sy: 0.00018, sz: 0.00034,
                        color: bodyParams.bodyId === 'thurayya' ? [0.95, 0.84, 0.62] : [0.90, 0.92, 0.94],
                    });
                }
                const infoV = TM.getSurfacePointAndNormal(centerLat, centerLon + d / (Math.PI * 2.0), bodyParams);
                if (!hasLiquid || infoV.height >= seaLevel) {
                    listR.push({
                        pos: infoV.position, normal: infoV.normal,
                        sx: 0.00034, sy: 0.00018, sz: gridSpan * 1.95,
                        color: bodyParams.bodyId === 'thurayya' ? [0.95, 0.84, 0.62] : [0.90, 0.92, 0.94],
                    });
                }
            }

            const targetCount = isPod ? 24 : Math.min(310, Math.floor(56 + dev * 210 + (isEcu ? 50 : 0)));
            for (let bi = 0; bi < targetCount; bi++) {
                const ang = rng() * Math.PI * 2.0;
                const rad = Math.pow(rng(), 0.72) * gridSpan;
                const info = TM.getSurfacePointAndNormal(
                    centerLat + Math.sin(ang) * rad,
                    centerLon + (Math.cos(ang) * rad) / (Math.PI * 2.0),
                    bodyParams
                );
                if ((hasLiquid && info.height < seaLevel) || info.slope > 0.34) continue;

                const distRatio = rad / gridSpan;
                const footprint = isPod ? (0.00048 + rng() * 0.00036) : (0.00042 + rng() * 0.00050 * (0.65 + dev));
                const height = isPod
                    ? (0.00045 + rng() * 0.00035)
                    : (0.00065 + (1.0 - distRatio * 0.62) * (0.0018 + dev * 0.0062) * (0.6 + rng() * 0.95));

                let col;
                if (bodyParams.bodyId === 'thurayya') col = [0.98, 0.78 + 0.15 * rng(), 0.20 + 0.12 * rng()];
                else if (isPod) col = [0.86, 0.89, 0.94];
                else if (orgArch === 'commons_league' || orgArch === 'religious_order') col = [0.34 + 0.16 * rng(), 0.70 + 0.14 * rng(), 0.54];
                else if (orgArch === 'capitalist_syndicate') col = [0.32, 0.68 + 0.2 * rng(), 0.90];
                else col = [0.78, 0.66 + 0.16 * rng(), 0.46];

                if (psi > 0.50) {
                    const sTint = Math.min(0.42, (psi - 0.50) * 0.75);
                    col = [Math.min(1, col[0] + sTint), col[1] * (1 - sTint * 0.35), col[2] * (1 - sTint * 0.45)];
                }
                listB.push({ pos: info.position, normal: info.normal, sx: footprint, sy: height, sz: footprint, color: col });
            }
        }

        // 2. Ground / Street Level: Distance-Culled Multi-Branch Trees & Vegetation
        if (alt <= 0.085) {
            const biomass = bodyParams.biomass || 0.0;
            const vegDensity = bodyParams.bodyId === 'homeworld'
                ? Math.min(1.0, biomass * 2.2 + (orgArch === 'commons_league' ? 0.18 : 0.0))
                : (bodyParams.bodyId === 'thurayya' ? 0.22 : 0.0);

            if (vegDensity > 0.03) {
                const rngV = _seededRand(Math.floor((focusLat + 2) * 10000) ^ Math.floor((focusLon + 2) * 10000));
                const radiusRad = 0.0098;
                const nTrees = Math.min(410, Math.floor(80 + 320 * vegDensity));
                const nVeg = Math.min(490, Math.floor(120 + 360 * vegDensity));
                const isGold = bodyParams.bodyId === 'thurayya';

                for (let ti = 0; ti < nTrees; ti++) {
                    const a = rngV() * Math.PI * 2.0;
                    const d = Math.sqrt(rngV()) * radiusRad;
                    const info = TM.getSurfacePointAndNormal(
                        focusLat + Math.sin(a) * d,
                        focusLon + (Math.cos(a) * d) / (Math.PI * 2.0),
                        bodyParams
                    );
                    if ((hasLiquid && info.height < seaLevel + 0.005) || info.slope > 0.35) continue;
                    const sc = 0.00055 + rngV() * 0.00065;
                    listT.push({
                        pos: info.position, normal: info.normal,
                        sx: sc, sy: sc * (0.9 + 0.35 * rngV()), sz: sc,
                        color: isGold ? [1.0, 0.88, 0.32] : [0.88 + 0.12 * rngV(), 0.94 + 0.06 * rngV(), 0.82],
                    });
                }
                for (let vi = 0; vi < nVeg; vi++) {
                    const a = rngV() * Math.PI * 2.0;
                    const d = Math.sqrt(rngV()) * radiusRad * 1.15;
                    const info = TM.getSurfacePointAndNormal(
                        focusLat + Math.sin(a) * d,
                        focusLon + (Math.cos(a) * d) / (Math.PI * 2.0),
                        bodyParams
                    );
                    if ((hasLiquid && info.height < seaLevel + 0.004) || info.slope > 0.36) continue;
                    const sc = 0.00032 + rngV() * 0.00042;
                    listV.push({
                        pos: info.position, normal: info.normal,
                        sx: sc, sy: sc, sz: sc,
                        color: isGold ? [1.0, 0.84, 0.28] : [0.82, 0.96, 0.78],
                    });
                }
            }
        }

        this.localBuildings = listB;
        this.localRoads = listR;
        this.localTrees = listT;
        this.localVeg = listV;
    }

    _syncMesh(instMesh, items, floatingOrigin) {
        const n = Math.min(instMesh.instanceMatrix.count, items.length);
        instMesh.count = n;
        instMesh.visible = n > 0;
        for (let i = 0; i < n; i++) {
            const it = items[i];
            this._tmpPos.set(it.pos.x - floatingOrigin.x, it.pos.y - floatingOrigin.y, it.pos.z - floatingOrigin.z);
            this._normVec.set(it.normal.x, it.normal.y, it.normal.z).normalize();
            this._tmpQuat.setFromUnitVectors(this._upAxis, this._normVec);
            this._tmpScale.set(it.sx, it.sy, it.sz);
            this._tmpMat.compose(this._tmpPos, this._tmpQuat, this._tmpScale);
            instMesh.setMatrixAt(i, this._tmpMat);
            this._tmpColor.setRGB(it.color[0], it.color[1], it.color[2]);
            instMesh.setColorAt(i, this._tmpColor);
        }
        instMesh.instanceMatrix.needsUpdate = true;
        if (instMesh.instanceColor) instMesh.instanceColor.needsUpdate = true;
    }

    update(simState, focusLat, focusLon, alt, floatingOrigin, bodyParams) {
        const settlements = this.getActiveSettlements(simState, bodyParams);
        const ecuFlag = (bodyParams.bodyId === 'homeworld' && simState && simState.ecumenopolis && simState.ecumenopolis.active) ? 1 : 0;
        const gKey = `${bodyParams.bodyId}|${settlements.length}|${Math.round(alt * 10)}|${ecuFlag}`;
        if (gKey !== this.lastGlobalKey) {
            this.lastGlobalKey = gKey;
            this._rebuildGlobalSkylines(simState, settlements, alt, bodyParams);
        }

        const altBucket = alt > 0.38 ? 0 : (alt > 0.085 ? 1 : 2);
        const lKey = `${bodyParams.bodyId}|${altBucket}|${Math.round(focusLat * 80)}|${Math.round(focusLon * 120)}|${ecuFlag}`;
        if (lKey !== this.lastLocalKey) {
            this.lastLocalKey = lKey;
            this._rebuildLocalProps(simState, settlements, focusLat, focusLon, alt, bodyParams);
        }

        this._syncMesh(this.globalSkylineMesh, this.globalSkylines, floatingOrigin);
        this._syncMesh(this.globalDomeMesh, this.globalDomes, floatingOrigin);
        this._syncMesh(this.roadMesh, this.localRoads, floatingOrigin);
        this._syncMesh(this.buildingMesh, this.localBuildings, floatingOrigin);
        this._syncMesh(this.treeMesh, this.localTrees, floatingOrigin);
        this._syncMesh(this.vegMesh, this.localVeg, floatingOrigin);

        return {
            buildings: this.globalSkylines.length + this.localBuildings.length,
            beacons: this.globalDomes.length,
            roads: this.localRoads.length,
            trees: this.localTrees.length,
            veg: this.localVeg.length,
        };
    }
}

// =============================================================================
// Master WebGPU + TSL Multi-Scale Planet Renderer (with Automatic WebGL Fallback)
// =============================================================================

export class WebGPUPlanetRenderer {
    constructor(canvas) {
        this.canvas = canvas;
        this.activeBackend = 'initializing';
        this.ready = false;
        this.failed = false;

        this.activeBodyId = 'homeworld';
        this.focusLat = 0.16;
        this.focusLon = 0.25;
        this.altitude = 1.65;
        this.targetLat = 0.16;
        this.targetLon = 0.25;
        this.targetAlt = 1.65;

        this.isDragging = false;
        this.wasDragged = false;
        this.lastMouseX = 0;
        this.lastMouseY = 0;
        this.lastPinchDist = null;
        this.lastState = null;
        this.startTime = performance.now();
        this.reducedMotion = Boolean(
            window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches
        );

        this._bindEvents();
        this._initAsync();
    }

    async _initAsync() {
        try {
            this.renderer = new THREE.WebGPURenderer({
                canvas: this.canvas,
                antialias: true,
                powerPreference: 'high-performance',
            });
            this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
            this.renderer.toneMappingExposure = 1.08;
            this.renderer.setClearColor(0x02040a, 1.0);
            await this.renderer.init();

            const isWebGPU = Boolean(
                this.renderer.backend &&
                (this.renderer.backend.isWebGPUBackend || String(this.renderer.backend.constructor?.name || '').includes('WebGPU'))
            );
            this.activeBackend = isWebGPU ? 'webgpu' : 'webgl';

            this.scene = new THREE.Scene();
            this.camera = new THREE.PerspectiveCamera(44, 1.5, 0.0002, 65.0);

            // PBR Lighting rig
            this.sunLight = new THREE.DirectionalLight(0xfff6e5, 2.35);
            this.sunLight.position.set(-14.5, 8.0, 18.75);
            this.scene.add(this.sunLight);
            this.hemiLight = new THREE.HemisphereLight(0x6ba8ff, 0x162033, 0.42);
            this.scene.add(this.hemiLight);

            // Shared TSL Uniforms
            this.uLightDir = uniform(new THREE.Vector3(-0.58, 0.32, 0.75).normalize());
            this.uFloatingOrigin = uniform(new THREE.Vector3(0, 0, 0));
            this.uTime = uniform(0.0);
            this.uCityLightColor = uniform(new THREE.Color(1.0, 0.76, 0.32));
            this.uIsGold = uniform(0.0);
            this.uUseRock = uniform(0.0);
            this.uAtmoColor = uniform(new THREE.Color(0.26, 0.60, 0.98));
            this.uAtmoOpacity = uniform(0.45);
            this.uCloudColor = uniform(new THREE.Color(0.96, 0.98, 1.0));
            this.uCloudOpacity = uniform(0.25);
            this.uWindAmp = uniform(this.reducedMotion ? 0.0 : 0.065);

            // Load local CC0 PBR textures first so TSL graphs compile with full triplanar/AO/roughness bindings
            this.pbrSlots = {};
            this.pbrLoadedSlots = 0;
            this.pbrTotalSlots = 0;
            await this._loadLocalPBRMaps();

            // Live 128x64 Coriolis Weather DataTexture (R=cloud, G=storm, B=lightning, A=wind)
            const initWeatherData = new Uint8Array(128 * 64 * 4);
            this.weatherTex = new THREE.DataTexture(initWeatherData, 128, 64, THREE.RGBAFormat);
            this.weatherTex.wrapS = THREE.RepeatWrapping;
            this.weatherTex.wrapT = THREE.ClampToEdgeWrapping;
            this.weatherTex.magFilter = THREE.LinearFilter;
            this.weatherTex.minFilter = THREE.LinearFilter;
            this.weatherTex.needsUpdate = true;
            this._weatherPollTimer = setInterval(() => this._refreshWeatherTexture(), 3000);
            this._refreshWeatherTexture();

            // Build TSL Node Materials using loaded PBR slots (falls back cleanly to procedural TSL when empty)
            this.terrainMat = _createTerrainTSLMaterial(
                this.uLightDir, this.uFloatingOrigin, this.uTime, this.uCityLightColor,
                this.uIsGold, this.uUseRock, this.pbrSlots
            );
            this.atmoMat = _createAtmosphereTSLMaterial(this.uLightDir, this.uAtmoColor, this.uAtmoOpacity);
            this.cloudMat = _createCloudTSLMaterial(this.uLightDir, this.uCloudColor, this.uCloudOpacity, this.uTime, this.weatherTex);
            this.facadeMat = _createBuildingTSLMaterial(
                this.uLightDir, this.uFloatingOrigin, true, this.pbrSlots.metal || null, 1800.0, false
            );
            this.solidMat = _createBuildingTSLMaterial(
                this.uLightDir, this.uFloatingOrigin, false, this.pbrSlots.concrete || null, 1600.0, false
            );
            this.roadMat = _createBuildingTSLMaterial(
                this.uLightDir, this.uFloatingOrigin, false, this.pbrSlots.asphalt || null, 2200.0, true
            );
            this.treeMat = _createTreeTSLMaterial(this.uTime, this.uWindAmp);

            this.lod = new WebGPUPlanetLOD(this.terrainMat, this.atmoMat, this.cloudMat);
            this.props = new WebGPUSurfaceProps(this.facadeMat, this.solidMat, this.treeMat, this.roadMat);
            this.scene.add(this.lod.group);
            this.scene.add(this.props.group);

            this._initStarfieldAndCompanion();
            this.ready = true;
        } catch (err) {
            console.warn('[WebGPUPlanetRenderer] WebGPU/WebGL2 init failed, falling back to legacy renderer:', err);
            this.failed = true;
            this.activeBackend = 'fallback';
            if (typeof window.PlanetRenderer3D === 'function') {
                this._fallbackRenderer = new window.PlanetRenderer3D(this.canvas);
            }
        }
    }

    _initStarfieldAndCompanion() {
        // 2,200 multi-spectral stars
        const STAR_COUNT = 2200;
        const pos = new Float32Array(STAR_COUNT * 3);
        const col = new Float32Array(STAR_COUNT * 3);
        const rand = _seededRand(918273);
        const pals = [
            [0.68, 0.82, 1.00], [0.92, 0.96, 1.00], [1.00, 0.96, 0.86],
            [1.00, 0.84, 0.58], [1.00, 0.68, 0.48], [0.82, 0.72, 1.00],
        ];
        for (let i = 0; i < STAR_COUNT; i++) {
            const u = i % 3 === 0 ? (rand() - 0.5) * 0.34 : (rand() * 2.0 - 1.0);
            const theta = rand() * Math.PI * 2.0;
            const s = Math.sqrt(Math.max(0.0, 1.0 - u * u));
            const rawX = s * Math.cos(theta), rawY = u, rawZ = s * Math.sin(theta);
            const tilt = 0.48;
            pos[i * 3]     = rawX * 26.0;
            pos[i * 3 + 1] = (rawY * Math.cos(tilt) - rawZ * Math.sin(tilt)) * 26.0;
            pos[i * 3 + 2] = (rawY * Math.sin(tilt) + rawZ * Math.cos(tilt)) * 26.0;
            const p = pals[Math.floor(rand() * pals.length)];
            const b = 0.55 + 0.45 * rand();
            col[i * 3] = p[0] * b; col[i * 3 + 1] = p[1] * b; col[i * 3 + 2] = p[2] * b;
        }
        const sGeom = new THREE.BufferGeometry();
        sGeom.setAttribute('position', new THREE.BufferAttribute(pos, 3));
        sGeom.setAttribute('color', new THREE.BufferAttribute(col, 3));
        const sMat = new THREE.PointsMaterial({ size: 0.12, vertexColors: true, transparent: true, opacity: 0.92, depthWrite: false });
        this.starPoints = new THREE.Points(sGeom, sMat);
        this.starPoints.frustumCulled = false;
        this.scene.add(this.starPoints);

        // Orbiting Binary Companion Sphere (Thurayya / Qamar) + Space Cargo
        const cGeom = new THREE.SphereGeometry(0.36, 28, 20);
        this.companionMat = new THREE.MeshStandardNodeMaterial({ color: 0xf6c438, roughness: 0.42, metalness: 0.52 });
        this.companionMesh = new THREE.Mesh(cGeom, this.companionMat);
        this.companionMesh.frustumCulled = false;
        this.scene.add(this.companionMesh);

        const shipGeom = new THREE.ConeGeometry(0.022, 0.055, 4);
        const shipMat = new THREE.MeshStandardNodeMaterial({ color: 0xfde047, roughness: 0.35, metalness: 0.72 });
        this.spaceCargoMesh = new THREE.InstancedMesh(shipGeom, shipMat, 12);
        this.spaceCargoMesh.frustumCulled = false;
        this.spaceCargoMesh.visible = false;
        this.scene.add(this.spaceCargoMesh);

        this._exMat = new THREE.Matrix4();
        this._exQuat = new THREE.Quaternion();
        this._exPos = new THREE.Vector3();
        this._exScl = new THREE.Vector3();
        this._exCol = new THREE.Color();
    }

    async _loadLocalPBRMaps() {
        try {
            const res = await fetch('/static/assets/textures/pbr/manifest.json', { cache: 'force-cache' });
            if (!res.ok) return;
            const manifest = await res.json();
            const slots = (manifest && manifest.slots) ? manifest.slots : {};
            const slotNames = Object.keys(slots);
            this.pbrTotalSlots = slotNames.length;
            if (!slotNames.length) return;

            const loader = new THREE.TextureLoader();
            const loadTex = (url, colorSpace, repeatX = 1, repeatY = 1) => new Promise((resolve) => {
                if (typeof url !== 'string' || !url.startsWith('/static/')) {
                    resolve(null);
                    return;
                }
                loader.load(
                    url,
                    (tex) => {
                        tex.colorSpace = colorSpace === 'sRGB' ? THREE.SRGBColorSpace : THREE.NoColorSpace;
                        tex.wrapS = THREE.RepeatWrapping;
                        tex.wrapT = THREE.RepeatWrapping;
                        tex.repeat.set(repeatX, repeatY);
                        tex.anisotropy = 4;
                        resolve(tex);
                    },
                    undefined,
                    () => resolve(null)
                );
            });

            const repeatBySlot = {
                ground: [2, 2],
                rock: [2, 2],
                grass: [2, 2],
                sand: [2, 2],
                snow: [2, 2],
                asphalt: [3, 3],
                metal: [2, 2],
                concrete: [2, 2],
            };

            await Promise.all(slotNames.map(async (slotName) => {
                const slot = slots[slotName];
                if (!slot || !slot.maps) return;
                const rep = repeatBySlot[slotName] || [1, 1];
                const loaded = {};
                let anyLoaded = false;
                for (const [mapKey, meta] of Object.entries(slot.maps)) {
                    if (!meta || !meta.url) continue;
                    const tex = await loadTex(meta.url, meta.color_space || 'linear', rep[0], rep[1]);
                    if (tex) {
                        loaded[mapKey] = tex;
                        anyLoaded = true;
                    }
                }
                if (anyLoaded) {
                    this.pbrSlots[slotName] = loaded;
                    this.pbrLoadedSlots = Object.keys(this.pbrSlots).length;
                }
            }));
        } catch (err) {
            // Safe fallback: procedural TSL materials remain active
            console.warn('[WebGPUPlanetRenderer] Local PBR manifest unavailable, using procedural TSL materials:', err);
        }
    }

    _applyTerrainPBRSlot(bodyId) {
        if (this.uUseRock) {
            this.uUseRock.value = (bodyId && bodyId !== 'homeworld' && bodyId !== 'thurayya') ? 1.0 : 0.0;
        }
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

        window.addEventListener('mouseup', () => { this.isDragging = false; });

        c.addEventListener('wheel', (e) => {
            e.preventDefault();
            const factor = e.deltaY < 0 ? 0.78 : 1.28;
            this.targetAlt = Math.max(0.0038, Math.min(3.2, this.targetAlt * factor));
        }, { passive: false });

        // Touch pan & pinch-to-zoom fallback
        c.addEventListener('touchstart', (e) => {
            if (e.touches.length === 1) {
                this.isDragging = true;
                this.lastMouseX = e.touches[0].clientX;
                this.lastMouseY = e.touches[0].clientY;
                this.lastPinchDist = null;
            } else if (e.touches.length === 2) {
                this.isDragging = false;
                this.lastPinchDist = Math.hypot(
                    e.touches[0].clientX - e.touches[1].clientX,
                    e.touches[0].clientY - e.touches[1].clientY
                );
            }
        }, { passive: true });

        c.addEventListener('touchmove', (e) => {
            if (e.touches.length === 1 && this.isDragging) {
                const dx = e.touches[0].clientX - this.lastMouseX;
                const dy = e.touches[0].clientY - this.lastMouseY;
                this.lastMouseX = e.touches[0].clientX;
                this.lastMouseY = e.touches[0].clientY;
                const panScale = Math.max(0.00008, Math.min(0.0042, this.altitude * 0.0022));
                this.targetLon = (this.targetLon - dx * panScale * 0.45 + 1.0) % 1.0;
                this.targetLat = Math.max(-1.38, Math.min(1.38, this.targetLat + dy * panScale));
            } else if (e.touches.length === 2 && this.lastPinchDist) {
                const dist = Math.hypot(
                    e.touches[0].clientX - e.touches[1].clientX,
                    e.touches[0].clientY - e.touches[1].clientY
                );
                const ratio = this.lastPinchDist / Math.max(1, dist);
                this.targetAlt = Math.max(0.0038, Math.min(3.2, this.targetAlt * ratio));
                this.lastPinchDist = dist;
            }
        }, { passive: true });

        c.addEventListener('touchend', () => {
            this.isDragging = false;
            this.lastPinchDist = null;
        }, { passive: true });

        // Click settlement/district to focus & smoothly zoom
        c.addEventListener('click', () => {
            if (this.wasDragged || !this.lastState || !this.props || !window.TerrainMath) return;
            const bodyParams = this._buildBodyParams(this.lastState);
            const settlements = this.props.getActiveSettlements(this.lastState, bodyParams);
            if (!settlements.length) return;

            const fVec = window.TerrainMath.latLonToUnitVec(this.focusLat, this.focusLon);
            let best = null, bestDot = 0.80;
            for (const s of settlements) {
                const cVec = window.TerrainMath.latLonToUnitVec(s.lat, s.lon);
                const d = fVec.x * cVec.x + fVec.y * cVec.y + fVec.z * cVec.z;
                if (d > bestDot && Math.abs(s.lat - this.focusLat) + Math.abs(s.lon - this.focusLon) > 0.012) {
                    bestDot = d;
                    best = s;
                }
            }
            if (best && this.altitude > 0.14) {
                this.focusOnLatLon(best.lat, best.lon, 0.075);
            }
        });

        // Keyboard navigation (WASD / Arrows pan, +/- zoom, R reset, 1-4 altitude bands)
        window.addEventListener('keydown', (e) => {
            if (e.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return;
            if (this.canvas.style.display === 'none') return;
            const step = Math.max(0.0005, Math.min(0.045, this.altitude * 0.04));
            switch (e.key) {
                case 'ArrowLeft': case 'a': case 'A': this.targetLon = (this.targetLon - step * 0.5 + 1.0) % 1.0; break;
                case 'ArrowRight': case 'd': case 'D': this.targetLon = (this.targetLon + step * 0.5) % 1.0; break;
                case 'ArrowUp': case 'w': case 'W': this.targetLat = Math.min(1.38, this.targetLat + step); break;
                case 'ArrowDown': case 's': case 'S': this.targetLat = Math.max(-1.38, this.targetLat - step); break;
                case '+': case '=': case 'e': case 'E': this.targetAlt = Math.max(0.0038, this.targetAlt * 0.78); break;
                case '-': case '_': case 'q': case 'Q': this.targetAlt = Math.min(3.2, this.targetAlt * 1.28); break;
                case 'r': case 'R': this.resetOrbit(); break;
                case '1': this.targetAlt = 1.65; break; // Orbital
                case '2': this.targetAlt = 0.28; break; // Regional
                case '3': this.targetAlt = 0.075; break; // City / District
                case '4': this.targetAlt = 0.016; break; // Ground / Street
                default: return;
            }
        });
    }

    setActiveBody(bodyId) {
        this.activeBodyId = bodyId || 'homeworld';
        if (this._fallbackRenderer) this._fallbackRenderer.setActiveBody(bodyId);
        if (this.lod) this.lod.stateSignature = '';
        if (this.props) { this.props.lastGlobalKey = ''; this.props.lastLocalKey = ''; }
        this._applyTerrainPBRSlot(this.activeBodyId);
        this.focusLat = 0.16;
        this.targetLat = 0.16;
        this.targetAlt = 1.55;
    }

    focusOnLatLon(lat, lon, targetAlt = 0.075) {
        if (this._fallbackRenderer) this._fallbackRenderer.focusOnLatLon(lat, lon, targetAlt);
        this.targetLat = Math.max(-1.38, Math.min(1.38, lat));
        this.targetLon = ((lon % 1.0) + 1.0) % 1.0;
        this.targetAlt = Math.max(0.0038, Math.min(3.2, targetAlt));
    }

    resetOrbit() {
        if (this._fallbackRenderer) this._fallbackRenderer.resetOrbit();
        this.targetLat = 0.15;
        this.targetAlt = 1.65;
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

        if (this.failed) {
            if (this._fallbackRenderer) this._fallbackRenderer.render(state);
            return;
        }
        if (!this.ready || !window.TerrainMath) return;

        // Smooth interpolation (snappier when prefers-reduced-motion is active)
        const lerpAlpha = this.reducedMotion ? 0.55 : 0.14;
        this.focusLat += (this.targetLat - this.focusLat) * lerpAlpha;
        let dLon = this.targetLon - this.focusLon;
        if (dLon > 0.5) dLon -= 1.0;
        if (dLon < -0.5) dLon += 1.0;
        this.focusLon = (this.focusLon + dLon * lerpAlpha + 1.0) % 1.0;
        this.altitude += (this.targetAlt - this.altitude) * lerpAlpha;

        if (!this.isDragging && !this.reducedMotion && this.altitude > 0.65) {
            const rotRate = state.running ? 0.00055 * Math.min(2.2, 0.5 + state.speed / 8.0) : 0.00022;
            this.targetLon = (this.targetLon + rotRate) % 1.0;
            this.focusLon = (this.focusLon + rotRate) % 1.0;
        }

        const bodyParams = this._buildBodyParams(state);
        const surfInfo = window.TerrainMath.getSurfacePointAndNormal(this.focusLat, this.focusLon, bodyParams);
        const surfPos = new THREE.Vector3(surfInfo.position.x, surfInfo.position.y, surfInfo.position.z);
        const upVec = new THREE.Vector3(surfInfo.up.x, surfInfo.up.y, surfInfo.up.z).normalize();

        const polarY = new THREE.Vector3(0, 1, 0);
        const east = new THREE.Vector3().crossVectors(polarY, upVec);
        if (east.length() < 1e-4) east.set(1, 0, 0);
        east.normalize();
        const north = new THREE.Vector3().crossVectors(upVec, east).normalize();

        const surfaceBlend = Math.max(0.0, Math.min(1.0, (0.28 - this.altitude) / 0.20));
        const streetTiltBlend = Math.max(0.0, Math.min(1.0, (0.11 - this.altitude) / 0.09));

        const orbitalCamPos = upVec.clone().multiplyScalar(1.0 + this.altitude);
        const closeCamPos = surfPos.clone()
            .add(upVec.clone().multiplyScalar(this.altitude))
            .sub(north.clone().multiplyScalar(streetTiltBlend * this.altitude * 0.92));
        const camWorldPos = orbitalCamPos.lerp(closeCamPos, surfaceBlend);

        const floatingOrigin = new THREE.Vector3(0, 0, 0).lerp(surfPos, surfaceBlend);
        const closeTarget = surfPos.clone().add(north.clone().multiplyScalar(streetTiltBlend * this.altitude * 0.60));
        const targetWorld = new THREE.Vector3(0, 0, 0).lerp(closeTarget, surfaceBlend);
        const camUp = polarY.clone().lerp(upVec, streetTiltBlend).normalize();

        this.camera.aspect = w / Math.max(1, h);
        this.camera.near = Math.max(0.00015, this.altitude * 0.018);
        this.camera.far = 65.0;
        this.camera.updateProjectionMatrix();
        this.camera.position.subVectors(camWorldPos, floatingOrigin);
        this.camera.up.copy(camUp);
        this.camera.lookAt(targetWorld.sub(floatingOrigin));

        const tSec = (performance.now() - this.startTime) * 0.001;
        this.uTime.value = tSec;
        this.uFloatingOrigin.value.copy(floatingOrigin);

        const isThurayya = bodyParams.bodyId === 'thurayya';
        this.uIsGold.value = isThurayya ? 1.0 : 0.0;
        this.uUseRock.value = (bodyParams.bodyId !== 'homeworld' && !isThurayya) ? 1.0 : 0.0;
        this.uCityLightColor.value.setRGB(
            isThurayya ? 1.0 : 1.0,
            isThurayya ? 0.92 : 0.76,
            isThurayya ? 0.48 : 0.32
        );
        this.uAtmoColor.value.setRGB(
            isThurayya ? 0.98 : (bodyParams.bodyId === 'ares_basin' ? 0.86 : 0.26),
            isThurayya ? 0.78 : (bodyParams.bodyId === 'ares_basin' ? 0.46 : 0.60),
            isThurayya ? 0.20 : (bodyParams.bodyId === 'ares_basin' ? 0.24 : 0.98)
        );
        this.uCloudColor.value.setRGB(
            isThurayya ? 1.0 : 0.96,
            isThurayya ? 0.88 : 0.98,
            isThurayya ? 0.45 : 1.0
        );

        const lodStats = this.lod.update(camWorldPos, floatingOrigin, bodyParams, state, this.altitude);
        this.uAtmoOpacity.value = Math.min(0.68, lodStats.pres * 0.48);
        this.uCloudOpacity.value = Math.min(0.44, 0.22 + lodStats.pres * 0.18) * lodStats.cloudFade;

        const propStats = this.props.update(state, this.focusLat, this.focusLon, this.altitude, floatingOrigin, bodyParams);

        // Starfield centered on camera
        if (this.starPoints) {
            this.starPoints.position.copy(this.camera.position);
        }

        // Companion Binary World (Thurayya / Qamar)
        if (this.companionMesh && (bodyParams.bodyId === 'homeworld' || bodyParams.bodyId === 'thurayya')) {
            const compAng = tSec * 0.28 + 0.8;
            const compX = Math.cos(compAng) * 5.2, compY = 0.55, compZ = Math.sin(compAng) * 5.2;

            this.companionMesh.position.set(compX - floatingOrigin.x, compY - floatingOrigin.y, compZ - floatingOrigin.z);
            this.companionMesh.visible = this.altitude > 0.20;
            this.companionMat.color.setHex(isThurayya ? 0x3b82f6 : 0xf6c438);

            const hasTraffic = (state.solar_system && state.solar_system.colonized_count > 0)
                || (state.technology && (state.technology.unlocked || []).includes('rocketry'));
            if (this.spaceCargoMesh && this.altitude > 0.20 && hasTraffic) {
                const nS = 8;
                this.spaceCargoMesh.count = nS;
                for (let si = 0; si < nS; si++) {
                    const u = 0.22 + 0.68 * ((tSec * 0.18 + si / nS) % 1.0);
                    this._exPos.set(
                        compX * u - floatingOrigin.x,
                        compY * u + Math.sin(u * Math.PI) * 0.38 - floatingOrigin.y,
                        compZ * u - floatingOrigin.z
                    );
                    this._exScl.set(1, 1, 1);
                    this._exMat.compose(this._exPos, this._exQuat, this._exScl);
                    this.spaceCargoMesh.setMatrixAt(si, this._exMat);
                }
                this.spaceCargoMesh.instanceMatrix.needsUpdate = true;
                this.spaceCargoMesh.visible = true;
            } else if (this.spaceCargoMesh) {
                this.spaceCargoMesh.visible = false;
            }
        } else if (this.companionMesh) {
            this.companionMesh.visible = false;
            if (this.spaceCargoMesh) this.spaceCargoMesh.visible = false;
        }

        this.renderer.setSize(w, h, false);
        this.renderer.render(this.scene, this.camera);
        this._updateTelemetryHUD(bodyParams, surfInfo, lodStats, propStats);
    }

    dispose() {
        if (this._weatherPollTimer) {
            clearInterval(this._weatherPollTimer);
            this._weatherPollTimer = null;
        }
    }

    async _refreshWeatherTexture() {
        if (window.app && (window.app.activeView !== '3d' || this.activeBodyId !== 'homeworld')) return;
        if (!this.weatherTex || !this.weatherTex.image || !this.weatherTex.image.data) return;
        try {
            const res = await fetch('/api/weather');
            if (!res.ok) return;
            const data = await res.json();
            if (!data.rgba_b64) return;
            const bin = atob(data.rgba_b64);
            const buf = this.weatherTex.image.data;
            const n = Math.min(buf.length, bin.length);
            for (let i = 0; i < n; i++) {
                buf[i] = bin.charCodeAt(i);
            }
            this.weatherTex.needsUpdate = true;
            this.weatherSummary = data;
        } catch (_err) {
            // Silent fallback to procedural TSL clouds
        }
    }

    _updateTelemetryHUD(bodyParams, surfInfo, lodStats, propStats) {
        const el = document.getElementById('webgl-lod-telemetry');
        if (!el) return;
        const band = this._getAltitudeBand(this.altitude);
        const altKm = Math.round(this.altitude * 6371);
        const altStr = altKm >= 100
            ? `${altKm.toLocaleString()} km`
            : `${Math.max(15, Math.round(this.altitude * 6371000)).toLocaleString()} m`;
        const instTotal = propStats.buildings + propStats.beacons + propStats.roads + propStats.trees + propStats.veg;
        const pbrStr = this.pbrTotalSlots > 0
            ? ` | PBR: ${this.pbrLoadedSlots}/${this.pbrTotalSlots}`
            : ' | PBR: procedural';
        el.textContent =
            `Backend: ${this.activeBackend.toUpperCase()} | Body: ${bodyParams.bodyId} | ${band} (${altStr}) | ` +
            `LOD L${lodStats.maxLevel} (${lodStats.activePatches} patches) | ` +
            `Instances: ${instTotal} (B:${propStats.buildings} R:${propStats.roads} T:${propStats.trees} V:${propStats.veg}) | ` +
            `Elev: ${surfInfo.height.toFixed(3)}${pbrStr}`;
    }
}

window.WebGPUPlanetRenderer = WebGPUPlanetRenderer;
// Upgrade active DashboardController renderer seamlessly with a fresh unclaimed canvas so WebGPU context creation never collides with WebGL1/2
function _upgradeDashboardRenderer() {
    if (!window.app || !window.app.canvas3D) return false;
    if (window.app.renderer3D instanceof WebGPUPlanetRenderer) return true;
    const oldCanvas = window.app.canvas3D;
    const prevBody = window.app.renderer3D ? window.app.renderer3D.activeBodyId : 'homeworld';
    const freshCanvas = oldCanvas.cloneNode(false);
    freshCanvas.width = oldCanvas.width;
    freshCanvas.height = oldCanvas.height;
    if (oldCanvas.parentNode) {
        oldCanvas.parentNode.replaceChild(freshCanvas, oldCanvas);
    }
    window.app.canvas3D = freshCanvas;
    window.app.renderer3D = new WebGPUPlanetRenderer(freshCanvas);
    window.app.renderer3D.setActiveBody(prevBody);
    return true;
}

if (!_upgradeDashboardRenderer()) {
    window.addEventListener('DOMContentLoaded', () => {
        if (!_upgradeDashboardRenderer()) {
            setTimeout(_upgradeDashboardRenderer, 0);
        }
    });
}
