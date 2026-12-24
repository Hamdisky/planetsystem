/**
 * planet_sim/static/js/batch3_ui.js
 * Batch 3 Multi-Scale UI Upgrades:
 *  - Zoomable & Pannable Full-Viewport Solar System Orrery (`#canvas-orrery`) with:
 *      * Shining, twinkling multi-spectral background stars + galactic nebula + solar corona
 *      * 3D-shaded day/night planetary spheres & zoom-resolved Homeworld-Thurayya binary orbit
 *      * 280-particle Asteroid Belt + 24 named resource asteroids (`16-Psyche Auric`, etc.)
 *      * Active Asteroid Mining Fleets with pulsing extraction lasers & laden ore haulers
 *      * Animated interplanetary trade freighters + clickable Body Inspector drawer
 *  - World Manager for `.simworld` save/load/download/upload & counterfactual checkpoints
 *  - Optional DeepSeek Narrator controls & Founding Lineages / Emergent Legends viewer
 */

class Batch3UI {
    constructor() {
        this.orreryCanvas = document.getElementById('canvas-orrery');
        this.selectedBodyId = null;
        this.bodyScreenCoords = [];
        this.routeScreenSegs = [];
        this.selectedRouteKey = null;
        this.lastWorldListRefresh = 0;

        // Interactive Orrery Zoom & Pan camera state
        this.orreryZoom = 1.0;
        this.orreryPanX = 0.0;
        this.orreryPanY = 0.0;
        this.isDraggingOrrery = false;
        this.wasDraggedOrrery = false;
        this.dragStartX = 0;
        this.dragStartY = 0;

        // Pre-generated deterministic twinkling starfield & background belt dust
        this.bgStars = this._initOrreryStars(440);
        this.beltDust = this._initBeltDust(280);

        // Economy & Cliodynamics Chart toggle state (hidden entity IDs + Linear/Log scale flags)
        this.hiddenEconPlanets = new Set();
        this.hiddenEconSettlements = new Set();
        this.hiddenClioPlanets = new Set();
        this.hiddenClioSettlements = new Set();
        this.chartScaleModes = {
            'econ-planet-gdp-canvas': 'linear',
            'econ-settlement-gdp-canvas': 'linear',
            'clio-planet-canvas': 'linear',
            'clio-settlement-canvas': 'linear',
        };

        this._bindEvents();
        this._bindScaleButtons();
        this._bindFilterSelects();
        this.refreshWorldList();
    }

    _bindFilterSelects() {
        const ids = [
            'econ-scope-filter',
            'econ-planet-limit',
            'econ-settlement-limit',
            'clio-planet-metric',
            'clio-planet-limit',
            'clio-settlement-metric',
            'clio-settlement-limit',
        ];
        ids.forEach(id => {
            const el = document.getElementById(id);
            if (!el) return;
            el.addEventListener('change', () => {
                if (window.app && window.app.currentState && window.app.currentState.economy) {
                    this.updateEconomyUI(window.app.currentState.economy);
                }
            });
        });
    }

    _bindScaleButtons() {
        const pairs = [
            ['btn-econ-planet-scale', 'econ-planet-gdp-canvas', 'Scale: '],
            ['btn-econ-settlement-scale', 'econ-settlement-gdp-canvas', 'Scale: '],
            ['btn-clio-planet-scale', 'clio-planet-canvas', ''],
            ['btn-clio-settlement-scale', 'clio-settlement-canvas', ''],
        ];
        pairs.forEach(([btnId, canvasId, prefix]) => {
            const btn = document.getElementById(btnId);
            if (!btn) return;
            btn.addEventListener('click', () => {
                const next = this.chartScaleModes[canvasId] === 'log' ? 'linear' : 'log';
                this.chartScaleModes[canvasId] = next;
                btn.dataset.scale = next;
                btn.textContent = `${prefix}${next === 'log' ? 'Log₁₀' : 'Linear'}`;
                if (window.app && window.app.currentState && window.app.currentState.economy) {
                    this.updateEconomyUI(window.app.currentState.economy);
                }
            });
        });
    }

    _initOrreryStars(count) {
        const stars = [];
        let seed = 73915;
        const rand = () => {
            seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
            return seed / 4294967296.0;
        };
        const colors = ['#cfe4ff', '#ffffff', '#fff4d8', '#ffd996', '#ffb98a', '#dfd0ff'];
        for (let i = 0; i < count; i++) {
            const mag = rand();
            stars.push({
                u: rand(),
                v: rand(),
                r: mag > 0.95 ? (1.6 + rand() * 1.1) : (0.55 + mag * 1.05),
                bright: mag > 0.94,
                color: colors[Math.floor(rand() * colors.length)],
                freq: 1.1 + rand() * 3.6,
                phase: rand() * Math.PI * 2,
                parallax: 0.03 + 0.09 * mag,
            });
        }
        return stars;
    }

    _initBeltDust(count) {
        const dust = [];
        let seed = 409123;
        const rand = () => {
            seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
            return seed / 4294967296.0;
        };
        for (let i = 0; i < count; i++) {
            const rAu = 2.15 + rand() * 1.18;
            dust.push({
                rAu,
                ang0: rand() * Math.PI * 2.0,
                omega: 0.06 / Math.pow(rAu, 1.5),
                sz: 0.7 + rand() * 1.3,
                alpha: 0.18 + rand() * 0.36,
            });
        }
        return dust;
    }

    resetOrreryView() {
        this.orreryZoom = 1.0;
        this.orreryPanX = 0.0;
        this.orreryPanY = 0.0;
        this._updateOrreryZoomLabel();
    }

    _updateOrreryZoomLabel() {
        const el = document.getElementById('zoom-level-text');
        if (!el) return;
        let desc = 'Full Solar System Orrery';
        if (this.orreryZoom >= 10.0) desc = 'Binary System, Moons & Asteroid Dock Scale';
        else if (this.orreryZoom >= 3.0) desc = 'Inner Planets & Asteroid Mining Corridors';
        el.textContent = `Orrery ${this.orreryZoom.toFixed(1)}x — ${desc} (Double-Click to Reset)`;
    }

