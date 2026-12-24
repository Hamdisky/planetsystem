"""
planet_sim/tech_catalog_206.py
Canonical 206-node Technology Tree Catalog for Hamdi's Planetary Simulator (Batch 17).

Preserves all 26 Base `TECH_TREE` IDs, 8 `SCIENTIFIC_PRINCIPLES`, and 8 `SPACEFARING_ARTIFACTS`
plus 164 historical, industrial, bio-medical, computational, materials, orbital, and
Kardashev Type II+ nodes across 5 branches (`energy`, `bio`, `comp`, `mats`, `space`)
and 7 tiers (`T0`..`T6`).

Every node also carries:
  - `log_power_w` (w_k >= 0): continuous Sagan Kardashev log-power weight
  - `megastructure_p_max_w`: nameplate Watt ceiling for smooth continuous build-out (eta_m)
  - `doctrine_fork`, `displacement`, `dual_use_risk`, `bottleneck_tags`
"""

from __future__ import annotations

from typing import Any

# Tuple format:
# (id, display, branch, tier, kind, prereqs, fork, disp, dual, log_pw, mega_pmax, btags, desc)
_RAW_NODES_206: list[tuple[Any, ...]] = [
    # ========================== ENERGY (44 nodes) ==========================
    ("fire", "Fire Control", "energy", 0, "artifact", [], "balanced", 0.0, 0.0, 0.25, 0.0, [], "Thermal mastery, cooking, and early camp heating."),
    ("hearth_masonry", "Hearth and Kiln Masonry", "energy", 0, "artifact", ["fire"], "balanced", 0.0, 0.0, 0.20, 0.0, ["eroi_deficit"], "Refractory hearths and enclosed kilns for ceramic and smelting heat."),
    ("charcoal_pyrolysis", "Charcoal Pyrolysis", "energy", 1, "artifact", ["hearth_masonry"], "balanced", 0.0, 0.0, 0.25, 0.0, ["eroi_deficit"], "Low-oxygen wood pyrolysis raising energy density for furnaces."),
    ("draft_ventilation", "Chimney Draft Ventilation", "energy", 1, "artifact", ["hearth_masonry"], "balanced", 0.0, 0.0, 0.18, 0.0, ["climate_stress"], "Passive convective draft stacks for efficient kilns and heated dwellings."),
    ("prin_thermodynamics", "Statistical Thermodynamics", "energy", 1, "principle", ["fire", "writing"], "balanced", 0.0, 0.0, 0.35, 0.0, ["eroi_deficit", "climate_stress"], "Carnot efficiency bounds, entropy budgets, and phase-change heat engines."),
    ("combustion", "Combustion Engines", "energy", 1, "artifact", ["fire", "prin_thermodynamics"], "balanced", 0.25, 0.0, 0.55, 0.0, ["eroi_deficit"], "Chemical and fossil thermodynamic power cycles."),
    ("steam_turbines", "Rankine Steam Turbines", "energy", 2, "artifact", ["combustion", "steel"], "balanced", 0.28, 0.0, 0.65, 0.0, ["eroi_deficit"], "High-pressure superheated steam turbines for baseload mechanical power."),
    ("coal_gasification", "Coal Gasification", "energy", 2, "artifact", ["charcoal_pyrolysis", "combustion"], "balanced", 0.22, 0.0, 0.45, 0.0, ["eroi_deficit"], "Syngas conversion enabling cleaner industrial fuel routing."),
    ("gas_turbines", "Brayton Gas Turbines", "energy", 2, "artifact", ["combustion", "alloy_tool_steels"], "balanced", 0.30, 0.0, 0.62, 0.0, ["eroi_deficit"], "High-temperature continuous-combustion turbines for power and propulsion."),
    ("prin_electromagnetism", "Electrodynamics", "energy", 2, "principle", ["combustion", "mathematics"], "balanced", 0.0, 0.0, 0.40, 0.0, ["eroi_deficit", "gravity_well_cost"], "Unified electromagnetic field theory enabling induction grids and telemetry."),
    ("electricity", "Electrical Grid", "energy", 2, "artifact", ["combustion", "prin_electromagnetism"], "balanced", 0.35, 0.0, 0.85, 0.0, ["eroi_deficit"], "Centralized electric power generation and distribution networks."),
    ("ac_transformers", "Polyphase AC Transformers", "energy", 2, "artifact", ["electricity"], "balanced", 0.20, 0.0, 0.45, 0.0, ["eroi_deficit"], "Step-up and step-down voltage conversion for continental transmission."),
    ("hvdc_transmission", "HVDC Transmission", "energy", 3, "artifact", ["ac_transformers", "semiconductor_lithography"], "centralized_scale", 0.26, 0.0, 0.48, 0.0, ["eroi_deficit"], "Low-loss high-voltage direct-current interconnects spanning hemispheres."),
    ("grid_storage_chem", "Electrochemical Grid Storage", "energy", 3, "artifact", ["electricity", "alloy_tool_steels"], "distributed_autonomy", 0.28, 0.0, 0.38, 0.0, ["eroi_deficit", "climate_stress"], "High-cycle utility battery banks smoothing intermittent generation."),
    ("pumped_hydro_thermal", "Pumped-Hydro and Thermal Storage", "energy", 2, "artifact", ["electricity", "steam_turbines"], "balanced", 0.18, 0.0, 0.35, 0.0, ["climate_stress"], "Gravity and phase-change heat reservoirs for grid balancing."),
    ("flywheel_kinetic_storage", "Flywheel Energy Storage", "energy", 3, "artifact", ["electricity", "carbon_ceramic_composites"], "distributed_autonomy", 0.16, 0.0, 0.28, 0.0, ["eroi_deficit"], "Vacuum-housed magnetic-bearing rotors delivering rapid frequency damping."),
    ("fault_limiters", "Superconducting Fault Limiters", "energy", 4, "artifact", ["hts_conductors", "hvdc_transmission"], "centralized_scale", 0.20, 0.0, 0.30, 0.0, ["eroi_deficit"], "Instantaneous quench-based protection preventing cascading grid blackouts."),
    ("cogeneration_chp", "District Cogeneration", "energy", 2, "artifact", ["steam_turbines", "draft_ventilation"], "bio_regenerative", 0.15, 0.0, 0.32, 0.0, ["climate_stress"], "Combined heat and power loops reclaiming waste thermal energy."),
    ("geothermal_egs", "Enhanced Geothermal Systems", "energy", 3, "artifact", ["steam_turbines", "deep_core_drilling"], "bio_regenerative", 0.24, 0.0, 0.55, 0.0, ["eroi_deficit", "climate_stress"], "Deep hot-dry-rock heat extraction providing firm carbon-free baseload."),
    ("tidal_ocean_currents", "Tidal and Ocean-Current Turbines", "energy", 2, "artifact", ["electricity", "alloy_tool_steels"], "bio_regenerative", 0.15, 0.0, 0.34, 0.0, ["climate_stress"], "Predictable marine kinetic harvesting along coastal straits."),
    ("photovoltaics_tandem", "Tandem Photovoltaics", "energy", 3, "artifact", ["electricity", "semiconductor_lithography"], "distributed_autonomy", 0.32, 0.0, 0.60, 0.0, ["eroi_deficit", "climate_stress"], "Multi-junction solid-state solar cells exceeding single-bandgap limits."),
    ("concentrated_solar_thermal", "Concentrated Solar Thermal", "energy", 3, "artifact", ["steam_turbines", "glassmaking_optics"], "balanced", 0.22, 0.0, 0.50, 0.0, ["eroi_deficit", "climate_stress"], "Heliostat mirror fields driving thermal storage and steam generators."),
    ("prin_quantum_nuclear", "Quantum and Nuclear Physics", "energy", 3, "principle", ["prin_thermodynamics", "prin_electromagnetism"], "balanced", 0.0, 0.0, 0.45, 0.0, ["eroi_deficit", "transit_dv_bottleneck"], "Mass-energy equivalence, neutron cross-sections, and solid-state band theory."),
    ("nuclear", "Fission Reactors", "energy", 3, "artifact", ["electricity", "prin_quantum_nuclear"], "balanced", 0.38, 0.55, 1.05, 0.0, ["eroi_deficit"], "Heavy-element fission plants for firm high-density planetary power."),
    ("molten_salt_breeders", "Molten-Salt Breeders", "energy", 4, "artifact", ["nuclear", "refractory_ceramics"], "balanced", 0.36, 0.48, 0.85, 0.0, ["eroi_deficit", "climate_stress"], "Atmospheric-pressure fluoride salt reactors closing the thorium/uranium cycle."),
    ("fast_neutron_recycling", "Fast-Neutron Actinide Recycling", "energy", 4, "artifact", ["nuclear", "superalloys_creep"], "balanced", 0.32, 0.62, 0.72, 0.0, ["eroi_deficit"], "Closed fuel reprocessing burning long-lived transuranic waste."),
    ("rtg_radioisotope_power", "Radioisotope Thermoelectric Generators", "energy", 3, "artifact", ["nuclear", "rocketry"], "distributed_autonomy", 0.12, 0.22, 0.25, 0.0, ["radiation_hazard", "deep_space_lag"], "Solid-state decay heat generators powering remote deep-space probes."),
    ("stirling_brayton_nep", "Stirling and Brayton Space Reactors", "energy", 4, "artifact", ["nuclear", "gas_turbines", "radiator_heat_pipes"], "distributed_autonomy", 0.22, 0.42, 0.45, 0.0, ["eroi_deficit", "deep_space_lag"], "Compact kilopower-to-megawatt fission reactors for lunar and planetary bases."),
    ("radiator_heat_pipes", "Heat-Pipe Radiators", "energy", 3, "artifact", ["prin_thermodynamics", "titanium_kroll_refining"], "balanced", 0.15, 0.0, 0.22, 0.0, ["radiation_hazard", "eroi_deficit"], "Two-phase passive heat rejection fins for vacuum thermal management."),
    ("liquid_droplet_radiators", "Liquid-Droplet Radiators", "energy", 4, "artifact", ["radiator_heat_pipes", "autonomous_rendezvous"], "centralized_scale", 0.22, 0.0, 0.32, 0.0, ["eroi_deficit"], "Low-mass free-fall droplet curtains radiating gigawatts of orbital waste heat."),
    ("curie_point_radiators", "Curie-Point Belt Radiators", "energy", 4, "artifact", ["radiator_heat_pipes", "hts_conductors"], "balanced", 0.20, 0.0, 0.28, 0.0, ["eroi_deficit"], "Rotating ferromagnetic belt radiators shedding intense reactor waste heat."),
    ("beamed_power_array", "L1 Microwave Power Beaming", "energy", 3, "artifact", ["electricity", "rocketry", "prin_electromagnetism"], "centralized_scale", 0.28, 0.70, 0.65, 1.0e16, ["eroi_deficit", "climate_stress"], "Orbital phased-array emitters beaming continuous power to ground receivers."),
    ("laser_power_beaming", "Laser Power Beaming", "energy", 4, "artifact", ["beamed_power_array", "adaptive_optics"], "centralized_scale", 0.32, 0.74, 0.55, 5.0e16, ["eroi_deficit", "transit_dv_bottleneck"], "High-intensity optical beaming powering remote rovers and laser sails."),
    ("orbital_solar_depots", "Orbital Solar Collectors", "energy", 4, "artifact", ["photovoltaics_tandem", "autonomous_rendezvous"], "centralized_scale", 0.35, 0.52, 0.75, 5.0e17, ["eroi_deficit", "climate_stress"], "Kilometer-scale zero-gravity solar farms bypassing atmospheric attenuation."),
    ("rectenna_ground_arrays", "Rectenna Receiving Arrays", "energy", 3, "artifact", ["beamed_power_array", "ac_transformers"], "balanced", 0.18, 0.0, 0.32, 0.0, ["eroi_deficit"], "High-efficiency rectifying antenna fields feeding orbital power into grids."),
    ("prin_magnetohydrodynamics", "Magnetohydrodynamics", "energy", 4, "principle", ["prin_quantum_nuclear", "rocketry"], "balanced", 0.0, 0.0, 0.50, 0.0, ["radiation_hazard", "deep_space_lag", "eroi_deficit"], "High-beta plasma confinement, magnetic nozzles, and artificial magnetospheres."),
    ("mhd_power_generators", "MHD Plasma Generators", "energy", 4, "artifact", ["prin_magnetohydrodynamics", "gas_turbines"], "centralized_scale", 0.30, 0.35, 0.60, 0.0, ["eroi_deficit"], "Direct electromagnetic extraction from ionized high-velocity gas streams."),
    ("fusion", "Fusion Reactors", "energy", 4, "artifact", ["nuclear", "prin_magnetohydrodynamics"], "balanced", 0.62, 0.48, 1.35, 1.0e18, ["eroi_deficit", "deep_space_lag"], "Net-positive controlled thermonuclear fusion anchoring planetary abundance."),
    ("tokamak_stellarator_coils", "Magnetic Confinement Coils", "energy", 4, "artifact", ["hts_conductors", "prin_magnetohydrodynamics"], "centralized_scale", 0.35, 0.25, 0.65, 0.0, ["eroi_deficit"], "Ultra-high-field superconducting magnets stabilizing toroidal plasmas."),
    ("inertial_confinement_laser", "Inertial-Confinement Fusion", "energy", 4, "artifact", ["fusion", "euv_nanolithography"], "centralized_scale", 0.38, 0.68, 0.58, 0.0, ["eroi_deficit"], "Pulsed high-energy laser implosion of cryogenic fuel capsules."),
    ("magnetized_target_fusion", "Magnetized-Target Fusion", "energy", 4, "artifact", ["fusion", "mhd_power_generators"], "distributed_autonomy", 0.40, 0.45, 0.55, 0.0, ["eroi_deficit"], "Compact pulsed compression reactors bridging fission and full tokamaks."),
    ("aneutronic_p_b11", "Proton-Boron Fusion", "energy", 5, "artifact", ["fusion", "tokamak_stellarator_coils"], "distributed_autonomy", 0.55, 0.30, 1.10, 1.0e19, ["eroi_deficit", "radiation_hazard"], "Clean aneutronic fusion yielding direct charged-particle electric power."),
    ("d_he3_plasma_cycles", "Deuterium-Helium-3 Plasma Cycles", "energy", 5, "artifact", ["fusion", "orbital_mass_driver"], "centralized_scale", 0.50, 0.42, 0.95, 5.0e19, ["eroi_deficit", "volatile_propellant_need"], "Low-neutron He-3 fuel cycles linking gas-giant mining to deep-space power."),
    ("zero_point_vacuum_tap", "Vacuum-Fluctuation Tapping", "energy", 6, "artifact", ["kugelblitz_reactors", "femtotech_assemblers"], "centralized_scale", 0.85, 0.95, 1.80, 1.0e28, ["eroi_deficit"], "Speculative metric-scale energy extraction pushing beyond standard solar budgets."),

    # ============================ BIO (33 nodes) ===========================
    ("agriculture", "Agriculture", "bio", 0, "artifact", [], "balanced", 0.0, 0.0, 0.22, 0.0, [], "Domesticated crops, livestock, and managed soil nutrients."),
    ("irrigation_canals", "Irrigation Canals", "bio", 0, "artifact", ["agriculture"], "balanced", 0.0, 0.0, 0.18, 0.0, ["climate_stress"], "Controlled water diversion sustaining dense riverine settlements."),
    ("crop_rotation_nitrogen", "Legume Nitrogen Fixation", "bio", 1, "artifact", ["agriculture"], "bio_regenerative", 0.0, 0.0, 0.18, 0.0, ["celss_scarcity"], "Multi-year rotations restoring soil fertility without mineral exhaustion."),
    ("haber_bosch_ammonia", "Haber-Bosch Ammonia Synthesis", "bio", 2, "artifact", ["combustion", "crop_rotation_nitrogen"], "balanced", 0.28, 0.38, 0.45, 0.0, ["celss_scarcity", "volatile_propellant_need"], "Catalytic atmospheric nitrogen fixation enabling industrial food yields."),
    ("sanitation_aqueducts", "Sanitation and Aqueducts", "bio", 1, "artifact", ["irrigation_canals"], "balanced", 0.0, 0.0, 0.18, 0.0, ["climate_stress"], "Pressurized clean water and sewer separation reducing urban mortality."),
    ("medicine", "Germ Theory and Medicine", "bio", 1, "artifact", ["agriculture"], "balanced", 0.0, 0.0, 0.20, 0.0, [], "Microbial etiology, antisepsis, and clinical public health."),
    ("aseptic_surgery", "Aseptic Surgery and Anesthesia", "bio", 2, "artifact", ["medicine"], "balanced", 0.0, 0.0, 0.14, 0.0, [], "Sterile operating protocols and systemic analgesia."),
    ("vaccines_immunology", "Vaccines and Immunology", "bio", 2, "artifact", ["medicine"], "bio_regenerative", 0.0, 0.0, 0.18, 0.0, [], "Induced herd immunity suppressing epidemic demographic collapses."),
    ("antibiotics_antivirals", "Antibiotics and Antivirals", "bio", 2, "artifact", ["medicine", "fermentation_zymology"], "balanced", 0.0, 0.25, 0.20, 0.0, [], "Targeted antimicrobial drugs transforming infectious disease survival."),
    ("cold_chain_preservation", "Cold-Chain Preservation", "bio", 2, "artifact", ["electricity", "medicine"], "balanced", 0.15, 0.0, 0.22, 0.0, ["celss_scarcity"], "Refrigerated logistics preventing food and biologic spoilage."),
    ("epidemiology_quarantine", "Epidemiology and Quarantine", "bio", 2, "artifact", ["medicine", "probability_statistics"], "balanced", 0.0, 0.18, 0.15, 0.0, ["climate_stress"], "Statistical outbreak tracing and adaptive containment protocols."),
    ("prin_molecular_biology", "Molecular Biochemistry", "bio", 2, "principle", ["medicine", "writing"], "bio_regenerative", 0.0, 0.0, 0.25, 0.0, ["celss_scarcity", "low_g_divergence"], "Enzymatic pathways, nucleic acid replication, and metabolic stoichiometry."),
    ("genetics", "Genetics and Hybridization", "bio", 2, "artifact", ["medicine", "prin_molecular_biology"], "balanced", 0.0, 0.0, 0.24, 0.0, ["celss_scarcity"], "Mendelian and molecular breeding for climate-hardy yields."),
    ("crispr_gene_drives", "Targeted Gene Editing", "bio", 3, "artifact", ["genetics", "biotech"], "bio_regenerative", 0.25, 0.72, 0.28, 0.0, ["celss_scarcity", "low_g_divergence"], "Programmable nucleases enabling precision germline and crop modification."),
    ("fermentation_zymology", "Fermentation and Zymology", "bio", 1, "artifact", ["agriculture"], "bio_regenerative", 0.0, 0.0, 0.16, 0.0, ["celss_scarcity"], "Controlled microbial cultures for food preservation and biochemical feedstocks."),
    ("soil_biome_restoration", "Soil-Biome Restoration", "bio", 3, "artifact", ["crop_rotation_nitrogen", "prin_molecular_biology"], "bio_regenerative", 0.12, 0.0, 0.22, 0.0, ["climate_stress", "celss_scarcity"], "Mycorrhizal and microbial consortia rebuilding depleted planetary topsoils."),
    ("prin_closed_ecology", "Stoichiometric Closed-Loop Ecology", "bio", 3, "principle", ["genetics", "prin_molecular_biology", "prin_thermodynamics"], "bio_regenerative", 0.0, 0.0, 0.30, 0.0, ["celss_scarcity", "climate_stress"], "Mass-conserving biogeochemical cycling for sealed habitats and biospheres."),
    ("water_reclamation_membranes", "Membrane Water Reclamation", "bio", 3, "artifact", ["sanitation_aqueducts", "prin_closed_ecology"], "bio_regenerative", 0.15, 0.0, 0.24, 0.0, ["celss_scarcity"], "Forward/reverse osmosis loops recycling 99% of habitat greywater."),
    ("atmospheric_scrubbers", "Sabatier and Bosch Scrubbers", "bio", 3, "artifact", ["haber_bosch_ammonia", "prin_closed_ecology"], "balanced", 0.18, 0.0, 0.28, 0.0, ["celss_scarcity", "volatile_propellant_need"], "Catalytic CO2 reduction recovering breathable O2 and rocket methane."),
    ("biotech", "Engineered Extremophiles", "bio", 3, "artifact", ["genetics", "prin_molecular_biology"], "bio_regenerative", 0.0, 0.62, 0.36, 0.0, ["celss_scarcity", "low_g_divergence"], "Tailored microbes for regolith detoxification, mining, and synthesis."),
    ("vertical_aeroponics", "Vertical and Aeroponic Farming", "bio", 3, "artifact", ["water_reclamation_membranes", "photovoltaics_tandem"], "bio_regenerative", 0.22, 0.0, 0.30, 0.0, ["celss_scarcity", "climate_stress"], "High-density LED-lit mist agriculture slashing land and water footprints."),
    ("mycelial_biocomposites", "Mycelial Biocomposites", "bio", 3, "artifact", ["fermentation_zymology", "biotech"], "bio_regenerative", 0.14, 0.0, 0.18, 0.0, ["celss_scarcity"], "Grown structural foams and insulation reducing extractive mining demand."),
    ("closed_loop_celss", "Bioregenerative CELSS", "bio", 3, "artifact", ["prin_closed_ecology", "biotech"], "bio_regenerative", 0.0, 0.0, 0.38, 0.0, ["celss_scarcity"], "98%+ mass-closure algal/hydroponic and catalytic O2-H2O habitat life support."),
    ("algae_photobioreactors", "Algae Photobioreactors", "bio", 3, "artifact", ["closed_loop_celss", "glassmaking_optics"], "bio_regenerative", 0.16, 0.0, 0.26, 0.0, ["celss_scarcity", "climate_stress"], "Dense photosynthetic bioreactors scrubbing CO2 while generating biomass."),
    ("rad_countermeasure_pharma", "Radioprotective Pharmacology", "bio", 4, "artifact", ["biotech", "antibiotics_antivirals"], "distributed_autonomy", 0.12, 0.0, 0.18, 0.0, ["radiation_hazard", "low_g_divergence"], "DNA-repair and radical-scavenging therapies raising cosmic-ray tolerance."),
    ("synthetic_amino_nutrition", "Chemotrophic Nutrition Synthesis", "bio", 4, "artifact", ["haber_bosch_ammonia", "biotech"], "bio_regenerative", 0.20, 0.0, 0.28, 0.0, ["celss_scarcity"], "Cell-free enzymatic synthesis producing complete nutrition from CO2 and H2."),
    ("artificial_wombs_ectogenesis", "Ectogenesis Chambers", "bio", 4, "artifact", ["closed_loop_celss", "medicine", "control_theory_pid"], "distributed_autonomy", 0.25, 0.45, 0.20, 0.0, ["low_g_divergence"], "Artificial gestation systems buffering off-world colony demographics."),
    ("low_g_bioadaptation", "Microgravity Bio-Adaptation", "bio", 4, "artifact", ["biotech", "prin_closed_ecology"], "distributed_autonomy", 0.0, 0.0, 0.25, 0.0, ["low_g_divergence", "celss_scarcity"], "Osteo-vascular therapies stabilizing multi-generational Spacer physiology."),
    ("cryo_torpor_protocols", "Metabolic Torpor and Cryopreservation", "bio", 4, "artifact", ["cold_chain_preservation", "low_g_bioadaptation"], "distributed_autonomy", 0.18, 0.0, 0.22, 0.0, ["transit_dv_bottleneck", "celss_scarcity"], "Reversible hypometabolic stasis slashing deep-space crew consumables."),
    ("terraforming_inoculants", "Regolith Terraforming Inoculants", "bio", 4, "artifact", ["biotech", "soil_biome_restoration"], "bio_regenerative", 0.20, 0.35, 0.35, 0.0, ["climate_stress"], "Pioneer extremophile mats seeding nitrogen and oxygen on barren worlds."),
    ("eco_eng", "Ecological Engineering", "bio", 4, "artifact", ["biotech", "prin_closed_ecology"], "bio_regenerative", 0.0, 0.0, 0.48, 0.0, ["climate_stress", "celss_scarcity"], "Macro-scale biosphere design and climate-hardy planetary biomes."),
    ("biosphere_homeostasis_ai", "Biosphere Telemetry Systems", "bio", 5, "artifact", ["eco_eng", "machine_learning_transformers"], "centralized_scale", 0.28, 0.32, 0.42, 0.0, ["climate_stress"], "Automated planetary sensor-actuator loops balancing atmospheric cycles."),
    ("de_extinction_trophic", "Trophic Rewilding and Paleogenomics", "bio", 5, "artifact", ["eco_eng", "crispr_gene_drives"], "bio_regenerative", 0.16, 0.30, 0.30, 0.0, ["climate_stress"], "Reconstructed keystone species stabilizing synthetic ecosystems."),

    # ============================ COMP (32 nodes) ==========================
    ("writing", "Writing", "comp", 0, "artifact", [], "balanced", 0.0, 0.0, 0.12, 0.0, [], "Codified records, law, and durable intergenerational knowledge."),
    ("archival_indexing", "Ledger Indexing", "comp", 1, "artifact", ["writing"], "balanced", 0.0, 0.0, 0.12, 0.0, [], "Structured cataloging, double-entry accounting, and legal precedent lookup."),
    ("mathematics", "Mathematics", "comp", 1, "artifact", ["writing"], "balanced", 0.0, 0.0, 0.18, 0.0, [], "Formal geometry, algebra, and systematic quantitative reasoning."),
    ("calculus_differential", "Differential Calculus", "comp", 2, "artifact", ["mathematics"], "balanced", 0.0, 0.0, 0.20, 0.0, [], "Continuous rate equations unlocking mechanics, electromagnetism, and optics."),
    ("probability_statistics", "Probability and Statistics", "comp", 2, "artifact", ["mathematics"], "balanced", 0.0, 0.0, 0.18, 0.0, [], "Inference under uncertainty, actuarial pricing, and experimental design."),
    ("printing", "Movable-Type Printing", "comp", 2, "artifact", ["mathematics"], "balanced", 0.0, 0.0, 0.20, 0.0, [], "Mass dissemination of technical manuals, civic statutes, and literature."),
    ("telegraphy_signaling", "Electrical Telegraphy", "comp", 2, "artifact", ["electricity", "printing"], "centralized_scale", 0.20, 0.15, 0.22, 0.0, [], "Near-instantaneous long-distance coded signaling across continents."),
    ("radio_transceivers", "Radio Transceivers", "comp", 2, "artifact", ["prin_electromagnetism", "telegraphy_signaling"], "distributed_autonomy", 0.24, 0.25, 0.26, 0.0, ["deep_space_lag"], "Wireless broadcast and orbital telemetry communication."),
    ("radar_lidar_sensing", "Radar and Lidar Sensing", "comp", 3, "artifact", ["radio_transceivers", "adaptive_optics"], "balanced", 0.22, 0.48, 0.28, 0.0, ["radiation_hazard"], "Active electromagnetic and optical ranging for debris and terrain mapping."),
    ("vacuum_tube_logic", "Vacuum-Tube Computation", "comp", 2, "artifact", ["electricity", "glassmaking_optics"], "centralized_scale", 0.22, 0.20, 0.25, 0.0, [], "First-generation electronic digital switches for ballistics and cryptography."),
    ("prin_cybernetics", "Cybernetics and Information Theory", "comp", 3, "principle", ["printing", "mathematics", "prin_electromagnetism"], "distributed_autonomy", 0.0, 0.0, 0.28, 0.0, ["deep_space_lag", "volatile_propellant_need"], "Shannon entropy, feedback stabilization, and autonomous control loops."),
    ("control_theory_pid", "Feedback Control Systems", "comp", 3, "artifact", ["prin_cybernetics", "calculus_differential"], "balanced", 0.18, 0.0, 0.26, 0.0, ["deep_space_lag"], "Closed-loop proportional-integral-derivative governors stabilizing industry."),
    ("semiconductor_lithography", "Semiconductor Lithography", "comp", 3, "artifact", ["vacuum_tube_logic", "prin_quantum_nuclear"], "centralized_scale", 0.36, 0.30, 0.42, 0.0, ["deep_space_lag"], "Photolithographic etching of dense silicon integrated circuits."),
    ("euv_nanolithography", "EUV Lithography", "comp", 4, "artifact", ["semiconductor_lithography", "adaptive_optics"], "centralized_scale", 0.42, 0.35, 0.48, 0.0, [], "Extreme-ultraviolet optics fabricating sub-nanometer transistor arrays."),
    ("computers", "Computing", "comp", 3, "artifact", ["printing", "prin_cybernetics"], "balanced", 0.42, 0.0, 0.55, 0.0, ["deep_space_lag"], "General-purpose programmable digital machines and industrial automation."),
    ("packet_switched_networks", "Packet-Switched Networks", "comp", 3, "artifact", ["computers", "radio_transceivers"], "distributed_autonomy", 0.30, 0.25, 0.36, 0.0, ["deep_space_lag"], "Decentralized store-and-forward routing resilient to node outages."),
    ("public_key_cryptography", "Public-Key Cryptography", "comp", 3, "artifact", ["computers", "probability_statistics"], "distributed_autonomy", 0.22, 0.42, 0.24, 0.0, ["deep_space_lag"], "Asymmetric encryption securing sovereign communications and commerce."),
    ("error_correcting_memory", "ECC Memory and Fault Tolerance", "comp", 3, "artifact", ["computers", "prin_cybernetics"], "distributed_autonomy", 0.18, 0.0, 0.24, 0.0, ["radiation_hazard"], "Redundant Hamming/Reed-Solomon parity codes resisting cosmic bit flips."),
    ("optical_interconnects", "Optical Interconnects", "comp", 4, "artifact", ["semiconductor_lithography", "glassmaking_optics"], "centralized_scale", 0.28, 0.0, 0.34, 0.0, [], "Photonic fiber and waveguide backplanes slashing compute interconnect heat."),
    ("rad_hard_avionics", "Radiation-Hardened Avionics", "comp", 4, "artifact", ["error_correcting_memory", "rad_attenuating_liners"], "distributed_autonomy", 0.20, 0.32, 0.28, 0.0, ["radiation_hazard", "deep_space_lag"], "Hardened silicon-on-insulator flight computers surviving Jovian belts."),
    ("dtn_routing", "Delay-Tolerant Networking", "comp", 4, "artifact", ["packet_switched_networks", "prin_cryo_astrodynamics"], "distributed_autonomy", 0.22, 0.0, 0.28, 0.0, ["deep_space_lag"], "Bundle-protocol networking operating reliably across hours of light-lag."),
    ("deep_space_optical_relays", "Optical Relay Meshes", "comp", 4, "artifact", ["dtn_routing", "laser_power_beaming"], "distributed_autonomy", 0.28, 0.30, 0.36, 0.0, ["deep_space_lag"], "Multi-hop laser communication constellations spanning the outer system."),
    ("formal_verification_kernels", "Proof-Carrying Kernels", "comp", 4, "artifact", ["computers", "archival_indexing"], "distributed_autonomy", 0.24, 0.0, 0.30, 0.0, ["deep_space_lag"], "Mathematically verified operating kernels eliminating common-mode exploits."),
    ("distributed_consensus_lag", "Partition-Resilient Consensus", "comp", 4, "artifact", ["dtn_routing", "public_key_cryptography"], "distributed_autonomy", 0.26, 0.28, 0.28, 0.0, ["deep_space_lag"], "Byzantine-tolerant civic ledgers surviving planetary network partitions."),
    ("supply_chain_attestation", "Hardware Attestation", "comp", 4, "artifact", ["public_key_cryptography", "formal_verification_kernels"], "distributed_autonomy", 0.20, 0.25, 0.24, 0.0, [], "Cryptographic silicon provenance auditing critical orbital infrastructure."),
    ("machine_learning_transformers", "Sequence Neural Networks", "comp", 4, "artifact", ["computers", "euv_nanolithography"], "centralized_scale", 0.45, 0.62, 0.50, 0.0, ["deep_space_lag"], "Large-scale statistical pattern engines automating science and surveillance."),
    ("neuromorphic_compute", "Neuromorphic Processors", "comp", 4, "artifact", ["machine_learning_transformers", "optical_interconnects"], "distributed_autonomy", 0.36, 0.35, 0.44, 0.0, ["eroi_deficit"], "Event-driven analog spiking chips operating at ultra-low power budgets."),
    ("cryo_quantum_processors", "Cryogenic Quantum Processors", "comp", 5, "artifact", ["hts_conductors", "prin_quantum_nuclear", "error_correcting_memory"], "centralized_scale", 0.42, 0.72, 0.55, 0.0, [], "Fault-tolerant qubit arrays cracking materials simulation and cryptanalysis."),
    ("ai", "Artificial General Intelligence", "comp", 4, "artifact", ["computers", "prin_cybernetics"], "centralized_scale", 0.55, 0.72, 0.75, 0.0, ["deep_space_lag", "volatile_propellant_need"], "Autonomous general reasoning systems transforming research and governance."),
    ("swarm_embodied_agents", "Swarm Autonomy", "comp", 5, "artifact", ["ai", "dtn_routing"], "distributed_autonomy", 0.48, 0.78, 0.65, 0.0, ["deep_space_lag", "volatile_propellant_need"], "Decentralized robot swarms maintaining mines and orbital rings autonomously."),
    ("whole_brain_emulation", "Whole-Brain Emulation", "comp", 5, "artifact", ["ai", "neuromorphic_compute", "low_g_bioadaptation"], "centralized_scale", 0.62, 0.80, 0.72, 0.0, [], "Digital connectome substrates enabling post-biological cognitive scaling."),
    ("matrioshka_subroutines", "Orbital Compute Fabrics", "comp", 6, "artifact", ["matrioshka_shell", "whole_brain_emulation"], "centralized_scale", 0.80, 0.88, 1.40, 1.0e26, ["eroi_deficit"], "Stellar-powered nested computing layers executing civilization-scale simulations."),

    # ============================ MATS (26 nodes) ==========================
    ("metallurgy", "Pyrometallurgy", "mats", 0, "artifact", [], "balanced", 0.0, 0.0, 0.16, 0.0, [], "Smelting native copper, lead, and iron ores."),
    ("cupellation_refining", "Ore Assaying and Refining", "mats", 1, "artifact", ["metallurgy"], "balanced", 0.0, 0.0, 0.16, 0.0, [], "High-temperature purification producing standardized coinage and tooling metals."),
    ("bronze", "Bronze Alloys", "mats", 1, "artifact", ["metallurgy"], "balanced", 0.0, 0.0, 0.18, 0.0, [], "Tin-copper alloying for hardened tools and structural fittings."),
    ("casting_molds", "Sand and Lost-Wax Casting", "mats", 1, "artifact", ["bronze", "hearth_masonry"], "balanced", 0.0, 0.0, 0.16, 0.0, [], "Repeatable complex metal geometry for machinery and turbines."),
    ("glassmaking_optics", "Borosilicate Glassmaking", "mats", 1, "artifact", ["hearth_masonry", "metallurgy"], "balanced", 0.0, 0.0, 0.18, 0.0, [], "Low-expansion optical glass enabling telescopes, labware, and vacuum tubes."),
    ("steel", "Bessemer Steel", "mats", 2, "artifact", ["bronze", "prin_thermodynamics"], "balanced", 0.30, 0.0, 0.38, 0.0, ["gravity_well_cost"], "High-tensile iron-carbon alloys underpinning heavy industry."),
    ("aluminum_hall_heroult", "Electrolytic Aluminum Smelting", "mats", 2, "artifact", ["electricity", "steel"], "balanced", 0.25, 0.0, 0.34, 0.0, ["gravity_well_cost"], "Lightweight corrosion-resistant alloys critical for aviation and spacecraft."),
    ("titanium_kroll_refining", "Titanium Refining", "mats", 3, "artifact", ["aluminum_hall_heroult", "gas_turbines"], "balanced", 0.24, 0.0, 0.32, 0.0, ["gravity_well_cost"], "High-strength heat-tolerant aerospace alloys."),
    ("alloy_tool_steels", "Tool and Stainless Steels", "mats", 2, "artifact", ["steel", "cupellation_refining"], "balanced", 0.18, 0.0, 0.24, 0.0, [], "Precision hardened alloys supporting turbines, grids, and marine gear."),
    ("refractory_ceramics", "Refractory Ceramics", "mats", 3, "artifact", ["steel", "glassmaking_optics"], "balanced", 0.20, 0.0, 0.28, 0.0, ["eroi_deficit"], "Thermal-shock-resistant linings for reactors, kilns, and heat shields."),
    ("superalloys_creep", "Single-Crystal Superalloys", "mats", 3, "artifact", ["titanium_kroll_refining", "casting_molds"], "balanced", 0.26, 0.0, 0.34, 0.0, ["transit_dv_bottleneck"], "Creep-resistant turbine blades operating near alloy melting points."),
    ("carbon_ceramic_composites", "Carbon and Ceramic Composites", "mats", 3, "artifact", ["refractory_ceramics", "aluminum_hall_heroult"], "balanced", 0.28, 0.0, 0.36, 0.0, ["gravity_well_cost"], "Ultra-light stiff laminates for reusable airframes and pressure hulls."),
    ("aerogels_insulation", "Silica and Carbon Aerogels", "mats", 3, "artifact", ["refractory_ceramics", "prin_thermodynamics"], "balanced", 0.18, 0.0, 0.22, 0.0, ["climate_stress", "volatile_propellant_need"], "Ultra-low-density thermal barriers for cryogenics and polar habitats."),
    ("cryo_tankage", "Zero-Boil-Off Cryogenic Tanks", "mats", 3, "artifact", ["aerogels_insulation", "titanium_kroll_refining"], "balanced", 0.24, 0.0, 0.30, 0.0, ["volatile_propellant_need", "transit_dv_bottleneck"], "Actively cooled LH2/LOX tanks preserving propellant over multi-year flights."),
    ("hts_conductors", "Superconducting Tapes", "mats", 4, "artifact", ["refractory_ceramics", "prin_quantum_nuclear"], "balanced", 0.35, 0.0, 0.45, 0.0, ["eroi_deficit"], "High-temperature zero-resistance cables for grids, fusion, and launchers."),
    ("graphene_nanotubes", "Carbon Nanotube Fibers", "mats", 4, "artifact", ["carbon_ceramic_composites", "nanotech"], "centralized_scale", 0.40, 0.25, 0.48, 0.0, ["gravity_well_cost"], "Macroscopic tensile-record filaments required for space elevator tethers."),
    ("nanotech", "Molecular Nanotechnology", "mats", 3, "artifact", ["steel", "prin_quantum_nuclear"], "balanced", 0.48, 0.68, 0.56, 0.0, ["radiation_hazard", "gravity_well_cost"], "Atomically precise fabrication, metamaterials, and catalysts."),
    ("self_healing_polymers", "Self-Healing Polymers", "mats", 4, "artifact", ["nanotech", "carbon_ceramic_composites"], "bio_regenerative", 0.22, 0.0, 0.26, 0.0, ["radiation_hazard"], "Micro-capsule pressure seals closing micrometeoroid punctures automatically."),
    ("rad_attenuating_liners", "Hydrogenated Boron Shields", "mats", 3, "artifact", ["carbon_ceramic_composites", "prin_quantum_nuclear"], "balanced", 0.18, 0.0, 0.26, 0.0, ["radiation_hazard"], "Low-Z composite shielding suppressing secondary cosmic-ray spallation."),
    ("regolith_sintering", "Regolith Sintering", "mats", 3, "artifact", ["refractory_ceramics", "robotic_isru"], "distributed_autonomy", 0.24, 0.0, 0.30, 0.0, ["gravity_well_cost"], "Microwave/solar melting of lunar dust into landing pads and radiation berms."),
    ("lunar_oxygen_electrolysis", "Molten-Regolith Electrolysis", "mats", 4, "artifact", ["regolith_sintering", "stirling_brayton_nep"], "distributed_autonomy", 0.30, 0.0, 0.36, 0.0, ["volatile_propellant_need", "gravity_well_cost"], "Extracting liquid oxygen and structural metals directly from silicate rock."),
    ("microgravity_crystal_fab", "Microgravity Crystal Fabrication", "mats", 4, "artifact", ["semiconductor_lithography", "autonomous_rendezvous"], "distributed_autonomy", 0.26, 0.0, 0.34, 0.0, ["gravity_well_cost"], "Defect-free optical fibers and turbine alloys grown without convection."),
    ("closed_loop_remanufacturing", "Atomic Remanufacturing", "mats", 5, "artifact", ["nanotech", "closed_economy_fab_loops"], "bio_regenerative", 0.42, 0.45, 0.48, 0.0, ["celss_scarcity"], "Zero-loss molecular disassembly returning obsolete structures to feedstock."),
    ("mag_shield", "Mini-Magnetosphere Shields", "mats", 4, "artifact", ["prin_magnetohydrodynamics", "nanotech"], "balanced", 0.0, 0.0, 0.38, 0.0, ["radiation_hazard"], "Active dipole radiation shielding protecting deep-space habitats."),
    ("smart_matter", "Programmable Matter", "mats", 4, "artifact", ["nanotech"], "distributed_autonomy", 0.68, 0.78, 0.68, 0.0, [], "Self-reconfiguring utility lattices merging structure and actuation."),
    ("femtotech_assemblers", "Femtoscale Assemblers", "mats", 6, "artifact", ["smart_matter", "kugelblitz_reactors"], "distributed_autonomy", 0.85, 0.96, 1.35, 1.0e24, ["gravity_well_cost"], "Nuclear-density degenerate matter fabrication for stellar megastructures."),

    # ============================ SPACE (71 nodes) =========================
    ("astronomy", "Astronomy", "space", 0, "artifact", [], "balanced", 0.0, 0.0, 0.14, 0.0, [], "Celestial calendars, seasons, and naked-eye orbital tracking."),
    ("ephemeris_mechanics", "Perturbation Ephemerides", "space", 1, "artifact", ["astronomy", "mathematics"], "balanced", 0.0, 0.0, 0.16, 0.0, [], "Predictive planetary motion tables enabling multi-body mission timing."),
    ("navigation", "Navigation", "space", 1, "artifact", ["astronomy"], "balanced", 0.0, 0.0, 0.16, 0.0, [], "Latitude/longitude charts and trans-oceanic maritime logistics."),
    ("chronometers_sextants", "Marine Chronometers", "space", 1, "artifact", ["navigation", "alloy_tool_steels"], "balanced", 0.0, 0.0, 0.14, 0.0, [], "Precision timekeeping solving longitude at sea."),
    ("inertial_star_trackers", "Inertial Star Trackers", "space", 3, "artifact", ["chronometers_sextants", "telescopes"], "balanced", 0.16, 0.0, 0.22, 0.0, ["deep_space_lag"], "Drift-free optical celestial attitude guidance for spacecraft."),
    ("telescopes", "Optical and Radio Telescopes", "space", 2, "artifact", ["navigation"], "balanced", 0.0, 0.0, 0.22, 0.0, [], "Deep-sky spectroscopy and planetary atmosphere characterization."),
    ("adaptive_optics", "Adaptive Optics", "space", 3, "artifact", ["telescopes", "control_theory_pid"], "balanced", 0.18, 0.0, 0.26, 0.0, [], "Deformable mirrors cancelling atmospheric turbulence in real time."),
    ("interferometry_arrays", "Orbital Interferometry", "space", 4, "artifact", ["adaptive_optics", "autonomous_rendezvous"], "distributed_autonomy", 0.22, 0.0, 0.30, 0.0, [], "Formation-flying baseline telescopes imaging exoplanets and belt ore."),
    ("prin_cryo_astrodynamics", "Cryogenic and Three-Body Astrodynamics", "space", 3, "principle", ["telescopes", "prin_thermodynamics", "mathematics"], "balanced", 0.0, 0.0, 0.32, 0.0, ["transit_dv_bottleneck", "volatile_propellant_need"], "Zero-boil-off cryogenics, Tsiolkovsky staging, and Lagrange manifolds."),
    ("aerocapture_tps", "Aerocapture Thermal Shields", "space", 3, "artifact", ["refractory_ceramics", "prin_cryo_astrodynamics"], "balanced", 0.22, 0.0, 0.28, 0.0, ["transit_dv_bottleneck"], "Ablative/ceramic entry shells saving propellant on planetary arrival."),
    ("rocketry", "Rocketry", "space", 3, "artifact", ["telescopes", "prin_cryo_astrodynamics", "steel"], "balanced", 0.32, 0.45, 0.55, 0.0, ["transit_dv_bottleneck"], "Staged orbital boosters placing satellites and crews beyond the atmosphere."),
    ("staged_combustion_cycles", "Staged-Combustion Engines", "space", 3, "artifact", ["rocketry", "superalloys_creep"], "balanced", 0.26, 0.30, 0.38, 0.0, ["transit_dv_bottleneck"], "Closed-cycle high-pressure turbopumps maximizing specific impulse."),
    ("reusable_stages", "Reusable Boosters", "space", 3, "artifact", ["staged_combustion_cycles", "control_theory_pid"], "centralized_scale", 0.42, 0.28, 0.48, 0.0, ["gravity_well_cost"], "Propulsively landed launch stacks collapsing $/kg to low orbit."),
    ("storable_bipropellants", "Storable Bipropellants", "space", 3, "artifact", ["rocketry", "haber_bosch_ammonia"], "balanced", 0.16, 0.38, 0.28, 0.0, ["volatile_propellant_need"], "Hypergolic propellants for deep-space stationkeeping and landers."),
    ("autonomous_rendezvous", "Autonomous Docking Tugs", "space", 3, "artifact", ["reusable_stages", "inertial_star_trackers"], "distributed_autonomy", 0.26, 0.22, 0.38, 0.0, ["deep_space_lag"], "Self-guiding orbital transfer vehicles assembling stations and depots."),
    ("orbital_propellant_depots", "Orbital Propellant Depots", "space", 3, "artifact", ["autonomous_rendezvous", "cryo_tankage"], "balanced", 0.34, 0.20, 0.45, 0.0, ["volatile_propellant_need", "gravity_well_cost"], "Refueling nodes decoupling heavy launch vehicles from deep-space delta-v."),
    ("robotic_isru", "Robotic ISRU Plants", "space", 3, "artifact", ["rocketry", "computers", "steel"], "distributed_autonomy", 0.40, 0.0, 0.52, 0.0, ["volatile_propellant_need", "gravity_well_cost"], "Autonomous volatile ice mining and propellant liquefaction on moons/belts."),
    ("electrodynamic_tethers", "Electrodynamic Tethers", "space", 3, "artifact", ["rocketry", "prin_electromagnetism"], "distributed_autonomy", 0.20, 0.0, 0.30, 0.0, ["gravity_well_cost"], "Propellantless Lorentz-force reboost cables cutting stationkeeping mass."),
    ("momentum_exchange_tethers", "Momentum-Exchange Tethers", "space", 4, "artifact", ["electrodynamic_tethers", "carbon_ceramic_composites"], "centralized_scale", 0.38, 0.35, 0.46, 0.0, ["gravity_well_cost"], "Spinning orbital slings boosting payloads into higher orbits without fuel."),
    ("hall_mpd_thrusters", "Hall and MPD Thrusters", "space", 3, "artifact", ["rocketry", "prin_electromagnetism"], "distributed_autonomy", 0.24, 0.18, 0.36, 0.0, ["transit_dv_bottleneck", "volatile_propellant_need"], "High-Isp electric ion/plasma drives ideal for slow bulk cargo."),
    ("vasimr_variable_plasma", "Variable-Impulse Plasma Thrusters", "space", 4, "artifact", ["hall_mpd_thrusters", "prin_magnetohydrodynamics"], "balanced", 0.28, 0.25, 0.42, 0.0, ["transit_dv_bottleneck"], "Tunable thrust-vs-Isp RF plasma thrusters optimizing interplanetary arcs."),
    ("nuclear_electric_propulsion", "Nuclear-Electric Propulsion", "space", 4, "artifact", ["stirling_brayton_nep", "hall_mpd_thrusters"], "distributed_autonomy", 0.36, 0.42, 0.50, 0.0, ["transit_dv_bottleneck"], "Megawatt fission-powered ion tugs opening the asteroid belt and beyond."),
    ("nuclear_thermal_drive", "Nuclear-Thermal Rocketry", "space", 4, "artifact", ["nuclear", "rocketry", "prin_cryo_astrodynamics"], "balanced", 0.44, 0.58, 0.62, 0.0, ["transit_dv_bottleneck"], "Solid-core hydrogen fission propulsion halving inner-system transit time."),
    ("nuclear_salt_water_rocket", "Nuclear Salt-Water Rockets", "space", 5, "artifact", ["nuclear_thermal_drive", "fast_neutron_recycling"], "centralized_scale", 0.58, 0.88, 0.78, 0.0, ["transit_dv_bottleneck", "radiation_hazard"], "Continuous-detonation fission-plume torch with extreme thrust and Isp."),
    ("orion_nuclear_pulse", "Nuclear Pulse Propulsion", "space", 4, "artifact", ["nuclear_thermal_drive", "rad_attenuating_liners"], "centralized_scale", 0.52, 0.92, 0.75, 0.0, ["transit_dv_bottleneck", "gravity_well_cost"], "Massive pusher-plate craft riding shaped nuclear pulse charges."),
    ("solar_laser_sails", "Solar and Laser Sails", "space", 4, "artifact", ["laser_power_beaming", "graphene_nanotubes"], "distributed_autonomy", 0.28, 0.45, 0.44, 0.0, ["volatile_propellant_need"], "Reactionless ultra-thin photon sails reaching relativistic cruise speeds."),
    ("magnetic_sails_magsail", "Magnetic Plasma Sails", "space", 4, "artifact", ["mag_shield", "solar_laser_sails"], "distributed_autonomy", 0.26, 0.20, 0.40, 0.0, ["radiation_hazard", "transit_dv_bottleneck"], "Superconducting loops braking against stellar winds and interstellar medium."),
    ("spin_gravity_tori", "Spin-Gravity Habitats", "space", 4, "artifact", ["modular_prefab_hab", "autonomous_rendezvous"], "bio_regenerative", 0.35, 0.0, 0.48, 0.0, ["low_g_divergence", "celss_scarcity"], "Rotating torus habitats eliminating chronic microgravity bone/vascular loss."),
    ("oneill_cylinders", "O'Neill Cylinder Habitats", "space", 5, "artifact", ["spin_gravity_tori", "orbital_mass_driver", "closed_loop_celss"], "bio_regenerative", 0.55, 0.25, 0.85, 1.0e18, ["low_g_divergence", "celss_scarcity"], "Multi-kilometer counter-rotating ecosystems housing millions in orbit."),
    ("asteroid_terraria", "Hollowed-Asteroid Habitats", "space", 5, "artifact", ["asteroid_smelters", "oneill_cylinders"], "distributed_autonomy", 0.48, 0.32, 0.78, 5.0e17, ["radiation_hazard", "celss_scarcity"], "Spun-up slag-reinforced planetoids offering massive cosmic-ray shielding."),
    ("kessler_sweepers", "Debris-Removal Sweepers", "space", 4, "artifact", ["autonomous_rendezvous", "radar_lidar_sensing"], "bio_regenerative", 0.20, 0.35, 0.26, 0.0, ["radiation_hazard"], "Electrodynamic and laser-ablation tugs preventing orbital cascade lockouts."),
    ("lagrange_relay_stations", "Lagrange Relay Stations", "space", 3, "artifact", ["autonomous_rendezvous", "radio_transceivers"], "balanced", 0.22, 0.15, 0.34, 0.0, ["deep_space_lag"], "Persistent L1/L4/L5 hubs coordinating orbital logistics and comms."),
    ("asteroid_smelters", "Microgravity Ore Smelters", "space", 4, "artifact", ["robotic_isru", "orbital_solar_depots"], "distributed_autonomy", 0.42, 0.18, 0.62, 0.0, ["gravity_well_cost"], "Solar-furnace refining of M/C-type asteroids into orbital plate and fuel."),
    ("mond_carbonyl_refining", "Carbonyl Vapor Metallurgy", "space", 4, "artifact", ["asteroid_smelters", "refractory_ceramics"], "distributed_autonomy", 0.34, 0.25, 0.48, 0.0, ["gravity_well_cost"], "Closed-loop CO vapor extraction purifying nickel-iron ore at near-zero loss."),
    ("orbital_mass_driver", "Electromagnetic Mass Drivers", "space", 4, "artifact", ["robotic_isru", "prin_electromagnetism", "nanotech"], "distributed_autonomy", 0.55, 0.85, 0.72, 1.0e17, ["gravity_well_cost", "volatile_propellant_need"], "Reactionless linear induction catapults launching bulk ore off moons and belts."),
    ("space_elev", "Space Elevator", "space", 4, "artifact", ["rocketry", "nanotech", "prin_cryo_astrodynamics"], "centralized_scale", 0.58, 0.0, 0.82, 5.0e16, ["gravity_well_cost"], "Equatorial nanotube tether anchoring surface logistics to geosynchronous orbit."),
    ("rotovator_skyhooks", "Orbital Skyhooks", "space", 4, "artifact", ["momentum_exchange_tethers", "reusable_stages"], "distributed_autonomy", 0.38, 0.30, 0.52, 0.0, ["gravity_well_cost"], "Sub-orbital rendezvous tethers halving surface launch delta-v without towers."),
    ("launch_loops_lofstrom", "Active-Support Launch Loops", "space", 5, "artifact", ["hts_conductors", "space_elev"], "centralized_scale", 0.62, 0.42, 0.90, 2.0e17, ["gravity_well_cost"], "Magnetically levitated kinetic-rotor ribbons launching millions of tons yearly."),
    ("orbital_rings", "Active-Support Orbital Rings", "space", 5, "artifact", ["launch_loops_lofstrom", "graphene_nanotubes"], "centralized_scale", 0.72, 0.48, 1.25, 1.0e20, ["gravity_well_cost", "eroi_deficit"], "Planet-encircling dynamic rings turning gravity wells into trivial ramps."),
    ("fusion_electric_drives", "Fusion-Electric Drives", "space", 5, "artifact", ["fusion", "vasimr_variable_plasma"], "balanced", 0.55, 0.52, 0.80, 0.0, ["transit_dv_bottleneck"], "High-efficiency fusion-powered plasma propulsion for outer-system freight."),
    ("fusion_torch_drive", "Fusion Torch Drives", "space", 5, "artifact", ["fusion", "prin_magnetohydrodynamics", "nuclear_thermal_drive"], "centralized_scale", 0.72, 0.82, 1.15, 1.0e20, ["deep_space_lag", "transit_dv_bottleneck"], "Brachistochrone continuous-acceleration nozzles shrinking interplanetary transit to weeks."),
    ("antimatter_catalyzed_drive", "Antimatter-Catalyzed Propulsion", "space", 5, "artifact", ["fusion_torch_drive", "cryo_quantum_processors"], "centralized_scale", 0.68, 0.94, 1.10, 5.0e21, ["transit_dv_bottleneck"], "Microgram antiproton pulses triggering ultra-compact high-Isp fusion burns."),
    ("beam_core_pion_drive", "Beam-Core Antimatter Drives", "space", 6, "artifact", ["antimatter_catalyzed_drive", "kugelblitz_reactors"], "centralized_scale", 0.82, 0.98, 1.45, 5.0e22, ["transit_dv_bottleneck", "deep_space_lag"], "Relativistic charged-pion exhaust reaching substantial fractions of lightspeed."),
    ("dyson", "Dyson Swarm Collectors", "space", 5, "artifact", ["space_elev", "fusion", "beamed_power_array", "prin_magnetohydrodynamics"], "centralized_scale", 0.65, 0.90, 1.65, 3.828e26, ["eroi_deficit"], "Stellar-encircling collector arrays harnessing full solar luminosity (K ≈ 2.0+)."),
    ("matrioshka_shell", "Matrioshka Reprocessing Shells", "space", 6, "artifact", ["dyson", "orbital_rings", "liquid_droplet_radiators"], "centralized_scale", 0.85, 0.90, 1.55, 3.828e26, ["eroi_deficit"], "Concentric waste-heat harvesting shells extracting maximum Carnot work from a star."),
    ("birch_world_supports", "Shell-World Support Rings", "space", 6, "artifact", ["orbital_rings", "femtotech_assemblers"], "centralized_scale", 0.82, 0.65, 1.20, 1.0e24, ["gravity_well_cost"], "Active-support planetary shells enveloping gas giants at 1g surface gravity."),
    ("metrology_standards", "Metrology Standards", "space", 1, "artifact", ["mathematics", "chronometers_sextants"], "balanced", 0.0, 0.0, 0.14, 0.0, [], "Unified SI units and reproducible calibration standards across industries."),
    ("atomic_clocks", "Optical Atomic Clocks", "space", 4, "artifact", ["semiconductor_lithography", "metrology_standards"], "balanced", 0.20, 0.0, 0.26, 0.0, ["deep_space_lag"], "Femtosecond frequency references synchronizing GPS, relays, and VLBI."),
    ("cold_storage_vaults", "Genome and Archive Vaults", "space", 3, "artifact", ["cold_chain_preservation", "archival_indexing"], "bio_regenerative", 0.10, 0.0, 0.16, 0.0, ["climate_stress"], "Radiation-hardened seed, DNA, and cultural continuity repositories."),
    ("modular_prefab_hab", "Modular Pressure Hulls", "space", 3, "artifact", ["carbon_ceramic_composites", "aluminum_hall_heroult"], "distributed_autonomy", 0.24, 0.0, 0.34, 0.0, ["celss_scarcity", "gravity_well_cost"], "Standardized interlocking dome and orbital habitat modules."),
    ("seismic_base_isolation", "Seismic Base Isolation", "mats", 3, "artifact", ["steel", "control_theory_pid"], "balanced", 0.14, 0.0, 0.18, 0.0, ["climate_stress"], "Elastomeric and tuned-mass dampers hardening high-rise arcologies."),
    ("desalination_brine_mining", "Brine Electrolysis Mining", "mats", 3, "artifact", ["water_reclamation_membranes", "aluminum_hall_heroult"], "bio_regenerative", 0.18, 0.0, 0.28, 0.0, ["celss_scarcity", "climate_stress"], "Recovering lithium, magnesium, and freshwater simultaneously from brines."),
    ("atmospheric_geoengineering", "Radiative Geoengineering", "bio", 4, "artifact", ["eco_eng", "haber_bosch_ammonia"], "centralized_scale", 0.28, 0.65, 0.42, 0.0, ["climate_stress"], "Controlled stratospheric aerosols and carbon drawdown altering albedo."),
    ("orbital_sunshades", "L1 Sunshade Arrays", "space", 4, "artifact", ["beamed_power_array", "lagrange_relay_stations"], "centralized_scale", 0.30, 0.58, 0.55, 1.0e17, ["climate_stress"], "Thin-film L1 occulting mirrors cooling overheating greenhouse worlds."),
    ("soletta_orbital_mirrors", "Orbital Illumination Mirrors", "space", 4, "artifact", ["orbital_sunshades", "laser_power_beaming"], "centralized_scale", 0.30, 0.62, 0.52, 5.0e17, ["climate_stress"], "Steerable solar reflectors warming ice worlds and polar arcologies."),
    ("deep_core_drilling", "Crustal Borehole Drilling", "mats", 3, "artifact", ["alloy_tool_steels", "refractory_ceramics"], "balanced", 0.20, 0.0, 0.32, 0.0, ["eroi_deficit"], "Ultra-deep thermal and mineral access tapping deep crustal reserves."),
    ("subsurface_ocean_landers", "Ice-Shell Cryobots", "space", 4, "artifact", ["rtg_radioisotope_power", "deep_core_drilling"], "distributed_autonomy", 0.18, 0.0, 0.26, 0.0, ["volatile_propellant_need"], "Thermal-melt probes accessing buried oceans on icy outer moons."),
    ("solar_gravity_lens", "Solar-Gravitational Telescopes", "space", 5, "artifact", ["interferometry_arrays", "fusion_electric_drives"], "distributed_autonomy", 0.32, 0.0, 0.48, 0.0, ["deep_space_lag"], "Focal-line arrays at 550+ AU imaging continent-scale exoplanet features."),
    ("interstellar_probes", "Relativistic Precursor Probes", "space", 5, "artifact", ["solar_laser_sails", "dtn_routing", "rad_hard_avionics"], "distributed_autonomy", 0.38, 0.40, 0.55, 0.0, ["deep_space_lag", "transit_dv_bottleneck"], "Gram-to-ton autonomous probes mapping neighboring star systems."),
    ("relativistic_ram_scoops", "Magnetic Ram Scoops", "space", 6, "artifact", ["magnetic_sails_magsail", "fusion_torch_drive"], "distributed_autonomy", 0.55, 0.72, 0.85, 1.0e22, ["transit_dv_bottleneck"], "Interstellar hydrogen-scooping magnetic funnels enabling starship cruise."),
    ("closed_economy_fab_loops", "Zero-Waste Industrial Symbiosis", "mats", 4, "artifact", ["desalination_brine_mining", "vertical_aeroponics", "nanotech"], "bio_regenerative", 0.32, 0.0, 0.42, 0.0, ["celss_scarcity", "climate_stress"], "Cascaded industrial parks routing every waste stream into feedstock."),
    ("redundant_mesh_avionics", "Triple-Modular Avionics", "comp", 4, "artifact", ["rad_hard_avionics", "formal_verification_kernels"], "distributed_autonomy", 0.20, 0.0, 0.24, 0.0, ["radiation_hazard"], "Majority-voting redundant flight computers cutting monoculture outage risk."),
    ("quantum_gravimetry", "Quantum Gravity Mapping", "comp", 4, "artifact", ["atomic_clocks", "cryo_quantum_processors"], "distributed_autonomy", 0.22, 0.18, 0.28, 0.0, [], "Atom-interferometry sensors mapping buried aquifers and asteroid cores."),
    ("magnetotelluric_prospecting", "Magnetotelluric Prospecting", "mats", 3, "artifact", ["electricity", "deep_core_drilling"], "balanced", 0.16, 0.0, 0.24, 0.0, ["eroi_deficit"], "Natural-field electromagnetic surveying locating deep crustal ore bodies."),
    ("stellar_lifting", "Magnetic Stellar Lifting", "space", 6, "artifact", ["dyson", "prin_magnetohydrodynamics"], "centralized_scale", 0.88, 0.92, 1.65, 1.0e31, ["eroi_deficit", "volatile_propellant_need"], "Harvesting hydrogen/helium directly from the host star's outer plasma envelope."),
    ("nicoll_dyson_beams", "Stellar-Pumped Beam Arrays", "space", 6, "artifact", ["dyson", "laser_power_beaming"], "centralized_scale", 0.85, 0.99, 1.60, 1.0e32, ["transit_dv_bottleneck"], "Dyson-powered coherent laser arrays projecting interstellar propulsion or fire."),
    ("kugelblitz_reactors", "Micro-Black-Hole Reactors", "energy", 6, "artifact", ["dyson", "cryo_quantum_processors"], "centralized_scale", 0.92, 0.99, 1.85, 5.0e32, ["eroi_deficit"], "Hawking-radiation engines converting arbitrary mass at near-100% efficiency."),
    ("wormhole_comms_relay", "Metric-Engineering Beacons", "comp", 6, "artifact", ["kugelblitz_reactors", "deep_space_optical_relays"], "distributed_autonomy", 0.90, 0.95, 1.50, 1.0e26, ["deep_space_lag"], "Speculative spacetime relays bypassing multi-year interstellar light-lag."),
    ("ringworld_segments", "Ringworld Habitat Sectors", "space", 6, "artifact", ["birch_world_supports", "stellar_lifting"], "centralized_scale", 0.92, 0.72, 1.55, 1.0e28, ["celss_scarcity"], "1-AU habitable ribbon segments providing millions of Earths of living area."),
    ("alderson_strip_arrays", "Alderson Disk Structures", "space", 6, "artifact", ["ringworld_segments", "femtotech_assemblers"], "centralized_scale", 0.95, 0.75, 1.50, 1.0e30, ["celss_scarcity"], "Macro-stellar platter Megastructures spanning planetary orbital diameters."),
    ("shkadov_stellar_thrusters", "Shkadov Stellar Thrusters", "space", 6, "artifact", ["stellar_lifting", "matrioshka_shell"], "centralized_scale", 0.96, 0.95, 1.75, 1.0e34, ["transit_dv_bottleneck"], "Asymmetric solar mirrors turning the entire host star into a galactic ship."),
]

