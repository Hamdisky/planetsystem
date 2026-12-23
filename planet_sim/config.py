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
# Civilization Milestones
# =============================================================================
MILESTONES = {
    'satellites': {
        'id': 'satellites',
        'label': 'Orbital Satellite Constellation',
        'tech_tier': 1.20,
        'pop_req': 5.0e7,
        'max_instab': 0.45,
        'min_habit': 0.25,
        'desc': 'Low-orbit comms and remote sensing satellites deployed.'
    },
    'space_elevator': {
        'id': 'space_elevator',
        'label': 'Equatorial Space Elevator',
        'tech_tier': 2.00,
        'pop_req': 5.0e8,
        'max_instab': 0.35,
        'min_habit': 0.50,
        'desc': 'Carbon nanotube tether anchoring planetary surface to geosynchronous orbit.'
    },
    'kardashev_1': {
        'id': 'kardashev_1',
        'label': 'Kardashev Type I Civilization',
        'tech_tier': 2.60,
        'pop_req': 1.5e10,
        'max_instab': 0.28,
        'min_habit': 0.70,
        'requires': ['satellites', 'space_elevator'],
        'desc': 'Planetary civilization harnesses 100% of available planetary energy flux.'
    },
    'ecumenopolis': {
        'id': 'ecumenopolis',
        'label': 'Planetary Ecumenopolis',
        'tech_tier': 3.20,
        'pop_req': 5.0e11,
        'max_instab': 0.35,
        'min_habit': 0.70,
        'requires': ['kardashev_1', 'satellites', 'space_elevator'],
        'desc': 'A world-spanning 500B+ cityscape merging all settlements into unified planetary districts.'
    },
    'dyson_swarm': {
        'id': 'dyson_swarm',
        'label': 'Stellar Dyson Swarm Node',
        'tech_tier': 3.80,
        'pop_req': 1.5e12,
        'max_instab': 0.35,
        'min_habit': 0.72,
        'requires': ['ecumenopolis', 'kardashev_1'],
        'desc': 'Stellar collector arrays sustaining trillion-scale planetary arcologies and deep-space megaprojects.'
    }
}
