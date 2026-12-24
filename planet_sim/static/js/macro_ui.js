/**
 * planet_sim/static/js/macro_ui.js
 * 100% Offline Macroeconomic, Central Bank (NK + ZLB), Floating FX,
 * One-World Parliament, Equations & Live Variables Inspector, &
 * Sandbox Intervention Animation Controller.
 */

class MacroEconUI {
    constructor() {
        this.selectedCBId = null;
        this.selectedRateScope = '__PLANET__';
        this._bindEvents();
    }

    _bindEvents() {
        const cbSel = document.getElementById('cb-settlement-select');
        if (cbSel) {
            cbSel.addEventListener('change', (e) => {
                this.selectedCBId = e.target.value;
                if (window.app && window.app.currentState) {
                    this.updateCentralBankTab(window.app.currentState.macro);
                }
            });
        }
        const rateSel = document.getElementById('econ-rates-scope');
        if (rateSel) {
            rateSel.addEventListener('change', (e) => {
                this.selectedRateScope = e.target.value || '__PLANET__';
                if (window.app && window.app.currentState) {
                    this.renderRatesGraph(window.app.currentState.macro, 'econ-rates-canvas', this.selectedRateScope);
                }
            });
        }
        const eqFilter = document.getElementById('equations-filter-input');
        if (eqFilter) {
            eqFilter.addEventListener('input', (e) => {
                this.eqFilterQuery = String(e.target.value || '').trim().toLowerCase();
                if (window.app && window.app.currentState && window.app.currentState.macro) {
                    this.updateEquationsTab(window.app.currentState.macro);
                }
            });
        }
    }

    update(state) {
        if (!state) return;
        const m = state.macro;
        if (m) {
            this.updateEconomyMacroSection(m);
            this.updateCentralBankTab(m);
            this.updateFXTab(m);
            this.updateEquationsTab(m);
            this.renderRatesGraph(m, 'econ-rates-canvas', this.selectedRateScope);
        }
        if (state.institutions) {
            this.updateOneWorldParliament(state.institutions);
        }
        this.updateWeatherAndBiophysical(state);
    }

    updateWeatherAndBiophysical(state) {
        const box = document.getElementById('terra-weather-gcm-readout');
        if (!box) return;
        const wx = state.weather || {};
        const res = state.resources || {};
        const cyclones = Number(wx.active_cyclones || 0);
        const cloudPct = (Number(wx.avg_cloud_cover || 0) * 100).toFixed(0);
        const maxWind = Number(wx.max_wind_speed || 0).toFixed(1);
        const stormPk = Number(wx.peak_storm_intensity || 0).toFixed(2);
        const lightPk = Number(wx.peak_lightning || 0).toFixed(2);
        const scarcity = Number(res.resource_scarcity || 0).toFixed(2);
        const lim = String(res.limiting_factor || 'none').replace(/_/g, ' ');
        box.innerHTML =
            `Grid: <b style="color:#38bdf8">${wx.lon_res || 128}×${wx.lat_res || 64}</b> | ` +
            `Cyclones: <b style="color:${cyclones > 0 ? '#fbbf24' : '#94a3b8'}">${cyclones}</b> | ` +
            `Clouds: <b>${cloudPct}%</b><br>` +
            `Max Wind: <b style="color:#34d399">${maxWind}</b> | Storm Peak: <b>${stormPk}</b> | Lightning: <b>${lightPk}</b><br>` +
            `Resource Scarcity: <b style="color:${scarcity > 0.5 ? '#f43f5e' : '#34d399'}">${scarcity}</b> | Limiting: <b style="color:#c084fc">${lim}</b>`;
    }

