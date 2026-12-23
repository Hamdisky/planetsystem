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
    };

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

    function renderSeatBar(barEl, legEl, partySeats, totalSeats, coalition = []) {
        if (!barEl || !legEl || !partySeats) return { tot: 0, maj: 0 };
        barEl.innerHTML = '';
        legEl.innerHTML = '';
        const sumSeats = Object.values(partySeats).reduce((a, b) => a + Number(b || 0), 0);
        const tot = Number(totalSeats || sumSeats || 21);
        const maj = Math.floor(tot / 2) + 1;
        const coalSet = new Set(coalition || []);
        for (const [party, seats] of Object.entries(partySeats)) {
            const seg = document.createElement('div');
            seg.style.width = `${(Number(seats) / Math.max(1, tot)) * 100}%`;
            seg.style.background = PARTY_COLORS[party] || '#64748b';
            seg.title = `${party}: ${seats} / ${tot} seats`;
            barEl.appendChild(seg);
            const item = document.createElement('div');
            const star = coalSet.has(party) ? ' ★' : '';
            item.innerHTML = `<span class="seat-dot" style="background:${PARTY_COLORS[party] || '#64748b'}"></span>${party.split('-')[0]}: <b>${seats}</b>${star}`;
            legEl.appendChild(item);
        }
        return { tot, maj };
    }

    window.SimShared = {
        PARTY_COLORS,
        formatPop,
        formatMoneyMCr,
        cpiColor,
        renderSeatBar,
    };
})();
