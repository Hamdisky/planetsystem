/**
 * planet_sim/static/js/networks_ui.js
 * Renders the refinement UI panels:
 *  - Parliament & Rules-as-Code Statutory Engine (institutional-representation-abm, python-constraint, openfisca-core, Z3/SMT)
 *  - Supreme Court, Judicial Citation DAG (networkx) & RDFLib Causal Provenance Tracer
 *  - Spatial Econometrics (libpysal Moran's I, spillover) & Complex Trade/Alliance Networks (networkx)
 */

class RefinementsUI {
    constructor() {
        this.selectedStateId = 0;
        this.selectedIdeoStateId = 0;
        this.citationCanvas = document.getElementById('citation-dag-canvas');
        this.networkCanvas = document.getElementById('network-graph-canvas');
        this.orreryCanvas = document.getElementById('solar-orrery-canvas');
        this.lastTurtleRefresh = 0;

        // Phase A: Preserve open treatise <details> & avoid poll-driven DOM thrashing
        this._openTreatises = new Set();
        this._panelSigs = {};
        this._selectionRefreshPending = false;

        // Phase B: Fullscreen Paradigm-Shifting Treatise Tree state
        this._ptree = {
            open: false,
            data: null,
            camX: 0,
            camY: 0,
            zoom: 1,
            dragging: false,
            dragStartX: 0,
            dragStartY: 0,
            camStartX: 0,
            camStartY: 0,
            selectedId: null,
            layoutNodes: [],
            domainFilter: 'all',
            showInfluence: true,
            showSynthesis: true,
            showRupture: true,
        };

        // Batch 15C: Fullscreen True Branching Technology Tree state (SSOT: state.tech_dag)
        this._ttree = {
            open: false,
            data: null,
            camX: 0,
            camY: 0,
            zoom: 1,
            dragging: false,
            dragMoved: false,
            dragStartX: 0,
            dragStartY: 0,
            camStartX: 0,
            camStartY: 0,
            selectedId: null,
            layoutNodes: [],
            branchFilter: 'all',
            showLimbs: true,
            showBridges: true,
            showForks: true,
            showHeat: false,
        };

        // Batch 16/18: Sub-tab toggle, filter & trade route inspector state
        this._emSubTab = 'orgs';
        this._geniusFilter = 'all';
        this._expandedEssays = {};
        this._tradeRoutes = [];
        this._routeScope = 'all';
        this._routeChannel = 'all';
        this._selectedRouteId = null;

        this._bindEvents();
        this._bindEmergenceSubTabs();
        this._bindTradeRouteInspector();
        this._bindParadigmTreeEvents();
        this._bindTechTreeEvents();
    }

    _bindTradeRouteInspector() {
        const btn = document.getElementById('btn-refresh-routes');
        const scSel = document.getElementById('route-scope-filter');
        const chSel = document.getElementById('route-channel-filter');
        if (btn) btn.addEventListener('click', () => this.fetchTradeRoutes());
        if (scSel) scSel.addEventListener('change', (e) => { this._routeScope = e.target.value || 'all'; this._renderTradeRoutesList(); });
        if (chSel) chSel.addEventListener('change', (e) => { this._routeChannel = e.target.value || 'all'; this._renderTradeRoutesList(); if (this._selectedRouteId) this._renderTradeRouteCard(this._selectedRouteId); });
    }

    fetchTradeRoutes() {
        fetch('/api/trade_routes')
            .then(r => r.json())
            .then(res => {
                this._tradeRoutes = (res && Array.isArray(res.routes)) ? res.routes : [];
                this._renderTradeRoutesList();
                if (this._selectedRouteId) this._renderTradeRouteCard(this._selectedRouteId);
            })
            .catch(() => {});
    }

