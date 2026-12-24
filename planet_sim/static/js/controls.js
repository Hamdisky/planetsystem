/**
 * planet_sim/static/js/controls.js
 * Master interactive controller:
 * - Bidirectional slider/numeric entry sync
 * - Play/Pause and Logarithmic Speed warp
 * - Tab switching
 * - Calculator & Recommendation engine dispatch
 * - God Mode trigger
 * - Fast telemetry polling
 */

class DashboardController {
    constructor() {
        this.currentState = null;
        this.activeView = '3d'; // '3d' or '2d'
        this.isTimeSkipping = false;
        
        // Canvas references
        this.canvas3D = document.getElementById('canvas-3d');
        this.canvas2D = document.getElementById('canvas-2d');
        this.canvasOrrery = document.getElementById('canvas-orrery');
        
        this.renderer3D = new PlanetRenderer3D(this.canvas3D);
        this.rendererMap = new MapRenderer2D(
            this.canvas2D,
            (agent) => this.showAgentInspector(agent),
            (city) => this.showCitySelected(city)
        );
        this.charts = new SimulationCharts();
        this.refinements = new RefinementsUI();
        this.batch3 = new Batch3UI();
        this.macroUI = typeof MacroEconUI === 'function' ? new MacroEconUI() : null;
        
        this.initSidebarResizer();
        this._bindUI();
        this._initCanvases();
        this.fetchFullState();
        
        // Start polling loop (~12 fps)
        setInterval(() => this.pollTick(), 80);
        // Animation render loop
        const loop = () => {
            this.render();
            requestAnimationFrame(loop);
        };
        requestAnimationFrame(loop);
    }

