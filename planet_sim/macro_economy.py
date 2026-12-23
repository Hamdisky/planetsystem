"""
planet_sim/macro_economy.py
Microfounded Multi-Settlement Macroeconomic, Monetary, FX, & Comparative-Advantage Engine
(100% Torch-Free, Zero-LLM in Ticks, Deterministic).

Implements every specification in `econ_upgrade_plan.md`:
  1. Disaggregated GDP:
     - Expenditure identity: Y = C + I + G + (X - M) with sovereign deficits,
       creditor lending-appetite caps, endogenous bond yields, and heterogeneous
       ABM elite fiscal prudence (allowing emergent debt crises & defaults).
     - 16-Sector Value-Added GDP unlocking progressively across tech/era thresholds.
  2. 13-Category Consumer Price Index (CPI):
     - Price-driven Walrasian/tatonnement market clearing (not reduced-form ratios).
     - Dynamic weights driven by heterogeneous class utility functions & unlocked production.
     - Automatic 100-year rebasing (Year 100, 200, ...) with continuous `cpi_chain_factor`.
  3. Endogenous Beyond-TFP Per-Capita Production & MPL Real Wage:
     - Strictly concave Cobb-Douglas y_t = A_endog * k_t^alpha * theta_t^(1-alpha).
     - Endogenous A_endog driven by EROI + Education (human capital) + Tech/Variety
       (Y = L_Y^(1-alpha) * integral_0^N x_j^alpha dj) + GeniusAgent breakthroughs.
     - Equilibrium real wage anchored to MPL_t / mu_t = ((1-alpha) Y_t / L_t) / mu_t.
     - Endogenous r vs. g (never forced or optimized).
  4. Bounded Endogenous Discount Rate:
     - r_disc = clip(r_base + phi_psi*psi + phi_tau*tau + phi_debt*(Debt/Y) + phi_pol*PolRisk, 0.015, 0.28).
  5. Emergent Settlement Central Banking (3-Equation New Keynesian + Strict ZLB i_t >= 0):
     - Independent settlement currencies & bounded floating FX (with clean haircuts/re-pegs).
     - Per-settlement CB triggers: sovereign debt, currency standardization, or banking panic.
     - Heterogeneous Taylor-rule strategies (phi_pi, phi_x), Dynamic IS, NKPC, long-bond natural rate.
     - Collapses to unified currency & central bank only on Monetary Union / One-World Government.
  6. Sparse `scipy.optimize.linprog` Settlement-to-Settlement Comparative-Advantage Arbitrage:
     - Ricardian opportunity-cost specialization across nearest-neighbor + orbital-hub edges.
     - Runs every tick during normal simulation and year-by-year during fast-forward skips.
  7. Heterogeneous Class Utility (Strictly Concave Objectives / Strictly Convex Costs):
     - Subsistence/Commons ("produce what I need"), Spacer Labor, Capitalist Syndicate, State/Epistemic.
  8. Live Equations & Variables Inspector Registry for Tool & Sandbox GUI.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from scipy.optimize import linprog

try:
    from engine.repo_loader import init_refinement_repos
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos

init_refinement_repos()
import networkx as nx


# =============================================================================
# 1. Canonical 16 GDP Value-Added Sectors & 13 CPI Categories
# =============================================================================

SECTORS_16: list[dict[str, Any]] = [
    {"id": "agriculture", "group": "Agriculture", "name": "Agriculture, forestry, and fishing", "unlock_era": 0, "unlock_tech": None, "base_share": 0.34, "tradable": True},
    {"id": "ind_mining", "group": "Industry", "name": "01. Mining and quarrying", "unlock_era": 0, "unlock_tech": None, "base_share": 0.16, "tradable": True},
    {"id": "ind_manufacturing", "group": "Industry", "name": "02. Manufacturing", "unlock_era": 1, "unlock_tech": "metallurgy", "base_share": 0.14, "tradable": True},
    {"id": "ind_utilities", "group": "Industry", "name": "03. Electricity, steam, water and waste management", "unlock_era": 0, "unlock_tech": None, "base_share": 0.12, "tradable": False},
    {"id": "ind_construction", "group": "Industry", "name": "04. Construction", "unlock_era": 0, "unlock_tech": None, "base_share": 0.14, "tradable": False},
    {"id": "srv_wholesale_retail", "group": "Services", "name": "01. Wholesale and retail trade; repair of motor vehicles and motorcycles", "unlock_era": 1, "unlock_tech": "writing", "base_share": 0.08, "tradable": False},
    {"id": "srv_transport_storage", "group": "Services", "name": "02. Transportation and storage", "unlock_era": 1, "unlock_tech": "navigation", "base_share": 0.07, "tradable": True},
    {"id": "srv_accommodation_food", "group": "Services", "name": "03. Accommodation and food service activities", "unlock_era": 1, "unlock_tech": "agriculture", "base_share": 0.05, "tradable": False},
    {"id": "srv_info_comm", "group": "Services", "name": "04. Information and communication", "unlock_era": 2, "unlock_tech": "printing", "base_share": 0.06, "tradable": True},
    {"id": "srv_finance_insurance", "group": "Services", "name": "05. Financial and insurance activities", "unlock_era": 2, "unlock_tech": "mathematics", "base_share": 0.06, "tradable": True},
    {"id": "srv_real_estate", "group": "Services", "name": "06. Real estate and ownership of dwellings", "unlock_era": 1, "unlock_tech": None, "base_share": 0.07, "tradable": False},
    {"id": "srv_prof_business", "group": "Services", "name": "07. Professional and business services", "unlock_era": 2, "unlock_tech": "mathematics", "base_share": 0.05, "tradable": True},
    {"id": "srv_public_admin", "group": "Services", "name": "08. Public administration and defense; compulsory social activities", "unlock_era": 2, "unlock_tech": None, "base_share": 0.07, "tradable": False},
    {"id": "srv_education", "group": "Services", "name": "09. Education", "unlock_era": 1, "unlock_tech": "writing", "base_share": 0.06, "tradable": False},
    {"id": "srv_health_social", "group": "Services", "name": "10. Human health and social work activities", "unlock_era": 1, "unlock_tech": "medicine", "base_share": 0.06, "tradable": False},
    {"id": "srv_other", "group": "Services", "name": "11. Other services", "unlock_era": 1, "unlock_tech": None, "base_share": 0.04, "tradable": False},
]

CPI_CATEGORIES_13: list[dict[str, Any]] = [
    {"id": "food_nonalc", "name": "Food and Non-Alcoholic Beverages", "sector": "agriculture", "init_price": 100.0},
    {"id": "alc_tobacco", "name": "Alcoholic Beverages and Tobacco", "sector": "agriculture", "init_price": 100.0},
    {"id": "clothing_footwear", "name": "Clothing and Footwear", "sector": "ind_manufacturing", "init_price": 100.0},
    {"id": "housing_utilities", "name": "Housing, Water, Electricity, Gas and Other Fuels", "sector": "ind_utilities", "init_price": 118.0},
    {"id": "furnishings_maint", "name": "Furnishings, Household Equipment and Routine Household Maintenance", "sector": "ind_construction", "init_price": 102.0},
    {"id": "health", "name": "Health", "sector": "srv_health_social", "init_price": 105.0},
    {"id": "transport", "name": "Transport", "sector": "srv_transport_storage", "init_price": 108.0},
    {"id": "info_comm", "name": "Information and Communication", "sector": "srv_info_comm", "init_price": 100.0},
    {"id": "recreation_culture", "name": "Recreation, Sport and Culture", "sector": "srv_other", "init_price": 100.0},
    {"id": "education", "name": "Education Services", "sector": "srv_education", "init_price": 100.0},
    {"id": "restaurants_accomm", "name": "Restaurants and Accommodation Services", "sector": "srv_accommodation_food", "init_price": 100.0},
    {"id": "financial_services", "name": "Financial Services", "sector": "srv_finance_insurance", "init_price": 100.0},
    {"id": "personal_misc", "name": "Personal Care, and Miscellaneous Goods and Services", "sector": "srv_wholesale_retail", "init_price": 100.0},
]

# Heterogeneous Class Profiles (Concave Utility Parameters & Category Preferences)
DEFAULT_CLASS_PROFILES: dict[str, dict[str, Any]] = {
    "subsistence_commons": {
        "label": "Agrarian & Low-Income Households",
        "pop_share": 0.42,
        "sigma": 1.65,       # Strong concavity / sufficiency ("I only produce what I need")
        "varphi": 1.45,      # Higher convex leisure/work-disutility curvature
        "chi_leisure": 1.25, # Prefers sufficiency over excess production
        "greed": 0.25,
        "theta_hab": 0.32,
        "theta_psi": 0.35,
        "cat_weights": {
            "food_nonalc": 0.26, "alc_tobacco": 0.03, "clothing_footwear": 0.08,
            "housing_utilities": 0.24, "furnishings_maint": 0.07, "health": 0.10,
            "transport": 0.06, "info_comm": 0.03, "recreation_culture": 0.03,
            "education": 0.04, "restaurants_accomm": 0.02, "financial_services": 0.01,
            "personal_misc": 0.03,
        },
    },
    "spacer_labor": {
        "label": "Industrial & Service Workers",
        "pop_share": 0.32,
        "sigma": 1.35,
        "varphi": 1.20,
        "chi_leisure": 0.95,
        "greed": 0.50,
        "theta_hab": 0.24,
        "theta_psi": 0.30,
        "cat_weights": {
            "food_nonalc": 0.18, "alc_tobacco": 0.04, "clothing_footwear": 0.07,
            "housing_utilities": 0.20, "furnishings_maint": 0.08, "health": 0.10,
            "transport": 0.11, "info_comm": 0.06, "recreation_culture": 0.04,
            "education": 0.04, "restaurants_accomm": 0.03, "financial_services": 0.02,
            "personal_misc": 0.03,
        },
    },
    "capitalist_syndicate": {
        "label": "Capital Owners & Corporate Investors",
        "pop_share": 0.12,
        "sigma": 0.85,       # Lower risk aversion, higher consumption/accumulation appetite
        "varphi": 0.85,
        "chi_leisure": 0.55,
        "greed": 0.92,
        "theta_hab": 0.12,
        "theta_psi": 0.20,
        "cat_weights": {
            "food_nonalc": 0.08, "alc_tobacco": 0.05, "clothing_footwear": 0.07,
            "housing_utilities": 0.11, "furnishings_maint": 0.09, "health": 0.07,
            "transport": 0.11, "info_comm": 0.10, "recreation_culture": 0.08,
            "education": 0.05, "restaurants_accomm": 0.06, "financial_services": 0.09,
            "personal_misc": 0.04,
        },
    },
    "state_epistemic": {
        "label": "Public Sector & Professionals",
        "pop_share": 0.14,
        "sigma": 1.25,
        "varphi": 1.10,
        "chi_leisure": 0.80,
        "greed": 0.45,
        "theta_hab": 0.36,
        "theta_psi": 0.40,
        "cat_weights": {
            "food_nonalc": 0.12, "alc_tobacco": 0.02, "clothing_footwear": 0.05,
            "housing_utilities": 0.15, "furnishings_maint": 0.06, "health": 0.13,
            "transport": 0.08, "info_comm": 0.10, "recreation_culture": 0.06,
            "education": 0.12, "restaurants_accomm": 0.03, "financial_services": 0.04,
            "personal_misc": 0.04,
        },
    },
}

TAYLOR_STRATEGIES: dict[str, dict[str, Any]] = {
    "inflation_hawk": {"label": "Inflation Hawk", "phi_pi": 1.85, "phi_x": 0.25, "pi_target": 0.02},
    "dual_mandate": {"label": "Dual Mandate", "phi_pi": 1.50, "phi_x": 0.55, "pi_target": 0.025},
    "growth_dove": {"label": "Growth Dove", "phi_pi": 1.18, "phi_x": 0.80, "pi_target": 0.035},
    "crisis_stabilizer": {"label": "Crisis Stabilizer", "phi_pi": 1.35, "phi_x": 0.65, "pi_target": 0.03},
}


# =============================================================================
# 2. Settlement Macro / Monetary / FX / Debt State
# =============================================================================

@dataclass
class SettlementMacroState:
    settlement_id: str
    name: str
    body_id: str
    body_name: str
    state_id: int
    currency_code: str

    # Real Macro Core (Per-Capita + Aggregate)
    population: float = 20.0
    capital_k: float = 12.0            # Physical capital stock (M Cr eq)
    hours_theta: float = 0.33          # Average work share of time (calibrated ~1/3)
    productivity_a: float = 1.0        # Endogenous Beyond-TFP productivity (EROI + Edu + Variety)
    education_index: float = 0.12      # Human capital (0..1+)
    variety_n: float = 4.0             # Active intermediate varieties N
    eroi_local: float = 4.5
    gdp_real: float = 0.02             # Aggregate real GDP (M Cr)
    gdp_per_capita: float = 1.0        # Real GDP per capita (k Cr)
    gdp_growth_rate: float = 0.02      # Endogenous g_t (annualized)
    capital_return_r: float = 0.04     # Endogenous r_t = alpha * Y/K - delta
    r_minus_g: float = 0.02            # Strictly endogenous r_t - g_t
    mpl_real_wage: float = 1.0         # w_t = MPL_t / mu_t
    nominal_wage: float = 1.0          # W_nom = w_t * P_chained / 100
    markup_mu: float = 1.04            # Monopolistic / chokepoint markup (>= 1.0)

    # Expenditure Identity: Y = C + I + G + (X - M)
    C: float = 0.012
    I: float = 0.004
    G: float = 0.004
    X: float = 0.0
    M: float = 0.0
    NX: float = 0.0

    # Sovereign Fiscal & Emergent Elite Prudence
    elite_prudence: float = 0.65       # 0.15 (reckless) .. 0.95 (prudent)
    tax_revenue: float = 0.004
    fiscal_deficit: float = 0.0
    sovereign_debt: float = 0.0
    debt_to_gdp: float = 0.0
    credit_limit_ratio: float = 0.85   # Max Debt/GDP from creditor lending appetite
    bond_yield: float = 0.04           # Long-bond yield / natural rate anchor
    discount_rate: float = 0.05        # Bounded endogenous r_disc in [0.015, 0.28]
    default_count: int = 0
    in_debt_crisis: bool = False

    # Emergent Central Bank & 3-Equation New Keynesian Layer
    cb_active: bool = False
    cb_trigger_reason: str = "none"    # sovereign_debt | currency_standardization | banking_panic | monetary_union
    cb_strategy: str = "dual_mandate"
    phi_pi: float = 1.50
    phi_x: float = 0.55
    pi_target: float = 0.025
    nominal_rate_i: float = 0.04       # Strict ZLB: i_t >= 0.0
    real_rate_r: float = 0.02
    natural_rate_rn: float = 0.025     # Long-bond natural rate
    output_gap_x: float = 0.0
    nk_inflation_pi: float = 0.02
    banking_panic_flag: bool = False

    # Floating Exchange Rate (Local currency per 1.0 Reference Numeraire; higher = weaker local FX)
    fx_rate: float = 1.0
    prev_fx_rate: float = 1.0
    fx_change_pct: float = 0.0
    fx_regime: str = "floating"        # floating | pegged_restructured | monetary_union

    # 13-Category CPI & 100-Year Rebasing
    cpi_headline: float = 100.0
    cpi_chain_factor: float = 1.0      # Continuous chain factor across 100-year rebases
    cpi_prev_chained: float = 100.0
    cpi_base_year: int = 0
    inflation_pct: float = 0.0
    category_prices: dict[str, float] = field(default_factory=dict)
    category_weights: dict[str, float] = field(default_factory=dict)

    # Optimal Population Density & Conditional Convergence (Miracle Growth)
    land_area_km2: float = 25.0
    pop_density: float = 1.0           # people / km^2
    ideal_density: float = 400.0       # rho* (rises with era/arcology/construction tech)
    density_mult: float = 1.0          # agglomeration boost below rho*, crowding drag above
    density_psi_drag: float = 0.0      # crowding stress above rho*
    convergence_boost: float = 0.0     # Barro/Solow frontier tech-diffusion catch-up
    discount_band_status: str = "ideal"  # ideal | below_ideal | crisis_overshoot

    # 16-Sector Value-Added GDP & Ricardian Comparative Advantage
    sector_gdps: dict[str, float] = field(default_factory=dict)
    unlocked_sectors: list[str] = field(default_factory=list)
    comp_adv_bundle: dict[str, float] = field(default_factory=dict)
    resource_endowment: dict[str, float] = field(default_factory=dict)
    composite_utility: float = 0.0
    history: list[dict[str, float]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.settlement_id,
            "name": self.name,
            "body_id": self.body_id,
            "body_name": self.body_name,
            "state_id": self.state_id,
            "currency_code": self.currency_code,
            "population": int(round(self.population)),
            "gdp": round(self.gdp_real, 3),
            "gdp_per_capita": round(self.gdp_per_capita, 3),
            "growth_pct": round(self.gdp_growth_rate * 100.0, 2),
            "expenditure": {
                "C": round(self.C, 3),
                "I": round(self.I, 3),
                "G": round(self.G, 3),
                "X": round(self.X, 3),
                "M": round(self.M, 3),
                "NX": round(self.NX, 3),
            },
            "production": {
                "A_endog": round(self.productivity_a, 3),
                "K": round(self.capital_k, 3),
                "hours_theta": round(self.hours_theta, 3),
                "education": round(self.education_index, 3),
                "variety_N": round(self.variety_n, 2),
                "eroi": round(self.eroi_local, 2),
                "mpl_real_wage": round(self.mpl_real_wage, 3),
                "nominal_wage": round(self.nominal_wage, 3),
                "markup_mu": round(self.markup_mu, 3),
                "capital_return_r_pct": round(self.capital_return_r * 100.0, 2),
                "r_minus_g_pct": round(self.r_minus_g * 100.0, 2),
            },
            "fiscal": {
                "elite_prudence": round(self.elite_prudence, 2),
                "tax_revenue": round(self.tax_revenue, 3),
                "deficit": round(self.fiscal_deficit, 3),
                "debt": round(self.sovereign_debt, 3),
                "debt_to_gdp": round(self.debt_to_gdp, 3),
                "credit_limit_ratio": round(self.credit_limit_ratio, 2),
                "bond_yield_pct": round(self.bond_yield * 100.0, 2),
                "discount_rate_pct": round(self.discount_rate * 100.0, 2),
                "discount_band_status": self.discount_band_status,
                "default_count": self.default_count,
                "in_debt_crisis": self.in_debt_crisis,
            },
            "spatial": {
                "land_area_km2": round(self.land_area_km2, 1),
                "pop_density": round(self.pop_density, 1),
                "ideal_density": round(self.ideal_density, 1),
                "density_mult": round(self.density_mult, 3),
                "density_psi_drag": round(self.density_psi_drag, 4),
                "convergence_boost": round(self.convergence_boost, 3),
            },
            "central_bank": {
                "active": self.cb_active,
                "trigger_reason": self.cb_trigger_reason,
                "strategy": self.cb_strategy,
                "strategy_label": TAYLOR_STRATEGIES.get(self.cb_strategy, {}).get("label", self.cb_strategy),
                "phi_pi": round(self.phi_pi, 2),
                "phi_x": round(self.phi_x, 2),
                "pi_target_pct": round(self.pi_target * 100.0, 2),
                "nominal_rate_pct": round(self.nominal_rate_i * 100.0, 2),
                "real_rate_pct": round(self.real_rate_r * 100.0, 2),
                "natural_rate_pct": round(self.natural_rate_rn * 100.0, 2),
                "output_gap_pct": round(self.output_gap_x * 100.0, 2),
                "nk_inflation_pct": round(self.nk_inflation_pi * 100.0, 2),
                "banking_panic": self.banking_panic_flag,
            },
            "fx": {
                "currency_code": self.currency_code,
                "fx_rate": round(self.fx_rate, 4),
                "fx_change_pct": round(self.fx_change_pct, 2),
                "regime": self.fx_regime,
            },
            "cpi": round(self.cpi_headline, 1),
            "cpi_base_year": self.cpi_base_year,
            "cpi_chain_factor": round(self.cpi_chain_factor, 4),
            "inflation_pct": round(self.inflation_pct, 2),
            "unlocked_sector_count": len(self.unlocked_sectors),
            "sector_gdps": {k: round(v, 3) for k, v in self.sector_gdps.items()},
            "composite_utility": round(self.composite_utility, 3),
            "points": self.history[-75:],
        }


# =============================================================================
# 3. Master Microfounded Macro, Monetary, FX, & Comparative-Advantage Engine
# =============================================================================

class MacroEconomyEngine:
    """
    Deterministic, torch-free, zero-LLM macroeconomic & monetary orchestrator.
    Enforces strictly concave maximization objectives and strictly convex costs.
    """

    # Steady-state calibrated deep parameters
    ALPHA: float = 0.36          # Capital income share (strictly concave 0 < alpha < 1)
    DELTA: float = 0.06          # Physical capital depreciation rate
    BETA: float = 0.96           # Household subjective discount factor
    R_DISC_MIN: float = 0.015    # 1.5% endogenous discount rate lower bound
    R_DISC_MAX: float = 0.28     # 28.0% endogenous discount rate upper bound
    NK_KAPPA: float = 0.18       # NKPC output-gap slope (Calvo sticky pricing)

    def __init__(self, seed: int = 42):
        self.seed = seed
        self.rng = np.random.default_rng(seed + 4242)

        # Class Utility Profiles (modifiable via Sandbox utility interventions)
        self.class_profiles: dict[str, dict[str, Any]] = {
            k: {**v, "cat_weights": dict(v["cat_weights"])}
            for k, v in DEFAULT_CLASS_PROFILES.items()
        }

        # Per-settlement microfounded macro/monetary states
        self.settlements: dict[str, SettlementMacroState] = {}
        self.trade_graph = nx.DiGraph()
        self.recent_arbitrage_flows: list[dict[str, Any]] = []
        self.total_settlement_trade_volume: float = 0.0

        # Planetary Monetary Union / One-World Currency state
        self.monetary_union_active: bool = False
        self.monetary_union_currency: str = "QMU"
        self.monetary_union_formed_year: float | None = None
        self.union_cb_strategy: str = "dual_mandate"
        self.union_phi_pi: float = 1.55
        self.union_phi_x: float = 0.45
        self.union_nominal_rate_i: float = 0.035
        self.union_real_rate_r: float = 0.015
        self.union_natural_rate_rn: float = 0.025
        self.union_inflation_pi: float = 0.02
        self.union_output_gap_x: float = 0.0

        # Planetary Aggregates
        self.planet_expenditure: dict[str, float] = {"C": 0.0, "I": 0.0, "G": 0.0, "X": 0.0, "M": 0.0, "NX": 0.0}
        self.planet_sector_gdps: dict[str, float] = {s["id"]: 0.0 for s in SECTORS_16}
        self.planet_unlocked_sectors: list[str] = ["agriculture", "ind_mining", "ind_utilities", "ind_construction"]
        self.planet_category_prices: dict[str, float] = {c["id"]: c["init_price"] for c in CPI_CATEGORIES_13}
        self.planet_category_weights: dict[str, float] = {}
        self.planet_cpi_headline: float = 100.0
        self.planet_cpi_chain_factor: float = 1.0
        self.planet_cpi_prev_chained: float = 100.0
        self.planet_cpi_base_year: int = 0
        self.planet_inflation_pct: float = 0.0
        self.planet_avg_nominal_rate_pct: float = 3.5
        self.planet_discount_rate: float = 0.05
        self.planet_endog_a: float = 1.0
        self.planet_mpl_wage: float = 1.0
        self.planet_r_minus_g: float = 0.0
        self.planet_capital_r: float = 0.04
        self.planet_growth_g: float = 0.02
        self.planet_debt_to_gdp: float = 0.0
        self.planet_education: float = 0.12
        self.planet_composite_utility: float = 0.0
        self.planet_gdp_per_capita: float = 1.0

        # Scheduling & throttling
        self._last_rebase_century: int = 0
        self._last_trade_year: float = -10.0
        self._last_hist_year: float = -10.0
        self.planet_rate_history: list[dict[str, float]] = []
        self._logged_events: set[str] = set()
        self.live_equations: list[dict[str, Any]] = []

        self._recompute_category_weights(self.planet_unlocked_sectors)

    # -------------------------------------------------------------------------
    # Concave Utility & Convex Cost Helpers (Unique Global Optima Discipline)
    # -------------------------------------------------------------------------

    @staticmethod
    def crra_utility(c: float, sigma: float) -> float:
        """Strictly concave CRRA utility u(c) = (c^(1-sigma) - 1)/(1-sigma) or ln(c)."""
        c_pos = max(1e-4, float(c))
        if abs(sigma - 1.0) < 1e-3:
            return float(math.log(c_pos))
        return float((math.pow(c_pos, 1.0 - sigma) - 1.0) / (1.0 - sigma))

    @staticmethod
    def convex_labor_disutility(hours: float, chi: float, varphi: float) -> float:
        """Strictly convex disutility of work v(L) = chi * L^(1+varphi)/(1+varphi)."""
        h_pos = max(0.01, float(hours))
        return float(chi * math.pow(h_pos, 1.0 + varphi) / (1.0 + varphi))

    @staticmethod
    def compute_bounded_discount_rate(
        psi: float,
        light_lag_min: float,
        debt_to_gdp: float,
        pol_risk: float,
        r_base: float = 0.025,
    ) -> float:
        """
        Soft-bounded endogenous discount rate:
          - Ideal operating band: [1.5%, 28.0%] (R_DISC_MIN .. R_DISC_MAX)
          - Under extreme distress (defaults, hyper-leverage, high psi) or
            ultra-low-risk post-scarcity regimes, smoothly breaches the ideal
            band via tanh saturation (hard numerical safety envelope [0.5%, 42%]).
        """
        phi_psi = 0.075
        phi_tau = 0.0012
        phi_debt = 0.045
        phi_pol = 0.055
        debt_term = phi_debt * max(0.0, debt_to_gdp) + 0.028 * (max(0.0, debt_to_gdp) ** 2)
        raw = r_base + phi_psi * max(0.0, psi) + phi_tau * max(0.0, light_lag_min) + debt_term + phi_pol * max(0.0, pol_risk)
        if raw > MacroEconomyEngine.R_DISC_MAX:
            excess = raw - MacroEconomyEngine.R_DISC_MAX
            return float(MacroEconomyEngine.R_DISC_MAX + 0.14 * math.tanh(excess / 0.14))
        if raw < MacroEconomyEngine.R_DISC_MIN:
            deficit = MacroEconomyEngine.R_DISC_MIN - raw
            return float(MacroEconomyEngine.R_DISC_MIN - 0.010 * math.tanh(deficit / 0.020))
        return float(raw)

    def _recompute_category_weights(self, unlocked_sectors: list[str]) -> dict[str, float]:
        """Derives 13 CPI category weights from heterogeneous class utility functions + unlocked production."""
        unlocked_set = set(unlocked_sectors)
        raw_w: dict[str, float] = {c["id"]: 0.0 for c in CPI_CATEGORIES_13}
        total_pop_sh = sum(p["pop_share"] for p in self.class_profiles.values()) or 1.0

        for prof in self.class_profiles.values():
            ps = prof["pop_share"] / total_pop_sh
            for c in CPI_CATEGORIES_13:
                cid = c["id"]
                base_u_w = prof["cat_weights"].get(cid, 0.05)
                # Production-function availability scales non-essential categories until sector unlocks
                prod_avail = 1.0 if c["sector"] in unlocked_set else 0.18
                raw_w[cid] += ps * base_u_w * prod_avail

        tot = sum(raw_w.values()) or 1.0
        norm_w = {cid: v / tot for cid, v in raw_w.items()}
        self.planet_category_weights = norm_w
        return norm_w

    def _ensure_settlement(
        self,
        sid: str,
        name: str,
        body_id: str,
        body_name: str,
        state_id: int,
        population: float,
        lon: float = 0.5,
        lat: float = 0.0,
        metal_rich: float = 0.5,
        vol_rich: float = 0.5,
    ) -> SettlementMacroState:
        if sid in self.settlements:
            return self.settlements[sid]

        # Deterministic per-settlement heterogeneity (elite prudence, currency code, endowments, CB strategy)
        h = abs(hash((self.seed, sid))) % 100000
        local_rng = np.random.default_rng(self.seed + h)

        prefix = "".join(ch for ch in name.upper() if ch.isalpha())[:3] or "SET"
        code = f"{prefix}{h % 10}" if not self.monetary_union_active else self.monetary_union_currency

        # Heterogeneous elite fiscal prudence: ~22% of elites are fiscally reckless (< 0.35), ~78% moderate/prudent
        if local_rng.random() < 0.22:
            prudence = float(local_rng.uniform(0.16, 0.34))
        else:
            prudence = float(local_rng.uniform(0.45, 0.92))

        strat_keys = list(TAYLOR_STRATEGIES.keys())
        strat = strat_keys[h % len(strat_keys)]
        st_cfg = TAYLOR_STRATEGIES[strat]

        # Distinct local resource endowments for Ricardian comparative advantage & organic settlement differentiation
        endow = {
            "agri": float(np.clip(0.55 + 0.55 * math.cos(lat * 1.6) + local_rng.uniform(-0.22, 0.25), 0.15, 1.45)) if body_id == "homeworld" else float(np.clip(0.25 + 0.55 * vol_rich, 0.15, 1.1)),
            "mining": float(np.clip(0.45 + 0.85 * metal_rich + local_rng.uniform(-0.20, 0.30), 0.20, 1.60)),
            "mfg": float(np.clip(0.55 + 0.45 * math.sin(lon * 6.283) + local_rng.uniform(-0.18, 0.28), 0.25, 1.45)),
            "services": float(np.clip(0.60 + local_rng.uniform(-0.22, 0.35), 0.30, 1.50)),
        }

        s = SettlementMacroState(
            settlement_id=sid,
            name=name,
            body_id=body_id,
            body_name=body_name,
            state_id=state_id,
            currency_code=code,
            population=max(1.0, float(population)),
            capital_k=max(0.01, float(population) * 0.0025),
            elite_prudence=prudence,
            cb_strategy=strat,
            phi_pi=st_cfg["phi_pi"],
            phi_x=st_cfg["phi_x"],
            pi_target=st_cfg["pi_target"],
            fx_rate=float(local_rng.uniform(0.88, 1.14)) if not self.monetary_union_active else 1.0,
            prev_fx_rate=1.0,
            fx_regime="monetary_union" if self.monetary_union_active else "floating",
            cpi_base_year=self.planet_cpi_base_year,
            cpi_chain_factor=self.planet_cpi_chain_factor,
            category_prices={c["id"]: c["init_price"] for c in CPI_CATEGORIES_13},
            category_weights=dict(self.planet_category_weights),
            sector_gdps={sec["id"]: 0.0 for sec in SECTORS_16},
            unlocked_sectors=["agriculture", "ind_mining", "ind_utilities", "ind_construction"],
            resource_endowment=endow,
        )
        s.prev_fx_rate = s.fx_rate
        self.settlements[sid] = s
        return s

    # -------------------------------------------------------------------------
    # Sandbox Interventions (Utility-as-Behavior, Banking Panic, Monetary Union)
    # -------------------------------------------------------------------------

    def shift_class_utility(self, mode: str) -> str:
        """Sandbox intervention directly modifying agent class utility preferences."""
        if mode == "commons":
            self.class_profiles["subsistence_commons"]["pop_share"] = min(0.65, self.class_profiles["subsistence_commons"]["pop_share"] + 0.10)
            self.class_profiles["subsistence_commons"]["chi_leisure"] = min(1.80, self.class_profiles["subsistence_commons"]["chi_leisure"] + 0.18)
            self.class_profiles["capitalist_syndicate"]["greed"] = max(0.35, self.class_profiles["capitalist_syndicate"]["greed"] - 0.15)
            self.class_profiles["capitalist_syndicate"]["pop_share"] = max(0.05, self.class_profiles["capitalist_syndicate"]["pop_share"] - 0.05)
            return "UTILITY SHIFT (Commons Sufficiency): Households shifted toward 'produce what I need' leisure & ecological conservation."
        elif mode == "syndicate":
            self.class_profiles["capitalist_syndicate"]["pop_share"] = min(0.32, self.class_profiles["capitalist_syndicate"]["pop_share"] + 0.08)
            self.class_profiles["capitalist_syndicate"]["greed"] = min(1.35, self.class_profiles["capitalist_syndicate"]["greed"] + 0.18)
            self.class_profiles["subsistence_commons"]["chi_leisure"] = max(0.60, self.class_profiles["subsistence_commons"]["chi_leisure"] - 0.15)
            return "UTILITY SHIFT (Syndicate Accumulation): Agent preferences tilted toward high consumption, financial services & capital accumulation."
        return "Utility preferences adjusted."

    def trigger_banking_panic(self, year: float) -> str:
        """Triggers a systemic banking panic in the largest non-CB (or largest indebted) settlement."""
        if not self.settlements:
            return "No settlements available for banking panic."
        cands = sorted(self.settlements.values(), key=lambda x: (not x.cb_active, x.debt_to_gdp, x.gdp_real), reverse=True)
        target = cands[0]
        target.banking_panic_flag = True
        target.sovereign_debt += max(0.05, target.gdp_real * 0.18)
        if not target.cb_active:
            target.cb_active = True
            target.cb_trigger_reason = "banking_panic"
            target.cb_strategy = "crisis_stabilizer"
            cfg = TAYLOR_STRATEGIES["crisis_stabilizer"]
            target.phi_pi, target.phi_x, target.pi_target = cfg["phi_pi"], cfg["phi_x"], cfg["pi_target"]
        return f"SYSTEMIC BANKING PANIC in {target.name} (Yr {year:.1f}): Credit freeze triggered emergent Central Bank lender-of-last-resort!"

    def activate_monetary_union(self, year: float, reason: str = "Monetary Union Compact") -> str:
        if self.monetary_union_active:
            return f"Planetary Monetary Union ({self.monetary_union_currency}) is already active."
        self.monetary_union_active = True
        self.monetary_union_formed_year = round(year, 1)
        for s in self.settlements.values():
            s.currency_code = self.monetary_union_currency
            s.fx_rate = 1.0
            s.prev_fx_rate = 1.0
            s.fx_change_pct = 0.0
            s.fx_regime = "monetary_union"
            s.cb_active = True
            s.cb_trigger_reason = "monetary_union"
        return f"MONETARY UNION ESTABLISHED ({reason}, Yr {year:.1f}): All settlements unified under single currency {self.monetary_union_currency} and Central Bank."

    # -------------------------------------------------------------------------
    # Sparse `linprog` Settlement-to-Settlement Comparative-Advantage Arbitrage
    # -------------------------------------------------------------------------

    def _solve_settlement_arbitrage_lp(
        self,
        active_list: list[SettlementMacroState],
        solar_system: Any,
        space_economy: Any,
    ) -> None:
        """
        Builds a sparse settlement trade graph (top-3 nearest neighbors + hubs)
        and solves `scipy.optimize.linprog` for Ricardian comparative-advantage
        arbitrage net of floating FX and convex transport costs.
        """
        self.trade_graph.clear()
        self.recent_arbitrage_flows = []
        n = len(active_list)
        if n < 2:
            for s in active_list:
                s.X, s.M, s.NX = 0.0, 0.0, 0.0
            self.total_settlement_trade_volume = 0.0
            return

        # Limit active LP participants to top 16 settlements by GDP for O(1) ms speed
        participants = sorted(active_list, key=lambda x: x.gdp_real, reverse=True)[:16]
        for s in active_list:
            s.X, s.M, s.NX = 0.0, 0.0, 0.0

        # Build sparse directed edge list (each node -> top 3 complementary partners + orbital hub)
        edges: list[tuple[SettlementMacroState, SettlementMacroState, str, float, float]] = []
        bundles = ("agri", "mining", "mfg", "services")
        launch_cost = float(getattr(getattr(space_economy, "launch", None), "shadow_launch_cost_usd_per_ton", 2e6))
        inter_body_wedge = float(np.clip(0.08 + 0.14 * (launch_cost / 2_000_000.0) ** 0.35, 0.05, 0.45))

        for s in participants:
            self.trade_graph.add_node(s.settlement_id, name=s.name, body=s.body_id, fx=s.fx_rate)
            # Compute Ricardian comparative advantage ratio = local_endow / mean_local_endow
            mean_e = sum(s.resource_endowment.values()) / max(1, len(s.resource_endowment))
            s.comp_adv_bundle = {b: round(s.resource_endowment.get(b, 0.5) / max(0.1, mean_e), 3) for b in bundles}

        for i, src in enumerate(participants):
            # Pick best specialty bundle of src (highest Ricardian comparative advantage)
            best_b = max(bundles, key=lambda b: src.comp_adv_bundle.get(b, 1.0))
            # Pick top-3 destinations with lowest comparative advantage in `best_b` (highest arbitrage spread)
            scored_dsts = []
            for j, dst in enumerate(participants):
                if i == j:
                    continue
                ca_spread = src.comp_adv_bundle.get(best_b, 1.0) - dst.comp_adv_bundle.get(best_b, 1.0)
                # Real exchange rate price signal: weaker src FX (higher fx_rate) + higher dst CPI boosts export profit
                fx_real_spread = (dst.cpi_headline / max(20.0, src.cpi_headline)) * (src.fx_rate / max(0.1, dst.fx_rate)) - 1.0
                transport_cost = 0.04 if src.body_id == dst.body_id else inter_body_wedge
                # Strictly convex transport/distance friction penalty
                net_margin = 0.45 * ca_spread + 0.35 * fx_real_spread - (transport_cost + 0.25 * transport_cost * transport_cost)
                if net_margin > 0.02:
                    scored_dsts.append((net_margin, dst, transport_cost))
            scored_dsts.sort(key=lambda t: t[0], reverse=True)
            for net_margin, dst, t_cost in scored_dsts[:3]:
                cap = min(src.gdp_real * 0.22, dst.gdp_real * 0.24)
                if cap > 1e-4:
                    edges.append((src, dst, best_b, net_margin, cap))

        if not edges:
            self.total_settlement_trade_volume = 0.0
            return

        # Solve SciPy HiGHS LP: Maximize sum(net_margin_e * flow_e) subject to export & import capacity caps
        m_edges = len(edges)
        c_obj = np.array([-e[3] for e in edges], dtype=np.float64)
        idx_by_id = {s.settlement_id: idx for idx, s in enumerate(participants)}
        n_p = len(participants)

        A_ub = np.zeros((2 * n_p, m_edges), dtype=np.float64)
        b_ub = np.zeros(2 * n_p, dtype=np.float64)
        for p_idx, p in enumerate(participants):
            b_ub[p_idx] = max(1e-4, p.gdp_real * 0.34)          # Max total exports
            b_ub[n_p + p_idx] = max(1e-4, p.gdp_real * 0.34)    # Max total imports

        bounds = []
        for e_idx, (src, dst, _, _, cap) in enumerate(edges):
            A_ub[idx_by_id[src.settlement_id], e_idx] = 1.0
            A_ub[n_p + idx_by_id[dst.settlement_id], e_idx] = 1.0
            bounds.append((0.0, cap))

        res = linprog(c_obj, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
        flows = res.x if (res.success and res.x is not None) else np.zeros(m_edges)

        tot_vol = 0.0
        for e_idx, (src, dst, bundle, margin, _) in enumerate(edges):
            fl = float(flows[e_idx])
            if fl <= 1e-4:
                continue
            src.X += fl
            dst.M += fl
            tot_vol += fl
            self.trade_graph.add_edge(
                src.settlement_id, dst.settlement_id,
                bundle=bundle, volume=round(fl, 3), margin=round(margin, 3),
            )
            self.recent_arbitrage_flows.append({
                "origin": src.name,
                "dest": dst.name,
                "bundle": bundle,
                "volume": round(fl, 3),
                "margin_pct": round(margin * 100.0, 1),
                "fx_pair": f"{src.currency_code}/{dst.currency_code}",
            })

        for s in participants:
            s.NX = s.X - s.M
        self.recent_arbitrage_flows.sort(key=lambda r: r["volume"], reverse=True)
        self.recent_arbitrage_flows = self.recent_arbitrage_flows[:18]
        self.total_settlement_trade_volume = round(tot_vol, 3)

    # -------------------------------------------------------------------------
    # Master Tick Step
    # -------------------------------------------------------------------------

    def step(
        self,
        dt: float,
        year: float,
        world: Any,
        atmosphere: Any,
        sdt: Any,
        tech: Any,
        era: Any,
        solar_system: Any,
        celss: Any,
        institutions: Any,
        orgs_geniuses: Any,
        space_economy: Any,
        fast_skip: bool = False,
        one_world_gov_active: bool = False,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if dt <= 0:
            return events

        unlocked_tech = set(tech.unlocked)
        era_idx = int(getattr(era, "era_index", 0))
        t_lvl = float(tech.total_tech_level)
        hab = float(atmosphere.habitability)
        psi_global = float(sdt.psi)

        # Auto-form Monetary Union if One-World Government emerges
        if one_world_gov_active and not self.monetary_union_active:
            msg = self.activate_monetary_union(year, reason="One-World Government Charter")
            events.append({"type": "economy", "severity": "major", "causes": ["constitutional_moment"], "msg": msg})

        # Genius breakthroughs across all fields directly boost Tech/Variety productivity!
        genius_count = len(getattr(orgs_geniuses, "geniuses", [])) if orgs_geniuses else 0
        econ_genius_count = sum(
            1 for g in (getattr(orgs_geniuses, "geniuses", []) if orgs_geniuses else [])
            if getattr(g, "domain", "") in ("political_economist", "macroeconomist")
        )
        genius_variety_boost = 1.0 + 0.14 * genius_count + 0.18 * econ_genius_count

        # 1. Gather all active dry settlements across Qamar & Off-World Colonies
        state_by_id = {s.id: s for s in world.states}
        active_settlements: list[SettlementMacroState] = []

        for c in world.cities:
            if getattr(c, "abandoned", False):
                continue
            sid = f"hamdi-{c.id}"
            st = state_by_id.get(c.state_id)
            s_obj = self._ensure_settlement(
                sid=sid, name=c.name, body_id="homeworld", body_name="Qamar",
                state_id=c.state_id, population=max(1.0, c.population),
                lon=getattr(c, "lon", 0.5), lat=getattr(c, "lat", 0.0),
                metal_rich=0.65, vol_rich=0.70,
            )
            s_obj.population = max(1.0, float(c.population))
            s_obj._dev_local = float(c.development)
            s_obj._psi_local = float(st.instability) if st else psi_global
            s_obj._tau_local = 0.0
            s_obj._eroi_src = float(max(2.5, 4.5 + 3.2 * t_lvl + (4.0 if "fusion" in unlocked_tech else 0.0)))
            active_settlements.append(s_obj)

        for bid, col in solar_system.colonies.items():
            body = solar_system.bodies.get(bid)
            hab_obj = celss.habitats.get(bid) if celss else None
            tau_b = float(solar_system.get_light_lag_to_home(bid)) if hasattr(solar_system, "get_light_lag_to_home") else 1.0
            for cs in (col.settlements or []):
                s_obj = self._ensure_settlement(
                    sid=cs["id"], name=cs["name"], body_id=bid,
                    body_name=body.name if body else bid,
                    state_id=int(getattr(col, "sponsor_polity_id", 0)),
                    population=max(1.0, float(cs.get("population", 100))),
                    lon=float(cs.get("lon", 0.5)), lat=float(cs.get("lat", 0.0)),
                    metal_rich=float(body.metal_richness) if body else 0.5,
                    vol_rich=float(body.volatile_richness) if body else 0.5,
                )
                s_obj.population = max(1.0, float(cs.get("population", 100)))
                s_obj._dev_local = float(cs.get("development", col.infrastructure_level))
                s_obj._psi_local = float(col.local_instability)
                s_obj._tau_local = tau_b
                s_obj._eroi_src = float(hab_obj.eroi) if hab_obj else 4.0
                active_settlements.append(s_obj)

        # 2. Check 100-Year CPI Rebasing (Year 100, 200, ...) with continuous cpi_chain_factor
        cur_century = int(year // 100.0)
        do_rebase = cur_century > self._last_rebase_century
        if do_rebase:
            self._last_rebase_century = cur_century
            self.planet_cpi_base_year = cur_century * 100
            rebase_div = max(1e-3, self.planet_cpi_headline / 100.0)
            self.planet_cpi_chain_factor *= rebase_div
            for cid in self.planet_category_prices:
                self.planet_category_prices[cid] = 100.0
            self.planet_cpi_headline = 100.0

        # Compute creditor lending appetite from global net savings (bounds sovereign debt limits)
        avg_savings_appetite = float(np.clip(0.55 + 0.45 * max(0.0, 1.0 - psi_global) + 0.15 * min(1.0, t_lvl / 3.0), 0.35, 1.45))

        # Chokepoint monopoly markup (Situation 1: first-degree price discrimination vs Situation 2: One-World regulation)
        choke_idx = float(getattr(space_economy, "chokepoint_monopoly_index", 0.08))
        choke_reg = getattr(space_economy, "chokepoint_regime", "unregulated_first_degree_pd")
        global_markup = 1.05 if choke_reg == "one_world_regulated" else (1.04 + 0.42 * choke_idx)

        # Global productivity frontier for Solow/Barro conditional convergence ("miracle growth")
        frontier_a = max([s.productivity_a for s in active_settlements] + [1.0])

        # 3. Step Each Settlement: Endogenous Productivity, 16-Sector GDP, Expenditure, Debt, CB/NK, FX, 13-CPI
        for s in active_settlements:
            dev = getattr(s, "_dev_local", 0.15)
            l_psi = getattr(s, "_psi_local", psi_global)
            tau = getattr(s, "_tau_local", 0.0)
            s.eroi_local = getattr(s, "_eroi_src", 4.5)

            # 3A. Progressive 16-Sector Unlock
            unlocked_s = []
            for sec in SECTORS_16:
                era_ok = era_idx >= sec["unlock_era"] or dev >= (0.14 * sec["unlock_era"])
                tech_ok = (sec["unlock_tech"] is None) or (sec["unlock_tech"] in unlocked_tech) or (dev >= 0.35 and sec["unlock_era"] <= 1)
                if era_ok and tech_ok:
                    unlocked_s.append(sec["id"])
            s.unlocked_sectors = unlocked_s
            s.category_weights = self._recompute_category_weights(unlocked_s)

            # 3A-bis. Optimal Population Density (rho*): agglomeration below rho*, crowding above
            base_area = 28.0 if s.body_id == "homeworld" else 12.0
            s.land_area_km2 = float(base_area * (1.0 + 4.0 * dev + 0.6 * math.log1p(max(0.0, s.population) / 5000.0)))
            s.pop_density = float(max(0.1, s.population / max(1.0, s.land_area_km2)))
            vertical_mult = 1.0 + (0.65 if "ind_construction" in unlocked_s else 0.0) + (0.85 if "srv_real_estate" in unlocked_s else 0.0)
            s.ideal_density = float(np.clip(350.0 * (1.0 + 3.2 * dev + 1.8 * t_lvl) * vertical_mult, 200.0, 28000.0))
            dens_ratio = s.pop_density / max(1.0, s.ideal_density)
            if dens_ratio <= 1.0:
                # Agglomeration boost approaching ideal density
                s.density_mult = float(0.94 + 0.16 * (dens_ratio ** 0.55))
                s.density_psi_drag = 0.0
            else:
                # Crowding drag above ideal density (raises stress & tempers productivity)
                over = math.log1p(dens_ratio - 1.0)
                s.density_mult = float(max(0.76, 1.10 - 0.13 * over))
                s.density_psi_drag = float(min(0.22, 0.06 * over))

            # 3B. Endogenous Productivity Beyond-TFP: EROI + Education + Tech/Variety + Convergence Catch-Up
            edu_target = float(np.clip(
                0.10 + 0.45 * min(1.0, t_lvl / 3.5) + (0.18 if "srv_education" in unlocked_s else 0.0) + 0.22 * dev,
                0.08, 1.25,
            ))
            s.education_index += (edu_target - s.education_index) * min(1.0, 0.12 * dt)
            s.variety_n = max(2.0, (len(unlocked_s) * 1.5 + 3.0 * t_lvl) * genius_variety_boost)

            eroi_factor = math.log1p(max(0.5, s.eroi_local)) / math.log(6.0)
            edu_factor = 0.65 + 0.95 * s.education_index
            variety_factor = math.pow(s.variety_n / 4.0, 1.0 - self.ALPHA)
            endow_mean = sum(s.resource_endowment.values()) / 4.0
            base_a = eroi_factor * edu_factor * variety_factor * (0.75 + 0.35 * endow_mean) * s.density_mult

            # Solow/Barro conditional convergence ("miracle growth" catch-up toward frontier)
            trade_open = float(np.clip((s.X + s.M) / max(1e-3, s.gdp_real), 0.0, 0.8))
            a_gap = max(0.0, (frontier_a - s.productivity_a) / max(0.5, frontier_a))
            absorb_cap = float(np.clip(0.25 + 0.55 * s.education_index + 0.40 * trade_open, 0.1, 1.0)) * max(0.2, 1.0 - 0.65 * min(1.2, l_psi))
            s.convergence_boost = float(0.28 * a_gap * absorb_cap)
            s.productivity_a = float(max(0.35, base_a * (1.0 + s.convergence_boost)))

            # 3C. Per-Capita Cobb-Douglas Production & Capital Accumulation
            # Calibrated work hours theta from intratemporal labor supply (concave utility vs convex disutility)
            avg_chi = sum(p["pop_share"] * p["chi_leisure"] for p in self.class_profiles.values())
            avg_phi = sum(p["pop_share"] * p["varphi"] for p in self.class_profiles.values())
            s.hours_theta = float(np.clip(0.33 * math.pow(max(0.4, s.mpl_real_wage) / max(0.3, avg_chi), 1.0 / (1.0 + avg_phi)), 0.18, 0.52))

            k_pc = max(1e-4, (s.capital_k * 1000.0) / max(1.0, s.population))  # k Cr per capita
            y_pc = s.productivity_a * math.pow(k_pc, self.ALPHA) * math.pow(s.hours_theta, 1.0 - self.ALPHA)
            y_pc *= max(0.35, 1.0 - 0.24 * min(1.2, l_psi))
            new_gdp = max(1e-4, (y_pc * s.population) / 1000.0)  # M Cr

            prev_gdp = max(1e-4, s.gdp_real)
            raw_g = (new_gdp - prev_gdp) / max(1e-4, prev_gdp * dt)
            s.gdp_growth_rate = float(np.clip(0.70 * s.gdp_growth_rate + 0.30 * raw_g, -0.25, 0.35))
            s.gdp_real = new_gdp
            s.gdp_per_capita = y_pc

            # 16-Sector Value-Added Decomposition
            sec_raw: dict[str, float] = {}
            for sec in SECTORS_16:
                sid_k = sec["id"]
                if sid_k not in unlocked_s:
                    sec_raw[sid_k] = 0.0
                    continue
                b_sh = sec["base_share"]
                if sec["group"] == "Agriculture":
                    w_sec = b_sh * s.resource_endowment["agri"] * (1.25 - 0.55 * dev)
                elif sec["group"] == "Industry":
                    w_sec = b_sh * (0.6 * s.resource_endowment["mining"] + 0.4 * s.resource_endowment["mfg"]) * (0.75 + 0.75 * dev)
                else:
                    w_sec = b_sh * s.resource_endowment["services"] * (0.55 + 1.25 * dev)
                sec_raw[sid_k] = max(0.0, w_sec)
            sec_tot = sum(sec_raw.values()) or 1.0
            s.sector_gdps = {k: (new_gdp * v / sec_tot) for k, v in sec_raw.items()}

            # 3D. Endogenous r vs g, Real Wage = MPL / mu, & Capital Accumulation
            s.markup_mu = global_markup if s.body_id != "homeworld" else (1.03 + 0.12 * choke_idx)
            mpk = self.ALPHA * (new_gdp / max(1e-4, s.capital_k))
            s.capital_return_r = float(np.clip(mpk - self.DELTA, -0.04, 0.30))
            s.r_minus_g = float(s.capital_return_r - s.gdp_growth_rate)  # Strictly endogenous!

            mpl = (1.0 - self.ALPHA) * y_pc / max(0.10, s.hours_theta)
            # Normalize MPL smoothly around 1.0 baseline scale for SDT coupling
            s.mpl_real_wage = float(np.clip((mpl / max(1.0, s.markup_mu)) * 0.42, 0.15, 3.80))

            # 3E. Soft-Bounded Endogenous Discount Rate & Sovereign Debt / Fiscal Deficits
            pol_risk = float(np.clip(0.35 * (l_psi + s.density_psi_drag) + 0.45 * (1.0 - s.elite_prudence) + (0.20 if s.in_debt_crisis else 0.0), 0.0, 1.2))
            s.discount_rate = self.compute_bounded_discount_rate(
                psi=l_psi + s.density_psi_drag, light_lag_min=tau, debt_to_gdp=s.debt_to_gdp, pol_risk=pol_risk,
            )
            if s.discount_rate > self.R_DISC_MAX:
                s.discount_band_status = "crisis_overshoot"
            elif s.discount_rate < self.R_DISC_MIN:
                s.discount_band_status = "below_ideal"
            else:
                s.discount_band_status = "ideal"

            eff_tax_rate = float(np.clip(0.10 + 0.18 * float(sdt.elite_tax) + 0.08 * dev, 0.08, 0.42))
            s.tax_revenue = new_gdp * eff_tax_rate
            # Emergent ABM elite fiscal behavior: prudent elites stay near revenue; reckless elites overspend!
            profligacy = max(0.0, 0.55 - s.elite_prudence) * 0.42
            welfare_spend = 0.08 + 0.24 * float(sdt.public_goods) + profligacy + 0.06 * l_psi
            desired_G = new_gdp * float(np.clip(welfare_spend, 0.08, 0.58))

            s.credit_limit_ratio = float(np.clip(avg_savings_appetite * (0.45 + 0.85 * s.elite_prudence), 0.30, 1.55))
            interest_payment = s.sovereign_debt * s.bond_yield
            s.fiscal_deficit = (desired_G + interest_payment) - s.tax_revenue

            # Check borrowing limit & emergent sovereign default
            projected_debt = max(0.0, s.sovereign_debt + s.fiscal_deficit * dt)
            if projected_debt / max(1e-4, new_gdp) > s.credit_limit_ratio:
                if s.elite_prudence < 0.38 and s.debt_to_gdp > 0.65:
                    # Sovereign debt crisis & clean haircut restructuring (prevents NaN blowup)
                    s.sovereign_debt = projected_debt * 0.52
                    s.default_count += 1
                    s.in_debt_crisis = True
                    s.banking_panic_flag = True
                    if s.fx_regime == "floating":
                        s.fx_rate = float(min(8.0, s.fx_rate * 1.12))  # Bounded depreciation
                        s.fx_regime = "pegged_restructured"
                    ev_key = f"default_{s.settlement_id}_{s.default_count}"
                    if ev_key not in self._logged_events:
                        self._logged_events.add(ev_key)
                        events.append({
                            "type": "economy", "severity": "critical", "causes": ["high_psi_crisis"],
                            "msg": f"SOVEREIGN DEBT DEFAULT in {s.name}: Reckless elite borrowing breached creditor cap ({s.credit_limit_ratio:.2f}x GDP); 48% debt haircut & currency restructuring enacted.",
                        })
                else:
                    # Fiscal consolidation to stay inside creditor lending appetite
                    max_def = max(0.0, (s.credit_limit_ratio * new_gdp - s.sovereign_debt) / max(0.1, dt))
                    s.fiscal_deficit = min(s.fiscal_deficit, max_def)
                    desired_G = max(new_gdp * 0.06, s.tax_revenue + s.fiscal_deficit - interest_payment)
                    s.sovereign_debt = max(0.0, s.sovereign_debt + s.fiscal_deficit * dt)
                    s.in_debt_crisis = False
            else:
                s.sovereign_debt = projected_debt
                s.in_debt_crisis = (s.sovereign_debt / max(1e-4, new_gdp)) > 0.85

            s.G = desired_G
            s.debt_to_gdp = float(s.sovereign_debt / max(1e-4, new_gdp))

            # Investment I from Euler savings rate (responds inversely to endogenous discount/real rate)
            # and Consumption C from Expenditure Identity Y = C + I + G + NX
            savings_rate = float(np.clip(0.26 - 0.55 * (s.discount_rate - 0.04) + 0.08 * s.elite_prudence, 0.08, 0.38))
            s.I = new_gdp * savings_rate
            s.C = max(new_gdp * 0.25, new_gdp - s.I - s.G - s.NX)
            # Re-balance expenditure so Y = C + I + G + NX holds identically
            resid = new_gdp - (s.C + s.I + s.G + s.NX)
            s.C = max(1e-4, s.C + resid)

            # Capital Accumulation: K_{t+1} = (1 - delta) K_t + I_t
            s.capital_k = max(0.01, s.capital_k * max(0.5, 1.0 - self.DELTA * dt) + s.I * dt)

            # 3F. Emergent Central Banking Triggers (Disaggregated Settlement-by-Settlement)
            if not s.cb_active and not self.monetary_union_active:
                if s.debt_to_gdp >= 0.14:
                    s.cb_active = True
                    s.cb_trigger_reason = "sovereign_debt"
                elif dev >= 0.26 and ("srv_finance_insurance" in unlocked_s or "mathematics" in unlocked_tech):
                    s.cb_active = True
                    s.cb_trigger_reason = "currency_standardization"
                elif s.banking_panic_flag or (l_psi >= 0.62 and s.debt_to_gdp >= 0.06):
                    s.cb_active = True
                    s.cb_trigger_reason = "banking_panic"
                if s.cb_active:
                    cb_key = f"cb_init_{s.settlement_id}"
                    if cb_key not in self._logged_events:
                        self._logged_events.add(cb_key)
                        events.append({
                            "type": "economy", "severity": "major", "causes": ["technological_research"],
                            "msg": f"EMERGENT CENTRAL BANK in {s.name} ({s.currency_code}): Established via {s.cb_trigger_reason.replace('_', ' ')} ({TAYLOR_STRATEGIES[s.cb_strategy]['label']} Taylor Rule).",
                        })

            # 3G. 3-Equation New Keynesian System (Dynamic IS, NKPC, Taylor Rule + Strict ZLB i_t >= 0)
            # Long-bond natural rate r_t^n anchored by endogenous growth + convex debt risk
            s.natural_rate_rn = float(np.clip(0.015 + 0.65 * max(-0.02, s.gdp_growth_rate) + 0.02 * s.debt_to_gdp, 0.005, 0.14))
            s.bond_yield = float(np.clip(s.natural_rate_rn + 0.045 * s.debt_to_gdp + 0.03 * (s.debt_to_gdp ** 2) + 0.04 * l_psi, 0.015, 0.28))

            if self.monetary_union_active:
                s.nominal_rate_i = self.union_nominal_rate_i
                s.real_rate_r = self.union_real_rate_r
            elif s.cb_active:
                avg_sigma = sum(p["pop_share"] * p["sigma"] for p in self.class_profiles.values())
                exp_pi = s.nk_inflation_pi
                exp_x = s.output_gap_x * 0.72
                # Dynamic IS Curve: x_t = E[x_{t+1}] - (1/sigma)*(r_t - r_t^n) + shock
                is_shock = 0.015 * (s.fiscal_deficit / max(1e-4, new_gdp)) - 0.02 * max(0.0, l_psi - 0.45)
                new_x = float(np.clip(exp_x - (1.0 / max(0.5, avg_sigma)) * (s.real_rate_r - s.natural_rate_rn) + is_shock, -0.18, 0.18))
                # NKPC: pi_t = beta * E[pi_{t+1}] + kappa * x_t + u_t (bounded to avoid divergence)
                cost_push = 0.012 * max(0.0, s.markup_mu - 1.05) + (0.04 if s.in_debt_crisis else 0.0)
                new_pi = float(np.clip(self.BETA * exp_pi + self.NK_KAPPA * new_x + cost_push, -0.10, 0.30))
                # Taylor Rule with STRICT Zero Lower Bound (i_t >= 0.0, no negative interest rates!)
                raw_i = s.natural_rate_rn + new_pi + (s.phi_pi - 1.0) * (new_pi - s.pi_target) + s.phi_x * new_x
                new_i = float(np.clip(raw_i, 0.0, 0.32))
                s.output_gap_x = new_x
                s.nk_inflation_pi = new_pi
                s.nominal_rate_i = new_i
                s.real_rate_r = new_i - new_pi
                s.banking_panic_flag = False
            else:
                # Pre-central-bank commodity/credit rate
                s.nominal_rate_i = float(np.clip(s.bond_yield, 0.0, 0.28))
                s.real_rate_r = s.nominal_rate_i - s.nk_inflation_pi

            # 3H. 13-Category Price-Driven Market Clearing (Walrasian excess-demand tatonnement)
            if do_rebase:
                s.cpi_base_year = self.planet_cpi_base_year
                s_div = max(1e-3, s.cpi_headline / 100.0)
                s.cpi_chain_factor *= s_div
                for cid in s.category_prices:
                    s.category_prices[cid] = 100.0
                s.cpi_headline = 100.0

            demand_scale = max(0.2, (s.C + 0.4 * s.G) / max(1e-4, new_gdp))
            for c in CPI_CATEGORIES_13:
                cid = c["id"]
                sec_id = c["sector"]
                cur_p = s.category_prices.get(cid, 100.0)
                # Demand share from class utility weights vs local supply share from 16-sector production
                d_val = s.category_weights.get(cid, 0.07) * demand_scale * (1.0 + 0.25 * s.output_gap_x)
                s_val = (s.sector_gdps.get(sec_id, 0.0) / max(1e-4, new_gdp)) + 0.04 * (s.M / max(1e-4, new_gdp))
                # Excess demand drives price smoothly; NK inflation anchors nominal drift
                excess = (d_val - s_val) / max(0.05, d_val + s_val)
                p_drift = (0.045 * excess + 0.35 * s.nk_inflation_pi) * min(2.0, dt)
                next_p = cur_p * math.exp(float(np.clip(p_drift, -0.14, 0.18)))
                s.category_prices[cid] = float(np.clip(next_p, 35.0, 420.0))

            new_cpi = sum(s.category_prices[c["id"]] * s.category_weights.get(c["id"], 1.0 / 13.0) for c in CPI_CATEGORIES_13)
            s.cpi_headline = round(float(new_cpi), 2)
            cur_chained = s.cpi_headline * s.cpi_chain_factor
            # Continuous inflation_pct across 100-year rebase boundaries!
            s.inflation_pct = round(
                float(np.clip(((cur_chained - s.cpi_prev_chained) / max(1e-3, s.cpi_prev_chained * dt)) * 100.0, -25.0, 40.0)),
                2,
            )
            s.cpi_prev_chained = cur_chained
            s.nominal_wage = float(s.mpl_real_wage * (cur_chained / 100.0))

            # 3I. Floating Exchange Rate Update (UIP + Inflation Differential + NX, bounded per tick)
            if not self.monetary_union_active:
                s.prev_fx_rate = s.fx_rate
                pi_diff = (s.inflation_pct / 100.0) - (self.planet_inflation_pct / 100.0)
                rate_diff = (self.planet_avg_nominal_rate_pct / 100.0) - s.nominal_rate_i
                nx_press = -0.35 * (s.NX / max(1e-4, new_gdp))
                fx_log_step = float(np.clip((0.35 * pi_diff + 0.25 * rate_diff + nx_press) * min(1.5, dt), -0.12, 0.12))
                s.fx_rate = float(np.clip(s.fx_rate * math.exp(fx_log_step), 0.20, 8.00))
                s.fx_change_pct = round(((s.fx_rate - s.prev_fx_rate) / max(1e-4, s.prev_fx_rate)) * 100.0, 2)
                if s.fx_regime == "pegged_restructured" and not s.in_debt_crisis:
                    s.fx_regime = "floating"

            # 3J. Composite Strictly-Concave Social Utility Evaluation
            c_pc = max(1e-3, (s.C * 1000.0) / max(1.0, s.population))
            u_sum = 0.0
            for prof in self.class_profiles.values():
                u_c = self.crra_utility(c_pc, prof["sigma"])
                v_l = self.convex_labor_disutility(s.hours_theta, prof["chi_leisure"], prof["varphi"])
                u_cls = u_c - v_l + prof["theta_hab"] * math.log(max(0.05, hab + 0.1)) - prof["theta_psi"] * l_psi
                u_sum += prof["pop_share"] * u_cls
            s.composite_utility = float(u_sum)

        # 4. Sparse Settlement-to-Settlement Comparative-Advantage LP Arbitrage
        # Runs EVERY tick in normal play; throttled to 10-year skips during fast_skip!
        should_run_trade = (not fast_skip) or ((year - self._last_trade_year) >= 10.0)
        if should_run_trade:
            self._last_trade_year = year
            self._solve_settlement_arbitrage_lp(active_settlements, solar_system, space_economy)

        # 5. Update Planetary Aggregates & Unified Monetary Union Central Bank (if active)
        tot_gdp = sum(s.gdp_real for s in active_settlements) or 1e-4
        tot_pop = sum(s.population for s in active_settlements) or 1.0
        self.planet_expenditure = {
            "C": round(sum(s.C for s in active_settlements), 3),
            "I": round(sum(s.I for s in active_settlements), 3),
            "G": round(sum(s.G for s in active_settlements), 3),
            "X": round(sum(s.X for s in active_settlements), 3),
            "M": round(sum(s.M for s in active_settlements), 3),
            "NX": round(sum(s.NX for s in active_settlements), 3),
        }
        self.planet_sector_gdps = {
            sec["id"]: round(sum(s.sector_gdps.get(sec["id"], 0.0) for s in active_settlements), 3)
            for sec in SECTORS_16
        }
        unlocked_union = set()
        for s in active_settlements:
            unlocked_union.update(s.unlocked_sectors)
        self.planet_unlocked_sectors = [sec["id"] for sec in SECTORS_16 if sec["id"] in unlocked_union]
        self._recompute_category_weights(self.planet_unlocked_sectors)

        # GDP-weighted planetary CPI, Endogenous Productivity, MPL Wage, Discount Rate, r vs g
        for c in CPI_CATEGORIES_13:
            cid = c["id"]
            self.planet_category_prices[cid] = round(
                sum(s.category_prices.get(cid, 100.0) * (s.gdp_real / tot_gdp) for s in active_settlements), 2
            )
        self.planet_cpi_headline = round(
            sum(self.planet_category_prices[c["id"]] * self.planet_category_weights.get(c["id"], 1.0 / 13.0) for c in CPI_CATEGORIES_13),
            2,
        )
        p_chained = self.planet_cpi_headline * self.planet_cpi_chain_factor
        self.planet_inflation_pct = round(
            float(np.clip(((p_chained - self.planet_cpi_prev_chained) / max(1e-3, self.planet_cpi_prev_chained * dt)) * 100.0, -25.0, 40.0)),
            2,
        )
        self.planet_cpi_prev_chained = p_chained

        self.planet_avg_nominal_rate_pct = round(sum(s.nominal_rate_i * (s.gdp_real / tot_gdp) for s in active_settlements) * 100.0, 2)
        self.planet_discount_rate = float(sum(s.discount_rate * (s.gdp_real / tot_gdp) for s in active_settlements))
        self.planet_endog_a = float(sum(s.productivity_a * (s.gdp_real / tot_gdp) for s in active_settlements))
        self.planet_mpl_wage = float(sum(s.mpl_real_wage * (s.population / tot_pop) for s in active_settlements))
        self.planet_capital_r = float(sum(s.capital_return_r * (s.gdp_real / tot_gdp) for s in active_settlements))
        self.planet_growth_g = float(sum(s.gdp_growth_rate * (s.gdp_real / tot_gdp) for s in active_settlements))
        self.planet_r_minus_g = float(self.planet_capital_r - self.planet_growth_g)
        self.planet_debt_to_gdp = float(sum(s.sovereign_debt for s in active_settlements) / tot_gdp)
        self.planet_education = float(sum(s.education_index * (s.population / tot_pop) for s in active_settlements))
        self.planet_composite_utility = float(sum(s.composite_utility * (s.population / tot_pop) for s in active_settlements))
        self.planet_gdp_per_capita = float((tot_gdp * 1000.0) / tot_pop)

        if self.monetary_union_active:
            self.union_natural_rate_rn = float(np.clip(0.015 + 0.60 * max(-0.02, self.planet_growth_g) + 0.02 * self.planet_debt_to_gdp, 0.005, 0.14))
            self.union_output_gap_x = float(sum(s.output_gap_x * (s.gdp_real / tot_gdp) for s in active_settlements))
            self.union_inflation_pi = float(np.clip(self.planet_inflation_pct / 100.0, -0.10, 0.30))
            raw_ui = self.union_natural_rate_rn + self.union_inflation_pi + (self.union_phi_pi - 1.0) * (self.union_inflation_pi - 0.025) + self.union_phi_x * self.union_output_gap_x
            self.union_nominal_rate_i = float(np.clip(raw_ui, 0.0, 0.32))  # Strict ZLB
            self.union_real_rate_r = self.union_nominal_rate_i - self.union_inflation_pi

        # 6. Record History for Inflation, Interest Rates, & GDP Charts
        if (year - self._last_hist_year) >= 2.0 or not self.planet_rate_history:
            self._last_hist_year = year
            yr_r = round(year, 1)
            self.planet_rate_history.append({
                "year": yr_r,
                "inflation_pct": self.planet_inflation_pct,
                "nominal_rate_pct": self.planet_avg_nominal_rate_pct,
                "discount_rate_pct": round(self.planet_discount_rate * 100.0, 2),
                "r_minus_g_pct": round(self.planet_r_minus_g * 100.0, 2),
            })
            if len(self.planet_rate_history) > 90:
                self.planet_rate_history.pop(0)
            for s in active_settlements:
                s.history.append({
                    "year": yr_r,
                    "gdp": round(s.gdp_real, 3),
                    "gdp_pc": round(s.gdp_per_capita, 3),
                    "cpi": s.cpi_headline,
                    "inflation_pct": s.inflation_pct,
                    "nominal_rate_pct": round(s.nominal_rate_i * 100.0, 2),
                    "fx_rate": round(s.fx_rate, 4),
                    "debt_to_gdp": round(s.debt_to_gdp, 3),
                })
                if len(s.history) > 80:
                    s.history.pop(0)

        # 7. Refresh Live Equations & Variables Inspector Snapshot
        self.live_equations = self.build_live_equations_snapshot(atmosphere, sdt, space_economy)
        return events

    def build_live_equations_snapshot(self, atmosphere: Any, sdt: Any, space_economy: Any) -> list[dict[str, Any]]:
        """Builds the live Equations & Variables Inspector payload for Tool & Sandbox."""
        tot_gdp = sum(self.planet_sector_gdps.values())
        launch_cost = getattr(getattr(space_economy, "launch", None), "shadow_launch_cost_usd_per_ton", 6_500_000.0)
        k_fac = getattr(space_economy, "cislunar_k_factor", 2.40)
        rad_mw = getattr(getattr(space_economy, "compute_heat", None), "radiator_capacity_mw", 0.0)
        comp_mw = getattr(getattr(space_economy, "compute_heat", None), "compute_thermal_load_mw", 0.0)
        choke = getattr(space_economy, "chokepoint_monopoly_index", 0.08)
        lead_s = max(self.settlements.values(), key=lambda s: s.gdp_real) if self.settlements else None

        return [
            {
                "id": "eq_prod",
                "title": "1. Per-Capita Cobb-Douglas Production (Strictly Concave)",
                "formula": "y_t = A_endog * k_t^alpha * theta_t^(1 - alpha)",
                "variables": {
                    "y_t (GDP/capita, k Cr)": round(self.planet_gdp_per_capita, 3),
                    "A_endog (Beyond-TFP)": round(self.planet_endog_a, 3),
                    "alpha (Capital Share)": self.ALPHA,
                    "k_t (Lead Capital/cap)": round((lead_s.capital_k * 1000.0 / max(1.0, lead_s.population)), 3) if lead_s else 0.0,
                    "theta_t (Work Hours)": round(lead_s.hours_theta, 3) if lead_s else 0.33,
                },
            },
            {
                "id": "eq_endog_a",
                "title": "2. Endogenous Productivity Beyond-TFP (EROI + Education + Variety)",
                "formula": "A_endog = f(EROI) * g(Edu) * (N_variety / 4)^(1 - alpha)",
                "variables": {
                    "A_endog": round(self.planet_endog_a, 3),
                    "EROI (Lead)": round(lead_s.eroi_local, 2) if lead_s else 4.5,
                    "Edu (Human Capital)": round(self.planet_education, 3),
                    "N_variety (Intermediate Varieties)": round(lead_s.variety_n, 2) if lead_s else 4.0,
                },
            },
            {
                "id": "eq_gdp_exp",
                "title": "3. Disaggregated Expenditure GDP Identity",
                "formula": "Y_t = C_t + I_t + G_t + (X_t - M_t)",
                "variables": {
                    "Y_t (Total GDP, M Cr)": round(tot_gdp, 3),
                    "C_t (Consumption)": self.planet_expenditure["C"],
                    "I_t (Investment)": self.planet_expenditure["I"],
                    "G_t (Gov Spending)": self.planet_expenditure["G"],
                    "X_t - M_t (Net Exports)": self.planet_expenditure["NX"],
                    "Debt / Y": round(self.planet_debt_to_gdp, 3),
                },
            },
            {
                "id": "eq_mpl_wage",
                "title": "4. Equilibrium Real Wage (Marginal Product of Labor / Markup)",
                "formula": "w_t = MPL_t / mu_t = ((1 - alpha) * Y_t / L_t) / mu_t ; W_nom = w_t * (P_chained / 100)",
                "variables": {
                    "w_t (MPL Real Wage)": round(self.planet_mpl_wage, 3),
                    "W_SDT (Turchin Real Wage)": round(float(sdt.W), 3),
                    "mu_t (Chokepoint Markup)": round(lead_s.markup_mu, 3) if lead_s else 1.04,
                    "P_t (13-Cat CPI)": self.planet_cpi_headline,
                    "cpi_chain_factor": round(self.planet_cpi_chain_factor, 4),
                    "Base Year": self.planet_cpi_base_year,
                },
            },
            {
                "id": "eq_r_disc",
                "title": "5. Bounded Endogenous Discount Rate (1.5% to 28%)",
                "formula": "r_disc = clip(r_base + phi_psi*psi + phi_tau*tau + phi_debt*(Debt/Y) + phi_pol*PolRisk, 1.5%, 28%)",
                "variables": {
                    "r_disc (%)": round(self.planet_discount_rate * 100.0, 2),
                    "psi (Stress)": round(float(sdt.psi), 3),
                    "Debt / Y": round(self.planet_debt_to_gdp, 3),
                    "r_t (Capital Return %)": round(self.planet_capital_r * 100.0, 2),
                    "g_t (Output Growth %)": round(self.planet_growth_g * 100.0, 2),
                    "r - g (Endogenous %)": round(self.planet_r_minus_g * 100.0, 2),
                },
            },
            {
                "id": "eq_nk_3eq",
                "title": "6. New Keynesian 3-Equation Monetary Block (Strict ZLB i_t >= 0)",
                "formula": "x_t = E[x] - (1/sigma)(r - r^n) ; pi_t = beta*E[pi] + kappa*x_t + u_t ; i_t = max(0, r^n + pi + (phi_pi-1)(pi-pi*) + phi_x*x)",
                "variables": {
                    "i_t (Avg Nominal Rate %)": self.planet_avg_nominal_rate_pct,
                    "pi_t (Inflation %/yr)": self.planet_inflation_pct,
                    "r_n (Lead Natural Rate %)": round(lead_s.natural_rate_rn * 100.0, 2) if lead_s else 2.5,
                    "x_t (Lead Output Gap %)": round(lead_s.output_gap_x * 100.0, 2) if lead_s else 0.0,
                    "Monetary Union Active": self.monetary_union_active,
                },
            },
            {
                "id": "eq_utility",
                "title": "7. Strictly Concave Class Utility / Convex Labor Disutility",
                "formula": "U_i = (c^(1-sigma)-1)/(1-sigma) - chi*L^(1+varphi)/(1+varphi) + theta_H*ln(Hab) - theta_psi*psi",
                "variables": {
                    "U_composite": round(self.planet_composite_utility, 3),
                    "Hab (Habitability)": round(float(atmosphere.habitability), 3),
                    "psi (PSI)": round(float(sdt.psi), 3),
                    "Commons Share": round(self.class_profiles["subsistence_commons"]["pop_share"], 2),
                    "Syndicate Greed": round(self.class_profiles["capitalist_syndicate"]["greed"], 2),
                },
            },
            {
                "id": "eq_space_econ",
                "title": "8. Gravity-Well Shadow Price, K-Factor, & Radiator Ceiling",
                "formula": "R = exp(dv / (Isp*g0)) ; K = C_ISRU / C_launch ; Q_compute <= eps*sigma*A*T^4",
                "variables": {
                    "Launch Shadow ($/t)": round(float(launch_cost), 0),
                    "Cis-Lunar K-Factor": round(float(k_fac), 3),
                    "Compute / Radiator (MW)": f"{round(float(comp_mw), 1)} / {round(float(rad_mw), 1)}",
                    "Chokepoint Index": round(float(choke), 3),
                    "LP Settlement Trade (M Cr)": self.total_settlement_trade_volume,
                },
            },
        ]

    def summary_dict(self) -> dict[str, Any]:
        s_list = sorted(self.settlements.values(), key=lambda x: x.gdp_real, reverse=True)
        return {
            "expenditure": dict(self.planet_expenditure),
            "sector_gdps": dict(self.planet_sector_gdps),
            "sectors_meta": SECTORS_16,
            "unlocked_sectors": list(self.planet_unlocked_sectors),
            "unlocked_sector_count": len(self.planet_unlocked_sectors),
            "cpi_categories_meta": CPI_CATEGORIES_13,
            "category_prices": dict(self.planet_category_prices),
            "category_weights": {k: round(v, 4) for k, v in self.planet_category_weights.items()},
            "planet_cpi": self.planet_cpi_headline,
            "cpi_base_year": self.planet_cpi_base_year,
            "cpi_chain_factor": round(self.planet_cpi_chain_factor, 4),
            "planet_inflation_pct": self.planet_inflation_pct,
            "planet_avg_nominal_rate_pct": self.planet_avg_nominal_rate_pct,
            "planet_discount_rate_pct": round(self.planet_discount_rate * 100.0, 2),
            "planet_endog_a": round(self.planet_endog_a, 3),
            "planet_mpl_wage": round(self.planet_mpl_wage, 3),
            "planet_capital_r_pct": round(self.planet_capital_r * 100.0, 2),
            "planet_growth_g_pct": round(self.planet_growth_g * 100.0, 2),
            "planet_r_minus_g_pct": round(self.planet_r_minus_g * 100.0, 2),
            "planet_debt_to_gdp": round(self.planet_debt_to_gdp, 3),
            "planet_education": round(self.planet_education, 3),
            "planet_gdp_per_capita": round(self.planet_gdp_per_capita, 3),
            "planet_composite_utility": round(self.planet_composite_utility, 3),
            "monetary_union": {
                "active": self.monetary_union_active,
                "currency_code": self.monetary_union_currency,
                "formed_year": self.monetary_union_formed_year,
                "strategy": self.union_cb_strategy,
                "phi_pi": self.union_phi_pi,
                "phi_x": self.union_phi_x,
                "nominal_rate_pct": round(self.union_nominal_rate_i * 100.0, 2),
                "real_rate_pct": round(self.union_real_rate_r * 100.0, 2),
                "natural_rate_pct": round(self.union_natural_rate_rn * 100.0, 2),
                "inflation_pct": round(self.union_inflation_pi * 100.0, 2),
                "output_gap_pct": round(self.union_output_gap_x * 100.0, 2),
            },
            "class_profiles": {
                k: {
                    "label": v["label"],
                    "pop_share": round(v["pop_share"], 2),
                    "sigma": round(v["sigma"], 2),
                    "chi_leisure": round(v["chi_leisure"], 2),
                    "greed": round(v["greed"], 2),
                }
                for k, v in self.class_profiles.items()
            },
            "arbitrage_flows": self.recent_arbitrage_flows,
            "total_settlement_trade_volume": self.total_settlement_trade_volume,
            "rate_history": self.planet_rate_history[-75:],
            "settlements": [s.to_dict() for s in s_list[:24]],
            "live_equations": self.live_equations,
        }