    updateEconomyMacroSection(m) {
        const baseLbl = document.getElementById('econ-cpi-base-lbl');
        if (baseLbl) baseLbl.textContent = `Base Y${m.cpi_base_year || 0} · ×${Number(m.cpi_chain_factor || 1).toFixed(2)}`;

        const vitals = document.getElementById('econ-macro-vitals');
        if (vitals) {
            const rg = Number(m.planet_r_minus_g_pct || 0);
            vitals.innerHTML =
                `A_endog: <b style="color:#38bdf8">${Number(m.planet_endog_a || 1).toFixed(2)}</b> | ` +
                `r_disc: <b style="color:#fbbf24">${Number(m.planet_discount_rate_pct || 5).toFixed(1)}%</b> | ` +
                `r−g: <b style="color:${rg > 0 ? '#f43f5e' : '#34d399'}">${rg >= 0 ? '+' : ''}${rg.toFixed(1)}%</b> | ` +
                `Debt/Y: <b style="color:${(m.planet_debt_to_gdp || 0) > 0.6 ? '#f43f5e' : '#34d399'}">${(Number(m.planet_debt_to_gdp || 0) * 100).toFixed(0)}%</b>`;
        }

        // Expenditure Y = C + I + G + (X - M)
        const exp = m.expenditure || {};
        const fmt = (v) => {
            const n = Number(v || 0);
            if (Math.abs(n) >= 1e6) return `${(n / 1e6).toFixed(1)}T`;
            if (Math.abs(n) >= 1e3) return `${(n / 1e3).toFixed(1)}B`;
            return `${n.toFixed(1)}M`;
        };
        const setTxt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
        setTxt('exp-c', fmt(exp.C));
        setTxt('exp-i', fmt(exp.I));
        setTxt('exp-g', fmt(exp.G));
        setTxt('exp-nx', `${(exp.NX || 0) >= 0 ? '+' : ''}${fmt(exp.NX)}`);
        setTxt('econ-sector-count', `${m.unlocked_sector_count || 0} / 16`);
        setTxt('econ-gdp-pc', `${Number(m.planet_gdp_per_capita || 0).toFixed(2)} kCr`);

        // 16-Sector Value-Added GDP List (progressive unlock)
        const secBox = document.getElementById('econ-sectors-16-list');
        if (secBox && m.sectors_meta) {
            const unlocked = new Set(m.unlocked_sectors || []);
            const gdps = m.sector_gdps || {};
            const total = Object.values(gdps).reduce((a, b) => a + Number(b || 0), 0) || 1;
            secBox.innerHTML = '';
            m.sectors_meta.forEach(sec => {
                const isOpen = unlocked.has(sec.id);
                const val = Number(gdps[sec.id] || 0);
                const share = isOpen ? ((val / total) * 100).toFixed(1) : 'Locked';
                const row = document.createElement('div');
                row.style.cssText = 'display:flex;justify-content:space-between;align-items:center;font-size:8.8px;padding:3px 6px;background:#090e17;border-radius:4px;border-left:2px solid ' + (isOpen ? (sec.group === 'Agriculture' ? '#34d399' : sec.group === 'Industry' ? '#fbbf24' : '#38bdf8') : '#334155');
                row.innerHTML = `
                    <span style="color:${isOpen ? '#cbd5e1' : '#475569'};overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:240px;" title="${sec.name}">${sec.name}</span>
                    <span style="font-family:Consolas,monospace;color:${isOpen ? '#e6edf8' : '#475569'};">${isOpen ? `${fmt(val)} (${share}%)` : 'Locked'}</span>
                `;
                secBox.appendChild(row);
            });
        }

        // Sync scope dropdown for Economy Inflation & Rate chart
        const rateSel = document.getElementById('econ-rates-scope');
        if (rateSel && m.settlements) {
            const wantLen = 1 + m.settlements.length;
            if (rateSel.options.length !== wantLen) {
                const cur = rateSel.value || '__PLANET__';
                rateSel.innerHTML = '<option value="__PLANET__">Planet-Wide Average</option>';
                m.settlements.forEach(s => {
                    const opt = document.createElement('option');
                    opt.value = s.id;
                    opt.textContent = `${s.name} (${s.currency_code})`;
                    rateSel.appendChild(opt);
                });
                rateSel.value = cur;
            }
        }

        // Batch 13A/13B: Sufficiency Welfare, Piketty/Slanina Inequality, Ising Crisis & Hornborg Ledger
        const b13Box = document.getElementById('econ-batch13b-box');
        const d13 = m.diagnostics_13a || {};
        if (b13Box) {
            const bl = d13.biophysical_trade_ledger || {};
            const gini = Number(d13.gini_proxy || 0);
            const ising = Number(d13.ising_sentiment || 0);
            const top1 = (Number(d13.wealth_top1_share || 0) * 100).toFixed(1);
            const top10 = (Number(d13.wealth_top10_share || 0) * 100).toFixed(1);
            b13Box.innerHTML =
                `Sufficiency Welfare: <b style="color:#34d399">${Number(d13.sufficiency_welfare_index || 0).toFixed(3)}</b> | ` +
                `Gini: <b style="color:${gini > 0.48 ? '#f43f5e' : '#fbbf24'}">${gini.toFixed(3)}</b> (Top 1%: <b>${top1}%</b> · 10%: <b>${top10}%</b>)<br>` +
                `Piketty α_eff: <b style="color:#38bdf8">${Number(d13.planet_alpha_eff || 0.36).toFixed(3)}</b> | ` +
                `β (K/Y): <b>${Number(d13.planet_beta_ratio || 0).toFixed(2)}</b> | ` +
                `Inheritance b: <b>${Number(d13.planet_inheritance_b || 0).toFixed(3)}</b><br>` +
                `Care Stock Ψ: <b style="color:#34d399">${Number(d13.planet_care_stock || 1).toFixed(3)}</b> | ` +
                `Cloud Rent: <b style="color:#c084fc">${(Number(d13.planet_cloud_rent || 0) * 100).toFixed(1)}%</b> | ` +
                `Ising ⟨S⟩: <b style="color:${ising < -0.25 ? '#f43f5e' : '#38bdf8'}">${ising >= 0 ? '+' : ''}${ising.toFixed(3)}</b><br>` +
                `Hornborg P→C: Exergy <b>${Number(bl.net_exergy_tj || 0).toFixed(1)}</b> · Land <b>${Number(bl.net_embodied_land_ha || 0).toFixed(1)}</b> · Labor <b>${Number(bl.net_labor_years || 0).toFixed(1)}</b> (${bl.unequal_exchange_edges || 0} UE edges)`;
        }

        // Batch 13C: Urban Scaling (Bettencourt), Ashby Variety, Kuramoto, Sterman & Ghost Work
        const s13Box = document.getElementById('econ-systems13c-box');
        const sys13 = m.systems_13c || {};
        if (s13Box) {
            const def = Number(sys13.ashby_variety_deficit || 0);
            const sing = Number(sys13.singularity_pressure || 0);
            s13Box.innerHTML =
                `Kuramoto Sync R: <b style="color:#38bdf8">${Number(sys13.kuramoto_sync_R || 0).toFixed(3)}</b> | ` +
                `Singularity Pressure t_c: <b style="color:${sing > 0.65 ? '#f43f5e' : '#fbbf24'}">${sing.toFixed(3)}</b><br>` +
                `Ashby Variety: Reg <b>${Number(sys13.ashby_regulator_bits || 0).toFixed(2)}</b> / Dist <b>${Number(sys13.ashby_disturbance_variety || 0).toFixed(2)}</b> bits ` +
                `(Deficit: <b style="color:${def > 0 ? '#f43f5e' : '#34d399'}">${def.toFixed(2)}</b>)<br>` +
                `Sterman Vintage Lag: <b>${Number(sys13.capital_vintage_lag_yr || 0).toFixed(1)} yr</b> (Disp ${Number(sys13.vintage_displacement_lag || 0).toFixed(3)}) | ` +
                `Ghost Work: <b style="color:#c084fc">${(Number(sys13.ghost_work_share || 0) * 100).toFixed(1)}%</b>`;
        }
    }