    initSidebarResizer() {
        const resizer = document.getElementById('sidebar-resizer');
        const panel = document.getElementById('sidebar-panel');
        if (!resizer || !panel) return;

        const MIN_W = 320;
        const DEFAULT_W = 440;
        const WIDE_W = 680;
        const STORAGE_KEY = 'hamdi_sim_sidebar_width';

        const clampW = (w) => {
            const maxW = Math.max(MIN_W + 60, Math.floor(window.innerWidth * 0.78));
            return Math.max(MIN_W, Math.min(maxW, Math.round(w)));
        };

        let rafId = null;
        const applyWidth = (w, persist = false) => {
            const next = clampW(w);
            panel.style.width = `${next}px`;
            if (persist) {
                try { localStorage.setItem(STORAGE_KEY, String(next)); } catch (_) {}
            }
            if (!rafId) {
                rafId = requestAnimationFrame(() => {
                    rafId = null;
                    window.dispatchEvent(new Event('resize'));
                });
            }
        };

        try {
            const saved = parseInt(localStorage.getItem(STORAGE_KEY) || '', 10);
            if (!Number.isNaN(saved) && saved >= MIN_W) applyWidth(saved, false);
        } catch (_) {}

        let dragging = false;
        const onMove = (clientX) => {
            if (!dragging) return;
            applyWidth(window.innerWidth - clientX, false);
        };
        const stopDrag = () => {
            if (!dragging) return;
            dragging = false;
            resizer.classList.remove('dragging');
            document.body.classList.remove('sidebar-resizing');
            const cur = panel.getBoundingClientRect().width;
            applyWidth(cur, true);
        };

        resizer.addEventListener('pointerdown', (e) => {
            e.preventDefault();
            dragging = true;
            resizer.classList.add('dragging');
            document.body.classList.add('sidebar-resizing');
            try { resizer.setPointerCapture(e.pointerId); } catch (_) {}
        });
        resizer.addEventListener('pointermove', (e) => onMove(e.clientX));
        resizer.addEventListener('pointerup', stopDrag);
        resizer.addEventListener('pointercancel', stopDrag);
        resizer.addEventListener('dblclick', () => {
            const cur = panel.getBoundingClientRect().width;
            applyWidth(cur > 560 ? DEFAULT_W : WIDE_W, true);
        });
        window.addEventListener('resize', () => {
            const cur = panel.getBoundingClientRect().width;
            if (cur > window.innerWidth * 0.78) applyWidth(cur, false);
        });

        // Vertical drag splitter between BranchedMenu and lower tab reading window
        const vResizer = document.getElementById('sidebar-v-resizer');
        const menuEl = document.getElementById('sidebar-branched-menu');
        const fsBtn = document.getElementById('btn-sidebar-fullscreen');
        const V_KEY = 'hamdi_sim_menu_height';
        const clampH = (h) => Math.max(64, Math.min(Math.floor(window.innerHeight * 0.72), Math.round(h)));

        if (vResizer && menuEl) {
            try {
                const savedH = parseInt(localStorage.getItem(V_KEY) || '', 10);
                if (!Number.isNaN(savedH) && savedH >= 64) {
                    menuEl.style.maxHeight = `${clampH(savedH)}px`;
                    menuEl.style.height = `${clampH(savedH)}px`;
                }
            } catch (_) {}

            let vDragging = false;
            const stopVDrag = () => {
                if (!vDragging) return;
                vDragging = false;
                vResizer.classList.remove('dragging');
                document.body.classList.remove('sidebar-v-resizing');
                try { localStorage.setItem(V_KEY, String(Math.round(menuEl.getBoundingClientRect().height))); } catch (_) {}
            };
            vResizer.addEventListener('pointerdown', (e) => {
                if (e.target === fsBtn || document.body.classList.contains('tab-fullscreen-active')) return;
                e.preventDefault();
                vDragging = true;
                vResizer.classList.add('dragging');
                document.body.classList.add('sidebar-v-resizing');
                try { vResizer.setPointerCapture(e.pointerId); } catch (_) {}
            });
            vResizer.addEventListener('pointermove', (e) => {
                if (!vDragging) return;
                const top = menuEl.getBoundingClientRect().top;
                const nextH = clampH(e.clientY - top);
                menuEl.style.maxHeight = `${nextH}px`;
                menuEl.style.height = `${nextH}px`;
            });
            vResizer.addEventListener('pointerup', stopVDrag);
            vResizer.addEventListener('pointercancel', stopVDrag);
        }

        // Toggleable Fullscreen Reading Mode for the active lower tab pane
        if (fsBtn) {
            const setFs = (on) => {
                document.body.classList.toggle('tab-fullscreen-active', on);
                fsBtn.textContent = on ? '✕ Exit Fullscreen' : '⤢ Fullscreen';
                if (!on) window.dispatchEvent(new Event('resize'));
            };
            fsBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                setFs(!document.body.classList.contains('tab-fullscreen-active'));
            });
            document.addEventListener('keydown', (e) => {
                if (e.key === 'Escape' && document.body.classList.contains('tab-fullscreen-active')) {
                    setFs(false);
                }
            });
        }
    }

    _initCanvases() {
        const resize = () => {
            const container = document.getElementById('viewport-container');
            const w = container.clientWidth;
            const h = container.clientHeight;
            this.canvas3D.width = w;
            this.canvas3D.height = h;
            this.canvas2D.width = w;
            this.canvas2D.height = h;
            if (this.canvasOrrery) {
                this.canvasOrrery.width = w;
                this.canvasOrrery.height = h;
            }
        };
        window.addEventListener('resize', resize);
        resize();
    }

    _bindUI() {
        // 1. Play / Pause, Autopilot & Reset
        const playBtn = document.getElementById('btn-play');
        playBtn.addEventListener('click', () => {
            if (!this.currentState) return;
            const nextState = !this.currentState.running;
            this.currentState.running = nextState;
            fetch('/api/controls', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ running: nextState })
            });
            playBtn.classList.toggle('active', nextState);
            playBtn.innerHTML = nextState ? '❚❚ Pause' : '▶ Start';
        });

        const toggleAutopilot = () => {
            if (!this.currentState) return;
            const nextAuto = !Boolean(this.currentState.autopilot);
            this.currentState.autopilot = nextAuto;
            this.sendControlUpdate({ autopilot: nextAuto });
            this._syncAutopilotUI(nextAuto, nextAuto ? 'Administrator initializing...' : 'Manual control active');
        };
        const btnAutoHdr = document.getElementById('btn-autopilot');
        const btnAutoTab = document.getElementById('btn-autopilot-tab');
        if (btnAutoHdr) btnAutoHdr.addEventListener('click', toggleAutopilot);
        if (btnAutoTab) btnAutoTab.addEventListener('click', toggleAutopilot);

        // Per-domain granular Autopilot checkboxes
        document.querySelectorAll('.ap-domain-cb').forEach(cb => {
            cb.addEventListener('change', () => {
                const dom = cb.dataset.domain;
                if (!dom) return;
                this.sendControlUpdate({ autopilot_domains: { [dom]: cb.checked } });
            });
        });

        // Toggleable Headless Time-Skip (+N Years)
        const btnSkipToggle = document.getElementById('btn-timeskip-toggle');
        const skipPanel = document.getElementById('timeskip-panel');
        const btnSkipGo = document.getElementById('btn-timeskip-go');
        const skipYearsInput = document.getElementById('timeskip-years');
        if (btnSkipToggle && skipPanel) {
            btnSkipToggle.addEventListener('click', () => {
                const open = skipPanel.style.display === 'flex';
                skipPanel.style.display = open ? 'none' : 'flex';
                btnSkipToggle.classList.toggle('active', !open);
            });
        }
        if (btnSkipGo && skipYearsInput) {
            const modal = document.getElementById('timeskip-progress-modal');
            const detail = document.getElementById('timeskip-progress-detail');
            const fill = document.getElementById('timeskip-progress-fill');
            const runSkip = async () => {
                const totalYrs = Math.max(1, Math.min(250000, parseFloat(skipYearsInput.value) || 1000));
                btnSkipGo.disabled = true;
                btnSkipGo.textContent = 'Skipping...';
                this.isTimeSkipping = true;
                if (modal) modal.style.display = 'block';
                if (fill) fill.style.width = '0%';
                if (detail) detail.textContent = `0 / ${totalYrs.toLocaleString()} yr (0%)`;

                const numChunks = totalYrs <= 400 ? 1 : Math.min(25, Math.max(4, Math.ceil(totalYrs / 2000)));
                const chunkSize = totalYrs / numChunks;
                let doneYrs = 0;

                try {
                    for (let i = 0; i < numChunks; i++) {
                        const dtChunk = (i === numChunks - 1) ? (totalYrs - doneYrs) : chunkSize;
                        const resp = await fetch('/api/time_skip', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ years: dtChunk })
                        });
                        const res = await resp.json();
                        doneYrs += dtChunk;
                        const pct = Math.min(100, Math.round((doneYrs / totalYrs) * 100));
                        if (fill) fill.style.width = `${pct}%`;
                        if (detail) {
                            const popTxt = res && res.population_exact != null ? ` · Pop: ${this._formatPopValue(res.population_exact)}` : '';
                            detail.textContent = `${Math.round(doneYrs).toLocaleString()} / ${totalYrs.toLocaleString()} yr (${pct}%)${popTxt}`;
                        }
                    }
                    this.fetchFullState();
                } catch (err) {
                    console.error('Time skip failed:', err);
                } finally {
                    this.isTimeSkipping = false;
                    if (modal) modal.style.display = 'none';
                    btnSkipGo.disabled = false;
                    btnSkipGo.textContent = 'Go';
                }
            };
            btnSkipGo.addEventListener('click', runSkip);
            skipYearsInput.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') runSkip();
            });
        }

        document.getElementById('btn-reset').addEventListener('click', () => {
            if (confirm("Reset simulation to year zero with a new random seed?")) {
                fetch('/api/reset', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ seed: Date.now() })
                }).then(() => this.fetchFullState());
            }
        });

        // 2. View Mode Toggle (3D Globe vs 2D Map vs Solar System Orrery)
        const btnView3D = document.getElementById('btn-view-3d');
        const btnView2D = document.getElementById('btn-view-2d');
        const btnViewOrrery = document.getElementById('btn-view-orrery');
        const mapCtrls = document.getElementById('map-layer-controls');

        const switchViewport = (mode) => {
            this.activeView = mode;
            btnView3D.classList.toggle('active', mode === '3d');
            btnView2D.classList.toggle('active', mode === '2d');
            if (btnViewOrrery) btnViewOrrery.classList.toggle('active', mode === 'orrery');
            this.canvas3D.style.display = mode === '3d' ? 'block' : 'none';
            this.canvas2D.style.display = mode === '2d' ? 'block' : 'none';
            if (this.canvasOrrery) this.canvasOrrery.style.display = mode === 'orrery' ? 'block' : 'none';
            if (mapCtrls) mapCtrls.style.display = mode === '2d' ? 'flex' : 'none';
            if (mode === '2d' && this.rendererMap) this.rendererMap._updateZoomLabel();
            else if (mode === 'orrery' && this.batch3) this.batch3._updateOrreryZoomLabel();
        };
        this.switchViewport = switchViewport;

        this.selectCelestialBody = (bodyId, preferredMode = null) => {
            const nextBody = bodyId || 'homeworld';
            if (this.renderer3D && this.renderer3D.setActiveBody) this.renderer3D.setActiveBody(nextBody);
            if (this.rendererMap && this.rendererMap.setActiveBody) this.rendererMap.setActiveBody(nextBody);
            const bodySelEl = document.getElementById('surface-body-select');
            if (bodySelEl) bodySelEl.value = nextBody;
            const btnAlm = document.getElementById('btn-visit-thurayya');
            if (btnAlm) btnAlm.textContent = nextBody === 'thurayya' ? 'Visit Qamar' : 'Visit Thurayya';
            if (preferredMode) {
                switchViewport(preferredMode);
            } else if (this.activeView === 'orrery') {
                switchViewport('3d');
            }
            if (this.currentState) {
                this.updateUI(this.currentState);
            }
        };

        btnView3D.addEventListener('click', () => switchViewport('3d'));
        btnView2D.addEventListener('click', () => switchViewport('2d'));
        if (btnViewOrrery) btnViewOrrery.addEventListener('click', () => switchViewport('orrery'));

        const bodySel = document.getElementById('surface-body-select');
        if (bodySel) {
            bodySel.addEventListener('change', (e) => {
                this.selectCelestialBody(e.target.value, this.activeView === '2d' ? '2d' : '3d');
            });
        }
        const btnVisitThurayya = document.getElementById('btn-visit-thurayya');
        if (btnVisitThurayya) {
            btnVisitThurayya.addEventListener('click', () => {
                const curBody = this.renderer3D ? this.renderer3D.activeBodyId : 'homeworld';
                const nextBody = curBody === 'thurayya' ? 'homeworld' : 'thurayya';
                this.selectCelestialBody(nextBody, this.activeView === '2d' ? '2d' : '3d');
            });
        }
        const btnOrbitReset = document.getElementById('btn-3d-reset-orbit');
        if (btnOrbitReset) {
            btnOrbitReset.addEventListener('click', () => {
                if (this.activeView === 'orrery' && this.batch3 && this.batch3.resetOrreryView) {
                    this.batch3.resetOrreryView();
                } else if (this.activeView === '2d' && this.rendererMap) {
                    this.rendererMap.resetView();
                } else if (this.renderer3D && this.renderer3D.resetOrbit) {
                    this.renderer3D.resetOrbit();
                }
            });
        }

        // 2D Map Overlay Toggles
        const btnBorders = document.getElementById('btn-toggle-borders');
        if (btnBorders) {
            btnBorders.addEventListener('click', () => {
                this.rendererMap.showBorders = !this.rendererMap.showBorders;
                btnBorders.classList.toggle('active', this.rendererMap.showBorders);
            });
        }
        const btnNetwork = document.getElementById('btn-toggle-network');
        if (btnNetwork) {
            btnNetwork.addEventListener('click', () => {
                this.rendererMap.showTrade = !this.rendererMap.showTrade;
                btnNetwork.classList.toggle('active', this.rendererMap.showTrade);
            });
        }
        const heatSel = document.getElementById('heatmap-mode-select');
        if (heatSel) {
            heatSel.addEventListener('change', (e) => {
                this.rendererMap.heatmapMode = e.target.value;
            });
        }
        const btnZoomReset = document.getElementById('btn-zoom-reset');
        if (btnZoomReset) {
            btnZoomReset.addEventListener('click', () => {
                this.rendererMap.selectedCityId = null;
                this.rendererMap.resetView();
            });
        }

        // 3. Branched Menu Sidebar Navigation
        const menuEl = document.getElementById('sidebar-branched-menu');
        const activateTab = (tabId) => {
            document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
            const targetPane = document.getElementById(tabId);
            if (targetPane) targetPane.classList.add('active');
        };
        if (menuEl && window.BranchedMenu) {
            this.branchedMenu = new window.BranchedMenu(menuEl, {
                defaultOpen: [0],
                defaultActive: 'tab-terra',
                items: [
                    {
                        label: 'Planetary & Economy',
                        children: [
                            { value: 'tab-terra', label: 'Terraform', icon: '🌍' },
                            { value: 'tab-economy', label: 'Economy (CPI)', icon: '📊' },
                            { value: 'tab-cb', label: 'Central Banks', icon: '🏦' },
                            { value: 'tab-fx', label: 'Exchange Rates', icon: '💱' },
                            { value: 'tab-solar', label: 'Solar System', icon: '🪐' },
                        ]
                    },
                    {
                        label: 'Society & Cliodynamics',
                        children: [
                            { value: 'tab-clio', label: 'Cliodynamics', icon: '📈' },
                            { value: 'tab-ideology', label: 'Ideology', icon: '⚖' },
                            { value: 'tab-emergence', label: 'Orgs & Systems', icon: '🏛' },
                            { value: 'tab-geniuses', label: 'Geniuses & Schools', icon: '💡' },
                            { value: 'tab-factions', label: 'Society', icon: '👥' },
                            { value: 'tab-lineages', label: 'Lineages & Legends', icon: '📜' },
                        ]
                    },
                    {
                        label: 'Law & Knowledge',
                        children: [
                            { value: 'tab-laws', label: 'Laws', icon: '📜' },
                            { value: 'tab-courts', label: 'Courts & KG', icon: '🏛' },
                            { value: 'tab-networks', label: 'Networks', icon: '🕸' },
                            { value: 'tab-tech', label: 'Tech Tree', icon: '🔬' },
                        ]
                    },
                    {
                        label: 'Tools & Sandbox',
                        children: [
                            { value: 'tab-world', label: 'World & Narrator', icon: '💾' },
                            { value: 'tab-equations', label: 'Equations & Vars', icon: '∑' },
                            { value: 'tab-calc', label: 'Calculator', icon: '🧮' },
                            { value: 'tab-god', label: 'God Mode', icon: '⚡' },
                        ]
                    }
                ],
                onSelect: (tabId) => activateTab(tabId)
            });
        }

        // 4. Sliders & Numeric Entry Bidirectional Sync
        const sliderKeys = ['gh', 'ox', 'wa', 'mir', 'tax', 'welfare'];
        sliderKeys.forEach(k => {
            const range = document.getElementById(`slider-${k}`);
            const num = document.getElementById(`entry-${k}`);
            
            if (range && num) {
                range.addEventListener('input', () => {
                    num.value = range.value;
                    this.sendControlUpdate({ [k]: parseFloat(range.value) });
                });
                num.addEventListener('change', () => {
                    range.value = num.value;
                    this.sendControlUpdate({ [k]: parseFloat(num.value) });
                });
            }
        });

        // 5. Governance Mode Radios
        document.querySelectorAll('.gov-radio-label').forEach(lbl => {
            lbl.addEventListener('click', () => {
                document.querySelectorAll('.gov-radio-label').forEach(l => l.classList.remove('active'));
                lbl.classList.add('active');
                const mode = lbl.dataset.mode;
                this.sendControlUpdate({ governance_mode: mode });
            });
        });

        // 6. Logarithmic Speed Slider
        const speedRange = document.getElementById('speed-range');
        const speedLabel = document.getElementById('speed-label');
        if (speedRange) {
            speedRange.addEventListener('input', () => {
                // Logarithmic scale 0 to 100 -> 0.5 to 512 yr/sec
                const val = parseFloat(speedRange.value);
                const yps = 0.5 * Math.pow(2.0, val * 10.0 / 100.0);
                speedLabel.textContent = `${yps.toFixed(1)} yr/s`;
                this.sendControlUpdate({ speed: yps });
            });
        }

        // 7. Calculator & Recommendation Engine
        document.getElementById('btn-solve-eq').addEventListener('click', () => this.solveCalculator());
        document.getElementById('btn-apply-recs').addEventListener('click', () => this.applyRecommendations());

        // 8. God Mode Intervention Buttons (with offline viewport FX animation)
        document.querySelectorAll('.btn-god').forEach(btn => {
            btn.addEventListener('click', () => {
                const eventName = btn.dataset.event;
                if (this.macroUI) this.macroUI.triggerSandboxAnimation(eventName);
                fetch('/api/god_mode', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ event: eventName })
                }).then(() => this.pollTick());
            });
        });

        // 9. Chronological Event Feed Year-Range Filter Toggle
        this.newsFilterActive = false;
        const newsToggle = document.getElementById('toggle-news-year-filter');
        const newsRow = document.getElementById('news-year-filter-row');
        const newsStatus = document.getElementById('news-filter-status');
        const btnNewsApply = document.getElementById('btn-news-year-apply');
        const btnNewsDl = document.getElementById('btn-news-year-download');
        const syncNewsDownloadHref = () => {
            if (!btnNewsDl) return;
            const minEl = document.getElementById('news-year-min');
            const maxEl = document.getElementById('news-year-max');
            const p = new URLSearchParams();
            if (minEl && minEl.value !== '') p.set('min_year', minEl.value);
            if (maxEl && maxEl.value !== '') p.set('max_year', maxEl.value);
            p.set('format', 'txt');
            btnNewsDl.href = `/api/news?${p.toString()}`;
        };
        if (newsToggle && newsRow) {
            newsToggle.addEventListener('change', () => {
                this.newsFilterActive = newsToggle.checked;
                newsRow.style.display = this.newsFilterActive ? 'flex' : 'none';
                if (newsStatus) newsStatus.style.display = this.newsFilterActive ? 'block' : 'none';
                if (this.newsFilterActive) {
                    syncNewsDownloadHref();
                    this.fetchFilteredNews();
                } else if (this.currentState && this.currentState.geopolitics) {
                    this._renderNewsItems(this.currentState.geopolitics.news || []);
                }
            });
        }
        if (btnNewsApply) {
            btnNewsApply.addEventListener('click', () => {
                syncNewsDownloadHref();
                this.fetchFilteredNews();
            });
        }
        ['news-year-min', 'news-year-max'].forEach(id => {
            const el = document.getElementById(id);
            if (el) el.addEventListener('change', syncNewsDownloadHref);
        });
    }

    fetchFilteredNews() {
        const minEl = document.getElementById('news-year-min');
        const maxEl = document.getElementById('news-year-max');
        const newsStatus = document.getElementById('news-filter-status');
        const params = new URLSearchParams();
        if (minEl && minEl.value !== '') params.set('min_year', minEl.value);
        if (maxEl && maxEl.value !== '') params.set('max_year', maxEl.value);
        fetch(`/api/news?${params.toString()}`)
            .then(r => r.json())
            .then(data => {
                const items = data.news || [];
                this._renderNewsItems(items);
                if (newsStatus) {
                    newsStatus.textContent = `Showing ${items.length} of ${data.total_logged || items.length} logged events (Years ${minEl?.value || 0}–${maxEl?.value || '∞'}).`;
                }
            })
            .catch(() => {});
    }

    sendControlUpdate(payload) {
        fetch('/api/controls', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
    }

    fetchFullState() {
        fetch(`/api/state?t=${Date.now()}`, { cache: 'no-store' })
            .then(r => {
                if (!r.ok) throw new Error(`HTTP ${r.status} from /api/state`);
                return r.json();
            })
            .then(data => {
                this.currentState = data;
                if (this.rendererMap) this.rendererMap.cachedTerrainSig = '';
                if (this.renderer3D && this.renderer3D.lod) this.renderer3D.lod.stateSignature = '';
                if (this.refinements) this.refinements._panelSigs = {};
                if (this.macroUI) this.macroUI._eqSig = '';
                this.updateUI(data);
                this.updateTechTree(data.technology);
                this.updateFactionsList(data.states);
            })
            .catch(err => console.error("Initial state load failed:", err));
    }

    pollTick() {
        if (this.isTimeSkipping) return;
        // Throttle polling when paused to reduce idle CPU/network overhead (M10)
        this._pollCount = (this._pollCount || 0) + 1;
        if (this.currentState && !this.currentState.running && (this._pollCount % 5 !== 0)) return;
        fetch('/api/tick')
            .then(r => r.json())
            .then(data => {
                if (this.currentState) {
                    const prevWN = (this.currentState.cliodynamics && this.currentState.cliodynamics.history_w_n) || [];
                    const prevEP = (this.currentState.cliodynamics && this.currentState.cliodynamics.history_e_psi) || [];
                    Object.assign(this.currentState, data);
                    // Preserve longer full-state phase-space history when tick returns truncated 60-pt slice (M4)
                    if (this.currentState.cliodynamics) {
                        if (prevWN.length > (this.currentState.cliodynamics.history_w_n || []).length) {
                            this.currentState.cliodynamics.history_w_n = prevWN;
                        }
                        if (prevEP.length > (this.currentState.cliodynamics.history_e_psi || []).length) {
                            this.currentState.cliodynamics.history_e_psi = prevEP;
                        }
                    }
                    this.updateUI(this.currentState);
                }
            })
            .catch(() => {});
    }

    updateUI(state) {
        // Telemetry strip (adapts dynamically to whichever planet/body is currently viewed!)
        document.getElementById('tele-year').textContent = `Year ${Math.floor(state.year)}`;
        const activeBodyId = (this.renderer3D && this.renderer3D.activeBodyId) || 'homeworld';
        const eraEl = document.getElementById('tele-era');
        const habEl = document.getElementById('tele-hab');
        const psiEl = document.getElementById('tele-psi');

        if (activeBodyId === 'homeworld') {
            if (eraEl && state.era) {
                eraEl.textContent = state.era.era_label;
            }
            const hab = state.planetary.habitability_pct;
            habEl.textContent = `${hab}%`;
            habEl.className = 'tele-val ' + (hab > 65 ? 'good' : (hab > 30 ? 'warn' : 'crit'));

            document.getElementById('tele-temp').textContent = `${state.planetary.temperature_k} K (${state.planetary.temperature_c} °C)`;
            document.getElementById('tele-pres').textContent = `${state.planetary.pressure_atm} atm`;
            document.getElementById('tele-o2').textContent = `${state.planetary.oxygen_pct} %`;

            const popRaw = state.cliodynamics.population_exact ?? state.cliodynamics.population;
            document.getElementById('tele-pop').textContent = this._formatPopValue(popRaw, true);

            const psi = state.cliodynamics.instability;
            psiEl.textContent = psi.toFixed(2);
            psiEl.className = 'tele-val ' + (psi > 0.65 ? 'crit' : (psi > 0.40 ? 'warn' : 'good'));
        } else {
            const bodies = (state.solar_system && state.solar_system.bodies) || [];
            const cols = (state.solar_system && state.solar_system.colonies) || [];
            const b = bodies.find(x => x.body_id === activeBodyId);
            const col = cols.find(x => x.body_id === activeBodyId);
            const st = (b && b.surface_telemetry) || {
                temperature_k: 200, temperature_c: -73.1, pressure_atm: 0.0, oxygen_pct: 0.0, habitability_pct: 3.0
            };

            if (eraEl) {
                eraEl.textContent = col
                    ? `${b ? b.name.split(' ')[0] : activeBodyId}: ${col.autonomy_stage.replace(/_/g, ' ')}`
                    : `${b ? b.name.split(' ')[0] : activeBodyId}: Uncolonized`;
            }
            const hab = st.habitability_pct;
            habEl.textContent = `${hab}%`;
            habEl.className = 'tele-val ' + (hab > 55 ? 'good' : (hab > 20 ? 'warn' : 'crit'));

            document.getElementById('tele-temp').textContent = `${st.temperature_k} K (${st.temperature_c} °C)`;
            document.getElementById('tele-pres').textContent = `${st.pressure_atm} atm`;
            document.getElementById('tele-o2').textContent = `${st.oxygen_pct} %`;

            const popRaw = col ? (col.population || 0) : 0;
            document.getElementById('tele-pop').textContent = popRaw > 0 ? this._formatPopValue(popRaw, false) : '0';

            const psi = col ? (col.local_instability || 0.05) : 0.0;
            psiEl.textContent = psi.toFixed(2);
            psiEl.className = 'tele-val ' + (psi > 0.65 ? 'crit' : (psi > 0.40 ? 'warn' : 'good'));
        }

        // Play button & Autopilot sync
        const playBtn = document.getElementById('btn-play');
        playBtn.innerHTML = state.running ? '❚❚ Pause' : '▶ Start';
        playBtn.classList.toggle('active', state.running);
        this._syncAutopilotUI(Boolean(state.autopilot), state.autopilot_note);

        // Live-sync sliders when Autopilot Administrator is active
        if (state.autopilot && state.sliders) {
            ['gh', 'ox', 'wa', 'mir', 'tax', 'welfare'].forEach(k => {
                const range = document.getElementById(`slider-${k}`);
                const num = document.getElementById(`entry-${k}`);
                if (range && document.activeElement !== range) range.value = state.sliders[k];
                if (num && document.activeElement !== num) num.value = state.sliders[k];
            });
        }

        // Update Milestones checklist
        this.updateMilestones(state.geopolitics ? state.geopolitics.unlocked_milestones : []);

        // Update News Ticker
        if (state.geopolitics && state.geopolitics.news) {
            this.updateNewsFeed(state.geopolitics.news);
        }

        // Update Shadow Civilization Sliders
        if (state.civ_desired) {
            document.getElementById('shadow-gh').textContent = state.civ_desired.gh;
            document.getElementById('shadow-ox').textContent = state.civ_desired.ox;
            document.getElementById('shadow-wa').textContent = state.civ_desired.wa;
            document.getElementById('shadow-mir').textContent = state.civ_desired.mir;
            document.getElementById('civ-awareness-val').textContent = `${(state.civ_desired.avg_awareness * 100).toFixed(1)}%`;
            document.getElementById('civ-stance-val').textContent = state.civ_desired.avg_stance;
        }

        // Update Refinement Panels (Parliament, Laws, Courts, KG, Networks, Tech, Factions)
        this.updateTechTree(state.technology);
        this.updateFactionsList(state.states);
        if (this.refinements) {
            this.refinements.updateAll(state);
        }
        if (this.batch3) {
            this.batch3.update(state);
        }
        if (this.macroUI) {
            this.macroUI.update(state);
        }
        if (state.autopilot_domains) {
            document.querySelectorAll('.ap-domain-cb').forEach(cb => {
                const d = cb.dataset.domain;
                if (d in state.autopilot_domains && document.activeElement !== cb) {
                    cb.checked = Boolean(state.autopilot_domains[d]);
                }
            });
        }

        // Update Planetary Resource Restraint & Asteroid Mining Telemetry Box
        const resBox = document.getElementById('resource-budget-readout');
        if (resBox && state.resources) {
            const r = state.resources;
            const fmtCap = (v) => {
                if (v >= 1e12) return `${(v / 1e12).toFixed(2)}T`;
                if (v >= 1e9) return `${(v / 1e9).toFixed(2)}B`;
                if (v >= 1e6) return `${(v / 1e6).toFixed(2)}M`;
                return `${(v / 1e3).toFixed(0)}K`;
            };
            resBox.innerHTML = `
                <div>Crustal Ore Reserve: <b style="color:${r.mineral_stock_pct < 35 ? '#f43f5e' : '#34d399'}">${r.mineral_stock_pct}%</b> (${Math.round(r.mineral_stock_tons).toLocaleString()} t)</div>
                <div>Space / Asteroid Imports: <b style="color:#fbbf24">${Math.round(r.offworld_metals_import_tons_yr).toLocaleString()} t/yr</b> metals | <b style="color:#38bdf8">${Math.round(r.offworld_volatiles_import_tons_yr).toLocaleString()} t/yr</b> ice</div>
                <div>Ceilings — Energy: <b>${fmtCap(r.energy_ceiling)}</b> | Food/H₂O: <b>${fmtCap(r.water_food_ceiling)}</b> | Bottleneck: <b style="color:#fde68a">${String(r.limiting_factor).replace(/_/g, ' ')}</b></div>
            `;
        }

        // Sync available celestial bodies in 3D surface body switcher
        const bodySel = document.getElementById('surface-body-select');
        if (bodySel && state.solar_system && state.solar_system.bodies) {
            const colonizable = state.solar_system.bodies.filter(b => b.colonizable);
            if (bodySel.options.length !== colonizable.length) {
                const cur = bodySel.value;
                bodySel.innerHTML = '';
                colonizable.forEach(b => {
                    const opt = document.createElement('option');
                    opt.value = b.body_id;
                    opt.textContent = b.body_id === 'homeworld' ? 'Body: Qamar' : `Body: ${b.name.split(' ')[0]}`;
                    bodySel.appendChild(opt);
                });
                if (cur) bodySel.value = cur;
            }
        }
    }

    _formatPopValue(v, founderLabel = false) {
        const n = Number(v || 0);
        if (n < 1000) return founderLabel ? `${Math.round(n)} Founders` : `${Math.round(n)}`;
        if (n < 1e6) return `${(n / 1e3).toFixed(2)} K`;
        if (n < 1e9) return `${(n / 1e6).toFixed(2)} M`;
        if (n < 1e12) return `${(n / 1e9).toFixed(2)} B`;
        return `${(n / 1e12).toFixed(2)} T`;
    }

    _syncAutopilotUI(active, note) {
        const btnHdr = document.getElementById('btn-autopilot');
        const btnTab = document.getElementById('btn-autopilot-tab');
        const lbl = document.getElementById('autopilot-status-lbl');
        if (btnHdr) {
            btnHdr.classList.toggle('active', active);
            btnHdr.textContent = active ? '🤖 Autopilot: ON' : '🤖 Autopilot: OFF';
            btnHdr.style.borderColor = active ? '#34d399' : '#38bdf8';
            btnHdr.style.color = active ? '#a7f3d0' : '#bae6fd';
        }
        if (btnTab) {
            btnTab.classList.toggle('active', active);
            btnTab.textContent = active ? 'ON' : 'OFF';
        }
        if (lbl) {
            lbl.textContent = active ? (note || 'Administrator controlling Qamar') : 'Manual control active';
            lbl.style.color = active ? '#34d399' : '#8fa2bd';
        }
    }

    updateMilestones(unlocked) {
        const milestones = [
            'k0_agrarian', 'k0_industrial', 'satellites', 'space_elevator',
            'kardashev_1', 'k1_cislunar', 'ecumenopolis', 'k1_interplanetary',
            'dyson_swarm', 'k2_matrioshka', 'k2_trans_stellar',
        ];
        const list = Array.isArray(unlocked) ? unlocked : [];
        milestones.forEach(m => {
            const el = document.getElementById(`ms-${m}`);
            if (el) {
                const isUnlocked = list.includes(m);
                el.style.color = isUnlocked ? '#34d399' : '#576982';
                const icon = el.querySelector('.ms-icon');
                if (icon) icon.textContent = isUnlocked ? '●' : '○';
            }
        });
        // Update Carl Sagan Kardashev Float gauge live from single source of truth (state.technology)
        const tech = this.currentState && this.currentState.technology;
        if (tech) {
            const k = Number(tech.kardashev_float ?? 0.10);
            const kCls = tech.kardashev_class || 'Kardashev-0';
            const kSub = tech.kardashev_submilestone || '';
            const pEff = Number(tech.p_eff_watts ?? 1e7);
            const kValEl = document.getElementById('kardashev-float-val');
            const kBadge = document.getElementById('kardashev-class-badge');
            const kWatts = document.getElementById('kardashev-watts-val');
            const kFill = document.getElementById('kardashev-bar-fill');
            const kSubEl = document.getElementById('kardashev-submilestone-lbl');
            if (kValEl) kValEl.textContent = `K ${k.toFixed(3)}`;
            if (kBadge) kBadge.textContent = kCls;
            if (kWatts) kWatts.textContent = `P_eff: ${pEff.toExponential(2)} W`;
            if (kFill) kFill.style.width = `${Math.max(1, Math.min(100, (k / 2.60) * 100)).toFixed(1)}%`;
            if (kSubEl) kSubEl.textContent = kSub;
        }
    }

    updateNewsFeed(news) {
        if (this.newsFilterActive) return;
        this._renderNewsItems(news);
    }

    _renderNewsItems(news) {
        const feed = document.getElementById('news-feed-box');
        if (!feed) return;
        feed.innerHTML = '';
        if (!news || news.length === 0) {
            feed.innerHTML = '<div style="font-size:10px;color:#576982;padding:6px;">No logged events in this Simulation Year range.</div>';
            return;
        }
        news.forEach(item => {
            const div = document.createElement('div');
            const clickable = Boolean(item.event_id);
            div.className = `news-item ${item.severity}${clickable ? ' clickable' : ''}`;
            const traceTag = clickable ? '<span class="trace-tag">Trace RDF ↗</span>' : '';
            div.innerHTML = `<span class="news-time">[Y${item.year}]</span> ${traceTag}${item.msg}`;
            if (clickable && this.refinements) {
                div.title = "Click to trace RDFLib causal provenance";
                div.addEventListener('click', () => this.refinements.traceEventLineage(item.event_id));
            }
            feed.appendChild(div);
        });
    }

    updateTechTree(tech) {
        // Legacy manual `nameToId` retired in Batch 15C.
        // Single source of truth is `state.tech_dag` rendered by `RefinementsUI.updateCombinatorialTechSection`.
        if (this.refinements && this.currentState && this.currentState.tech_dag) {
            this.refinements.updateCombinatorialTechSection(this.currentState);
        }
    }

    showCitySelected(city) {
        // Switch to Society tab to show morphology card when city is clicked
        if (this.branchedMenu) this.branchedMenu.select('tab-factions');
        else {
            document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
            const pane = document.getElementById('tab-factions');
            if (pane) pane.classList.add('active');
        }
    }

    updateCityMorphInspector(morph) {
        const card = document.getElementById('city-morph-card');
        if (!card || !morph) return;
        card.style.display = 'block';
        document.getElementById('city-morph-title').textContent = `${morph.city.name} (Elev: ${morph.city.elevation})`;
        const m = morph.metrics;
        const z = m.zone_counts;
        document.getElementById('city-morph-metrics').innerHTML = `
            Street Graph (momepy): <b>${m.momepy_nodes}</b> nodes, <b>${m.momepy_edges}</b> edges<br>
            Land-Use (urbansim MNL): Res <b>${z.Residential}</b> | Ind <b>${z.Industrial}</b> | Tech <b>${z.HighTech}</b> | Ag <b>${z.Agriculture}</b><br>
            Flooded Parcels: <b style="color:${m.flooded_parcels > 0 ? '#ef4444' : '#34d399'}">${m.flooded_parcels}</b> &nbsp;|&nbsp; Avg Land Rent: <b>${m.avg_land_rent}</b>
        `;
    }

    updateFactionsList(states) {
        const list = document.getElementById('factions-list');
        if (!list || !states) return;
        list.innerHTML = '';
        states.forEach(s => {
            const pTxt = `${this._formatPopValue(s.population)} Citizens`;
            const card = document.createElement('div');
            card.style.background = '#0a0e17';
            card.style.border = '1px solid #1e293b';
            card.style.borderLeft = `4px solid ${s.color}`;
            card.style.borderRadius = '6px';
            card.style.padding = '8px 10px';
            card.style.marginBottom = '6px';
            card.innerHTML = `
                <div style="display:flex;justify-content:space-between;font-weight:700;color:#fff">
                    <span>${s.name}</span>
                    <span style="font-size:10px;color:#8fa2bd">${pTxt}</span>
                </div>
                <div style="display:flex;justify-content:space-between;font-size:10px;color:#576982;margin-top:4px">
                    <span>${s.ideology}</span>
                    <span style="color:${s.instability > 0.6 ? '#f43f5e' : '#34d399'}">PSI: ${s.instability}</span>
                </div>
            `;
            list.appendChild(card);
        });
    }

    showAgentInspector(agent) {
        const pane = document.getElementById('agent-inspector-card');
        if (!pane) return;
        pane.style.display = 'block';
        document.getElementById('agent-insp-name').textContent = `${agent.name} (${agent.profession})`;
        document.getElementById('agent-insp-action').textContent = `Action: ${agent.action.toUpperCase()}`;
        document.getElementById('agent-insp-energy').style.width = `${agent.energy * 100}%`;
        document.getElementById('agent-insp-health').style.width = `${agent.health * 100}%`;
        document.getElementById('agent-insp-happy').style.width = `${agent.happiness * 100}%`;
        document.getElementById('agent-insp-thought').textContent = `"${agent.thought}"`;
    }

    solveCalculator() {
        const target_t = parseFloat(document.getElementById('calc-target-t').value);
        const target_p = parseFloat(document.getElementById('calc-target-p').value);
        const target_bio = parseFloat(document.getElementById('calc-target-bio').value);

        fetch('/api/calculator', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ target_t, target_p, target_biomass: target_bio })
        })
        .then(r => r.json())
        .then(data => {
            const eq = data.equilibrium;
            const rec = data.recommendations;
            
            document.getElementById('calc-eq-out').innerHTML = `
                CO2 Required: <b>${eq.co2}</b> atm &nbsp;|&nbsp;
                Mirror Required: <b>${eq.mirror > 0 ? '+' : ''}${eq.mirror}</b><br>
                Predicted T: <b>${eq.achieved_t} K</b> &nbsp;|&nbsp;
                Habitability: <b>${eq.achieved_hab}%</b>
            `;

            // Populate Recommendation Table
            const tbody = document.getElementById('rec-table-body');
            tbody.innerHTML = '';
            for (const [key, goal] of Object.entries(rec.goals)) {
                const delta = rec.deltas[key];
                const deltaClass = delta > 0.001 ? 'delta-pos' : (delta < -0.001 ? 'delta-neg' : 'delta-zero');
                const sign = delta > 0 ? '+' : '';
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${key.toUpperCase()}</td>
                    <td>${this.currentState.sliders[key]}</td>
                    <td style="color:#38bdf8;font-weight:700">${goal}</td>
                    <td class="${deltaClass}">${sign}${delta}</td>
                `;
                tbody.appendChild(row);
            }
            document.getElementById('rec-rationale').textContent = rec.rationale;
            this.lastRecommendations = rec.goals;
        });
    }

    applyRecommendations() {
        if (!this.lastRecommendations) return;
        this.sendControlUpdate(this.lastRecommendations);
        // Sync sliders in DOM
        for (const [k, v] of Object.entries(this.lastRecommendations)) {
            const range = document.getElementById(`slider-${k}`);
            const num = document.getElementById(`entry-${k}`);
            if (range) range.value = v;
            if (num) num.value = v;
        }
        alert("Autopilot policy recommendations applied to simulation!");
    }

    render() {
        if (!this.currentState) return;
        if (this.activeView === '3d') {
            this.renderer3D.render(this.currentState);
        } else if (this.activeView === 'orrery' && this.batch3) {
            this.batch3.renderOrrery(this.currentState);
        } else {
            this.rendererMap.render(this.currentState);
        }
        this.charts.render(this.currentState);
    }
}

// Instantiate on window load
window.addEventListener('DOMContentLoaded', () => {
    window.app = new DashboardController();
});
