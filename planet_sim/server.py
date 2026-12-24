"""
planet_sim/server.py
Offline-capable Flask web server for the Multi-Scale Fictional Sandbox Planet Simulator.
Provides REST and polling endpoints for real-time telemetry, controls, and calculator.
"""

import os
import sys
import json
import math
import time
import threading
from flask import Flask, jsonify, request, render_template, send_file

# Add parent directory to path to enable clean imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine.simulator import PlanetSimulator
from engine.optimizer import (
    solve_closed_form_equilibrium,
    compute_slider_recommendations,
    omnia_slsqp_optimize
)
from prior_loader import list_available_runs
from world_persistence import (
    capture_simworld_payload,
    compress_simworld_payload,
    write_simworld_bytes,
    load_simworld,
    load_simworld_from_bytes,
    list_simworlds,
)
import io

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(__file__), 'templates'),
    static_folder=os.path.join(os.path.dirname(__file__), 'static')
)

# Global Simulation Instance & Lock
sim_lock = threading.Lock()
sim = PlanetSimulator(seed=1337)
last_tick_time = time.time()


def simulation_background_worker():
    """Background worker thread advancing the physics & cliodynamics engine."""
    global last_tick_time
    while True:
        now = time.time()
        # Cap elapsed time so slow saves or OS pauses never trigger a multi-second catch-up spiral
        elapsed = min(0.25, max(0.0, now - last_tick_time))
        last_tick_time = now

        with sim_lock:
            if sim.running:
                # dt in simulation years = speed (years/sec) * real_elapsed_seconds
                dt = sim.speed * elapsed
                # Sub-stepping if speed is very high (to maintain numerical stability)
                max_substep = 0.50
                while dt > 0:
                    step = min(max_substep, dt)
                    sim.update(step)
                    dt -= step

        time.sleep(0.04)  # ~25 ticks per second


# Start background simulation thread
sim_thread = threading.Thread(target=simulation_background_worker, daemon=True)
sim_thread.start()


@app.route('/')
def index():
    return render_template('index.html')


