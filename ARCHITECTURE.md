# ARCHITECTURE.md — System Design & Data Flow

## 1. Master Orchestration (`PlanetSimulator`)
`planet_sim/engine/simulator.py` coordinates all subsystems in a deterministic tick loop (`update(dt, fast_skip=..., heavy_interval=...)`):

1. **Governance & Autopilot:** Blends player sliders, civilization memetic preferences (`memetics.py`), and statutory caps (`institutions.py`), or delegates to the O(1) Autopilot Administrator.
2. **Combinatorial Tech DAG (`tech_emergence.py`):** Advances scientific principles and engineering artifacts driven by active bottlenecks (`celss_scarcity`, `eroi_deficit`, `transit_dv_bottleneck`) and Z3-verified IP vs. open-commons regimes.
3. **Planetary Physics & Coriolis Weather (`physics.py`, `atmosphere_gcm.py`):** Integrates radiative temperature, $\text{CO}_2$ / weathering, $\text{O}_2$ / oxidation sink, polar-ice melt, biomass, coupled carrying capacity $K(t)$ up to `2.0e12` (2 Trillion), and a pure-`numpy` `128×64` Coriolis atmospheric GCM (3-cell winds, ITCZ/deserts, Rossby waves, spiral typhoons, convective lightning served at `GET /api/weather`).
4. **Cliodynamics (`cliodynamics.py`):** Integrates Turchin's 5-variable SDT ODE (`N`, `E`, `W`, `S`, `psi`) with soft logistic plateauing and demographic transition.
5. **Spatial, Urban & Geopolitics (`planet.py`, `spatial_network.py`, `urban_morphology.py`, `geopolitics.py`, `knowledge_graph.py`):** Handles sea-level city relocation/abandonment, Ecumenopolis district unification (`merge_settlements_into_ecumenopolis`), `libpysal` spatial lag, `momepy`/`urbansim` morphology, and `rdflib` causal provenance.
6. **Macroeconomics, Monetary Policy, & Multi-Body Space Economy** (see [master_project_details/MASTER_PROJECT_DETAILS.md](master_project_details/MASTER_PROJECT_DETAILS.md)):
   - `macro_economy.py` & `economy_cpi.py`: Expenditure GDP (`Y = C + I + G + NX`), progressive 16-sector value-added GDP, 13-category CPI (100-yr rebase + `cpi_chain_factor`), endogenous beyond-TFP productivity, MPL real wages, bounded $r_{\text{disc}} \in [1.5\%, 28\%]$, emergent per-settlement NK Central Banks (ZLB $i \ge 0$), floating FX, and sparse `linprog` Ricardian arbitrage.
   - `solar_system_engine.py`: Qamar–Thurayya binary orbits, Keplerian transfer windows, light-lag $\tau$, and 24-node asteroid mining.
   - `celss_thermodynamics.py`: Strict mass/energy conservation for off-world habitats and ISRU propellant depots.
   - `spacer_demographics.py`: Logistic off-world colony growth (`K_colony`), low-g divergence, and tele-robotic labor friction.
   - `space_economy.py`: Launch-stack flywheel & Dual Space Architecture (`brentq`), cis-lunar `K-factor` arbitrage, stoichiometric $\text{NH}_3 + \text{O}_2 \rightarrow \text{N}_2 + 3\,\text{H}_2\text{O}$ symbiosis, Stefan-Boltzmann radiator compute ceilings, `linprog` 3-tier logistics, and chokepoint monopoly / One-World regulation.
7. **Persistence & Optional Narration (`world_persistence.py`, `llm_narrator.py`):** Exports/imports portable `.simworld` zip archives (`state.json`, `history.ttl`, `network.graphml`, `engine_snapshot.pkl`). `DeepSeekNarrator` defaults to `Off` and never runs inside tick physics.

## 2. Offline Multi-Scale Web UI (`planet_sim/static/`)
- **3D Globe (`webgpu_planet_renderer.js`, `three_offline.js`, `terrain_math.js`, `planet_lod.js`, `surface_props.js`, `renderer_3d.js`):** Three.js `0.174.0` `WebGPURenderer` + TSL (with automatic WebGL2/fallback), 6-face cube-sphere quadtree LOD, 8-slot local CC0 triplanar PBR + AO textures, `THREE.InstancedMesh` skylines/domes/roads/trees, and Ecumenopolis night-side city lights.
- **2D Map & Solar System Orrery (`renderer_map.js`, `batch3_ui.js`):** Dedicated 2D hillshaded maps per body, interactive zoomable Orrery, and toggleable Linear/Log₁₀ per-planet/per-settlement GDP/Pop/K/PSI charts.
- **Macro, Law & Navigation (`macro_ui.js`, `branched_menu.js`, `controls.js`):** `BranchedMenu` sidebar including **Central Banks**, **Exchange Rates**, **Equations & Live Vars**, **One-World Parliament**, modular Autopilot domain toggles, and Sandbox intervention animations.