# Cost curve by tier (T0..T6) preserving early pod pacing & multi-millennial megastructure arc
_TIER_BASE_COST: dict[int, float] = {
    0: 80.0,
    1: 380.0,
    2: 1_500.0,
    3: 8_500.0,
    4: 38_000.0,
    5: 140_000.0,
    6: 650_000.0,
}

# Boost curve by tier (Principles slightly lighter than Artifacts; scaled cleanly for 206 nodes)
_TIER_BASE_BOOST: dict[int, float] = {
    0: 0.02,
    1: 0.03,
    2: 0.04,
    3: 0.06,
    4: 0.08,
    5: 0.12,
    6: 0.18,
}


def build_catalog_206() -> tuple[dict[str, dict[str, Any]], dict[str, str], dict[str, float], dict[str, float]]:
    """
    Returns `(catalog, node_forks, displacement_coeff, dual_use_risk)` for all 206 nodes.
    """
    catalog: dict[str, dict[str, Any]] = {}
    forks: dict[str, str] = {}
    disps: dict[str, float] = {}
    duals: dict[str, float] = {}

    for row in _RAW_NODES_206:
        nid, display, branch, tier, kind, prereqs, fork, disp, dual, log_pw, mega_pmax, btags, desc = row
        # Keep exact canonical cost slightly varied by kind
        base_c = _TIER_BASE_COST[int(tier)]
        if kind == "principle":
            base_c *= 0.72
        if nid == "dyson":
            base_c = 350_000.0
        boost = _TIER_BASE_BOOST[int(tier)] * (0.8 if kind == "principle" else 1.0)
        catalog[nid] = {
            "id": nid,
            "display": display,
            "kind": kind,
            "branch": branch,
            "tier": int(tier),
            "prereqs": list(prereqs),
            "cost": round(base_c, 1),
            "boost": round(boost, 3),
            "bottleneck_tags": list(btags),
            "desc": desc,
            "log_power_w": float(log_pw),
            "megastructure_p_max_w": float(mega_pmax),
        }
        forks[nid] = str(fork)
        if float(disp) > 0.0:
            disps[nid] = float(disp)
        if float(dual) > 0.0:
            duals[nid] = float(dual)

    return catalog, forks, disps, duals