    updateCentralBankTab(m) {
        const unionBanner = document.getElementById('cb-union-banner');
        const unionDetails = document.getElementById('cb-union-details');
        const mu = m.monetary_union || {};
        if (unionBanner && unionDetails) {
            if (mu.active) {
                unionBanner.style.display = 'block';
                unionDetails.innerHTML = `
                    Currency: <b style="color:#34d399">${mu.currency_code}</b> (Formed Yr ${mu.formed_year ?? 0})<br>
                    Policy Rate i_t (ZLB ≥ 0): <b style="color:#38bdf8">${mu.nominal_rate_pct}%</b> | Real r_t: <b>${mu.real_rate_pct}%</b> | Natural r^n: <b>${mu.natural_rate_pct}%</b><br>
                    Inflation π_t: <b style="color:#fbbf24">${mu.inflation_pct}%</b> | Output Gap x_t: <b>${mu.output_gap_pct}%</b> | Taylor (φ_π=${mu.phi_pi}, φ_x=${mu.phi_x})
                `;
            } else {
                unionBanner.style.display = 'none';
            }
        }

        const settlements = m.settlements || [];
        const sel = document.getElementById('cb-settlement-select');
        if (sel && settlements.length) {
            if (sel.options.length !== settlements.length) {
                const prev = this.selectedCBId || settlements[0].id;
                sel.innerHTML = '';
                settlements.forEach(s => {
                    const opt = document.createElement('option');
                    opt.value = s.id;
                    opt.textContent = `${s.name} [${s.currency_code}] ${s.central_bank?.active ? '🏛 CB' : '(Pre-CB)'}`;
                    sel.appendChild(opt);
                });
                sel.value = settlements.some(s => s.id === prev) ? prev : settlements[0].id;
                this.selectedCBId = sel.value;
            }
        }

        const activeS = settlements.find(s => s.id === this.selectedCBId) || settlements[0];
        const card = document.getElementById('cb-detail-card');
        if (card && activeS) {
            const cb = activeS.central_bank || {};
            const fisc = activeS.fiscal || {};
            const badge = cb.active
                ? `<span class="badge-pill badge-green">ACTIVE (${String(cb.trigger_reason).replace(/_/g, ' ')})</span>`
                : `<span class="badge-pill badge-amber">PRE-CENTRAL BANK</span>`;
            card.innerHTML = `
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
                    <b style="color:#fff;">${activeS.name} (${activeS.currency_code})</b> ${badge}
                </div>
                <div style="font-family:Consolas,monospace;font-size:9.5px;">
                    Strategy: <b style="color:#c084fc">${cb.strategy_label || cb.strategy}</b> (φ_π=${cb.phi_pi}, φ_x=${cb.phi_x}, π*=${cb.pi_target_pct}%)<br>
                    Policy Rate i_t (ZLB ≥ 0): <b style="color:#38bdf8">${cb.nominal_rate_pct}%</b> | Real r_t: <b>${cb.real_rate_pct}%</b> | Natural r^n: <b>${cb.natural_rate_pct}%</b><br>
                    NK Inflation π_t: <b style="color:${cb.nk_inflation_pct > 5 ? '#f43f5e' : '#34d399'}">${cb.nk_inflation_pct}%</b> | Output Gap x_t: <b>${cb.output_gap_pct}%</b><br>
                    Sovereign Debt/Y: <b style="color:${fisc.in_debt_crisis ? '#f43f5e' : '#fbbf24'}">${(Number(fisc.debt_to_gdp || 0) * 100).toFixed(1)}%</b> (Cap ${(Number(fisc.credit_limit_ratio || 0) * 100).toFixed(0)}%) | Elite Prudence: <b>${fisc.elite_prudence}</b>${fisc.default_count > 0 ? ` | <b style="color:#f43f5e">Defaults: ${fisc.default_count}</b>` : ''}
                </div>
            `;
            this.renderRatesGraph(m, 'cb-rates-canvas', activeS.id);
        }

        const listBox = document.getElementById('cb-all-list');
        if (listBox) {
            listBox.innerHTML = '';
            settlements.slice(0, 16).forEach(s => {
                const cb = s.central_bank || {};
                const fisc = s.fiscal || {};
                const div = document.createElement('div');
                div.className = 'statute-card';
                div.style.borderLeftColor = fisc.in_debt_crisis ? '#f43f5e' : (cb.active ? '#34d399' : '#64748b');
                div.innerHTML = `
                    <div style="display:flex;justify-content:space-between;font-size:10px;">
                        <b style="color:#fff">${s.name} (${s.currency_code})</b>
                        <span style="font-family:Consolas,monospace;color:#38bdf8">i=${cb.nominal_rate_pct}% · π=${s.inflation_pct}%</span>
                    </div>
                    <div style="font-size:8.8px;color:#8fa2bd;margin-top:2px;">
                        ${cb.active ? `${cb.strategy_label} (${String(cb.trigger_reason).replace(/_/g, ' ')})` : 'Commodity / Pre-CB'} · Debt/Y ${(Number(fisc.debt_to_gdp || 0) * 100).toFixed(0)}% · Prudence ${fisc.elite_prudence}
                    </div>
                `;
                listBox.appendChild(div);
            });
        }
    }

