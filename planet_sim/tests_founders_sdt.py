"""
planet_sim/tests_founders_sdt.py
Unit & Smoke Tests for:
  1. Bare-Bones Uninhabitable Planet Genesis: 20 Founders (10 M, 10 F) in 36 starter pods,
     0% biomass, -58°C, 0.08 atm, 0 STAT-* rules, 0 courts
  2. Emergent Non-Teleological Phase Progression & Continuous Pod/Dome K(t) (no step ceilings)
  3. Smooth SDT W-vs-N & Deduplicated Emergent Legends Attached to Qualifying Lineages
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import server as srv


def run_all_tests():
    # 1. Verify Year 0 Bare-Bones Genesis
    sim_a = srv.PlanetSimulator(seed=42)
    sim_b = srv.PlanetSimulator(seed=42)

    t0 = sim_a.get_tick_state()
    lin0 = t0["lineages"]
    assert t0["cliodynamics"]["population_exact"] == 20, f"Expected 20, got {t0['cliodynamics']}"
    assert t0["era"]["era_id"] == "outpost_pods"
    assert t0["era"]["institutions_active"] is False
    assert t0["planetary"]["biomass_pct"] == 0.0
    assert t0["planetary"]["temperature_k"] == 215.0
    assert t0["planetary"]["habitat_capacity"] == 36.0
    assert lin0["founder_count"] == 20 and lin0["male_founders"] == 10 and lin0["female_founders"] == 10
    assert lin0["total_members"] == 20
    assert [l["id"] for l in lin0["lineages"]] == [f"L-{i:02d}" for i in range(1, 21)]
    assert all(len(sys_s.rules) == 0 and len(sys_s.court.precedents) == 0 for sys_s in sim_a.institutions.systems.values())

    # Deterministic seeding check
    assert [
        (l["founder_name"], l["founder_sex"], l["traits"])
        for l in sim_a.lineages.summary_dict()["lineages"]
    ] == [
        (l["founder_name"], l["founder_sex"], l["traits"])
        for l in sim_b.lineages.summary_dict()["lineages"]
    ], "Deterministic seeding mismatch!"

    # 2. Step 220 years and verify continuous growth past 150 without rigid stage ceilings
    sim_a.running = True
    for _ in range(440):
        sim_a.update(0.5)
    sim_a.running = False

    w_n = sim_a.sdt.history_w_n
    assert len(w_n) >= 150
    max_dw_step = max(abs(w_n[i][0] - w_n[i - 1][0]) for i in range(1, len(w_n)))
    max_w = max(pt[0] for pt in w_n)
    assert max_dw_step < 0.08, f"Unrealistic jump in W: {max_dw_step}"
    assert max_w < 2.95, f"W hit artificial 3.0 clamp: {max_w}"

    n_final = sim_a.sdt.N
    r_avg = math.log(n_final / 20.0) / sim_a.year
    assert n_final > 150.0, f"Population trapped below 150: {n_final}"
    assert 0.005 < r_avg <= 0.036, f"Implausible biological growth rate: {r_avg:.4f}/yr"

    # Once N >= 150 and writing is unlocked, institutions awaken organically
    if "writing" in sim_a.tech.unlocked:
        assert sim_a.era.institutions_active is True
        assert sum(len(s.rules) for s in sim_a.institutions.systems.values()) > 0

    # 3. Verify deduplicated legends attached to lineages
    lin_end = sim_a.lineages.summary_dict()
    assert 1 <= lin_end["total_legends"] <= 12, f"Unexpected legend count: {lin_end['total_legends']}"
    assert sum(len(l["legends"]) for l in lin_end["lineages"]) == lin_end["total_legends"]
    assert lin_end["total_members"] == int(round(n_final))

    # 4. Verify Flask endpoints (/api/era, /api/lineages, /)
    c = srv.app.test_client()
    assert c.get("/").status_code == 200
    assert b"tele-era" in c.get("/").data
    assert c.get("/api/era").get_json()["era_id"] == "outpost_pods"
    api_lin = c.get("/api/lineages").get_json()
    assert api_lin["founder_count"] == 20 and api_lin["male_founders"] == 10 and api_lin["female_founders"] == 10

    print(
        f"EMERGENT_POD_TESTS_PASSED! Year={sim_a.year:.1f} Phase={sim_a.era.current_id} "
        f"N={int(round(n_final))} K_hab={sim_a.atmosphere.habitat_capacity:.1f} "
        f"r_avg={r_avg*100:.2f}%/yr max_W={max_w:.3f} max_dW={max_dw_step:.4f} "
        f"legends={lin_end['total_legends']} rules={sum(len(s.rules) for s in sim_a.institutions.systems.values())}"
    )


if __name__ == "__main__":
    run_all_tests()
