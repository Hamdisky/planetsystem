# Terraform Sandbox — Persistent Architecture & Edit Log (`LOG.md`)

> **Purpose**: Persistent cross-session engineering log so every future conversation starts with complete context on what is built, how state schemas connect, and where upcoming batches hook in.

---

## Architectural Invariants
1. **Strictly Torch-Free & Zero-LLM Core**: Every simulation tick runs deterministically on `numpy`, `scipy`, `networkx`, `python-constraint`, `rdflib`, `libpysal`, `momepy`, `urbansim`, `openfisca-core` statutory principles, and `z3` / `sympy.logic` SAT/SMT verification—zero neural network inference or external API calls required.
2. **100% Offline Web Dashboard**: All 3D planetary raymarching, 2D multi-scale maps, street/parcel rendering, and phase-space/network canvases use local HTML5 Canvas & vanilla JS (`planet_sim/static/`), with zero external CDN dependencies.
3. **Cached Prior Substrate**: `prior_embeddings/` (`21,000` chunks $\times$ `128` SVD dimensions, 8 tradition centroids, 6 structural axes) is loaded once per `(prior_dir, run_tag)` via a singleton cache (`get_prior_space`) so world resets and multi-module lookups incur zero reload overhead.

---

## Batch 1 Implementation Log (2026-12-13)

### 1. Files Added

