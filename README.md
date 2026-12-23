# Hamdi's Planetary Simulator

An **offline-first, deterministic, torch-free** planetary and solar-system civilization simulator combining coupled atmospheric/biospheric physics, Peter Turchin's Structural-Demographic Theory (SDT), multi-body Keplerian astrodynamics, closed-loop CELSS thermodynamics, microfounded multi-settlement macroeconomics, formal Z3/SAT & `python-constraint` governance, `rdflib` causal provenance, and an offline WebGPU/WebGL 3D + 2D + Solar-System Orrery web UI.

---

## Step-by-Step Installation Guide

1. **Clone or fork the repository:**
   ```powershell
   git clone https://github.com/Hamdisky/planetsystem.git
   cd planetsystem
   ```
2. **Verify Python 3.10+ is installed:**
   ```powershell
   python --version
   ```
3. **Install dependencies (100% torch-free) — choose one option:**
   - **Option A — Automatic prompt on launch (recommended):** Skip straight to the Run Guide below. `run_simulator.py` detects any missing packages and prompts `[Y/n]` in the terminal to download them into `requirements/packages/`.
   - **Option B — One-command local folder install:**
     ```powershell
     python install_requirements.py
     ```
   - **Option C — Standard `pip` install into your active environment:**
     ```powershell
     pip install -r requirements.txt
     ```

*(Note: `prior_embeddings/` and `isaac_arthur_space_economies/` are included in the repository. The local `requirements/` folder is excluded via `.gitignore`.)*

---

## Run Guide

1. **Start the simulator:**
   ```powershell
   python run_simulator.py
   ```
   *(If any packages are missing, confirm `Y` at the terminal prompt to install them into `requirements/packages/`.)*
2. **Open the web views in your browser:**
   - **Main Dashboard:** `http://127.0.0.1:5050`
   - **Interactive 3D Phase-Space Map:** `http://127.0.0.1:5050/phase_space_map`
3. **Stop the server:** Press `CTRL+C` in the terminal.

### Optional Verification Checks

```powershell
# 1. Core 20-founder genesis & SDT regression suite
python planet_sim\tests_founders_sdt.py

# 2. Frontend JS syntax check
Get-ChildItem -Path "planet_sim\static\js\*.js" | ForEach-Object { node --check $_.FullName; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }
```

---

## Documentation Table of Contents

| Markdown File | Usage & Description |
| :--- | :--- |
| [README.md](README.md) | Front door: installation guide, run guide, verification commands, and documentation index. |
| [master_project_details/MASTER_PROJECT_DETAILS.md](master_project_details/MASTER_PROJECT_DETAILS.md) | Comprehensive project reference covering architecture, climate, economics, space, politics & law, sociology, tech emergence, persistence, and multi-scale UI. |
| [master_project_details/NOTEBOOKLM_SOURCE_MANIFEST.md](master_project_details/NOTEBOOKLM_SOURCE_MANIFEST.md) | Manifest of 76 Tier 1 & Tier 2 local reference books (exact paths, `.txt` preference, PDF/EPUB conversion flags) for NotebookLM processing. |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Concise high-level system design, tick orchestration order, and offline UI overview. |
| [AGENTS.md](AGENTS.md) | Persistent invariants, allowed stack, naming rules, and verification rules for coding agents. |
| [LOG.md](LOG.md) | Chronological engineering log of batches, schemas, hooks, and verification results. |
| [planet_sim/space_economy_spec.md](planet_sim/space_economy_spec.md) | Equations, units, and 23-episode transcript citations paired with `space_economy_spec.json`. |
| [.agents/skills/terraform-sim-invariants/SKILL.md](.agents/skills/terraform-sim-invariants/SKILL.md) | Agent skill enforcing torch-free, zero-LLM, deterministic simulation tick invariants. |
| [.agents/skills/prior-embeddings-substrate/SKILL.md](.agents/skills/prior-embeddings-substrate/SKILL.md) | Agent skill for building, archiving, switching, and querying `prior_embeddings/` bundles. |
| [.agents/skills/offline-multi-scale-ui/SKILL.md](.agents/skills/offline-multi-scale-ui/SKILL.md) | Agent skill enforcing 100% offline WebGPU/WebGL, 2D map, Orrery, and `BranchedMenu` UI rules. |

---

## Key Capabilities
- **Multi-Scale Views:** Orbital → Regional → City/District → Ground/Street **WebGPU + TSL** 3D globe (with automatic WebGL2/fallback & 8-slot triplanar PBR), dedicated 2D hillshaded maps per planet, zoomable Solar System Orrery, and interactive 3D Phase-Space Map (`/phase_space_map`).
- **Macroeconomic & Monetary Core:** Per-capita Cobb–Douglas production (`EROI + Education + Variety + Geniuses`), `Y = C + I + G + (X - M)` with sovereign debt/defaults, progressive 16-sector GDP, 13-category price-cleared CPI (100-yr rebase + `cpi_chain_factor`), emergent settlement Central Banks (3-eq NK + strict ZLB `i >= 0`), floating FX, sparse `linprog` Ricardian arbitrage, and **One-World Government / Monetary Union** consolidation.
- **Thermodynamic & Institutional Stack:** Coupled atmospheric/climate physics (`2.0e12` Ecumenopolis ceiling), Turchin SDT (`N, E, W, S, psi`) with demographic transition and MPL wage anchoring, closed-loop CELSS/ISRU, combinatorial 42-node tech DAG, `z3`/CSP parliaments, and `.simworld` counterfactual branching.
