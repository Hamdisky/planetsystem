"""
planet_sim/config.py
Configuration, physical constants, and default parameters for the
Multi-Scale Fictional Sandbox Planet Simulator.
"""

# =============================================================================
# Physical & Planetary Constants
# =============================================================================
SIGMA            = 5.67e-8    # Stefan-Boltzmann constant (W / m^2 K^4)
SOLAR_CONST      = 1361.0     # Solar irradiance at top of atmosphere (W / m^2)
GREENHOUSE_K     = 40.0       # Greenhouse amplification coefficient (K / sqrt(CO2))
CO2_TO_PRESSURE  = 0.60       # Contribution of CO2 partial pressure (atm / unit)
PRESSURE_BASE    = 0.05       # Base atmospheric pressure from inert gases (atm)
ALBEDO_BARE      = 0.35       # Albedo of dry bare regolith
ALBEDO_ICE       = 0.65       # Albedo of polar ice and snow cover
ALBEDO_OCEAN     = 0.08       # Albedo of liquid water surface
ALBEDO_BIOMASS_K = 0.15       # Albedo reduction factor due to dense vegetation cover

# Environmental Rates
GH_CO2_RATE      = 0.015      # Base rate of CO2 atmospheric injection per unit effort
OX_RATE          = 0.0025     # Base rate of technological O2 generation per unit effort
WA_RATE          = 0.0035     # Base rate of water aquifer / comet release
BIO_GROWTH_RATE  = 0.006      # Maximum natural biomass expansion rate under ideal conditions

# Ideal Habitable Targets (Earth-equivalent benchmark)
TARGET_T         = 288.15     # 15 deg Celsius (Kelvin)
TARGET_P         = 1.00       # 1.00 atm
TARGET_O2        = 0.209      # 20.9% oxygen fraction
TARGET_H2O       = 0.65       # 65% surface water coverage (ideal planetary norm)
AUTOPILOT_TARGET_H2O = 0.44   # Balanced coastal-safe liquid water target used by autopilot/optimizer
TARGET_BIOMASS   = 0.70       # 70% vegetated land fraction
E_BASELINE_RATIO = 0.0085     # Canonical elite baseline fraction of population (0.85%)

# Canonical Horizontal Government Forms (7 mutually exclusive archetypes — Batch 14)
GOV_FORMS_7 = (
    "parliamentary",
    "presidential",
    "semi_presidential",
    "directorial",
    "absolute_monarchy",
    "dictatorship",
    "theocratic",
)
VERTICAL_STRUCTURES = ("unitary", "federal", "confederal", "municipalist_council")
PARTY_SYSTEMS = ("multiparty", "two_party", "one_party")

# Canonical Event Types for auto-checkpoints & narrator milestones
CHECKPOINT_EVENT_MAP = {
    "constitution": "Constitutional Moment",
    "constitutional_moment": "Constitutional Moment",
    "basic_structure": "Constitutional Moment",
    "constitutional_rupture": "Constitutional Moment",
    "regime_shift": "Constitutional Moment",
    "coup": "Political Coup",
    "impeachment": "Executive Impeachment",
    "no_confidence": "No-Confidence Fall",
    "leader_succession": "Executive Succession",
    "landmark_ruling": "Landmark Judicial Ruling",
    "precedent_overruled": "Precedent Superseded",
    "constitutional_realignment": "Constitutional Realignment",
    "schism": "Great Schism",
    "org_schism": "Organizational Schism",
    "paradigm_shift": "Paradigm Shift",
    "genius_breakthrough": "Paradigm Shift",
    "colonial_independence": "Colonial Independence",
}

# =============================================================================
# Procedural Sandbox World Dimensions
# =============================================================================
GRID_WIDTH       = 128        # Longitude subdivisions
GRID_HEIGHT      = 64         # Latitude subdivisions
N_STATES         = 6          # Number of fictional emergent nations / factions
N_CITIES         = 60         # Total regional settlements / urban centers
N_AGENTS         = 120        # Representative micro-agents tracked in live simulation

