"""
planet_sim/engine/cliodynamics.py
Mathematical implementation of Peter Turchin's Structural-Demographic Theory (SDT).
Coupled ordinary differential equations (ODEs) for:
1. Population Dynamics (N)
2. Elite Overproduction (E)
3. Real Wage & Immiseration (W)
4. State Fiscal Capacity (S)
5. Political Stress Index (psi / Instability)

References:
- Turchin, P. (2016). Ages of Discord: A Structural-Demographic Analysis of American History.
- Turchin, P. & Nefedov, S. (2009). Secular Cycles. Princeton University Press.
"""

from config import (
    SDT_R_MAX, SDT_W_0, SDT_BETA, SDT_ALPHA, SDT_MU, SDT_DELTA_E,
    SDT_E_0, SDT_GAMMA, SDT_ETA, SDT_RHO, SDT_SIGMA, SDT_EPSILON,
    SDT_S_0, SDT_LAMBDA_PSI, SDT_THETA_W, SDT_THETA_E, SDT_THETA_S,
    SDT_PSI_DECAY
)


class SDTEngine:
    """
    Executes Turchin's Structural-Demographic Theory differential equations
    for a polity or planetary civilization.
    """

    def __init__(self, n_init=1.0e6, e_init=1000.0, w_init=1.0, s_init=1.0, psi_init=0.08):
        self.N = float(n_init)       # Population
        self.E = float(e_init)       # Elite population
        self.W = float(w_init)       # Real wages (normalized to W_0)
        self.S = float(s_init)       # State fiscal health (normalized to S_0)
        self.psi = float(psi_init)   # Political Stress Index (0.0 to 1.0+)
        
        # Policy levers
        self.elite_tax = 0.12        # Tax rate on elite wealth extraction
        self.public_goods = 0.18     # State welfare & infrastructure spending
        
        # Phase-space history for orbits
        self.history_w_n = []        # (W, N)
        self.history_e_psi = []      # (E, psi)
        self.history_years = []

    def derivatives(
        self, N, E, W, S, psi, K, elite_tax, public_goods,
        pop_mult=1.0, elite_mult=1.0, habitability=0.5, k_growth_rate=0.0,
        resource_scarcity=0.0,
        education_level=0.12, urbanization=0.10, mpl_target_wage=None,
        debt_to_gdp=0.0,
    ):
        """
        Calculates dN/dt, dE/dt, dW/dt, dS/dt, dpsi/dt with biological growth
        ceilings, demographic transition (education + urbanization + income),
        MPL-anchored real wage, sealed-habitat CapEx drag, and smooth loops.
        """
        scarcity = max(0.0, min(1.0, float(resource_scarcity)))
        # 1. Population Dynamics (dN/dt) with Multi-Factor Demographic Transition
        # Wealth (W) is NOT the sole driver: high income + high education + high urbanization
        # in mature arcologies dampen Malthusian fertility so cycling is not overpredicted.
        w_ratio = max(0.05, W / SDT_W_0)
        wage_factor = (1.35 * w_ratio) / (0.60 + 0.55 * w_ratio)
        habitat_drag = 1.0 - 0.16 * max(0.0, 1.0 - float(habitability))
        resource_growth_damp = 1.0 - 0.45 * scarcity
        n_frac = min(1.18, N / max(1.0, K))
        edu_damp = 1.0 - 0.34 * max(0.0, min(1.0, float(education_level) - 0.25))
        urb_damp = 1.0 - 0.26 * max(0.0, min(1.0, float(urbanization) - 0.35))
        high_inc_damp = 1.0 - 0.18 * max(0.0, min(1.0, (W - 1.35) / 1.25))
        demog_transition = max(0.32, (1.0 - 0.22 * max(0.0, min(1.0, (n_frac - 0.65) / 0.35))) * edu_damp * urb_damp * high_inc_damp)
        r_eff = min(0.036, SDT_R_MAX * pop_mult * wage_factor * habitat_drag * resource_growth_damp * demog_transition)
        # Soft plateau: mild overshoot above K adjusts gradually instead of sharp sawtooth oscillation
        balance = (1.0 - n_frac) if n_frac <= 1.0 else (0.25 * (1.0 - n_frac))
        dn_dt = r_eff * N * balance
        actual_n_growth = (dn_dt / max(1.0, N))

        # 2. Elite Dynamics (dE/dt)
        e_baseline = max(2.0, 0.0085 * N)
        surplus = max(0.03, 1.0 - 0.55 * (W / SDT_W_0) + SDT_MU)
        upward_mobility = SDT_ALPHA * elite_mult * surplus * N
        elite_loss = SDT_DELTA_E * E + 0.020 * max(0.0, (E / e_baseline) - 1.35) * E
        de_dt = upward_mobility * (1.0 - 0.5 * elite_tax) - elite_loss

        # 3. Real Wage Dynamics (dW/dt) — anchored to Marginal Product of Labor (MPL / mu) when provided
        labor_tightness = SDT_GAMMA * (1.0 - (n_frac ** 0.75))
        wage_dilution = 0.16 * max(0.0, actual_n_growth - float(k_growth_rate)) * min(1.0, n_frac / 0.35)
        elite_predation = SDT_ETA * max(0.0, (E / e_baseline) - 1.0)
        diminishing_surplus = 0.035 * max(0.0, W - 1.25)
        capex_drag = 0.010 * max(0.0, 1.0 - float(habitability)) + 0.018 * scarcity
        wage_floor_pull = 0.045 * max(0.0, 1.00 - W) + 0.015 * public_goods
        mpl_anchor_pull = 0.0
        if mpl_target_wage is not None and mpl_target_wage > 0.05:
            mpl_anchor_pull = 0.12 * (float(mpl_target_wage) - W) / max(0.25, W)
        dw_dt = W * (labor_tightness - wage_dilution - elite_predation - diminishing_surplus - capex_drag + wage_floor_pull + mpl_anchor_pull)

        # 4. State Fiscal Health Dynamics (dS/dt) — coupled with macro sovereign debt-to-GDP stress
        pop_m = N / 1.0e6
        fiscal_scale = pop_m / (1.0 + pop_m / 40.0)
        economic_output = max(0.4, W * fiscal_scale)
        tax_revenue = (SDT_RHO * economic_output * (1.0 - elite_tax) +
                       0.02 * (E / e_baseline) * elite_tax)
        debt_drag = 0.08 * min(2.0, max(0.0, float(debt_to_gdp) - 0.55)) * max(0.2, S)
        spending = SDT_SIGMA * S + public_goods * fiscal_scale * 0.1 + debt_drag
        elite_patronage_burden = SDT_EPSILON * E * (SDT_E_0 / max(SDT_E_0, e_baseline))
        ds_dt = tax_revenue - spending - elite_patronage_burden

        # 5. Political Stress Index (dpsi/dt)
        # Popular immiseration (W < W_0), elite overproduction (E > e_baseline), state fiscal crisis (S < S_0)
        immiseration_stress = SDT_THETA_W * max(0.0, (SDT_W_0 / max(0.05, W)) - 1.0)
        elite_stress        = SDT_THETA_E * max(0.0, (E / e_baseline) - 1.0)
        state_stress        = SDT_THETA_S * max(0.0, (SDT_S_0 / max(0.05, S)) - 1.0)
        
        # Welfare spending directly mitigates immiseration stress
        welfare_relief = 0.8 * public_goods
        
        psi_accum = SDT_LAMBDA_PSI * max(0.0, (immiseration_stress + elite_stress + state_stress) - welfare_relief)
        psi_dissipation = SDT_PSI_DECAY * psi
        dpsi_dt = psi_accum - psi_dissipation

        return dn_dt, de_dt, dw_dt, ds_dt, dpsi_dt

    def step(
        self, dt, K, year=0.0, pop_mult=1.0, elite_mult=1.0,
        habitability=0.5, k_growth_rate=0.0, resource_scarcity=0.0,
        education_level=0.12, urbanization=0.10,
        mpl_target_wage=None, debt_to_gdp=0.0,
    ):
        """
        Integrates the SDT equations over dt using Euler-Heun integration.
        Checks for crisis thresholds and returns significant social events.
        """
        events = []
        
        # Clamp inputs
        elite_tax = max(0.0, min(1.0, self.elite_tax))
        public_goods = max(0.0, min(1.0, self.public_goods))
        
        # Step 1: Initial derivatives
        dn1, de1, dw1, ds1, dpsi1 = self.derivatives(
            self.N, self.E, self.W, self.S, self.psi,
            K, elite_tax, public_goods,
            pop_mult=pop_mult, elite_mult=elite_mult,
            habitability=habitability, k_growth_rate=k_growth_rate,
            resource_scarcity=resource_scarcity,
            education_level=education_level, urbanization=urbanization,
            mpl_target_wage=mpl_target_wage, debt_to_gdp=debt_to_gdp,
        )
        
        # Step 2: Predictor
        n_p   = max(2.0,   self.N + dn1 * dt)
        e_p   = max(1.0,   self.E + de1 * dt)
        w_p   = max(0.05,  self.W + dw1 * dt)
        s_p   = max(0.01,  self.S + ds1 * dt)
        psi_p = max(0.00,  min(1.5, self.psi + dpsi1 * dt))
        
        # Step 3: Corrector
        dn2, de2, dw2, ds2, dpsi2 = self.derivatives(
            n_p, e_p, w_p, s_p, psi_p,
            K, elite_tax, public_goods,
            pop_mult=pop_mult, elite_mult=elite_mult,
            habitability=habitability, k_growth_rate=k_growth_rate,
            resource_scarcity=resource_scarcity,
            education_level=education_level, urbanization=urbanization,
            mpl_target_wage=mpl_target_wage, debt_to_gdp=debt_to_gdp,
        )
        
        # Update state
        self.N   = max(2.0,  self.N + 0.5 * (dn1 + dn2) * dt)
        self.E   = max(1.0,  self.E + 0.5 * (de1 + de2) * dt)
        self.W   = max(0.05, min(3.0, self.W + 0.5 * (dw1 + dw2) * dt))
        self.S   = max(0.01, min(10.0, self.S + 0.5 * (ds1 + ds2) * dt))
        self.psi = max(0.00, min(1.5, self.psi + 0.5 * (dpsi1 + dpsi2) * dt))
        
        # Social crisis effects (severe disintegration > 0.92 causes demographic setbacks, not 99.99% extinction)
        if self.psi > 0.92:
            casualty_rate = min(0.03, 0.004 * (self.psi - 0.88) * dt)
            self.N = max(20.0, self.N * max(0.95, 1.0 - casualty_rate))
            self.E = max(2.0, self.E * max(0.90, 1.0 - 1.6 * casualty_rate))
            if len(self.history_years) % 15 == 0:
                events.append({
                    'type': 'crisis',
                    'severity': 'critical',
                    'msg': f"Structural Crisis! Political Stress Index peaked at {self.psi:.2f}. Civil unrest erupting."
                })
        elif self.psi > 0.55 and len(self.history_years) % 25 == 0:
            events.append({
                'type': 'warning',
                'severity': 'major',
                'msg': f"Societal friction rising (PSI: {self.psi:.2f}). Elite competition straining state institutions."
            })
            
        # Record history for phase-space plots (6-decimal M precision so 20 founders = 0.000020M)
        if len(self.history_years) == 0 or (year - self.history_years[-1]) >= 1.0:
            self.history_w_n.append((round(self.W, 4), round(self.N / 1.0e6, 6)))
            self.history_e_psi.append((round(self.E, 1), round(self.psi, 3)))
            self.history_years.append(round(year, 1))
            if len(self.history_w_n) > 200:
                self.history_w_n.pop(0)
                self.history_e_psi.pop(0)
                self.history_years.pop(0)
                
        return events
