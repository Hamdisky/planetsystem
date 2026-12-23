"""
planet_sim/engine/optimizer.py
Analytical equilibrium solver, automated slider recommendation engine,
and OmniaCore SLSQP constrained terraforming optimization.
"""

import math
import numpy as np
from scipy.optimize import minimize
from config import (
    SIGMA, SOLAR_CONST, GREENHOUSE_K, CO2_TO_PRESSURE, PRESSURE_BASE,
    ALBEDO_BARE, ALBEDO_ICE, ALBEDO_BIOMASS_K, TARGET_T, TARGET_P, TARGET_O2,
    AUTOPILOT_TARGET_H2O, E_BASELINE_RATIO,
)
from engine.physics import habitability_score, predict_temperature


def solve_closed_form_equilibrium(target_t=TARGET_T, target_p=TARGET_P, target_biomass=0.70):
    """
    Analytically inverts the planetary energy and barometric equations
    to determine the exact CO2 and orbital mirror position needed for equilibrium.
    """
    co2 = max(0.001, (target_p - PRESSURE_BASE) / CO2_TO_PRESSURE)
    gh_k = GREENHOUSE_K * math.sqrt(co2) + 12.0 * math.sqrt(0.05)
    t_bb_target = target_t - gh_k

    # Estimated surface albedo
    albedo = ALBEDO_ICE if target_t < 273.15 else max(0.18, ALBEDO_BARE - ALBEDO_BIOMASS_K * target_biomass)
    solar_base = SOLAR_CONST * (1.0 - albedo) / 4.0

    if t_bb_target <= 0 or solar_base <= 0:
        return {
            'co2': co2,
            'mirror': 0.0,
            'mirror_unclamped': 0.0,
            'albedo': albedo,
            'achieved_t': float('nan'),
            'achieved_p': PRESSURE_BASE + CO2_TO_PRESSURE * co2,
            'clamped': True,
            'note': "Unreachable thermal target."
        }

    required_fraction = (t_bb_target ** 4) * SIGMA / solar_base
    mir_raw = (1.0 - required_fraction) / 0.30
    mir = max(-1.0, min(1.0, mir_raw))
    achieved_t = predict_temperature(co2, albedo, mir, water_vapor=0.05)
    achieved_p = PRESSURE_BASE + CO2_TO_PRESSURE * co2
    achieved_hab = habitability_score(achieved_t, achieved_p, TARGET_O2, 0.65, target_biomass)

    return {
        'co2': round(co2, 4),
        'mirror': round(mir, 3),
        'mirror_unclamped': round(mir_raw, 3),
        'albedo': round(albedo, 3),
        'achieved_t': round(achieved_t, 2),
        'achieved_p': round(achieved_p, 2),
        'achieved_hab': round(achieved_hab * 100, 1),
        'clamped': abs(mir_raw - mir) > 0.001
    }


