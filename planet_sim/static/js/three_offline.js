/**
 * planet_sim/static/js/three_offline.js
 * 100% Offline, Zero-CDN WebGL Rendering Core exposing a Three.js-compatible API:
 *   THREE.Vector3, THREE.Matrix4, THREE.Quaternion, THREE.Color,
 *   THREE.BufferGeometry, THREE.ShaderMaterial, THREE.Mesh, THREE.InstancedMesh,
 *   THREE.PerspectiveCamera, THREE.Scene, THREE.WebGLRenderer
 *
 * Supports WebGL2 native instancing (`drawElementsInstanced`) as well as WebGL1
 * `ANGLE_instanced_arrays` fallback, floating-origin camera transforms, and
 * clean `isWebGLAvailable` detection.
 */

(function (global) {
    'use strict';

    class Vector3 {
        constructor(x = 0, y = 0, z = 0) {
            this.x = x; this.y = y; this.z = z;
        }
        set(x, y, z) { this.x = x; this.y = y; this.z = z; return this; }
        copy(v) { this.x = v.x; this.y = v.y; this.z = v.z; return this; }
        clone() { return new Vector3(this.x, this.y, this.z); }
        add(v) { this.x += v.x; this.y += v.y; this.z += v.z; return this; }
        sub(v) { this.x -= v.x; this.y -= v.y; this.z -= v.z; return this; }
        subVectors(a, b) { this.x = a.x - b.x; this.y = a.y - b.y; this.z = a.z - b.z; return this; }
        multiplyScalar(s) { this.x *= s; this.y *= s; this.z *= s; return this; }
        length() { return Math.hypot(this.x, this.y, this.z); }
        normalize() {
            const l = this.length() || 1.0;
            this.x /= l; this.y /= l; this.z /= l;
            return this;
        }
        dot(v) { return this.x * v.x + this.y * v.y + this.z * v.z; }
        crossVectors(a, b) {
            const ax = a.x, ay = a.y, az = a.z;
            const bx = b.x, by = b.y, bz = b.z;
            this.x = ay * bz - az * by;
            this.y = az * bx - ax * bz;
            this.z = ax * by - ay * bx;
            return this;
        }
        distanceTo(v) { return Math.hypot(this.x - v.x, this.y - v.y, this.z - v.z); }
        lerp(v, alpha) {
            this.x += (v.x - this.x) * alpha;
            this.y += (v.y - this.y) * alpha;
            this.z += (v.z - this.z) * alpha;
            return this;
        }
    }

    class Quaternion {
        constructor(x = 0, y = 0, z = 0, w = 1) {
            this.x = x; this.y = y; this.z = z; this.w = w;
        }
        setFromUnitVectors(vFrom, vTo) {
            let r = vFrom.dot(vTo) + 1.0;
            if (r < 1e-6) {
                r = 0;
                if (Math.abs(vFrom.x) > Math.abs(vFrom.z)) {
                    this.x = -vFrom.y; this.y = vFrom.x; this.z = 0; this.w = r;
                } else {
                    this.x = 0; this.y = -vFrom.z; this.z = vFrom.y; this.w = r;
                }
            } else {
                this.x = vFrom.y * vTo.z - vFrom.z * vTo.y;
                this.y = vFrom.z * vTo.x - vFrom.x * vTo.z;
                this.z = vFrom.x * vTo.y - vFrom.y * vTo.x;
                this.w = r;
            }
            const l = Math.hypot(this.x, this.y, this.z, this.w) || 1.0;
            this.x /= l; this.y /= l; this.z /= l; this.w /= l;
            return this;
        }
    }

    class Color {
        constructor(r = 1, g = 1, b = 1) {
            this.r = r; this.g = g; this.b = b;
        }
        setRGB(r, g, b) { this.r = r; this.g = g; this.b = b; return this; }
        setHex(hex) {
            this.r = ((hex >> 16) & 255) / 255.0;
            this.g = ((hex >> 8) & 255) / 255.0;
            this.b = (hex & 255) / 255.0;
            return this;
        }
    }

    class Matrix4 {
        constructor() {
            this.elements = new Float32Array([
                1, 0, 0, 0,
                0, 1, 0, 0,
                0, 0, 1, 0,
                0, 0, 0, 1,
            ]);
        }
        identity() {
            const e = this.elements;
            e[0] = 1; e[4] = 0; e[8]  = 0; e[12] = 0;
            e[1] = 0; e[5] = 1; e[9]  = 0; e[13] = 0;
            e[2] = 0; e[6] = 0; e[10] = 1; e[14] = 0;
            e[3] = 0; e[7] = 0; e[11] = 0; e[15] = 1;
            return this;
        }
        compose(position, quaternion, scale) {
            const e = this.elements;
            const x = quaternion.x, y = quaternion.y, z = quaternion.z, w = quaternion.w;
            const x2 = x + x, y2 = y + y, z2 = z + z;
            const xx = x * x2, xy = x * y2, xz = x * z2;
            const yy = y * y2, yz = y * z2, zz = z * z2;
            const wx = w * x2, wy = w * y2, wz = w * z2;
            const sx = scale.x, sy = scale.y, sz = scale.z;

            e[0]  = (1 - (yy + zz)) * sx;
            e[1]  = (xy + wz) * sx;
            e[2]  = (xz - wy) * sx;
            e[3]  = 0;
            e[4]  = (xy - wz) * sy;
            e[5]  = (1 - (xx + zz)) * sy;
            e[6]  = (yz + wx) * sy;
            e[7]  = 0;
            e[8]  = (xz + wy) * sz;
            e[9]  = (yz - wx) * sz;
            e[10] = (1 - (xx + yy)) * sz;
            e[11] = 0;
            e[12] = position.x;
            e[13] = position.y;
            e[14] = position.z;
            e[15] = 1;
            return this;
        }
        makePerspective(fovDeg, aspect, near, far) {
            const e = this.elements;
            const f = 1.0 / Math.tan((fovDeg * Math.PI) / 360.0);
            const nf = 1.0 / (near - far);
            e[0] = f / Math.max(0.01, aspect); e[4] = 0; e[8]  = 0; e[12] = 0;
            e[1] = 0; e[5] = f; e[9]  = 0; e[13] = 0;
            e[2] = 0; e[6] = 0; e[10] = (far + near) * nf; e[14] = 2 * far * near * nf;
            e[3] = 0; e[7] = 0; e[11] = -1; e[15] = 0;
            return this;
        }
        lookAt(eye, target, up) {
            const z = new Vector3().subVectors(eye, target);
            if (z.length() < 1e-9) z.z = 1;
            z.normalize();
            const x = new Vector3().crossVectors(up, z);
            if (x.length() < 1e-9) {
                z.x += 1e-4;
                x.crossVectors(up, z);
            }
            x.normalize();
            const y = new Vector3().crossVectors(z, x);

            const e = this.elements;
            e[0] = x.x; e[4] = y.x; e[8]  = z.x; e[12] = eye.x;
            e[1] = x.y; e[5] = y.y; e[9]  = z.y; e[13] = eye.y;
            e[2] = x.z; e[6] = y.z; e[10] = z.z; e[14] = eye.z;
            e[3] = 0;   e[7] = 0;   e[11] = 0;   e[15] = 1;
            return this;
        }
        invertFrom(m) {
            // Rigid-body inverse (orthonormal rotation + translation)
            const a = m.elements;
            const e = this.elements;
            e[0] = a[0]; e[1] = a[4]; e[2]  = a[8];  e[3] = 0;
            e[4] = a[1]; e[5] = a[5]; e[6]  = a[9];  e[7] = 0;
            e[8] = a[2]; e[9] = a[6]; e[10] = a[10]; e[11] = 0;
            const tx = a[12], ty = a[13], tz = a[14];
            e[12] = -(e[0] * tx + e[4] * ty + e[8]  * tz);
            e[13] = -(e[1] * tx + e[5] * ty + e[9]  * tz);
            e[14] = -(e[2] * tx + e[6] * ty + e[10] * tz);
            e[15] = 1;
            return this;
        }
    }

    class BufferGeometry {
        constructor() {
            this.attributes = {};
            this.index = null;
            this._gl = null;
        }
        setAttribute(name, array, itemSize) {
            this.attributes[name] = { array, itemSize, buffer: null };
            return this;
        }
        setIndex(array) {
            this.index = { array, buffer: null };
            return this;
        }
        dispose() {
            if (!this._gl) return;
            const gl = this._gl;
            for (const k in this.attributes) {
                if (this.attributes[k].buffer) gl.deleteBuffer(this.attributes[k].buffer);
                this.attributes[k].buffer = null;
            }
            if (this.index && this.index.buffer) {
                gl.deleteBuffer(this.index.buffer);
                this.index.buffer = null;
            }
        }
    }

    class ShaderMaterial {
        constructor(opts = {}) {
            this.vertexShader = opts.vertexShader || '';
            this.fragmentShader = opts.fragmentShader || '';
            this.uniforms = opts.uniforms || {};
            this.transparent = Boolean(opts.transparent);
            this.depthWrite = opts.depthWrite !== undefined ? opts.depthWrite : true;
            this.cullFace = opts.cullFace !== undefined ? opts.cullFace : true;
            this.blending = opts.blending || 'normal';
            this._program = null;
        }
    }

    class Mesh {
        constructor(geometry, material) {
            this.geometry = geometry;
            this.material = material;
            this.matrixWorld = new Matrix4();
            this.visible = true;
            this.isInstancedMesh = false;
        }
    }

    class InstancedMesh extends Mesh {
        constructor(geometry, material, maxCount) {
            super(geometry, material);
            this.isInstancedMesh = true;
            this.maxCount = maxCount;
            this.count = 0;
            this.instanceMatrix = new Float32Array(maxCount * 16);
            this.instanceColor = new Float32Array(maxCount * 3);
            this.needsUpdate = true;
            this._matBuffer = null;
            this._colBuffer = null;
        }
        setMatrixAt(index, matrix4) {
            if (index >= this.maxCount) return;
            this.instanceMatrix.set(matrix4.elements, index * 16);
            this.needsUpdate = true;
        }
        setColorAt(index, color) {
            if (index >= this.maxCount) return;
            const off = index * 3;
            this.instanceColor[off] = color.r;
            this.instanceColor[off + 1] = color.g;
            this.instanceColor[off + 2] = color.b;
            this.needsUpdate = true;
        }
    }

    class PerspectiveCamera {
        constructor(fov = 45, aspect = 1, near = 0.0005, far = 200) {
            this.fov = fov;
            this.aspect = aspect;
            this.near = near;
            this.far = far;
            this.position = new Vector3(0, 0, 3);
            this.up = new Vector3(0, 1, 0);
            this.matrixWorld = new Matrix4();
            this.matrixWorldInverse = new Matrix4();
            this.projectionMatrix = new Matrix4();
            this.updateProjectionMatrix();
        }
        updateProjectionMatrix() {
            this.projectionMatrix.makePerspective(this.fov, this.aspect, this.near, this.far);
        }
        lookAt(target) {
            this.matrixWorld.lookAt(this.position, target, this.up);
            this.matrixWorldInverse.invertFrom(this.matrixWorld);
        }
    }

    class Scene {
        constructor() {
            this.children = [];
        }
        add(obj) {
            if (!this.children.includes(obj)) this.children.push(obj);
        }
        remove(obj) {
            const idx = this.children.indexOf(obj);
            if (idx >= 0) this.children.splice(idx, 1);
        }
        clear() {
            this.children.length = 0;
        }
    }

    class WebGLRenderer {
        constructor(opts = {}) {
            this.canvas = opts.canvas;
            this.gl = null;
            this.isWebGL2 = false;
            this.instExt = null;
            this.available = false;

            if (!this.canvas) return;
            const ctxOpts = { antialias: true, alpha: false, powerPreference: 'high-performance' };
            let gl = this.canvas.getContext('webgl2', ctxOpts);
            if (gl) {
                this.isWebGL2 = true;
            } else {
                gl = this.canvas.getContext('webgl', ctxOpts) || this.canvas.getContext('experimental-webgl', ctxOpts);
                if (gl) {
                    this.instExt = gl.getExtension('ANGLE_instanced_arrays');
                }
            }
            if (gl && (this.isWebGL2 || this.instExt)) {
                this.gl = gl;
                this.available = true;
                gl.enable(gl.DEPTH_TEST);
                gl.clearColor(0.016, 0.024, 0.043, 1.0);
            }
        }

        setSize(w, h) {
            if (!this.canvas) return;
            this.canvas.width = w;
            this.canvas.height = h;
            if (this.gl) this.gl.viewport(0, 0, w, h);
        }

        _compileProgram(mat) {
            const gl = this.gl;
            const vs = gl.createShader(gl.VERTEX_SHADER);
            gl.shaderSource(vs, mat.vertexShader);
            gl.compileShader(vs);
            if (!gl.getShaderParameter(vs, gl.COMPILE_STATUS)) {
                console.error('VS Error:', gl.getShaderInfoLog(vs));
                return null;
            }
            const fs = gl.createShader(gl.FRAGMENT_SHADER);
            gl.shaderSource(fs, mat.fragmentShader);
            gl.compileShader(fs);
            if (!gl.getShaderParameter(fs, gl.COMPILE_STATUS)) {
                console.error('FS Error:', gl.getShaderInfoLog(fs));
                return null;
            }
            const prog = gl.createProgram();
            gl.attachShader(prog, vs);
            gl.attachShader(prog, fs);
            gl.linkProgram(prog);
            if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
                console.error('Program Link Error:', gl.getProgramInfoLog(prog));
                return null;
            }
            mat._program = prog;
            return prog;
        }

        _uploadUniforms(prog, uniforms, camera, modelMat) {
            const gl = this.gl;
            const setMat4 = (name, arr) => {
                const loc = gl.getUniformLocation(prog, name);
                if (loc !== null) gl.uniformMatrix4fv(loc, false, arr);
            };
            setMat4('projectionMatrix', camera.projectionMatrix.elements);
            setMat4('viewMatrix', camera.matrixWorldInverse.elements);
            setMat4('modelMatrix', modelMat.elements);

            for (const key in uniforms) {
                const u = uniforms[key];
                if (!u) continue;
                const loc = gl.getUniformLocation(prog, key);
                if (loc === null) continue;
                const v = u.value;
                if (typeof v === 'number') gl.uniform1f(loc, v);
                else if (v instanceof Vector3) gl.uniform3f(loc, v.x, v.y, v.z);
                else if (v instanceof Color) gl.uniform3f(loc, v.r, v.g, v.b);
                else if (Array.isArray(v) && v.length === 3) gl.uniform3f(loc, v[0], v[1], v[2]);
                else if (v && v.elements) gl.uniformMatrix4fv(loc, false, v.elements);
            }
        }

        render(scene, camera) {
            if (!this.available) return;
            const gl = this.gl;
            gl.viewport(0, 0, this.canvas.width, this.canvas.height);
            gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

            // Render opaque first, then transparent
            const ordered = scene.children
                .filter(o => o.visible && (!o.isInstancedMesh || o.count > 0))
                .sort((a, b) => (a.material.transparent ? 1 : 0) - (b.material.transparent ? 1 : 0));

            for (const obj of ordered) {
                const mat = obj.material;
                const geom = obj.geometry;
                if (!mat._program) {
                    if (!this._compileProgram(mat)) continue;
                }
                const prog = mat._program;
                gl.useProgram(prog);
                geom._gl = gl;

                if (mat.cullFace) gl.enable(gl.CULL_FACE);
                else gl.disable(gl.CULL_FACE);

                if (mat.transparent) {
                    gl.enable(gl.BLEND);
                    if (mat.blending === 'additive') gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
                    else gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
                } else {
                    gl.disable(gl.BLEND);
                }
                gl.depthMask(mat.depthWrite);

                this._uploadUniforms(prog, mat.uniforms, camera, obj.matrixWorld);

                // Bind vertex attributes
                for (const attrName in geom.attributes) {
                    const loc = gl.getAttribLocation(prog, attrName);
                    if (loc < 0) continue;
                    const attr = geom.attributes[attrName];
                    if (!attr.buffer) {
                        attr.buffer = gl.createBuffer();
                        gl.bindBuffer(gl.ARRAY_BUFFER, attr.buffer);
                        gl.bufferData(gl.ARRAY_BUFFER, attr.array, gl.STATIC_DRAW);
                    } else {
                        gl.bindBuffer(gl.ARRAY_BUFFER, attr.buffer);
                    }
                    gl.enableVertexAttribArray(loc);
                    gl.vertexAttribPointer(loc, attr.itemSize, gl.FLOAT, false, 0, 0);
                    if (this.isWebGL2) gl.vertexAttribDivisor(loc, 0);
                    else if (this.instExt) this.instExt.vertexAttribDivisorANGLE(loc, 0);
                }

                // Bind index buffer
                if (!geom.index) continue;
                if (!geom.index.buffer) {
                    geom.index.buffer = gl.createBuffer();
                    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, geom.index.buffer);
                    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, geom.index.array, gl.STATIC_DRAW);
                } else {
                    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, geom.index.buffer);
                }

                const idxType = geom.index.array instanceof Uint32Array ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;

                if (obj.isInstancedMesh) {
                    if (!obj._matBuffer) obj._matBuffer = gl.createBuffer();
                    if (!obj._colBuffer) obj._colBuffer = gl.createBuffer();
                    if (obj.needsUpdate) {
                        gl.bindBuffer(gl.ARRAY_BUFFER, obj._matBuffer);
                        gl.bufferData(gl.ARRAY_BUFFER, obj.instanceMatrix.subarray(0, obj.count * 16), gl.DYNAMIC_DRAW);
                        gl.bindBuffer(gl.ARRAY_BUFFER, obj._colBuffer);
                        gl.bufferData(gl.ARRAY_BUFFER, obj.instanceColor.subarray(0, obj.count * 3), gl.DYNAMIC_DRAW);
                        obj.needsUpdate = false;
                    }

                    const mLoc = gl.getAttribLocation(prog, 'instanceMatrix');
                    if (mLoc >= 0) {
                        gl.bindBuffer(gl.ARRAY_BUFFER, obj._matBuffer);
                        for (let c = 0; c < 4; c++) {
                            const locC = mLoc + c;
                            gl.enableVertexAttribArray(locC);
                            gl.vertexAttribPointer(locC, 4, gl.FLOAT, false, 64, c * 16);
                            if (this.isWebGL2) gl.vertexAttribDivisor(locC, 1);
                            else this.instExt.vertexAttribDivisorANGLE(locC, 1);
                        }
                    }
                    const cLoc = gl.getAttribLocation(prog, 'instanceColor');
                    if (cLoc >= 0) {
                        gl.bindBuffer(gl.ARRAY_BUFFER, obj._colBuffer);
                        gl.enableVertexAttribArray(cLoc);
                        gl.vertexAttribPointer(cLoc, 3, gl.FLOAT, false, 12, 0);
                        if (this.isWebGL2) gl.vertexAttribDivisor(cLoc, 1);
                        else this.instExt.vertexAttribDivisorANGLE(cLoc, 1);
                    }

                    if (this.isWebGL2) {
                        gl.drawElementsInstanced(gl.TRIANGLES, geom.index.array.length, idxType, 0, obj.count);
                    } else {
                        this.instExt.drawElementsInstancedANGLE(gl.TRIANGLES, geom.index.array.length, idxType, 0, obj.count);
                    }

                    // Reset divisors cleanly
                    if (mLoc >= 0) {
                        for (let c = 0; c < 4; c++) {
                            if (this.isWebGL2) gl.vertexAttribDivisor(mLoc + c, 0);
                            else this.instExt.vertexAttribDivisorANGLE(mLoc + c, 0);
                        }
                    }
                    if (cLoc >= 0) {
                        if (this.isWebGL2) gl.vertexAttribDivisor(cLoc, 0);
                        else this.instExt.vertexAttribDivisorANGLE(cLoc, 0);
                    }
                } else {
                    gl.drawElements(gl.TRIANGLES, geom.index.array.length, idxType, 0);
                }
            }
            gl.depthMask(true);
            gl.disable(gl.BLEND);
        }
    }

    global.THREE = {
        Vector3,
        Quaternion,
        Color,
        Matrix4,
        BufferGeometry,
        ShaderMaterial,
        Mesh,
        InstancedMesh,
        PerspectiveCamera,
        Scene,
        WebGLRenderer,
    };
})(window);
