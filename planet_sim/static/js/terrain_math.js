/**
 * planet_sim/static/js/terrain_math.js
 * Deterministic 3D Multi-Octave / Ridged Noise & Shared `getTerrainHeight(lat, lon, bodyParams)`.
 *
 * Shared identically between the Cube-Sphere Quadtree LOD terrain mesh and all
 * surface object placement (roads, buildings, pods, trees, vegetation) so props
 * never float or sink on slopes. 100% offline, zero external dependencies.
 */

(function (global) {
    'use strict';

    function _hash3(ix, iy, iz, seed) {
        let h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) | 0;
        h = (h ^ (h >> 13)) * 1274126177;
        h = h ^ (h >> 16);
        return (h >>> 0) / 4294967295.0;
    }

    function _fade(t) {
        return t * t * t * (t * (t * 6 - 15) + 10);
    }

    function _lerp(a, b, t) {
        return a + (b - a) * t;
    }

    function noise3D(x, y, z, seed = 42) {
        const ix = Math.floor(x);
        const iy = Math.floor(y);
        const iz = Math.floor(z);
        const fx = _fade(x - ix);
        const fy = _fade(y - iy);
        const fz = _fade(z - iz);

        const n000 = _hash3(ix, iy, iz, seed);
        const n100 = _hash3(ix + 1, iy, iz, seed);
        const n010 = _hash3(ix, iy + 1, iz, seed);
        const n110 = _hash3(ix + 1, iy + 1, iz, seed);
        const n001 = _hash3(ix, iy, iz + 1, seed);
        const n101 = _hash3(ix + 1, iy, iz + 1, seed);
        const n011 = _hash3(ix, iy + 1, iz + 1, seed);
        const n111 = _hash3(ix + 1, iy + 1, iz + 1, seed);

        const nx00 = _lerp(n000, n100, fx);
        const nx10 = _lerp(n010, n110, fx);
        const nx01 = _lerp(n001, n101, fx);
        const nx11 = _lerp(n011, n111, fx);

        const nxy0 = _lerp(nx00, nx10, fy);
        const nxy1 = _lerp(nx01, nx11, fy);
        return _lerp(nxy0, nxy1, fz) * 2.0 - 1.0;
    }

    function fbm3D(x, y, z, octaves = 5, seed = 42) {
        let sum = 0.0;
        let amp = 0.5;
        let freq = 1.0;
        let norm = 0.0;
        for (let i = 0; i < octaves; i++) {
            sum += amp * noise3D(x * freq, y * freq, z * freq, seed + i * 101);
            norm += amp;
            amp *= 0.5;
            freq *= 2.07;
        }
        return sum / (norm || 1.0);
    }

    function ridged3D(x, y, z, octaves = 4, seed = 1337) {
        let sum = 0.0;
        let amp = 0.5;
        let freq = 1.0;
        let norm = 0.0;
        for (let i = 0; i < octaves; i++) {
            const v = 1.0 - Math.abs(noise3D(x * freq, y * freq, z * freq, seed + i * 173));
            sum += amp * v * v;
            norm += amp;
            amp *= 0.5;
            freq *= 2.13;
        }
        return (sum / (norm || 1.0)) * 2.0 - 1.0;
    }

    function latLonToUnitVec(lat, lon) {
        // lat in [-PI/2, PI/2], lon in [0, 1)
        const theta = lon * Math.PI * 2.0;
        const cosLat = Math.cos(lat);
        return {
            x: cosLat * Math.cos(theta),
            y: Math.sin(lat),
            z: cosLat * Math.sin(theta),
        };
    }

    function unitVecToLatLon(x, y, z) {
        const r = Math.hypot(x, y, z) || 1.0;
        const lat = Math.asin(Math.max(-1.0, Math.min(1.0, y / r)));
        let lon = Math.atan2(z, x) / (Math.PI * 2.0);
        if (lon < 0) lon += 1.0;
        return { lat, lon };
    }

    function _sampleGridBilinear(elevGrid, gridW, gridH, lat, lon) {
        let u = ((lon % 1.0) + 1.0) % 1.0;
        const v = Math.max(0.0, Math.min(0.9999, lat / Math.PI + 0.5));
        const gx = u * gridW;
        const gy = v * (gridH - 1);
        const x0 = Math.floor(gx) % gridW;
        const x1 = (x0 + 1) % gridW;
        const y0 = Math.min(gridH - 1, Math.max(0, Math.floor(gy)));
        const y1 = Math.min(gridH - 1, y0 + 1);
        const tx = gx - Math.floor(gx);
        const ty = gy - y0;

        const h00 = elevGrid[y0][x0];
        const h10 = elevGrid[y0][x1];
        const h01 = elevGrid[y1][x0];
        const h11 = elevGrid[y1][x1];
        const h0 = h00 + (h10 - h00) * tx;
        const h1 = h01 + (h11 - h01) * tx;
        return h0 + (h1 - h0) * ty;
    }

    /**
     * Deterministic terrain height in normalized planetary units [~0.0 .. ~1.0].
     * Mirrors `world_meta.elevation` on homeworld while adding deterministic
     * multi-octave + ridged micro-detail for close-range city & ground LODs.
     */
    function getTerrainHeight(lat, lon, bodyParams) {
        const p = bodyParams || {};
        const seed = p.seed || 42;
        const seaLevel = p.seaLevel !== undefined ? p.seaLevel : 0.40;
        const vec = latLonToUnitVec(lat, lon);

        let baseH;
        if (p.bodyId === 'homeworld' && p.elevGrid && p.gridW && p.gridH) {
            baseH = _sampleGridBilinear(p.elevGrid, p.gridW, p.gridH, lat, lon);
        } else {
            // Procedural off-world body relief (craters, basins, ridges)
            const bodySeed = seed + _hashString(p.bodyId || 'homeworld');
            const macro = fbm3D(vec.x * 2.2, vec.y * 2.2, vec.z * 2.2, 4, bodySeed);
            const ridge = ridged3D(vec.x * 4.1, vec.y * 4.1, vec.z * 4.1, 3, bodySeed + 71);
            const craterNoise = Math.abs(noise3D(vec.x * 8.5, vec.y * 8.5, vec.z * 8.5, bodySeed + 313));
            const craterBowl = craterNoise < 0.16 ? -0.10 * (1.0 - craterNoise / 0.16) : 0.0;
            baseH = 0.45 + 0.24 * macro + 0.12 * ridge + craterBowl;
        }

        // High-frequency detail for regional/city/ground LODs (zero-mean weighted so macro coastlines match)
        const detail = fbm3D(vec.x * 18.0, vec.y * 18.0, vec.z * 18.0, 3, seed + 509);
        const microRidge = ridged3D(vec.x * 42.0, vec.y * 42.0, vec.z * 42.0, 2, seed + 991);
        const ampScale = p.bodyId === 'homeworld' ? 0.032 : 0.045;
        let h = baseH + ampScale * (0.65 * detail + 0.35 * microRidge);

        // Clamp ocean floor slightly below seaLevel so ocean/liquid stays flat at seaLevel surface
        if (p.clampSeaSurface && h < seaLevel) {
            return seaLevel;
        }
        return Math.max(0.0, Math.min(1.15, h));
    }

    /**
     * Converts normalized height into radial displacement relative to unit planet radius (1.0).
     */
    function getRadialRadius(lat, lon, bodyParams) {
        const p = bodyParams || {};
        const seaLevel = p.seaLevel !== undefined ? p.seaLevel : 0.40;
        const reliefAmp = p.reliefAmp !== undefined ? p.reliefAmp : 0.045;
        const h = getTerrainHeight(lat, lon, p);
        const effectiveH = (p.hasLiquid !== false && h < seaLevel) ? seaLevel : h;
        return 1.0 + (effectiveH - seaLevel) * reliefAmp;
    }

    function getSurfacePointAndNormal(lat, lon, bodyParams) {
        const eps = 0.00045;
        const p0 = latLonToUnitVec(lat, lon);
        const r0 = getRadialRadius(lat, lon, bodyParams);

        const pLat = latLonToUnitVec(Math.min(Math.PI * 0.499, lat + eps), lon);
        const rLat = getRadialRadius(Math.min(Math.PI * 0.499, lat + eps), lon, bodyParams);

        const pLon = latLonToUnitVec(lat, lon + eps / (Math.PI * 2.0));
        const rLon = getRadialRadius(lat, lon + eps / (Math.PI * 2.0), bodyParams);

        const v0 = { x: p0.x * r0, y: p0.y * r0, z: p0.z * r0 };
        const dLat = { x: pLat.x * rLat - v0.x, y: pLat.y * rLat - v0.y, z: pLat.z * rLat - v0.z };
        const dLon = { x: pLon.x * rLon - v0.x, y: pLon.y * rLon - v0.y, z: pLon.z * rLon - v0.z };

        // Cross product dLon x dLat points outward
        let nx = dLon.y * dLat.z - dLon.z * dLat.y;
        let ny = dLon.z * dLat.x - dLon.x * dLat.z;
        let nz = dLon.x * dLat.y - dLon.y * dLat.x;
        const len = Math.hypot(nx, ny, nz) || 1.0;
        nx /= len; ny /= len; nz /= len;
        if (nx * p0.x + ny * p0.y + nz * p0.z < 0) {
            nx = -nx; ny = -ny; nz = -nz;
        }
        const slope = 1.0 - Math.max(0.0, nx * p0.x + ny * p0.y + nz * p0.z);
        return {
            position: v0,
            normal: { x: nx, y: ny, z: nz },
            up: p0,
            radius: r0,
            height: getTerrainHeight(lat, lon, bodyParams),
            slope,
        };
    }

    function _hashString(str) {
        let h = 2166136261;
        for (let i = 0; i < str.length; i++) {
            h ^= str.charCodeAt(i);
            h = Math.imul(h, 16777619);
        }
        return h >>> 0;
    }

    global.TerrainMath = {
        noise3D,
        fbm3D,
        ridged3D,
        latLonToUnitVec,
        unitVecToLatLon,
        getTerrainHeight,
        getRadialRadius,
        getSurfacePointAndNormal,
    };
})(window);