    updateFXTab(m) {
        const banner = document.getElementById('fx-regime-banner');
        const mu = m.monetary_union || {};
        if (banner) {
            banner.textContent = mu.active
                ? `Regime: Unified Monetary Union Currency (${mu.currency_code} — 1.0000 par across all settlements)`
                : 'Regime: Independent Floating Settlement Currencies (UIP + Trade + Inflation)';
            banner.style.color = mu.active ? '#34d399' : '#38bdf8';
        }

        const list = document.getElementById('fx-rates-list');
        if (list) {
            list.innerHTML = '';
            (m.settlements || []).slice(0, 18).forEach(s => {
                const fx = s.fx || {};
                const chg = Number(fx.fx_change_pct || 0);
                const chgCol = chg > 0.5 ? '#f43f5e' : (chg < -0.5 ? '#34d399' : '#94a3b8');
                const row = document.createElement('div');
                row.className = 'statute-card';
                row.style.borderLeftColor = fx.regime === 'monetary_union' ? '#34d399' : (fx.regime === 'pegged_restructured' ? '#f43f5e' : '#38bdf8');
                row.innerHTML = `
                    <div style="display:flex;justify-content:space-between;align-items:center;font-size:10px;">
                        <span><b style="color:#fff">${fx.currency_code || s.currency_code}</b> <span style="color:#8fa2bd">(${s.name})</span></span>
                        <span style="font-family:Consolas,monospace;"><b style="color:#fbbf24">${Number(fx.fx_rate || 1).toFixed(4)}</b> <span style="color:${chgCol}">(${chg >= 0 ? '+' : ''}${chg.toFixed(2)}%)</span></span>
                    </div>
                    <div style="font-size:8.5px;color:#8fa2bd;margin-top:2px;">
                        ${String(fx.regime || 'floating').replace(/_/g, ' ')} · NX: ${Number(s.expenditure?.NX || 0).toFixed(2)} M Cr · Rate: ${s.central_bank?.nominal_rate_pct ?? 0}%
                    </div>
                `;
                list.appendChild(row);
            });
        }

        const volEl = document.getElementById('fx-trade-vol');
        if (volEl) volEl.textContent = `${Number(m.total_settlement_trade_volume || 0).toFixed(2)} M Cr`;

        const arbBox = document.getElementById('fx-arbitrage-list');
        if (arbBox) {
            const flows = m.arbitrage_flows || [];
            arbBox.innerHTML = '';
            if (!flows.length) {
                arbBox.innerHTML = '<span style="color:#576982;font-size:10px;">Awaiting comparative-advantage settlement trade flows...</span>';
            } else {
                flows.forEach(fl => {
                    const div = document.createElement('div');
                    div.style.cssText = 'background:#090e17;border:1px solid #1e293b;border-left:2px solid #fbbf24;border-radius:4px;padding:4px 7px;font-size:9px;color:#cbd5e1;';
                    div.innerHTML = `
                        <div style="display:flex;justify-content:space-between;">
                            <b>${fl.origin} → ${fl.dest}</b>
                            <span style="color:#34d399;font-family:Consolas,monospace;">${fl.volume} M Cr</span>
                        </div>
                        <div style="font-size:8.5px;color:#8fa2bd;">
                            Specialty: <b style="color:#fde68a">${fl.bundle}</b> · Pair: ${fl.fx_pair} · Arbitrage Margin: +${fl.margin_pct}%
                        </div>
                    `;
                    arbBox.appendChild(div);
                });
            }
        }
    }