def compute_slider_recommendations(current_sliders, planet, sdt_engine, target_t=TARGET_T, target_p=TARGET_P):
    """
    Computes recommended slider values, deltas (Goal - Current), and analytical rationale.
    """
    target_co2 = max(0.001, (target_p - PRESSURE_BASE) / CO2_TO_PRESSURE)
    
    # 1. Greenhouse injection recommendation
    co2_gap = target_co2 - planet.co2
    if co2_gap <= 0.01:
        rec_gh = 0.0
    elif co2_gap > 0.20:
        rec_gh = 1.0
    else:
        rec_gh = co2_gap / 0.20

    # 2. Oxygen production recommendation
    o2_gap = TARGET_O2 - planet.oxygen
    if o2_gap <= 0.005:
        rec_ox = 0.0
    elif o2_gap > 0.10:
        rec_ox = 1.0
    else:
        rec_ox = o2_gap / 0.10

    # 3. Water release recommendation (coastal-safe target aligned with autopilot)
    wa_gap = AUTOPILOT_TARGET_H2O - planet.water_liquid
    if wa_gap <= 0.01:
        rec_wa = 0.0
    elif wa_gap > 0.20:
        rec_wa = 1.0
    else:
        rec_wa = wa_gap / 0.20

    # 4. Mirror setting recommendation for target T at current CO2 & albedo
    gh_k = GREENHOUSE_K * math.sqrt(planet.co2) + 12.0 * math.sqrt(planet.water_vapor)
    t_bb_needed = target_t - gh_k
    solar_base = SOLAR_CONST * (1.0 - planet.albedo) / 4.0
    if t_bb_needed > 0 and solar_base > 0:
        req = (t_bb_needed ** 4) * SIGMA / solar_base
        rec_mir = max(-1.0, min(1.0, (1.0 - req) / 0.30))
    else:
        rec_mir = 1.0

    # 5. Elite tax rate recommendation (uses canonical E_BASELINE_RATIO = 0.0085)
    e_baseline = max(2.0, E_BASELINE_RATIO * sdt_engine.N)
    e_ratio = sdt_engine.E / e_baseline
    if e_ratio > 1.20:
        rec_tax = min(0.60, sdt_engine.elite_tax + 0.10)
    elif e_ratio < 0.80:
        rec_tax = max(0.05, sdt_engine.elite_tax - 0.05)
    else:
        rec_tax = sdt_engine.elite_tax

    # 6. Public goods & welfare spending recommendation
    # Sets welfare high enough to counteract immiseration and elite stress
    immiseration = max(0.0, (1.0 / max(0.1, sdt_engine.W)) - 1.0)
    elite_stress = max(0.0, (sdt_engine.E / e_baseline) - 1.0)
    fiscal_stress = max(0.0, (1.0 / max(0.1, sdt_engine.S)) - 1.0)
    needed_welfare = (immiseration + elite_stress + fiscal_stress) * 0.12 + 0.05
    rec_welfare = min(0.50, max(0.10, needed_welfare))

    goals = {
        'gh': round(rec_gh, 3),
        'ox': round(rec_ox, 3),
        'wa': round(rec_wa, 3),
        'mir': round(rec_mir, 3),
        'tax': round(rec_tax, 3),
        'welfare': round(rec_welfare, 3)
    }

    deltas = {k: round(goals[k] - current_sliders.get(k, 0.0), 3) for k in goals}

    # Scientific rationale commentary
    if co2_gap > 0.40:
        rationale = f"Atmospheric pressure deficit: CO2 must rise by {co2_gap:.2f} atm before thermal equilibrium stabilizes."
    elif o2_gap > 0.10:
        rationale = f"Severe hypoxia: Oxygen at {planet.oxygen*100:.1f}%. Ramp oxygen production and expand biosphere."
    elif wa_gap > 0.20:
        rationale = f"Hydrological deficit: Surface water at {planet.water_liquid*100:.1f}%. Increase aquifer release."
    elif sdt_engine.psi > 0.50:
        rationale = f"Social crisis imminent (PSI: {sdt_engine.psi:.2f}): Increase public goods to alleviate immiseration."
    else:
        rationale = "Planetary and societal variables within nominal equilibrium envelope. Advance technology."

    return {
        'goals': goals,
        'deltas': deltas,
        'rationale': rationale,
        'target_co2': round(target_co2, 3),
        'co2_gap': round(co2_gap, 3)
    }


def omnia_slsqp_optimize(planet, target_t=TARGET_T, target_p=TARGET_P):
    """
    OmniaCore-inspired SLSQP optimization:
    Solves for the optimal multi-parameter intervention vector
    [gh, ox, wa, mir] that minimizes distance to target habitability.
    """
    def loss_func(params):
        gh, ox, wa, mir = params
        pred_co2 = planet.co2 + 0.02 * gh
        pred_p = PRESSURE_BASE + CO2_TO_PRESSURE * pred_co2
        pred_t = predict_temperature(pred_co2, planet.albedo, mir)
        pred_o2 = planet.oxygen + 0.01 * ox
        pred_wa = planet.water_liquid + 0.02 * wa
        
        # Loss: squared deviation from target T, P, O2, water
        loss = (
            ((pred_t - target_t) / 30.0) ** 2 +
            ((pred_p - target_p) / 0.3) ** 2 +
            ((pred_o2 - TARGET_O2) / 0.1) ** 2 +
            ((pred_wa - 0.65) / 0.3) ** 2 +
            0.1 * (gh**2 + ox**2 + wa**2 + mir**2)  # Regularization (energy expenditure penalty)
        )
        return loss

    bounds = [(0.0, 1.0), (0.0, 1.0), (0.0, 1.0), (-1.0, 1.0)]
    initial_guess = [0.5, 0.5, 0.5, 0.0]

    result = minimize(loss_func, initial_guess, method='SLSQP', bounds=bounds)
    if result.success:
        return {
            'gh': round(float(result.x[0]), 3),
            'ox': round(float(result.x[1]), 3),
            'wa': round(float(result.x[2]), 3),
            'mir': round(float(result.x[3]), 3),
            'loss': round(float(result.fun), 4)
        }
    return None
