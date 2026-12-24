# Terraform: Master Project Details (`master_project_details/MASTER_PROJECT_DETAILS.md`)

> **Project:** Hamdi's Planetary Simulator
> **Scope:** Comprehensive technical specification covering every domain of the project: system architecture, climate & planetary physics, macroeconomics & finance, space & astrodynamics, politics & law, sociology & cliodynamics, technology & semantic AI substrates, persistence, multi-scale offline WebGPU/WebGL rendering, and API/UI controls.  

---

## Table of Contents
1. [Executive Overview, Core Invariants & Master Architecture](#1-executive-overview-core-invariants--master-architecture)
2. [Climate, Atmosphere, Hydrology, Biosphere & Planetary Terrain](#2-climate-atmosphere-hydrology-biosphere--planetary-terrain)
3. [Economics, Macroeconomics, Finance, Central Banking, FX & Trade](#3-economics-macroeconomics-finance-central-banking-fx--trade)
4. [Space, Astrodynamics, CELSS, ISRU, Asteroid Mining & Space Economy](#4-space-astrodynamics-celss-isru-asteroid-mining--space-economy)
5. [Politics, Law, Governance, Formal Verification & Institutions](#5-politics-law-governance-formal-verification--institutions)
6. [Sociology, Demography, Cliodynamics, Ideology, Organizations & Geniuses](#6-sociology-demography-cliodynamics-ideology-organizations--geniuses)
7. [Technology Emergence, Knowledge Graph, Semantic Embeddings & Persistence](#7-technology-emergence-knowledge-graph-semantic-embeddings--persistence)
8. [Multi-Scale Offline Rendering, PBR Assets & Web UI](#8-multi-scale-offline-rendering-pbr-assets--web-ui)
9. [REST API, Thread Safety, Time-Skip & Verification Suite](#9-rest-api-thread-safety-time-skip--verification-suite)
10. [Complete Module Inventory & Directory Map](#10-complete-module-inventory--directory-map)

---

## 1. Executive Overview, Core Invariants & Master Architecture

### 1.1 Vision & Scientific Design
**Terraform** is an offline-first, deterministic, multi-scale planetary and solar-system civilization simulator. Beginning at **Year 0** with **20 founders (`10M / 10F`)** housed in **36 starter pod berths** on an uninhabitable desert-ice world (**Qamar**, `body_id = "homeworld"`) orbiting in a binary Keplerian system with its golden companion (**Thurayya**, `body_id = "thurayya"`), the simulation evolves continuously across centuries and millennia toward a **2-Trillion (`2.0e12`) Planetary Ecumenopolis** and an interplanetary **Solar-System Civilization** spanning moons, asteroids, and Lagrange hubs.

Rather than relying on black-box heuristics or generative text loops, every core subsystem is grounded in explicit mathematics, formal constraint satisfaction, or physical conservation laws:
- **Numerics & Optimization:** `numpy`, `scipy` (`brentq` root-finding, `linprog` HiGHS linear programming)
- **Graphs & Provenance:** `networkx` (`DiGraph` trade/supply/social/urban layers), `rdflib` (`PlanetaryKnowledgeGraph` Turtle RDF triples)
- **Formal Constraints & Law:** `z3` (with SymPy DPLL SAT fallback), `python-constraint` (CSP), `openfisca`-style statutory rule evaluation
- **Spatial & Urban Science:** `libpysal` spatial lag weights, `momepy` / `urbansim` morphology metrics

### 1.2 Hard Runtime Invariants
1. **100% Torch-Free Engine:** `torch` is never imported anywhere in `planet_sim/`. Semantic embeddings use pre-computed NumPy SVD bundles (`prior_embeddings/`).
2. **Zero-LLM in Simulation Ticks:** `DeepSeekNarrator` (`planet_sim/llm_narrator.py`) defaults to `Off` and is strictly isolated outside `PlanetSimulator.update(dt)`.
3. **100% Offline Frontend:** Zero external CDN `<script>` or `<link>` calls in `planet_sim/templates/index.html` or `planet_sim/static/`. Three.js `0.174.0` WebGPU/TSL and 8 CC0 ambientCG PBR texture packs (32 maps) are vendored locally.
4. **Thread Safety (`z3` C++ Context):** All background/API/test access to `server.sim` is wrapped in `with sim_lock:` so `z3`'s solver context is never accessed concurrently.
5. **Pickle Safety & Portable Archives:** Any engine holding a `PriorEmbeddingSpace` / `DualPriorSubstrate` implements `__getstate__`/`__setstate__` to detach/re-attach `corpus_prior` cleanly for `.simworld` zip snapshots.

### 1.3 Master Tick Orchestration (`PlanetSimulator.update(dt)`)
`planet_sim/engine/simulator.py` coordinates all subsystems in deterministic order (with optional `fast_skip=True` and `heavy_interval` throttling during multi-millennia time-skips):

```text
1. Governance & Autopilot         (player sliders / memetics / O(1) modular Autopilot domains)
2. Combinatorial Tech DAG         (tech_emergence.py + legacy technology.py)
3. Planetary Physics & Climate    (physics.py: temp, CO2, O2, sea level, biomass, K(t))
4. Cliff / Flooding & Terrain     (planet.py: coastal relocation, abandonment, Ecumenopolis merge)
5. Turchin SDT Cliodynamics       (cliodynamics.py: N, E, W, S, psi + demographic transition)
6. Agents & Founding Lineages     (agents.py, founding_lineages.py)
7. Urban Morphology & Spatial Lag (urban_morphology.py, spatial_network.py, libpysal/momepy)
8. Geopolitics & Institutions     (geopolitics.py, institutions.py: per-state & One-World Parliaments)
9. Ideology, Orgs & Geniuses      (ideology_dynamics.py, orgs_and_geniuses.py, memetics.py)
10. Solar System & Asteroids      (solar_system_engine.py: Keplerian binary orbit, 24 mining nodes)
11. CELSS & Spacer Demographics   (celss_thermodynamics.py, spacer_demographics.py)
12. Space Economy Engine          (space_economy.py: launch stack, K-factor, heat, chokepoints)
13. Macro Economy, CPI, CB & FX   (macro_economy.py, economy_cpi.py: 16 sectors, 13 CPI, LP trade)
14. Interplanetary Law & Emergent (interplanetary_law.py, emergence_engine.py, knowledge_graph.py)
```

---

## 2. Climate, Atmosphere, Hydrology, Biosphere & Planetary Terrain

**Primary Modules:** `planet_sim/engine/physics.py`, `planet_sim/engine/planet.py`, `planet_sim/config.py`, `planet_sim/static/js/terrain_math.js`

### 2.1 Year 0 Genesis Conditions (Qamar)
Qamar starts uninhabitable so the player and Autopilot must actively terraform or enclose survival infrastructure:
- **Surface Temperature:** `-58°C` (deep cryo-desert)
- **Atmospheric Pressure:** `0.08 atm` (near-Armstrong-limit thin envelope)
- **Biomass / Habitability:** `0%`
- **Founding Population:** `20` founders (`10M / 10F`) inside `36` starter pod berths
- **Initial Crustal Mineral Stock:** `6.0e11` tons

### 2.2 Coupled Atmospheric & Biogeochemical ODEs (`PlanetaryAtmosphere` & `AtmosphericGCM`)
Each tick integrates coupled physical fluxes driving planetary habitability $\text{Hab}(t) \in [0, 1]$, paired with a pure-`numpy` **`128×64` Coriolis Atmospheric GCM** (`planet_sim/atmosphere_gcm.py`):
- **Radiative Energy Balance:** Effective surface temperature depends on stellar insolation, planetary albedo (coupled to polar ice coverage and cloud fraction), and greenhouse forcing from $\text{CO}_2$, $\text{CH}_4$, and water vapor.
- **Carbonate–Silicate Weathering Thermostat:** Negative geological feedback draws down excess $\text{CO}_2$ at high temperatures while allowing volcanic outgassing to restore equilibrium at low temperatures, preventing runaway Venusian or snowball collapse.
- **Oxygen & Oxidation Sink:** Photosynthetic/bio-engineered $\text{O}_2$ production balances against surface mineral oxidation and metabolic respiration sinks.
- **Finite Polar-Ice Melt Saturation:** Sea level rises smoothly as polar ice melts up to a finite physical reservoir cap (no infinite ocean expansion).
- **Biomass & Soil Maturation:** Primary ecological productivity responds to liquid water availability, ambient temperature, atmospheric $\text{O}_2/\text{CO}_2$, and surface radiation shielding.
- **Coriolis Circulation & Spiral Cyclones (`atmosphere_gcm.py`):** Exact spherical Coriolis parameter $f(\phi) = 2\Omega\sin\phi$ drives 3-cell Hadley/Ferrel/Polar winds (trade winds, westerlies, polar easterlies), equatorial ITCZ rain belt, ~25° subtropical desert belts, Rossby waves, and dynamic spiral typhoons (CCW in NH, CW in SH) with eyewalls, storm anvils, and convective lightning. Packs `(cloud, storm, lightning, wind_speed)` into a 32 KB `128×64` RGBA base64 texture served at `GET /api/weather`.

### 2.3 Resource Ceilings & 2-Trillion (`2.0e12`) Carrying Capacity
`PlanetaryAtmosphere.compute_resource_ceilings()` couples demography directly to hard planetary resources:
- **Crustal Mineral Ceiling (`mineral_stock_tons`):** Structural ore extracted for habitat domes and arcologies; throttles growth as `resource_scarcity` climbs unless offset by recycling or **off-world asteroid mining imports** (`annual_metals_mined_tons`, `annual_volatiles_mined_tons`).
- **Primary Energy Ceiling (`energy_ceiling`):** Combines planetary renewables, fission/fusion unlocks, and orbital solar GW beamed from Lagrange/solar arrays.
- **Water & Nutritional Ceiling (`water_food_ceiling`):** Combines open-biosphere arable yields with closed-loop hydroponic/vertical-farming multipliers.
- **Multi-Millennial Arcology Construction Taper (`scale_taper`):** Smoothly scales habitat carrying capacity $K(t)$ from `36` starter berths to **`2.0e12` (2 Trillion)** over ~25,000–50,000 years under high-tier fusion/recycling/space-import regimes.

### 2.4 Procedural World, Coastal Inundation & Ecumenopolis Merging (`planet.py`)
- **Deterministic Terrain Function:** Both backend (`ProceduralWorld`) and frontend (`TerrainMath.getTerrainHeight(lat, lon, bodyParams)`) share deterministic multi-octave/ridged noise so buildings, domes, roads, and trees never float or sink on slopes.
- **Anti-Underwater Settlement Rule (`check_city_flooding()`):** Rising `sea_level` never leaves active underwater cities. Inundated coastal cities either relocate inland to dry cells (`elevation >= sea_level + 0.028`) or are permanently marked `abandoned = True` (`population = 0`) with survivors and agents evacuated to dry settlements.
- **Ecumenopolis District Unification (`merge_settlements_into_ecumenopolis()`):** Once planetary population and milestone criteria reach the **Planetary Ecumenopolis** threshold (`500B` population), all active dry settlements merge into named districts of **`Qamar Prime Ecumenopolis`**, triggering planet-wide steel-grid/night-light shaders, global megatower lattices, and 2D district transit corridors.

### 2.5 Civilization Milestones (Exponential Scaling)
| Milestone | Threshold / Requirement | Key Effect |
| :--- | :--- | :--- |
| **Orbital Satellite Constellation** | `50M` pop | Global comms, weather forecasting, navigation bonus |
| **Equatorial Space Elevator** | `500M` pop | Dramatically lowers LEO $\Delta v$ shadow price |
| **Kardashev Type I Civilization** | `15B` pop | Planetary energy mastery, unlocks fusion/orbital grids |
| **Planetary Ecumenopolis** | `500B` pop | Merges dry settlements into `Qamar Prime Ecumenopolis` districts |
| **Stellar Dyson Swarm Node** | `1.5T` pop + K-I | Massive off-world energy & compute ceiling expansion |

---

## 3. Economics, Macroeconomics, Finance, Central Banking, FX & Trade

**Primary Modules:** `planet_sim/macro_economy.py`, `planet_sim/economy_cpi.py`, `planet_sim/space_economy.py`

### 3.1 Convexity / Concavity Optimization Discipline
Every economic objective satisfies strict curvature guarantees so equilibria admit unique global optima:
- **Strictly Concave Maximization:** CRRA consumption utility $u(c) = \frac{c^{1-\sigma}-1}{1-\sigma}$ (or $\ln c$), per-capita Cobb–Douglas production $y_t = A_{\text{endog}} k_t^\alpha \vartheta_t^{1-\alpha}$ ($0 < \alpha < 1$), and logarithmic ecological welfare $\theta_H \ln(\text{Hab}_t + 0.1)$.
- **Strictly Convex Minimization / Costs:** Power labor disutility $v(\vartheta) = \chi \frac{\vartheta^{1+\varphi}}{1+\varphi}$, convex quadratic sovereign-debt risk premium, and convex shipping/distance friction in `scipy.optimize.linprog` arbitrage.

### 3.2 Steady-State Calibrated Deep Parameters
| Parameter | Symbol | Value | Role |
| :--- | :---: | :---: | :--- |
| Capital income share | $\alpha$ | `0.36` | Sets labor share $1-\alpha = 0.64$ |
| Physical depreciation | $\delta$ | `0.06` | Annual wear in $K_{t+1} = (1-\delta)K_t + I_t$ |
| Discount factor | $\beta$ | `0.96` | Household patience & NKPC forward weight |
| Endogenous discount bounds | $[r_{\min}, r_{\max}]$ | `[1.5%, 28.0%]` | Hard stability bounds on $r_{\text{disc}}$ |
| NKPC Calvo slope | $\kappa$ | `0.18` | Sensitivity of inflation to output gap $x_t$ |

### 3.3 Per-Capita Production & Endogenous Beyond-TFP Productivity
For every settlement $s$ (on Qamar and off-world colonies), output is computed on a **per-capita** basis ($k_{s,t} = K_{s,t} / N_{s,t}$):
$$y_{s,t} = A_{\text{endog}, s, t} \, k_{s,t}^{\alpha} \, \vartheta_{s,t}^{1-\alpha} \cdot \max\!\left(0.35,\; 1 - 0.24 \min(1.2, \psi_{s,t})\right)$$
$$Y_{s,t} = \frac{y_{s,t} \, N_{s,t}}{1000} \quad (\text{in M Cr})$$

$A_{\text{endog}}$ replaces any exogenous TFP residual with observable physical & epistemic drivers:
$$A_{\text{endog}, s, t} = \frac{\ln(1 + \text{EROI}_{s,t})}{\ln(6)} \cdot \left(0.65 + 0.95 \, \text{Edu}_{s,t}\right) \cdot \left(\frac{N_{\text{variety}, s, t}}{4}\right)^{1-\alpha} \cdot \left(0.75 + 0.35 \, \bar{e}_s\right)$$
- **Growth-by-Variety ($N_{\text{variety}}$):** Implements $Y = L_Y^{1-\alpha} \int_0^N x_j^\alpha \, dj$, boosted by unlocked GDP sectors, tech level, and **`GeniusAgent` breakthroughs across all fields** (including `macroeconomist`, `natural_philosopher`, and `cultural_aesthetic`).
- **Equilibrium Real Wage (MPL / Markup):**
  $$\text{MPL}_{s,t} = (1 - \alpha)\frac{y_{s,t}}{\vartheta_{s,t}}, \qquad w_{s,t} = \frac{\text{MPL}_{s,t}}{\mu_{s,t}}, \qquad W^{\text{nom}}_{s,t} = w_{s,t} \cdot \frac{P^{\text{chained}}_{s,t}}{100}$$
  where $\mu_{s,t} \ge 1.0$ rises under unregulated private orbital chokepoint monopolies and falls under One-World regulation.
- **Endogenous $r$ vs. $g$:** $r_{s,t} = \text{clip}(\alpha Y_{s,t}/K_{s,t} - \delta,\; -0.04,\; 0.30)$. Neither $r > g$ nor $r < g$ is forced or targeted; the emergent spread $r_t - g_t$ feeds wealth inequality, ideological drift, and parliamentary coalitions.
- **Intratemporal Labor Supply:** Average work-hours share $\vartheta_{s,t} \in [0.18, 0.52]$ responds to $w_{s,t}$, class leisure preference $\chi$, and Frisch curvature $\varphi$, centered around $\bar{\vartheta} \approx 1/3$.

### 3.4 Expenditure GDP ($Y = C + I + G + NX$), Sovereign Debt & Bounded $r_{\text{disc}}$
- **Exact Expenditure Identity:**
  - $C_t$: Household consumption (excluding new housing).
  - $I_t$: Investment driven by an Euler-responsive savings rate reacting inversely to $r_{\text{disc}}$.
  - $G_t$: Government purchases (excluding transfers).
  - $X_t - M_t$: Net exports from the sparse `linprog` Ricardian arbitrage solver.
- **Deficits, Creditor Caps & ABM Elite Prudence:**
  - $\text{Deficit}_{s,t} = (G_{s,t} + \text{Debt}_{s,t} \cdot y^{\text{bond}}_{s,t}) - \text{Tax}_{s,t}$.
  - Creditor lending appetite caps sustainable `Debt/GDP` in `[0.30, 1.55]`.
  - Heterogeneous `elite_prudence` $\in [0.16, 0.92]$ means ~22% of elites are fiscally reckless (`< 0.35`): they over-borrow until breaching the cap, triggering a **Sovereign Debt Default** (clean **48% debt haircut**, banking panic, bounded `+12%` currency depreciation, `pegged_restructured` FX stabilization).
- **Conditional Convergence ("Miracle Growth") & Optimal Population Density ($\rho^*$):** Lagging settlements receive a Solow/Barro frontier tech-diffusion boost (`convergence_boost`) proportional to $(A_{\text{frontier}} - A_s) / A_{\text{frontier}}$, gated by education, trade openness `(X+M)/Y`, and local stress $\psi$. Each settlement also tracks `land_area_km2`, `pop_density`, and era/tech-scaled `ideal_density` ($\rho^*$), giving agglomeration boosts below $\rho^*$ (`density_mult`) and crowding/stress penalties above $\rho^*$ (`density_psi_drag`).
- **Soft-Bounded Endogenous Discount Rate ($r_{\text{disc}}$):**
  Uses `[1.5%, 28.0%]` as the **ideal operating band** with smooth `tanh` saturation outside it (allowing extreme sovereign-default overshoot up to ~`42%` or ultra-low-risk post-scarcity floors down to ~`0.5%` without `NaN`/`inf`), tracking `discount_band_status` (`ideal` | `below_ideal` | `crisis_overshoot`):
  $$r_{\text{raw}} = 0.025 + \phi_\psi \psi + \phi_\tau \tau + \phi_{\text{debt}} \frac{\text{Debt}}{Y} + 0.028\left(\frac{\text{Debt}}{Y}\right)^2 + \phi_{\text{pol}} \text{PolRisk}$$

### 3.5 Progressive 16-Sector Value-Added GDP
All 16 sectors unlock progressively across era, development, and tech prerequisites:

| Group | # | Sector | Unlock Trigger | Tradable |
| :--- | :-: | :--- | :--- | :-: |
| **Agriculture** | 1 | Agriculture, forestry, and fishing | Era 0 | Yes |
| **Industry** | 2 | `01.` Mining and quarrying | Era 0 | Yes |
| **Industry** | 3 | `02.` Manufacturing | Era 1 / `metallurgy` | Yes |
| **Industry** | 4 | `03.` Electricity, steam, water & waste management | Era 0 | No |
| **Industry** | 5 | `04.` Construction | Era 0 | No |
| **Services** | 6 | `01.` Wholesale & retail trade; vehicle repair | Era 1 / `writing` | No |
| **Services** | 7 | `02.` Transportation and storage | Era 1 / `navigation` | Yes |
| **Services** | 8 | `03.` Accommodation and food service activities | Era 1 / `agriculture` | No |
| **Services** | 9 | `04.` Information and communication | Era 2 / `printing` | Yes |
| **Services** | 10 | `05.` Financial and insurance activities | Era 2 / `mathematics` | Yes |
| **Services** | 11 | `06.` Real estate and ownership of dwellings | Era 1 | No |
| **Services** | 12 | `07.` Professional and business services | Era 2 / `mathematics` | Yes |
| **Services** | 13 | `08.` Public administration & defense; compulsory social | Era 2 | No |
| **Services** | 14 | `09.` Education | Era 1 / `writing` | No |
| **Services** | 15 | `10.` Human health and social work activities | Era 1 / `medicine` | No |
| **Services** | 16 | `11.` Other services | Era 1 | No |

### 3.6 13-Category Price-Cleared CPI & 100-Year Continuous Rebasing
13 sub-indices (each anchored at `Base = 100.0`, weighted average summing to `1.0`):
1. Food & Non-Alcoholic Beverages (`agriculture`)
2. Alcoholic Beverages & Tobacco (`agriculture`)
3. Clothing & Footwear (`ind_manufacturing`)
4. Housing, Water, Electricity, Gas & Fuels (`ind_utilities`)
5. Furnishings, Household Equipment & Maintenance (`ind_construction`)
6. Health (`srv_health_social`)
7. Transport (`srv_transport_storage`)
8. Information & Communication (`srv_info_comm`)
9. Recreation, Sport & Culture (`srv_other`)
10. Education Services (`srv_education`)
11. Restaurants & Accommodation (`srv_accommodation_food`)
12. Financial Services (`srv_finance_insurance`)
13. Personal Care & Miscellaneous (`srv_wholesale_retail`)

- **Walrasian Clearing:** Excess demand (class utility vs. 16-sector output + net imports) drives price adjustments.
- **100-Year Continuous Rebasing:** At `Year 100, 200, ...`, indices reset to `100.0` while multiplying `cpi_chain_factor *= old_headline / 100.0`, guaranteeing zero artificial step-drops in `inflation_pct` or real wages.

### 3.7 Heterogeneous Agent Classes & Utility
| Class | Share | CRRA $\sigma$ | Work $\chi, \varphi$ | Greed | Eco $\theta_H$ | Stress $\theta_\psi$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Agrarian & Low-Income Households** | `42%` | `1.65` | `1.25, 1.45` | `0.25` | `0.32` | `0.35` |
| **Industrial & Service Workers** | `32%` | `1.35` | `0.95, 1.20` | `0.50` | `0.24` | `0.30` |
| **Capital Owners & Corporate Investors** | `12%` | `0.85` | `0.55, 0.85` | `0.92` | `0.12` | `0.20` |
| **Public Sector & Professionals** | `14%` | `1.25` | `0.80, 1.10` | `0.45` | `0.36` | `0.40` |

$$U_{i,t} = \frac{c_{i,t}^{1-\sigma_i} - 1}{1 - \sigma_i} - \chi_i \frac{\vartheta_t^{1+\varphi_i}}{1+\varphi_i} + \theta_{i,H} \ln(\text{Hab}_t + 0.1) - \theta_{i,\psi} \psi_t$$

### 3.8 Emergent Central Banks (3-Eq NK + ZLB), Floating FX & Sparse LP Arbitrage
- **Settlement-Level CB Emergence Triggers:** (1) `sovereign_debt` (`Debt/GDP >= 14%`), (2) `currency_standardization` (dev `>= 0.26` + `mathematics`/finance unlocked), or (3) `banking_panic`.
- **3-Equation New Keynesian System (Bounded + Strict ZLB $i_t \ge 0$):**
  - Dynamic IS: $x_t = \mathbb{E}_t x_{t+1} - \frac{1}{\bar{\sigma}}(r_t - r_t^n) + \varepsilon_t^{IS}$
  - NKPC: $\pi_t = \beta \mathbb{E}_t \pi_{t+1} + \kappa x_t + u_t$ (bounded to `[-10%, +30%]`)
  - Taylor Rule: $i_t = \text{clip}(r_t^n + \pi_t + (\phi_\pi - 1)(\pi_t - \pi^*) + \phi_x x_t,\; 0.0,\; 0.32)$
  - **4 Strategies:** *Inflation Hawk* (`1.85, 0.25`), *Dual Mandate* (`1.50, 0.55`), *Growth Dove* (`1.18, 0.80`), *Crisis Stabilizer* (`1.35, 0.65`).
- **Floating FX & Monetary Union:** Per-tick log FX swings bounded to $\pm 12\%$ within `[0.20, 8.00]`, driven by inflation differentials, UIP interest-rate differentials, and `NX`. On **Monetary Union** / **One-World Government**, all currencies unify into **`QMU` (`1.0000`)**.
- **Sparse `linprog` Ricardian Arbitrage:** Solves top 16 settlements by GDP (up to 3 destinations each) every tick in normal play and **year-by-year** during `time_skip`, maximizing comparative-advantage + real FX spread net of convex transport costs ($c + 0.25c^2$). Exported as `settlement_arbitrage_trade` in `.simworld` `network.graphml`.

---

## 4. Space, Astrodynamics, CELSS, ISRU, Asteroid Mining & Space Economy

**Primary Modules:** `planet_sim/solar_system_engine.py`, `planet_sim/celss_thermodynamics.py`, `planet_sim/spacer_demographics.py`, `planet_sim/space_economy.py`, `planet_sim/space_economy_spec.json`, `planet_sim/space_economy_spec.md`

### 4.1 Binary Solar System & Multi-Body Colony Network (`solar_system_engine.py`)
- **Keplerian Binary System:** **Qamar** (`body_id = "homeworld"`) and **Thurayya** (`body_id = "thurayya"`) orbit their shared center of mass via standard Keplerian binary mechanics (`step_binary_orbit(dt)`).
- **Colonized Bodies & Orbital Hubs:** Each body carries its own dedicated surface map, named `settlements` (`buildings_count`, `role`, `lon`, `lat`), transfer $\Delta v$, and two-way light-lag $\tau$:
  - `homeworld` (Qamar), `thurayya` (Thurayya), `ares_basin`, `cislunar_depot`, `vulcan_forge`, `belt_transfer_hub`, `jovian_titan`, `helios_ice_moon`, `low_orbit_ring`, `L1_mirror_hub`, `L4_shipyard`.
- **24-Node Asteroid Belt & Mining Operations:** Keplerian NEO and Main-Belt `asteroid_nodes` actively harvested by autonomous/crewed mining drones shipping metals and volatiles back to colonies and Qamar, lifting crustal resource ceilings.

### 4.2 Closed-Loop CELSS Thermodynamics (`celss_thermodynamics.py`)
Tracks strict mass & energy conservation for every off-world habitat and ISRU propellant depot:
- Closed-loop $\text{O}_2 / \text{CO}_2 / \text{H}_2\text{O} / \text{N}_2$ ledgers with `cumulative_import_input_kg` verification.
- Volatile symbiosis: lunar/asteroid regolith smelting byproduct $\text{O}_2$ reacts with imported ammonia:
  $$2\,\text{NH}_3 + 1.5\,\text{O}_2 \rightarrow \text{N}_2 + 3\,\text{H}_2\text{O}$$
  replenishing habitat nitrogen buffer gas and water reserves without violating mass conservation.

### 4.3 Spacer Demographics (`spacer_demographics.py`)
- Off-world logistic growth (`K_colony`) constrained by local CELSS mass, energy, and propellant supply.
- **Low-G Biological Divergence:** Tracks multi-generational adaptation to lunar/Martian/orbital gravity wells.
- **Tele-Robotic Labor Friction:** Light-lag $\tau$ shifts colonies from Earth/Qamar telepresence toward autonomous robotics and local labor.

### 4.4 Deterministic Space Economy (`space_economy.py`, 39 Parameters)
Built from 23 space-economy transcripts (`isaac_arthur_space_economies_20261214_222932`):
1. **Gravity-Well Shadow Price:** Tsiolkovsky ratio $R = \exp(\Delta v / (I_{sp} g_0))$ distinguishes Qamar-to-LEO ($9.4\text{ km/s}$, ~\$2M/t heavy lift) from lunar orbit ($1.6\text{ km/s}$), NEAs ($5\text{ km/s}$, $R\approx 2.9$), and the Main Belt ($15\text{ km/s}$, $R\approx 20$).
2. **Reusability Flywheel & Dual Space Architecture:** Booster amortization vs. refurbishment & payload penalty; fixed megastructures (mass drivers, skyhooks, launch loops, space elevators, orbital rings) break even via `scipy.optimize.brentq` using the bounded endogenous discount rate $r_{\text{disc}}$, while reusable rockets retain a complementary ~`18%` share.
3. **Cis-Lunar $K$-Factor Propellant Arbitrage:** $K = C_{\text{ISRU}} / C_{\text{launch}}$. Once $K < 1.0$, Lagrange LOX/LH2 depots undercut planetary launch.
4. **Radiative Waste-Heat Compute Ceiling:** Co-located solar orbital AI compute is hard-capped by vacuum Stefan–Boltzmann rejection ($Q_{\text{rad}} = \varepsilon \sigma A T^4$).
5. **Market-Glut Paradox:** Large asteroid precious-metal deliveries crash commodity prices, pivoting off-world mining toward `$10,000/t` orbital bulk steel and paraterraforming real estate.
6. **Chokepoint Monopolies & Trust-Busting:**
   - *Unregulated (`unregulated_first_degree_pd`):* Private operators of single orbital rings / Lagrange depots practice first-degree price discrimination, raising markup $\mu_t$.
   - *Regulated (`one_world_regulated`):* One-World Government caps monopoly rents ($\le 0.14$) and bans company scrip.
7. **Formal Verification:** `z3` / SymPy DPLL SAT checks (`verify_space_economy_invariants_sat()`) and `python-constraint` OpenFisca tariff/royalty/commons-dividend solver (`solve_charter_tariff_csp()`).

---

## 5. Politics, Law, Governance, Formal Verification & Institutions

**Primary Modules:** `planet_sim/engine/institutions.py`, `planet_sim/engine/geopolitics.py`, `planet_sim/interplanetary_law.py`, `planet_sim/ideology_dynamics.py`

### 5.1 Differentiated Per-State Parliaments, 7-Form `(E, L, J)`, Selectorate Theory & One-World Federation
- **7 Mutually Exclusive Horizontal Government Forms (`config.py`, `institutions.py`):** `parliamentary` (with optional `ceremonial_monarch`), `presidential`, `semi_presidential`, `directorial`, `absolute_monarchy` (hereditary lineage succession), `dictatorship` (non-hereditary fused power), and `theocratic` (jurist-guardian veto). Orthogonal axes track `vertical_structure` (`unitary`/`federal`/`confederal`/`municipalist_council`), `party_system` (`multiparty`/`two_party`/`one_party`), and continuous `technocracy_index` `[0, 1]`.
- **Quantitative Separation-of-Powers Balance `(E, L, J)`:** Dynamic Executive, Legislative, and Judicial shares (`E + L + J == 1.0`) driven by war, unearned rents, crisis PSI, federalism, and rule of law.
- **Selectorate Theory (`sel_W`, `sel_W_eff`, `sel_S`, `sel_ratio`):** Explicitly prefixed to stay isolated from SDT `W`/`S`. Models Top-1% wealth & `founding_lineages` HHI capture (`sel_W_eff`), loyalty norm (`1 − sel_W_eff/sel_S`), discretionary kleptocratic slack (`R − M`), public (`x`) vs. private (`g`) goods allocation, terrestrial PSNR vs. outer-space common-heritage unearned rents (`unearned_rent_eff`, asteroid glut shock `Δhazard_glut`), war efficiency (`η_war`), `optimal_tax_rate`, and `democratic_lock_in`.
- **Apex Courts, Bobbitt's 6 Modalities & Non-Binary Precedent DAG (`institutions.py`, `orgs_and_geniuses.py`):** Each sitting Justice carries a lineage-linked portrait, frozen formative vector $\vec{z}_{\text{form}}$, 6 Bobbitt weights, normalized Shannon entropy $H(w)$, and a **7-type non-overlapping philosophy label** (`Proportionality / Multi-Valenced Balancer` when $H > 0.90$, else nearest 6D prototype across `Originalist`, `Textualist / Neo-Formalist`, `Common-Law Precedentialist`, `Structuralist`, `Principled Interpretivist`, `Legal Pragmatist`). Includes Rossiter crisis hysteresis (`H_crisis`), `nondelegation_gate`, `exec_const_drag`, Ackerman intra-tenure realignment (`PSI > 0.70`), Originalist `founding_vec` anti-precedent overruling, non-binary `cites`/`distinguishes`/`narrows`/`overrules` DAG edges, **dual-channel corpus citations** (`temp_20261224_062026` vs. `isaac_arthur_space_economies_20261214_222932`), **6-axis climate-shifted Overton Windows**, and promotion of paradigm-shifting justices into **Geniuses** (`domain="constitutional_jurist"`).
- **Executive Leaders ("Face per Government"):** Deterministic lineage-linked leaders (`founding_lineages.py`) rendered as offline procedural SVG portraits in `#tab-laws`, with age/illness/approval/cohabitation/survival hazards, coup/impeachment/no-confidence/hereditary succession, and rolling `former_leaders` history.
- **Independent State Parliaments (`institutions.py`):** While sovereign states remain fragmented, each state maintains a dynamic odd-seat parliament computed via `compute_parliament_seats()` (`[5, 1499]`, scaling with active political population, $\Phi_{\text{regime}} \cdot \Phi_{\text{state}} \cdot \Phi_{\text{spatial}}$, and codified/uncodified constitutional amendment gates $\Gamma_{\text{collapse}}, \Gamma_{\text{drift}}, \Gamma_{\text{align}}$), displaying the live evolving Ideology doctrinal factions in an inline SVG **hemicycle (semicircle)**.
- **Emergent One-World Government:** Triggered by Ecumenopolis unification, Rule-of-Law convergence ($\ge 0.78$), or explicit Sandbox proclamation. Forms a dynamic odd-seat **One-World Parliament** (`compute_parliament_seats()`, `[5, 1499]`, `maj = total_seats // 2 + 1`), aggregates live Ideology faction seats, nests individual states as federated sub-units, enables the **Monetary Union (`QMU`)**, and regulates orbital chokepoints.
- **Cached `z3` / CSP Coalitions:** Per-state coalition solutions cache under `_coalition_cache_sig` and re-solve only when $\psi$, seats, or constitutional invariants cross a delta threshold (always inside `sim_lock`).

### 5.2 Constitutional Rules & Formal Legal Engines
- **Hard SAT/SMT Invariants (`z3` + SymPy DPLL fallback):** Prevents contradictory statutory enactments (e.g., anti-chokepoint caps, anti-company-scrip protections, radiator waste-heat safety ceilings, dual-use mass-driver safeguards).
- **OpenFisca-Style Statutory Rules:** Evaluates tax rates, resource royalties, commons dividends, automation levies, and carbon/emissions pricing deterministically.
- **Interplanetary Law (`interplanetary_law.py`):** Models overlapping colonial legal pluralism, orbital jurisdiction conflicts, *ultra vires* judicial rulings, and Kessler debris liability regimes.

### 5.3 Geopolitics (`geopolitics.py`)
Tracks inter-state borders, diplomacy, resource competition, annexation/consolidation thresholds, treaties, and war/peace pressures driven by scarcity and stress $\psi$.

---

## 6. Sociology, Demography, Cliodynamics, Ideology, Organizations & Geniuses

**Primary Modules:** `planet_sim/engine/cliodynamics.py`, `planet_sim/engine/agents.py`, `planet_sim/founding_lineages.py`, `planet_sim/ideology_dynamics.py`, `planet_sim/engine/memetics.py`, `planet_sim/orgs_and_geniuses.py`, `planet_sim/era_progression.py`, `planet_sim/emergence_engine.py`

### 6.1 Turchin Structural-Demographic Theory (`SDTEngine`)
Integrates the coupled 5-variable SDT ODE with soft logistic plateauing:
- **$N$ (Population):** Grows toward coupled carrying capacity $K(t)$ with multi-factor **demographic transition** (fertility dampened by **education**, **urbanization**, and **high-income saturation**—preventing artificial Malthusian boom-bust cycles in wealthy arcologies).
- **$E$ (Elite Population / Overproduction):** Tracks elite credential inflation and competition for scarce positions.
- **$W$ (Real Wage / Popular Well-Being):** Anchored smoothly to **Marginal Product of Labor ($\text{MPL}_t / \mu_t$)** linked via 13-category CPI purchasing power.
- **$S$ (State Fiscal Health):** Tracks tax capacity, administrative overhead, and sovereign debt burden.
- **$\psi$ (Political Stress Index):** Emergent composite of elite overproduction, stagnant real wages, and fiscal fragility—driving unrest, policy shifts, and revolutions.

### 6.2 Founding Lineages & Representative Agents
- `founding_lineages.py` and `agents.py` trace the 20 original founders (`10M / 10F`) through multi-generational households, migration away from flooded cities, faction affiliation, and class membership.

### 6.3 Ideology Dynamics, Memetics & Era Progression
- **Ideology Drift (`ideology_dynamics.py`):** Shifts polities along 6 structural axes grounded in the semantic embedding substrate (`prior_embeddings/`) and driven by endogenous $r - g$, inequality, and stress $\psi$.
- **Memetics (`memetics.py`):** Captures cultural preference propagation (ecology vs. growth, commons vs. syndicate) that interacts with player sliders and Autopilot.
- **Era Progression (`era_progression.py`):** Advances historical eras from pod survival through agrarian/industrial/information/orbital/arcology ages, unlocking GDP sectors, governance capacities, and tech tiers.

### 6.4 Organizations, `GeniusAgent` Breakthroughs & Sector Emergence
- **`orgs_and_geniuses.py`:** Models rival organizations (commons/waqf, capitalist syndicates, orbital trusts, academies) and spawns `GeniusAgent` figures across **all intellectual fields**:
  - `jurist`, `theologian_mystic`, `political_economist`, **`macroeconomist`**, `systems_scientist`, **`natural_philosopher`**, and **`cultural_aesthetic`**.
  - Breakthroughs directly boost endogenous TFP variety $N_{\text{variety}}$ (`macro_economy.py`), tech discovery, and institutional evolution.
- **`emergence_engine.py`:** Tracks emergent sector health (`TradeLogistics`, `EnergyGrid`, etc.) and macro paradigm shifts.

---

## 7. Technology Emergence, Knowledge Graph, Semantic Embeddings & Persistence

**Primary Modules:** `planet_sim/tech_emergence.py`, `planet_sim/engine/technology.py`, `planet_sim/engine/knowledge_graph.py`, `planet_sim/prior_loader.py`, `build_prior_embeddings.py`, `planet_sim/world_persistence.py`, `planet_sim/llm_narrator.py`

### 7.1 Combinatorial Tech DAG (`tech_emergence.py`)
- 42-node combinatorial DAG of scientific principles and engineering artifacts (alongside the 26-tier research progression readout).
- Steered by active physical bottlenecks (`celss_scarcity`, `eroi_deficit`, `transit_dv_bottleneck`), `GeniusAgent` output, zero-G orbital semiconductor R&D bonuses, and Z3-verified IP vs. open-commons regimes.

### 7.2 RDF Causal Knowledge Graph (`knowledge_graph.py`)
Uses `rdflib` to maintain queryable Turtle RDF provenance linking physical, economic, and institutional factors (e.g., `Factor_cislunar_k_factor_arbitrage`, `Factor_launch_megastructure_amortization`, `Factor_radiator_waste_heat_ceiling`, `Factor_chokepoint_monopoly_trustbust`, `Factor_post_scarcity_black_market`).

### 7.3 Dual-Bundle Offline Semantic Embeddings (`prior_loader.py`)
- Built offline by `build_prior_embeddings.py` into NumPy SVD archives under `prior_embeddings/` (zero PyTorch at runtime).
- **`DualPriorSubstrate`** keeps two incompatible vector spaces strictly isolated (never blended):
  - **Doctrinal / Legal Channel:** e.g., `Law_Section_20261213_000042` (`21,000` chunks)
  - **Space Economy Channel:** `isaac_arthur_space_economies_20261214_222932` (`227` chunks × `128` dims)

### 7.4 Portable `.simworld` Snapshots (`world_persistence.py`)
Exports/imports self-contained `.simworld` zip archives containing:
- `state.json` — full UI-facing state snapshot
- `history.ttl` — `rdflib` RDF causal provenance graph
- `network.graphml` — multi-layer `networkx` export including `space_economy_supply` and `settlement_arbitrage_trade`
- `engine_snapshot.pkl` — pickled simulator state (with `corpus_prior` detached/re-attached cleanly via `__getstate__`/`__setstate__`)

---

## 8. Multi-Scale Offline Rendering, PBR Assets & Web UI

**Primary Files:** `planet_sim/templates/index.html`, `planet_sim/static/vendor/three/*`, `planet_sim/static/assets/textures/pbr/*`, `planet_sim/static/js/*.js`, `planet_sim/static/css/*.css`

### 8.1 WebGPURenderer + TSL & Automatic WebGL2 Fallback
- Vendors official **Three.js `0.174.0`** (`three.core.min.js`, `three.webgpu.min.js`, `three.tsl.min.js`) locally via `<script type="importmap">`.
- `webgpu_planet_renderer.js` initializes `WebGPURenderer` with `ACESFilmicToneMapping` and TSL node materials, falling back seamlessly to WebGL2 / legacy `PlanetRenderer3D` / 2D Canvas when WebGPU is unavailable.
- **8-Slot Local CC0 ambientCG Triplanar PBR (`82.41 MB`, 32 maps):**
  - `1K-JPG`: `Ground111`, `Rock064`, `Grass005`, `Ground054`, `Snow015`
  - `2K-JPG`: `Asphalt033`, `Metal064`, `Concrete049`
  - Floating-origin-invariant planet-space `triplanarTexture` sampling with proper `sRGB` (albedo) vs. `linear` (normal/roughness/metalness/AO) color spaces and procedural fallback.

### 8.2 Altitude-Gated Multi-Scale LOD (in Planet Radii $R$)
| Altitude Band | Range | Active Geometry & Shaders |
| :--- | :--- | :--- |
| **ORBITAL** | `alt > 0.45` | 6-face Cube-Sphere Quadtree LOD (`maxLevel=8`, `185`-patch LRU cache), TSL ocean/atmosphere/clouds, 2,200-star skyfield, binary companion |
| **REGIONAL** | `0.14 < alt <= 0.45` | Polity/$\psi$ overlays, global settlement skylines (`900` instances), geodesic domes (`220` instances) |
| **CITY / DISTRICT** | `0.032 < alt <= 0.14` | Terrain-snapped road grids (`140` instances), urban blocks (`320` instances) with lit TSL facades |
| **GROUND / STREET** | `alt <= 0.032` | Floating-origin frame + wind-swaying multi-branch trees (`420` instances) and vegetation tufts (`500` instances), `prefers-reduced-motion` aware |

### 8.3 2D Surface Maps, Solar System Orrery & `BranchedMenu` HUD
- **`MapRenderer2D` (`renderer_map.js`):** Dedicated 360×180 NW-hillshaded 2D surface map per planet/moon/hub with bathymetry, coastal surf, settlement skylines, and Ecumenopolis corridors.
- **Solar System Orrery (`batch3_ui.js`, `networks_ui.js`):** Cursor-centered scroll-wheel zoom (`0.55x–45x`), drag-pan, 440-star background, orbiting Asteroid Belt + 24 named resource asteroids, and animated mining drones + cargo freighters.
- **`BranchedMenu` (`branched_menu.js`, `branched_menu.css`):** Offline collapsible SVG tree sidebar organizing all panels:
  - **Terraform (`tab-terra`):** Atmospheric levers, resource budget, and live `128×64` Coriolis GCM weather readout (cyclones, cloud cover, wind, storm/lightning peaks).
  - **Economy (CPI):** 13-category CPI bars, 100-yr rebase badge, $C+I+G+NX$ & 16-sector GDP, Batch 13A/B **Inequality, Crisis & Biophysical Exchange** card (Sufficiency Welfare, Slanina Gini/Top-1%/10%, Piketty $\alpha_{\text{eff}}/\beta/b$, Care Stock $\Psi$, Cloud Rent, Ising $\langle S \rangle$, Hornborg ledger), Batch 13C **Urban Scaling & Complex Systems** card (Kuramoto $R$, $t_c$ singularity, Ashby variety, Sterman vintage lag, ghost work), inflation/rate charts, Linear/Log₁₀ toggles, and Space Economy card.
  - **Central Banks (`tab-cb`):** Monetary Union banner, per-settlement CB trigger/strategy/$i_t \ge 0$/$r_t^n$/debt.
  - **Exchange Rates (`tab-fx`):** Floating bilateral FX table & sparse LP arbitrage flows.
  - **Equations & Live Vars (`tab-equations`):** Inside Tools & Sandbox—searchable live inspector of all **14 active cross-domain equations** (Batches 11–13C & Dynamic Parliament) with live variable values and a `3D Phase Space ↗` link to `/phase_space_map`.
  - **Laws (`tab-laws`):** Dynamic odd-seat per-state parliaments (`S_t / target / maj / codified`), nested under the dynamic **One-World Government Parliament** when proclaimed, plus the Batch 13C **State Power, Narrow Corridor & Guardrails** card (`S/L/A`, `'aṣabiyyah`, Alatas corruption, $T_{\text{mut}}/F_{\text{inst}}$, Dalio reserve privilege/run risk, municipalism).
  - **Ideology (`tab-ideology`):** Doctrinal/space corpus retrieval, schisms/syncretisms, and Batch 13C **Gramsci/Hall/Laclau Hegemonic Articulation** card.
  - **Solar System (`tab-solar`):** Orrery, CELSS/ISRU depots, spacers, Kessler debris, and Batch 13C **Legal Pluralism & Stone Ecosystem Standing (SAT)** card.
  - **God Mode (`tab-god`):** Viewport Sandbox Intervention Animations (`utility_shift_commons`, `utility_shift_syndicate`, `banking_panic`, `form_monetary_union`, `proclaim_one_world_gov`, `bootstrap_orbital_cloud`, `launch_colony`, `black_swan`, `spawn_genius`).
  - **Controls:** Modular `autopilot_domains` checkboxes (`terraforming`, `economy`, `utility`, `diplomacy`) and `⏭ Skip Time` modal (`#timeskip-progress-modal`).

---

## 9. REST API, Thread Safety, Time-Skip & Verification Suite

All Flask routes in `planet_sim/server.py` guard `server.sim` access with `with sim_lock:`:
- `GET /` — Offline web dashboard
- `GET /api/tick` — Live tick telemetry snapshot (`get_tick_state()`)
- `GET /api/weather` — Live `128×64` Coriolis GCM weather snapshot + 32 KB RGBA base64 cloud/storm/lightning/wind texture (`sim_lock`-protected).
- `GET /phase_space_map` / `GET /api/phase_space_data` — Interactive offline 3D phase-space explorer (`planet_sim/templates/phase_space_map.html`) & live marker telemetry.
- **Batch 13A/13B/13C Core, Politics, Law & Systems (`macro_economy.py`, `physics.py`, `institutions.py`, `interplanetary_law.py`, `ideology_dynamics.py`):** Upgrades per-capita production to **CES ($\sigma_s > 1$)** preserving $\mathcal{D}_\psi(\psi_{s,t})$ with care stock $\Psi_{s,t}$, Aghion $\Phi_{\text{comp}}$, overshoot $\Omega_{\text{eco}}$, terrestrial **Cloud Rent**, distributional $\text{MPC}_s(u_s)$, **Piketty** ($\alpha_{\text{eff}}, \beta, b$), inter-tick **Goodwin** + **Slanina** kinetic wealth tails, **Bornholdt Ising + Cusp catastrophe** ($D_{\text{cusp}}$), **Krugman/Amin** labor immobility & **Hornborg Biophysical Trade Ledger**, **Jevons rebound** + material floor, **Sufficiency Welfare**, **Bettencourt SAMI / singularity pressure**, **Ashby variety**, **Kuramoto sync**, **Sterman vintage lag**, **ghost work**, **Narrow Corridor** 4-state classifier, `'aṣabiyyah`/corruption/guardrails, **Stone ecosystem standing** (genuine non-tautological Z3 SAT check), plural jurisdictions, and **Gramsci/Hall/Laclau** hegemonic articulation.
- **Batches 13D/13E Unification & Deduplication (`config.py`, `sim_shared.js`, `world_persistence.py`, `server.py`):** Centralizes `E_BASELINE_RATIO`, `AUTOPILOT_TARGET_H2O`, and `CHECKPOINT_EVENT_MAP`; synchronizes Ideology faction seats dynamically to `institutions.total_seats`; makes `InstitutionsManager` canonical owner of `rule_of_law_L`; routes `space_economy` price wedges into `macro_economy` and volatile injections through `celss.inject_external_volatiles()`; bounds sovereign `debt_to_gdp <= 2.50`; adds `__getstate__`/`__setstate__` on all `PriorEmbeddingSpace` holders; adds `sim_shared.js` offline helpers; and exposes live `live_trail` history in `/api/phase_space_data`.
- `GET /api/macro` — Disaggregated 16-sector GDP, $C+I+G+NX$, 13-CPI, debt, FX, CBs, equations
- `GET /api/central_banks` — Per-settlement CBs & Monetary Union status
- `GET /api/fx` — Bilateral FX rates & sparse `linprog` trade flows
- `GET /api/equations` — Live equations & variable values
- `GET /api/economy` / `GET /api/space_economy` / `GET /api/space_economy/spec` — CPI history & 39-parameter spec
- `GET /api/prior/runs` / `POST /api/prior/query` — Dual-bundle semantic embedding retrieval
- `POST /api/controls` — Sliders & modular `autopilot_domains`
- `POST /api/time_skip` — Adaptive coarse-step fast-forward (`PlanetSimulator.fast_forward(years)`)
- `POST /api/reset` — Clean Year 0 reset

### Verification Commands
```powershell
# 1. Core 20-founder genesis & SDT regression suite
python -u planet_sim\tests_founders_sdt.py

# 2. Frontend JS syntax check (all files)
Get-ChildItem planet_sim\static\js\*.js | ForEach-Object { node --check $_.FullName; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }

# 3. Launch offline dashboard
python run_simulator.py
```

---

## 10. Complete Module Inventory & Directory Map

| Path | Domain | Responsibility |
| :--- | :--- | :--- |
| `run_simulator.py` | Entry | Launches Flask server at `http://127.0.0.1:5050` |
| `build_prior_embeddings.py` | Embeddings | Offline SVD bundle builder (`prior_embeddings/`) |
| `planet_sim/config.py` | Config | Global constants, `MILESTONES`, genesis defaults |
| `planet_sim/server.py` | Web/API | Thread-safe (`sim_lock`) Flask routes |
| `planet_sim/world_persistence.py` | Persistence | `.simworld` zip archive export/import |
| `planet_sim/engine/simulator.py` | Core | `PlanetSimulator` tick orchestrator & `fast_forward` |
| `planet_sim/engine/physics.py` | Climate | Atmosphere, greenhouse, weathering, $K(t)$ ceilings |
| `planet_sim/engine/planet.py` | Terrain | Grid, sea-level flooding/evacuation, Ecumenopolis merge |
| `planet_sim/engine/cliodynamics.py` | Sociology | Turchin 5-variable SDT ODE & demographic transition |
| `planet_sim/engine/agents.py` | Agents | Representative households & migration |
| `planet_sim/founding_lineages.py` | Sociology | 20-founder multi-generational lineage tracker |
| `planet_sim/engine/spatial_network.py` | Spatial | `libpysal` spatial weights & lag |
| `planet_sim/engine/urban_morphology.py` | Urban | `momepy` / `urbansim` district morphology |
| `planet_sim/engine/geopolitics.py` | Politics | Borders, diplomacy, treaties, conflict |
| `planet_sim/engine/institutions.py` | Politics/Law | Per-state & One-World parliaments, statutory rules |
| `planet_sim/engine/memetics.py` | Sociology | Cultural preference propagation |
| `planet_sim/engine/optimizer.py` | Optimization | Deterministic allocation helpers |
| `planet_sim/engine/technology.py` | Tech | Legacy tech tree progression |
| `planet_sim/tech_emergence.py` | Tech | Combinatorial 42-node DAG & bottleneck steering |
| `planet_sim/engine/knowledge_graph.py` | Provenance | `rdflib` causal Turtle RDF graph |
| `planet_sim/macro_economy.py` | Economics | 16-sector GDP, 13-CPI, debt, FX, NK CBs, LP trade |
| `planet_sim/economy_cpi.py` | Economics | CPI history & dashboard synchronization |
| `planet_sim/space_economy.py` | Space/Econ | Launch stack, K-factor, waste-heat, chokepoints, Z3 |
| `planet_sim/space_economy_spec.json/.md` | Space/Econ | 39-parameter spec citing 23 corpus episodes |
| `planet_sim/solar_system_engine.py` | Space | Keplerian binary orbits, hubs, 24 asteroid mines |
| `planet_sim/celss_thermodynamics.py` | Space | Closed-loop mass/energy & $\text{NH}_3$ symbiosis |
| `planet_sim/spacer_demographics.py` | Space/Soc | Off-world logistic growth, low-g & tele-robo friction |
| `planet_sim/interplanetary_law.py` | Law | Colonial legal pluralism & debris liability |
| `planet_sim/ideology_dynamics.py` | Politics/Soc | 6-axis drift & cached `z3`/CSP coalitions |
| `planet_sim/orgs_and_geniuses.py` | Sociology | Rival organizations & all-field `GeniusAgent`s |
| `planet_sim/emergence_engine.py` | Systems | Macro sector health & paradigm shifts |
| `planet_sim/era_progression.py` | History | Historical era advancement |
| `planet_sim/prior_loader.py` | Embeddings | `DualPriorSubstrate` offline SVD query layer |
| `planet_sim/llm_narrator.py` | Narration | Optional `Off`-by-default narrator outside ticks |
| `planet_sim/tests_founders_sdt.py` | Tests | 20-founder genesis & SDT regression suite |
| `planet_sim/static/js/webgpu_planet_renderer.js` | UI/3D | `WebGPURenderer` + TSL + 8-slot triplanar PBR |
| `planet_sim/static/js/planet_lod.js` | UI/3D | Cube-sphere quadtree LOD shaders |
| `planet_sim/static/js/surface_props.js` | UI/3D | Instanced skylines, domes, roads, swaying trees |
| `planet_sim/static/js/terrain_math.js` | UI/3D | Shared deterministic `getTerrainHeight` |
| `planet_sim/static/js/renderer_3d.js` | UI/3D | Legacy WebGL fallback & camera controls |
| `planet_sim/static/js/renderer_map.js` | UI/2D | Per-body 360×180 hillshaded 2D maps |
| `planet_sim/static/js/macro_ui.js` | UI | Central Banks, Exchange Rates, Live Equations |
| `planet_sim/static/js/batch3_ui.js` | UI | Orrery, Economy, Space Economy, Laws cards |
| `planet_sim/static/js/charts.js` | UI | Per-planet/settlement Linear & Log₁₀ charts |
| `planet_sim/static/js/networks_ui.js` | UI | Knowledge/prior query & network graphs |
| `planet_sim/static/js/branched_menu.js` | UI | Collapsible SVG tree sidebar |
| `planet_sim/static/js/controls.js` | UI | Sliders, Autopilot toggles, Time-Skip modal |
| `planet_sim/templates/index.html` | UI | 100% offline dashboard HTML & local importmap |

---

## Batch 15 Update — Consolidated Technology Domain, Equations N1–N5 & True Branching Tech Tree

- **Active Engine:** `CombinatorialTechEngine` (`planet_sim/tech_emergence.py` + `planet_sim/tech_catalog_206.py`, **206 nodes, 401 edges, `T0`–`T6`**, acyclic DAG preserving all 26 Base `TECH_TREE` IDs, 8 principles, 8 spacefaring artifacts, and 31 megastructures). Legacy `TechnologyEngine.update()` is deprecated.
- **Sagan Kardashev Float & Milestone Ages (Batch 17):** Continuous $K(t) = (\log_{10}(P_{\text{eff}}) - 6)/10$ driven by absorption-weighted $P_{\text{cap}}(t)$ + megastructure build-out $\eta_{m,t} \in [0, 1]$ (`eq_kardashev_sagan`, Equation #19); 11 `kardashev_min`-gated milestones disciplined across **Kardashev-0** (`K-0.15`–`K-0.85`), **Kardashev-1** (`K-1.00`–`K-1.70`), and **Kardashev-2** (`K-2.00`–`K-2.55`).
- **Canonical vs. Composite Tech Levels:** `canonical_tech_level` (Base 26) gates legacy spaceflight/org fallbacks (`0.85`, `0.90`, `1.35`, `1.65`, `1.85`); `composite_tech_level` (All 42, aliased to `total_tech_level`) feeds variety & telemetry.
- **Fixed Bottleneck & Diffusion Wiring:** Populated `deep_space_lag` from orbital two-way light-lag $\tau$; wired `spatial_network` trade/alliance weights $W_{ij}$ and doctrine cosine compatibility into `_diffuse_across_networks()`.
- **New Equations (N1–N5, exposed in `/api/equations` #17–#18):**
  - **N1 (Absorption $\mathcal{A}_{s,k,t}$):** Scales realized `variety_n` & $A_{\text{endog}}$ via workforce education, scarcity headroom, and IP compatibility.
  - **N2 (Doctrine Fork Speciation $\mathbf{d}_{s,t}, \Delta_{\text{fork}}$):** Tracks `balanced` / `distributed_autonomy` / `centralized_scale` / `bio_regenerative` divergence across lag $\tau$, scarcity, and ideology.
  - **N3 (Monoculture Hazard $H_{\text{mono}}$):** Feeds productivity reliability drag (`macro_economy.py`) and systemic `coupling_tightness` (`emergence_engine.py`).
  - **N4 (Stranded Capital $\Xi_{\text{strand}}$):** Adds incumbent lock-in drag on $\Phi_{\text{comp}}$ and obsolescence write-down on $\delta_K$.
  - **N5 (Dual-Use Proliferation $\Pi_{\text{dual}}$):** Coupled to safeguard `treaty_coverage` from `interplanetary_law.py`.
- **UI Tree (`#tech-tree-modal`):** 100% offline fullscreen trunk-to-canopy Bézier tree driven solely by `dag_summary_dict()` (`tree_edges` + `bridge_edges`); hardcoded 26-chip HTML and manual `nameToId` retired.

---

## Batch 18 Update — Split Population Caps, Off-World Sovereignty, Diverse Geniuses & Trade Route Inspector

- **Split Capacity & Off-World Sovereignty:** Homeworld `Qamar` stays capped at `~2.0e12–2.2e12` (thermal limit) while `offworld_mega_capacity` scales uncapped (`10^17+`) with megastructure build-out $\eta_{m,t}$. Mature colonies declare sovereignty ($\Pi_{\text{sov}, c} \ge 0.72$), spawning full `StateFaction` polities with independent `(E, L, J)`, Parliament, Apex Court, Selectorate, and Ideology.
- **Endogenous Caps & Diverse Geniuses:** `MAX_GENIUSES` (`6–24`) and `MAX_ORGS` (`18–48`) scale with $\log_{10}(N_{\text{system}})$; `TAU_MEMORY_YEARS` stretches (`1800–14,400` yr) with archival/computing/DTN/vault techs; `compute_nested_council_tiers()` preserves the `1499`-seat chamber cap. Balanced anti-repetition sampling covers **all 28 tradition pairs**, with deterministic `classify_sub_school()` surfacing **Historical Materialist / Marxist** and other sub-schools.
- **Trade Route Inspector (`GET /api/trade_routes`):** Unified surface + interplanetary route payload exposing Goods, Energy (MW), Volatiles (t/yr), Metals (t/yr), People (migrants/yr), Data (Gbps), Diffusion, Light-Lag $\tau$, $\Delta v$, Markup $\mu$, and Hornborg Net Transfers.