    updateEquationsTab(m) {
        const box = document.getElementById('equations-live-list');
        if (!box || !m.live_equations) return;
        const sel = window.getSelection && window.getSelection();
        if (sel && !sel.isCollapsed && ((sel.anchorNode && box.contains(sel.anchorNode)) || (sel.focusNode && box.contains(sel.focusNode)))) {
            return;
        }
        const q = (this.eqFilterQuery || '').trim().toLowerCase();
        const sig = JSON.stringify([q, m.live_equations.map(eq => [eq.id, eq.variables])]);
        if (this._eqSig === sig) return;
        this._eqSig = sig;
        box.innerHTML = '';
        const renderMath = (window.SimShared && window.SimShared.renderLatexMath) ? window.SimShared.renderLatexMath : (x => x);
        m.live_equations.forEach(eq => {
            if (q) {
                const hay = `${eq.title} ${eq.formula || ''} ${eq.latex || ''} ${Object.keys(eq.variables || {}).join(' ')}`.toLowerCase();
                if (!hay.includes(q)) return;
            }
            const card = document.createElement('div');
            card.style.cssText = 'background:#090e17;border:1px solid #1e293b;border-left:3px solid #38bdf8;border-radius:6px;padding:7px 9px;';
            const varsHtml = Object.entries(eq.variables || {}).map(([vk, vv]) => `
                <div style="display:flex;justify-content:space-between;font-size:9px;padding:2px 0;border-bottom:1px solid rgba(30,41,59,0.55);">
                    <span style="color:#94a3b8">${vk}</span>
                    <b style="color:#34d399;font-family:Consolas,monospace;">${vv}</b>
                </div>
            `).join('');
            const mathHtml = eq.latex ? renderMath(eq.latex) : renderMath(eq.formula || '');
            card.innerHTML = `
                <div style="font-size:10px;font-weight:700;color:#fff;margin-bottom:4px;">${eq.title}</div>
                <div class="eq-math" title="${(eq.formula || '').replace(/"/g, '&quot;')}">${mathHtml}</div>
                <div>${varsHtml}</div>
            `;
            box.appendChild(card);
        });
    }