| File Path | Key Classes & Functions | Purpose & Mechanics |
| :--- | :--- | :--- |
| `planet_sim/prior_loader.py` | `PriorEmbeddingSpace`, `get_prior_space()`, `list_available_runs()`, `cosine_similarity()`, `drift_vector()`, `interpolate_vectors()`, `structural_axis_distance()` | Loads `prior_embeddings/prior_embeddings.npz`, `concepts.json`, `tradition_centroids.json`, `structural_axes.json`, and `manifest.json` (from root or `prior_embeddings/runs/<run_tag>/`). Provides vectorized top-$k$ analogical concept retrieval, tradition blending, and L2-normalized semantic geometry. |
| `planet_sim/ideology_dynamics.py` | `IdeologyDynamicsEngine`, `IdeologicalFaction`, `solve_ideological_coalition()`, `verify_basic_structure_sat()`, `TRADITION_ARCHETYPES` | Initializes 8 traditions (Marxist, Postcolonial, Decolonial, Islamic *Maqasid*/*Waqf*, Liberal-Republican, Humanist, Critical Theory, Science-Cosmos) with rigid `immutable_axioms` vs. `plastic_norms`. Steps material-driven drift ($r > g$, light-lag $\tau$, CELSS scarcity, surveillance/automation), solves `python-constraint` + Z3/SAT coalitions ("strange bedfellows" under high $\psi$), and triggers `:schismFrom`, `:syncretizedWith`, and Basic-Structure Constitutional Locks ($\psi > 0.70$). |
| `planet_sim/orgs_and_geniuses.py` | `OrgsAndGeniusesEngine`, `Organization`, `GeniusAgent`, `SchoolOfThought`, `synthesize_genius_vector()` | Models multi-scale organizations (`sub_planetary` $\rightarrow$ `planetary` $\rightarrow$ `orbital` $\rightarrow$ `interplanetary`) across 5 archetypes with branch-to-HQ light-lag drift and branch secession. Spawns Kuhnian `GeniusAgent`s bridging distant centroids + novel corpus concepts, injecting new semantic attractors, unlocking new `StatutoryRule` mechanisms, provoking orthodoxy backlash, and founding persistent `SchoolOfThought` lineages in `rdflib` & `networkx`. |
| `planet_sim/emergence_engine.py` | `EmergenceEngine`, `SystemScaleConfig`, `PolitySystemState`, `compute_scale_pressures()` | Implements sublinear infrastructure scaling ($N^{0.80}$) vs. superlinear governance complexity friction ($N^{1.15}$), Perrow Normal-Accident cascade propagation across a `networkx.DiGraph` of planetary/polity sectors, asymmetric institutional hysteresis (`emergency_ratchet`, `structural_trauma`), epistemic fog (`perceived_psi` vs. ground truth), SOC sandpile avalanches, and Pareto-distributed exogenous/endogenous Black Swan tail events with corpus precedent lookup. |
| `LOG.md` | — | Workspace-level persistent architecture, schema, and batch-hook ledger. |

### 2. Files Modified

| File Path | Summary of Changes |
| :--- | :--- |
| `planet_sim/engine/knowledge_graph.py` | Registered Batch 1 root causal factor nodes (`wealth_inequality_r_gt_g`, `light_lag_isolation`, `celss_scarcity`, `surveillance_automation`, `kuhnian_paradigm_shift`, `sandpile_criticality`, `black_swan_tail_shock`) and supported RDF triples for `SIM.schismFrom`, `SIM.syncretizedWith`, `SIM.ParadigmGenius`, `SIM.ParadigmArtifact`, `SIM.SchoolOfThought`, `SIM.CriticalityAvalanche`, and `SIM.BlackSwanEvent`. |
| `planet_sim/engine/simulator.py` | Wired `get_prior_space`, `IdeologyDynamicsEngine`, `OrgsAndGeniusesEngine`, and `EmergenceEngine` into `PlanetSimulator.__init__`, `update(dt)` (Steps 12–14), `trigger_god_mode_event` (`black_swan`, `spawn_genius`), and `get_tick_state()` without altering existing `oikoumene`, `turchin`, `OmniaCore`, `openfisca`, `libpysal`, `momepy`, or `urbansim` steps. |
| `planet_sim/server.py` | Added `/api/ideology`, `/api/orgs_geniuses`, `/api/emergence`, `/api/prior/runs`, `/api/prior/query`, and `prior_run_tag` switching support on `/api/reset`. |
| `planet_sim/templates/index.html` | Added **Ideology** (`tab-ideology`) and **Orgs & Systems** (`tab-emergence`) HUD tabs plus **Black Swan** and **Kuhnian Genius** intervention buttons in **God Mode**. |
| `planet_sim/static/js/networks_ui.js` | Added live rendering for `prior_embeddings` bundle switching, faction drift & 6-axis readouts, clickable 21,000-concept analogical retrieval, scaling/criticality gauges, multi-scale organization cards, and genius/school cards. |

---

## State Schemas Added to `PlanetSimulator.get_tick_state()`

### `prior_substrate`
* `active_run_tag`: `str` (e.g., `"READING_COLLECTION_20261213_001107"` or `"Law_Section_20261213_000042"`)
* `num_concepts`: `int` (`21000`), `dimensions`: `int` (`128`)
* `traditions`: `list[str]` (8 canonical centroids)
* `structural_axes`: `list[str]` (`commons_vs_enclosure`, `autonomy_vs_centralism`, `social_solidarity_vs_individualism`, `orthodoxy_vs_syncretism`, `precaution_vs_acceleration`, `institutional_order_vs_critical_rupture`)
* `available_runs`: `list[str]`

### `ideology_dynamics`
* `schism_count`, `syncretism_count`, `constitutional_rupture_count`, `lineage_node_count`: `int`
* `lineage_edges`: `list[{from, to, relation}]` (`derived`, `schismFrom`, `syncretizedWith`)
* `polities[state_id]`:
  * `coalition_ids`, `coalition_names`: winning CSP + SAT governing bloc
  * `cohesion`: `float`, `strange_bedfellows`: `bool`
  * `basic_structure_invariants`: `dict[axis_name, constraint_str]`
  * `factions`: list of serialized `IdeologicalFaction` dicts (`seats`, `support_share`, `founder_drift`, `axis_drift`, `doctrinal_strain`, `orthodoxy_rigidity`, `axes`, `immutable_axioms`, `plastic_norms`, `nearest_centroids`, `anchor_concept`)

### `orgs_and_geniuses`
* `scale_counts`: `{sub_planetary, planetary, orbital, interplanetary}`
* `unlocked_mechanisms`: `list[str]` (`plurinational_co_sovereignty`, `non_usurious_waqf_credit`, `algorithmic_commons_dividend`, `negative_entropy_celss_accounting`)
* `organizations`: list of `Organization` dicts (`scale`, `archetype`, `hq_state_id`, `hq_body_id`, `presence_states`, `presence_bodies`, `capital`, `legitimacy`, `cohesion`, `max_light_lag_min`, `worst_branch_similarity`, `founder_drift`, `axes`, `adopted_paradigms`)
* `geniuses`: list of `GeniusAgent` dicts (`domain`, `treatise_title`, `breakthrough_power`, `breakthrough_triggered`, `unlocked_mechanism`, `disciples_orgs`, `resisted_orgs`, `corpus_inspiration`)
* `schools_of_thought`: list of `SchoolOfThought` dicts (`adherent_orgs`, `internal_branch_divergence`, `unlocked_mechanism`)

### `emergence`
* `scaling_exponents`: `{infra_sublinear: 0.80, governance_superlinear: 1.15}`
* `planetary_scaling`: `{pop_ratio, infra_cost_factor, per_capita_infra_efficiency, governance_load_factor, complexity_surplus_friction}`
* `coupling_tightness`, `sandpile_criticality`, `critical_threshold`: `float`
* `avalanche_count`, `cascade_count`, `black_swan_count`: `int`
* `global_sector_health`: list of 6 global backbone sector health scores
* `polities[state_id]`: `{emergency_ratchet, structural_trauma, epistemic_fog, perceived_psi, perceived_habitability, infra_cost_factor, governance_load_factor, complexity_friction}`
* `recent_shocks`: rolling buffer of SOC avalanches & Black Swans with `analogical_concept` citations

---

## Hook Points Prepared for Batch 2

1. **Multi-Body Solar System & Orbital Mechanics (`solar_system_engine.py`)**:
   * `IdeologicalFaction.body_id`, `Organization.hq_body_id`, `Organization.presence_bodies`, `Organization.branch_light_lag_min`, and `GeniusAgent.body_id` already accept arbitrary celestial body IDs (`"homeworld"`, `"low_orbit_ring"`, `"cislunar_depot"`, `"belt_transfer_hub"`, moons, asteroids).
   * `IdeologyDynamicsEngine.step(..., light_lag_by_state=...)` already accepts real orbital light-lag $\tau$ (in minutes) to drive off-world autonomy drift and sovereignty decay.
2. **Closed-Loop CELSS & ISRU Thermodynamics (`celss_thermodynamics.py`)**:
   * `IdeologyDynamicsEngine.compute_material_pressures()` isolates `celss_scarcity` (currently fed by planetary O₂/H₂O/habitability margins) so off-world habitat CELSS deficits (O₂, H₂O, buffer N₂, waste recycling, EROI) can plug directly into the same drift & schism equations.
   * `EmergenceEngine.dependency_graph` already models `"global:HydroCELSS"`, `"global:EnergyGrid"`, and `"global:OrbitalTelemetry"` sector nodes for cascade propagation.
3. **Combinatorial Tech DAG (`tech_emergence.py`)**:
   * `OrgsAndGeniusesEngine.unlocked_mechanisms` and `SchoolOfThought` graphs in `networkx`/`rdflib` provide direct prerequisite hooks for resource- and paradigm-gated combinatorial R&D breakthroughs.
4. **`.simworld` Multi-File Persistence**:
   * `PriorEmbeddingSpace.active_run_tag`, `IdeologyDynamicsEngine.lineage_graph` (`networkx`), `OrgsAndGeniusesEngine.org_graph` / `intellectual_graph` (`networkx`), `EmergenceEngine.dependency_graph` (`networkx`), and `PlanetaryKnowledgeGraph.graph` (`rdflib` `.ttl`) are cleanly separated from frontend rendering and ready for zip serialization (`state.json` + `history.ttl` + `network.graphml`).
5. **Optional Toggleable DeepSeek Narrative Layer (`llm_narrator.py`)**:
   * Every faction, schism, syncretism, genius treatise, and Black Swan already carries structured `anchor_concept` / `corpus_inspiration` / `analogical_concept` records (`id`, `source_file`, `excerpt`) alongside `rdflib` `event_id` causal chains and `basic_structure_invariants`, providing exact ground-truth `state_slice` payloads when narration is toggled on.


---

## Batch 2 Implementation Log (2026-12-13)

### 1. Files Added

| File Path | Key Classes & Functions | Purpose & Mechanics |
| :--- | :--- | :--- |
| `planet_sim/solar_system_engine.py` | `SolarSystemEngine`, `StarParameters`, `CelestialBody`, `TransferWindow`, `OffWorldColony` | Generates a procedural multi-body star system (`vulcan_forge`, `homeworld`, `low_orbit_ring`, `cislunar_depot`, `L1_mirror_hub`, `L4_shipyard`, `ares_basin`, `belt_transfer_hub`, `jovian_prime` + `jovian_titan`, `kronos_ice_giant` + `helios_ice_moon`). Propagates Keplerian orbital positions, computes pairwise two-way communication light-lag ($\tau_{ij}$ in minutes), solves Hohmann vs. nuclear-thermal vs. D-He³ brachistochrone transfer windows ($\Delta v$, synodic phase alignment, transit duration), manages off-world colony founding & sovereignty decay, and feeds $\tau$ directly into `IdeologyDynamicsEngine` and `OrgsAndGeniusesEngine`. |
| `planet_sim/celss_thermodynamics.py` | `CELSSThermodynamicsEngine`, `HabitatCELSSState`, `RoboticISRUDepot` | Enforces strict compartment mass conservation (`o2_kg`, `co2_o2eq_waste_kg`, `h2o_kg`, `brine_greywater_kg`, `buffer_n2_kg`, `biomass_kg`, `organic_waste_kg`) with explicit floating-point ledger residual auditing (`mass_conservation_error_kg` $\approx 0$). Models heliocentric $1/r^2$ solar + L1 beamed power + geothermal/tidal + fission/fusion EROI exergy triage and robotic ISRU $\text{LH}_2/\text{LOX}$ propellant depots. Feeds life-support scarcity into `EmergenceEngine` (`global:HydroCELSS` / `global:EnergyGrid` cascades) and `IdeologyDynamicsEngine`. |
| `planet_sim/spacer_demographics.py` | `SpacerDemographicsEngine`, `SpacerCohort` | Models push-pull interplanetary migration corridors (conserving total solar-system human population), multi-generational low-gravity physiological adaptation (`low_g_adaptation_index`, `homeworld_return_barrier`, `spacer_identity_salience`), and tele-robotic/autonomous drone vs. human spacer labor conflict—exporting `r > g` automation rents and surveillance boosts directly into `IdeologyDynamicsEngine` (`marxist` & `critical_theory` faction shifts and off-world strikes). |
| `planet_sim/tech_emergence.py` | `CombinatorialTechEngine`, `verify_ip_commons_regime()`, `SCIENTIFIC_PRINCIPLES`, `SPACEFARING_ARTIFACTS`, `COMBINATORIAL_CATALOG` | Drop-in `TechnologyEngine`-compatible 42-node `networkx.DiGraph` + `rdflib` combinatorial discovery DAG linking 8 foundational `ScientificPrinciple`s, all 26 canonical `TECH_TREE` technologies, and 8 spacefaring/CELSS `EngineeringArtifact`s. Discovery hazard rates respond endogenously to material/CELSS bottlenecks, Kuhnian `GeniusAgent` breakthroughs, inter-body network diffusion, and OpenFisca + Z3/SymPy SAT Intellectual Property (`patent_enclosure`, `hybrid_compulsory_licensing`, `open_knowledge_commons`) regimes. |
| `planet_sim/interplanetary_law.py` | `InterplanetaryLawEngine`, `BodyLegalRegime`, `DualUseTreaty`, `verify_extraterritorial_writ_sat()`, `verify_dual_use_safeguard_sat()` | Models colonial devolution charters (`corporate_concession` / `crown_viceroyalty` $\rightarrow$ `devolved_commonwealth` $\rightarrow$ `plurinational_federation` $\rightarrow$ `sovereign_republic`), 4 overlapping legal jurisdictions per colonized body (`territorial_charter`, `corporate_concession`, `plurinational_assembly`, `waqf_commons_trusteeship`) with organizational forum-shopping, Z3/SAT *ultra vires* constitutional litigation, Orbital Kessler Debris Strict Liability cascades, and Dual-Use Megastructure Treaties (mass drivers & L1 solar mirrors). |

### 2. Files Modified

| File Path | Summary of Changes |
| :--- | :--- |
| `planet_sim/ideology_dynamics.py` | Extended `compute_material_pressures()` and `step()` with backward-compatible `celss_scarcity_by_state`, `r_minus_g_boost_by_state`, and `surveillance_boost_by_state` couplings so off-world CELSS bottlenecks and spacer automation politics directly drive 128-dim semantic drift and 6-axis coalition dynamics. |
| `planet_sim/engine/knowledge_graph.py` | Registered Batch 2 root causal factors (`orbital_transfer_window`, `spacer_low_g_divergence`, `telerobotic_displacement`, `ip_commons_regime`, `kessler_orbital_debris`, `colonial_devolution_crisis`, `dual_use_megastructure`) and RDF classes/predicates (`SIM.CelestialColony`, `SIM.SpacerPopulation`, `SIM.ScientificPrinciple`, `SIM.EngineeringArtifact`, `SIM.SpaceLawRuling`, `SIM.SovereignOffWorldPolity`, `SIM.heldUltraViresOn`, `SIM.secededFrom`). |
| `planet_sim/engine/simulator.py` | Replaced linear `TechnologyEngine` with `CombinatorialTechEngine`; wired `SolarSystemEngine`, `CELSSThermodynamicsEngine`, `SpacerDemographicsEngine`, and `InterplanetaryLawEngine` into `PlanetSimulator.__init__`, `update(dt)`, `trigger_god_mode_event('launch_colony')`, and `get_tick_state()`. |
| `planet_sim/server.py` | Exposed `/api/solar_system`, `/api/celss`, `/api/spacers`, `/api/tech_dag`, and `/api/space_law`. |
| `planet_sim/templates/index.html` & `planet_sim/static/js/networks_ui.js` | Added the offline **Solar System** (`tab-solar`) HUD tab featuring an HTML5 Canvas Keplerian 2D Orrery + transfer trajectories, CELSS/ISRU cards, Spacer divergence/labor cards, Interplanetary Law pluralism/Kessler readouts, combinatorial principles & IP regime chips on **Tech Tree**, and a **Commission Off-World Colony** God Mode button. |

---

## Batch 2 State Schemas Added to `PlanetSimulator.get_tick_state()`

* **`solar_system`**:
  * `star`: `{name, spectral_class, mass_solar, luminosity_solar, effective_temp_k, habitable_inner_au, habitable_outer_au, frost_line_au}`
  * `active_propulsion_mode`: `'chemical_hohmann' | 'nuclear_thermal' | 'fusion_brachistochrone'`
  * `body_count`, `colonized_count`, `total_offworld_population`, `max_active_colony_light_lag_min`
  * `bodies`: list of `CelestialBody` dicts (`x_au`, `y_au`, `heliocentric_r_au`, `gravity_g`, `escape_dv_kms`, `solar_flux_rel`, `two_way_light_lag_home_min`, `volatile_richness`, `metal_richness`)
  * `colonies`: list of `OffWorldColony` dicts (`sponsor_polity_id`, `population`, `autonomy_stage`, `sovereignty_decay`, `controlling_orgs`)
  * `transfer_windows`: list of `TransferWindow` dicts (`hohmann_dv_kms`, `effective_dv_kms`, `transit_years`, `transit_days`, `window_alignment`, `is_window_open`)
* **`celss`**:
  * `active_habitat_count`, `avg_loop_closure_efficiency`, `avg_offworld_eroi`, `total_isru_propellant_tons`, `max_mass_conservation_error_kg`, `scarcity_by_body`
  * `habitats`: per-body mass stocks (`o2_tons`, `h2o_tons`, `buffer_n2_tons`, `biomass_tons`, `waste_pool_tons`, `total_compartment_mass_tons`, `mass_conservation_error_kg`, `eroi`, `power_sufficiency`, `scarcity_index`, `limiting_bottleneck`)
  * `isru_depots`: per-body `harvester_units`, `water_ice_tons`, `propellant_lh2_lox_tons`, `refined_metals_tons`, `dv_discount_factor`
* **`spacers`**:
  * `cohort_count`, `total_spacer_population`, `cumulative_emigrants`, `avg_low_g_adaptation`, `avg_telerobotic_labor_share`, `max_spacer_identity_salience`, `strike_count`
  * `cohorts`: per-body `offworld_born_share`, `generations_elapsed`, `low_g_adaptation_index`, `homeworld_return_barrier`, `spacer_identity_salience`, `telerobotic_labor_share`, `capital_share_r_gt_g`, `labor_friction_index`
  * `migration_corridors`: active push-pull settler flows (`annual_migrants`, `effective_dv_kms`, `pull_score`)
* **`tech_dag`**:
  * `total_nodes` (`42`), `unlocked_count`, `principle_count` (`8`), `unlocked_principles`
  * `ip_regime`: `{regime, artifact_rd_mult, principle_rd_mult, diffusion_rate, principle_enclosure_admissible, solver_backend}`
  * `active_bottlenecks`: 8 real-time R&D steering pressures
  * `polity_adoption_counts`, `colony_adoption_counts`, `recent_discoveries`, `nodes`
* **`space_law`**:
  * `kessler_debris_index`, `kessler_liability_convention`, `debris_remediation_rate`, `polluter_fines_collected`
  * `forum_shopping_count`, `ultra_vires_ruling_count`, `devolution_count`, `independence_count`
  * `dual_use_treaties`, `body_regimes` (`charter_type`, `jurisdiction_shares`, `org_forum_registry`, `secession_pressure`, `independent`), `recent_rulings`

---

## Entry Points Prepared for Batch 3

1. **`.simworld` Multi-File Save/Load Archive (`planet_sim/persistence.py`)**:
   * All Batch 1 + Batch 2 engines hold clean Python/NumPy state plus `networkx` graphs (`ideology.lineage_graph`, `orgs_geniuses.org_graph`, `orgs_geniuses.intellectual_graph`, `emergence.dependency_graph`, `solar_system.transit_graph`, `tech.dag`, `space_law.citation_graph`) and `PlanetaryKnowledgeGraph.graph` (`rdflib` `.ttl`), ready to bundle into a deterministic `.simworld` zip archive (`manifest.json` + `state.json` + `arrays.npz` + `knowledge.ttl` + `graphs.json`).
2. **Optional Toggleable LLM Narrative Sidecar (`planet_sim/llm_narrator.py`)**:
   * Zero-LLM simulation remains the strict default (`narration_enabled=False`); when toggled on, every `IdeologicalFaction`, `GeniusAgent`, `BlackSwan`, `SpaceLawRuling`, and `EpochalEvent` exposes ground-truth RDF `event_id` lineage, `basic_structure_invariants`, and `prior_embeddings` corpus excerpts so an optional DeepSeek/OpenAI-compatible narrator can render constitutional opinions, treatises, and diplomatic dispatches without ever mutating simulation physics or SAT constraints.
3. **Interactive Multi-Body Surface & Habitat Zoom**:
   * `solar_system.bodies` and `celss.habitats` already track body-specific `gravity_g`, `solar_flux_rel`, `volatile_richness`, `metal_richness`, and `loop_closure_efficiency`, enabling clickable body selection on `#solar-orrery-canvas` to switch surface/habitat inspection views across worlds.


---

## Batch 3 Implementation Log (2026-12-13)

### 1. Files Added

| File Path | Key Classes & Functions | Purpose & Mechanics |
| :--- | :--- | :--- |
| `planet_sim/world_persistence.py` | `save_simworld()`, `save_simworld_bytes()`, `load_simworld()`, `load_simworld_from_bytes()`, `list_simworlds()`, `build_unified_networkx_graph()`, `auto_checkpoint_if_milestone()` | Exports & imports portable `.simworld` zip archives bundling `manifest.json`, `state.json`, `history.ttl` (`rdflib` Turtle), `network.graphml` (unified 7-layer `networkx` GraphML), `spatial_urban.json`, `narratives.json`, `prior_snapshot.json`, and `engine_snapshot.pkl` (detaching/re-attaching cached 21k-concept `PriorEmbeddingSpace`). Automatically captures timestamped counterfactual checkpoints in `planet_sim/saves/checkpoints/` at Constitutional Moments, Great Schisms, Paradigm Shifts, and Colonial Independence events. |
| `planet_sim/llm_narrator.py` | `DeepSeekNarrator`, `NARRATOR_MODES`, `NARRATIVE_KINDS` | Optional, toggleable narrative sidecar defaulting strictly to `Off` (`Off`, `On-Demand`, `Milestones`, `Periodic Digest`) with per-run call and token budget caps. Grounds every prompt in hard simulation state (`rdflib` lineage, `openfisca` statutes, `z3`/SAT rulings, 6 `structural_axes`) plus top-$k$ `prior_embeddings/` passages, hashes state via SHA-256 for zero-cost caching, and outputs structured JSON for **Doctrinal Treatises**, **Parliamentary Debates**, and **Syncretic Manifestos** (with deterministic offline fallback). |
| `planet_sim/static/js/batch3_ui.js` | `Batch3UI` | Full-viewport interactive Solar System Orrery (`#canvas-orrery`) with clickable planets/moons/Lagrange hubs opening the Body Inspector drawer, `.simworld` World Manager controls (save, download, upload, checkpoint branching), and DeepSeek Narrator mode/budget controls + Narrative Reader. |

### 2. Files Modified

| File Path | Summary of Changes |
| :--- | :--- |
| `planet_sim/engine/simulator.py` | Wired `DeepSeekNarrator` (`self.narrator`, default `Off`), `auto_checkpoint_if_milestone(self, tick_events)`, and `'narrator'` telemetry into `PlanetSimulator.__init__`, `update(dt)`, and `get_tick_state()`. |
| `planet_sim/server.py` | Added `/api/body_detail/<body_id>`, `/api/world/list`, `/api/world/save`, `/api/world/export`, `/api/world/load`, `/api/world/upload`, `/api/narrator/config`, and `/api/narrator/generate`. |
| `planet_sim/templates/index.html`, `planet_sim/static/js/controls.js`, `planet_sim/static/js/networks_ui.js` | Added the **Solar System Orrery** viewport mode + clickable Body Inspector drawer (`#orrery-body-drawer`), **World & Narrator** HUD tab (`tab-world`), 6-axis horizontal diverging structural bars on **Ideology** faction cards, and **Narrate Polity** action. |

---

## Finalized Architecture & Run Instructions

1. **Start the Offline Web Simulator**:
   ```powershell
   python run_simulator.py
   ```
   Open `http://127.0.0.1:5050` in any browser.
2. **Core Guarantees**:
   - **Torch-Free & Zero-LLM Default**: DeepSeek Narrator defaults to `Off` (`0` external calls); all physics, Keplerian astrodynamics, CELSS mass conservation, spacer demographics, combinatorial tech DAG, Z3/SymPy SAT space law, and `prior_embeddings/` semantic drift run 100% deterministically offline.
   - **`.simworld` Counterfactual Branching**: Save manually or branch from automatic milestone checkpoints in the **World & Narrator** tab (`planet_sim/saves/`).


---

## Batch 4: Offline WebGL Quadtree LOD & Multi-Scale 3D Surface Renderer (2026-12-14)

### 1. Files Added & Upgraded

| File Path | Key Classes & Functions | Purpose & Mechanics |
| :--- | :--- | :--- |
| `planet_sim/static/js/three_offline.js` | `THREE` (`WebGLRenderer`, `PerspectiveCamera`, `Scene`, `BufferGeometry`, `ShaderMaterial`, `Mesh`, `InstancedMesh`, `Matrix4`, `Vector3`, `Quaternion`, `Color`) | 100% offline, zero-CDN WebGL2 / WebGL1 (`ANGLE_instanced_arrays`) rendering core with `isWebGLAvailable` detection. |
| `planet_sim/static/js/terrain_math.js` | `TerrainMath.getTerrainHeight()`, `getRadialRadius()`, `getSurfacePointAndNormal()`, `fbm3D()`, `ridged3D()` | Deterministic 3D multi-octave/ridged noise + bilinear `world_meta.elevation` sampling shared identically between LOD terrain meshes and surface prop placement. |
| `planet_sim/static/js/planet_lod.js` | `PlanetLODManager` | 6-face Cube-Sphere Quadtree LOD (`maxDepth = 8`, `17×17` grid + skirts, LRU cap `180` patches) with Fresnel atmosphere/halo shader and far-altitude polity/$\psi$ tinting. |
| `planet_sim/static/js/surface_props.js` | `SurfacePropsManager` | Altitude-gated `THREE.InstancedMesh` props (`80` beacons, `120` roads, `260` buildings/pods, `420` multi-branch swaying trees, `500` ground vegetation tufts) snapped to `getSurfacePointAndNormal()` and driven by `urbansim`/`momepy` morphology, org archetypes, biomass, and $\psi$. |
| `planet_sim/static/js/renderer_3d.js` | `PlanetRenderer3D` | Floating-origin orbital → regional → city → ground camera controller, multi-body surface switching (`setActiveBody`), click-to-focus, `#webgl-lod-telemetry` readout, and 2D fallback if WebGL is unavailable. |

### 2. Local Testing
```powershell
node --check planet_sim/static/js/three_offline.js
node --check planet_sim/static/js/terrain_math.js
node --check planet_sim/static/js/planet_lod.js
node --check planet_sim/static/js/surface_props.js
node --check planet_sim/static/js/renderer_3d.js
python run_simulator.py
```
Open `http://127.0.0.1:5050`, scroll in the **3D Globe** viewport to zoom smoothly from Orbital → Regional → City/District → Ground/Street level, or select any colonized body from the **Body** dropdown / **Solar System Orrery**.

---

## Batch 5: Multi-Planet 2D Maps, Resource-Restrained Demographics, Asteroid Mining, & Granular Starfield Graphics (2026-12-14)

### 1. Simulation & Backend Upgrades

| File Path | Key Classes & Functions | Purpose & Mechanics |
| :--- | :--- | :--- |
| `planet_sim/engine/planet.py`, `planet_sim/engine/agents.py` | `City.abandoned`, `ProceduralWorld.check_city_flooding()`, `AgentPopulationManager.update()` | Eliminates active underwater settlements: coastal cities inundated by rising `sea_level` relocate inland to nearby dry cells (`elevation >= sea_level + 0.028`) or are permanently abandoned (`abandoned = True`, `population = 0`) with survivors and representative agents evacuated to dry settlements. |
| `planet_sim/solar_system_engine.py`, `planet_sim/server.py` | `COLONY_SETTLEMENT_TEMPLATES`, `ASTEROID_NAMES`, `_build_asteroid_field()`, `_sync_colony_settlements()`, `_step_asteroid_mining()` | Populates every colonized planet, moon, and orbital hub (`thurayya`, `ares_basin`, `cislunar_depot`, `vulcan_forge`, `belt_transfer_hub`, `jovian_titan`, `helios_ice_moon`, `low_orbit_ring`, `L1_mirror_hub`, `L4_shipyard`) with named surface `settlements` (`buildings_count`, `role`, `lon`, `lat`) and generates 24 Keplerian NEO & Main-Belt `asteroid_nodes` actively harvested by autonomous/crewed `mining_operations` shipping metals and volatiles back to civilization. |
| `planet_sim/engine/physics.py`, `planet_sim/engine/cliodynamics.py`, `planet_sim/engine/simulator.py` | `PlanetaryAtmosphere.compute_resource_ceilings()`, `update_habitat_capacity()`, `carrying_capacity()`, `resources_dict()`, `SDTEngine.derivatives()` | Restrains population and habitat expansion with coupled finite crustal mineral stocks (`mineral_stock_tons`), primary energy ceilings (`energy_ceiling`), and water/nutritional limits (`water_food_ceiling`). Habitat construction deducts structural ore and throttles growth as `resource_scarcity` rises—requiring recycling, energy unlocks, and off-world asteroid mining imports (`annual_metals_mined_tons`, `annual_volatiles_mined_tons`) to lift carrying capacity. |

### 2. Multi-Scale 3D, 2D, & Solar System Orrery Visual Upgrades

| File Path | Summary of Visual & Camera Enhancements |
| :--- | :--- |
| `planet_sim/static/js/renderer_3d.js` | Added a **2,200-star multi-spectral twinkling 3D skyfield** with diffraction spikes and galactic band, plus a **planet-centered polar-axis camera** keeping the active planet at `(0, 0, 0)` and spinning cleanly around its polar axis at orbital altitudes (never orbiting the binary barycenter in globe mode), blending smoothly to surface floating-origin focus only when zooming down into a settlement. |
| `planet_sim/static/js/planet_lod.js` | Upgraded terrain shaders with **Blinn-Phong specular ocean sun-glint**, procedural multi-octave surface micro-granularity, warm twilight terminator scattering, **night-side settlement city lights**, and an animated translucent **cyclonic cloud layer** (`cloudMesh`). |
| `planet_sim/static/js/surface_props.js` | Renders visible **3D building skylines, lit architectural window facades, geodesic habitat domes, spaceports, solar wings, and ISRU rigs on EVERY active settlement** across Homeworld, golden Planet Thurayya, and all off-world colonies, alongside close-up roads and wind-swaying multi-branch trees. |
| `planet_sim/static/js/renderer_map.js`, `planet_sim/static/js/controls.js`, `planet_sim/templates/index.html` | Upgraded `MapRenderer2D` to generate a dedicated **360×180 NW-hillshaded 2D surface map for every planet/moon/hub** (bathymetry contours, coastal surf lines, Thurayya molten-gold seas & auric ridges, Ares rust canyons, Vulcan magma veins, Enceladus tiger-stripes), synced with `#surface-body-select` / **Visit Thurayya** / **View 2D Map**, drawing visible **2D building skylines, domes, and lit windows** on every dry settlement. |
| `planet_sim/static/js/batch3_ui.js`, `planet_sim/static/js/networks_ui.js` | Added **cursor-centered scroll-wheel zoom (`0.55x`–`45x`) and click-drag pan** (double-click reset) to `#canvas-orrery`, a **440-star twinkling background + nebula + solar corona**, **3D-shaded day/night planetary crescents**, a 280-particle orbiting Asteroid Belt + 24 named resource asteroids, and **animated asteroid mining drones firing pulsing extraction lasers** and hauling ore back to colonies/Homeworld. |

---

## Batch 6: Deterministic Solar-System Space Economy Engine (2026-12-14)

Distilled directly from the 23 transcripts in `isaac_arthur_space_economies/` and coupled to the archived SVD semantic run `prior_embeddings/runs/isaac_arthur_space_economies_20261214_222932` (`227` concept chunks × `128` dims) with **100% Torch-Free execution** and **ZERO LLM calls** inside simulation ticks.

### 1. Files Added

| File Path | Key Artifacts & Classes | Purpose & Mechanics |
| :--- | :--- | :--- |
| `planet_sim/space_economy_spec.json` | 39 quantitative parameters across 7 domains | Machine-readable parameterization (`name`, `domain`, `units`, `default`, `min`, `max`, `sources`, `target_module_and_hook`) citing exact episode `.txt` files from `isaac_arthur_space_economies/`. |
| `planet_sim/space_economy_spec.md` | Corpus-to-Equations Reference | Documents Tsiolkovsky gravity-well shadow prices, booster turnaround amortization, 62.5 MJ/kg launch megastructure break-even, `K-factor` cislunar propellant arbitrage, stoichiometric `2 NH3 + 1.5 O2 -> N2 + 3 H2O` volatile symbiosis, Stefan-Boltzmann radiative waste-heat compute ceilings, precious-metal market gluts vs. `$10,000/t` orbital steel, chokepoint trust-busting, and post-scarcity positional black markets. |
| `planet_sim/space_economy.py` | `SpaceEconomyEngine`, `LaunchArchitectureState`, `OrbitalComputeAndHeatState`, `verify_space_economy_invariants_sat()`, `solve_charter_tariff_csp()`, `tsiolkovsky_mass_ratio()`, `load_space_economy_spec()` | Deterministic tick orchestrator using `numpy`/`scipy` (`brentq` megastructure break-even, `linprog` 3-tier cargo allocation), `networkx.DiGraph` (`supply_graph`), `python-constraint` OpenFisca tariff/royalty/commons-dividend/automation-levy solver, and `z3` / SymPy DPLL SAT formal verification of anti-chokepoint, anti-scrip, radiator waste-heat, and dual-use mass-driver invariants. |

### 2. Files Modified & Cross-Module Couplings

| File Path | Summary of Couplings & Endpoints |
| :--- | :--- |
| `planet_sim/engine/simulator.py` | Instantiates `self.space_economy = SpaceEconomyEngine(seed=self.seed)`, advances Step `14D` on every simulation tick (coupling into `celss_thermodynamics.py` buffer $\text{N}_2$/$\text{H}_2\text{O}$ ledger with `cumulative_import_input_kg` strict mass conservation, `economy_cpi.py` transit/materials basket indices, `tech_emergence.py` zero-G semiconductor R&D bonus, `cliodynamics.py` commons-dividend wage support, and `emergence_engine.py` `TradeLogistics`/`EnergyGrid` sector health), adds `'bootstrap_orbital_cloud'` God Mode intervention, and exposes `'space_economy'` in `get_tick_state()`. |
| `planet_sim/engine/knowledge_graph.py` | Registers RDF causal provenance nodes (`Factor_cislunar_k_factor_arbitrage`, `Factor_launch_megastructure_amortization`, `Factor_radiator_waste_heat_ceiling`, `Factor_chokepoint_monopoly_trustbust`, `Factor_post_scarcity_black_market`). |
| `planet_sim/world_persistence.py` | Bundles `("space_economy_supply", sim.space_economy.supply_graph)` into unified `.simworld` `network.graphml` exports; `SpaceEconomyEngine.__getstate__`/`__setstate__` detaches and re-attaches `corpus_prior` cleanly for sub-second archive snapshots. |
| `planet_sim/server.py` | Exposes `GET /api/space_economy` and `GET /api/space_economy/spec`. |
| `planet_sim/templates/index.html`, `planet_sim/static/js/batch3_ui.js` | Adds the offline **Solar-System Space Economy (Launch, K-Factor & Compute)** telemetry card in the **Economy (CPI)** tab (`#tab-economy`) plus the **Bootstrap Cis-Lunar Depot & Orbital Cloud** intervention in **God Mode**. |

---

## Batch 7: 2-Trillion Arcology Ceilings, Ecumenopolis Unification, Time-Skip, BranchedMenu, & Qamar–Thurayya Naming (2026-12-18)

| File / Area | Summary of Changes |
| :--- | :--- |
| `planet_sim/engine/physics.py`, `planet_sim/engine/cliodynamics.py`, `planet_sim/config.py` | Scaled `initial_mineral_stock_tons` (`6.0e11` t), energy/hydroponic/recycling ceilings, and multi-millennial arcology construction taper (`scale_taper`) so carrying capacity $K(t)$ reaches **`2.0e12` (2 Trillion)** over ~25k–50k years; added carbonate-silicate weathering, $\text{O}_2$ oxidation sink, and finite polar-ice melt saturation; stabilized SDT elite saturation and wage-floor dynamics; and updated `MILESTONES` to exponential thresholds (`50M → 500M → 15B → 500B → 1.5T`). |
| `planet_sim/engine/planet.py`, `planet_sim/engine/simulator.py`, `planet_sim/static/js/planet_lod.js`, `surface_props.js`, `renderer_map.js` | Implemented **Ecumenopolis settlement-to-district merging** (`merge_settlements_into_ecumenopolis()`) converting all active dry settlements into named districts of `Qamar Prime Ecumenopolis`, plus planet-wide 3D urban steel-grid/night-light shaders, global megatower lattices, 2D district transit corridors, and `B`/`T` number formatting. |
| `planet_sim/engine/simulator.py`, `planet_sim/server.py`, `planet_sim/templates/index.html`, `planet_sim/static/js/controls.js` | Added `PlanetSimulator.fast_forward(years)` + `POST /api/time_skip` with adaptive coarse steps (`0.5`–`25 yr`) and throttled Z3/CSP graph passes, paired with the toggleable `⏭ Skip Time` control and centered `#timeskip-progress-modal` progress bar. |
| `planet_sim/static/css/branched_menu.css`, `planet_sim/static/js/branched_menu.js`, `planet_sim/templates/index.html`, `controls.js`, `batch3_ui.js` | Replaced `.sidebar-tabs` with an offline vanilla JS/CSS **BranchedMenu** (`#sidebar-branched-menu`) organizing all 15 HUD panels into 4 collapsible branches with animated SVG trunk/branch/reach paths. |
| `planet_sim/` (16 files) | Standardized planetary display names to `"Qamar"` and `"Thurayya"`. |

---

## Batch 8: Core Project Documentation & Workspace Skills (2026-12-18)

| File Path | Purpose |
| :--- | :--- |
| `README.md` | Project front door: quick start, verification commands, and directory/doc index. |
| `AGENTS.md` | Concise persistent rules for coding agents (torch-free, zero-LLM in ticks, offline UI, `sim_lock`, verification). |
| `ARCHITECTURE.md` | High-level system design, tick orchestration order, and offline multi-scale UI architecture. |
| `.agents/skills/*/SKILL.md` | Focused workspace skills (`terraform-sim-invariants`, `prior-embeddings-substrate`, `offline-multi-scale-ui`). |

---

## Batch 9: Offline Three.js WebGPURenderer + TSL Multi-Scale Renderer (2026-12-18)

### 1. Local Vendor Assets & New Renderer Module
| File Path | Purpose & Details |
| :--- | :--- |
| `planet_sim/static/vendor/three/three.core.min.js`, `three.webgpu.min.js`, `three.tsl.min.js`, `LICENSE` | Official Three.js `0.174.0` WebGPU + TSL ES module builds vendored 100% locally (zero CDN calls), wired via local `<script type="importmap">` in `templates/index.html`. |
| `planet_sim/static/js/webgpu_planet_renderer.js` | `WebGPUPlanetRenderer` (`WebGPURenderer` + `ACESFilmicToneMapping` + automatic WebGL2 fallback + legacy `PlanetRenderer3D` / 2D fallback), `WebGPUPlanetLOD`, and `WebGPUSurfaceProps`. Uses TSL (`MeshStandardNodeMaterial` / `MeshBasicNodeMaterial`) for procedural micro-grain, ocean specular roughness, night-side city lights & Ecumenopolis glow, Fresnel Rayleigh atmosphere, animated clouds, lit building facades, and wind-swaying multi-branch trees (`prefers-reduced-motion` aware). |
| `planet_sim/templates/index.html`, `planet_sim/static/js/renderer_3d.js` | Added local importmap + module load for `webgpu_planet_renderer.js`, keyboard (`WASD`/Arrows, `+/-`, `R`, `1`–`4` altitude bands) & touch pinch-zoom controls, and `Backend: WEBGPU / WEBGL` telemetry readout in `#webgl-lod-telemetry`. |

### 2. Altitude LOD Thresholds (in Planet Radii $R$)
- **ORBITAL (`alt > 0.45`):** 6-face Cube-Sphere Quadtree LOD (`maxLevel = 8`, `185`-patch LRU cache), TSL PBR terrain/ocean/atmosphere/clouds, 2,200-star skyfield, and Qamar–Thurayya binary companion.
- **REGIONAL (`0.14 < alt <= 0.45`):** Polity/$\psi$ overlays, global settlement skylines (`900` instances), and pressurized geodesic domes (`220` instances).
- **CITY / DISTRICT (`0.032 < alt <= 0.14`):** Shared `TerrainMath.getTerrainHeight()` road grids (`140` instances) and urban blocks (`320` instances) with TSL lit window facades.
- **GROUND / STREET (`alt <= 0.032`):** Floating-origin coordinate frame + distance-culled TSL wind-swaying multi-branch trees (`420` instances) and vegetation tufts (`500` instances).

### 3. Local Verification
```powershell
Get-ChildItem -Path "planet_sim\static\js\*.js" | ForEach-Object { node --check $_.FullName }
python run_simulator.py
```
Open `http://127.0.0.1:5050` and verify `Backend: WEBGPU` (or automatic `Backend: WEBGL` fallback) in `#webgl-lod-telemetry`.

---

## Batch 10 (Pass 4): Dual-Bundle Embedding Support, Visual/UI Audit, & Verification (2026-12-18)

### 1. Dual-Bundle Embedding Support (`DualPriorSubstrate`)
- **`planet_sim/prior_loader.py`:** Added `DualPriorSubstrate`, `get_dual_prior_substrate()`, `resolve_default_doctrinal_run_tag()`, and `resolve_default_space_economy_run_tag()`. Keeps the 21,000-chunk doctrinal/legal bundle (`Law_Section_20261213_000042` / `READING_COLLECTION_20261213_001107`) isolated from `isaac_arthur_space_economies_20261214_222932` (`227` chunks) so incompatible SVD vector spaces are never blended, while supporting `single_run_mode`.
- **`planet_sim/space_economy.py`, `engine/simulator.py`, `world_persistence.py`, `server.py`, `templates/index.html`, `static/js/networks_ui.js`:** Wired `sim.dual_prior` (`doctrinal` + `space_economy` channels) into `SpaceEconomyEngine`, `.simworld` detach/re-attach persistence, `/api/prior/runs`, `/api/prior/query` (`channel` selector), `/api/reset`, and the Ideology tab's Dual-Bundle selector + **Query Space** action.

### 2. Multi-Scale & Offline Visual / UI Audit Fixes
- **`planet_sim/static/js/renderer_3d.js`:** Guarded `window` mouse listeners so the legacy renderer never intercepts events after `WebGPUPlanetRenderer` takes over.
- **`planet_sim/static/js/webgpu_planet_renderer.js`:** Added `THREE.InstancedMesh` interplanetary cargo freighters for WebGPU/TSL parity.
- **`planet_sim/static/js/batch3_ui.js`, `controls.js`:** Added live `space_economy` telemetry (`Stack`, `K-Factor`, `AI GW`) to the Solar System Orrery HUD and invalidated 2D/3D terrain caches on `fetchFullState()`.

### 3. Verification Commands & Results
```powershell
Get-ChildItem -Path "planet_sim\static\js\*.js" | ForEach-Object { node --check $_.FullName }
python -u planet_sim\tests_founders_sdt.py
python -u <scratch>/verify_pass4.py
```
- `JS_SYNTAX_OK`: All `.js` files in `planet_sim/static/js/` passed `node --check`.
- `EMERGENT_POD_TESTS_PASSED!`: `Year=220.0 Phase=chartered_settlement N=2850 K_hab=27360.6 r_avg=2.25%/yr`.
- `PASS4_VERIFICATION_OK!`: `Year=608.0 Pop=7,689,805,683 Colonies=3 Doctrinal=Law_Section_20261213_000042 (21000) SpaceEcon=isaac_arthur_space_economies_20261214_222932 (227) SimworldBytes=377,539`, with `0` PyTorch imports, `0` LLM calls, and `GET /` returning `200 OK` with zero external CDN links.






---

## Batch 11: Offline 8-Slot PBR Triplanar Upgrade & Full Economic / Institutional Upgrade (2026-12-23)

### 1. Offline ambientCG CC0 PBR & WebGPU Triplanar Fixes
- **`planet_sim/static/assets/textures/pbr/` (`manifest.json`, 8 slots, 32 maps, 82.41 MB):** Local CC0 packs (`Ground111`, `Rock064`, `Grass005`, `Ground054`, `Snow015` at `1K-JPG`; `Asphalt033`, `Metal064`, `Concrete049` at `2K-JPG`) with `sRGB` color and `linear` normal/roughness/metalness/AO channels.
- **`planet_sim/static/js/webgpu_planet_renderer.js`, `surface_props.js`, `renderer_3d.js`, `templates/index.html`:** Fixed inverted cube-sphere triangle winding in `WebGPUPlanetLOD._buildPatchIndex()`, fixed `DOMContentLoaded` upgrade timing, and switched to floating-origin-invariant planet-space `triplanarTexture` across all 8 PBR + AO slots.

### 2. Microfounded Multi-Settlement Macro, 16-Sector GDP, 13-CPI, FX, & Emergent NK Central Banking (`econ_upgrade_plan.md`)

| File Path | Key Classes & Changes |
| :--- | :--- |
| `planet_sim/macro_economy.py` | **New module (`MacroEconomyEngine`, `SettlementMacroState`, `SECTORS_16`, `CPI_CATEGORIES_13`, `DEFAULT_CLASS_PROFILES`, `TAYLOR_STRATEGIES`):** Expenditure GDP ($Y = C + I + G + (X - M)$) with sovereign deficits, creditor lending-appetite caps, emergent ABM elite fiscal prudence & sovereign defaults; progressive 16-sector value-added GDP; 13-category price-driven Walrasian CPI with dynamic class-utility/production weights & 100-year rebasing (`cpi_chain_factor`); endogenous beyond-TFP productivity (EROI + Education + Tech/Variety + Genius breakthroughs); equilibrium Real Wage anchored to $\text{MPL}_t / \mu_t$; bounded endogenous discount rate $r_{\text{disc}} \in [1.5\%, 28\%]$; endogenous $r$ vs. $g$ (never forced); per-settlement currencies & bounded floating FX; disaggregated Central Bank emergence (sovereign debt / currency standardization / banking panic) with heterogeneous Taylor rules & strict Zero Lower Bound ($i_t \ge 0$); Monetary Union consolidation; sparse `scipy.optimize.linprog` settlement-to-settlement Ricardian comparative-advantage arbitrage (every tick in normal play, yearly in `time_skip`); strictly concave CRRA/Cobb–Douglas utilities & convex labor/debt/transport costs; and `build_live_equations_snapshot()` for the Tool & Sandbox inspector. |
| `planet_sim/economy_cpi.py` | Synced `EconomyCPIEngine` with `MacroEconomyEngine`'s 13-category rebased CPI, `cpi_chain_factor`, per-settlement/planet inflation, policy rates, and 16-sector GDP per capita. |
| `planet_sim/space_economy.py` | Replaced fixed megastructure hurdle rate with bounded endogenous $r_{\text{disc}} \in [1.5\%, 28\%]$; added unregulated first-degree price discrimination (`unregulated_first_degree_pd`) vs. One-World Government chokepoint regulation (`one_world_regulated`). |
| `planet_sim/engine/cliodynamics.py` | Added multi-factor demographic transition (education + urbanization + high-income dampening) and smooth MPL real-wage anchoring in `SDTEngine.derivatives()`. |
| `planet_sim/orgs_and_geniuses.py` | Expanded `GENIUS_DOMAINS` to all fields (`macroeconomist`, `natural_philosopher`, `cultural_aesthetic` added alongside jurist, theologian-mystic, political economist, systems scientist). |
| `planet_sim/ideology_dynamics.py`, `planet_sim/engine/institutions.py` | Added delta-threshold caching for per-state `z3`/CSP coalitions (`_coalition_cache_sig`), differentiated per-state parliament seat splits by ideology/debt/$r-g$, and added emergent **One-World Government Federation** (`one_world_gov` 100-seat federal Parliament + federated sub-unit states + chokepoint authority). |
| `planet_sim/engine/simulator.py`, `server.py`, `world_persistence.py` | Wired `sim.macro`, modular `autopilot_domains` (`terraforming`, `economy`, `utility`, `diplomacy`), organic state/settlement productivity differentiation, 5 new Sandbox interventions (`utility_shift_commons`, `utility_shift_syndicate`, `banking_panic`, `form_monetary_union`, `proclaim_one_world_gov`), GraphML `settlement_arbitrage_trade` layer, and `sim_lock`-protected endpoints (`/api/macro`, `/api/central_banks`, `/api/fx`, `/api/equations`). |
| `planet_sim/static/js/macro_ui.js`, `batch3_ui.js`, `charts.js`, `controls.js`, `templates/index.html` | Added **Central Banks** (`tab-cb`), **Exchange Rates** (`tab-fx`), and **Equations & Live Vars** (`tab-equations`) tabs in `BranchedMenu`; **13-category CPI** + **Expenditure & 16-Sector GDP** + **Inflation & Interest Rate** graphs; **Linear / Log₁₀** toggles on GDP & Population charts; **One-World Government Parliament** section in Laws; granular Autopilot domain checkboxes; and offline viewport **Sandbox Intervention Animations**. |

### 3. Verification Commands & Results
```powershell
Get-ChildItem planet_sim\static\js\*.js | ForEach-Object { node --check $_.FullName }
python -u planet_sim\tests_founders_sdt.py
python -u <scratch>/verify_econ_upgrade.py
```
- `JS_SYNTAX_OK`: All `.js` files in `planet_sim/static/js/` passed `node --check`.
- `EMERGENT_POD_TESTS_PASSED!`: `Year=220.0 Phase=chartered_settlement N=780 K_hab=6114.6 r_avg=1.67%/yr max_W=2.413 max_dW=0.0675 legends=7 rules=29`.
- `ECON_UPGRADE_VERIFICATION_OK!`: `Year=152.0 Pop=102,585 CPI=109.62 (Base Y100, chain=2.3978) Sectors=11/16 r_disc=5.25% r-g=-18.08% LP_Trade=0.556M SimworldBytes=622,388 Torch=False LLMCalls=0 OfflineAudit=OK`, with all Flask routes (`/`, `/api/tick`, `/api/macro`, `/api/central_banks`, `/api/fx`, `/api/equations`, `/api/economy`, `/api/space_economy`) returning `200 OK` and strict ZLB ($i_t \ge 0$) + $r_{\text{disc}} \in [1.5\%, 28\%]$ + `.simworld` round-trip verified.

---

## Batch 12: Pillar 2 Economic Theory Polish (2026-12-24)

- **`planet_sim/macro_economy.py`:**
  - **Conditional Convergence ("Miracle Growth"):** Added Solow/Barro frontier tech-diffusion catch-up (`convergence_boost`) proportional to $(A_{\text{frontier}} - A_s) / A_{\text{frontier}}$, gated by `education_index`, trade openness `(X+M)/Y`, and local stress $\psi$.
  - **Soft-Bounded Endogenous Discount Rate:** Converted `compute_bounded_discount_rate()` from a hard `[1.5%, 28.0%]` clip into an *ideal* operating band with smooth `tanh` saturation above/below (allowing extreme crisis overshoot up to ~`42%` or post-scarcity floor down to ~`0.5%` without `NaN`/`inf`), tracking `discount_band_status` (`ideal` | `below_ideal` | `crisis_overshoot`).
  - **Optimal Population Density ($\rho^*$):** Added `land_area_km2`, `pop_density`, `ideal_density`, `density_mult`, and `density_psi_drag` per settlement — giving agglomeration gains below $\rho^*$ and crowding/stress penalties above $\rho^*$, with vertical construction/real-estate unlocks raising $\rho^*$.

## Batch 12B: Pillar 3 High-Res (`128×64`) Coriolis Atmospheric GCM & HD Clouds (2026-12-24)

- **`.gitignore`:** Added `planet_sim/saves/checkpoints/*.simworld` to exclude auto-saved checkpoint archives from Git.
- **`planet_sim/atmosphere_gcm.py`:** New pure-`numpy` (torch-free, zero-LLM) **`128×64`** Coriolis atmospheric solver modeling exact $f(\phi)=2\Omega\sin\phi$, 3-cell Hadley/Ferrel/Polar winds, subtropical deserts, ITCZ rainforest band, Rossby waves, and rotating spiral typhoons (CCW NH / CW SH) with eyewalls and convective lightning — packed as a 32 KB RGBA base64 texture.
- **`planet_sim/engine/simulator.py`, `planet_sim/server.py`:** Wired `sim.atmosphere_gcm` into `PlanetSimulator.update(dt)`, exposed `'weather'` in `get_tick_state()`, and added `GET /api/weather` (under `sim_lock`).
- **`planet_sim/static/js/webgpu_planet_renderer.js`:** Upgraded cloud sphere to `128×64`, added live `THREE.DataTexture` weather polling, and enhanced `_createCloudTSLMaterial()` with multi-octave HD detail, dark storm anvils, and convective lightning flashes (fixed missing `uv` import from `'three/tsl'`; lowered cloud visibility gate to `pres >= 0.03`, balanced opacity to `0.22–0.44` with max `0.46` and clear-sky patches so surface terrain remains clearly visible, added slow Coriolis drift rotation, and raised early-atmosphere `weather_energy` baseline in `atmosphere_gcm.py`).
- **Time-Skip Speed Optimization (`simulator.py`, `macro_economy.py`):** Skipped `atmosphere_gcm.step()` during `fast_skip=True` (runs once on final step of `fast_forward`), and throttled `macro.step()` and `_solve_settlement_arbitrage_lp()` to **10-year intervals** during `fast_skip=True`.
- **Realism Naming Cleanup (`macro_economy.py`, `ideology_dynamics.py`, `orgs_and_geniuses.py`, `solar_system_engine.py`, `era_progression.py`):** Replaced fantasy/sci-fi faction labels with grounded political-science, national-accounts, institutional, and IAU-style designations (preserving all internal keys for `.simworld` & test compatibility).

## Batch 13A: Diagnostic Layer (`diagnostics_13a`) (2026-12-24)

- **`planet_sim/macro_economy.py`:** Added additive, zero-solver-risk diagnostics exposed under `macro.summary_dict()["diagnostics_13a"]`:
  - **Hornborg Biophysical Trade Ledger:** Post-`linprog` calculation of `net_embodied_land_ha`, `net_exergy_tj`, and `net_labor_years` along solved `settlement_arbitrage_trade` edges.
  - **Human Welfare / Sufficiency Index:** `sufficiency_welfare_index` (saturating above `$8k–$10k/cap` with `gini_proxy` drag) alongside raw GDP.
  - **Bettencourt SAMI Urban Residuals:** `sami_residuals` ($\xi_i$, $\beta=1.15$, $\nu=0.85$) across active settlements.
  - **3-Pillar Institutional Readout:** `institutional_pillars` (`state_capacity_S`, `rule_of_law_L`, `accountability_A`).

## Batch 13B: Macro, Inequality, Spatial Trade, Biophysical & Crisis Core (2026-12-24)

- **`planet_sim/macro_economy.py`:**
  - **Ultimate CES Production Function ($\sigma_s > 1$):** Replaced static Cobb–Douglas ($\alpha=0.36$) with CES production preserving $\mathcal{D}_\psi(\psi_{s,t})$, adding depletable social-reproduction/care stock $\Psi_{s,t}$ (`care_stock_psi`), Aghion inverted-U competition/frontier multiplier $\Phi_{\text{comp}}$, biophysical overshoot $\Omega_{\text{eco}}$, and exact CES marginal products for $w_{s,t}$ and $r_{s,t}$ (with climate-accelerated depreciation $\delta_K(\Omega_{\text{eco}})$).
  - **Ultimate Utility & Sufficiency Welfare:** Added Dixit–Stiglitz spatial price deflator $G_{s,t}^{\mu_s}(G_{s,t}^A)^{1-\mu_s}$, `$9k/cap` sufficiency saturation, $\ln\Psi_{s,t}$ care commons, and emergent Gini drag.
  - **Piketty, Goodwin, Slanina & Cloud Rent:** Added dynamic $\alpha_{\text{eff}}, \beta = K/Y$, inheritance flow $b = \mu_{\text{death}} m \beta$, inter-tick Goodwin $(\dot{v}/v, \dot{u}/u)$ oscillator, 40-agent Slanina non-conservative kinetic wealth exchange with portfolio-size return $r(v'_i)$ and progressive wealth tax (producing emergent `gini`, `top1_share`, `top10_share`), terrestrial Cloud Rent post-Era 2 (`srv_info_comm`), and distributional $\text{MPC}_s(u_s)$.
  - **Financial Instability & Spatial Trade:** Added 5×5 Bornholdt Ising sentiment ($\langle S \rangle$) + Cusp catastrophe ($D_{\text{cusp}} = 8b^3 - 27a^2$) gating banking panics & bounded fire-sale deleveraging (preserving ZLB $i_t \ge 0$); added Krugman/Amin cross-border labor immobility gate ($\gamma_{L,\text{intl}} = 0.02$) and unequal-exchange count (`unequal_exchange_edges`) feeding live CES/Cloud-Rent spreads into `biophysical_trade_ledger`.
- **`planet_sim/engine/physics.py`:** Added directed R&D ($\dot{A}/A$), physical material floor ($\epsilon^{\text{floor}} = 0.14$), Jevons rebound ($\theta_{\text{rebound}} = 0.35$), annual material footprint $F^{\text{mat}}_t$, and overshoot multiplier $\Omega_{\text{eco}} \in [0.55, 1.0]$.

## Batch 13C: Political, Legal, Urban, Systems & Ideological Upgrade (2026-12-24)

- **`planet_sim/engine/institutions.py` (`political_dynamics_13c`):** Reused `diagnostics_13a["institutional_pillars"]` (`state_capacity_S`, `rule_of_law_L`, `accountability_A`) directly to implement the **Narrow Corridor** 4-state classifier (`absent` | `despotic` | `shackled` | `paper_leviathan`), **Ibn Khaldun / Bennabi** `'aṣabiyyah` cohesion & luxury-decay cycle (`bennabi_synthesis`, `jabri_triad`), **Alatas** corruption stages (1–3), **Levitsky & Ziblatt** democratic guardrails (`mutual_toleration`, `institutional_forbearance`), **Poulantzas vs. Miliband** `relative_autonomy`, **Dalio** `reserve_privilege_index` / `reserve_run_risk`, **Go** `imperial_modality`, **Diamond** `ecological_masking_risk`, **asymmetrical plurinational veto**, **Unger** `constitutional_speed_mode`, and **municipalist commons** (`participatory_budgeting`, `bound_mandates`) — zero hard-coded historical year timers.
- **`planet_sim/interplanetary_law.py` (`legal_pluralism_13c`):** Added classical *qāḍī / muḥtasib / maẓālim* procedural separation + ruler–jurist bartering contract, bifurcated colonial dualism + repugnancy overrides, and **Stone's 3-part ecosystem legal standing** (`evaluate_ecosystem_standing_sat()`, cached under `sim_lock`).
- **`planet_sim/macro_economy.py` (`systems_13c`):** Added Bettencourt impervious expansion $\gamma_A = 0.018$, `singularity_pressure` ($t_c$), **Ashby's Law of Requisite Variety** (`ashby_disturbance_variety`, `ashby_regulator_bits`, `ashby_variety_deficit`), **Kuramoto** synchronization `kuramoto_sync_R` + `te_macro_to_psi_proxy`, **Sterman** capital-vintage labor-displacement lag (`capital_vintage_lag_yr`, `vintage_displacement_lag`), and **ghost-work** last-mile labor share (`ghost_work_share`).
- **`planet_sim/ideology_dynamics.py` (`articulation_13c`):** Added **Gramsci / Hall / Laclau** hegemonic articulation (`hegemony_mode`, `equivalential_chain_strength`, `empty_signifier_salience`, `algorithmic_hypernudge_bypass`).
- **`planet_sim/engine/simulator.py`:** Wired live Batch 13C cross-domain couplings into `institutions.step()`, `space_law.evaluate_ecosystem_standing_sat()`, and `ideology.update_hegemonic_articulation()`.
- **`planet_sim/engine/institutions.py` (`compute_parliament_seats`):** Replaced hardcoded `21`-seat per-state and `100`-seat One-World parliament sizes with the closed-form dynamic odd-seat formula (`[5, 1499]`, odd parity, $\Phi_{\text{regime}} \cdot \Phi_{\text{state}} \cdot \Phi_{\text{spatial}}$ multipliers, codified amendment gates $\Gamma_{\text{collapse}}, \Gamma_{\text{drift}}, \Gamma_{\text{align}}$ vs. uncodified elastic drift, and dynamic `maj = total_seats // 2 + 1`).
- **Full GUI Sync for Batches 12–13C & Dynamic Parliaments (`macro_economy.py`, `simulator.py`, `server.py`, `index.html`, `macro_ui.js`, `networks_ui.js`):** Upgraded `build_live_equations_snapshot()` & `/api/equations` from 8 pre-Batch 12 equations to **14 live cross-domain equations** (CES production, directed R&D/Jevons, soft-bounded discount rate, Sufficiency Welfare, Piketty/Goodwin/Slanina, Bornholdt Ising/Cusp, Hornborg unequal exchange, Bettencourt/Ashby/Kuramoto/Sterman, Dynamic Parliament sizing, `'aṣabiyyah`/guardrails/hegemony/Stone standing/Coriolis GCM) with live search filtering and a `3D Phase Space ↗` shortcut; added live GUI cards across **Terraform** (`128×64` GCM weather), **Economy** (Batch 13A/B inequality/crisis/Hornborg + Batch 13C urban/systems), **Laws** (dynamic seat/target/majority badges + Batch 13C Narrow Corridor/`'aṣabiyyah`/guardrails), **Ideology** (Gramsci/Hall/Laclau articulation), and **Solar System** (classical procedural courts, colonial dualism, Stone SAT ecosystem standing).

## Batch 13D (Phase 1 Unification Bug Fixes — 2026-12-24)

- **`planet_sim/server.py` (`A-01`, `A-03`):** Fixed `/api/phase_space_data` to read canonical `get_tick_state()` keys (`planetary`, `cliodynamics`, `celss`, `institutions['one_world_gov']`, `planet_r_minus_g_pct`, `planet_inflation_pct`). Moved `/api/reset` reads of `sim.prior_run_tag`/`space_prior_run_tag`/`single_prior_mode` inside `with sim_lock:` and preserved `single_prior_mode`.
- **`planet_sim/macro_economy.py` (`E-02`, `E-03`, `E-04`, `T-01`):** Made `_recompute_category_weights()` pure (no mutation of `planet_category_weights` inside settlement loop); added `@property def ces_sigma`; iterated `orgs_geniuses.geniuses.values()` filtered by `breakthrough_triggered`; aligned `build_live_equations_snapshot()` to canonical `physics` (`material_footprint_tons_yr`, `jevons_rebound`, `material_floor`), Hornborg (`net_exergy_tj`, `net_embodied_land_ha`, `net_labor_years`), and `guardian_standing_active` keys; removed the partial overwrite inside `macro.step()`.
- **`planet_sim/tech_emergence.py` (`T-02`):** Matched canonical `GENIUS_DOMAINS` (`systems_scientist`, `natural_philosopher`, `political_economist`, `macroeconomist`) so genius R&D catalysis fires.
- **`planet_sim/engine/geopolitics.py` (`P-02`) & `planet_sim/llm_narrator.py` (`T-05`):** Added `active_wars` tracking on war/peace transitions for wartime Kessler/treaty breach checks; fixed narrator to read `sim.geopolitics.news_feed[:5]`.
- **`planet_sim/ideology_dynamics.py` (`P-06`), `planet_sim/spacer_demographics.py` (`D-02`, `W-02`), & `planet_sim/engine/simulator.py` (`P-07`, `T-03`, `E-04`):** Fixed `env_vec` loop-variable leak via `env_vecs_by_state`; passed `effective_K` to `spacers.step()` and replaced the `max(1e5, ...)` population floor with `max(20.0, ...)` deducting only available `N - 20`; scaled autopilot diplomacy to `[-100, +100]`; propagated `dt_heavy` to all 8 throttled subsystems in `fast_skip`; moved `build_live_equations_snapshot()` to a single unified refresh at Step 14E.
- **Frontend (`networks_ui.js`, `macro_ui.js`, `batch3_ui.js` — `F-02`, `E-03`, `F-08`):** Switched `traceEventLineage()` to `window.app.branchedMenu.select('tab-courts')`; aligned Hornborg ledger keys in `macro_ui.js`; wired `#ow-chokepoint-badge` dynamically; bound `change` listeners on all 7 Economy/Cliodynamics filter & limit selects in `batch3_ui.js`.

## Batch 13E (Phases 2 & 3 Full Unification & Deduplication — 2026-12-24)

- **Canonical Constants, Persistence & SAT (`config.py`, `world_persistence.py`, `interplanetary_law.py`, `knowledge_graph.py`, `llm_narrator.py`, `orgs_and_geniuses.py`, `emergence_engine.py`, `ideology_dynamics.py`, `simulator.py`):** Added `E_BASELINE_RATIO = 0.0085`, `AUTOPILOT_TARGET_H2O = 0.44`, and `CHECKPOINT_EVENT_MAP` in `config.py`; added `spatial_trade`, `spatial_alliances`, and per-state `judicial_citations_*` layers to `build_unified_networkx_graph()`; fixed `evaluate_ecosystem_standing_sat()` tautology with a real Z3 implication + standing check; registered `constitutional_moment`, `resource_scarcity`, and `isru_expansion` KG factors; implemented `__getstate__`/`__setstate__` on `IdeologyDynamicsEngine`, `OrgsAndGeniusesEngine`, `EmergenceEngine`, and `PlanetSimulator`; replaced hardcoded `E/1000.0` elite ratios and stale `stone_kin_band`/`clan_chiefdom`/`early_agrarian` era IDs.
- **Ideology–Laws Seat & Pillar Unification (`institutions.py`, `ideology_dynamics.py`):** `InstitutionsManager` now owns canonical `rule_of_law_L` from actual statutes/courts (blended with fiscal debt drag); `ideology_dynamics._sync_to_institutional_system()` dynamically scales doctrinal faction seats to `inst_sys.total_seats`; exposed `ideology_faction_seats` and `ideological_coalition_names` in `to_dict()`; propagated live `ecumenopolis_active` & `psi_global` into both parliament sizing paths.
- **Macro, Space, CELSS, Physics & SDT Unification (`macro_economy.py`, `space_economy.py`, `celss_thermodynamics.py`, `engine/physics.py`, `engine/optimizer.py`, `engine/cliodynamics.py`, `engine/urban_morphology.py`, `solar_system_engine.py`, `engine/simulator.py`):** Routed `space_economy` price wedges into `macro_economy` Walrasian clearing (`E-01`) and volatile injections through `celss.inject_external_volatiles()` (`W-03`); pruned abandoned homeworld settlements and propagated renames/relocations + `urban.invalidate_city()` (`D-01`); bounded runaway sovereign `debt_to_gdp <= 2.50` with forced crisis restructuring above `1.85x` GDP; coupled `sdt.S` to macro `debt_to_gdp` and computed per-state `real_wages`/`fiscal_health` (`D-03`); separated `urbanization` from `N/K` (`D-04`); added `atmosphere.home_scarcity_score()` (`W-04`); aligned `optimizer.py` to `AUTOPILOT_TARGET_H2O` and `E_BASELINE_RATIO`.
- **Frontend Phase 3 Deduplication & Polish (`sim_shared.js`, `index.html`, `style.css`, `macro_ui.js`, `networks_ui.js`, `charts.js`, `controls.js`, `webgpu_planet_renderer.js`, `planet_lod.js`, `phase_space_map.html`, `server.py`):** Added shared offline `sim_shared.js` (`formatPop`, `formatMoneyMCr`, `cpiColor`, `renderSeatBar`) consumed by `macro_ui.js` and `networks_ui.js`; removed dead `.sidebar-tabs`/`.tab-btn` CSS; removed the `0.75 atm` Year 0 floor in both 3D renderers; paused cloud rotation when paused/`prefers-reduced-motion` and gated `/api/weather` polling to `3d`+`homeworld` with `.dispose()`; fixed `controls.js` optimistic Play/Pause, history preservation, and paused poll throttling; auto-scaled `charts.js` early linear population; added `live_trail` to `/api/phase_space_data` and rendered it on `/phase_space_map`.
- **Unified Ideology Factions & Hemicycle Seat Chart (`sim_shared.js`, `networks_ui.js`, `institutions.py`, `style.css`):** Switched the Laws panel (`#tab-laws`) and One-World Parliament aggregation (`_refresh_one_world_parliament`) to render the live evolving `ideology_faction_seats` and `ideological_coalition_names` directly (with `party_seats` fallback); replaced the horizontal seat bar with an offline inline SVG **parliamentary hemicycle (semicircle)** displaying concentric seat dots (`<= 160` seats) or proportional arc wedges (`> 160` seats) with hover tooltips and a center `SEATS · MAJ` readout.

## Batch 14: 7-Form `(E, L, J)` Balance, Selectorate Theory, Materialist Ideology & Executive Leaders (2026-12-24)

- **Canonical Taxonomy & KG (`config.py`, `knowledge_graph.py`):** Added 7 mutually exclusive horizontal government forms (`GOV_FORMS_7`: `parliamentary`, `presidential`, `semi_presidential`, `directorial`, `absolute_monarchy`, `dictatorship`, `theocratic`), orthogonal axes (`VERTICAL_STRUCTURES`, `PARTY_SYSTEMS`), new event types (`regime_shift`, `coup`, `impeachment`, `no_confidence`, `leader_succession`) in `CHECKPOINT_EVENT_MAP`, and KG factors (`selectorate_coup`, `resource_curse_rent`, `cohabitation_crisis`, `imperial_extraction`).
- **Core Political Engine (`planet_sim/engine/institutions.py`):** Added quantitative `(E, L, J)` separation-of-powers balance (`E + L + J == 1.0`, shifting dynamically with war, unearned rents, crisis PSI, federalism, and rule of law), Selectorate Theory (`sel_W`, `sel_S`, `sel_ratio`, `loyalty_norm`, discretionary slack `R − M`, public/private goods mix `x vs g`, resource-curse windfall coupling, `democratic_lock_in`, and `optimal_tax_rate`), orthogonal axes (`vertical_structure`, `party_system`, `technocracy_index`, `ceremonial_monarch`), and deterministic `ExecutiveLeader` state (lineage-linked, age/illness/approval/cohabitation/survival hazard, coup/impeachment/no-confidence/hereditary succession, and rolling `former_leaders` history) with backwards-compatible `_ensure_batch14_defaults()`.
- **Materialist Ideology & Live Equations (`ideology_dynamics.py`, `macro_economy.py`, `simulator.py`):** Added `expansion_frontier` and `imperial_extraction` materialist pressures to `update_hegemonic_articulation()`; wired `unearned_rent_ratio`, `active_wars`, and `lineages_engine` into `institutions.step()`; expanded `/api/equations` to **16 live cross-domain equations** (`eq_selectorate`, `eq_elj_balance`).
- **Offline UI (`sim_shared.js`, `networks_ui.js`, `index.html`):** Added deterministic offline SVG `renderLeaderPortrait()` and `renderELJBar()`, rendered the Executive Leader + Lineage card with `(E, L, J)` balance, orthogonal tags, and Selectorate `(sel_W, sel_S, x vs g, Slack, Lock-In)` inside `#tab-laws`, and surfaced materialist expansion/imperial drivers inside `#tab-ideology`.
- **Rebuilt Prior Embeddings (`prior_embeddings/`):** Built & activated `temp_20261224_061136` (`21,000` balanced concepts × `128` dims from `temp/` Themes `1_`–`6_`, `is_synthetic_fallback: False`) alongside archived `Law_Section_20261213_000042`, `READING_COLLECTION_20261213_001107`, and `isaac_arthur_space_economies_20261214_222932`.

## Batch 14B: Overton Window, Lagged Doctrine, Bobbitt 6-Mode Apex Courts & Dual-Channel Citations (2026-12-24)

- **Corpus Rebuild & Cleanup (`build_prior_embeddings.py`, `prior_embeddings/`):** Added evenly spaced `per_file_cap` sampling; built & activated **`temp_20261224_062026`** (**527 / 531 books contributed**, `53,400` chunks → `21,000 × 128` dims); deleted outdated runs (`Law_Section_20261213_000042`, `READING_COLLECTION_20261213_001107`, `temp_20261224_061136`) while preserving `isaac_arthur_space_economies_20261214_222932`.
- **Constants, Physics, KG & Genius Promotion (`config.py`, `knowledge_graph.py`, `physics.py`, `orgs_and_geniuses.py`):** Registered `landmark_ruling`, `precedent_overruled`, and `constitutional_realignment` in `CHECKPOINT_EVENT_MAP`; registered 6 KG factors (`overton_shift`, `landmark_supersession`, `executive_constitutionalism`, `crisis_ratchet`, `intergenerational_standing`, `global_market_federalism`); added `atmosphere.overshoot_severity()`; added deduplicated `register_paradigm_justice()` (`domain="constitutional_jurist"`).
- **Overton Window (`ideology_dynamics.py`):** Derived 6-axis `overton_windows[sid]` with climate/flood/overshoot shifts (`overshoot_severity`), `one_party`/orthodoxy narrowing, crisis/genius widening, and read-only getters (`get_polity_vec`, `get_polity_coalition_axes`, `get_polity_overton`).
- **Selectorate Capture, Crisis Ratchet & Bobbitt Apex Courts (`institutions.py`, `simulator.py`, `macro_economy.py`):** Fixed stale `"republican"` → `"presidential"` checks; replaced random bill directions with lagged Ideology coalition + `sel_W_eff` + Overton eligibility gate (with autocratic `sel_W_eff < 0.20` and Ackerman `psi > 0.70` bypasses) and coalition `proposer_meme`; implemented `sel_W_eff` (Top-1% & lineage HHI capture), `unearned_rent_eff`, `Δhazard_glut`, `η_war`, Rossiter `crisis_hysteresis` (`τ_decay = 55 yr`), `nondelegation_gate`, `exec_const_drag`, `light_lag_autonomy_req`, and `global_market_federalism_gap`; built 7-type entropy + 6D prototype `Court`/`Justice` profiles (Bobbitt 6 modalities, `founding_vec` Originalist overruling, non-binary `cites`/`distinguishes`/`narrows`/`overrules` DAG edges, Ackerman realignment, dual-channel `temp_20261224_062026` vs. `isaac_arthur_space_economies` citations, and landmark justice promotion into Geniuses).
- **Offline UI (`sim_shared.js`, `networks_ui.js`, `index.html`):** Added `renderBobbittBars()` and `renderOvertonBars()`, Apex Court Bench & Notable Justices profile cards (SVG portraits, philosophy label, Shannon entropy `H(w)`, landmarks authored) in `#tab-courts`, 6-axis Overton Window bars in `#tab-ideology`, `sel_W_eff`/`H_crisis`/`exec_const_drag` in `#tab-laws`, and dual-channel `corpus_source` citations + `relation_type` badges on statute and precedent cards.
- **Grounded Genius Treatise Titles & Work Content (`orgs_and_geniuses.py`, `networks_ui.js`):** Replaced the single stock `treatise_prefix` per domain with `_compose_treatise_title()` drawing thematic cues from each genius's `temp_20261224_062026` corpus inspiration across 8 scholarly title frames; populated `work_content` (thesis excerpt, `corpus_source`, `axis_shifts`, `mechanism`, `world_effect`) including promoted `constitutional_jurist` justices; added an expandable `<details>` reader panel inside each Genius card.
- **Per-Polity Apex Court Selector & One-Word Sovereign Names (`index.html`, `networks_ui.js`, `engine/planet.py`):** Added `#court-state-select` inside `#tab-courts` synced bidirectionally with `#inst-state-select` so users can inspect each sovereign unit's distinct apex court bench, justices, and citation DAG directly (with polity name shown in `#court-bench-summary`); upgraded `_syncStateSelector()` to refresh option labels on rename/reseed; replaced verbose state titles with a 24-name phonaesthetic one-word `STATE_NAME_FAMILIES` pool sampled without replacement per seed (`maritime_classical`, `northern_border`, `steppe_highland`, `archipelagic`).
- **DOM Stability & Fullscreen Paradigm Treatise Tree (`AGENTS.md`, `orgs_and_geniuses.py`, `index.html`, `style.css`, `networks_ui.js`):** Added Hard Invariant #6 (Cross-File Synchronization / Anti-Drift Rule) to `AGENTS.md`. Fixed poll-driven text-selection loss and `<details>` collapse via `_openTreatises`, `_panelSigs` signature diffing, and `_hasSelectionInside()` guards (deferring refresh on `selectionchange`). Added canonical `INTELLECTUAL_RELATIONS`, `GeniusAgent.parent_links`, `archived_treatises`, and `_link_treatise_lineage()` (`influencedBy` / `synthesizedFrom` / `refutedBy` using cosine affinity, epistemic decay `TAU_MEMORY_YEARS=1800`, and polity/org transmission bonus), exposed via single-source-of-truth `summary_dict()["treatise_tree"]` with pickle-safe `__setstate__` defaults. Added 100% offline fullscreen `#paradigm-tree-modal` with pan/zoom timeline canvas, domain lanes, edge-type toggles, and clickable lineage inspector.

## Batch 15: Technology Domain Consolidation, Sci-Fi Equations (N1–N5) & True Branching Tech Tree (2026-12-24)

- **15A — Consolidation, Dead-Key Fixes & SSOT Tree Payload (`tech_emergence.py`, `engine/technology.py`, `engine/simulator.py`, `solar_system_engine.py`, `orgs_and_geniuses.py`):** Populated previously silent dead bottleneck `"deep_space_lag"` from normalized orbital two-way light-lag $\tau$; wired live `spatial_network` (`trade_graph` / `alliance_graph`) edge weights $W_{ij}$ and doctrine cosine compatibility into `_diffuse_across_networks()`; split `canonical_tech_level` (Base 26 `TECH_TREE`) vs. `composite_tech_level` (All 42 `COMBINATORIAL_CATALOG`) while keeping `total_tech_level` aliased for compatibility and routing legacy fallback gates (`0.85`, `0.90`, `1.35`, `1.65`, `1.85`) through `canonical_tech_level`; deprecated `TechnologyEngine.update()` (Base 26 remains read-only catalog); added pickle-safe `__getstate__`/`__setstate__` defaults; emitted canonical spanning arborescence `tree_edges` + secondary `bridge_edges` from `dag_summary_dict()`.
- **15B — Sci-Fi Equations N1–N5 & Subsystem Coupling (`tech_emergence.py`, `macro_economy.py`, `engine/physics.py`, `interplanetary_law.py`, `emergence_engine.py`, `engine/knowledge_graph.py`, `server.py`):** Implemented **N1** Absorption & Maturity Gate ($\mathcal{A}_{s,k,t}$), **N2** Doctrine Fork Speciation ($\mathbf{d}_{s,t}$, $\Delta_{\text{fork}}$), **N3** Scale-Coupled Monoculture Hazard ($H_{\text{mono}}$), **N4** Stranded-Capital Transition Shock ($\Xi_{\text{strand}}$), and **N5** Dual-Use Proliferation Pressure ($\Pi_{\text{dual}}$). Coupled $\mathcal{A}$ and $H_{\text{mono}}$ into `macro_economy.py` ($A_{\text{endog}}$), $\Xi_{\text{strand}}$ into $\Phi_{\text{comp}}$ & $\delta_K$, `ip_regime_rd_mult` into `physics.py`'s `directed_rd_rate`, `treaty_coverage` back from `interplanetary_law.py`, and $H_{\text{mono}}$ into `emergence_engine.py`'s `coupling_tightness`; registered 4 new KG root factors and expanded `/api/equations` from 16 → **18 live cross-domain equations** (`eq_tech_absorption_doctrine`, `eq_tech_hazard_dualuse`).
- **15C — Fullscreen True Branching Tech Tree UI (`index.html`, `networks_ui.js`, `controls.js`):** Replaced `#tab-tech`'s hardcoded 26-chip HTML and manual `nameToId` map in `controls.js` with a dynamic SSOT summary (`canonical` vs. `composite`, live N1–N5 bar, top bottlenecks, frontier progress bars, branch progress bars, principles & off-world artifacts) guarded by `_shouldSkipRender()`. Added 100% offline fullscreen `#tech-tree-modal` (reusing `.fullscreen-modal`/`.ptree-*` styles) rendering trunk-to-canopy Bézier limbs (`tree_edges`) + dashed cross-discipline bridges (`bridge_edges`), diamond Principles vs. circular Artifacts, radial frontier progress & absorption rings, dual-use hazard halos, doctrine-fork tinting, bottleneck heat overlay, pan/zoom, `Esc` close, and jumpable prerequisite/unlock side inspector.
- **15D — Doc Parity & Verification (`master_project_details/MASTER_PROJECT_DETAILS.md`, `ARCHITECTURE.md`):** Fixed header typo `Planenatary` → `Planetary` and documented Batch 15 equations/tree across docs.
- **Offline LaTeX Equation Typesetter (`macro_economy.py`, `sim_shared.js`, `style.css`, `macro_ui.js`, `index.html`):** Added canonical `"latex"` fields alongside `"formula"` for all 18 equations in `build_live_equations_snapshot()`; added 100% offline zero-CDN recursive-descent `SimShared.renderLatexMath()` (stacked fractions, overdots, superscripts/subscripts, Greek/operators, serif math typography); updated `#tab-equations` with selection-safe diff gating and bumped subtitle to 18 equations.

## Batch 16: Geniuses & Schools Reform — 3-Point Complementary Synthesis & Plain-English Profile Cards (2026-12-24)

- **True 3-Point Corpus Synthesis (`prior_loader.py`, `orgs_and_geniuses.py`):** Added `extract_clean_sentence()` (drops truncated mid-sentence openings/headers) and `query_nearest_excluding()` (finds a third complementary bridge book excluding both parent books). Upgraded `synthesize_genius_vector()` to emit `synthesis_triad` (`tradition_a`, distinct `tradition_b`, emergent `bridge_c`, blend weights, and cosine affinities).
- **Zero-Abbreviation Plain-English Effects & Named Orgs (`orgs_and_geniuses.py`):** Added canonical `TRADITION_FULL_NAMES`, `AXIS_FULL_LABELS`, `clean_book_title()`, and `build_plain_effects()` translating every statutory modifier and all 6 ideological axes into full English sentences with exact numeric percentages (zero abbreviations). Populated inline `disciples_org_names`, `resisted_org_names`, `total_orgs_considered`, live `breakthrough_readiness` for formulating thinkers, and unified `is_judicial_thinker` badges for promoted Apex Justices.
- **Dedicated Sub-Tab View & 4 Offline SVG Visuals (`index.html`, `sim_shared.js`, `networks_ui.js`, `server.py`):** Added sub-tab switcher inside **Orgs & Systems** (`Organizations & Scaling` | `Geniuses & Schools`) with filter dropdown (`All` / `Formulating` / `Published` / `Judicial Thinkers` / `Schools`), compact expandable Profile & Briefer Cards (guarded by `_openTreatises` + `_shouldSkipRender()`), **Scholar Portrait SVG**, **Synthesis Triangle SVG**, **6-Axis Diverging Ideological Pull Chart**, **Adoption & Resistance Bar** with every named org listed inline, and **Orthodox vs. Revisionist School Drift meter**. Added optional strictly on-demand `POST /api/genius/expand_essay` (defaulting to offline deterministic 3-point essay; optional LLM toggle never runs inside ticks).

## Batch 17: 206-Node Technology Tree, Continuous Sagan Kardashev Float & K-0/1/2 Milestone Ages (2026-12-24)

- **206-Node Acyclic Tech Catalog (`tech_catalog_206.py`, `tech_emergence.py`):** Expanded from 42 → **206 unique nodes** (**401 DAG edges**, strictly acyclic, zero dangling prerequisites, preserving all 26 Base `TECH_TREE` IDs, 8 principles, and 8 spacefaring artifacts) across 5 branches (`energy`: 45, `bio`: 34, `comp`: 35, `mats`: 31, `space`: 61) and 7 tiers (`T0`–`T6`), with `log_power_w`, `megastructure_p_max_w` (31 megastructures), `doctrine_fork`, `displacement`, `dual_use_risk`, and `bottleneck_tags`. Fixed `gas_turbines`/`titanium_kroll_refining`/`superalloys_creep` cycle.
- **Continuous Carl Sagan Kardashev Float $K(t)$ (`tech_emergence.py`, `simulator.py`):** Implemented $K(t) = (\log_{10}(P_{\text{eff}}) - 6)/10$ with absorption-weighted $P_{\text{cap}}(t) = P_0 \exp(\sum w_k \mathcal{A}_k) + \sum P_{m,\max} \mathcal{A}_m \eta_m$, structural floor $\phi_{\text{floor}} = 0.18$, and live `orbital_solar_gw` input. Safe migration in `_ensure_batch15_defaults()` upgrades older 42-node `.simworld` saves cleanly to 206 nodes while preserving unlocked IDs.
- **Disciplined Kardashev-0 / 1 / 2 Milestone Ages (`config.py`, `engine/geopolitics.py`, `index.html`, `controls.js`):** Replaced flat 5-milestone list with 11 `kardashev_min`-gated milestones spanning **Kardashev-0** (`K-0.15`–`K-0.85`), **Kardashev-1** (`K-1.00`–`K-1.70`), and **Kardashev-2** (`K-2.00`–`K-2.55`), preserving legacy keys (`satellites`, `space_elevator`, `kardashev_1`, `ecumenopolis`, `dyson_swarm`). Added live Kardashev Scale Gauge in `#tab-terra`.
- **UI, Anti-Drift & Live Equations (`macro_economy.py`, `networks_ui.js`, `index.html`, `style.css`, `server.py`):** Expanded `/api/equations` from 18 → **19 rendered LaTeX equations** (`eq_kardashev_sagan`); removed stale `"42"` references; upgraded `#tech-tree-canvas` to **`T0`–`T6`** with multi-column packing, cursor-centered zoom, CSS size fix, and megastructure `P_max` / build-out `η` readouts. Also added standalone `#tab-geniuses`, horizontal + vertical resizable sidebar splitters + tab fullscreen toggle, `.simworld` XHR upload progress bar, and `_sanitize_json_value()` `NaN`/`Infinity` protection on `/api/state` and `/api/tick`.

## Batch 18: Split Population Cap, Sovereign Off-World States, Diverse Geniuses & Trade Route Inspector (2026-12-24)

- **18A — Split Population Cap & Off-World Sovereignty (`tech_emergence.py`, `engine/planet.py`, `engine/institutions.py`, `ideology_dynamics.py`, `engine/geopolitics.py`, `engine/simulator.py`, `server.py`):** Preserved Qamar's `~2.0e12–2.2e12` planetary waste-heat cap while adding uncapped `compute_offworld_megastructure_capacity()` (`HABITAT_MEGASTRUCTURE_CAP` up to `10^17+` for `ringworld_segments` / `alderson_strip_arrays`). Exposed `homeworld_capacity`, `offworld_capacity`, `system_carrying_capacity`, `offworld_population`, `total_system_population`, and `offworld_share_pct` in `get_tick_state()`; switched `/api/phase_space_data` to dynamic `max(2.0e12, 1.1 * k_cap)` axis; switched milestone `pop_req` checks in `geopolitics.py` to system-wide population. Added `body_id`, `origin_colony_id`, `is_offworld_sovereign`, and `parent_state_id` to `StateFaction`; added `InstitutionsManager.register_sovereign_state()`, `IdeologyDynamicsEngine.register_polity()`, auto-growing `geopolitics.relations`, and `_check_offworld_sovereignty()` ($\Pi_{\text{sov}, c} \ge 0.72$, writing `SIM.secededFrom` in `rdflib`).
- **18B — Endogenous Caps, Nested Councils & Diverse Geniuses (`orgs_and_geniuses.py`, `engine/institutions.py`):** Scaled `effective_max_geniuses` (`6 → 24`) and `effective_max_orgs` (`18 → 48`) with $\log_{10}(N_{\text{system}})$, and stretched `effective_tau_memory_years` (`1800 → 14,400` yr) with `archival_indexing`, `computers`, `dtn_routing`, and `cold_storage_vaults`. Kept the `1499`-seat chamber ceiling while adding `compute_nested_council_tiers(N)` metadata to `institutions.py`. Replaced 7 hardcoded genius `bridge_pair` tuples with `sample_balanced_tradition_pair()` (inverse-count anti-repetition across **all 28 unordered tradition pairs**) plus deterministic `classify_sub_school()` (explicitly surfacing **`Historical Materialist / Marxist`**, **`Ecological & Biophysical Economist`**, **`Islamic Legal-Ethical Thinker`**, **`Postcolonial & Decolonial Theorist`**, **`Inequality & Welfare Economist`**, **`Monetary & Trade Economist`**, and **`Critical Constitutionalist`**).
- **18C — Interactive Toggleable Trade Route Inspector (`server.py`, `index.html`, `networks_ui.js`):** Added single-source-of-truth `GET /api/trade_routes` covering both surface (Qamar) and interplanetary routes with **Goods, Energy (MW), Volatiles (t/yr), Metals/Ore (t/yr), People (migrants/yr), Data/Compute (Gbps), Diffusion Rate, Light-Lag $\tau$, $\Delta v$, Markup $\mu$, and Hornborg Biophysical Net Transfer**; added filterable route list + clickable Cargo Card inside `#tab-networks` and displayed `sub_school` badges on Geniuses & Schools cards.
