# AGENTS.md — Workspace Rules for Coding Agents

## Hard Invariants
1. **100% Torch-Free & Zero-LLM in Ticks:** Never import `torch` in `planet_sim/`. Never call `DeepSeekNarrator` or any LLM API inside `PlanetSimulator.update(dt)`. `llm_narrator.py` defaults to `Off` and stays strictly outside tick physics.
2. **100% Offline Frontend:** Never add external CDN `<script>` or `<link>` tags in `planet_sim/templates/index.html` or `planet_sim/static/`.
3. **Thread Safety (`z3`):** Wrap any background/test access to `server.sim` with `with sim_lock:` so `z3`'s C++ solver context is never accessed concurrently.
4. **Canonical Naming & Genesis:**
   - Homeworld display name is **Qamar** (`body_id = "homeworld"`); binary companion is **Thurayya** (`body_id = "thurayya"`).
   - `Year 0` starts with 20 founders (`10M / 10F`) in 36 starter pod berths on an uninhabitable world (`tests_founders_sdt.py`).
5. **Persistence & Pickle Safety:** Any module holding a `PriorEmbeddingSpace` reference must implement `__getstate__`/`__setstate__` to detach/re-attach `corpus_prior` for `.simworld` snapshots (`world_persistence.py`).
6. **Cross-File Synchronization (Anti-Drift Rule):** Whenever implementing changes, additions, or removals, always perform concomitant evaluation and updates across all affected directories and files (backend engines, API routes, serializers, persistence/pickles, frontend views, and docs) to minimize or prevent:
   - **Silent dead code / broken key mappings** (removed or renamed fields left dangling in UI, tests, or downstream engines);
   - **Competing sources of truth** (parallel calculations or stale duplicated constants/defaults across modules);
   - **Simulation-time & persistence drift** (unserialized runtime state, missing safe defaults for older `.simworld` snapshots, or stale cached projections).

## Allowed Core Stack
- **Numerics & Optimization:** `numpy`, `scipy` (`brentq`, `linprog`)
- **Graphs & Provenance:** `networkx`, `rdflib` (`PlanetaryKnowledgeGraph`)
- **Constraints & Law:** `z3` (with SymPy DPLL SAT fallback), `python-constraint`, `openfisca`-style statutory rules

## Verification & Maintenance
- Run `python planet_sim\tests_founders_sdt.py` after backend changes and `node --check` on `planet_sim\static\js\*.js` after frontend changes.
- Update [LOG.md](LOG.md) on meaningful module/invariant/batch changes, AND update the relevant domain docs ([master_project_details/MASTER_PROJECT_DETAILS.md](master_project_details/MASTER_PROJECT_DETAILS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [README.md](README.md)) whenever substantive edits touch their domain—even if not explicitly requested. Keep each `.md` focused on its own role without duplicating status across files.
- See `.agents/skills/` for domain-specific procedures (`terraform-sim-invariants`, `prior-embeddings-substrate`, `offline-multi-scale-ui`).