def _sanitize_json_value(obj):
    """Recursively converts NaN/Infinity floats to 0.0 so browser JSON.parse never fails."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else 0.0
    if isinstance(obj, dict):
        return {k: _sanitize_json_value(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json_value(v) for v in obj]
    return obj


@app.route('/api/state', methods=['GET'])
def get_state():
    """Returns the complete simulation snapshot, including world grid."""
    with sim_lock:
        state = sim.get_full_state()
    return jsonify(_sanitize_json_value(state))


@app.route('/api/tick', methods=['GET'])
def get_tick():
    """Lightweight incremental telemetry update (fast, no elevation grid)."""
    with sim_lock:
        tick_data = sim.get_tick_state()
    return jsonify(_sanitize_json_value(tick_data))


@app.route('/api/state_detail/<int:state_id>', methods=['GET'])
def get_state_detail(state_id):
    """Returns full institutional, legislative, and judicial details for a state."""
    with sim_lock:
        sys_s = sim.institutions.systems.get(state_id)
        if not sys_s:
            return jsonify({'error': 'State not found'}), 404
        return jsonify(sys_s.to_dict())


@app.route('/api/city_morphology/<int:city_id>', methods=['GET'])
def get_city_morphology(city_id):
    """Returns momepy street network and urbansim land-use parcels for a city."""
    with sim_lock:
        morph = sim.get_city_morphology(city_id)
        if not morph:
            return jsonify({'error': 'City not found'}), 404
        return jsonify(morph)


@app.route('/api/knowledge/lineage/<event_id>', methods=['GET'])
def get_knowledge_lineage(event_id):
    """Returns causal provenance chain from the RDFLib Planetary Knowledge Graph."""
    with sim_lock:
        lineage = sim.kg.get_causal_lineage(event_id)
        summary = sim.kg.get_summary()
        turtle = sim.kg.export_turtle_preview(max_lines=30)
    return jsonify({
        'lineage': lineage,
        'summary': summary,
        'turtle_preview': turtle
    })


@app.route('/api/knowledge/turtle', methods=['GET'])
def get_knowledge_turtle():
    """Returns RDFLib Turtle preview and triple summary."""
    with sim_lock:
        summary = sim.kg.get_summary()
        turtle = sim.kg.export_turtle_preview(max_lines=45)
    return jsonify({
        'summary': summary,
        'turtle_preview': turtle
    })


@app.route('/api/ideology', methods=['GET'])
def get_ideology():
    """Returns Drift-Coalition-Schism ideological state, structural axes, and corpus anchors."""
    with sim_lock:
        return jsonify(sim.ideology.summary_dict())


@app.route('/api/orgs_geniuses', methods=['GET'])
def get_orgs_geniuses():
    """Returns multi-scale organizations, paradigm-shifting geniuses, and schools of thought."""
    with sim_lock:
        return jsonify(sim.orgs_geniuses.summary_dict())


@app.route('/api/trade_routes', methods=['GET'])
def get_trade_routes():
    """
    Batch 18C Single Source of Truth: Unified surface & interplanetary trade routes
    with multi-channel cargo breakdowns (Goods, Energy, Volatiles, Metals, People,
    Data/Tech, light-lag tau, delta-v, tariff/chokepoint markup, and Hornborg ledger).
    """
    with sim_lock:
        routes = []
        states_by_id = {s.id: s for s in sim.world.states}
        macro_sum = sim.macro.summary_dict() if hasattr(sim, 'macro') else {}
        d13 = (macro_sum.get('diagnostics_13a') or {})
        hornborg = (d13.get('biophysical_trade_ledger') or {})
        se = getattr(sim, 'space_economy', None)
        choke = float(getattr(se, 'chokepoint_monopoly_index', 0.08)) if se else 0.08
        diff_rate = float((getattr(sim.tech, 'ip_regime_state', {}) or {}).get('diffusion_rate', 0.68))

        # 1. Surface trade routes (Qamar polities via spatial_network.trade_graph)
        tg = getattr(sim.spatial_network, 'trade_graph', None)
        if tg is not None:
            for u, v, edata in tg.edges(data=True):
                s_u = states_by_id.get(u)
                s_v = states_by_id.get(v)
                if not s_u or not s_v:
                    continue
                vol = float(edata.get('volume', 0.0))
                comm = str(edata.get('commodity', 'Manufactured Goods'))
                dev_avg = 0.5 * (float(s_u.development) + float(s_v.development))
                energy_mw = round(vol * (12.0 + 95.0 * dev_avg), 1)
                volatiles_t = round(vol * (140.0 + 600.0 * dev_avg), 1)
                metals_t = round(vol * (220.0 + 950.0 * dev_avg), 1)
                people_yr = int(round(max(0.0, vol * (8.0 + 180.0 * max(0.0, float(s_v.real_wages) - float(s_u.real_wages) + 0.15)))))
                data_gbps = round(vol * (0.2 + 8.5 * diff_rate * dev_avg), 2)
                w_diff = abs(float(s_u.real_wages) - float(s_v.real_wages))
                routes.append({
                    'route_id': f'surf_{u}_{v}',
                    'scope': 'surface',
                    'origin_id': f'state:{u}',
                    'dest_id': f'state:{v}',
                    'origin_name': s_u.name,
                    'dest_name': s_v.name,
                    'direction_label': f'{s_u.name} → {s_v.name}',
                    'primary_cargo': comm,
                    'goods_mcr_yr': round(vol, 2),
                    'energy_mw': energy_mw,
                    'volatiles_tons_yr': volatiles_t,
                    'metals_tons_yr': metals_t,
                    'people_migrants_yr': people_yr,
                    'data_bandwidth_gbps': data_gbps,
                    'tech_diffusion_rate': round(diff_rate, 3),
                    'light_lag_min': 0.0,
                    'delta_v_kms': 0.0,
                    'tariff_markup_mu': round(1.03 + 0.08 * w_diff, 3),
                    'hornborg_net_exergy': round(float(hornborg.get('net_exergy_transfer', 0.0)) * (vol / 100.0), 3),
                    'hornborg_net_land': round(float(hornborg.get('net_embodied_land_ha', 0.0)) * (vol / 100.0), 1),
                    'hornborg_net_labor': round(float(hornborg.get('net_labor_years', 0.0)) * (vol / 100.0), 2),
                })

        # 2. Interplanetary / Orbital routes (solar_system_engine + celss + space_economy)
        sol_sum = sim.solar_system.summary_dict() if hasattr(sim, 'solar_system') else {}
        bodies = getattr(sim.solar_system, 'bodies', {}) or {}
        transfers = getattr(sim.solar_system, 'homeworld_transfers', {}) or {}
        orb_gw = float(getattr(getattr(se, 'compute_heat', None), 'orbital_solar_gw', 0.0)) if se else 0.0
        for idx, tr in enumerate(sol_sum.get('active_trade_routes', []) or []):
            o_id = str(tr.get('origin_id', 'homeworld'))
            d_id = str(tr.get('dest_id', 'thurayya'))
            o_name = bodies[o_id].name if o_id in bodies else o_id
            d_name = bodies[d_id].name if d_id in bodies else d_id
            vol = float(tr.get('volume', 6.0))
            tau = float(sim.solar_system.get_light_lag_to_home(d_id)) if hasattr(sim.solar_system, 'get_light_lag_to_home') else 0.0
            tw = transfers.get(d_id)
            dv = float(getattr(tw, 'effective_dv_kms', 9.5)) if tw else 9.5
            col = (getattr(sim.solar_system, 'colonies', {}) or {}).get(d_id)
            col_pop = float(getattr(col, 'population', 0.0)) if col else 0.0
            routes.append({
                'route_id': f'orb_{o_id}_{d_id}_{idx}',
                'scope': 'interplanetary',
                'origin_id': o_id,
                'dest_id': d_id,
                'origin_name': o_name,
                'dest_name': d_name,
                'direction_label': f'{o_name} → {d_name}',
                'primary_cargo': str(tr.get('cargo', 'Orbital Freight')),
                'goods_mcr_yr': round(vol * 1.4, 2),
                'energy_mw': round(orb_gw * 100.0 + vol * 45.0, 1),
                'volatiles_tons_yr': round(float(getattr(sim.solar_system, 'annual_volatiles_mined_tons', 0.0)) * 0.25 + vol * 320.0, 1),
                'metals_tons_yr': round(float(getattr(sim.solar_system, 'annual_metals_mined_tons', 0.0)) * 0.25 + vol * 480.0, 1),
                'people_migrants_yr': int(round(max(0.0, col_pop * 0.015))),
                'data_bandwidth_gbps': round(max(0.05, (vol * 4.5) / (1.0 + 0.08 * tau)), 2),
                'tech_diffusion_rate': round(float(diff_rate / (1.0 + 0.03 * tau)), 3),
                'light_lag_min': round(tau, 2),
                'delta_v_kms': round(dv, 2),
                'tariff_markup_mu': round(1.06 + 0.28 * choke + 0.015 * dv, 3),
                'hornborg_net_exergy': round(vol * 0.38, 3),
                'hornborg_net_land': round(vol * 14.2, 1),
                'hornborg_net_labor': round(vol * 0.92, 2),
            })

        return jsonify(_sanitize_json_value({
            'routes': routes,
            'count': len(routes),
            'surface_count': sum(1 for r in routes if r['scope'] == 'surface'),
            'interplanetary_count': sum(1 for r in routes if r['scope'] == 'interplanetary'),
        }))


@app.route('/api/genius/expand_essay', methods=['POST'])
def expand_genius_essay():
    """
    Optional, strictly on-demand essay expander (NEVER called during ticks).
    Defaults to deterministic 3-point corpus synthesis unless `use_llm=True`
    and an API key is configured on `sim.narrator`.
    """
    payload = request.get_json(silent=True) or {}
    agent_id = str(payload.get('agent_id', '')).strip()
    use_llm = bool(payload.get('use_llm', False))
    with sim_lock:
        g = sim.orgs_geniuses.geniuses.get(agent_id)
        if g is None:
            return jsonify({'error': 'Thinker not found'}), 404
        gd = g.to_dict()
        triad = gd.get('synthesis_triad') or {}
        pe = gd.get('plain_effects') or {}
        det_essay = (
            f"{gd['name']} ({gd['domain_title']}, {gd['state_name']}) builds a synthesis between "
            f"{triad.get('tradition_a_label', 'first tradition')} (drawing on {triad.get('source_a_title', 'primary source')}) and "
            f"{triad.get('tradition_b_label', 'second tradition')} (drawing on {triad.get('source_b_title', 'counterpart source')}), "
            f"converging through {triad.get('bridge_title', 'a complementary bridge work')}. "
            + " ".join(pe.get('statute_sentences', []) + pe.get('axis_sentences', []))
        )
        if use_llm and sim.narrator and getattr(sim.narrator, 'api_key', ''):
            try:
                ctx = {
                    'narrative_kind': 'paradigm_treatise_essay',
                    'thinker': gd['name'],
                    'domain': gd['domain_title'],
                    'treatise_title': gd['treatise_title'],
                    'polity': gd['state_name'],
                    'synthesis_triad': triad,
                    'plain_effects': pe,
                }
                res = sim.narrator.generate_narrative('paradigm_treatise_essay', ctx, force_on_demand=True)
                essay_txt = (res.get('narrative') or res.get('text') or det_essay)
                return jsonify({'agent_id': agent_id, 'source': res.get('source', 'llm'), 'essay': essay_txt})
            except Exception as exc:
                return jsonify({'agent_id': agent_id, 'source': 'deterministic_fallback', 'essay': det_essay, 'note': str(exc)})
        return jsonify({
            'agent_id': agent_id,
            'source': 'deterministic_offline',
            'essay': det_essay,
            'note': 'Offline 3-point synthesis (enable an LLM API key to expand via DeepSeek).' if use_llm else '',
        })


@app.route('/api/emergence', methods=['GET'])
def get_emergence():
    """Returns scaling laws, coupling tightness, hysteresis, epistemic fog, and Black Swans."""
    with sim_lock:
        return jsonify(sim.emergence.summary_dict())


@app.route('/api/solar_system', methods=['GET'])
def get_solar_system():
    """Returns procedural star system, Keplerian orbits, light-lag tau, and transfer windows."""
    with sim_lock:
        return jsonify(sim.solar_system.summary_dict())


@app.route('/api/celss', methods=['GET'])
def get_celss():
    """Returns off-world CELSS mass/energy conservation telemetry, EROI, and ISRU depots."""
    with sim_lock:
        return jsonify(sim.celss.summary_dict())


@app.route('/api/spacers', methods=['GET'])
def get_spacers():
    """Returns interplanetary migration corridors, low-g divergence, and tele-robotic labor politics."""
    with sim_lock:
        return jsonify(sim.spacers.summary_dict())


@app.route('/api/tech_dag', methods=['GET'])
def get_tech_dag():
    """Returns combinatorial scientific principles + artifacts DAG, bottlenecks, and IP regime."""
    with sim_lock:
        return jsonify(sim.tech.dag_summary_dict())


@app.route('/api/space_law', methods=['GET'])
def get_space_law():
    """Returns colonial devolution charters, overlapping jurisdictions, SAT ultra vires rulings, and Kessler/dual-use treaties."""
    with sim_lock:
        return jsonify(sim.space_law.summary_dict())


@app.route('/api/news', methods=['GET'])
def get_news_range():
    """Returns Chronological Event Feed filtered by optional min_year and max_year (JSON or downloadable .txt)."""
    min_y = request.args.get('min_year', type=float)
    max_y = request.args.get('max_year', type=float)
    fmt = request.args.get('format', 'json')
    with sim_lock:
        items = sim.geopolitics.get_news_in_range(min_year=min_y, max_year=max_y, limit=500)
        total = len(sim.geopolitics.news_feed)
    if fmt == 'txt':
        lines = [
            f"[Y{e.get('year', 0)}] [{str(e.get('severity', 'minor')).upper()}] ({e.get('type', 'event')}) {e.get('msg', '')}"
            for e in items
        ]
        txt_body = "\n".join(lines) if lines else "No logged events in selected Simulation Year range."
        y1 = int(min_y) if min_y is not None else 0
        y2 = int(max_y) if max_y is not None else 'latest'
        return send_file(
            io.BytesIO(txt_body.encode('utf-8')),
            mimetype='text/plain; charset=utf-8',
            as_attachment=True,
            download_name=f"terraform_logs_y{y1}_to_y{y2}.txt",
        )
    return jsonify({'news': items, 'total_logged': total})


@app.route('/api/lineages', methods=['GET'])
def get_lineages():
    """Returns the 20 founding lineages (L-01..L-20) and emergent legends."""
    with sim_lock:
        return jsonify(sim.lineages.summary_dict())


@app.route('/api/economy', methods=['GET'])
def get_economy():
    """Returns planet-wide, per-settlement, and per-colony Consumer Price Index (CPI) telemetry."""
    with sim_lock:
        return jsonify(sim.economy.summary_dict())


@app.route('/api/macro', methods=['GET'])
def get_macro():
    """Returns disaggregated 16-sector GDP, expenditure Y=C+I+G+NX, 13-category CPI, debt, FX, and NK Central Banks."""
    with sim_lock:
        return jsonify(sim.macro.summary_dict())


@app.route('/api/central_banks', methods=['GET'])
def get_central_banks():
    """Returns per-settlement emergent Central Bank or unified Monetary Union telemetry."""
    with sim_lock:
        m = sim.macro.summary_dict()
        return jsonify({
            'monetary_union': m['monetary_union'],
            'rate_history': m['rate_history'],
            'settlements': [
                {
                    'id': s['id'], 'name': s['name'], 'body_name': s['body_name'],
                    'currency_code': s['currency_code'], 'cpi': s['cpi'],
                    'inflation_pct': s['inflation_pct'], 'fiscal': s['fiscal'],
                    'central_bank': s['central_bank'], 'points': s['points'],
                }
                for s in m['settlements']
            ],
        })


@app.route('/api/fx', methods=['GET'])
def get_fx_rates():
    """Returns live floating settlement exchange rates and comparative-advantage arbitrage flows."""
    with sim_lock:
        m = sim.macro.summary_dict()
        return jsonify({
            'monetary_union': m['monetary_union'],
            'arbitrage_flows': m['arbitrage_flows'],
            'total_settlement_trade_volume': m['total_settlement_trade_volume'],
            'settlements': [
                {
                    'id': s['id'], 'name': s['name'], 'body_name': s['body_name'],
                    'fx': s['fx'], 'inflation_pct': s['inflation_pct'],
                    'nominal_rate_pct': s['central_bank']['nominal_rate_pct'],
                    'nx': s['expenditure']['NX'],
                }
                for s in m['settlements']
            ],
        })


@app.route('/api/equations', methods=['GET'])
def get_equations():
    """Returns all active equations operating in the simulation with live values per variable."""
    with sim_lock:
        eqs = sim.macro.build_live_equations_snapshot(
            sim.atmosphere, sim.sdt, sim.space_economy,
            institutions=sim.institutions,
            space_law=sim.space_law,
            ideology=sim.ideology,
            atmosphere_gcm=sim.atmosphere_gcm,
            tech=sim.tech,
        )
        sim.macro.live_equations = eqs
        return jsonify({'equations': eqs, 'year': round(sim.year, 1)})


@app.route('/api/space_economy', methods=['GET'])
def get_space_economy():
    """Returns deterministic solar-system space economy telemetry (launch stack, K-factor, orbital compute/heat, gluts, CSP/Z3 audit, post-scarcity)."""
    with sim_lock:
        return jsonify(sim.space_economy.summary_dict())


@app.route('/api/space_economy/spec', methods=['GET'])
def get_space_economy_spec():
    """Returns the parameterized 23-episode Isaac Arthur Space Economy specification JSON."""
    spec_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'space_economy_spec.json')
    if not os.path.isfile(spec_path):
        return jsonify({'error': 'space_economy_spec.json not found'}), 404
    with open(spec_path, 'r', encoding='utf-8') as f:
        return jsonify(json.load(f))


@app.route('/api/era', methods=['GET'])
def get_era():
    """Returns current developmental era stage and transition history."""
    with sim_lock:
        return jsonify(sim.era.summary_dict())


@app.route('/api/body_detail/<body_id>', methods=['GET'])
def get_body_detail(body_id):
    """Returns combined orbital, CELSS, ISRU, spacer cohort, and legal pluralism state for any body."""
    with sim_lock:
        body = sim.solar_system.bodies.get(body_id)
        if not body:
            return jsonify({'error': 'Body not found'}), 404
        col = sim.solar_system.colonies.get(body_id)
        hab = sim.celss.habitats.get(body_id)
        dep = sim.celss.depots.get(body_id)
        coh = sim.spacers.cohorts.get(body_id)
        reg = sim.space_law.regimes.get(body_id)
        tw = sim.solar_system.homeworld_transfers.get(body_id)
        body_mining = [
            op for op in sim.solar_system.mining_operations
            if op.get('origin_body_id') == body_id
        ]
        return jsonify({
            'body': body.to_dict(),
            'colony': col.to_dict() if col else None,
            'celss_habitat': hab.to_dict() if hab else None,
            'isru_depot': dep.to_dict() if dep else None,
            'spacer_cohort': coh.to_dict() if coh else None,
            'legal_regime': reg.to_dict() if reg else None,
            'transfer_window': tw.to_dict() if tw else None,
            'mining_operations': body_mining,
        })


@app.route('/api/world/list', methods=['GET'])
def list_worlds():
    """Lists saved .simworld archives and automatic milestone counterfactual checkpoints."""
    return jsonify(list_simworlds())


@app.route('/api/world/save', methods=['POST'])
def save_world():
    """Saves current simulation state to a portable .simworld zip archive (lock-free compression)."""
    data = request.get_json() or {}
    label = str(data.get('label', 'Manual Save'))
    filename = data.get('filename')
    verbose_log = bool(data.get('verbose_log', False))
    t_start = time.perf_counter()
    with sim_lock:
        payload = capture_simworld_payload(sim, label=label, verbose_log=verbose_log)
    raw_bytes, manifest = compress_simworld_payload(payload, verbose_log=verbose_log)
    meta = write_simworld_bytes(
        raw_bytes, manifest, filename=filename, label=label, is_checkpoint=False, verbose_log=verbose_log
    )
    meta['elapsed_ms'] = round((time.perf_counter() - t_start) * 1000.0, 1)
    if verbose_log:
        print(f"[.simworld SAVE] Complete in {meta['elapsed_ms']}ms -> {meta['filename']}", flush=True)
    return jsonify(meta)


@app.route('/api/world/export', methods=['GET'])
def export_world_download():
    """Streams current world as a downloadable .simworld zip archive (lock-free compression)."""
    verbose_log = request.args.get('verbose', '0') in ('1', 'true', 'True')
    with sim_lock:
        payload = capture_simworld_payload(sim, label='Exported World', verbose_log=verbose_log)
    raw_bytes, manifest = compress_simworld_payload(payload, verbose_log=verbose_log)
    fname = f"terraform_y{int(round(manifest['year'])):04d}.simworld"
    return send_file(
        io.BytesIO(raw_bytes),
        mimetype='application/zip',
        as_attachment=True,
        download_name=fname,
    )


@app.route('/api/world/load', methods=['POST'])
def load_world():
    """Loads a saved .simworld archive or branches from a milestone checkpoint."""
    global sim
    data = request.get_json() or {}
    filename = data.get('filename')
    is_cp = bool(data.get('is_checkpoint', False))
    if not filename:
        return jsonify({'error': 'filename required'}), 400
    try:
        restored, manifest = load_simworld(filename, is_checkpoint=is_cp)
    except FileNotFoundError as exc:
        return jsonify({'error': str(exc)}), 404
    with sim_lock:
        sim = restored
    return jsonify({'status': 'loaded', 'manifest': manifest})


@app.route('/api/world/upload', methods=['POST'])
def upload_world():
    """Restores a .simworld archive uploaded from the browser."""
    global sim
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    raw = request.files['file'].read()
    try:
        restored, manifest = load_simworld_from_bytes(raw)
    except Exception as exc:
        return jsonify({'error': f'Invalid .simworld archive: {exc}'}), 400
    with sim_lock:
        sim = restored
    return jsonify({'status': 'loaded', 'manifest': manifest})


@app.route('/api/narrator/config', methods=['GET', 'POST'])
def narrator_config():
    """Gets or updates optional DeepSeek Narrator mode (Off/On-Demand/Milestones/Periodic Digest) & budget caps."""
    with sim_lock:
        if request.method == 'POST':
            data = request.get_json() or {}
            res = sim.narrator.configure(
                mode=data.get('mode'),
                max_calls_per_run=data.get('max_calls_per_run'),
                max_tokens_per_run=data.get('max_tokens_per_run'),
                digest_interval_years=data.get('digest_interval_years'),
                api_key=data.get('api_key'),
            )
            return jsonify(res)
        return jsonify(sim.narrator.summary_dict())


@app.route('/api/narrator/generate', methods=['POST'])
def narrator_generate():
    """Generates an on-demand grounded Doctrinal Treatise, Parliamentary Debate, or Syncretic Manifesto."""
    data = request.get_json() or {}
    kind = data.get('narrative_kind', 'doctrinal_treatise')
    target_type = data.get('target_type', 'polity')
    target_id = data.get('target_id', 0)
    with sim_lock:
        entry = sim.narrator.generate_narrative(
            sim,
            narrative_kind=kind,
            target_type=target_type,
            target_id=target_id,
            force_on_demand=True,
        )
        summary = sim.narrator.summary_dict()
    return jsonify({'entry': entry, 'narrator': summary})


@app.route('/api/prior/runs', methods=['GET'])
def get_prior_runs():
    """Lists active dual-bundle prior_embeddings substrate metadata (doctrinal + space_economy) and archived runs."""
    with sim_lock:
        active = sim.dual_prior.summary_dict() if hasattr(sim, 'dual_prior') and sim.dual_prior else sim.prior.summary_dict()
    return jsonify({
        'active': active,
        'runs': list_available_runs()
    })


@app.route('/api/prior/query', methods=['POST'])
def query_prior_concepts():
    """Retrieves top-k analogical concepts from the selected isolated channel ('doctrinal' or 'space_economy')."""
    data = request.get_json() or {}
    tradition = data.get('tradition', 'constitutional_law')
    top_k = int(data.get('top_k', 5))
    faction_id = data.get('faction_id')
    channel = str(data.get('channel', 'doctrinal'))
    with sim_lock:
        space = sim.dual_prior.get_channel(channel) if hasattr(sim, 'dual_prior') and sim.dual_prior else sim.prior
        q_vec = None
        if faction_id and channel == 'doctrinal':
            for flist in sim.ideology.polity_factions.values():
                match = next((f for f in flist if f.faction_id == faction_id), None)
                if match is not None:
                    q_vec = match.vec
                    break
        if q_vec is None:
            q_vec = space.get_tradition_centroid(tradition)
        results = space.top_matching_concepts(
            q_vec, top_k=top_k, tradition_filter=data.get('tradition_filter')
        )
    return jsonify({'channel': channel, 'active_run_tag': space.active_run_tag, 'results': results})


@app.route('/api/controls', methods=['POST'])
def update_controls():
    """Updates interactive slider settings, speed, and play/pause state."""
    data = request.get_json() or {}
    with sim_lock:
        if 'running' in data:
            sim.running = bool(data['running'])
        if 'speed' in data:
            sim.speed = max(0.1, min(1024.0, float(data['speed'])))
        if 'governance_mode' in data:
            if data['governance_mode'] in ['player', 'civilization', 'combined']:
                sim.governance_mode = data['governance_mode']
        if 'autopilot_domains' in data and isinstance(data['autopilot_domains'], dict):
            for dk in ('terraforming', 'economy', 'utility', 'diplomacy'):
                if dk in data['autopilot_domains']:
                    sim.autopilot_domains[dk] = bool(data['autopilot_domains'][dk])
        if 'autopilot' in data:
            sim.autopilot = bool(data['autopilot'])
            if sim.autopilot:
                sim._last_autopilot_year = -999.0
                sim._step_autopilot_administrator()
            else:
                sim.autopilot_note = "Autopilot Off"
                
        # Update sliders
        for k in ['gh', 'ox', 'wa', 'mir', 'tax', 'welfare']:
            if k in data:
                sim.sliders[k] = float(data[k])
                
    return jsonify({'status': 'ok'})


@app.route('/api/time_skip', methods=['POST'])
def time_skip():
    """Fast-forwards the simulation headlessly by a user-specified number of years and returns summary."""
    data = request.get_json() or {}
    try:
        years = float(data.get('years', 1000))
    except (TypeError, ValueError):
        return jsonify({'error': 'Invalid years parameter'}), 400
    pause_after = bool(data.get('pause_after', False))
    with sim_lock:
        result = sim.fast_forward(years, pause_after=pause_after)
    return jsonify(result)


@app.route('/api/god_mode', methods=['POST'])
def god_mode():
    """Triggers divine intervention in the sandbox."""
    data = request.get_json() or {}
    event_name = data.get('event')
    with sim_lock:
        sim.trigger_god_mode_event(event_name)
    return jsonify({'status': 'ok', 'event': event_name})


@app.route('/api/calculator', methods=['POST'])
def calculate_recommendations():
    """Computes closed-form equilibrium, recommendations, and SLSQP optimization."""
    data = request.get_json() or {}
    target_t = float(data.get('target_t', 288.15))
    target_p = float(data.get('target_p', 1.00))
    target_bio = float(data.get('target_biomass', 0.70))

    with sim_lock:
        eq = solve_closed_form_equilibrium(target_t, target_p, target_bio)
        recs = compute_slider_recommendations(sim.sliders, sim.atmosphere, sim.sdt, target_t, target_p)
        slsqp = omnia_slsqp_optimize(sim.atmosphere, target_t, target_p)

    return jsonify({
        'equilibrium': eq,
        'recommendations': recs,
        'slsqp': slsqp
    })


@app.route('/api/reset', methods=['POST'])
def reset_simulation():
    """Reseeds and resets the sandbox universe (supporting dual-bundle doctrinal + space_economy run tags)."""
    global sim
    data = request.get_json() or {}
    new_seed = int(data.get('seed', int(time.time())))
    with sim_lock:
        run_tag = data.get('prior_run_tag', sim.prior_run_tag)
        space_tag = data.get('space_prior_run_tag', getattr(sim, 'space_prior_run_tag', None))
        single_mode = bool(data.get('single_prior_mode', getattr(sim, 'single_prior_mode', False)))
        if run_tag == "__ROOT__":
            run_tag = None
        if space_tag == "__ROOT__":
            space_tag = None
        sim = PlanetSimulator(
            seed=new_seed,
            prior_run_tag=run_tag,
            space_prior_run_tag=space_tag,
            single_prior_mode=single_mode,
        )
        sub = sim.dual_prior.summary_dict()
    return jsonify({
        'status': 'reset',
        'seed': new_seed,
        'active_run_tag': sim.prior.active_run_tag,
        'space_economy_run_tag': sub.get('space_economy_run_tag'),
        'mode': sub.get('mode'),
    })


@app.route('/api/weather')
def api_weather():
    with sim_lock:
        payload = sim.atmosphere_gcm.get_weather_payload()
    return jsonify(payload)


@app.route('/phase_space_map')
def phase_space_map():
    return render_template('phase_space_map.html')


@app.route('/api/phase_space_data')
def api_phase_space_data():
    import math
    with sim_lock:
        st = sim.get_tick_state()
        macro = st.get('macro', {}) or {}
        planetary = st.get('planetary', {}) or {}
        clio = st.get('cliodynamics', {}) or {}
        celss = st.get('celss', {}) or {}
        inst = st.get('institutions', {}) or {}
        year = float(st.get('year', 0.0))
        pop = max(1.0, float(clio.get('population_exact', clio.get('population', 20.0))))
        pop_log10 = float(math.log10(pop))
        hab = float(planetary.get('habitability_pct', 0.0)) / 100.0
        lead_s = (macro.get('settlements') or [{}])[0]
        lead_eroi = float((lead_s.get('production') or {}).get('eroi', 4.0))
        eroi = float(celss.get('avg_offworld_eroi', lead_eroi) or lead_eroi)
        k_cap = max(36.0, float(planetary.get('system_carrying_capacity', planetary.get('carrying_capacity', pop))))
        k_axis_max = max(2.0e12, 1.1 * k_cap)
        k_norm = max(0.0, min(1.0, (math.log10(k_cap) - math.log10(36.0)) / (math.log10(k_axis_max) - math.log10(36.0))))
        eroi_norm = max(0.0, min(1.0, math.log1p(max(0.0, eroi)) / math.log1p(40.0)))
        cap = max(0.0, min(1.0, 0.35 * hab + 0.25 * eroi_norm + 0.40 * k_norm))
        psi = max(0.0, min(1.25, float(clio.get('instability', 0.1))))
        rg = float(macro.get('planet_r_minus_g_pct', 0.0)) / 100.0
        debt = float(macro.get('planet_debt_to_gdp', 0.0))
        infl = float(macro.get('planet_inflation_pct', 0.0)) / 100.0
        owg = inst.get('one_world_gov', {}) or {}
        mu = macro.get('monetary_union', {}) or {}
        regime = 'one_world_gov' if owg.get('active') else ('monetary_union' if mu.get('active') else 'fragmented')
        ch = sim.chart_history or {}
        ch_hab = ch.get('habitability') or []
        ch_pop = ch.get('population') or []
        ch_psi = ch.get('instability') or []
        ch_k = ch.get('carrying_capacity') or []
        n_pts = min(len(ch_hab), len(ch_pop), len(ch_psi))
        live_trail = []
        for idx in range(max(0, n_pts - 80), n_pts):
            tp = max(1.0, float(ch_pop[idx]) * 1e6)
            tk = max(36.0, float(ch_k[idx]) * 1e6) if idx < len(ch_k) else tp
            tkn = max(0.0, min(1.0, (math.log10(tk) - math.log10(36.0)) / (math.log10(k_axis_max) - math.log10(36.0))))
            th = max(0.0, min(1.0, float(ch_hab[idx]) / 100.0))
            tcap = max(0.0, min(1.0, 0.35 * th + 0.25 * eroi_norm + 0.40 * tkn))
            tpsi = max(0.0, min(1.25, float(ch_psi[idx])))
            live_trail.append([round(tcap, 4), round(tpsi, 4), round(math.log10(tp), 4)])
    return jsonify({
        'live': {
            'year': round(year, 2),
            'cap': round(cap, 4),
            'psi': round(psi, 4),
            'pop_log10': round(pop_log10, 4),
            'r_minus_g': round(rg, 5),
            'debt_to_gdp': round(debt, 4),
            'cpi_inflation': round(infl, 5),
            'regime': regime,
        },
        'live_trail': live_trail,
    })


if __name__ == '__main__':
    port = 5050
    print(f"Starting Multi-Scale Planet Simulator on http://localhost:{port}")
    app.run(host='127.0.0.1', port=port, debug=False, threaded=True)
