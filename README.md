# Qamar–Thurayya Multi-Scale Planet & Solar-System Simulator

An **offline-first, deterministic, torch-free** planetary and solar-system civilization simulator combining coupled atmospheric/biospheric physics, Peter Turchin's Structural-Demographic Theory (SDT), multi-body Keplerian astrodynamics, closed-loop CELSS thermodynamics, combinatorial tech emergence, formal Z3/SAT & `python-constraint` governance, `rdflib` causal provenance, and a multi-scale WebGL 3D / 2D / Solar-System Orrery web UI.

## Installation & Dependencies

Install the required Python packages via `pip` before launching (this project is 100% **torch-free**):

```powershell
pip install numpy scipy flask networkx rdflib z3-solver sympy python-constraint libpysal momepy urbansim
```

*(Note: `prior_embeddings/` and `isaac_arthur_space_economies/` are included in the repository. Large local reference clones such as `Repo_Refinements_1/`, `turchin/`, `oikoumene/`, and `OmniaCore/` are excluded via `.gitignore`.)*

## Quick Start

```powershell
python run_simulator.py
```

Open `http://127.0.0.1:5050` in any browser.

For the interactive **3D Civilization Phase-Space Map** (rotate, zoom, pan, 3D slope arrows, scenario trajectories, and live simulation marker), open `http://127.0.0.1:5050/phase_space_map`.

## Verification

```powershell
# 1. Core 20-founder genesis & SDT regression suite
python planet_sim\tests_founders_sdt.py

# 2. Frontend JS syntax check
Get-ChildItem -Path "planet_sim\static\js\*.js" | ForEach-Object { node --check $_.FullName; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }
```

## Key Documentation & Directories

| File / Directory | Purpose |
| :--- | :--- |
| [master_project_details/MASTER_PROJECT_DETAILS.md](master_project_details/MASTER_PROJECT_DETAILS.md) | Comprehensive project reference (climate, economics, space, politics & law, sociology, tech, persistence, & UI) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | High-level subsystem design, state/tick flows, and architectural trade-offs |
| [AGENTS.md](AGENTS.md) | Persistent invariants, conventions, and verification rules for coding agents |
| [LOG.md](LOG.md) | Chronological engineering log of batches, schemas, hooks, and milestones |
| [planet_sim/space_economy_spec.md](planet_sim/space_economy_spec.md) | Equations, units, and 23-episode citations for `space_economy_spec.json` |
| `planet_sim/` | Core simulation engine, Flask server (`server.py`), and offline static UI |
| `planet_sim/static/assets/textures/pbr/` | Local CC0 ambientCG PBR packs (8 slots, 32 maps) for WebGPU triplanar rendering |
| `prior_embeddings/` | Pre-computed SVD concept bundles, tradition centroids, and 6 structural axes |
| `.agents/skills/` | Focused workspace skills (`terraform-sim-invariants`, `prior-embeddings-substrate`, `offline-multi-scale-ui`) |

## Key Capabilities
- **Multi-Scale Views:** Orbital → Regional → City/District → Ground/Street **WebGPU + TSL** 3D globe (with automatic WebGL2/fallback & 8-slot triplanar PBR), dedicated 2D hillshaded maps per planet, and zoomable Solar System Orrery.
- **Macroeconomic & Monetary Core:** Per-capita Cobb–Douglas production (`EROI + Education + Variety + Geniuses`), `Y = C + I + G + (X - M)` with sovereign debt/defaults, progressive 16-sector GDP, 13-category price-cleared CPI (100-yr rebase + `cpi_chain_factor`), emergent settlement Central Banks (3-eq NK + strict ZLB `i >= 0`), floating FX, sparse `linprog` Ricardian arbitrage, and **One-World Government / Monetary Union** consolidation.
- **Thermodynamic & Institutional Stack:** Coupled atmospheric/climate physics (`2.0e12` Ecumenopolis ceiling), Turchin SDT (`N, E, W, S, psi`) with demographic transition and MPL wage anchoring, closed-loop CELSS/ISRU, combinatorial 42-node tech DAG, `z3`/CSP parliaments, and `.simworld` counterfactual branching.
