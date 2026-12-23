/**
 * planet_sim/static/js/sim_shared.js
 * Shared offline UI helpers (formatters, parliament seat bar, CPI coloring)
 * consumed by macro_ui.js, networks_ui.js, batch3_ui.js, and controls.js.
 */
(function () {
    const PARTY_COLORS = {
        'Eco-Progressives': '#34d399',
        'Techno-Centrists': '#38bdf8',
        'Industrialists': '#f97316',
        'Populist-Reformers': '#c084fc',
        'Liberal Constitutional': '#38bdf8',
        'Islamic Jurisprudence & Waqf': '#34d399',
        'Marxist / Socialist': '#f43f5e',
        'Technocratic / Scientific': '#fbbf24',
        'Civic Republican': '#60a5fa',
        'Agrarian / Ecological Commons': '#4ade80',
        'Mercantile / Corporate Charter': '#f97316',
        'Traditionalist / Communitarian': '#c084fc',
    };

    const FALLBACK_PALETTE = [
        '#38bdf8', '#34d399', '#f43f5e', '#fbbf24', '#c084fc',
        '#f97316', '#22d3ee', '#a3e635', '#e879f9', '#fb7185',
    ];

    function factionColor(name, idx = 0) {
        if (PARTY_COLORS[name]) return PARTY_COLORS[name];
        let h = 0;
        const s = String(name || '');
        for (let i = 0; i < s.length; i++) h = ((h * 31) + s.charCodeAt(i)) >>> 0;
        return FALLBACK_PALETTE[(h + idx) % FALLBACK_PALETTE.length];
    }

    function formatPop(n) {
        const val = Number(n || 0);
        if (val >= 1e12) return `${(val / 1e12).toFixed(2)} T`;
        if (val >= 1e9) return `${(val / 1e9).toFixed(2)} B`;
        if (val >= 1e6) return `${(val / 1e6).toFixed(2)} M`;
        if (val >= 1e3) return `${(val / 1e3).toFixed(1)} K`;
        return `${Math.round(val)}`;
    }

    function formatMoneyMCr(v) {
        const n = Number(v || 0);
        if (Math.abs(n) >= 1e6) return `${(n / 1e6).toFixed(1)}T Cr`;
        if (Math.abs(n) >= 1e3) return `${(n / 1e3).toFixed(1)}B Cr`;
        return `${n.toFixed(1)}M Cr`;
    }

    function cpiColor(cpiVal) {
        const v = Number(cpiVal || 100);
        if (v > 130) return '#f43f5e';
        if (v < 95) return '#38bdf8';
        return '#34d399';
    }

    function _escXml(str) {
        return String(str || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    function renderSeatBar(barEl, legEl, partySeats, totalSeats, coalition = []) {
        if (!barEl || !legEl || !partySeats) return { tot: 0, maj: 0 };
        const entries = Object.entries(partySeats).filter(([, v]) => Number(v) > 0);
        const sumSeats = entries.reduce((a, [, v]) => a + Number(v || 0), 0);
        const tot = Number(totalSeats || sumSeats || 21);
        const maj = Math.floor(tot / 2) + 1;
        const coalSet = new Set(coalition || []);

        const W = 280, H = 148, cx = 140, cy = 132;
        const svgParts = [`<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block;max-height:146px;" role="img" aria-label="Parliament hemicycle seat composition">`];

        if (sumSeats > 0 && sumSeats <= 160) {
            // Build individual hemicycle seat positions across concentric semicircular rows (left -> right by angle)
            const rows = sumSeats <= 25 ? 2 : (sumSeats <= 55 ? 3 : (sumSeats <= 105 ? 4 : 5));
            const rMin = 54, rMax = 114;
            const rStep = rows > 1 ? (rMax - rMin) / (rows - 1) : 0;
            const radii = [];
            for (let r = 0; r < rows; r++) radii.push(rMin + r * rStep);
            const rSum = radii.reduce((a, b) => a + b, 0);
            const rowCounts = radii.map(r => Math.max(1, Math.round(sumSeats * (r / rSum))));
            while (rowCounts.reduce((a, b) => a + b, 0) > sumSeats) {
                const idx = rowCounts.indexOf(Math.max(...rowCounts));
                rowCounts[idx]--;
            }
            while (rowCounts.reduce((a, b) => a + b, 0) < sumSeats) {
                const idx = rowCounts.indexOf(Math.max(...rowCounts));
                rowCounts[idx]++;
            }
            const dotR = Math.max(2.6, Math.min(7.8, (rMax * Math.PI) / (rowCounts[rows - 1] * 2.65)));
            const coords = [];
            for (let r = 0; r < rows; r++) {
                const nRow = rowCounts[r];
                const rad = radii[r];
                for (let k = 0; k < nRow; k++) {
                    const frac = nRow === 1 ? 0.5 : k / (nRow - 1);
                    const ang = Math.PI - frac * Math.PI; // Left (pi) to Right (0)
                    coords.push({
                        ang,
                        r: rad,
                        x: cx + rad * Math.cos(ang),
                        y: cy - rad * Math.sin(ang),
                    });
                }
            }
            // Sort strictly left-to-right (descending angle) so factions form clean hemicycle wedges
            coords.sort((a, b) => b.ang - a.ang || a.r - b.r);
            const seatList = [];
            entries.forEach(([party, cnt], pIdx) => {
                const col = factionColor(party, pIdx);
                const c = Number(cnt);
                for (let i = 0; i < c; i++) seatList.push({ party, col, c });
            });
            for (let i = 0; i < Math.min(coords.length, seatList.length); i++) {
                const pt = coords[i];
                const s = seatList[i];
                const inC = coalSet.has(s.party);
                const stroke = inC ? '#f8fafc' : '#090e17';
                const sw = inC ? 1.15 : 0.7;
                svgParts.push(
                    `<circle cx="${pt.x.toFixed(1)}" cy="${pt.y.toFixed(1)}" r="${dotR.toFixed(1)}" fill="${s.col}" stroke="${stroke}" stroke-width="${sw}">` +
                    `<title>${_escXml(s.party)}: ${s.c} / ${tot} seats${inC ? ' (Governing Coalition)' : ''}</title></circle>`
                );
            }
        } else {
            // High-seat federations (>160 seats): smooth thick semicircular arc wedges
            const rMid = 86, strokeW = 38;
            let cursorAng = Math.PI;
            entries.forEach(([party, cnt], pIdx) => {
                const c = Number(cnt);
                const col = factionColor(party, pIdx);
                const span = (c / Math.max(1, sumSeats)) * Math.PI;
                const endAng = Math.max(0, cursorAng - span);
                const x1 = cx + rMid * Math.cos(cursorAng);
                const y1 = cy - rMid * Math.sin(cursorAng);
                const x2 = cx + rMid * Math.cos(endAng);
                const y2 = cy - rMid * Math.sin(endAng);
                const inC = coalSet.has(party);
                svgParts.push(
                    `<path d="M ${x1.toFixed(2)} ${y1.toFixed(2)} A ${rMid} ${rMid} 0 0 1 ${x2.toFixed(2)} ${y2.toFixed(2)}" ` +
                    `fill="none" stroke="${col}" stroke-width="${strokeW}" stroke-linecap="butt">` +
                    `<title>${_escXml(party)}: ${c} / ${tot} seats${inC ? ' (Governing Coalition)' : ''}</title></path>`
                );
                cursorAng = endAng;
            });
        }

        // Subtle baseline & center seat/majority readout
        svgParts.push(`<line x1="20" y1="${cy}" x2="${W - 20}" y2="${cy}" stroke="#1e293b" stroke-width="1"/>`);
        svgParts.push(`<text x="${cx}" y="${cy - 22}" text-anchor="middle" fill="#f8fafc" font-size="16" font-weight="700" font-family="Consolas, monospace">${tot}</text>`);
        svgParts.push(`<text x="${cx}" y="${cy - 8}" text-anchor="middle" fill="#8fa2bd" font-size="9" font-family="Consolas, monospace">SEATS · MAJ ${maj}</text>`);
        svgParts.push(`</svg>`);
        barEl.innerHTML = svgParts.join('');

        // Compact faction legend below the hemicycle
        legEl.innerHTML = '';
        entries.forEach(([party, seats], pIdx) => {
            const col = factionColor(party, pIdx);
            const item = document.createElement('div');
            const star = coalSet.has(party) ? ' ★' : '';
            item.style.cssText = 'display:flex;align-items:center;gap:4px;overflow:hidden;';
            item.title = `${party}: ${seats} / ${tot} seats`;
            item.innerHTML =
                `<span class="seat-dot" style="background:${col};flex-shrink:0;"></span>` +
                `<span style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${_escXml(party)}</span>: ` +
                `<b style="flex-shrink:0;">${seats}</b>${star}`;
            legEl.appendChild(item);
        });
        return { tot, maj };
    }

    function _hashStr(s) {
        let h = 2166136261;
        const str = String(s || '');
        for (let i = 0; i < str.length; i++) {
            h ^= str.charCodeAt(i);
            h = Math.imul(h, 16777619);
        }
        return h >>> 0;
    }

    function renderLeaderPortrait(leader) {
        const ld = leader || {};
        const hLin = _hashStr(ld.lineage_id || 'LIN-0');
        const hId = _hashStr(ld.leader_id || ld.name || 'L-0');
        const skins = ['#f2d1b3', '#e0b08a', '#c68b60', '#a66d46', '#7e4f30', '#ebd0bc'];
        const hairs = ['#1e1b18', '#3b281c', '#5a3a22', '#262b33', '#7a6f67', '#4a2f1d'];
        const coats = ['#1e3a5f', '#2e4053', '#1c4d43', '#4a235a', '#512e5f', '#3d3028'];
        const skin = skins[hLin % skins.length];
        const hair = hairs[(hLin >>> 3) % hairs.length];
        const coat = coats[(hId >>> 2) % coats.length];
        const accent = factionColor(ld.faction_name || '', hId % 5);
        const approval = Number(ld.approval ?? 0.5);
        const ring = approval >= 0.55 ? '#34d399' : (approval >= 0.35 ? '#fbbf24' : '#f43f5e');
        const hasBeard = (hId % 3 === 0);
        const isWide = (hId % 2 === 0);
        const rxFace = isWide ? 14 : 12.5;
        const hairPath = (hId % 4 === 0)
            ? `<path d="M 16 25 Q 30 9 44 25 L 44 20 Q 30 6 16 20 Z" fill="${hair}"/>`
            : `<path d="M 15 27 Q 15 11 30 11 Q 45 11 45 27 L 42 22 Q 30 15 18 22 Z" fill="${hair}"/>`;
        const beard = hasBeard
            ? `<path d="M 20 34 Q 30 43 40 34 Q 38 41 30 41 Q 22 41 20 34 Z" fill="${hair}" opacity="0.82"/>`
            : '';
        return `<svg viewBox="0 0 60 60" width="52" height="52" style="flex-shrink:0;border-radius:50%;background:#090e17;border:2px solid ${ring};" role="img" aria-label="${_escXml(ld.name || 'Executive Leader')}">` +
            `<circle cx="30" cy="30" r="28" fill="#0d1526"/>` +
            `<path d="M 8 58 Q 14 42 30 42 Q 46 42 52 58 Z" fill="${coat}"/>` +
            `<path d="M 25 42 L 30 51 L 35 42 Z" fill="${accent}"/>` +
            `<rect x="26" y="36" width="8" height="8" rx="3" fill="${skin}"/>` +
            `<ellipse cx="30" cy="27" rx="${rxFace}" ry="14" fill="${skin}"/>` +
            hairPath +
            `<circle cx="25" cy="27" r="1.4" fill="#111827"/>` +
            `<circle cx="35" cy="27" r="1.4" fill="#111827"/>` +
            `<path d="M 26 33 Q 30 ${approval >= 0.45 ? 36 : 31.5} 34 33" fill="none" stroke="#4a2e20" stroke-width="1.2" stroke-linecap="round"/>` +
            beard +
            `</svg>`;
    }

    function renderELJBar(elj) {
        const b = elj || { E: 0.34, L: 0.44, J: 0.22 };
        const ePct = Math.round(Number(b.E || 0) * 100);
        const lPct = Math.round(Number(b.L || 0) * 100);
        const jPct = Math.max(0, 100 - ePct - lPct);
        return `<div style="display:flex;justify-content:space-between;font-size:8.5px;color:#cbd5e1;margin-bottom:2px;font-family:Consolas,monospace;">` +
            `<span style="color:#fb7185;">E ${ePct}%</span>` +
            `<span style="color:#38bdf8;">L ${lPct}%</span>` +
            `<span style="color:#34d399;">J ${jPct}%</span></div>` +
            `<div style="display:flex;height:7px;border-radius:4px;overflow:hidden;background:#050811;border:1px solid #1e293b;">` +
            `<div style="width:${ePct}%;background:#fb7185;" title="Executive Power: ${ePct}%"></div>` +
            `<div style="width:${lPct}%;background:#38bdf8;" title="Legislative Power: ${lPct}%"></div>` +
            `<div style="width:${jPct}%;background:#34d399;" title="Judicial Power: ${jPct}%"></div></div>`;
    }

    function renderBobbittBars(bobbitt) {
        const b = bobbitt || {};
        const modes = [
            ['hist', 'historical', '#f59e0b'],
            ['text', 'textual', '#38bdf8'],
            ['struct', 'structural', '#a855f7'],
            ['doct', 'doctrinal', '#64748b'],
            ['eth', 'ethical', '#34d399'],
            ['prud', 'prudential', '#fb7185'],
        ];
        return `<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:2px 6px;margin-top:4px;font-size:8px;font-family:Consolas,monospace;">` +
            modes.map(([lbl, key, col]) => {
                const pct = Math.round(Number(b[key] || 0) * 100);
                return `<div><div style="display:flex;justify-content:space-between;color:#94a3b8;"><span>${lbl}</span><b style="color:${col}">${pct}%</b></div>` +
                    `<div style="height:3px;background:#050811;border-radius:2px;overflow:hidden;"><div style="width:${Math.min(100, pct * 2)}%;height:100%;background:${col};"></div></div></div>`;
            }).join('') + `</div>`;
    }

    function renderOvertonBars(ovWin) {
        if (!ovWin || !Object.keys(ovWin).length) {
            return '<div style="font-size:9px;color:#576982;">Awaiting Overton window data...</div>';
        }
        const labels = {
            commons_vs_enclosure: 'Commons ↔ Encl.',
            autonomy_vs_centralism: 'Auton. ↔ Centr.',
            social_solidarity_vs_individualism: 'Solid. ↔ Indiv.',
            orthodoxy_vs_syncretism: 'Orth. ↔ Syncr.',
            precaution_vs_acceleration: 'Prec. ↔ Accel.',
            institutional_order_vs_critical_rupture: 'Order ↔ Rupt.',
        };
        return Object.entries(ovWin).map(([ax, info]) => {
            const loPct = ((Number(info.lo ?? -0.2) + 1) / 2) * 100;
            const hiPct = ((Number(info.hi ?? 0.2) + 1) / 2) * 100;
            const cPct = ((Number(info.center ?? 0) + 1) / 2) * 100;
            const wPct = Math.max(2, hiPct - loPct);
            return `<div style="margin-bottom:4px;font-size:8.4px;font-family:Consolas,monospace;">` +
                `<div style="display:flex;justify-content:space-between;color:#94a3b8;"><span>${labels[ax] || ax}</span><span>[${Number(info.lo).toFixed(2)}, ${Number(info.hi).toFixed(2)}]</span></div>` +
                `<div style="position:relative;height:6px;background:#050811;border:1px solid #1e293b;border-radius:3px;margin-top:1px;">` +
                `<div style="position:absolute;left:${loPct.toFixed(1)}%;width:${wPct.toFixed(1)}%;top:0;bottom:0;background:rgba(56,189,248,0.42);border-radius:2px;"></div>` +
                `<div style="position:absolute;left:${cPct.toFixed(1)}%;width:2px;top:-1px;bottom:-1px;background:#fbbf24;"></div>` +
                `</div></div>`;
        }).join('');
    }

    window.SimShared = {
        PARTY_COLORS,
        factionColor,
        formatPop,
        formatMoneyMCr,
        cpiColor,
        renderSeatBar,
        renderLeaderPortrait,
        renderELJBar,
        renderBobbittBars,
        renderOvertonBars,
    };
})();
