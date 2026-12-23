---
name: terraform-sim-invariants
description: Enforces torch-free, zero-LLM-in-tick deterministic simulation invariants, PlanetSimulator hook points, .simworld persistence, and LOG.md updates for the Terraform simulator. Use when modifying planet_sim/ engine modules, adding subsystems, or debugging simulation ticks. Do not use for offline frontend rendering (use offline-multi-scale-ui) or embedding bundle management (use prior-embeddings-substrate).
---

# Terraform Simulation Invariants

## Goal
Keep every `planet_sim/` simulation module **100% PyTorch-free**, **deterministic**, and **zero-LLM inside simulation ticks**, while preserving `PlanetSimulator` hooks, `.simworld` persistence, and `LOG.md` documentation.

## Core Invariants
1. **Zero PyTorch & Zero LLM in Ticks:**
   - Never import `torch` anywhere in `planet_sim/`.
   - Never call `DeepSeekNarrator` or any external LLM API inside `PlanetSimulator.update(dt)`. `llm_narrator.py` must default to `Off` and remain strictly outside tick physics.
2. **Deterministic Mathematical & Symbolic Stack:**
   - Use `numpy` / `scipy` (`brentq`, `linprog`) for ODEs, optimization, and thermodynamics.
   - Use `networkx` for multi-scale topology graphs, `rdflib` (`PlanetaryKnowledgeGraph`) for causal provenance, `python-constraint` for CSP coalition/tariff solving, `openfisca`-style statutory rules, and `z3` (with SymPy DPLL SAT fallback) for constitutional/conservation invariants.
   - Wrap any multi-threaded `sim` access in `server.py` with `with sim_lock:` so `z3`'s C++ context is never accessed concurrently.
3. **20-Founder Genesis & Naming:**
   - `Year 0` starts with 20 founders (`10M / 10F`) in 36 starter pod berths on an uninhabitable world (`tests_founders_sdt.py`).
   - Homeworld display name is **Qamar** (`body_id = "homeworld"`) and its golden binary companion is **Thurayya** (`body_id = "thurayya"`).

## `PlanetSimulator` Hook Protocol
When adding or modifying a subsystem in `planet_sim/engine/simulator.py`:
1. Instantiate in `PlanetSimulator.__init__(self, seed=..., prior_run_tag=...)` using `self.seed`.
2. Advance in `PlanetSimulator.update(self, dt, fast_skip=False, heavy_interval=12.0)`:
   - Gate heavy Z3/CSP graph passes behind `if (not fast_skip) or run_heavy_graph_pass:` so `fast_forward(years)` stays fast.
   - Log milestone events via `self.geopolitics.log_event(...)` with `causes` registered in `knowledge_graph.py`.
3. Expose summary telemetry in `PlanetSimulator.get_tick_state()`.
4. If the module holds a `PriorEmbeddingSpace` reference, implement `__getstate__`/`__setstate__` to detach/re-attach `corpus_prior` for `.simworld` pickling (`world_persistence.py`), and register any `networkx` graph in `build_unified_networkx_graph(sim)`.
5. **Always Update `LOG.md` & Relevant Domain Docs Per Prompt:** Whenever any substantive edit is made in `planet_sim/`, update `LOG.md` AND the matching domain docs (`master_project_details/MASTER_PROJECT_DETAILS.md`, `ARCHITECTURE.md`, `README.md`) in the same prompt even if the user does not explicitly ask for it.

## Verification
```powershell
python planet_sim\tests_founders_sdt.py
```
Confirm `"torch" not in sys.modules` and `narrator.calls_used == 0` after headless runs.