    updateOneWorldParliament(institutions) {
        const ow = institutions.one_world_gov;
        const sec = document.getElementById('one-world-parliament-section');
        const selTitle = document.getElementById('inst-polity-selector-title');
        if (!sec) return;
        if (!ow || !ow.active) {
            sec.style.display = 'none';
            if (selTitle) selTitle.textContent = 'Polity Selector';
            return;
        }
        sec.style.display = 'block';
        if (selTitle) selTitle.textContent = 'Federated Sub-Unit Parliament';

        const nameEl = document.getElementById('ow-gov-name');
        if (nameEl) nameEl.textContent = `${ow.name} (Est. Yr ${ow.formed_year ?? 0})`;
        const chokeEl = document.getElementById('ow-chokepoint-badge');
        if (chokeEl) {
            const regulated = Boolean(ow.chokepoint_authority);
            chokeEl.textContent = regulated ? 'Chokepoints Regulated' : 'Chokepoints Unregulated';
            chokeEl.className = `badge-pill ${regulated ? 'badge-green' : 'badge-amber'}`;
        }
        const coalEl = document.getElementById('ow-coalition-list');
        if (coalEl) coalEl.textContent = (ow.governing_coalition || []).join(' + ') || 'Grand Coalition';

        const partyColors = {
            'Eco-Progressives': '#34d399',
            'Techno-Centrists': '#38bdf8',
            'Industrialists': '#f97316',
            'Populist-Reformers': '#c084fc',
        };
        const barEl = document.getElementById('ow-seat-bar-wrap');
        const legEl = document.getElementById('ow-seat-legend');
        const owSeatBadge = document.getElementById('ow-seat-count-badge');
        if (barEl && legEl && ow.party_seats) {
            if (window.SimShared && window.SimShared.renderSeatBar) {
                const { tot, maj } = window.SimShared.renderSeatBar(barEl, legEl, ow.party_seats, ow.total_seats, ow.governing_coalition);
                if (owSeatBadge) owSeatBadge.textContent = `${tot} seats · maj ${maj}`;
            } else {
                barEl.innerHTML = '';
                legEl.innerHTML = '';
                const sumSeats = Object.values(ow.party_seats).reduce((a, b) => a + b, 0);
                const tot = ow.total_seats || sumSeats || 21;
                const maj = Math.floor(tot / 2) + 1;
                if (owSeatBadge) owSeatBadge.textContent = `${tot} seats · maj ${maj}`;
            }
        }
    }

