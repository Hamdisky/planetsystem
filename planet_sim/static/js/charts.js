/**
 * planet_sim/static/js/charts.js
 * 100% Offline Pure Canvas Graphing Engine.
 * Visualizes:
 * 1. Peter Turchin's Cliodynamic Phase-Space Orbits (W vs N, E vs psi)
 * 2. Multi-line Planetary & Societal Time Series
 */

class SimulationCharts {
    constructor() {
        this.phaseCanvas = document.getElementById('phase-canvas');
        this.timeCanvas = document.getElementById('timeseries-canvas');
        this.popLogScale = false;
        const tsBtn = document.getElementById('btn-clio-ts-scale');
        if (tsBtn) {
            tsBtn.addEventListener('click', () => {
                this.popLogScale = !this.popLogScale;
                tsBtn.dataset.scale = this.popLogScale ? 'log' : 'linear';
                tsBtn.textContent = this.popLogScale ? 'Pop: Log₁₀' : 'Pop: Linear';
                if (window.app && window.app.currentState) this.renderTimeSeries(window.app.currentState);
            });
        }
    }

    render(state) {
        if (!state) return;
        this.renderPhaseSpace(state);
        this.renderTimeSeries(state);
    }

    renderPhaseSpace(state) {
        if (!this.phaseCanvas) return;
        const canvas = this.phaseCanvas;
        const ctx = canvas.getContext('2d');
        const w = canvas.width;
        const h = canvas.height;
        
        ctx.fillStyle = '#0a0e17';
        ctx.fillRect(0, 0, w, h);
        
        const w_n = state.cliodynamics.history_w_n || [];
        if (w_n.length < 2) {
            ctx.fillStyle = '#576982';
            ctx.font = '11px Consolas, monospace';
            ctx.fillText("Accumulating SDT Phase-Space Trajectory...", 15, h / 2);
            return;
        }

        // Draw Axes
        ctx.strokeStyle = '#1e293b';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(35, 10); ctx.lineTo(35, h - 25); ctx.lineTo(w - 10, h - 25);
        ctx.stroke();

        ctx.fillStyle = '#64748b';
        ctx.font = '9px Consolas, monospace';
        ctx.fillText("W (Real Wage)", w - 85, h - 10);
        ctx.save();
        ctx.translate(12, 65);
        ctx.rotate(-Math.PI / 2);
        ctx.fillText("N (Pop M)", 0, 0);
        ctx.restore();

        // Find exact min/max dynamically so small founder cohorts (e.g. N=20) & large pops both plot cleanly
        let minW = w_n[0][0], maxW = w_n[0][0];
        let minN = w_n[0][1], maxN = w_n[0][1];
        for (const [w_val, n_val] of w_n) {
            if (w_val < minW) minW = w_val;
            if (w_val > maxW) maxW = w_val;
            if (n_val < minN) minN = n_val;
            if (n_val > maxN) maxN = n_val;
        }
        const padW = Math.max(0.08, (maxW - minW) * 0.12);
        const padN = Math.max(1e-5, (maxN - minN) * 0.12);
        minW -= padW; maxW += padW;
        minN = Math.max(0, minN - padN); maxN += padN;

        const plotX = (val) => 35 + ((val - minW) / Math.max(1e-4, maxW - minW)) * (w - 50);
        const plotY = (val) => (h - 25) - ((val - minN) / Math.max(1e-6, maxN - minN)) * (h - 40);

        // Draw secular cycle orbit trajectory
        ctx.strokeStyle = '#38bdf8';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        for (let i = 0; i < w_n.length; i++) {
            const x = plotX(w_n[i][0]);
            const y = plotY(w_n[i][1]);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        }
        ctx.stroke();

        // Current phase-space position
        const current = w_n[w_n.length - 1];
        const cx = plotX(current[0]);
        const cy = plotY(current[1]);
        
        ctx.beginPath();
        ctx.arc(cx, cy, 4, 0, 2 * Math.PI);
        ctx.fillStyle = state.cliodynamics.instability > 0.6 ? '#f43f5e' : '#34d399';
        ctx.shadowColor = ctx.fillStyle;
        ctx.shadowBlur = 8;
        ctx.fill();
        ctx.shadowBlur = 0;
    }