# =============================================================================
# Peter Turchin Structural-Demographic Theory (SDT) Defaults
# =============================================================================
SDT_R_MAX        = 0.025      # Maximum intrinsic population growth rate
SDT_W_0          = 1.00       # Baseline subsistence real wage
SDT_BETA         = 1.00       # Wage sensitivity exponent for demographic growth
SDT_K_BASE       = 5.0e9      # Base carrying capacity (people at 100% habitability, tech=0)
SDT_ALPHA        = 0.0003     # Upward elite mobility coefficient from economic surplus
SDT_MU           = 0.15       # Minimum surplus baseline for elite accumulation
SDT_DELTA_E      = 0.020      # Natural elite mortality / downward mobility rate
SDT_E_0          = 1000.0     # Baseline sustainable elite population size
SDT_GAMMA        = 0.040      # Labor supply-demand wage elasticity
SDT_ETA          = 0.060      # Elite surplus extraction / wage depression coefficient
SDT_RHO          = 0.150      # State tax revenue rate on economic output
SDT_SIGMA        = 0.080      # Base state operational expenditure rate
SDT_EPSILON      = 0.00015    # Elite patronage / state resource drain per elite
SDT_S_0          = 1.00       # Baseline state fiscal reserve target
SDT_LAMBDA_PSI   = 0.050      # Political Stress Index (PSI) accumulation velocity
SDT_THETA_W      = 1.00       # Weight of popular immiseration in PSI
SDT_THETA_E      = 1.00       # Weight of elite overproduction in PSI
SDT_THETA_S      = 1.00       # Weight of state fiscal distress in PSI
SDT_PSI_DECAY    = 0.025      # Natural social tension dissipation rate