    renderRatesGraph(m, canvasId, scopeId) {
        const canvas = document.getElementById(canvasId);
        if (!canvas || !m) return;
        const ctx = canvas.getContext('2d');
        const w = canvas.width, h = canvas.height;
        ctx.fillStyle = '#090e17';
        ctx.fillRect(0, 0, w, h);

        let pts = [];
        if (!scopeId || scopeId === '__PLANET__') {
            pts = m.rate_history || [];
        } else {
            const found = (m.settlements || []).find(s => s.id === scopeId);
            pts = found ? (found.points || []) : [];
        }

        if (pts.length < 2) {
            ctx.fillStyle = '#576982';
            ctx.font = '10px Consolas, monospace';
            ctx.fillText('Accumulating Inflation & Policy Rate history...', 12, h / 2);
            return;
        }

        const padL = 38, padR = 10, padT = 18, padB = 18;
        const plotW = w - padL - padR, plotH = h - padT - padB;
        let minV = 0, maxV = 10;
        pts.forEach(p => {
            minV = Math.min(minV, Number(p.inflation_pct || 0), Number(p.nominal_rate_pct || 0));
            maxV = Math.max(maxV, Number(p.inflation_pct || 0), Number(p.nominal_rate_pct || 0));
        });
        minV = Math.floor(minV - 1);
        maxV = Math.ceil(maxV + 1);
        const span = Math.max(2, maxV - minV);

        ctx.strokeStyle = 'rgba(148,163,184,0.14)';
        ctx.font = '8.5px Consolas, monospace';
        ctx.fillStyle = '#64748b';
        for (let i = 0; i <= 3; i++) {
            const gy = padT + (i / 3) * plotH;
            ctx.beginPath(); ctx.moveTo(padL, gy); ctx.lineTo(w - padR, gy); ctx.stroke();
            const val = maxV - (i / 3) * span;
            ctx.fillText(`${val.toFixed(1)}%`, 3, gy + 3);
        }

        const drawSeries = (key, color) => {
            ctx.beginPath();
            pts.forEach((p, idx) => {
                const x = padL + (idx / (pts.length - 1)) * plotW;
                const y = padT + ((maxV - Number(p[key] || 0)) / span) * plotH;
                if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
            });
            ctx.strokeStyle = color;
            ctx.lineWidth = 1.6;
            ctx.stroke();
        };
        drawSeries('inflation_pct', '#f43f5e');
        drawSeries('nominal_rate_pct', '#38bdf8');
        if (pts[0] && pts[0].discount_rate_pct !== undefined) {
            drawSeries('discount_rate_pct', '#fbbf24');
        }

        ctx.fillStyle = '#f43f5e'; ctx.fillText('— Inflation π', padL + 2, 11);
        ctx.fillStyle = '#38bdf8'; ctx.fillText('— Policy Rate i (≥0)', padL + 86, 11);
        if (pts[0] && pts[0].discount_rate_pct !== undefined) {
            ctx.fillStyle = '#fbbf24'; ctx.fillText('— r_disc', padL + 215, 11);
        }
        ctx.fillStyle = '#64748b';
        ctx.fillText(`Y${Math.round(pts[0].year)}`, padL, h - 4);
        ctx.fillText(`Y${Math.round(pts[pts.length - 1].year)}`, w - 34, h - 4);
    }