    _bindEvents() {
        if (this.orreryCanvas) {
            const c = this.orreryCanvas;

            c.addEventListener('mousedown', (e) => {
                this.isDraggingOrrery = true;
                this.wasDraggedOrrery = false;
                this.dragStartX = e.clientX - this.orreryPanX;
                this.dragStartY = e.clientY - this.orreryPanY;
            });

            window.addEventListener('mousemove', (e) => {
                if (!this.isDraggingOrrery) return;
                const nx = e.clientX - this.dragStartX;
                const ny = e.clientY - this.dragStartY;
                if (Math.hypot(nx - this.orreryPanX, ny - this.orreryPanY) > 3) {
                    this.wasDraggedOrrery = true;
                }
                this.orreryPanX = nx;
                this.orreryPanY = ny;
            });

            window.addEventListener('mouseup', () => {
                this.isDraggingOrrery = false;
            });

            c.addEventListener('wheel', (e) => {
                e.preventDefault();
                const rect = c.getBoundingClientRect();
                const mx = e.clientX - rect.left;
                const my = e.clientY - rect.top;
                const cx = c.width * 0.5;
                const cy = c.height * 0.5;

                // Cursor-centered zoom transform around canvas center + pan
                const factor = e.deltaY < 0 ? 1.24 : 0.81;
                const nextZoom = Math.max(0.55, Math.min(45.0, this.orreryZoom * factor));
                const ratio = nextZoom / this.orreryZoom;

                this.orreryPanX = (mx - cx) - ((mx - cx) - this.orreryPanX) * ratio;
                this.orreryPanY = (my - cy) - ((my - cy) - this.orreryPanY) * ratio;
                this.orreryZoom = nextZoom;
                this._updateOrreryZoomLabel();
            }, { passive: false });

            c.addEventListener('dblclick', () => {
                this.resetOrreryView();
            });

            c.addEventListener('click', (e) => {
                if (this.wasDraggedOrrery) return;
                const rect = c.getBoundingClientRect();
                const mx = e.clientX - rect.left;
                const my = e.clientY - rect.top;
                let best = null;
                let bestDist = 22;
                for (const item of this.bodyScreenCoords) {
                    const d = Math.hypot(mx - item.x, my - item.y);
                    if (d < bestDist) {
                        bestDist = d;
                        best = item.b;
                    }
                }
                if (best) {
                    this.inspectBody(best.body_id);
                    return;
                }
                // Fall back to hit-testing interplanetary trade corridor curves
                let bestRoute = null;
                let bestRouteDist = 14;
                for (const seg of (this.routeScreenSegs || [])) {
                    const { pA, mx: cxp, my: cyp, pB, rt } = seg;
                    for (let k = 1; k <= 19; k++) {
                        const t = k / 20;
                        const omt = 1.0 - t;
                        const qx = omt * omt * pA.x + 2 * omt * t * cxp + t * t * pB.x;
                        const qy = omt * omt * pA.y + 2 * omt * t * cyp + t * t * pB.y;
                        const d = Math.hypot(mx - qx, my - qy);
                        if (d < bestRouteDist) {
                            bestRouteDist = d;
                            bestRoute = rt;
                        }
                    }
                }
                if (bestRoute) {
                    this.inspectTradeRoute(bestRoute);
                }
            });
        }

        const closeDrawer = document.getElementById('btn-close-orrery-drawer');
        if (closeDrawer) {
            closeDrawer.addEventListener('click', () => {
                const dr = document.getElementById('orrery-body-drawer');
                if (dr) dr.style.display = 'none';
            });
        }

        const swHome3D = document.getElementById('btn-switch-homeworld-surface');
        if (swHome3D) {
            swHome3D.addEventListener('click', () => {
                if (window.app && this.selectedBodyId) {
                    window.app.selectCelestialBody(this.selectedBodyId, '3d');
                }
            });
        }

        const swHome2D = document.getElementById('btn-switch-body-2d');
        if (swHome2D) {
            swHome2D.addEventListener('click', () => {
                if (window.app && this.selectedBodyId) {
                    window.app.selectCelestialBody(this.selectedBodyId, '2d');
                }
            });
        }

        // World Manager: Save Console Logs Toggle, Save, Export, Upload
        const logToggle = document.getElementById('toggle-save-console-logs');
        const exportLink = document.getElementById('btn-world-export');
        const isSaveLogEnabled = () => Boolean(logToggle && logToggle.checked);
        const syncExportHref = () => {
            if (exportLink) {
                exportLink.href = isSaveLogEnabled() ? '/api/world/export?verbose=1' : '/api/world/export';
            }
        };
        if (logToggle) {
            try {
                logToggle.checked = localStorage.getItem('terraform_save_console_logs') === '1';
            } catch (_) {}
            syncExportHref();
            logToggle.addEventListener('change', () => {
                try {
                    localStorage.setItem('terraform_save_console_logs', logToggle.checked ? '1' : '0');
                } catch (_) {}
                syncExportHref();
                if (logToggle.checked) {
                    console.log('[.simworld] Console logging enabled for save/export operations.');
                }
            });
        }
        if (exportLink) {
            exportLink.addEventListener('click', () => {
                if (isSaveLogEnabled()) {
                    console.log('[.simworld EXPORT] Downloading archive via', exportLink.href);
                }
            });
        }

        const btnSave = document.getElementById('btn-world-save');
        if (btnSave) {
            btnSave.addEventListener('click', () => {
                const lblEl = document.getElementById('world-save-label');
                const label = (lblEl && lblEl.value.trim()) || 'Manual Save';
                const verboseLog = isSaveLogEnabled();
                const t0 = performance.now();
                if (verboseLog) {
                    console.groupCollapsed(`[.simworld SAVE] Requesting save: "${label}"`);
                    console.log('Timestamp:', new Date().toISOString(), 'Sim Year:', window.app?.currentState?.year);
                }
                fetch('/api/world/save', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ label, verbose_log: verboseLog })
                })
                .then(r => {
                    if (!r.ok) throw new Error(`HTTP ${r.status}`);
                    return r.json();
                })
                .then(data => {
                    const clientMs = (performance.now() - t0).toFixed(1);
                    if (verboseLog) {
                        console.log('Response:', data);
                        console.log(`Server elapsed: ${data.elapsed_ms ?? '?'} ms | Round-trip: ${clientMs} ms | Size: ${data.size_kb} KB`);
                        console.groupEnd();
                    }
                    this._setWorldStatus(`Saved ${data.filename} (${data.size_kb} KB, ${data.elapsed_ms ?? clientMs}ms)`);
                    if (lblEl) lblEl.value = '';
                    this.refreshWorldList();
                })
                .catch(err => {
                    if (verboseLog) {
                        console.error('[.simworld SAVE] Failed:', err);
                        console.groupEnd();
                    }
                    this._setWorldStatus('Save failed.', true);
                });
            });
        }

        const uploadInput = document.getElementById('world-upload-input');
        if (uploadInput) {
            uploadInput.addEventListener('change', (e) => {
                const file = e.target.files && e.target.files[0];
                if (!file) return;

                const wrap = document.getElementById('world-upload-progress-wrap');
                const stage = document.getElementById('world-upload-stage');
                const pctEl = document.getElementById('world-upload-pct');
                const fill = document.getElementById('world-upload-fill');
                const fmtMB = (b) => `${(b / (1024 * 1024)).toFixed(2)} MB`;

                if (wrap) wrap.style.display = 'block';
                if (fill) {
                    fill.classList.remove('upload-progress-indeterminate');
                    fill.style.width = '0%';
                }
                if (stage) stage.textContent = `Uploading ${file.name}…`;
                if (pctEl) pctEl.textContent = '0%';
                this._setWorldStatus(`Preparing upload (${fmtMB(file.size)})…`);

                const fd = new FormData();
                fd.append('file', file);

                const xhr = new XMLHttpRequest();
                xhr.open('POST', '/api/world/upload', true);

                xhr.upload.onprogress = (ev) => {
                    if (!ev.lengthComputable) return;
                    const pct = Math.min(100, Math.round((ev.loaded / ev.total) * 100));
                    if (fill) fill.style.width = `${pct}%`;
                    if (pctEl) pctEl.textContent = `${pct}%`;
                    if (stage) {
                        stage.textContent = pct < 100
                            ? `Uploading (${fmtMB(ev.loaded)} / ${fmtMB(ev.total)})…`
                            : 'Restoring .simworld into simulation…';
                    }
                    if (pct >= 100 && fill) {
                        fill.classList.add('upload-progress-indeterminate');
                        if (pctEl) pctEl.textContent = 'Applying…';
                    }
                };

                xhr.onload = () => {
                    if (fill) fill.classList.remove('upload-progress-indeterminate');
                    let data = {};
                    try { data = JSON.parse(xhr.responseText || '{}'); } catch (_) {}
                    if (xhr.status >= 200 && xhr.status < 300 && !data.error) {
                        if (fill) fill.style.width = '100%';
                        if (pctEl) pctEl.textContent = '100%';
                        if (stage) stage.textContent = 'World restored!';
                        const yr = data.manifest && data.manifest.year != null ? data.manifest.year : '?';
                        this._setWorldStatus(`Loaded uploaded archive (Year ${yr})`);
                        if (window.app) window.app.fetchFullState();
                        setTimeout(() => { if (wrap) wrap.style.display = 'none'; }, 2200);
                    } else {
                        if (wrap) wrap.style.display = 'none';
                        this._setWorldStatus(data.error || `Upload failed (HTTP ${xhr.status}).`, true);
                    }
                    uploadInput.value = '';
                };

                xhr.onerror = () => {
                    if (fill) fill.classList.remove('upload-progress-indeterminate');
                    if (wrap) wrap.style.display = 'none';
                    this._setWorldStatus('Upload failed (network error).', true);
                    uploadInput.value = '';
                };

                xhr.send(fd);
            });
        }

        // Narrator Config & On-Demand Generation
        const btnApplyNar = document.getElementById('btn-narrator-apply');
        if (btnApplyNar) {
            btnApplyNar.addEventListener('click', () => {
                const mode = document.getElementById('narrator-mode-select')?.value || 'Off';
                const maxCalls = parseInt(document.getElementById('narrator-max-calls')?.value || '20', 10);
                const maxTokens = parseInt(document.getElementById('narrator-max-tokens')?.value || '30000', 10);
                const apiKey = document.getElementById('narrator-api-key')?.value || '';
                fetch('/api/narrator/config', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        mode,
                        max_calls_per_run: maxCalls,
                        max_tokens_per_run: maxTokens,
                        api_key: apiKey || undefined
                    })
                })
                .then(r => r.json())
                .then(data => this.updateNarratorUI(data));
            });
        }

        const btnGenNar = document.getElementById('btn-narrator-generate');
        if (btnGenNar) {
            btnGenNar.addEventListener('click', () => {
                const kind = document.getElementById('narrator-kind-select')?.value || 'doctrinal_treatise';
                const sid = window.app?.refinements?.selectedIdeoStateId || 0;
                this.triggerNarrative(kind, 'polity', sid);
            });
        }

        const btnNarPolity = document.getElementById('btn-narrate-polity');
        if (btnNarPolity) {
            btnNarPolity.addEventListener('click', () => {
                const sid = window.app?.refinements?.selectedIdeoStateId || 0;
                const kind = document.getElementById('narrator-kind-select')?.value || 'doctrinal_treatise';
                this.triggerNarrative(kind, 'polity', sid);
                if (window.app && window.app.branchedMenu) {
                    window.app.branchedMenu.select('tab-world');
                } else {
                    document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
                    document.getElementById('tab-world')?.classList.add('active');
                }
            });
        }
    }

    _setWorldStatus(msg, isErr = false) {
        const el = document.getElementById('world-status-msg');
        if (!el) return;
        el.style.color = isErr ? '#f43f5e' : '#34d399';
        el.textContent = msg;
    }

    refreshWorldList() {
        fetch('/api/world/list')
            .then(r => r.json())
            .then(data => this._renderWorldList(data))
            .catch(() => {});
    }

    _renderWorldList(data) {
        const box = document.getElementById('world-archives-list');
        if (!box) return;
        box.innerHTML = '';

        const allItems = [
            ...(data.checkpoints || []).map(x => ({ ...x, tag: 'CHECKPOINT' })),
            ...(data.saves || []).map(x => ({ ...x, tag: 'SAVE' }))
        ];

        if (allItems.length === 0) {
            box.innerHTML = '<span style="color:#576982;font-size:10px;">No saved .simworld archives or checkpoints yet.</span>';
            return;
        }

        allItems.slice(0, 14).forEach(item => {
            const m = item.manifest || {};
            const card = document.createElement('div');
            card.className = 'statute-card';
            card.style.borderLeftColor = item.is_checkpoint ? '#c084fc' : '#38bdf8';
            card.innerHTML = `
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-weight:700;color:#fff;font-size:10px;">${m.label || item.filename}</span>
                    <span class="badge-pill ${item.is_checkpoint ? 'badge-purple' : 'badge-blue'}">${item.tag}</span>
                </div>
                <div style="display:flex;justify-content:space-between;align-items:center;font-size:9px;color:#8fa2bd;margin-top:3px;">
                    <span>Yr ${m.year || 0} | Col: ${m.colonized_count || 0} | ${item.size_kb} KB</span>
                    <button class="tool-btn btn-load-archive" style="font-size:9px;padding:1px 6px;">Branch / Load</button>
                </div>
            `;
            card.querySelector('.btn-load-archive').addEventListener('click', () => {
                fetch('/api/world/load', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ filename: item.filename, is_checkpoint: item.is_checkpoint })
                })
                .then(r => r.json())
                .then(res => {
                    if (res.error) this._setWorldStatus(res.error, true);
                    else {
                        this._setWorldStatus(`Branched from ${item.filename} (Yr ${res.manifest.year})`);
                        if (window.app) window.app.fetchFullState();
                    }
                });
            });
            box.appendChild(card);
        });
    }

    inspectBody(bodyId) {
        this.selectedBodyId = bodyId;
        this.selectedRouteKey = null;
        const sw3 = document.getElementById('btn-switch-homeworld-surface');
        const sw2 = document.getElementById('btn-switch-body-2d');
        if (sw3) sw3.style.display = '';
        if (sw2) sw2.style.display = '';
        fetch(`/api/body_detail/${encodeURIComponent(bodyId)}`)
            .then(r => r.json())
            .then(d => {
                const dr = document.getElementById('orrery-body-drawer');
                const title = document.getElementById('orrery-drawer-title');
                const content = document.getElementById('orrery-drawer-content');
                if (!dr || !title || !content || !d.body) return;

                const b = d.body;
                title.textContent = `${b.name} (${b.body_class.replace(/_/g, ' ').toUpperCase()})`;

                let html = `
                    <div><b>Orbit:</b> ${b.heliocentric_r_au} AU | <b>Gravity:</b> ${b.gravity_g}g | <b>2-Way τ:</b> ${b.two_way_light_lag_home_min} min</div>
                    <div><b>Solar Flux:</b> ${b.solar_flux_rel}x | <b>Volatiles:</b> ${b.volatile_richness} | <b>Metals:</b> ${b.metal_richness}</div>
                `;
                if (d.transfer_window) {
                    const tw = d.transfer_window;
                    html += `<div style="margin-top:4px;color:#38bdf8;"><b>Transfer (${tw.propulsion_mode}):</b> Δv=${tw.effective_dv_kms} km/s, ${tw.transit_days}d (${tw.is_window_open ? 'OPEN' : 'OFF-PHASE'})</div>`;
                }
                if (d.colony) {
                    const c = d.colony;
                    const sList = (c.settlements || []).map(s => `${s.name} (${s.population.toLocaleString()})`).join(', ');
                    html += `<div style="margin-top:5px;border-top:1px solid #212f47;padding-top:4px;">
                        <b style="color:#34d399;">Colony:</b> ${c.name}<br>
                        Pop: ${c.population.toLocaleString()} | Stage: ${c.autonomy_stage.replace(/_/g, ' ')} | Sov Decay: ${c.sovereignty_decay}<br>
                        <span style="color:#fde68a;font-size:9px;"><b>Settlements (${(c.settlements || []).length}):</b> ${sList || 'Establishing...'}</span>
                    </div>`;
                } else if (b.body_id !== 'homeworld') {
                    html += `<div style="margin-top:5px;color:#64748b;">Uncolonized celestial body (visit surface in 3D or 2D below).</div>`;
                }
                if (d.mining_operations && d.mining_operations.length > 0) {
                    const mTxt = d.mining_operations.map(op => `${op.asteroid_name} (${Math.round(op.metals_tons_yr).toLocaleString()}t/yr)`).join(', ');
                    html += `<div style="margin-top:4px;color:#fbbf24;"><b>Asteroid Mining Fleets:</b> ${mTxt}</div>`;
                }
                if (d.celss_habitat) {
                    const h = d.celss_habitat;
                    html += `<div style="margin-top:4px;"><b>CELSS:</b> Closure ${(h.loop_closure_efficiency * 100).toFixed(1)}% | EROI ${h.eroi} | Scarcity ${h.scarcity_index} (${h.limiting_bottleneck})</div>`;
                }
                if (d.spacer_cohort) {
                    const sc = d.spacer_cohort;
                    html += `<div style="margin-top:4px;"><b>Spacers:</b> Low-G Adapt ${sc.low_g_adaptation_index} | 1g Barrier ${sc.homeworld_return_barrier} | Tele-Robo ${Math.round(sc.telerobotic_labor_share * 100)}%</div>`;
                }
                if (d.legal_regime) {
                    const lr = d.legal_regime;
                    html += `<div style="margin-top:4px;"><b>Legislature/Pluralism:</b> ${lr.charter_type.replace(/_/g, ' ')} | Dominant: ${lr.dominant_jurisdiction.replace(/_/g, ' ')}</div>`;
                }

                content.innerHTML = html;
                const visBtns = b.colonizable !== false;
                const btn3 = document.getElementById('btn-switch-homeworld-surface');
                const btn2 = document.getElementById('btn-switch-body-2d');
                if (btn3) btn3.style.display = visBtns ? 'flex' : 'none';
                if (btn2) btn2.style.display = visBtns ? 'flex' : 'none';
                dr.style.display = 'block';
            })
            .catch(() => {});
    }

    triggerNarrative(narrativeKind, targetType, targetId) {
        fetch('/api/narrator/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ narrative_kind: narrativeKind, target_type: targetType, target_id: targetId })
        })
        .then(r => r.json())
        .then(data => {
            if (data.narrator) this.updateNarratorUI(data.narrator);
        })
        .catch(() => {});
    }

    updateNarratorUI(narrator) {
        if (!narrator) return;
        const modeSel = document.getElementById('narrator-mode-select');
        if (modeSel && document.activeElement !== modeSel) modeSel.value = narrator.mode;

        const bud = document.getElementById('narrator-budget-lbl');
        if (bud) {
            bud.textContent = `Calls: ${narrator.calls_used}/${narrator.max_calls_per_run} | Tokens: ${narrator.tokens_used}/${narrator.max_tokens_per_run} | Hits: ${narrator.cache_hits}`;
        }

        const box = document.getElementById('narrator-reader-box');
        if (!box) return;
        const items = narrator.narratives || [];
        if (items.length === 0) return;

        box.innerHTML = '';
        items.slice().reverse().forEach(n => {
            const c = n.content || {};
            const title = c.title || c.motion_title || c.manifesto_title || n.narrative_kind;
            const bodyText = c.thesis || c.coalition_position || (c.shared_principles || []).join('; ') || JSON.stringify(c);
            const card = document.createElement('div');
            card.className = 'statute-card constitutional';
            card.innerHTML = `
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-weight:700;color:#f0abfc">${title}</span>
                    <span class="badge-pill badge-purple">${n.source.split('_')[0]}</span>
                </div>
                <div style="font-size:10px;color:#cbd5e1;margin-top:3px;">${bodyText}</div>
                <div style="font-size:9px;color:#64748b;margin-top:2px;">Yr ${n.year} | Hash: ${n.state_hash} | Cached: ${n.cached}</div>
            `;
            box.appendChild(card);
        });
    }

    update(state) {
        if (!state) return;
        if (state.narrator) this.updateNarratorUI(state.narrator);
        if (state.lineages) this.updateLineagesUI(state.lineages);
        if (state.economy) this.updateEconomyUI(state.economy);
        if (state.space_economy) this.updateSpaceEconomyUI(state.space_economy);
        const now = Date.now();
        if (now - this.lastWorldListRefresh > 6000) {
            this.lastWorldListRefresh = now;
            this.refreshWorldList();
        }
    }

    updateEconomyUI(econ) {
        const cpiEl = document.getElementById('econ-planet-cpi');
        const infEl = document.getElementById('econ-inflation');
        const ppEl = document.getElementById('econ-purchasing-power');
        const drvEl = document.getElementById('econ-driver');
        if (cpiEl) {
            cpiEl.textContent = Number(econ.planet_cpi || 100).toFixed(1);
            cpiEl.style.color = econ.planet_cpi > 130 ? '#f43f5e' : (econ.planet_cpi < 95 ? '#34d399' : '#38bdf8');
        }
        if (infEl) {
            const inf = Number(econ.inflation_pct || 0);
            infEl.textContent = `${inf >= 0 ? '+' : ''}${inf.toFixed(2)}% / yr`;
            infEl.style.color = inf > 3.0 ? '#f43f5e' : (inf < 0 ? '#34d399' : '#94a3b8');
        }
        if (ppEl) ppEl.textContent = `${Number(econ.real_purchasing_power || 1).toFixed(3)}x`;
        if (drvEl) drvEl.textContent = `Driver: ${String(econ.scarcity_driver || 'nominal').replace(/_/g, ' ')}`;

        const basketBox = document.getElementById('econ-basket-bars');
        if (basketBox && econ.basket) {
            const labels = {
                food_nonalc: 'Food & Non-Alcoholic Bev.',
                alc_tobacco: 'Alcoholic Bev. & Tobacco',
                clothing_footwear: 'Clothing & Footwear',
                housing_utilities: 'Housing, Water, Elec. & Fuels',
                furnishings_maint: 'Furnishings & Maintenance',
                health: 'Health',
                transport: 'Transport',
                info_comm: 'Information & Comm.',
                recreation_culture: 'Recreation, Sport & Culture',
                education: 'Education Services',
                restaurants_accomm: 'Restaurants & Accomm.',
                financial_services: 'Financial Services',
                personal_misc: 'Personal Care & Misc.',
                food: 'Food & Hydroponics',
                life_support: 'O₂ & Life Support',
                energy: 'Energy & Power',
                materials: 'Metals & Housing',
                goods: 'Consumer Goods',
                transit: 'Transit & Propellant',
            };
            const weights = econ.basket_weights || {};
            basketBox.innerHTML = '';
            Object.entries(econ.basket).forEach(([k, val]) => {
                const v = Number(val || 100);
                const wPct = weights[k] !== undefined ? ` (${(Number(weights[k]) * 100).toFixed(1)}%)` : '';
                const pct = Math.min(100, Math.max(8, (v / 220) * 100));
                const barCol = v > 135 ? '#f43f5e' : (v < 95 ? '#34d399' : '#38bdf8');
                const row = document.createElement('div');
                row.innerHTML = `
                    <div style="display:flex;justify-content:space-between;font-size:8.8px;color:#cbd5e1;">
                        <span>${labels[k] || k}<span style="color:#64748b">${wPct}</span></span>
                        <b style="color:${barCol}">${v.toFixed(1)}</b>
                    </div>
                    <div style="height:3.5px;background:#0f172a;border-radius:3px;overflow:hidden;margin-top:1.5px;">
                        <div style="width:${pct}%;height:100%;background:${barCol};"></div>
                    </div>
                `;
                basketBox.appendChild(row);
            });
        }

        const listBox = document.getElementById('econ-settlements-list');
        const scopeSel = document.getElementById('econ-scope-filter');
        if (!listBox) return;
        const scope = scopeSel ? scopeSel.value : 'all';

        const rows = [];
        if (scope === 'all' || scope === 'colonies') {
            (econ.colony_cpis || []).forEach(c => rows.push({ ...c, isColony: true }));
        }
        if (scope === 'all' || scope === 'hamdi') {
            (econ.settlement_cpis || []).forEach(s => rows.push({ ...s, isColony: false }));
        }

        listBox.innerHTML = '';
        if (rows.length === 0) {
            listBox.innerHTML = '<span style="color:#576982;font-size:10px;">No active settlements/colonies in this filter yet.</span>';
            return;
        }
        rows.slice(0, 22).forEach(r => {
            const card = document.createElement('div');
            card.className = 'statute-card';
            card.style.borderLeftColor = r.body_id === 'thurayya' ? '#fbbf24' : (r.isColony ? '#34d399' : '#38bdf8');
            const subSett = (r.settlements || []).slice(0, 3).map(st => `${st.name}: CPI ${st.cpi} (${st.gdp ?? 0}M)`).join(' · ');
            const gCol = (r.growth_pct || 0) >= 0 ? '#34d399' : '#f43f5e';
            card.innerHTML = `
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-weight:700;color:#fff;font-size:10px;">${r.name} <span style="color:#8fa2bd;font-weight:400;">(${r.body_name})</span></span>
                    <div style="display:flex;gap:4px;align-items:center;">
                        <span class="badge-pill badge-amber">GDP ${r.gdp ?? 0}M</span>
                        <span class="badge-pill ${r.cpi > 130 ? 'badge-rose' : (r.cpi < 98 ? 'badge-green' : 'badge-blue')}">CPI ${r.cpi}</span>
                    </div>
                </div>
                <div style="font-size:9px;color:#94a3b8;margin-top:2px;">
                    Growth: <b style="color:${gCol}">${(r.growth_pct || 0) >= 0 ? '+' : ''}${r.growth_pct ?? 0}%</b> | Food: <b>${r.food_cpi}</b> | Energy: <b>${r.energy_cpi}</b> | Metals: <b>${r.materials_cpi}</b> | Pop: ${(r.population || 0).toLocaleString()}
                </div>
                ${subSett ? `<div style="font-size:8.5px;color:#fde68a;margin-top:2px;">Outposts: ${subSett}</div>` : ''}
            `;
            listBox.appendChild(card);
        });

        // Render Toggleable Planet-Level & Settlement-Level GDP Growth Charts
        this._renderGDPChartAndToggles(
            econ.planet_gdp_series || [],
            'econ-planet-limit',
            'econ-planet-toggles',
            'econ-planet-gdp-canvas',
            this.hiddenEconPlanets,
            'gdp'
        );
        this._renderGDPChartAndToggles(
            econ.settlement_gdp_series || [],
            'econ-settlement-limit',
            'econ-settlement-toggles',
            'econ-settlement-gdp-canvas',
            this.hiddenEconSettlements,
            'gdp'
        );

        // Render Toggleable Per-Planet & Per-Settlement Population / K / PSI Charts in Cliodynamics Tab
        const pMetric = document.getElementById('clio-planet-metric')?.value || 'pop';
        const sMetric = document.getElementById('clio-settlement-metric')?.value || 'pop';
        this._renderGDPChartAndToggles(
            econ.planet_gdp_series || [],
            'clio-planet-limit',
            'clio-planet-toggles',
            'clio-planet-canvas',
            this.hiddenClioPlanets,
            pMetric
        );
        this._renderGDPChartAndToggles(
            econ.settlement_gdp_series || [],
            'clio-settlement-limit',
            'clio-settlement-toggles',
            'clio-settlement-canvas',
            this.hiddenClioSettlements,
            sMetric
        );
    }

    updateSpaceEconomyUI(se) {
        if (!se) return;
        const launch = se.launch_architecture || {};
        const comp = se.orbital_compute_and_heat || {};
        const mkts = se.markets_and_gluts || {};
        const sym = se.volatile_symbiosis || {};
        const logi = se.multimodal_logistics || {};
        const inst = se.institutions_and_post_scarcity || {};

        const fmtUsd = (v) => {
            const n = Number(v || 0);
            if (n >= 1e6) return `$${(n / 1e6).toFixed(2)}M`;
            if (n >= 1e3) return `$${(n / 1e3).toFixed(0)}k`;
            return `$${Math.round(n)}`;
        };
        const fmtTons = (v) => {
            const n = Number(v || 0);
            if (n >= 1e6) return `${(n / 1e6).toFixed(2)}M`;
            if (n >= 1e3) return `${(n / 1e3).toFixed(1)}k`;
            return `${Math.round(n)}`;
        };

        const modeEl = document.getElementById('se-launch-mode');
        if (modeEl) modeEl.textContent = String(launch.dominant_mode || 'pre_orbital').replace(/_/g, ' ');

        const kBadge = document.getElementById('se-k-badge');
        if (kBadge) {
            const kVal = Number(se.cislunar_k_factor ?? 2.4);
            kBadge.textContent = se.fuel_arbitrage_active ? `K = ${kVal.toFixed(2)} (Arbitrage)` : `K = ${kVal.toFixed(2)}`;
            kBadge.className = `badge-pill ${se.fuel_arbitrage_active ? 'badge-green' : 'badge-blue'}`;
        }

        const lcEl = document.getElementById('se-launch-costs');
        if (lcEl) {
            lcEl.textContent = `${fmtUsd(launch.shadow_launch_cost_usd_per_ton)} / ${fmtUsd(launch.lunar_lift_cost_usd_per_ton)}`;
        }

        const mpEl = document.getElementById('se-metals-prices');
        if (mpEl) {
            mpEl.textContent = `${fmtUsd(mkts.in_space_steel_price_usd_per_ton)} / $${Number(mkts.precious_metal_spot_musd_per_ton ?? 124).toFixed(0)}M`;
        }

        const chEl = document.getElementById('se-compute-heat');
        if (chEl) {
            const gw = Number(comp.orbital_compute_gw || 0).toFixed(2);
            const radPct = Math.round(Number(comp.heat_utilization_ratio || 0) * 100);
            chEl.textContent = `${gw} GW (${radPct}% rad)`;
        }

        const vsEl = document.getElementById('se-volatile-symbiosis');
        if (vsEl) {
            vsEl.textContent = `${fmtTons(sym.synthesized_buffer_n2_tons_yr)} / ${fmtTons(sym.synthesized_water_tons_yr)} t/yr`;
        }

        const logiEl = document.getElementById('se-logistics-line');
        if (logiEl) {
            const sh = logi.tier_tonnage_shares || {};
            const pFast = Math.round(Number(sh.fast_crew_priority ?? 1) * 100);
            const pCyc = Math.round(Number(sh.standard_tug_cycler ?? 0) * 100);
            const pBal = Math.round(Number(sh.slow_bulk_ballistic ?? 0) * 100);
            logiEl.textContent = `Trade: ${fmtTons(logi.total_interhub_trade_tons_yr)} t/yr | Fast ${pFast}% · Cycler ${pCyc}% · Ballistic ${pBal}%`;
        }

        const fiscEl = document.getElementById('se-fiscal-line');
        if (fiscEl) {
            const fs = inst.fiscal_statutes || {};
            fiscEl.textContent = `OpenFisca/CSP: Tariff ${Math.round((fs.port_tariff || 0) * 100)}% · Royalty ${Math.round((fs.extraction_royalty || 0) * 100)}% · Div ${Math.round((fs.commons_dividend || 0) * 100)}% · Auto ${Math.round((fs.automation_levy || 0) * 100)}%`;
        }

        const chkEl = document.getElementById('se-chokepoint-val');
        if (chkEl) {
            const cv = Number(inst.chokepoint_monopoly_index || 0);
            chkEl.textContent = cv.toFixed(2);
            chkEl.style.color = cv > 0.35 ? '#f43f5e' : '#34d399';
        }

        const satEl = document.getElementById('se-sat-status');
        if (satEl) {
            const sat = inst.sat_audit || {};
            const backend = sat.solver_backend || 'sat';
            satEl.textContent = inst.trust_bust_count > 0
                ? `${backend} Trust-Bust×${inst.trust_bust_count}`
                : `${backend} ${sat.admissible !== false ? 'OK' : 'Remedy'}`;
        }

        const psEl = document.getElementById('se-post-scarcity-val');
        if (psEl) psEl.textContent = Number(inst.post_scarcity_index || 0).toFixed(2);

        const bmEl = document.getElementById('se-black-market-line');
        if (bmEl) {
            const sec = String(inst.dominant_black_market_sector || 'minimal').replace(/_/g, ' ');
            const idx = Number(inst.post_scarcity_black_market_index || 0).toFixed(2);
            bmEl.textContent = `Shadow Market (${idx}): ${sec}`;
        }
    }

    _renderGDPChartAndToggles(seriesList, limitId, togglesId, canvasId, hiddenSet, field = 'gdp') {
        const limitEl = document.getElementById(limitId);
        const togglesEl = document.getElementById(togglesId);
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;

        const maxCount = limitEl ? (parseInt(limitEl.value, 10) || 6) : 6;
        const candidates = seriesList.slice(0, maxCount);
        const palette = [
            '#38bdf8', '#fbbf24', '#34d399', '#c084fc', '#f43f5e',
            '#fb923c', '#a3e635', '#22d3ee', '#f472b6', '#e2e8f0',
        ];
        const fmtVal = (v) => {
            if (field === 'psi') return Number(v || 0).toFixed(2);
            if (field === 'gdp') {
                if (v >= 1e6) return `${(v / 1e6).toFixed(1)}T`;
                if (v >= 1e3) return `${(v / 1e3).toFixed(1)}B`;
                return `${Number(v || 0).toFixed(1)}M`;
            }
            if (v >= 1e12) return `${(v / 1e12).toFixed(2)}T`;
            if (v >= 1e9) return `${(v / 1e9).toFixed(2)}B`;
            if (v >= 1e6) return `${(v / 1e6).toFixed(2)}M`;
            if (v >= 1e3) return `${(v / 1e3).toFixed(1)}K`;
            return `${Math.round(v || 0)}`;
        };

        if (togglesEl) {
            togglesEl.innerHTML = '';
            candidates.forEach((s, idx) => {
                const col = palette[idx % palette.length];
                const isOn = !hiddenSet.has(s.id);
                const btn = document.createElement('button');
                btn.className = 'tool-btn';
                btn.style.fontSize = '8.5px';
                btn.style.padding = '2px 5px';
                btn.style.borderColor = isOn ? col : '#334155';
                btn.style.color = isOn ? '#f8fafc' : '#64748b';
                btn.style.opacity = isOn ? '1.0' : '0.55';
                const curVal = field === 'pop' ? s.population : (field === 'k' ? s.k : (field === 'psi' ? s.psi : s.gdp));
                btn.textContent = `${isOn ? '●' : '○'} ${s.name.split(' ')[0]} (${fmtVal(curVal)})`;
                btn.title = `${s.name}${s.body_name ? ' [' + s.body_name + ']' : ''}: ${field.toUpperCase()} = ${fmtVal(curVal)}`;
                btn.addEventListener('click', () => {
                    if (hiddenSet.has(s.id)) hiddenSet.delete(s.id);
                    else hiddenSet.add(s.id);
                    if (window.app && window.app.currentState && window.app.currentState.economy) {
                        this.updateEconomyUI(window.app.currentState.economy);
                    }
                });
                togglesEl.appendChild(btn);
            });
        }

        const active = candidates
            .map((s, idx) => ({ ...s, color: palette[idx % palette.length] }))
            .filter(s => !hiddenSet.has(s.id));

        const ctx = canvas.getContext('2d');
        const w = canvas.width;
        const h = canvas.height;
        ctx.fillStyle = '#090e17';
        ctx.fillRect(0, 0, w, h);

        if (active.length === 0 || active.every(s => !s.points || s.points.length < 2)) {
            ctx.fillStyle = '#576982';
            ctx.font = '10px Consolas, monospace';
            ctx.fillText(`Accumulating ${field.toUpperCase()} history...`, 14, h / 2);
            return;
        }

        const isLog = (this.chartScaleModes[canvasId] === 'log') && (field !== 'psi');
        const mapVal = (v) => isLog ? Math.log10(Math.max(1e-4, Number(v || 0))) : Number(v || 0);

        let minY = Infinity, maxY = -Infinity;
        let minVal = isLog ? Infinity : 0;
        let maxVal = isLog ? -Infinity : (field === 'psi' ? 0.5 : 1e-6);
        active.forEach(s => {
            (s.points || []).forEach(p => {
                const v = mapVal(p[field] ?? 0);
                if (p.year < minY) minY = p.year;
                if (p.year > maxY) maxY = p.year;
                if (v < minVal) minVal = v;
                if (v > maxVal) maxVal = v;
            });
        });
        if (maxY <= minY) maxY = minY + 1;
        if (isLog) {
            minVal = Math.floor(minVal - 0.15);
            maxVal = Math.ceil(maxVal + 0.15);
            if (maxVal <= minVal) maxVal = minVal + 1;
        }
        const valSpan = Math.max(1e-6, maxVal - minVal);

        const padL = 44, padR = 10, padT = 12, padB = 18;
        const plotW = w - padL - padR;
        const plotH = h - padT - padB;

        // Gridlines & Y-axis labels
        ctx.strokeStyle = 'rgba(148, 163, 184, 0.14)';
        ctx.lineWidth = 0.8;
        ctx.font = '8.5px Consolas, monospace';
        ctx.fillStyle = '#64748b';
        for (let i = 0; i <= 3; i++) {
            const gy = padT + (i / 3) * plotH;
            ctx.beginPath();
            ctx.moveTo(padL, gy);
            ctx.lineTo(w - padR, gy);
            ctx.stroke();
            const rawV = maxVal - (i / 3) * valSpan;
            const dispV = isLog ? Math.pow(10, rawV) : rawV;
            ctx.fillText(fmtVal(dispV), 4, gy + 3);
        }

        // Draw multi-series lines
        active.forEach(s => {
            const pts = s.points || [];
            if (pts.length < 2) return;
            ctx.beginPath();
            pts.forEach((p, idx) => {
                const v = mapVal(p[field] ?? 0);
                const px = padL + ((p.year - minY) / (maxY - minY)) * plotW;
                const py = padT + (1.0 - ((v - minVal) / valSpan)) * plotH;
                if (idx === 0) ctx.moveTo(px, py);
                else ctx.lineTo(px, py);
            });
            ctx.strokeStyle = s.color;
            ctx.lineWidth = 1.6;
            ctx.stroke();

            const last = pts[pts.length - 1];
            const lv = mapVal(last[field] ?? 0);
            const lx = padL + ((last.year - minY) / (maxY - minY)) * plotW;
            const ly = padT + (1.0 - ((lv - minVal) / valSpan)) * plotH;
            ctx.beginPath();
            ctx.arc(lx, ly, 2.5, 0, Math.PI * 2);
            ctx.fillStyle = s.color;
            ctx.fill();
        });

        ctx.fillStyle = '#64748b';
        ctx.fillText(`Y${Math.round(minY)}`, padL, h - 4);
        ctx.fillText(`Y${Math.round(maxY)}`, w - 34, h - 4);
    }

    updateLineagesUI(linData) {
        const sumEl = document.getElementById('lineages-summary-bar');
        const box = document.getElementById('lineages-list-box');
        if (sumEl) {
            sumEl.textContent = `Founders: ${linData.founder_count} (${linData.male_founders}M / ${linData.female_founders}F) | Total Kin: ${(linData.total_members || 0).toLocaleString()} | Legends: ${linData.total_legends || 0}`;
        }
        if (!box || !linData.lineages) return;
        box.innerHTML = '';

        const toneColors = {
            founding: 'badge-blue',
            endurance: 'badge-amber',
            schism: 'badge-purple',
            prosperity: 'badge-green',
        };

        linData.lineages.forEach(l => {
            const card = document.createElement('div');
            card.className = 'statute-card';
            card.style.borderLeftColor = l.founder_sex === 'M' ? '#38bdf8' : '#ec4899';
            const legendsHtml = (l.legends || []).map(lg => `
                <div style="margin-top:4px;padding:4px 6px;background:#090e17;border-radius:4px;border:1px solid #1e293b;">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-weight:700;color:#fbbf24;font-size:9px;">[Yr ${lg.year}] ${lg.title}</span>
                        <span class="badge-pill ${toneColors[lg.tone] || 'badge-blue'}">${lg.tone}</span>
                    </div>
                    <div style="font-size:9px;color:#cbd5e1;margin-top:1px;">${lg.summary}</div>
                </div>
            `).join('');

            card.innerHTML = `
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-weight:700;color:#fff">${l.id} · ${l.founder_name} (${l.founder_sex})</span>
                    <span class="badge-pill badge-blue">${l.current_members.toLocaleString()} (${(l.share * 100).toFixed(1)}%)</span>
                </div>
                <div style="font-size:9px;color:#8fa2bd;margin-top:2px;">
                    Traits: <b>${(l.traits || []).join(', ')}</b> | Notable Events: ${(l.notable_events || []).length}
                </div>
                ${legendsHtml}
            `;
            box.appendChild(card);
        });
    }

    inspectTradeRoute(rt) {
        const key = `${rt.origin_id}->${rt.dest_id}`;
        this.selectedRouteKey = key;
        this.selectedBodyId = null;
        const dr = document.getElementById('orrery-body-drawer');
        const title = document.getElementById('orrery-drawer-title');
        const content = document.getElementById('orrery-drawer-content');
        const sw3 = document.getElementById('btn-switch-homeworld-surface');
        const sw2 = document.getElementById('btn-switch-body-2d');
        if (sw3) sw3.style.display = 'none';
        if (sw2) sw2.style.display = 'none';
        if (!dr || !title || !content) return;
        dr.style.display = 'block';
        title.textContent = `TRADE CORRIDOR: ${rt.origin_id} → ${rt.dest_id}`;
        content.innerHTML = `<div style="font-size:9px;color:#94a3b8;">Loading live cargo telemetry...</div>`;

        fetch('/api/trade_routes')
            .then(r => r.json())
            .then(res => {
                const routes = (res && Array.isArray(res.routes)) ? res.routes : [];
                const match = routes.find(x => x.scope === 'interplanetary' && x.origin_id === rt.origin_id && x.dest_id === rt.dest_id)
                    || routes.find(x => x.origin_id === rt.origin_id && x.dest_id === rt.dest_id);
                if (!match) {
                    content.innerHTML = `<div style="font-size:9.2px;color:#cbd5e1;">
                        <div><b>Cargo:</b> ${rt.cargo || 'Orbital Freight'}</div>
                        <div><b>Corridor Volume:</b> ${rt.volume || 0}</div>
                        <div style="margin-top:4px;color:#94a3b8;">No detailed ledger entry found in /api/trade_routes yet.</div>
                    </div>`;
                    return;
                }
                title.textContent = `ROUTE: ${match.direction_label}`;
                content.innerHTML = `
                    <div style="font-size:8.6px;color:#cbd5e1;margin-bottom:5px;">
                        Scope: <b style="color:#34d399;">${match.scope}</b> · Primary Cargo: <b>${match.primary_cargo}</b>
                    </div>
                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:3px;font-family:Consolas,monospace;font-size:8.6px;">
                        <div>Goods: <b style="color:#fbbf24;">${match.goods_mcr_yr} M Cr/yr</b></div>
                        <div>Energy: <b style="color:#38bdf8;">${match.energy_mw} MW</b></div>
                        <div>Volatiles: <b style="color:#34d399;">${match.volatiles_tons_yr} t/yr</b></div>
                        <div>Metals/Ore: <b style="color:#e2e8f0;">${match.metals_tons_yr} t/yr</b></div>
                        <div>People: <b style="color:#f0abfc;">${match.people_migrants_yr} /yr</b></div>
                        <div>Data/Tech: <b style="color:#7dd3fc;">${match.data_bandwidth_gbps} Gbps</b></div>
                        <div>Light-Lag τ: <b>${match.light_lag_min} min</b></div>
                        <div>Delta-v: <b>${match.delta_v_kms} km/s</b></div>
                        <div>Markup μ: <b>${match.tariff_markup_mu}×</b></div>
                        <div>Diffusion: <b>${match.tech_diffusion_rate}</b></div>
                    </div>
                    <div style="margin-top:6px;padding-top:5px;border-top:1px solid #212f47;font-size:8.3px;color:#fda4af;">
                        <b>Hornborg Net Transfer</b><br>
                        Exergy: <b>${match.hornborg_net_exergy}</b> · Land: <b>${match.hornborg_net_land} ha</b> · Labor: <b>${match.hornborg_net_labor} yrs</b>
                    </div>
                    <div style="margin-top:6px;display:flex;gap:5px;">
                        <button id="btn-orrery-open-networks-route" class="tool-btn" type="button" style="flex:1;padding:3px 6px;font-size:8.4px;">Open in Networks Inspector</button>
                    </div>
                `;
                if (window.networksUI) {
                    window.networksUI._tradeRoutes = routes;
                    window.networksUI._routeScope = 'interplanetary';
                    window.networksUI._selectedRouteId = match.route_id;
                    const scSel = document.getElementById('route-scope-filter');
                    if (scSel) scSel.value = 'interplanetary';
                    window.networksUI._renderTradeRoutesList();
                    window.networksUI._renderTradeRouteCard(match.route_id);
                }
                const jumpBtn = document.getElementById('btn-orrery-open-networks-route');
                if (jumpBtn) {
                    jumpBtn.addEventListener('click', () => {
                        const tabBtn = document.querySelector('[data-tab="tab-networks"], .branch-item[data-target="tab-networks"]');
                        if (tabBtn) tabBtn.click();
                    });
                }
            })
            .catch(() => {
                content.innerHTML = `<div style="font-size:9px;color:#f87171;">Failed to fetch /api/trade_routes.</div>`;
            });
    }

    _drawShadedPlanet(ctx, x, y, r, baseHex, highlightHex, starX, starY, hasRings = false) {
        if (hasRings) {
            ctx.save();
            ctx.translate(x, y);
            ctx.rotate(-0.35);
            ctx.beginPath();
            ctx.ellipse(0, 0, r * 2.15, r * 0.65, 0, 0, Math.PI * 2);
            ctx.strokeStyle = 'rgba(253, 230, 138, 0.45)';
            ctx.lineWidth = Math.max(1.2, r * 0.25);
            ctx.stroke();
            ctx.restore();
        }

        const angToStar = Math.atan2(starY - y, starX - x);
        const lx = x + Math.cos(angToStar) * r * 0.42;
        const ly = y + Math.sin(angToStar) * r * 0.42;
        const grad = ctx.createRadialGradient(lx, ly, r * 0.08, x, y, r * 1.05);
        grad.addColorStop(0, highlightHex);
        grad.addColorStop(0.58, baseHex);
        grad.addColorStop(1, '#090d18');

        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fillStyle = grad;
        ctx.fill();
    }

    renderOrrery(state) {
        if (!this.orreryCanvas || !state || !state.solar_system) return;
        const solar = state.solar_system;
        const ctx = this.orreryCanvas.getContext('2d');
        const w = this.orreryCanvas.width;
        const h = this.orreryCanvas.height;
        if (w === 0 || h === 0) return;

        const nowSec = performance.now() * 0.001;

        // 1. Deep-Space Gradient & Galactic Nebula Wash
        const bgGrad = ctx.createRadialGradient(w * 0.5, h * 0.5, 20, w * 0.5, h * 0.5, Math.max(w, h) * 0.72);
        bgGrad.addColorStop(0, '#070e1d');
        bgGrad.addColorStop(0.55, '#03060f');
        bgGrad.addColorStop(1, '#010308');
        ctx.fillStyle = bgGrad;
        ctx.fillRect(0, 0, w, h);

        // Subtle tilted nebula band
        ctx.save();
        ctx.translate(w * 0.5, h * 0.5);
        ctx.rotate(-0.42);
        const neb = ctx.createLinearGradient(0, -h * 0.22, 0, h * 0.22);
        neb.addColorStop(0, 'rgba(30, 58, 138, 0)');
        neb.addColorStop(0.5, 'rgba(56, 100, 185, 0.07)');
        neb.addColorStop(1, 'rgba(88, 28, 135, 0)');
        ctx.fillStyle = neb;
        ctx.fillRect(-w, -h * 0.22, w * 2, h * 0.44);
        ctx.restore();

        // 2. Shining, Twinkling Multi-Spectral Background Starfield
        for (let i = 0; i < this.bgStars.length; i++) {
            const st = this.bgStars[i];
            const sx = ((st.u * w + this.orreryPanX * st.parallax) % w + w) % w;
            const sy = ((st.v * h + this.orreryPanY * st.parallax) % h + h) % h;
            const tw = 0.55 + 0.45 * Math.sin(nowSec * st.freq + st.phase);
            ctx.globalAlpha = tw;
            ctx.fillStyle = st.color;
            ctx.beginPath();
            ctx.arc(sx, sy, st.r, 0, Math.PI * 2);
            ctx.fill();

            if (st.bright && tw > 0.72) {
                const sp = st.r * 3.4 * tw;
                ctx.strokeStyle = st.color;
                ctx.lineWidth = 0.75;
                ctx.beginPath();
                ctx.moveTo(sx - sp, sy); ctx.lineTo(sx + sp, sy);
                ctx.moveTo(sx, sy - sp); ctx.lineTo(sx, sy + sp);
                ctx.stroke();
            }
        }
        ctx.globalAlpha = 1.0;

        // World-to-screen zoom & pan origin
        const cx = w * 0.5 + this.orreryPanX;
        const cy = h * 0.5 + this.orreryPanY;
        const baseMaxR = Math.min(w, h) * 0.43;
        const z = this.orreryZoom;
        const mapRadius = (rAu) => baseMaxR * z * Math.pow(Math.max(0.04, rAu) / 10.2, 0.44);
        const bodyScale = Math.pow(z, 0.34);

        const colonizedSet = new Set((solar.colonies || []).map(c => c.body_id));
        const bodyCoords = {};
        this.bodyScreenCoords = [];

        // 3. Orbiting Background Asteroid Belt Dust Ring (2.15 - 3.33 AU)
        for (let i = 0; i < this.beltDust.length; i++) {
            const d = this.beltDust[i];
            const rPx = mapRadius(d.rAu);
            const ang = d.ang0 + nowSec * d.omega;
            const ax = cx + rPx * Math.cos(ang);
            const ay = cy + rPx * Math.sin(ang);
            if (ax < -10 || ax > w + 10 || ay < -10 || ay > h + 10) continue;
            ctx.fillStyle = `rgba(180, 190, 210, ${d.alpha})`;
            ctx.fillRect(ax, ay, d.sz, d.sz);
        }

        // 4. Primary Heliocentric Orbital Rings
        (solar.bodies || []).forEach(b => {
            if (b.parent_id) return;
            const rPx = mapRadius(b.heliocentric_r_au);
            ctx.beginPath();
            ctx.arc(cx, cy, rPx, 0, 2 * Math.PI);
            ctx.strokeStyle = b.body_class === 'asteroid_belt'
                ? 'rgba(148, 163, 184, 0.24)'
                : (b.body_id === 'binary_barycenter' ? 'rgba(251, 191, 36, 0.24)' : 'rgba(56, 189, 248, 0.16)');
            ctx.setLineDash(b.body_class === 'asteroid_belt' ? [4, 4] : []);
            ctx.lineWidth = 1.0;
            ctx.stroke();
            ctx.setLineDash([]);
        });

        // 5. Host Star with Multi-Layer Solar Corona & Flare Rays
        const starR = 14 * Math.pow(z, 0.28);
        const outerCorona = ctx.createRadialGradient(cx, cy, starR * 0.2, cx, cy, starR * 3.4);
        outerCorona.addColorStop(0, '#ffffff');
        outerCorona.addColorStop(0.22, '#fef08a');
        outerCorona.addColorStop(0.52, 'rgba(245, 158, 11, 0.45)');
        outerCorona.addColorStop(1, 'rgba(245, 158, 11, 0)');
        ctx.fillStyle = outerCorona;
        ctx.beginPath();
        ctx.arc(cx, cy, starR * 3.4, 0, 2 * Math.PI);
        ctx.fill();

        // 6. Compute Screen Positions for All Celestial Bodies (zoom-expanding binary & moon orbits!)
        (solar.bodies || []).forEach(b => {
            if (!b.parent_id || b.body_class === 'lagrange_hub') {
                const rPx = mapRadius(b.heliocentric_r_au);
                const ang = Math.atan2(b.y_au, b.x_au);
                bodyCoords[b.body_id] = { x: cx + rPx * Math.cos(ang), y: cy + rPx * Math.sin(ang), b };
            }
        });
        const localOrbitScale = Math.pow(z, 0.62);
        (solar.bodies || []).forEach(b => {
            if (b.parent_id && b.body_class !== 'lagrange_hub' && bodyCoords[b.parent_id]) {
                const p = bodyCoords[b.parent_id];
                const baseOff = b.parent_id === 'binary_barycenter'
                    ? (b.body_id === 'homeworld' ? 15 : 19)
                    : (b.body_id === 'low_orbit_ring' ? 12 : 23);
                const off = baseOff * localOrbitScale;
                bodyCoords[b.body_id] = { x: p.x + off * Math.cos(b.phase_rad), y: p.y + off * Math.sin(b.phase_rad), b };
            }
        });
        (solar.bodies || []).forEach(b => {
            if (b.parent_id && !bodyCoords[b.body_id] && bodyCoords[b.parent_id]) {
                const p = bodyCoords[b.parent_id];
                const baseOff = b.body_id === 'low_orbit_ring' ? 11 : 19;
                const off = baseOff * localOrbitScale;
                bodyCoords[b.body_id] = { x: p.x + off * Math.cos(b.phase_rad), y: p.y + off * Math.sin(b.phase_rad), b };
            }
        });

        // 7. Binary Barycenter (Center of Gravity) & Mutual Binary Orbit Ring
        const baryPos = bodyCoords['binary_barycenter'];
        if (baryPos) {
            ctx.beginPath();
            ctx.arc(baryPos.x, baryPos.y, 17 * localOrbitScale, 0, Math.PI * 2);
            ctx.strokeStyle = 'rgba(251, 191, 36, 0.35)';
            ctx.setLineDash([3, 3]);
            ctx.lineWidth = 1.0;
            ctx.stroke();
            ctx.setLineDash([]);

            ctx.strokeStyle = '#fbbf24';
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            ctx.moveTo(baryPos.x - 4, baryPos.y); ctx.lineTo(baryPos.x + 4, baryPos.y);
            ctx.moveTo(baryPos.x, baryPos.y - 4); ctx.lineTo(baryPos.x, baryPos.y + 4);
            ctx.stroke();
        }

        // 8. Procedural Resource Asteroids & Active Asteroid Mining Fleets!
        const asteroidCoords = {};
        (solar.asteroid_nodes || []).forEach(ast => {
            const rAu = Math.hypot(ast.x_au, ast.y_au);
            const rPx = mapRadius(rAu);
            const ang = Math.atan2(ast.y_au, ast.x_au);
            const ax = cx + rPx * Math.cos(ang);
            const ay = cy + rPx * Math.sin(ang);
            asteroidCoords[ast.asteroid_id] = { x: ax, y: ay, ast };

            if (ax < -20 || ax > w + 20 || ay < -20 || ay > h + 20) return;
            const isMined = (ast.active_miners || 0) > 0;
            const aRad = (isMined ? 3.4 : 2.1) * Math.min(2.6, bodyScale);

            ctx.save();
            ctx.translate(ax, ay);
            ctx.rotate(ast.phase_rad * 2.0);
            ctx.fillStyle = ast.spectral_type === 'M-type'
                ? '#fcd34d'
                : (ast.spectral_type === 'C-type' ? '#7dd3fc' : '#cbd5e1');
            ctx.beginPath();
            ctx.moveTo(-aRad, -aRad * 0.5);
            ctx.lineTo(0, -aRad);
            ctx.lineTo(aRad, -aRad * 0.3);
            ctx.lineTo(aRad * 0.7, aRad * 0.9);
            ctx.lineTo(-aRad * 0.8, aRad * 0.7);
            ctx.closePath();
            ctx.fill();
            ctx.restore();

            if (isMined || z >= 2.8) {
                ctx.fillStyle = isMined ? '#fde68a' : 'rgba(148,163,184,0.75)';
                ctx.font = '9px Consolas, monospace';
                ctx.fillText(ast.name, ax + aRad + 4, ay + 3);
            }
        });

        // Animate Active Asteroid Mining Fleets, Pulsing Extraction Beams, & Ore Haulers!
        (solar.mining_operations || []).forEach((op, idx) => {
            const hub = bodyCoords[op.origin_body_id];
            const astInfo = asteroidCoords[op.asteroid_id];
            if (!hub || !astInfo) return;

            // Mining haulage corridor
            ctx.beginPath();
            ctx.moveTo(hub.x, hub.y);
            ctx.lineTo(astInfo.x, astInfo.y);
            ctx.strokeStyle = op.spectral_type === 'M-type'
                ? 'rgba(251, 191, 36, 0.36)'
                : 'rgba(56, 189, 248, 0.34)';
            ctx.setLineDash([3, 4]);
            ctx.lineWidth = 1.1;
            ctx.stroke();
            ctx.setLineDash([]);

            // Orbiting mining drones at the asteroid firing pulsing extraction laser beams!
            const nDrones = Math.min(3, Math.max(1, op.miners_count || 1));
            const orbitR = (8.0 + 2.5 * nDrones) * Math.min(2.2, bodyScale);
            for (let d = 0; d < nDrones; d++) {
                const dAng = nowSec * 2.2 + idx * 1.3 + (d / nDrones) * Math.PI * 2;
                const dx = astInfo.x + Math.cos(dAng) * orbitR;
                const dy = astInfo.y + Math.sin(dAng) * orbitR;

                // Pulsing laser extraction beam into asteroid core
                const pulse = 0.45 + 0.55 * Math.sin(nowSec * 9.0 + idx + d * 2.1);
                ctx.strokeStyle = op.spectral_type === 'M-type'
                    ? `rgba(253, 224, 71, ${pulse})`
                    : `rgba(34, 211, 238, ${pulse})`;
                ctx.lineWidth = 1.3;
                ctx.beginPath();
                ctx.moveTo(dx, dy);
                ctx.lineTo(astInfo.x, astInfo.y);
                ctx.stroke();

                // Mining drone hull
                ctx.fillStyle = '#f8fafc';
                ctx.fillRect(dx - 1.8, dy - 1.8, 3.6, 3.6);
            }

            // Laden ore barge streaming back from asteroid -> colony/Homeworld
            const haulT = (nowSec * 0.28 + idx * 0.19) % 1.0;
            const hx = astInfo.x + (hub.x - astInfo.x) * haulT;
            const hy = astInfo.y + (hub.y - astInfo.y) * haulT;
            ctx.beginPath();
            ctx.arc(hx, hy, 2.6, 0, Math.PI * 2);
            ctx.fillStyle = op.spectral_type === 'M-type' ? '#fbbf24' : '#38bdf8';
            ctx.fill();
        });

        // 9. Animated Interplanetary Trade Corridors & Freighters
        this.routeScreenSegs = [];
        (solar.active_trade_routes || []).forEach((rt, idx) => {
            const pA = bodyCoords[rt.origin_id];
            const pB = bodyCoords[rt.dest_id];
            if (!pA || !pB) return;

            const mx = (pA.x + pB.x) / 2 + (cy - (pA.y + pB.y) / 2) * 0.14;
            const my = (pA.y + pB.y) / 2 - (cx - (pA.x + pB.x) / 2) * 0.14;
            this.routeScreenSegs.push({ rt, idx, pA, mx, my, pB });
            const isSelRoute = this.selectedRouteKey === `${rt.origin_id}->${rt.dest_id}`;
            ctx.beginPath();
            ctx.moveTo(pA.x, pA.y);
            ctx.quadraticCurveTo(mx, my, pB.x, pB.y);
            ctx.strokeStyle = isSelRoute ? '#fde047' : (rt.color || 'rgba(251,191,36,0.55)');
            ctx.globalAlpha = isSelRoute ? 0.92 : 0.42;
            ctx.lineWidth = isSelRoute ? 3.8 : Math.max(1.0, Math.min(2.8, rt.volume / 10.0));
            ctx.stroke();
            ctx.globalAlpha = 1.0;

            for (let dir = 0; dir < 2; dir++) {
                const rawT = (nowSec * 0.24 + idx * 0.17 + dir * 0.5) % 1.0;
                const t = dir === 0 ? rawT : (1.0 - rawT);
                const omt = 1.0 - t;
                const fx = omt * omt * pA.x + 2 * omt * t * mx + t * t * pB.x;
                const fy = omt * omt * pA.y + 2 * omt * t * my + t * t * pB.y;
                ctx.beginPath();
                ctx.arc(fx, fy, 2.7, 0, Math.PI * 2);
                ctx.fillStyle = rt.color || '#fbbf24';
                ctx.fill();
            }
        });

        // 10. 3D-Shaded Planetary Discs & Colony Badges
        Object.values(bodyCoords).forEach(({ x, y, b }) => {
            if (b.body_class === 'barycenter') return;
            this.bodyScreenCoords.push({ x, y, b });
            const isCol = colonizedSet.has(b.body_id) || b.body_id === 'homeworld';
            const isSel = this.selectedBodyId === b.body_id;

            let rad = 5.0 * bodyScale;
            let baseCol = '#64748b', hiCol = '#cbd5e1';
            let hasRings = false;

            if (b.body_id === 'homeworld') {
                rad = 8.2 * bodyScale; baseCol = '#1d4ed8'; hiCol = '#7dd3fc';
            } else if (b.body_id === 'thurayya') {
                rad = 7.8 * bodyScale; baseCol = '#d97706'; hiCol = '#fef08a';
            } else if (b.body_id === 'kronos_ice_giant') {
                rad = 9.5 * bodyScale; baseCol = '#b45309'; hiCol = '#fde68a'; hasRings = true;
            } else if (b.body_class === 'gas_giant') {
                rad = 10.8 * bodyScale; baseCol = '#c2410c'; hiCol = '#fed7aa';
            } else if (b.body_id === 'ares_basin') {
                rad = 6.8 * bodyScale; baseCol = '#b91c1c'; hiCol = '#fca5a5';
            } else if (b.body_id === 'vulcan_forge') {
                rad = 5.8 * bodyScale; baseCol = '#7c2d12'; hiCol = '#fdba74';
            } else if (b.body_class === 'lagrange_hub' || b.body_class === 'orbital_hub') {
                rad = 4.2 * bodyScale; baseCol = '#7e22ce'; hiCol = '#e9d5ff';
            }

            this._drawShadedPlanet(ctx, x, y, rad, baseCol, hiCol, cx, cy, hasRings);

            if (isCol || isSel) {
                ctx.beginPath();
                ctx.arc(x, y, rad + 4, 0, 2 * Math.PI);
                ctx.strokeStyle = isSel ? '#fbbf24' : '#34d399';
                ctx.lineWidth = isSel ? 2.2 : 1.4;
                ctx.stroke();
            }

            ctx.fillStyle = isCol ? '#ffffff' : '#94a3b8';
            ctx.font = '10px Consolas, monospace';
            const lagTag = b.body_id === 'homeworld' ? ' (Qamar)' : ` [${b.two_way_light_lag_home_min}m]`;
            ctx.fillText(b.name.split(' ')[0] + (isCol ? lagTag : ''), x + rad + 6, y + 3);
        });

        // 11. Top-Right Space Economy & Asteroid Mining HUD
        const opsCount = (solar.mining_operations || []).length;
        const metalsYr = Math.round(solar.annual_metals_mined_tons || 0).toLocaleString();
        const volsYr = Math.round(solar.annual_volatiles_mined_tons || 0).toLocaleString();
        const resPct = state.resources ? `${state.resources.mineral_stock_pct}%` : '100%';
        const hudW = 355;
        const hudH = 88;
        ctx.fillStyle = 'rgba(8, 13, 24, 0.86)';
        ctx.strokeStyle = opsCount > 0 ? '#fbbf24' : '#212f47';
        ctx.lineWidth = 1;
        ctx.fillRect(w - hudW - 14, 14, hudW, hudH);
        ctx.strokeRect(w - hudW - 14, 14, hudW, hudH);

        ctx.fillStyle = '#fde68a';
        ctx.font = 'bold 10px Consolas, monospace';
        ctx.fillText(`SPACE & ASTEROID MINING (Zoom: ${z.toFixed(1)}x)`, w - hudW - 4, 30);
        ctx.fillStyle = '#cbd5e1';
        ctx.font = '10px Consolas, monospace';
        ctx.fillText(`Active Fleets: ${opsCount} | Colonies: ${solar.colonized_count || 0}`, w - hudW - 4, 45);
        ctx.fillStyle = '#34d399';
        ctx.fillText(`Ore: ${metalsYr} t/yr | Ice: ${volsYr} t/yr | Crustal: ${resPct}`, w - hudW - 4, 59);
        const se = state.space_economy;
        if (se && se.launch_architecture) {
            const modeStr = String(se.launch_architecture.dominant_mode || 'pre_orbital').replace(/_/g, ' ');
            const kStr = Number(se.cislunar_k_factor ?? 2.4).toFixed(2);
            const gwStr = Number(se.orbital_compute_and_heat?.orbital_compute_gw || 0).toFixed(1);
            ctx.fillStyle = '#38bdf8';
            ctx.fillText(`Stack: ${modeStr} | K=${kStr} | AI ${gwStr} GW`, w - hudW - 4, 73);
        }
    }
}