    renderTimeSeries(state) {
        if (!this.timeCanvas) return;
        const canvas = this.timeCanvas;
        const ctx = canvas.getContext('2d');
        const w = canvas.width;
        const h = canvas.height;
        
        ctx.fillStyle = '#0a0e17';
        ctx.fillRect(0, 0, w, h);
        
        const hist = state.chart_history;
        if (!hist || !hist.years || hist.years.length < 2) {
            ctx.fillStyle = '#576982';
            ctx.font = '11px Consolas, monospace';
            ctx.fillText("Gathering time-series telemetry...", 15, h / 2);
            return;
        }

        const len = hist.years.length;
        const marginL = 30, marginB = 20, marginT = 10, marginR = 10;
        const plotW = w - marginL - marginR;
        const plotH = h - marginB - marginT;

        // Draw axes
        ctx.strokeStyle = '#1e293b';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(marginL, marginT);
        ctx.lineTo(marginL, h - marginB);
        ctx.lineTo(w - marginR, h - marginB);
        ctx.stroke();

        const plotLine = (dataArr, minV, maxV, color, isDashed = false) => {
            ctx.strokeStyle = color;
            ctx.lineWidth = 1.5;
            if (isDashed) ctx.setLineDash([3, 3]);
            else ctx.setLineDash([]);
            
            ctx.beginPath();
            for (let i = 0; i < len; i++) {
                const x = marginL + (i / (len - 1)) * plotW;
                const normY = (dataArr[i] - minV) / Math.max(1e-5, maxV - minV);
                const y = (h - marginB) - Math.max(0, Math.min(1, normY)) * plotH;
                if (i === 0) ctx.moveTo(x, y);
                else ctx.lineTo(x, y);
            }
            ctx.stroke();
            ctx.setLineDash([]);
        };

        // 1. Habitability (0 to 100%) in Emerald
        plotLine(hist.habitability, 0, 100, '#34d399');
        
        // 2. Population (Linear or Log10 toggleable) in Sky Blue
        if (this.popLogScale) {
            const logPop = hist.population.map(v => Math.log10(Math.max(1e-6, Number(v || 0) * 1e6)));
            const logK = hist.carrying_capacity.map(v => Math.log10(Math.max(1e-6, Number(v || 0) * 1e6)));
            const minL = Math.min(1.0, ...logPop);
            const maxL = Math.max(3.0, ...logPop, ...logK);
            plotLine(logPop, minL, maxL, '#38bdf8');
            plotLine(logK, minL, maxL, 'rgba(56, 189, 248, 0.4)', true);
        } else {
            const rawMax = Math.max(...hist.population, ...hist.carrying_capacity, 0.0001);
            const maxPop = rawMax > 5.0 ? rawMax : rawMax * 1.15;
            plotLine(hist.population, 0, maxPop, '#38bdf8');
            plotLine(hist.carrying_capacity, 0, maxPop, 'rgba(56, 189, 248, 0.4)', true);
        }
        
        // 3. Political Stress Index psi (0 to 1.5) in Rose
        plotLine(hist.instability, 0, 1.2, '#f43f5e');

        // Legend
        ctx.font = '9px Consolas, monospace';
        ctx.fillStyle = '#34d399'; ctx.fillText("Habitability", marginL + 5, marginT + 10);
        ctx.fillStyle = '#38bdf8'; ctx.fillText(this.popLogScale ? "Pop (log₁₀)" : "Pop (M)", marginL + 82, marginT + 10);
        ctx.fillStyle = '#f43f5e'; ctx.fillText("Instability (PSI)", marginL + 140, marginT + 10);
    }
}