# =============================================================================
# Civilization Milestones — Disciplined Kardashev-0 / 1 / 2 Scale (Batch 17)
# Continuous Sagan float K(t) = (log10(P_eff) - 6) / 10 drives sub-milestones.
# Legacy keys (satellites, space_elevator, kardashev_1, ecumenopolis, dyson_swarm)
# are preserved verbatim for checkpoint & narrator backwards compatibility.
# =============================================================================
MILESTONES = {
    # --- Kardashev-0 (Planetary Sub-Scale: K < 1.00) ---
    'k0_agrarian': {
        'id': 'k0_agrarian',
        'kardashev_class': 'Kardashev-0',
        'kardashev_min': 0.15,
        'label': 'K-0.15 · Agrarian & Thermal Base',
        'tech_tier': 0.06,
        'pop_req': 50.0,
        'max_instab': 0.90,
        'min_habit': 0.0,
        'desc': 'Sustained fire, kilns, and agricultural food surpluses anchor permanent domes.'
    },
    'k0_industrial': {
        'id': 'k0_industrial',
        'kardashev_class': 'Kardashev-0',
        'kardashev_min': 0.45,
        'label': 'K-0.45 · Industrial Grid & Electrification',
        'tech_tier': 0.45,
        'pop_req': 2.5e5,
        'max_instab': 0.65,
        'min_habit': 0.10,
        'desc': 'Steam/combustion power cycles transition into continental electrical grids.'
    },
    'satellites': {
        'id': 'satellites',
        'kardashev_class': 'Kardashev-0',
        'kardashev_min': 0.70,
        'label': 'K-0.70 · Orbital Satellite Constellation',
        'tech_tier': 1.10,
        'pop_req': 1.0e7,
        'max_instab': 0.50,
        'min_habit': 0.20,
        'desc': 'Global computing, comms, and low-orbit remote sensing satellites deployed.'
    },
    'space_elevator': {
        'id': 'space_elevator',
        'kardashev_class': 'Kardashev-0',
        'kardashev_min': 0.85,
        'label': 'K-0.85 · High-Orbit Infrastructure & Elevator',
        'tech_tier': 1.85,
        'pop_req': 1.0e8,
        'max_instab': 0.42,
        'min_habit': 0.35,
        'desc': 'Carbon-nanotube tether or reusable megastack anchoring surface-to-orbit logistics.'
    },
    # --- Kardashev-1 (Planetary Scale: 1.00 <= K < 2.00) ---
    'kardashev_1': {
        'id': 'kardashev_1',
        'kardashev_class': 'Kardashev-1',
        'kardashev_min': 1.00,
        'label': 'K-1.00 · Kardashev Type I Civilization',
        'tech_tier': 2.40,
        'pop_req': 1.0e9,
        'max_instab': 0.38,
        'min_habit': 0.50,
        'requires': ['satellites'],
        'desc': 'Planetary civilization harnesses full 10^16 W planetary energy budget.'
    },
    'k1_cislunar': {
        'id': 'k1_cislunar',
        'kardashev_class': 'Kardashev-1',
        'kardashev_min': 1.25,
        'label': 'K-1.25 · Fusion & Cis-Lunar Economy',
        'tech_tier': 3.20,
        'pop_req': 1.5e10,
        'max_instab': 0.36,
        'min_habit': 0.60,
        'requires': ['kardashev_1'],
        'desc': 'Controlled fusion and orbital solar depots power a multi-body cis-lunar economy.'
    },
    'ecumenopolis': {
        'id': 'ecumenopolis',
        'kardashev_class': 'Kardashev-1',
        'kardashev_min': 1.45,
        'label': 'K-1.45 · Planetary Ecumenopolis & Rings',
        'tech_tier': 4.00,
        'pop_req': 2.5e11,
        'max_instab': 0.38,
        'min_habit': 0.65,
        'requires': ['kardashev_1', 'space_elevator'],
        'desc': 'World-spanning arcology districts linked by active-support orbital rings.'
    },
    'k1_interplanetary': {
        'id': 'k1_interplanetary',
        'kardashev_class': 'Kardashev-1',
        'kardashev_min': 1.70,
        'label': 'K-1.70 · Interplanetary Commonwealth',
        'tech_tier': 4.80,
        'pop_req': 6.0e11,
        'max_instab': 0.38,
        'min_habit': 0.68,
        'requires': ['ecumenopolis'],
        'desc': 'Fusion-torch corridors and asteroid megahabitats unify the entire star system.'
    },
    # --- Kardashev-2 (Stellar Scale: K >= 2.00) ---
    'dyson_swarm': {
        'id': 'dyson_swarm',
        'kardashev_class': 'Kardashev-2',
        'kardashev_min': 2.00,
        'label': 'K-2.00 · Kardashev Type II — Dyson Swarm',
        'tech_tier': 5.50,
        'pop_req': 1.0e12,
        'max_instab': 0.40,
        'min_habit': 0.70,
        'requires': ['kardashev_1'],
        'desc': 'Full stellar luminosity (10^26 W) captured by orbital Dyson Swarm collectors.'
    },
    'k2_matrioshka': {
        'id': 'k2_matrioshka',
        'kardashev_class': 'Kardashev-2',
        'kardashev_min': 2.25,
        'label': 'K-2.25 · Matrioshka & Stellar Lifting',
        'tech_tier': 6.20,
        'pop_req': 1.2e12,
        'max_instab': 0.42,
        'min_habit': 0.70,
        'requires': ['dyson_swarm'],
        'desc': 'Concentric waste-heat shells and magnetic stellar lifting harvest the host star directly.'
    },
    'k2_trans_stellar': {
        'id': 'k2_trans_stellar',
        'kardashev_class': 'Kardashev-2',
        'kardashev_min': 2.55,
        'label': 'K-2.55 · Trans-Stellar Engineering',
        'tech_tier': 7.00,
        'pop_req': 1.5e12,
        'max_instab': 0.45,
        'min_habit': 0.70,
        'requires': ['k2_matrioshka'],
        'desc': 'Kugelblitz reactors, ringworld sectors, and Shkadov thrusters command stellar-scale mass.'
    },
}