    triggerSandboxAnimation(eventName) {
        const overlay = document.getElementById('sandbox-fx-overlay');
        if (!overlay) return;
        const themeMap = {
            meteor: { color: '#f43f5e', icon: '☄', label: 'METEOR IMPACT' },
            volcano: { color: '#f97316', icon: '🌋', label: 'SUPERVOLCANO' },
            solar_flare: { color: '#facc15', icon: '⚡', label: 'SOLAR FLARE' },
            redistribution: { color: '#10b981', icon: '⚖', label: 'WEALTH REFORM' },
            black_swan: { color: '#c084fc', icon: '🦢', label: 'BLACK SWAN SHOCK' },
            spawn_genius: { color: '#38bdf8', icon: '🧠', label: 'PARADIGM GENIUS' },
            launch_colony: { color: '#38bdf8', icon: '🚀', label: 'COLONY LAUNCH' },
            bootstrap_orbital_cloud: { color: '#34d399', icon: '🛰', label: 'ORBITAL CLOUD' },
            tech_leap: { color: '#fde047', icon: '💡', label: 'SCIENTIFIC RENAISSANCE' },
            utility_shift_commons: { color: '#34d399', icon: '🌿', label: 'UTILITY SHIFT: COMMONS' },
            utility_shift_syndicate: { color: '#fbbf24', icon: '💼', label: 'UTILITY SHIFT: SYNDICATE' },
            banking_panic: { color: '#f43f5e', icon: '🏦', label: 'SYSTEMIC BANKING PANIC' },
            form_monetary_union: { color: '#38bdf8', icon: '💱', label: 'MONETARY UNION' },
            proclaim_one_world_gov: { color: '#c084fc', icon: '🌐', label: 'ONE-WORLD GOVERNMENT' },
        };
        const cfg = themeMap[eventName] || { color: '#38bdf8', icon: '✦', label: String(eventName || 'INTERVENTION').toUpperCase() };

        // Expanding shockwave ring + subtle radial flash inside viewport
        const ring = document.createElement('div');
        ring.style.cssText = `
            position:absolute;left:50%;top:50%;width:40px;height:40px;margin:-20px 0 0 -20px;
            border:3px solid ${cfg.color};border-radius:50%;box-shadow:0 0 24px ${cfg.color};
            opacity:0.95;transform:scale(0.4);transition:transform 0.85s cubic-bezier(0.16,1,0.3,1), opacity 0.85s ease-out;
        `;
        const flash = document.createElement('div');
        flash.style.cssText = `
            position:absolute;inset:0;background:radial-gradient(circle at center, ${cfg.color}33 0%, transparent 68%);
            opacity:0.9;transition:opacity 0.75s ease-out;
        `;
        const chip = document.createElement('div');
        chip.style.cssText = `
            position:absolute;left:50%;top:50%;transform:translate(-50%,-50%) scale(0.85);
            background:rgba(9,14,23,0.88);border:1px solid ${cfg.color};color:${cfg.color};
            padding:6px 14px;border-radius:999px;font-family:Consolas,monospace;font-size:12px;font-weight:700;
            letter-spacing:0.06em;box-shadow:0 0 18px ${cfg.color}55;opacity:1;
            transition:transform 0.9s ease-out, opacity 0.9s ease-out;
        `;
        chip.textContent = `${cfg.icon} ${cfg.label}`;
        overlay.appendChild(flash);
        overlay.appendChild(ring);
        overlay.appendChild(chip);

        requestAnimationFrame(() => {
            ring.style.transform = 'scale(14.0)';
            ring.style.opacity = '0';
            flash.style.opacity = '0';
            chip.style.transform = 'translate(-50%,-72%) scale(1.06)';
            chip.style.opacity = '0';
        });
        setTimeout(() => {
            ring.remove();
            flash.remove();
            chip.remove();
        }, 950);
    }
}