    _renderTradeRoutesList() {
        const box = document.getElementById('trade-routes-list');
        if (!box) return;
        const routes = (this._tradeRoutes || []).filter(r => this._routeScope === 'all' || r.scope === this._routeScope);
        if (!routes.length) {
            box.innerHTML = '<div style="font-size:9.5px;color:#64748b;">No routes match this filter. Click Refresh to load live routes.</div>';
            return;
        }
        const ch = this._routeChannel || 'all';
        const metricTxt = (r) => {
            if (ch === 'goods') return `${r.goods_mcr_yr} M Cr/yr`;
            if (ch === 'energy') return `${r.energy_mw} MW`;
            if (ch === 'volatiles') return `${r.volatiles_tons_yr} t vol · ${r.metals_tons_yr} t met`;
            if (ch === 'people') return `${r.people_migrants_yr} migrants/yr`;
            if (ch === 'data') return `${r.data_bandwidth_gbps} Gbps`;
            if (ch === 'biophysical') return `Ex ${r.hornborg_net_exergy} · L ${r.hornborg_net_labor}`;
            return `${r.goods_mcr_yr} M Cr · ${r.energy_mw} MW`;
        };
        box.innerHTML = '';
        routes.forEach(r => {
            const row = document.createElement('div');
            const isSel = r.route_id === this._selectedRouteId;
            const col = r.scope === 'interplanetary' ? '#c084fc' : '#fbbf24';
            row.style.cssText = `cursor:pointer;background:${isSel ? '#0f1d35' : '#090e17'};border:1px solid ${isSel ? '#38bdf8' : '#1e293b'};border-left:3px solid ${col};border-radius:4px;padding:4px 7px;font-size:9px;`;
            row.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
                <b style="color:#f8fafc;">${r.direction_label}</b>
                <span style="color:${col};font-size:8px;text-transform:uppercase;">${r.scope}</span>
            </div>
            <div style="display:flex;justify-content:space-between;color:#94a3b8;font-size:8.2px;margin-top:1px;">
                <span>${r.primary_cargo}</span>
                <span style="color:#34d399;font-family:Consolas,monospace;">${metricTxt(r)}</span>
            </div>`;
            row.addEventListener('click', () => {
                this._selectedRouteId = r.route_id;
                this._renderTradeRoutesList();
                this._renderTradeRouteCard(r.route_id);
            });
            box.appendChild(row);
        });
    }

    _renderTradeRouteCard(routeId) {
        const card = document.getElementById('trade-route-card');
        if (!card) return;
        const r = (this._tradeRoutes || []).find(x => x.route_id === routeId);
        if (!r) { card.style.display = 'none'; return; }
        card.style.display = 'block';
        card.innerHTML = `
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
                <b style="color:#7dd3fc;font-size:10px;">${r.direction_label}</b>
                <button id="btn-close-route-card" type="button" style="background:none;border:none;color:#94a3b8;cursor:pointer;font-size:11px;">✕</button>
            </div>
            <div style="font-size:8.5px;color:#cbd5e1;margin-bottom:4px;">Scope: <b>${r.scope}</b> · Primary Cargo: <b>${r.primary_cargo}</b></div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:3px;font-family:Consolas,monospace;font-size:8.4px;">
                <div>Goods: <b style="color:#fbbf24">${r.goods_mcr_yr} M Cr/yr</b></div>
                <div>Energy: <b style="color:#38bdf8">${r.energy_mw} MW</b></div>
                <div>Volatiles: <b style="color:#34d399">${r.volatiles_tons_yr} t/yr</b></div>
                <div>Metals/Ore: <b style="color:#e2e8f0">${r.metals_tons_yr} t/yr</b></div>
                <div>People: <b style="color:#f0abfc">${r.people_migrants_yr} /yr</b></div>
                <div>Data/Tech: <b style="color:#7dd3fc">${r.data_bandwidth_gbps} Gbps</b></div>
                <div>Light-Lag τ: <b>${r.light_lag_min} min</b></div>
                <div>Delta-v: <b>${r.delta_v_kms} km/s</b></div>
                <div>Markup μ: <b>${r.tariff_markup_mu}×</b></div>
                <div>Diffusion: <b>${r.tech_diffusion_rate}</b></div>
            </div>
            <div style="margin-top:5px;padding-top:4px;border-top:1px solid #1e293b;font-size:8.1px;color:#fda4af;">
                Hornborg Net Transfer — Exergy: <b>${r.hornborg_net_exergy}</b> · Land: <b>${r.hornborg_net_land} ha</b> · Labor: <b>${r.hornborg_net_labor} yrs</b>
            </div>
        `;
        const xBtn = document.getElementById('btn-close-route-card');
        if (xBtn) xBtn.addEventListener('click', () => { card.style.display = 'none'; this._selectedRouteId = null; this._renderTradeRoutesList(); });
    }

    _bindEmergenceSubTabs() {
        const fSel = document.getElementById('genius-filter-select');
        if (fSel) {
            fSel.addEventListener('change', (e) => {
                this._geniusFilter = e.target.value || 'all';
                this._panelSigs.geniuses = '';
                if (window.app && window.app.currentState) this.updateEmergenceTab(window.app.currentState);
            });
        }
    }

    _hasSelectionInside(el) {
        if (!el || !window.getSelection) return false;
        const sel = window.getSelection();
        if (!sel || sel.isCollapsed || !sel.rangeCount) return false;
        const anchor = sel.anchorNode;
        const focus = sel.focusNode;
        return Boolean((anchor && el.contains(anchor)) || (focus && el.contains(focus)));
    }

    _shouldSkipRender(key, el, sig) {
        if (!el) return true;
        if (this._hasSelectionInside(el)) {
            this._selectionRefreshPending = true;
            return true;
        }
        if (this._panelSigs[key] === sig) return true;
        this._panelSigs[key] = sig;
        return false;
    }

    _bindEvents() {
        const stateSel = document.getElementById('inst-state-select');
        const courtSel = document.getElementById('court-state-select');
        const onPolityChange = (e) => {
            this.selectedStateId = parseInt(e.target.value, 10) || 0;
            if (stateSel) stateSel.value = String(this.selectedStateId);
            if (courtSel) courtSel.value = String(this.selectedStateId);
            if (window.app && window.app.currentState) {
                this.updateParliamentTab(window.app.currentState);
                this.updateCourtsTab(window.app.currentState);
            }
        };
        if (stateSel) stateSel.addEventListener('change', onPolityChange);
        if (courtSel) courtSel.addEventListener('change', onPolityChange);

        const ideoSel = document.getElementById('ideo-state-select');
        if (ideoSel) {
            ideoSel.addEventListener('change', (e) => {
                this.selectedIdeoStateId = parseInt(e.target.value, 10) || 0;
                if (window.app && window.app.currentState) {
                    this.updateIdeologyTab(window.app.currentState);
                }
            });
        }

        const btnSwitchRun = document.getElementById('btn-switch-prior-run');
        if (btnSwitchRun) {
            btnSwitchRun.addEventListener('click', () => {
                const sel = document.getElementById('prior-run-select');
                const spSel = document.getElementById('prior-space-run-select');
                if (!sel) return;
                fetch('/api/reset', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        seed: Date.now(),
                        prior_run_tag: sel.value,
                        space_prior_run_tag: spSel ? spSel.value : undefined,
                    })
                }).then(() => {
                    if (window.app) window.app.fetchFullState();
                });
            });
        }

        const btnQuerySpace = document.getElementById('btn-query-space-corpus');
        if (btnQuerySpace) {
            btnQuerySpace.addEventListener('click', () => {
                fetch('/api/prior/query', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ channel: 'space_economy', tradition: 'science_cosmos_paradigms', top_k: 4 })
                })
                .then(r => r.json())
                .then(data => {
                    const box = document.getElementById('ideo-corpus-results');
                    if (!box) return;
                    const items = data.results || [];
                    if (!items.length) {
                        box.innerHTML = '<span style="color:#576982">No matching space-economy concepts found.</span>';
                        return;
                    }
                    box.innerHTML = `<div style="font-size:9px;color:#fbbf24;margin-bottom:4px;">Channel: Space Economy (${data.active_run_tag || ''})</div>` +
                        items.map(c => `
                            <div style="background:#090e17;border:1px solid #1e293b;border-left:2px solid #fbbf24;padding:4px 6px;border-radius:4px;margin-bottom:4px;">
                                <div style="font-size:9px;color:#fde68a;"><b>${c.source_file}</b> (sim ${c.similarity})</div>
                                <div style="font-size:9px;color:#cbd5e1;margin-top:2px;">${c.excerpt}</div>
                            </div>
                        `).join('');
                }).catch(() => {});
            });
        }

        const btnTurtle = document.getElementById('btn-refresh-turtle');
        if (btnTurtle) {
            btnTurtle.addEventListener('click', () => this.refreshTurtlePreview());
        }
    }

    updateAll(state) {
        if (!state) return;
        this._syncStateSelector(state.states);
        this.updateIdeologyTab(state);
        this.updateEmergenceTab(state);
        this.updateParliamentTab(state);
        this.updateCourtsTab(state);
        this.updateNetworksTab(state);
        this.updateSolarSystemTab(state);
        this.updateCombinatorialTechSection(state);
    }

    _syncStateSelector(states) {
        if (!states) return;
        const targets = [
            { id: 'inst-state-select', val: this.selectedStateId },
            { id: 'court-state-select', val: this.selectedStateId },
            { id: 'ideo-state-select', val: this.selectedIdeoStateId },
        ];
        targets.forEach(({ id, val }) => {
            const sel = document.getElementById(id);
            if (!sel) return;
            const needsRebuild = (
                sel.options.length !== states.length ||
                (states.length > 0 && sel.options[0].textContent !== states[0].name)
            );
            if (needsRebuild) {
                sel.innerHTML = '';
                states.forEach(s => {
                    const opt = document.createElement('option');
                    opt.value = s.id;
                    opt.textContent = s.name;
                    sel.appendChild(opt);
                });
            }
            sel.value = String(val);
        });
    }

    updateParliamentTab(state) {
        if (!state.institutions) return;
        const inst = state.institutions[String(this.selectedStateId)] || state.institutions[this.selectedStateId];
        if (!inst) return;

        // Regime & Rule of Law
        const regimeEl = document.getElementById('inst-regime-badge');
        if (regimeEl) {
            regimeEl.textContent = inst.regime_type.replace('_', ' ').toUpperCase();
        }
        const rolEl = document.getElementById('inst-rol-val');
        if (rolEl) {
            rolEl.textContent = inst.rule_of_law.toFixed(2);
        }

        // Batch 14: Executive Leader ("Face per Government"), Lineage, Orthogonal Axes, (E, L, J) & Selectorate
        const ldCard = document.getElementById('inst-leader-card');
        if (ldCard && inst.executive_leader) {
            const ld = inst.executive_leader;
            const sel = inst.selectorate || {};
            const elj = inst.elj_balance || { E: 0.34, L: 0.44, J: 0.22 };
            const portrait = (window.SimShared && window.SimShared.renderLeaderPortrait)
                ? window.SimShared.renderLeaderPortrait(ld)
                : '';
            const eljBar = (window.SimShared && window.SimShared.renderELJBar)
                ? window.SimShared.renderELJBar(elj)
                : '';
            const cohBadge = ld.cohabitation ? ' · <span style="color:#f43f5e;font-weight:700;">COHABITATION</span>' : '';
            const monBadge = inst.ceremonial_monarch ? ' · Monarch' : '';
            const lockBadge = sel.democratic_lock_in ? '<span class="badge-pill badge-green" style="font-size:8px;padding:1px 5px;">Lock-In</span>' : '';
            ldCard.innerHTML =
                `<div style="background:#090e17;border:1px solid #1e293b;border-radius:6px;padding:7px 8px;">` +
                `<div style="display:flex;gap:8px;align-items:center;margin-bottom:6px;">${portrait}` +
                `<div style="min-width:0;flex:1;font-size:9.2px;line-height:1.4;color:#cbd5e1;">` +
                `<div style="font-size:10.5px;font-weight:700;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${ld.name} <span style="color:#94a3b8;font-weight:400;">(${ld.title})</span></div>` +
                `<div>Lineage: <b style="color:#fbbf24">${ld.lineage_name}</b> (${ld.lineage_id})</div>` +
                `<div>Faction: <b style="color:#38bdf8">${ld.faction_name}</b>${cohBadge}</div>` +
                `<div style="font-family:Consolas,monospace;font-size:8.6px;">Age ${ld.age} · Appr <b>${Math.round((ld.approval || 0) * 100)}%</b> · Haz <b>${Math.round((ld.survival_hazard || 0) * 100)}%</b></div>` +
                `</div></div>` +
                `<div style="font-size:8.5px;color:#94a3b8;margin-bottom:5px;font-family:Consolas,monospace;">` +
                `Vertical: <b style="color:#e6edf8">${String(inst.vertical_structure || 'unitary').replace(/_/g, ' ')}</b> · ` +
                `Parties: <b style="color:#e6edf8">${String(inst.party_system || 'multiparty').replace(/_/g, ' ')}</b> · ` +
                `Tech: <b style="color:#c084fc">${Number(inst.technocracy_index || 0.3).toFixed(2)}</b>${monBadge}` +
                `</div>` +
                eljBar +
                `<div style="display:flex;justify-content:space-between;align-items:center;font-size:8.5px;color:#94a3b8;margin-top:5px;font-family:Consolas,monospace;">` +
                `<span>sel_W <b style="color:#34d399">${sel.sel_W ?? 0.5}</b> (eff <b style="color:#38bdf8">${sel.sel_W_eff ?? sel.sel_W ?? 0.5}</b>) / sel_S <b>${sel.sel_S ?? 0.8}</b></span>${lockBadge}` +
                `</div>` +
                `<div style="font-size:8.4px;color:#94a3b8;margin-top:2px;font-family:Consolas,monospace;">` +
                `Public (x) <b style="color:#38bdf8">${Math.round((sel.public_goods_share_x || 0.65) * 100)}%</b> · Private (g) <b style="color:#fbbf24">${Math.round((sel.private_goods_share_g || 0.35) * 100)}%</b> · H_crisis <b>${Number(inst.crisis_hysteresis || 0).toFixed(2)}</b> · Drag <b>${Number(inst.exec_const_drag || 0).toFixed(2)}</b>` +
                `</div></div>`;
        }
        // Prefer live evolving Ideology doctrinal factions in the Law panel (fallback to 4-bloc party_seats)
        const ideoPolity = state.ideology_dynamics && state.ideology_dynamics.polities
            ? (state.ideology_dynamics.polities[String(this.selectedStateId)] || state.ideology_dynamics.polities[this.selectedStateId])
            : null;
        let displaySeats = (inst.ideology_faction_seats && Object.keys(inst.ideology_faction_seats).length > 0)
            ? inst.ideology_faction_seats
            : inst.party_seats;
        if ((!inst.ideology_faction_seats || Object.keys(inst.ideology_faction_seats).length === 0) && ideoPolity && Array.isArray(ideoPolity.factions) && ideoPolity.factions.length > 0) {
            displaySeats = {};
            ideoPolity.factions.forEach(f => { displaySeats[f.name] = f.seats; });
        }
        const displayCoalition = (inst.ideological_coalition_names && inst.ideological_coalition_names.length > 0)
            ? inst.ideological_coalition_names
            : ((ideoPolity && ideoPolity.coalition_names && ideoPolity.coalition_names.length > 0)
                ? ideoPolity.coalition_names
                : (inst.governing_coalition || []));

        const coalEl = document.getElementById('inst-coalition-list');
        if (coalEl) {
            coalEl.textContent = displayCoalition.join(' + ') || 'Minority';
        }

        // Parliamentary Hemicycle (Semicircle) SVG Seat Composition
        const barEl = document.getElementById('seat-bar-wrap');
        const legEl = document.getElementById('seat-legend');
        const seatBadge = document.getElementById('inst-seat-count-badge');
        if (barEl && legEl && displaySeats) {
            const sumSeats = Object.values(displaySeats).reduce((a, b) => a + Number(b || 0), 0);
            const totalSeats = inst.total_seats || sumSeats || 21;
            const targetSeats = inst.target_seats || totalSeats;
            const maj = Math.floor(totalSeats / 2) + 1;
            const constType = inst.amendment_procedure === 'uncodified' ? 'Uncodified' : 'Codified';
            if (seatBadge) {
                seatBadge.textContent = `${totalSeats} seats (tgt ${targetSeats}) · maj ${maj} · ${constType}`;
            }
            if (window.SimShared && window.SimShared.renderSeatBar) {
                window.SimShared.renderSeatBar(barEl, legEl, displaySeats, sumSeats || totalSeats, displayCoalition);
            }
        }

        // Batch 13C: State Power, Narrow Corridor, 'Asabiyyah & Democratic Guardrails
        const pdBox = document.getElementById('inst-political-13c-box');
        const pd = state.institutions.political_dynamics_13c;
        if (pdBox && pd) {
            const nc = String(pd.narrow_corridor_regime || 'shackled').replace(/_/g, ' ').toUpperCase();
            const ncCol = pd.narrow_corridor_regime === 'shackled' ? '#34d399' : (pd.narrow_corridor_regime === 'despotic' ? '#f43f5e' : '#fbbf24');
            const jt = pd.jabri_triad || {};
            const mc = pd.municipalist_commons || {};
            const corrCol = (pd.corruption_stage || 1) >= 3 ? '#f43f5e' : ((pd.corruption_stage || 1) === 2 ? '#fbbf24' : '#34d399');
            pdBox.innerHTML =
                `Narrow Corridor: <b style="color:${ncCol}">${nc}</b> | Speed: <b style="color:#c084fc">${String(pd.constitutional_speed_mode || 'veto_heavy').replace(/_/g, ' ')}</b><br>` +
                `3-Pillar (S/L/A): <b style="color:#38bdf8">${pd.state_capacity_S} / ${pd.rule_of_law_L} / ${pd.accountability_A}</b> | Mobilization M: <b>${pd.societal_mobilization_M}</b><br>` +
                `'Aṣabiyyah: <b style="color:#34d399">${pd.asabiyyah_cohesion}</b> | Bennabi: <b>${pd.bennabi_synthesis}</b> | Triad Q/G/A: <b>${jt.qabila ?? 0}/${jt.ghanima ?? 0}/${jt.aqida ?? 0}</b><br>` +
                `Corruption: <b style="color:${corrCol}">${pd.corruption_index} (Stage ${pd.corruption_stage})</b> | Rel. Autonomy: <b>${pd.relative_autonomy}</b><br>` +
                `Guardrails (T_mut / F_inst): <b style="color:#38bdf8">${pd.mutual_toleration} / ${pd.institutional_forbearance}</b> | Eco Mask: <b>${pd.ecological_masking_risk}</b><br>` +
                `Reserve Priv/Run: <b style="color:#fbbf24">${pd.reserve_privilege_index} / ${pd.reserve_run_risk}</b> | Modality: <b>${String(pd.imperial_modality || '').replace(/_/g, ' ')}</b><br>` +
                `Municipalism: Part.Budget <b>${mc.participatory_budgeting ? 'ON' : 'OFF'}</b> · Mandates <b>${mc.bound_mandates ? 'ON' : 'OFF'}</b> · Pluri Veto <b>${pd.asymmetrical_plurinational_veto ? 'ON' : 'OFF'}</b>`;
        }

        // Last Roll Call Vote
        const rcEl = document.getElementById('inst-rollcall-box');
        if (rcEl) {
            const rc = inst.last_roll_call;
            if (rc) {
                const statusBadge = rc.vetoed
                    ? '<span class="badge-pill badge-rose">VETOED</span>'
                    : (rc.passed ? '<span class="badge-pill badge-green">PASSED</span>' : '<span class="badge-pill badge-amber">DEFEATED</span>');
                rcEl.innerHTML = `Y${rc.year} [<b>${rc.dim.toUpperCase()}</b>] &nbsp; Yes: <b>${rc.yes}</b> / No: <b>${rc.no}</b> &nbsp; ${statusBadge}`;
            } else {
                rcEl.textContent = 'Awaiting first legislative session...';
            }
        }

        // Active Statutory Rules (OpenFisca-style + SMT badge)
        const rulesEl = document.getElementById('inst-rules-list');
        if (rulesEl && inst.active_rules) {
            rulesEl.innerHTML = '';
            inst.active_rules.slice().reverse().forEach(r => {
                const card = document.createElement('div');
                card.className = `statute-card ${r.constitutional ? 'constitutional' : ''}`;
                const smtBadge = r.smt_verified
                    ? '<span class="badge-pill badge-green">SMT Verified</span>'
                    : '<span class="badge-pill badge-rose">Conflict</span>';
                const kindBadge = r.constitutional
                    ? '<span class="badge-pill badge-purple">CONSTITUTION</span>'
                    : `<span class="badge-pill badge-blue">${r.kind}</span>`;
                const ovBadge = r.overton_status && r.overton_status !== 'acceptable'
                    ? `<span class="badge-pill badge-amber" style="font-size:7.5px;">${r.overton_status.toUpperCase()}</span>`
                    : '';
                const citeLine = r.corpus_source
                    ? `<div style="font-size:8.2px;color:#94a3b8;margin-top:2px;font-style:italic;">Ref: ${r.corpus_source}</div>`
                    : '';
                card.innerHTML = `
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:3px;">
                        <span style="font-weight:700;color:#fff">${r.statute_code}</span>
                        <div>${ovBadge} ${kindBadge} ${smtBadge}</div>
                    </div>
                    <div style="color:#cbd5e1;font-size:10px;">${r.source_text}</div>
                    <div class="statute-formula">${r.formula_desc} (Enacted Y${r.enacted_year} · ${r.proposer || 'Assembly'})</div>
                    ${citeLine}
                `;
                rulesEl.appendChild(card);
            });
        }
    }

    updateCourtsTab(state) {
        if (!state.institutions) return;
        const inst = state.institutions[String(this.selectedStateId)] || state.institutions[this.selectedStateId];
        if (!inst) return;

        const stanceEl = document.getElementById('court-stance-val');
        if (stanceEl) {
            stanceEl.textContent = `${inst.court_stance >= 0 ? '+' : ''}${inst.court_stance}`;
        }

        // Batch 14B: Apex Court Bench Profile & Notable Justices (Bobbitt 6 Modalities + Entropy)
        const cp = inst.court_profile || {};
        const benchSum = document.getElementById('court-bench-summary');
        const polityLabel = inst.state_name || (state.states && state.states.find(s => s.id === this.selectedStateId)?.name) || `Polity ${this.selectedStateId}`;
        if (benchSum && cp.dominant_philosophy) {
            benchSum.innerHTML =
                `<span style="color:#fbbf24;">${polityLabel}</span> · ` +
                `Bench: <b style="color:#c084fc">${cp.dominant_philosophy}</b> | ` +
                `H(w): <b style="color:#38bdf8">${cp.entropy ?? 0}</b> | ` +
                `Nondelegation: <b>${cp.nondelegation_gate ?? 0}</b>` +
                (window.SimShared && window.SimShared.renderBobbittBars ? window.SimShared.renderBobbittBars(cp.mean_bobbitt) : '');
        }
        const benchBox = document.getElementById('court-bench-box');
        if (benchBox && Array.isArray(cp.justices)) {
            const benchSig = JSON.stringify([this.selectedStateId, cp.justices.map(j => [j.justice_id, j.age, j.landmarks_authored, j.philosophy_label, j.entropy])]);
            if (!this._shouldSkipRender('court_bench', benchBox, benchSig)) {
            benchBox.innerHTML = '';
            cp.justices.forEach(j => {
                const card = document.createElement('div');
                card.style.cssText = 'background:#090e17;border:1px solid #1e293b;border-radius:5px;padding:6px 7px;font-size:8.6px;color:#cbd5e1;';
                const port = (window.SimShared && window.SimShared.renderLeaderPortrait)
                    ? window.SimShared.renderLeaderPortrait({ leader_id: j.justice_id, lineage_id: j.lineage_id, name: j.name, faction_name: j.philosophy_label, approval: 0.72 })
                    : '';
                const lmBadge = j.landmarks_authored > 0
                    ? `<span class="badge-pill badge-purple" style="font-size:7.5px;">${j.landmarks_authored} Landmark</span>`
                    : '';
                card.innerHTML =
                    `<div style="display:flex;gap:7px;align-items:center;">${port}` +
                    `<div style="min-width:0;flex:1;">` +
                    `<div style="display:flex;justify-content:space-between;align-items:center;"><b style="color:#fff;font-size:9.6px;">Justice ${j.name}</b> ${lmBadge}</div>` +
                    `<div style="color:#c084fc;">${j.philosophy_label} · H=${j.entropy}</div>` +
                    `<div style="color:#94a3b8;">Lineage: <b style="color:#fbbf24">${j.lineage_name}</b> · Age ${j.age}</div>` +
                    `</div></div>` +
                    (window.SimShared && window.SimShared.renderBobbittBars ? window.SimShared.renderBobbittBars(j.bobbitt) : '');
                benchBox.appendChild(card);
            });
            }
        }

        const precList = document.getElementById('court-precedents-list');
        if (precList && inst.precedents) {
            const precSig = JSON.stringify([this.selectedStateId, inst.precedents.length, inst.precedents.slice(-8).map(p => [p.pid, p.outcome, p.authority])]);
            if (!this._shouldSkipRender('court_precs', precList, precSig)) {
            precList.innerHTML = '';
            if (inst.precedents.length === 0) {
                precList.innerHTML = '<div style="color:#576982;font-size:11px;">No judicial precedents established yet.</div>';
            } else {
                inst.precedents.slice().reverse().slice(0, 8).forEach(p => {
                    const div = document.createElement('div');
                    div.className = 'statute-card';
                    const outColor = p.outcome === 'ALLOWED' ? 'badge-green' : (p.outcome === 'STRUCK_DOWN' ? 'badge-rose' : 'badge-amber');
                    const relTag = p.relation_type ? ` · ${p.relation_type}` : '';
                    const authTag = p.author_justice ? ` · ${p.author_justice}` : '';
                    const citeHtml = p.corpus_source ? `<div style="font-size:8.2px;color:#94a3b8;font-style:italic;margin-top:2px;">Ref: ${p.corpus_source}</div>` : '';
                    div.innerHTML = `
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span><b>Case #${p.pid}</b> (Rule #${p.rule_id} • ${p.point}${relTag})</span>
                            <span class="badge-pill ${outColor}">${p.outcome} (×${p.authority})</span>
                        </div>
                        <div style="font-size:10px;color:#8fa2bd;margin-top:2px;">${p.rationale} [Y${p.year}${authTag}]</div>
                        ${citeHtml}
                    `;
                    precList.appendChild(div);
                });
            }
            }
        }

        // Draw Judicial Citation DAG
        this._drawCitationDAG(inst.precedents || [], inst.citation_edges || []);

        // Update Knowledge Graph summary counters
        if (state.knowledge_graph) {
            const tc = document.getElementById('kg-triple-count');
            const ec = document.getElementById('kg-event-count');
            if (tc) tc.textContent = state.knowledge_graph.triple_count;
            if (ec) ec.textContent = state.knowledge_graph.event_count;
        }
    }

    _drawCitationDAG(precedents, edges) {
        if (!this.citationCanvas) return;
        const ctx = this.citationCanvas.getContext('2d');
        const w = this.citationCanvas.width;
        const h = this.citationCanvas.height;

        ctx.fillStyle = '#07090e';
        ctx.fillRect(0, 0, w, h);

        if (precedents.length === 0) {
            ctx.fillStyle = '#576982';
            ctx.font = '10px Consolas, monospace';
            ctx.fillText('Judicial Citation DAG populates as cases are decided...', 12, h / 2);
            return;
        }

        const shown = precedents.slice(-10);
        const pos = {};
        shown.forEach((p, idx) => {
            const x = 28 + (idx / Math.max(1, shown.length - 1)) * (w - 56);
            const y = (h * 0.5) + ((idx % 2 === 0 ? -1 : 1) * 22);
            pos[p.pid] = { x, y, p };
        });

        // Citation edges
        ctx.strokeStyle = 'rgba(56, 189, 248, 0.5)';
        ctx.lineWidth = 1.2;
        edges.forEach(e => {
            const from = pos[e.from];
            const to = pos[e.to];
            if (from && to) {
                ctx.beginPath();
                ctx.moveTo(from.x, from.y);
                ctx.lineTo(to.x, to.y);
                ctx.stroke();
            }
        });

        // Case nodes
        Object.values(pos).forEach(({ x, y, p }) => {
            ctx.beginPath();
            ctx.arc(x, y, 6 + Math.min(4, p.authority), 0, 2 * Math.PI);
            ctx.fillStyle = p.outcome === 'ALLOWED' ? '#34d399' : (p.outcome === 'STRUCK_DOWN' ? '#f43f5e' : '#fbbf24');
            ctx.fill();
            ctx.fillStyle = '#e6edf8';
            ctx.font = '9px Consolas, monospace';
            ctx.fillText(`#${p.pid}`, x - 8, y - 10);
        });
    }

    traceEventLineage(eventId) {
        if (!eventId) return;
        fetch(`/api/knowledge/lineage/${eventId}`)
            .then(r => r.json())
            .then(data => {
                // Switch to Courts & KG tab via BranchedMenu so sidebar highlight & pane stay synced
                if (window.app && window.app.branchedMenu && typeof window.app.branchedMenu.select === 'function') {
                    window.app.branchedMenu.select('tab-courts');
                } else {
                    document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
                    const pane = document.getElementById('tab-courts');
                    if (pane) pane.classList.add('active');
                }

                const box = document.getElementById('kg-lineage-tree');
                if (box && data.lineage) {
                    box.innerHTML = this._renderLineageNode(data.lineage);
                }
                const pre = document.getElementById('kg-turtle-pre');
                if (pre && data.turtle_preview) {
                    pre.textContent = data.turtle_preview;
                }
            })
            .catch(() => {});
    }

    _renderLineageNode(node) {
        let html = `<div class="lineage-node"><b>[Y${node.year}] ${node.type.toUpperCase()}</b>: ${node.msg}</div>`;
        if (node.parents && node.parents.length > 0) {
            html += `<div class="lineage-children">`;
            node.parents.forEach(p => {
                html += this._renderLineageNode(p);
            });
            html += `</div>`;
        }
        return html;
    }

    refreshTurtlePreview() {
        fetch('/api/knowledge/turtle')
            .then(r => r.json())
            .then(data => {
                const pre = document.getElementById('kg-turtle-pre');
                if (pre && data.turtle_preview) {
                    pre.textContent = data.turtle_preview;
                }
            })
            .catch(() => {});
    }

    updateNetworksTab(state) {
        const net = state.spatial_network;
        if (!net) return;

        // Moran's I metrics
        if (net.moran_i) {
            const mi = document.getElementById('moran-instab');
            const md = document.getElementById('moran-dev');
            const ma = document.getElementById('moran-aware');
            if (mi) mi.textContent = net.moran_i.instability;
            if (md) md.textContent = net.moran_i.development;
            if (ma) ma.textContent = net.moran_i.awareness;
        }
        const tv = document.getElementById('net-trade-vol');
        if (tv) tv.textContent = `${net.total_trade_volume} units`;

        // Batch 18C: Auto-populate trade route inspector lazily when Networks tab is visible
        const netPane = document.getElementById('tab-networks');
        const now = Date.now();
        if (netPane && netPane.classList.contains('active') && (!this._lastRouteFetch || (now - this._lastRouteFetch) > 4000)) {
            this._lastRouteFetch = now;
            this.fetchTradeRoutes();
        }

        // Trade centrality & spillover table
        const tbody = document.getElementById('spatial-table-body');
        if (tbody && net.nodes) {
            tbody.innerHTML = '';
            const sorted = net.nodes.slice().sort((a, b) => b.centrality - a.centrality);
            sorted.forEach(n => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td style="color:#fff">${n.name.split(' ')[0]}</td>
                    <td style="color:#38bdf8">${n.centrality}</td>
                    <td style="color:${n.spatial_lag_psi > 0.5 ? '#f43f5e' : '#34d399'}">${n.spatial_lag_psi}</td>
                    <td style="color:#8fa2bd">${n.neighbors.length} borders</td>
                `;
                tbody.appendChild(tr);
            });
        }

        // Draw Node-Link Network Graph Canvas
        this._drawNetworkGraphCanvas(net);
    }

    _drawNetworkGraphCanvas(net) {
        if (!this.networkCanvas || !net.nodes) return;
        const ctx = this.networkCanvas.getContext('2d');
        const w = this.networkCanvas.width;
        const h = this.networkCanvas.height;

        ctx.fillStyle = '#07090e';
        ctx.fillRect(0, 0, w, h);

        const nCount = net.nodes.length;
        const cx = w / 2;
        const cy = h / 2;
        const radius = Math.min(w, h) * 0.34;
        const pos = {};

        net.nodes.forEach((n, idx) => {
            const ang = (idx / Math.max(1, nCount)) * 2 * Math.PI - Math.PI / 2;
            pos[n.id] = {
                x: cx + radius * Math.cos(ang),
                y: cy + radius * Math.sin(ang),
                n
            };
        });

        // Trade edges (amber)
        (net.trade_edges || []).forEach(e => {
            const p1 = pos[e.source];
            const p2 = pos[e.target];
            if (!p1 || !p2) return;
            ctx.strokeStyle = 'rgba(251, 191, 36, 0.35)';
            ctx.lineWidth = Math.max(0.8, Math.min(3.5, e.volume / 18.0));
            ctx.beginPath();
            ctx.moveTo(p1.x, p1.y);
            ctx.lineTo(p2.x, p2.y);
            ctx.stroke();
        });

        // Alliance edges (emerald)
        (net.alliance_edges || []).forEach(a => {
            const p1 = pos[a.source];
            const p2 = pos[a.target];
            if (!p1 || !p2) return;
            ctx.strokeStyle = 'rgba(52, 211, 153, 0.85)';
            ctx.lineWidth = 2.0;
            ctx.beginPath();
            ctx.moveTo(p1.x, p1.y);
            ctx.lineTo(p2.x, p2.y);
            ctx.stroke();
        });

        // Nodes
        Object.values(pos).forEach(({ x, y, n }) => {
            const r = 8 + n.centrality * 12;
            ctx.beginPath();
            ctx.arc(x, y, r, 0, 2 * Math.PI);
            ctx.fillStyle = n.color;
            ctx.fill();
            ctx.strokeStyle = '#fff';
            ctx.lineWidth = 1.2;
            ctx.stroke();

            ctx.fillStyle = '#e6edf8';
            ctx.font = '10px Consolas, monospace';
            ctx.fillText(n.name.split(' ')[0], x - 20, y + r + 11);
        });
    }

    updateIdeologyTab(state) {
        const sub = state.prior_substrate;
        const ideo = state.ideology_dynamics;
        if (!ideo) return;

        if (sub) {
            const rl = document.getElementById('prior-run-label');
            const cc = document.getElementById('prior-concepts-count');
            const dm = document.getElementById('prior-dims');
            const srl = document.getElementById('prior-space-run-label');
            const scc = document.getElementById('prior-space-concepts-count');
            const mb = document.getElementById('prior-mode-badge');
            if (rl) rl.textContent = sub.doctrinal_run_tag || sub.active_run_tag;
            if (cc) cc.textContent = sub.num_concepts;
            if (dm) dm.textContent = sub.dimensions;
            if (srl) srl.textContent = sub.space_economy_run_tag || sub.active_run_tag;
            if (scc) scc.textContent = sub.space_economy_num_concepts ?? sub.num_concepts;
            if (mb) mb.textContent = sub.mode || 'dual_channel';

            const runSel = document.getElementById('prior-run-select');
            if (runSel && sub.available_runs && runSel.options.length === 0) {
                sub.available_runs.forEach(tag => {
                    const opt = document.createElement('option');
                    opt.value = tag;
                    opt.textContent = `Doctrinal: ${tag}`;
                    if (tag === (sub.doctrinal_run_tag || sub.active_run_tag)) opt.selected = true;
                    runSel.appendChild(opt);
                });
            }
            const spSel = document.getElementById('prior-space-run-select');
            if (spSel && sub.available_runs && spSel.options.length === 0) {
                sub.available_runs.forEach(tag => {
                    const opt = document.createElement('option');
                    opt.value = tag;
                    opt.textContent = `Space: ${tag}`;
                    if (tag === (sub.space_economy_run_tag || sub.active_run_tag)) opt.selected = true;
                    spSel.appendChild(opt);
                });
            }
        }

        const scEl = document.getElementById('ideo-schisms');
        const syEl = document.getElementById('ideo-syncretisms');
        const rpEl = document.getElementById('ideo-ruptures');
        if (scEl) scEl.textContent = ideo.schism_count;
        if (syEl) syEl.textContent = ideo.syncretism_count;
        if (rpEl) rpEl.textContent = ideo.constitutional_rupture_count;

        // Batch 13C: Gramsci / Hall / Laclau Hegemonic Articulation
        const artBox = document.getElementById('ideo-articulation-13c-box');
        const art = ideo.articulation_13c;
        if (artBox && art) {
            const modeStr = String(art.hegemony_mode || 'war_of_position').replace(/_/g, ' ').toUpperCase();
            artBox.innerHTML =
                `Hegemony Mode: <b style="color:#c084fc">${modeStr}</b><br>` +
                `Equivalential Chain: <b style="color:#38bdf8">${art.equivalential_chain_strength}</b> | ` +
                `Empty Signifier: <b style="color:#fbbf24">${art.empty_signifier_salience}</b><br>` +
                `Algorithmic Hypernudge Bypass: <b style="color:${(art.algorithmic_hypernudge_bypass || 0) > 0.4 ? '#f43f5e' : '#34d399'}">${art.algorithmic_hypernudge_bypass}</b><br>` +
                `Materialist Drivers → Expansion: <b style="color:#38bdf8">${art.expansion_frontier ?? 0}</b> · Imperial Extraction: <b style="color:${(art.imperial_extraction || 0) > 0.4 ? '#f43f5e' : '#fbbf24'}">${art.imperial_extraction ?? 0}</b>`;
        }

        const pData = ideo.polities && (ideo.polities[String(this.selectedIdeoStateId)] || ideo.polities[0]);
        if (!pData) return;

        const cNames = document.getElementById('ideo-coalition-names');
        if (cNames) cNames.textContent = (pData.coalition_names || []).join(' + ') || 'Caretaker';

        const bfBadge = document.getElementById('ideo-bedfellows-badge');
        if (bfBadge) bfBadge.style.display = pData.strange_bedfellows ? 'inline-block' : 'none';

        const ovBox = document.getElementById('ideo-overton-box');
        if (ovBox && window.SimShared && window.SimShared.renderOvertonBars) {
            ovBox.innerHTML = window.SimShared.renderOvertonBars(pData.overton_window);
        }

        const invEl = document.getElementById('ideo-invariants');
        if (invEl) {
            const entries = Object.entries(pData.basic_structure_invariants || {});
            invEl.textContent = entries.length > 0
                ? entries.map(([k, v]) => `${k.split('_')[0]} ${v}`).join(', ')
                : 'None entrenched';
        }

        const fList = document.getElementById('ideo-factions-list');
        if (fList && pData.factions) {
            fList.innerHTML = '';
            pData.factions.forEach(f => {
                const card = document.createElement('div');
                card.className = 'statute-card news-item clickable';
                card.style.borderLeftColor = f.color || '#38bdf8';
                const nearest = (f.nearest_centroids || []).map(c => `${c.tradition.split('_')[0]} (${c.similarity})`).join(', ');
                const axisPairs = [
                    ['Com/Enc', f.axes.commons_vs_enclosure],
                    ['Aut/Cen', f.axes.autonomy_vs_centralism],
                    ['Sol/Ind', f.axes.social_solidarity_vs_individualism],
                    ['Ort/Syn', f.axes.orthodoxy_vs_syncretism],
                    ['Pre/Acc', f.axes.precaution_vs_acceleration],
                    ['Ord/Rup', f.axes.institutional_order_vs_critical_rupture],
                ];
                const axisBarsHtml = axisPairs.map(([lbl, val]) => {
                    const pct = Math.min(50, Math.abs(val) * 50);
                    const left = val >= 0 ? 50 : (50 - pct);
                    const barCol = val >= 0 ? '#38bdf8' : '#34d399';
                    return `<div style="display:flex;align-items:center;gap:4px;font-size:8px;color:#8fa2bd;margin-top:1px;">
                        <span style="width:42px;">${lbl}</span>
                        <div style="flex:1;height:4px;background:#1e293b;position:relative;border-radius:2px;">
                            <div style="position:absolute;left:50%;top:0;bottom:0;width:1px;background:#475569;"></div>
                            <div style="position:absolute;left:${left}%;width:${pct}%;top:0;bottom:0;background:${barCol};border-radius:2px;"></div>
                        </div>
                        <span style="width:28px;text-align:right;font-family:Consolas,monospace;">${val}</span>
                    </div>`;
                }).join('');
                card.innerHTML = `
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-weight:700;color:#fff">${f.name}</span>
                        <span class="badge-pill badge-blue">${f.seats} seats</span>
                    </div>
                    <div style="font-size:10px;color:#8fa2bd;margin-top:2px;">
                        Drift: <b>${f.founder_drift}</b> | Axis Drift: <b>${f.axis_drift}</b> | Rigidity: <b>${f.orthodoxy_rigidity}</b>
                    </div>
                    <div style="margin-top:3px;">${axisBarsHtml}</div>
                    <div style="font-size:9px;color:#64748b;margin-top:2px;">Centroids: ${nearest}</div>
                `;
                card.addEventListener('click', () => this.queryFactionConcepts(f.faction_id, f.name));
                fList.appendChild(card);
            });
        }
    }

    queryFactionConcepts(factionId, factionName) {
        const out = document.getElementById('ideo-corpus-results');
        if (out) out.innerHTML = '<span style="color:#38bdf8">Querying prior concept vector space...</span>';
        fetch('/api/prior/query', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ faction_id: factionId, top_k: 3 })
        })
        .then(r => r.json())
        .then(data => {
            if (!out || !data.results) return;
            out.innerHTML = `<div style="font-weight:700;color:#38bdf8;margin-bottom:4px;">Matches for ${factionName}:</div>`;
            data.results.forEach(c => {
                const d = document.createElement('div');
                d.className = 'statute-card';
                d.innerHTML = `
                    <div style="display:flex;justify-content:space-between;font-size:9px;color:#fbbf24;">
                        <span>ID: ${c.id}</span>
                        <span>cos=${c.similarity}</span>
                    </div>
                    <div style="font-size:9px;color:#8fa2bd;margin-bottom:2px;">${c.source_file}</div>
                    <div style="font-size:10px;color:#cbd5e1;font-style:italic;">"${c.excerpt}"</div>
                `;
                out.appendChild(d);
            });
        })
        .catch(() => {});
    }

    updateEmergenceTab(state) {
        const em = state.emergence;
        const og = state.orgs_and_geniuses;

        if (em) {
            const ps = em.planetary_scaling || {};
            const ie = document.getElementById('em-infra-eff');
            const gf = document.getElementById('em-gov-fric');
            const cc = document.getElementById('em-coupling-crit');
            const sc = document.getElementById('em-shock-counts');
            if (ie) ie.textContent = `${((ps.per_capita_infra_efficiency || 0) * 100).toFixed(1)}%`;
            if (gf) gf.textContent = (ps.complexity_surplus_friction || 0).toFixed(2);
            if (cc) cc.textContent = `${em.coupling_tightness} / ${em.sandpile_criticality}`;
            if (sc) sc.textContent = `${em.cascade_count} / ${em.black_swan_count}`;

            const fogEl = document.getElementById('em-fog-summary');
            const p0 = em.polities && em.polities['0'];
            if (fogEl && p0) {
                fogEl.textContent = `Polity 0 Hysteresis Ratchet: ${p0.emergency_ratchet} | Epistemic Fog: ${p0.epistemic_fog} (Perceived PSI: ${p0.perceived_psi})`;
            }
        }

        if (og) {
            const scSum = document.getElementById('orgs-scale-summary');
            if (scSum && og.scale_counts) {
                const c = og.scale_counts;
                scSum.textContent = `Sub-Planetary: ${c.sub_planetary} | Planetary: ${c.planetary} | Orbital: ${c.orbital} | Interplanetary: ${c.interplanetary}`;
            }

            const orgBox = document.getElementById('orgs-list-box');
            if (orgBox && og.organizations) {
                const orgSlice = og.organizations.slice(0, 10);
                const orgSig = JSON.stringify(orgSlice.map(o => [o.org_id, o.scale, o.capital, o.cohesion, o.max_light_lag_min]));
                if (!this._shouldSkipRender('orgs', orgBox, orgSig)) {
                    orgBox.innerHTML = '';
                    orgSlice.forEach(o => {
                        const d = document.createElement('div');
                        d.className = 'statute-card';
                        d.innerHTML = `
                            <div style="display:flex;justify-content:space-between;align-items:center;">
                                <span style="font-weight:700;color:#fff">${o.name}</span>
                                <span class="badge-pill badge-purple">${o.scale.replace('_', ' ')}</span>
                            </div>
                            <div style="font-size:10px;color:#8fa2bd;margin-top:2px;">
                                ${o.archetype_label} | Cap: <b>${o.capital}</b> | Coh: <b>${o.cohesion}</b> | Lag: <b>${o.max_light_lag_min}m</b>
                            </div>
                        `;
                        orgBox.appendChild(d);
                    });
                }
            }

            const genBox = document.getElementById('geniuses-list-box');
            const statsStrip = document.getElementById('geniuses-stats-strip');
            const allGeniuses = (og.geniuses || []).slice().reverse();
            const schools = og.schools_of_thought || [];
            const schoolByFounder = {};
            schools.forEach(sc => { schoolByFounder[sc.founder_genius_id] = sc; });
            if (statsStrip) {
                const activeN = allGeniuses.filter(g => g.active).length;
                const pubN = allGeniuses.filter(g => g.breakthrough_triggered).length;
                statsStrip.textContent = `Active Thinkers: ${activeN} | Published Breakthroughs: ${pubN} | Persistent Schools: ${schools.length}`;
            }

            if (genBox) {
                const flt = this._geniusFilter || 'all';
                let items = allGeniuses;
                if (flt === 'formulating') items = allGeniuses.filter(g => !g.breakthrough_triggered);
                else if (flt === 'published') items = allGeniuses.filter(g => g.breakthrough_triggered);
                else if (flt === 'judicial') items = allGeniuses.filter(g => g.is_judicial_thinker);
                else if (flt === 'schools') items = allGeniuses.filter(g => Boolean(schoolByFounder[g.agent_id]));

                const genSig = JSON.stringify([
                    flt,
                    items.map(g => [
                        g.agent_id, g.breakthrough_triggered,
                        (g.breakthrough_readiness || {}).probability_pct,
                        (g.disciples_orgs || []).length, (g.resisted_orgs || []).length,
                        (schoolByFounder[g.agent_id] || {}).internal_branch_divergence,
                    ]),
                    Array.from(this._openTreatises).sort(),
                    Object.keys(this._expandedEssays).sort(),
                ]);
                if (!this._shouldSkipRender('geniuses', genBox, genSig)) {
                    genBox.innerHTML = '';
                    if (items.length === 0) {
                        genBox.innerHTML = '<span style="color:#576982;font-size:10px;">No works match this filter yet. Advance time or trigger a Kuhnian Genius in God Mode.</span>';
                    } else {
                        const SS = window.SimShared || {};
                        const esc = (s) => String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
                        items.forEach(g => {
                            const d = document.createElement('div');
                            d.className = 'statute-card constitutional';
                            const isOpen = this._openTreatises.has(g.agent_id);
                            const school = schoolByFounder[g.agent_id];
                            const br = g.breakthrough_readiness || {};
                            const triad = g.synthesis_triad || (g.corpus_inspiration && g.corpus_inspiration.triad) || {};
                            const pe = g.plain_effects || {};
                            const statusBadge = g.breakthrough_triggered
                                ? `<span class="badge-pill badge-green">Published Breakthrough</span>`
                                : '<span class="badge-pill badge-amber">Formulating</span>';
                            const jurBadge = g.is_judicial_thinker
                                ? `<span class="badge-pill badge-purple" style="margin-left:4px;">Judicial Thinker</span>`
                                : '';
                            const subBadge = (g.sub_school && g.sub_school !== g.domain_title)
                                ? `<span class="badge-pill badge-amber" style="margin-left:4px;font-size:7.6px;">${esc(g.sub_school)}</span>`
                                : '';
                            const portrait = SS.renderLeaderPortrait
                                ? SS.renderLeaderPortrait({ leader_id: g.agent_id, lineage_id: g.domain, name: g.name, faction_name: g.domain_title, approval: g.breakthrough_triggered ? 0.85 : 0.55 })
                                : '';

                            // Compact top line (Breakthrough Readiness meter if formulating, adoption summary if published)
                            const compactStatusHtml = g.breakthrough_triggered
                                ? `<div style="font-size:8.6px;color:#94a3b8;margin-top:3px;">
                                       Unlocked Mechanism: <b style="color:#6ee7b7;">${esc(g.mechanism_label || g.unlocked_mechanism || 'Epistemic Synthesis')}</b>
                                       · Adopting Organizations: <b style="color:#34d399;">${(g.disciples_orgs || []).length}</b>
                                       · Resisting Organizations: <b style="color:#fb7185;">${(g.resisted_orgs || []).length}</b>
                                   </div>`
                                : `<div style="margin-top:4px;background:#050811;border:1px solid #1e293b;border-radius:4px;padding:4px 6px;">
                                       <div style="display:flex;justify-content:space-between;font-size:8px;color:#cbd5e1;margin-bottom:2px;">
                                           <span>Breakthrough Readiness (Annual Chance)</span>
                                           <b style="color:#fbbf24;">${br.probability_pct ?? 5}% / year</b>
                                       </div>
                                       <div style="height:5px;background:#0f172a;border-radius:3px;overflow:hidden;">
                                           <div style="width:${Math.min(100, (br.probability_pct ?? 5) * 4)}%;height:100%;background:linear-gradient(90deg,#f59e0b,#38bdf8);"></div>
                                       </div>
                                       <div style="font-size:7.6px;color:#94a3b8;margin-top:2px;">${esc(br.reason || 'Developing synthesis before publication.')} (Local Political Stress: ${br.stress_pct ?? 0}%)</div>
                                   </div>`;

                            // Full 3-point Dialectical Synthesis
                            const triadHtml = (triad.tradition_a_label || triad.tradition_b_label)
                                ? `<div style="font-size:8.4px;color:#e2e8f0;line-height:1.45;margin-top:5px;">
                                       <div style="font-weight:700;color:#7dd3fc;margin-bottom:2px;">Three-Point Corpus Synthesis</div>
                                       <div style="margin-bottom:3px;"><b style="color:#38bdf8;">First Source (${esc(triad.tradition_a_label)}):</b> <i>${esc(triad.source_a_title)}</i> — "${esc(triad.excerpt_a)}"</div>
                                       <div style="margin-bottom:3px;"><b style="color:#c084fc;">Second Source (${esc(triad.tradition_b_label)}):</b> <i>${esc(triad.source_b_title)}</i> — "${esc(triad.excerpt_b)}"</div>
                                       <div style="margin-bottom:3px;"><b style="color:#34d399;">Emergent Bridge Work:</b> <i>${esc(triad.bridge_title)}</i> — "${esc(triad.excerpt_c)}"</div>
                                   </div>
                                   ${SS.renderSynthesisTriangle ? SS.renderSynthesisTriangle(triad) : ''}`
                                : (g.work_content && g.work_content.thesis
                                    ? `<div style="font-size:8.5px;color:#e2e8f0;line-height:1.45;margin-top:4px;">"${esc(g.work_content.thesis)}"<div style="color:#94a3b8;font-style:italic;margin-top:2px;">Source: ${esc(g.work_content.corpus_source)}</div></div>`
                                    : '');

                            // Plain-English World Effects (zero abbreviations, numeric percentages kept)
                            const statSents = (pe.statute_sentences || []).map(s => `<li>${esc(s)}</li>`).join('');
                            const axisSents = (pe.axis_sentences || []).map(s => `<li>${esc(s)}</li>`).join('');
                            const effectsHtml = (statSents || axisSents)
                                ? `<div style="margin-top:5px;background:#050811;border:1px solid #1e293b;border-radius:4px;padding:5px 7px;font-size:8.3px;color:#e2e8f0;">
                                       <div style="font-weight:700;color:#34d399;margin-bottom:2px;">Plain-English World Effects</div>
                                       <ul style="margin:0;padding-left:14px;line-height:1.45;">${statSents}${axisSents}</ul>
                                   </div>`
                                : '';

                            // Named Organizations Inline (every single name listed inline!)
                            const discNames = g.disciples_org_names || [];
                            const resNames = g.resisted_org_names || [];
                            const adoptionHtml = g.breakthrough_triggered
                                ? `<div style="margin-top:6px;background:#050811;border:1px solid #1e293b;border-radius:4px;padding:5px 7px;">
                                       <div style="font-size:8.4px;font-weight:700;color:#e2e8f0;margin-bottom:2px;">Organizational Adoption &amp; Resistance</div>
                                       ${SS.renderAdoptionBar ? SS.renderAdoptionBar((g.disciples_orgs || []).length, (g.resisted_orgs || []).length, g.total_orgs_considered) : ''}
                                       <div style="font-size:8px;color:#6ee7b7;margin-top:3px;line-height:1.4;"><b>Adopting Organizations:</b> ${discNames.length ? esc(discNames.join(', ')) : 'None'}</div>
                                       <div style="font-size:8px;color:#fda4af;margin-top:2px;line-height:1.4;"><b>Resisting Organizations:</b> ${resNames.length ? esc(resNames.join(', ')) : 'None'}</div>
                                   </div>`
                                : '';

                            // Persistent School Drift Meter
                            const schoolHtml = school
                                ? `<div style="margin-top:5px;background:#050811;border:1px solid #1e293b;border-radius:4px;padding:5px 7px;font-size:8.1px;">
                                       <div style="display:flex;justify-content:space-between;color:#e2e8f0;margin-bottom:2px;">
                                           <b>${esc(school.name)}</b>
                                           <span style="color:#a78bfa;">Founded Year ${Math.round(school.founded_year)}</span>
                                       </div>
                                       <div style="font-size:7.8px;color:#94a3b8;margin-bottom:2px;">Orthodox versus Revisionist Drift: <b>${Math.round((school.internal_branch_divergence || 0) * 100)}%</b></div>
                                       <div style="height:4px;background:#0f172a;border-radius:2px;overflow:hidden;">
                                           <div style="width:${Math.min(100, Math.round((school.internal_branch_divergence || 0) * 200))}%;height:100%;background:linear-gradient(90deg,#38bdf8,#c084fc);"></div>
                                       </div>
                                   </div>`
                                : '';

                            const essayEntry = this._expandedEssays[g.agent_id];
                            const essayHtml = essayEntry
                                ? `<div style="margin-top:5px;background:#090e1a;border:1px solid #38bdf8;border-radius:4px;padding:6px;font-size:8.3px;color:#e2e8f0;line-height:1.5;user-select:text;">
                                       <div style="font-size:7.6px;color:#7dd3fc;margin-bottom:2px;">Expanded Essay (${esc(essayEntry.source)})</div>
                                       ${esc(essayEntry.essay)}
                                       ${essayEntry.note ? `<div style="font-size:7.5px;color:#94a3b8;margin-top:3px;font-style:italic;">${esc(essayEntry.note)}</div>` : ''}
                                   </div>`
                                : '';

                            d.innerHTML = `
                                <div style="display:flex;gap:7px;align-items:flex-start;">
                                    ${portrait}
                                    <div style="min-width:0;flex:1;">
                                        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:3px;">
                                            <span style="font-weight:700;color:#f0abfc;font-size:10.4px;">${esc(g.name)}</span>
                                            <span>${statusBadge}${jurBadge}${subBadge}</span>
                                        </div>
                                        <div style="font-size:8.6px;color:#94a3b8;">${esc(g.domain_title)} · ${esc(g.state_name)}${g.breakthrough_year != null ? ` · Year ${Math.round(g.breakthrough_year)}` : (g.founded_year != null ? ` · Active since Year ${Math.round(g.founded_year)}` : '')}</div>
                                        <div style="font-size:9.6px;color:#f8fafc;margin-top:2px;font-weight:600;line-height:1.3;">${esc(g.treatise_title)}</div>
                                    </div>
                                </div>
                                ${compactStatusHtml}
                                <details data-genius-id="${g.agent_id}" ${isOpen ? 'open' : ''} style="margin-top:5px;background:#070b14;border:1px solid #1e293b;border-radius:4px;padding:4px 7px;font-size:8.6px;color:#cbd5e1;user-select:text;">
                                    <summary style="cursor:pointer;color:#38bdf8;font-weight:600;">Open Full Profile &amp; Treatise Briefer</summary>
                                    ${triadHtml}
                                    ${effectsHtml}
                                    ${SS.renderAxisPullBars ? SS.renderAxisPullBars((pe.axis_details || [])) : ''}
                                    ${adoptionHtml}
                                    ${schoolHtml}
                                    <div style="display:flex;align-items:center;gap:6px;margin-top:6px;flex-wrap:wrap;">
                                        <button type="button" class="btn-ctrl btn-expand-essay" data-agent-id="${g.agent_id}" style="font-size:8.2px;padding:2px 7px;">Expand Essay</button>
                                        <label style="font-size:7.8px;color:#94a3b8;display:inline-flex;align-items:center;gap:3px;cursor:pointer;">
                                            <input type="checkbox" class="cb-essay-llm" data-agent-id="${g.agent_id}"> Use optional language model if configured
                                        </label>
                                    </div>
                                    ${essayHtml}
                                </details>
                            `;

                            const det = d.querySelector('details[data-genius-id]');
                            if (det) {
                                det.addEventListener('toggle', () => {
                                    if (det.open) this._openTreatises.add(g.agent_id);
                                    else this._openTreatises.delete(g.agent_id);
                                });
                            }
                            const eBtn = d.querySelector('.btn-expand-essay');
                            if (eBtn) {
                                eBtn.addEventListener('click', () => {
                                    const cb = d.querySelector('.cb-essay-llm');
                                    const useLlm = Boolean(cb && cb.checked);
                                    eBtn.disabled = true;
                                    eBtn.textContent = 'Generating…';
                                    fetch('/api/genius/expand_essay', {
                                        method: 'POST',
                                        headers: { 'Content-Type': 'application/json' },
                                        body: JSON.stringify({ agent_id: g.agent_id, use_llm: useLlm }),
                                    })
                                        .then(r => r.json())
                                        .then(res => {
                                            this._expandedEssays[g.agent_id] = res;
                                            this._panelSigs.geniuses = '';
                                            if (window.app && window.app.currentState) this.updateEmergenceTab(window.app.currentState);
                                        })
                                        .catch(() => {
                                            eBtn.disabled = false;
                                            eBtn.textContent = 'Expand Essay';
                                        });
                                });
                            }
                            genBox.appendChild(d);
                        });
                    }
                }
            }

            // Refresh live fullscreen Paradigm Tree if open
            if (this._ptree && this._ptree.open && og.treatise_tree) {
                this._ptree.data = og.treatise_tree;
                this._syncParadigmTreeDomains();
                this._drawParadigmTree();
            }
        }
    }

    updateCombinatorialTechSection(state) {
        const dag = state.tech_dag;
        if (!dag) return;

        const ipEl = document.getElementById('tech-ip-regime');
        const cntEl = document.getElementById('tech-dag-count');
        const lvEl = document.getElementById('tech-levels-bar');
        const botEl = document.getElementById('tech-bottlenecks-bar');
        if (ipEl && dag.ip_regime) {
            ipEl.textContent = (dag.ip_regime.regime || '').replace(/_/g, ' ').toUpperCase();
        }
        if (cntEl) {
            cntEl.textContent = `${dag.unlocked_count} / ${dag.total_nodes}`;
        }
        if (lvEl) {
            const cLv = (dag.canonical_tech_level ?? 0).toFixed(3);
            const tLv = (dag.composite_tech_level ?? 0).toFixed(3);
            const kVal = (dag.kardashev_float ?? 0.10).toFixed(3);
            lvEl.textContent = `Canonical (26): ${cLv} | Composite (${dag.total_nodes}): ${tLv} | K ${kVal}`;
        }
        const setVal = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
        setVal('tech-n1-abs', (dag.mean_absorption ?? 0).toFixed(2));
        setVal('tech-n2-fork', (dag.max_doctrine_divergence ?? 0).toFixed(2));
        setVal('tech-n3-mono', (dag.monoculture_hazard ?? 0).toFixed(2));
        setVal('tech-n4-strand', (dag.stranded_capital ?? 0).toFixed(2));
        setVal('tech-n5-dual', (dag.dual_use_pressure ?? 0).toFixed(2));
        setVal('tech-n5-treaty', `${Math.round((dag.treaty_coverage ?? 0) * 100)}%`);

        if (botEl && dag.active_bottlenecks) {
            const topB = Object.entries(dag.active_bottlenecks)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 3)
                .map(([k, v]) => `${k.replace(/_/g, ' ')}: ${v}`)
                .join(' | ');
            botEl.textContent = `Top Bottlenecks -> ${topB}`;
        }

        const nodes = dag.nodes || [];
        const sig = JSON.stringify([dag.unlocked_count, nodes.map(n => [n.id, n.status, Math.round((n.progress || 0) * 100), Math.round((n.absorption || 0) * 100)])]);
        const fRow = document.getElementById('tech-frontier-row');
        const bSum = document.getElementById('tech-branch-summary');
        const pRow = document.getElementById('tech-principles-row');
        const sRow = document.getElementById('tech-space-artifacts-row');

        if (fRow && !this._shouldSkipRender('tech_frontier', fRow, sig)) {
            fRow.innerHTML = '';
            const frontier = nodes.filter(n => n.status === 'frontier').sort((a, b) => (b.progress || 0) - (a.progress || 0)).slice(0, 5);
            if (!frontier.length) {
                fRow.innerHTML = '<div style="font-size:9px;color:#64748b;">All nodes unlocked.</div>';
            } else {
                frontier.forEach(n => {
                    const pct = Math.round((n.progress || 0) * 100);
                    const bCol = this._techBranchColor(n.branch);
                    const row = document.createElement('div');
                    row.style.cssText = 'background:#090e17;border:1px solid #1e293b;border-radius:4px;padding:3px 6px;font-size:8.8px;';
                    row.innerHTML = `<div style="display:flex;justify-content:space-between;color:#e2e8f0;"><span>${n.kind === 'principle' ? '◆ ' : ''}${n.display}</span><span style="color:${bCol};font-family:Consolas,monospace;">T${n.tier} · ${pct}%</span></div>` +
                        `<div style="height:3px;background:#1e293b;border-radius:2px;margin-top:2px;overflow:hidden;"><div style="width:${pct}%;height:100%;background:${bCol};"></div></div>`;
                    fRow.appendChild(row);
                });
            }
        }

        if (bSum && !this._shouldSkipRender('tech_branches', bSum, sig)) {
            bSum.innerHTML = '';
            ['energy', 'bio', 'comp', 'mats', 'space'].forEach(br => {
                const sub = nodes.filter(n => n.branch === br);
                const un = sub.filter(n => n.status === 'unlocked').length;
                const col = this._techBranchColor(br);
                const row = document.createElement('div');
                row.style.cssText = 'display:flex;align-items:center;gap:6px;font-size:9px;';
                row.innerHTML = `<span style="width:52px;color:${col};font-weight:700;text-transform:uppercase;">${br}</span>` +
                    `<div style="flex:1;height:5px;background:#0f172a;border-radius:3px;overflow:hidden;border:1px solid #1e293b;"><div style="width:${sub.length ? (100 * un / sub.length) : 0}%;height:100%;background:${col};"></div></div>` +
                    `<span style="width:36px;text-align:right;font-family:Consolas,monospace;color:#cbd5e1;">${un}/${sub.length}</span>`;
                bSum.appendChild(row);
            });
        }

        if (pRow && !this._shouldSkipRender('tech_principles', pRow, sig)) {
            pRow.innerHTML = '';
            nodes.filter(n => n.kind === 'principle').forEach(n => {
                const sp = document.createElement('span');
                sp.className = 'tech-chip ' + (n.status === 'unlocked' ? 'unlocked' : (n.status === 'frontier' ? 'available' : ''));
                sp.textContent = n.display.replace('Statistical ', '').replace('Maxwellian ', '');
                sp.title = `${n.display} (${Math.round((n.progress || 0) * 100)}%, Abs ${Math.round((n.absorption || 0) * 100)}%)`;
                pRow.appendChild(sp);
            });
        }
        const spaceIds = new Set([
            'closed_loop_celss', 'robotic_isru', 'beamed_power_array',
            'nuclear_thermal_drive', 'low_g_bioadaptation', 'mag_shield',
            'orbital_mass_driver', 'fusion_torch_drive'
        ]);
        if (sRow && !this._shouldSkipRender('tech_space', sRow, sig)) {
            sRow.innerHTML = '';
            nodes.filter(n => spaceIds.has(n.id)).forEach(n => {
                const sp = document.createElement('span');
                sp.className = 'tech-chip ' + (n.status === 'unlocked' ? 'unlocked' : (n.status === 'frontier' ? 'available' : ''));
                sp.textContent = n.display.split(' ').slice(0, 2).join(' ');
                sp.title = `${n.display} (${Math.round((n.progress || 0) * 100)}%, Dual-use ${n.dual_use_risk || 0})`;
                sRow.appendChild(sp);
            });
        }

        if (this._ttree && this._ttree.open) {
            this._ttree.data = dag;
            this._drawTechTree();
        }
    }

    updateSolarSystemTab(state) {
        const solar = state.solar_system;
        const celss = state.celss;
        const spacers = state.spacers;
        const law = state.space_law;
        if (!solar) return;

        const stLbl = document.getElementById('solar-star-label');
        const drLbl = document.getElementById('solar-drive-label');
        const cCnt = document.getElementById('solar-col-count');
        const oPop = document.getElementById('solar-off-pop');
        const mTau = document.getElementById('solar-max-tau');

        if (stLbl && solar.star) stLbl.textContent = `${solar.star.name} (${solar.star.spectral_class})`;
        if (drLbl) drLbl.textContent = (solar.active_propulsion_mode || '').replace(/_/g, ' ');
        if (cCnt) cCnt.textContent = `${solar.colonized_count}`;
        if (oPop) oPop.textContent = `${(solar.total_offworld_population || 0).toLocaleString()}`;
        if (mTau) mTau.textContent = `${solar.max_active_colony_light_lag_min} min`;

        this._drawSolarOrreryCanvas(solar);

        // CELSS, ISRU & Asteroid Mining Summary
        const celssSum = document.getElementById('solar-celss-summary');
        if (celssSum && celss) {
            const mOps = (solar.mining_operations || []).length;
            const mTons = Math.round(solar.annual_metals_mined_tons || 0).toLocaleString();
            celssSum.textContent = `Avg Closure: ${(celss.avg_loop_closure_efficiency * 100).toFixed(1)}% | EROI: ${celss.avg_offworld_eroi} | Asteroid Miners: ${mOps} (${mTons} t/yr) | ISRU Prop: ${celss.total_isru_propellant_tons}t`;
        }

        const colBox = document.getElementById('solar-colonies-box');
        if (colBox) {
            colBox.innerHTML = '';
            const cols = solar.colonies || [];
            if (cols.length === 0) {
                colBox.innerHTML = '<span style="color:#576982;font-size:11px;">No off-world colonies active yet. Unlock Rocketry or click "Commission Off-World Colony" in God Mode.</span>';
            } else {
                const habMap = {};
                const depMap = {};
                if (celss) {
                    (celss.habitats || []).forEach(h => { habMap[h.body_id] = h; });
                    (celss.isru_depots || []).forEach(d => { depMap[d.body_id] = d; });
                }
                const twMap = {};
                (solar.transfer_windows || []).forEach(tw => { twMap[tw.dest_id] = tw; });

                cols.forEach(c => {
                    const h = habMap[c.body_id] || {};
                    const d = depMap[c.body_id] || {};
                    const tw = twMap[c.body_id] || {};
                    const card = document.createElement('div');
                    card.className = 'statute-card';
                    card.style.borderLeftColor = (h.scarcity_index || 0) > 0.5 ? '#f43f5e' : '#34d399';
                    card.innerHTML = `
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span style="font-weight:700;color:#fff">${c.name}</span>
                            <span class="badge-pill badge-blue">${c.autonomy_stage.replace(/_/g, ' ')}</span>
                        </div>
                        <div style="font-size:10px;color:#8fa2bd;margin-top:2px;">
                            Pop: <b>${c.population.toLocaleString()}</b> | 2-Way τ: <b>${tw.two_way_light_lag_min || 0}m</b> | Δv: <b>${tw.effective_dv_kms || 0} km/s</b> | Sov Decay: <b>${c.sovereignty_decay}</b>
                        </div>
                        <div style="font-size:9px;color:#38bdf8;font-family:Consolas,monospace;margin-top:2px;">
                            CELSS: ${((h.loop_closure_efficiency || 0) * 100).toFixed(1)}% | EROI: ${h.eroi || 0} | Settlements: ${(c.settlements || []).length} | Prop: ${d.propellant_lh2_lox_tons || 0}t
                        </div>
                    `;
                    colBox.appendChild(card);
                });
            }
        }

        // Spacer Demographics & Labor
        const spBox = document.getElementById('solar-spacers-box');
        if (spBox && spacers) {
            spBox.innerHTML = '';
            const cohorts = spacers.cohorts || [];
            if (cohorts.length === 0) {
                spBox.innerHTML = '<span style="color:#576982;font-size:11px;">Awaiting off-world settler cohorts...</span>';
            } else {
                cohorts.forEach(sc => {
                    const card = document.createElement('div');
                    card.className = 'statute-card';
                    card.style.borderLeftColor = sc.labor_friction_index > 0.5 ? '#f59e0b' : '#a855f7';
                    card.innerHTML = `
                        <div style="display:flex;justify-content:space-between;font-size:10px;color:#fff;font-weight:700;">
                            <span>${sc.body_id.replace(/_/g, ' ').toUpperCase()} (${sc.gravity_g}g)</span>
                            <span style="color:#c084fc">Spacer ID: ${sc.spacer_identity_salience}</span>
                        </div>
                        <div style="font-size:9px;color:#cbd5e1;margin-top:2px;">
                            Native-Born: <b>${Math.round(sc.offworld_born_share * 100)}%</b> | Low-G Adapt: <b>${sc.low_g_adaptation_index}</b> | 1g Barrier: <b>${sc.homeworld_return_barrier}</b>
                        </div>
                        <div style="font-size:9px;color:#fbbf24;font-family:Consolas,monospace;margin-top:2px;">
                            Tele-Robo Share: ${Math.round(sc.telerobotic_labor_share * 100)}% | r>g Rent: ${sc.capital_share_r_gt_g} | Friction: ${sc.labor_friction_index}
                        </div>
                    `;
                    spBox.appendChild(card);
                });
            }
        }

        // Interplanetary Law, Pluralism & Kessler
        const lawSum = document.getElementById('solar-law-summary');
        if (lawSum && law) {
            lawSum.innerHTML = `Kessler Debris: <b style="color:${law.kessler_debris_index > 0.45 ? '#f43f5e' : '#34d399'}">${law.kessler_debris_index}</b> `
                + `(${law.kessler_liability_convention ? 'Strict Liability Active' : 'Unregulated'}) | `
                + `Forum-Shops: <b>${law.forum_shopping_count}</b> | Ultra Vires: <b style="color:#c084fc">${law.ultra_vires_ruling_count}</b> | Secessions: <b style="color:#f43f5e">${law.independence_count}</b>`;
        }

        // Batch 13C: Legal Pluralism & Stone Ecosystem Legal Standing
        const law13Box = document.getElementById('solar-law-13c-box');
        const l13 = law && law.legal_pluralism_13c;
        if (law13Box && l13) {
            const pc = l13.procedural_courts || {};
            const cd = l13.colonial_dualism || {};
            const es = l13.ecosystem_standing || {};
            law13Box.innerHTML =
                `Stone Ecosystem Standing (SAT): <b style="color:${es.standing_granted ? '#34d399' : '#f43f5e'}">${es.standing_granted ? 'GRANTED' : 'DENIED'}</b> ` +
                `(Guardianship: <b>${es.guardianship_active ? 'YES' : 'NO'}</b> · Injunction: <b>${es.injunction_power ? 'YES' : 'NO'}</b>)<br>` +
                `Procedural Courts: Qāḍī <b>${pc.qadi_autonomy ?? 0}</b> · Muḥtasib <b>${pc.muhtasib_market_oversight ?? 0}</b> · Maẓālim <b>${pc.mazalim_executive_equity ?? 0}</b><br>` +
                `Colonial Dualism: Bifurcation <b>${cd.bifurcation_index ?? 0}</b> · Repugnancy Overrides: <b style="color:#fbbf24">${cd.repugnancy_overrides ?? 0}</b>`;
        }

        const lawBox = document.getElementById('solar-law-box');
        if (lawBox && law) {
            lawBox.innerHTML = '';
            (law.body_regimes || []).forEach(r => {
                const js = r.jurisdiction_shares || {};
                const card = document.createElement('div');
                card.className = 'statute-card';
                card.style.borderLeftColor = r.independent ? '#f43f5e' : '#38bdf8';
                card.innerHTML = `
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-weight:700;color:#fff">${r.colony_name}</span>
                        <span class="badge-pill ${r.independent ? 'badge-amber' : 'badge-purple'}">${r.charter_type.replace(/_/g, ' ')}</span>
                    </div>
                    <div style="font-size:9px;color:#8fa2bd;margin-top:2px;">
                        Pluralism -> Terr: ${js.territorial_charter} | Corp: ${js.corporate_concession} | Pluri: ${js.plurinational_assembly} | Waqf: ${js.waqf_commons_trusteeship}
                    </div>
                    <div style="font-size:9px;color:#34d399;margin-top:2px;">
                        Secession Press: <b>${r.secession_pressure}</b> | Tariff: <b>${r.metropolitan_extraction_tax}</b> | Ultra Vires Strikes: <b>${r.ultra_vires_strikes}</b>
                    </div>
                `;
                lawBox.appendChild(card);
            });

            (law.recent_rulings || []).slice(-3).reverse().forEach(rul => {
                const rc = document.createElement('div');
                rc.className = 'statute-card constitutional';
                rc.innerHTML = `
                    <div style="font-size:9px;color:#f0abfc;font-weight:700;">[Y${rul.year}] ${rul.case_id} on ${rul.colony_name} (${rul.solver})</div>
                    <div style="font-size:9px;color:#cbd5e1;">${rul.doctrine}</div>
                `;
                lawBox.appendChild(rc);
            });
        }
    }

    _drawSolarOrreryCanvas(solar) {
        if (!this.orreryCanvas || !solar.bodies) return;
        const ctx = this.orreryCanvas.getContext('2d');
        const w = this.orreryCanvas.width;
        const h = this.orreryCanvas.height;
        const cx = w / 2;
        const cy = h / 2;

        ctx.fillStyle = '#050811';
        ctx.fillRect(0, 0, w, h);

        // Power-law radial compression r_px = scale * (r_au ^ 0.44) so 0.4 AU to 10 AU fits cleanly
        const maxR = Math.min(w, h) * 0.45;
        const mapRadius = (rAu) => maxR * Math.pow(Math.max(0.05, rAu) / 10.2, 0.44);

        const colonizedSet = new Set((solar.colonies || []).map(c => c.body_id));
        const bodyCoords = {};

        // Draw primary heliocentric orbital rings
        solar.bodies.forEach(b => {
            if (b.parent_id) return;
            const rPx = mapRadius(b.heliocentric_r_au);
            ctx.beginPath();
            ctx.arc(cx, cy, rPx, 0, 2 * Math.PI);
            ctx.strokeStyle = b.body_class === 'asteroid_belt' ? 'rgba(148, 163, 184, 0.32)' : 'rgba(56, 189, 248, 0.16)';
            ctx.setLineDash(b.body_class === 'asteroid_belt' ? [3, 3] : []);
            ctx.lineWidth = 1.0;
            ctx.stroke();
            ctx.setLineDash([]);
        });

        // Draw Host Star
        ctx.beginPath();
        ctx.arc(cx, cy, 7, 0, 2 * Math.PI);
        ctx.fillStyle = '#fbbf24';
        ctx.fill();

        // Compute screen positions for all bodies
        solar.bodies.forEach(b => {
            if (!b.parent_id) {
                const rPx = mapRadius(b.heliocentric_r_au);
                const ang = Math.atan2(b.y_au, b.x_au);
                bodyCoords[b.body_id] = { x: cx + rPx * Math.cos(ang), y: cy + rPx * Math.sin(ang), b };
            }
        });
        solar.bodies.forEach(b => {
            if (b.parent_id && bodyCoords[b.parent_id]) {
                if (b.body_class === 'lagrange_hub') {
                    const rPx = mapRadius(b.heliocentric_r_au);
                    const ang = Math.atan2(b.y_au, b.x_au);
                    bodyCoords[b.body_id] = { x: cx + rPx * Math.cos(ang), y: cy + rPx * Math.sin(ang), b };
                } else {
                    const p = bodyCoords[b.parent_id];
                    const moonOffset = b.body_id === 'low_orbit_ring' ? 7 : 12;
                    bodyCoords[b.body_id] = {
                        x: p.x + moonOffset * Math.cos(b.phase_rad),
                        y: p.y + moonOffset * Math.sin(b.phase_rad),
                        b
                    };
                }
            }
        });

        // Draw open transfer arcs from Homeworld
        const homePos = bodyCoords['homeworld'];
        if (homePos) {
            (solar.transfer_windows || []).forEach(tw => {
                const destPos = bodyCoords[tw.dest_id];
                if (!destPos || (!tw.is_window_open && !colonizedSet.has(tw.dest_id))) return;
                ctx.beginPath();
                ctx.moveTo(homePos.x, homePos.y);
                const mx = (homePos.x + destPos.x) / 2 + (cy - (homePos.y + destPos.y) / 2) * 0.18;
                const my = (homePos.y + destPos.y) / 2 - (cx - (homePos.x + destPos.x) / 2) * 0.18;
                ctx.quadraticCurveTo(mx, my, destPos.x, destPos.y);
                ctx.strokeStyle = colonizedSet.has(tw.dest_id) ? 'rgba(52, 211, 153, 0.55)' : 'rgba(56, 189, 248, 0.22)';
                ctx.lineWidth = colonizedSet.has(tw.dest_id) ? 1.4 : 0.8;
                ctx.stroke();
            });
        }

        // Draw celestial bodies
        Object.values(bodyCoords).forEach(({ x, y, b }) => {
            const isCol = colonizedSet.has(b.body_id) || b.body_id === 'homeworld';
            let rad = 3.2;
            let col = '#94a3b8';
            if (b.body_id === 'homeworld') { rad = 5.2; col = '#38bdf8'; }
            else if (b.body_class === 'gas_giant' || b.body_class === 'ice_giant') { rad = 5.5; col = '#f59e0b'; }
            else if (b.body_class === 'terrestrial') { rad = 4.0; col = '#f87171'; }
            else if (b.body_class === 'lagrange_hub' || b.body_class === 'orbital_hub') { rad = 2.6; col = '#c084fc'; }

            ctx.beginPath();
            ctx.arc(x, y, rad, 0, 2 * Math.PI);
            ctx.fillStyle = col;
            ctx.fill();

            if (isCol) {
                ctx.beginPath();
                ctx.arc(x, y, rad + 2.5, 0, 2 * Math.PI);
                ctx.strokeStyle = '#34d399';
                ctx.lineWidth = 1.2;
                ctx.stroke();
            }

            if (!b.parent_id || isCol) {
                ctx.fillStyle = isCol ? '#e6edf8' : '#64748b';
                ctx.font = '8px Consolas, monospace';
                ctx.fillText(b.name.split(' ')[0], x + 5, y + 3);
            }
        });
    }

    // -------------------------------------------------------------------------
    // Phase B: Fullscreen Toggleable Paradigm-Shifting Treatise Tree Modal
    // Reads strictly from backend `orgs_and_geniuses.treatise_tree` (SSOT).
    // -------------------------------------------------------------------------
    _bindParadigmTreeEvents() {
        document.addEventListener('selectionchange', () => {
            if (!this._selectionRefreshPending) return;
            const sel = window.getSelection && window.getSelection();
            if (!sel || sel.isCollapsed) {
                this._selectionRefreshPending = false;
                if (window.app && window.app.currentState) {
                    this.updateEmergenceTab(window.app.currentState);
                    this.updateCourtsTab(window.app.currentState);
                }
            }
        });

        const openBtn = document.getElementById('btn-open-paradigm-tree');
        const closeBtn = document.getElementById('btn-close-paradigm-tree');
        const modal = document.getElementById('paradigm-tree-modal');
        const canvas = document.getElementById('paradigm-tree-canvas');
        const refreshBtn = document.getElementById('ptree-refresh-btn');
        const resetBtn = document.getElementById('ptree-reset-view');
        const domSel = document.getElementById('ptree-domain-filter');
        const chkInf = document.getElementById('ptree-edge-influence');
        const chkSyn = document.getElementById('ptree-edge-synthesis');
        const chkRup = document.getElementById('ptree-edge-rupture');

        if (openBtn) openBtn.addEventListener('click', () => this.openParadigmTree());
        if (closeBtn) closeBtn.addEventListener('click', () => this.closeParadigmTree());
        if (modal) {
            document.addEventListener('keydown', (e) => {
                if (e.key === 'Escape' && this._ptree.open) this.closeParadigmTree();
            });
            window.addEventListener('resize', () => {
                if (this._ptree.open) this._drawParadigmTree();
            });
        }
        if (refreshBtn) refreshBtn.addEventListener('click', () => this._fetchParadigmTree());
        if (resetBtn) {
            resetBtn.addEventListener('click', () => {
                this._ptree.camX = 0;
                this._ptree.camY = 0;
                this._ptree.zoom = 1;
                this._drawParadigmTree();
            });
        }
        if (domSel) {
            domSel.addEventListener('change', (e) => {
                this._ptree.domainFilter = e.target.value || 'all';
                this._drawParadigmTree();
            });
        }
        if (chkInf) chkInf.addEventListener('change', (e) => { this._ptree.showInfluence = e.target.checked; this._drawParadigmTree(); });
        if (chkSyn) chkSyn.addEventListener('change', (e) => { this._ptree.showSynthesis = e.target.checked; this._drawParadigmTree(); });
        if (chkRup) chkRup.addEventListener('change', (e) => { this._ptree.showRupture = e.target.checked; this._drawParadigmTree(); });

        if (canvas) {
            canvas.addEventListener('mousedown', (e) => {
                this._ptree.dragging = true;
                this._ptree.dragMoved = false;
                this._ptree.dragStartX = e.clientX;
                this._ptree.dragStartY = e.clientY;
                this._ptree.camStartX = this._ptree.camX;
                this._ptree.camStartY = this._ptree.camY;
            });
            window.addEventListener('mousemove', (e) => {
                if (!this._ptree.dragging || !this._ptree.open) return;
                const dx = e.clientX - this._ptree.dragStartX;
                const dy = e.clientY - this._ptree.dragStartY;
                if (Math.hypot(dx, dy) > 4) this._ptree.dragMoved = true;
                this._ptree.camX = this._ptree.camStartX + dx;
                this._ptree.camY = this._ptree.camStartY + dy;
                this._drawParadigmTree();
            });
            window.addEventListener('mouseup', (e) => {
                if (!this._ptree.dragging) return;
                this._ptree.dragging = false;
                if (!this._ptree.dragMoved && this._ptree.open) {
                    const rect = canvas.getBoundingClientRect();
                    const mx = e.clientX - rect.left;
                    const my = e.clientY - rect.top;
                    const hit = this._ptree.layoutNodes.find(n => Math.hypot(mx - n.sx, my - n.sy) <= n.r + 7);
                    if (hit) {
                        this._ptree.selectedId = hit.node.agent_id;
                        this._renderParadigmInspector(hit.node);
                        this._drawParadigmTree();
                    }
                }
            });
            canvas.addEventListener('wheel', (e) => {
                if (!this._ptree.open) return;
                e.preventDefault();
                const factor = e.deltaY < 0 ? 1.12 : 0.89;
                this._ptree.zoom = Math.max(0.4, Math.min(3.5, this._ptree.zoom * factor));
                this._drawParadigmTree();
            }, { passive: false });
        }
    }

    openParadigmTree() {
        const modal = document.getElementById('paradigm-tree-modal');
        if (!modal) return;
        modal.style.display = 'flex';
        this._ptree.open = true;
        const cached = window.app && window.app.currentState && window.app.currentState.orgs_and_geniuses;
        if (cached && cached.treatise_tree) {
            this._ptree.data = cached.treatise_tree;
            this._syncParadigmTreeDomains();
            this._drawParadigmTree();
        } else {
            this._fetchParadigmTree();
        }
    }

    closeParadigmTree() {
        const modal = document.getElementById('paradigm-tree-modal');
        if (modal) modal.style.display = 'none';
        this._ptree.open = false;
    }

    _fetchParadigmTree() {
        fetch('/api/orgs_geniuses')
            .then(r => r.json())
            .then(og => {
                if (og && og.treatise_tree) {
                    this._ptree.data = og.treatise_tree;
                    this._syncParadigmTreeDomains();
                    this._drawParadigmTree();
                }
            })
            .catch(() => {});
    }

    _syncParadigmTreeDomains() {
        const domSel = document.getElementById('ptree-domain-filter');
        if (!domSel || !this._ptree.data) return;
        const domains = Array.from(new Set((this._ptree.data.nodes || []).map(n => n.domain))).sort();
        const prev = this._ptree.domainFilter;
        const sig = domains.join('|');
        if (domSel.dataset.sig === sig) return;
        domSel.dataset.sig = sig;
        domSel.innerHTML = '<option value="all">All Domains</option>';
        domains.forEach(d => {
            const opt = document.createElement('option');
            opt.value = d;
            opt.textContent = d.replace(/_/g, ' ');
            domSel.appendChild(opt);
        });
        domSel.value = domains.includes(prev) ? prev : 'all';
    }

    _domainColor(domain) {
        const palette = {
            political_economist: '#38bdf8',
            macroeconomist: '#2dd4bf',
            constitutional_jurist: '#c084fc',
            physicist: '#fbbf24',
            cultural_polymath: '#f472b6',
            systems_theorist: '#34d399',
        };
        if (palette[domain]) return palette[domain];
        let h = 0;
        for (let i = 0; i < (domain || '').length; i++) h = (h * 31 + domain.charCodeAt(i)) % 360;
        return `hsl(${h}, 72%, 65%)`;
    }

    _drawParadigmTree() {
        const canvas = document.getElementById('paradigm-tree-canvas');
        const badge = document.getElementById('ptree-stats-badge');
        if (!canvas || !this._ptree.data) return;
        const rect = canvas.getBoundingClientRect();
        const w = Math.max(300, Math.floor(rect.width));
        const h = Math.max(240, Math.floor(rect.height));
        const dpr = Math.min(2, window.devicePixelRatio || 1);
        canvas.width = w * dpr;
        canvas.height = h * dpr;
        const ctx = canvas.getContext('2d');
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, w, h);

        const allNodes = this._ptree.data.nodes || [];
        const allEdges = this._ptree.data.edges || [];
        const nodes = this._ptree.domainFilter === 'all'
            ? allNodes
            : allNodes.filter(n => n.domain === this._ptree.domainFilter);
        const nodeIds = new Set(nodes.map(n => n.agent_id));
        const edges = allEdges.filter(e => {
            if (!nodeIds.has(e.from) || !nodeIds.has(e.to)) return false;
            if (e.relation === 'influencedBy' && !this._ptree.showInfluence) return false;
            if (e.relation === 'synthesizedFrom' && !this._ptree.showSynthesis) return false;
            if (e.relation === 'refutedBy' && !this._ptree.showRupture) return false;
            return true;
        });

        if (badge) badge.textContent = `${nodes.length} Treatises · ${edges.length} Links`;
        if (nodes.length === 0) {
            this._ptree.layoutNodes = [];
            ctx.fillStyle = '#64748b';
            ctx.font = '13px sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText('No paradigm-shifting treatises yet. Advance time or trigger a Genius in God Mode.', w / 2, h / 2);
            return;
        }

        const years = nodes.map(n => (n.breakthrough_year !== null && n.breakthrough_year !== undefined) ? n.breakthrough_year : 0);
        const minY = Math.min(...years);
        const maxY = Math.max(minY + 100, Math.max(...years));
        const domains = Array.from(new Set(nodes.map(n => n.domain))).sort();
        const padL = 135, padR = 60, padT = 52, padB = 46;
        const innerW = Math.max(200, w - padL - padR);
        const innerH = Math.max(160, h - padT - padB);
        const laneH = innerH / Math.max(1, domains.length);

        const toScreen = (bx, by) => ({
            x: (bx - w / 2) * this._ptree.zoom + w / 2 + this._ptree.camX,
            y: (by - h / 2) * this._ptree.zoom + h / 2 + this._ptree.camY,
        });

        // Domain lanes & labels
        domains.forEach((dom, idx) => {
            const ly = padT + idx * laneH;
            const pTop = toScreen(padL, ly);
            ctx.strokeStyle = 'rgba(51, 65, 85, 0.35)';
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(0, pTop.y);
            ctx.lineTo(w, pTop.y);
            ctx.stroke();

            ctx.fillStyle = this._domainColor(dom);
            ctx.font = '10px Consolas, monospace';
            ctx.textAlign = 'left';
            ctx.fillText(dom.replace(/_/g, ' ').toUpperCase(), 12, pTop.y + Math.max(14, (laneH * this._ptree.zoom) / 2));
        });

        // Time axis ticks
        ctx.fillStyle = '#64748b';
        ctx.font = '10px Consolas, monospace';
        ctx.textAlign = 'center';
        for (let t = 0; t <= 5; t++) {
            const yr = minY + ((maxY - minY) * t) / 5;
            const bx = padL + (innerW * t) / 5;
            const pt = toScreen(bx, h - 18);
            ctx.fillText(`Y${Math.round(yr)}`, pt.x, h - 12);
        }

        // Compute node positions with light vertical jitter inside lane to reduce overlap
        const byId = {};
        this._ptree.layoutNodes = nodes.map((node, i) => {
            const yr = (node.breakthrough_year !== null && node.breakthrough_year !== undefined) ? node.breakthrough_year : minY;
            const tx = (yr - minY) / Math.max(1, maxY - minY);
            const laneIdx = Math.max(0, domains.indexOf(node.domain));
            const jitter = ((i % 3) - 1) * Math.min(20, laneH * 0.24);
            const bx = padL + tx * innerW;
            const by = padT + (laneIdx + 0.5) * laneH + jitter;
            const p = toScreen(bx, by);
            const disciples = (node.disciples_orgs || []).length;
            const r = Math.min(20, 8 + disciples * 1.8) * Math.min(1.4, Math.max(0.75, this._ptree.zoom));
            const entry = { node, sx: p.x, sy: p.y, r, color: this._domainColor(node.domain) };
            byId[node.agent_id] = entry;
            return entry;
        });

        // Draw directed curved edges
        edges.forEach(e => {
            const src = byId[e.from];
            const dst = byId[e.to];
            if (!src || !dst) return;
            const isActive = this._ptree.selectedId && (e.from === this._ptree.selectedId || e.to === this._ptree.selectedId);
            ctx.save();
            const color = e.relation === 'synthesizedFrom' ? '#a78bfa' : (e.relation === 'refutedBy' ? '#fb7185' : '#38bdf8');
            ctx.strokeStyle = color;
            ctx.globalAlpha = isActive ? 0.95 : (this._ptree.selectedId ? 0.2 : 0.6);
            ctx.lineWidth = isActive ? 2.4 : 1.4;
            if (e.relation === 'synthesizedFrom') ctx.setLineDash([5, 4]);
            const cx = (src.sx + dst.sx) / 2;
            const cy = (src.sy + dst.sy) / 2 - Math.min(40, Math.abs(dst.sx - src.sx) * 0.14);
            ctx.beginPath();
            ctx.moveTo(src.sx, src.sy);
            ctx.quadraticCurveTo(cx, cy, dst.sx, dst.sy);
            ctx.stroke();

            // Arrowhead near target
            const ang = Math.atan2(dst.sy - cy, dst.sx - cx);
            const ax = dst.sx - Math.cos(ang) * (dst.r + 3);
            const ay = dst.sy - Math.sin(ang) * (dst.r + 3);
            ctx.setLineDash([]);
            ctx.fillStyle = color;
            ctx.beginPath();
            ctx.moveTo(ax, ay);
            ctx.lineTo(ax - Math.cos(ang - 0.45) * 7, ay - Math.sin(ang - 0.45) * 7);
            ctx.lineTo(ax - Math.cos(ang + 0.45) * 7, ay - Math.sin(ang + 0.45) * 7);
            ctx.closePath();
            ctx.fill();
            ctx.restore();
        });

        // Draw treatise nodes
        this._ptree.layoutNodes.forEach(({ node, sx, sy, r, color }) => {
            const isSel = node.agent_id === this._ptree.selectedId;
            ctx.beginPath();
            ctx.arc(sx, sy, r, 0, Math.PI * 2);
            ctx.fillStyle = node.breakthrough_triggered ? color : '#334155';
            ctx.globalAlpha = node.breakthrough_triggered ? 0.9 : 0.65;
            ctx.fill();
            ctx.globalAlpha = 1;
            ctx.lineWidth = isSel ? 3 : 1.4;
            ctx.strokeStyle = isSel ? '#ffffff' : '#0f172a';
            ctx.stroke();

            ctx.fillStyle = '#e2e8f0';
            ctx.font = '10px sans-serif';
            ctx.textAlign = 'center';
            const shortName = (node.name || '').split(' ').slice(-1)[0];
            const yrTag = node.breakthrough_year !== null && node.breakthrough_year !== undefined ? ` Y${Math.round(node.breakthrough_year)}` : '';
            ctx.fillText(`${shortName}${yrTag}`, sx, sy + r + 12);
        });
    }

    _renderParadigmInspector(node) {
        const box = document.getElementById('ptree-inspector');
        if (!box || !node || !this._ptree.data) return;
        const wc = node.work_content || {};
        const nodesById = {};
        (this._ptree.data.nodes || []).forEach(n => { nodesById[n.agent_id] = n; });
        const edges = this._ptree.data.edges || [];
        const incoming = edges.filter(e => e.to === node.agent_id);
        const outgoing = edges.filter(e => e.from === node.agent_id);

        const edgeListHtml = (list, dir) => {
            if (!list.length) return '<div style="color:#64748b;font-size:10px;">None</div>';
            return list.map(e => {
                const other = nodesById[dir === 'in' ? e.from : e.to];
                const label = other ? `${other.name} (${other.breakthrough_year != null ? 'Y' + Math.round(other.breakthrough_year) : 'active'})` : (dir === 'in' ? e.from : e.to);
                const col = e.relation === 'synthesizedFrom' ? '#a78bfa' : (e.relation === 'refutedBy' ? '#fb7185' : '#38bdf8');
                return `<div data-jump-id="${other ? other.agent_id : ''}" style="cursor:pointer;font-size:10px;padding:3px 5px;margin-top:3px;border-left:2px solid ${col};background:#0f172a;border-radius:0 3px 3px 0;">
                    <span style="color:${col};font-family:Consolas,monospace;">${e.relation} (${e.weight})</span><br>${label}
                </div>`;
            }).join('');
        };

        box.innerHTML = `
            <div style="font-size:13px;font-weight:700;color:#f0abfc;">${node.name}</div>
            <div style="font-size:10px;color:#94a3b8;margin-bottom:6px;">${node.domain_title || node.domain} · ${node.breakthrough_year != null ? 'Year ' + Math.round(node.breakthrough_year) : 'Formulating'}</div>
            <div style="font-size:11px;color:#f8fafc;font-weight:600;margin-bottom:8px;line-height:1.35;">${node.treatise_title}</div>
            ${wc.thesis ? `<div style="font-size:10px;color:#cbd5e1;background:#050811;border:1px solid #1e293b;border-radius:4px;padding:7px;margin-bottom:8px;line-height:1.45;">"${wc.thesis}…"</div>` : ''}
            ${wc.corpus_source ? `<div style="font-size:9.5px;color:#94a3b8;font-style:italic;margin-bottom:6px;">Source: ${wc.corpus_source}</div>` : ''}
            ${wc.world_effect ? `<div style="font-size:9.5px;color:#34d399;font-family:Consolas,monospace;margin-bottom:8px;">Effect: ${wc.world_effect}</div>` : ''}
            <div style="font-size:10px;color:#cbd5e1;margin-bottom:10px;">
                Disciples: <b>${(node.disciples_orgs || []).length}</b> orgs · Resisted: <b>${(node.resisted_orgs || []).length}</b> orgs
                ${node.unlocked_mechanism ? `<br>Mechanism: <b style="color:#38bdf8">${node.unlocked_mechanism}</b>` : ''}
            </div>
            <div style="font-size:10px;font-weight:700;color:#e2e8f0;margin-top:8px;">Incoming Lineage (${incoming.length})</div>
            ${edgeListHtml(incoming, 'in')}
            <div style="font-size:10px;font-weight:700;color:#e2e8f0;margin-top:10px;">Outgoing Influence (${outgoing.length})</div>
            ${edgeListHtml(outgoing, 'out')}
        `;
        box.querySelectorAll('[data-jump-id]').forEach(el => {
            el.addEventListener('click', () => {
                const jid = el.getAttribute('data-jump-id');
                if (jid && nodesById[jid]) {
                    this._ptree.selectedId = jid;
                    this._renderParadigmInspector(nodesById[jid]);
                    this._drawParadigmTree();
                }
            });
        });
    }

    // -------------------------------------------------------------------------
    // Batch 15C: Fullscreen True Branching Technology Tree Modal
    // Reads strictly from backend `tech_dag` (`nodes`, `tree_edges`, `bridge_edges`).
    // -------------------------------------------------------------------------
    _techBranchColor(branch) {
        return ({
            energy: '#f59e0b',
            bio: '#10b981',
            comp: '#06b6d4',
            mats: '#ec4899',
            space: '#8b5cf6',
        })[branch] || '#94a3b8';
    }

    _forkColor(fork) {
        return ({
            distributed_autonomy: '#38bdf8',
            centralized_scale: '#fb7185',
            bio_regenerative: '#34d399',
            balanced: '#94a3b8',
        })[fork] || '#94a3b8';
    }

    _bindTechTreeEvents() {
        const openBtn = document.getElementById('btn-open-tech-tree');
        const closeBtn = document.getElementById('btn-close-tech-tree');
        const canvas = document.getElementById('tech-tree-canvas');
        const refreshBtn = document.getElementById('ttree-refresh-btn');
        const resetBtn = document.getElementById('ttree-reset-view');
        const brSel = document.getElementById('ttree-branch-filter');
        const cLimbs = document.getElementById('ttree-show-limbs');
        const cBridges = document.getElementById('ttree-show-bridges');
        const cForks = document.getElementById('ttree-show-forks');
        const cHeat = document.getElementById('ttree-show-heat');

        if (openBtn) openBtn.addEventListener('click', () => this.openTechTree());
        if (closeBtn) closeBtn.addEventListener('click', () => this.closeTechTree());
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this._ttree.open) this.closeTechTree();
        });
        window.addEventListener('resize', () => {
            if (this._ttree.open) this._drawTechTree();
        });
        if (refreshBtn) refreshBtn.addEventListener('click', () => this._fetchTechTree());
        if (resetBtn) {
            resetBtn.addEventListener('click', () => {
                this._ttree.camX = 0; this._ttree.camY = 0; this._ttree.zoom = 1;
                this._drawTechTree();
            });
        }
        if (brSel) brSel.addEventListener('change', (e) => { this._ttree.branchFilter = e.target.value || 'all'; this._drawTechTree(); });
        if (cLimbs) cLimbs.addEventListener('change', (e) => { this._ttree.showLimbs = e.target.checked; this._drawTechTree(); });
        if (cBridges) cBridges.addEventListener('change', (e) => { this._ttree.showBridges = e.target.checked; this._drawTechTree(); });
        if (cForks) cForks.addEventListener('change', (e) => { this._ttree.showForks = e.target.checked; this._drawTechTree(); });
        if (cHeat) cHeat.addEventListener('change', (e) => { this._ttree.showHeat = e.target.checked; this._drawTechTree(); });

        if (canvas) {
            canvas.addEventListener('mousedown', (e) => {
                this._ttree.dragging = true;
                this._ttree.dragMoved = false;
                this._ttree.dragStartX = e.clientX;
                this._ttree.dragStartY = e.clientY;
                this._ttree.camStartX = this._ttree.camX;
                this._ttree.camStartY = this._ttree.camY;
            });
            window.addEventListener('mousemove', (e) => {
                if (!this._ttree.dragging || !this._ttree.open) return;
                const dx = e.clientX - this._ttree.dragStartX;
                const dy = e.clientY - this._ttree.dragStartY;
                if (Math.hypot(dx, dy) > 4) this._ttree.dragMoved = true;
                this._ttree.camX = this._ttree.camStartX + dx;
                this._ttree.camY = this._ttree.camStartY + dy;
                this._drawTechTree();
            });
            window.addEventListener('mouseup', (e) => {
                if (!this._ttree.dragging) return;
                this._ttree.dragging = false;
                if (!this._ttree.dragMoved && this._ttree.open) {
                    const rect = canvas.getBoundingClientRect();
                    const mx = e.clientX - rect.left;
                    const my = e.clientY - rect.top;
                    const hit = this._ttree.layoutNodes.find(n => Math.hypot(mx - n.sx, my - n.sy) <= n.r + 8);
                    if (hit) {
                        this._ttree.selectedId = hit.node.id;
                        this._renderTechInspector(hit.node);
                        this._drawTechTree();
                    }
                }
            });
            canvas.addEventListener('wheel', (e) => {
                if (!this._ttree.open) return;
                e.preventDefault();
                const rect = canvas.getBoundingClientRect();
                const mx = e.clientX - rect.left;
                const my = e.clientY - rect.top;
                const w = rect.width || 1;
                const h = rect.height || 1;
                const oldZ = this._ttree.zoom;
                const factor = e.deltaY < 0 ? 1.14 : 0.88;
                const newZ = Math.max(0.45, Math.min(3.5, oldZ * factor));
                // Zoom smoothly around the cursor position
                const wx = (mx - w / 2 - this._ttree.camX) / oldZ;
                const wy = (my - h / 2 - this._ttree.camY) / oldZ;
                this._ttree.zoom = newZ;
                this._ttree.camX = mx - w / 2 - wx * newZ;
                this._ttree.camY = my - h / 2 - wy * newZ;
                this._drawTechTree();
            }, { passive: false });
        }
    }

    openTechTree() {
        const modal = document.getElementById('tech-tree-modal');
        if (!modal) return;
        modal.style.display = 'flex';
        this._ttree.open = true;
        const cached = window.app && window.app.currentState && window.app.currentState.tech_dag;
        if (cached && Array.isArray(cached.nodes)) {
            this._ttree.data = cached;
            this._drawTechTree();
        } else {
            this._fetchTechTree();
        }
    }

    closeTechTree() {
        const modal = document.getElementById('tech-tree-modal');
        if (modal) modal.style.display = 'none';
        this._ttree.open = false;
    }

    _fetchTechTree() {
        fetch('/api/tech_dag')
            .then(r => r.json())
            .then(dag => {
                if (dag && Array.isArray(dag.nodes)) {
                    this._ttree.data = dag;
                    this._drawTechTree();
                }
            })
            .catch(() => {});
    }

    _drawTechTree() {
        const canvas = document.getElementById('tech-tree-canvas');
        const badge = document.getElementById('ttree-stats-badge');
        if (!canvas || !this._ttree.data) return;
        const wrap = canvas.parentElement || canvas;
        const rect = wrap.getBoundingClientRect();
        const w = Math.max(320, Math.floor(rect.width));
        const h = Math.max(260, Math.floor(rect.height));
        const dpr = Math.min(2, window.devicePixelRatio || 1);
        const bw = Math.floor(w * dpr);
        const bh = Math.floor(h * dpr);
        if (canvas.width !== bw || canvas.height !== bh) {
            canvas.width = bw;
            canvas.height = bh;
        }
        const ctx = canvas.getContext('2d');
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, w, h);

        const allNodes = this._ttree.data.nodes || [];
        const nodes = this._ttree.branchFilter === 'all'
            ? allNodes
            : allNodes.filter(n => n.branch === this._ttree.branchFilter);
        const nodeIds = new Set(nodes.map(n => n.id));
        const treeEdges = (this._ttree.data.tree_edges || []).filter(e => nodeIds.has(e.from) && nodeIds.has(e.to));
        const bridgeEdges = (this._ttree.data.bridge_edges || []).filter(e => nodeIds.has(e.from) && nodeIds.has(e.to));
        const unlockedN = nodes.filter(n => n.status === 'unlocked').length;
        if (badge) badge.textContent = `${unlockedN} / ${nodes.length} Unlocked · ${treeEdges.length} Limbs · ${bridgeEdges.length} Bridges`;

        const branches = this._ttree.branchFilter === 'all' ? ['energy', 'bio', 'comp', 'mats', 'space'] : [this._ttree.branchFilter];
        const maxTier = Math.max(6, ...nodes.map(n => Number(n.tier || 0)));
        const padL = 115, padR = 80, padT = 46, padB = 40;
        const innerW = Math.max(920, (w - padL - padR) * 1.45);
        const innerH = Math.max(460, (h - padT - padB) * 1.25);
        const laneH = innerH / Math.max(1, branches.length);

        const toScreen = (bx, by) => ({
            x: (bx - w / 2) * this._ttree.zoom + w / 2 + this._ttree.camX,
            y: (by - h / 2) * this._ttree.zoom + h / 2 + this._ttree.camY,
        });

        // Draw branch lanes & tier guides (T0..T6)
        branches.forEach((br, idx) => {
            const ly = padT + idx * laneH;
            const pt = toScreen(padL, ly);
            ctx.strokeStyle = 'rgba(51,65,85,0.32)';
            ctx.lineWidth = 1;
            ctx.beginPath(); ctx.moveTo(0, pt.y); ctx.lineTo(w, pt.y); ctx.stroke();
            ctx.fillStyle = this._techBranchColor(br);
            ctx.font = 'bold 10px Consolas, monospace';
            ctx.textAlign = 'left';
            ctx.fillText(br.toUpperCase(), 14, pt.y + Math.max(14, (laneH * this._ttree.zoom) / 2));
        });
        for (let t = 0; t <= maxTier; t++) {
            const bx = padL + (innerW * t) / Math.max(1, maxTier);
            const pt = toScreen(bx, h - 18);
            ctx.fillStyle = '#64748b';
            ctx.font = '10px Consolas, monospace';
            ctx.textAlign = 'center';
            ctx.fillText(`T${t}`, pt.x, h - 10);
        }

        // Pack nodes inside each (branch, tier) cell in a clean multi-column grid (206-node safe!)
        const buckets = {};
        nodes.forEach(n => {
            const key = `${n.branch}:${n.tier}`;
            (buckets[key] = buckets[key] || []).push(n);
        });
        const byId = {};
        const layout = [];
        const activeBn = this._ttree.data.active_bottlenecks || {};
        const cellW = innerW / Math.max(1, maxTier);
        nodes.forEach(n => {
            const list = buckets[`${n.branch}:${n.tier}`] || [n];
            const idxIn = list.indexOf(n);
            const count = list.length;
            const cols = count > 8 ? 3 : (count > 4 ? 2 : 1);
            const rows = Math.ceil(count / cols);
            const colI = idxIn % cols;
            const rowI = Math.floor(idxIn / cols);
            const laneIdx = Math.max(0, branches.indexOf(n.branch));
            const fracX = cols === 1 ? 0 : ((colI / (cols - 1)) - 0.5) * Math.min(0.62, cols * 0.22);
            const fracY = rows === 1 ? 0.5 : (0.14 + (0.72 * rowI) / Math.max(1, rows - 1));
            const bx = padL + (Math.min(maxTier, Math.max(0, n.tier)) / Math.max(1, maxTier)) * innerW + fracX * cellW;
            const by = padT + (laneIdx + fracY) * laneH;
            const p = toScreen(bx, by);
            const baseR = count > 8 ? 7.5 : (n.kind === 'principle' ? 10.5 : 9.2);
            const r = baseR * Math.min(1.4, Math.max(0.65, this._ttree.zoom));
            const maxBn = Math.max(0, ...(n.bottleneck_tags || []).map(tag => Number(activeBn[tag] || 0)));
            const entry = { node: n, sx: p.x, sy: p.y, r, color: this._techBranchColor(n.branch), maxBn };
            byId[n.id] = entry;
            layout.push(entry);
        });
        this._ttree.layoutNodes = layout;

        const drawEdge = (e, isBridge) => {
            const src = byId[e.from], dst = byId[e.to];
            if (!src || !dst) return;
            const active = this._ttree.selectedId && (e.from === this._ttree.selectedId || e.to === this._ttree.selectedId);
            const bothUnlocked = src.node.status === 'unlocked' && dst.node.status === 'unlocked';
            ctx.save();
            ctx.strokeStyle = isBridge ? '#c084fc' : (bothUnlocked ? src.color : '#475569');
            ctx.globalAlpha = active ? 0.96 : (this._ttree.selectedId ? 0.16 : (isBridge ? 0.42 : (bothUnlocked ? 0.85 : 0.45)));
            ctx.lineWidth = active ? 2.8 : (isBridge ? 1.2 : (bothUnlocked ? 2.2 : 1.4));
            if (isBridge) ctx.setLineDash([4, 4]);
            const mx = (src.sx + dst.sx) / 2;
            const cy = isBridge ? ((src.sy + dst.sy) / 2 - 22) : src.sy;
            ctx.beginPath();
            ctx.moveTo(src.sx, src.sy);
            ctx.bezierCurveTo(mx, cy, mx, dst.sy, dst.sx, dst.sy);
            ctx.stroke();
            ctx.restore();
        };

        if (this._ttree.showBridges) bridgeEdges.forEach(e => drawEdge(e, true));
        if (this._ttree.showLimbs) treeEdges.forEach(e => drawEdge(e, false));

        // Draw nodes (Diamond for Principle, Circle for Artifact)
        layout.forEach(({ node, sx, sy, r, color, maxBn }) => {
            const isSel = node.id === this._ttree.selectedId;
            const fill = node.status === 'unlocked' ? color : (node.status === 'frontier' ? '#1e293b' : '#0f172a');
            ctx.save();
            if (this._ttree.showHeat && maxBn > 0.20) {
                ctx.beginPath();
                ctx.arc(sx, sy, r + 6, 0, Math.PI * 2);
                ctx.fillStyle = `rgba(251, 113, 133, ${Math.min(0.45, maxBn * 0.5)})`;
                ctx.fill();
            }
            if ((node.dual_use_risk || 0) >= 0.70 && node.status === 'unlocked') {
                ctx.beginPath();
                ctx.arc(sx, sy, r + 4, 0, Math.PI * 2);
                ctx.strokeStyle = 'rgba(251, 113, 133, 0.75)';
                ctx.lineWidth = 1.4;
                ctx.stroke();
            }
            ctx.beginPath();
            if (node.kind === 'principle') {
                ctx.moveTo(sx, sy - r); ctx.lineTo(sx + r, sy); ctx.lineTo(sx, sy + r); ctx.lineTo(sx - r, sy); ctx.closePath();
            } else {
                ctx.arc(sx, sy, r, 0, Math.PI * 2);
            }
            ctx.fillStyle = fill;
            ctx.fill();
            const strokeCol = isSel ? '#ffffff' : (
                this._ttree.showForks && node.doctrine_fork && node.doctrine_fork !== 'balanced'
                    ? this._forkColor(node.doctrine_fork)
                    : (node.status === 'frontier' ? '#fbbf24' : (node.status === 'unlocked' ? '#0f172a' : '#334155'))
            );
            ctx.lineWidth = isSel ? 2.8 : 1.7;
            ctx.strokeStyle = strokeCol;
            ctx.stroke();

            // Progress arc on frontier nodes; absorption inner ring on unlocked nodes
            if (node.status === 'frontier' && (node.progress || 0) > 0) {
                ctx.beginPath();
                ctx.arc(sx, sy, r + 2.5, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * node.progress);
                ctx.strokeStyle = '#38bdf8';
                ctx.lineWidth = 2.2;
                ctx.stroke();
            } else if (node.status === 'unlocked' && (node.absorption || 0) > 0 && node.absorption < 0.99) {
                ctx.beginPath();
                ctx.arc(sx, sy, r - 3, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * node.absorption);
                ctx.strokeStyle = 'rgba(255,255,255,0.65)';
                ctx.lineWidth = 1.6;
                ctx.stroke();
            }
            ctx.restore();

            ctx.fillStyle = node.status === 'locked' ? '#64748b' : '#e2e8f0';
            ctx.font = '9.5px sans-serif';
            ctx.textAlign = 'center';
            const shortLbl = (node.display || node.id).split(' ').slice(0, 2).join(' ');
            ctx.fillText(shortLbl, sx, sy + r + 12);
        });
    }

    _renderTechInspector(node) {
        const box = document.getElementById('ttree-inspector');
        if (!box || !node || !this._ttree.data) return;
        const nodesById = {};
        (this._ttree.data.nodes || []).forEach(n => { nodesById[n.id] = n; });
        const prereqs = (node.prereqs || []).map(pid => nodesById[pid]).filter(Boolean);
        const unlocks = (this._ttree.data.nodes || []).filter(n => (n.prereqs || []).includes(node.id));
        const stCol = node.status === 'unlocked' ? '#34d399' : (node.status === 'frontier' ? '#fbbf24' : '#94a3b8');

        const linkList = (list) => {
            if (!list.length) return '<div style="color:#64748b;font-size:10px;">None</div>';
            return list.map(item => `<div data-tjump-id="${item.id}" style="cursor:pointer;font-size:10px;padding:3px 6px;margin-top:3px;border-left:2px solid ${this._techBranchColor(item.branch)};background:#0f172a;border-radius:0 3px 3px 0;">
                ${item.kind === 'principle' ? '◆ ' : ''}${item.display} <span style="color:#94a3b8;">(T${item.tier} · ${item.status})</span>
            </div>`).join('');
        };

        box.innerHTML = `
            <div style="font-size:13px;font-weight:700;color:${this._techBranchColor(node.branch)};">${node.kind === 'principle' ? '◆ ' : ''}${node.display}</div>
            <div style="font-size:10px;color:#94a3b8;margin-bottom:6px;">
                ${node.branch.toUpperCase()} T${node.tier} · ${node.kind} · <b style="color:${stCol};">${node.status.toUpperCase()}</b>
                ${node.unlock_year != null ? ` · Y${node.unlock_year}` : ''}
            </div>
            <div style="font-size:10.5px;color:#cbd5e1;line-height:1.45;margin-bottom:8px;">${node.desc || ''}</div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px;font-size:9.5px;font-family:Consolas,monospace;margin-bottom:8px;">
                <div style="background:#050811;border:1px solid #1e293b;border-radius:4px;padding:4px 6px;">Cost: <b>${node.cost}</b></div>
                <div style="background:#050811;border:1px solid #1e293b;border-radius:4px;padding:4px 6px;">Boost: <b>+${node.boost}</b></div>
                <div style="background:#050811;border:1px solid #1e293b;border-radius:4px;padding:4px 6px;">Progress: <b>${Math.round((node.progress || 0) * 100)}%</b></div>
                <div style="background:#050811;border:1px solid #1e293b;border-radius:4px;padding:4px 6px;">Absorb A: <b style="color:#34d399">${node.absorption ?? 0}</b></div>
                <div style="background:#050811;border:1px solid #1e293b;border-radius:4px;padding:4px 6px;">Reliability: <b>${node.reliability ?? 1}</b></div>
                <div style="background:#050811;border:1px solid #1e293b;border-radius:4px;padding:4px 6px;">Fork: <b style="color:${this._forkColor(node.doctrine_fork)}">${(node.doctrine_fork || 'balanced').replace('_', ' ')}</b></div>
                <div style="background:#050811;border:1px solid #1e293b;border-radius:4px;padding:4px 6px;">Stranded σ: <b>${node.displacement ?? 0}</b></div>
                <div style="background:#050811;border:1px solid #1e293b;border-radius:4px;padding:4px 6px;">Power w_k: <b>${node.log_power_w ?? 0}</b></div>
                ${(node.megastructure_p_max_w || 0) > 0 ? `<div style="grid-column:span 2;background:#050811;border:1px solid #a855f7;border-radius:4px;padding:4px 6px;color:#d8b4fe;">Megastructure P_max: <b>${Number(node.megastructure_p_max_w).toExponential(2)} W</b> · Build-out η: <b>${Math.round((node.eta_buildout || 0) * 100)}%</b></div>` : ''}
                <div style="background:#050811;border:1px solid #1e293b;border-radius:4px;padding:4px 6px;">Dual-Use ψ: <b style="color:#fb7185">${node.dual_use_risk ?? 0}</b></div>
            </div>
            ${node.bottleneck_driver ? `<div style="font-size:9.5px;color:#fbbf24;margin-bottom:6px;">Primary Driver: ${node.bottleneck_driver.replace(/_/g, ' ')}</div>` : ''}
            <div style="font-size:10px;font-weight:700;color:#e2e8f0;margin-top:8px;">Prerequisites (${prereqs.length})</div>
            ${linkList(prereqs)}
            <div style="font-size:10px;font-weight:700;color:#e2e8f0;margin-top:10px;">Unlocks (${unlocks.length})</div>
            ${linkList(unlocks)}
        `;
        box.querySelectorAll('[data-tjump-id]').forEach(el => {
            el.addEventListener('click', () => {
                const tid = el.getAttribute('data-tjump-id');
                if (tid && nodesById[tid]) {
                    this._ttree.selectedId = tid;
                    this._renderTechInspector(nodesById[tid]);
                    this._drawTechTree();
                }
            });
        });
    }
}
