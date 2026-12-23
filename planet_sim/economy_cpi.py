"""
planet_sim/economy_cpi.py
Planet-Wide, Per-Settlement, and Per-Colony Consumer Price Index (CPI) Engine.
(100% Torch-Free, Zero-LLM, Deterministic).

Tracks a 6-good Consumer Price Index basket (Base = 100.0):
  1. Food & Hydroponics
  2. Life Support & O2
  3. Energy & Power
  4. Structural Metals & Housing
  5. Manufactured Consumer Goods
  6. Transit & Propellant

Computes:
  - Planet-wide CPI, annualized inflation rate, real purchasing power, and history
  - Per-settlement CPI on Qamar (modulated by local PSI, trade centrality, tax, development)
  - Per-colony & per-colony-settlement CPI on Thurayya and off-world worlds (modulated by
    CELSS scarcity, EROI, transfer Delta-v, light-lag, and local metal/volatile richness)
"""

from __future__ import annotations

import math
from typing import Any


BASKET_WEIGHTS: dict[str, float] = {
    "food": 0.24,
    "life_support": 0.18,
    "energy": 0.18,
    "materials": 0.16,
    "goods": 0.14,
    "transit": 0.10,
}


class EconomyCPIEngine:
    """Computes real-time Consumer Price Index telemetry across Qamar and all off-world colonies."""

    def __init__(self):
        self.planet_cpi: float = 100.0
        self.prev_planet_cpi: float = 100.0
        self.inflation_pct: float = 0.0
        self.real_purchasing_power: float = 1.0
        self.basket: dict[str, float] = {
            "food": 100.0,
            "life_support": 125.0,
            "energy": 105.0,
            "materials": 100.0,
            "goods": 100.0,
            "transit": 110.0,
        }
        self.scarcity_driver: str = "life_support"
        self.settlement_cpis: list[dict[str, Any]] = []
        self.colony_cpis: list[dict[str, Any]] = []
        self.history: list[dict[str, Any]] = []
        self._last_hist_year: float = -10.0

        # Planet-level & Settlement-level GDP time series (in Million Credits, M Cr)
        self.planet_gdp: float = 0.0
        self.planet_gdp_growth_pct: float = 0.0
        self.cpi_base_year: int = 0
        self.cpi_chain_factor: float = 1.0
        self.basket_weights: dict[str, float] = dict(BASKET_WEIGHTS)
        self.planet_gdp_history: dict[str, list[dict[str, float]]] = {}
        self.planet_gdp_meta: dict[str, dict[str, Any]] = {}
        self.settlement_gdp_history: dict[str, list[dict[str, float]]] = {}
        self.settlement_gdp_meta: dict[str, dict[str, Any]] = {}
        self._last_gdp_year: float = -10.0

    def step(
        self,
        dt: float,
        year: float,
        atmosphere: Any,
        sdt: Any,
        tech: Any,
        world: Any,
        solar_system: Any,
        celss: Any,
        spatial_network: Any,
        effective_k: float | None = None,
        macro_engine: Any | None = None,
    ) -> None:
        if dt <= 0:
            return

        N = max(1.0, float(sdt.N))
        W = max(0.05, float(sdt.W))
        psi = max(0.0, float(sdt.psi))
        t_lvl = max(0.0, float(tech.total_tech_level))
        unlocked = tech.unlocked

        e_cap = max(100.0, float(getattr(atmosphere, "energy_ceiling", 1.5e6)))
        wf_cap = max(100.0, float(getattr(atmosphere, "water_food_ceiling", 2.5e6)))
        min_stock = max(0.0, float(getattr(atmosphere, "mineral_stock_tons", 1.2e8)))
        min_init = max(1.0, float(getattr(atmosphere, "initial_mineral_stock_tons", 1.2e8)))
        hab_cap = max(20.0, float(getattr(atmosphere, "habitat_capacity", 36.0)))
        offworld_metals = float(getattr(atmosphere, "offworld_metals_import_tons_yr", 0.0))
        offworld_vols = float(getattr(atmosphere, "offworld_volatiles_import_tons_yr", 0.0))

        # 1. Use 13-Category Price-Cleared CPI & 100-Year Rebased Chain from MacroEconomyEngine when present
        if macro_engine is not None and getattr(macro_engine, "planet_category_prices", None):
            self.basket = {k: round(float(v), 1) for k, v in macro_engine.planet_category_prices.items()}
            self.basket_weights = {k: round(float(v), 4) for k, v in macro_engine.planet_category_weights.items()}
            self.prev_planet_cpi = self.planet_cpi
            self.planet_cpi = round(float(macro_engine.planet_cpi_headline), 1)
            self.cpi_base_year = int(macro_engine.planet_cpi_base_year)
            self.cpi_chain_factor = float(macro_engine.planet_cpi_chain_factor)
            self.inflation_pct = round(float(macro_engine.planet_inflation_pct), 2)
            # Real purchasing power anchored to MPL wage / chained CPI
            self.real_purchasing_power = round(
                float(macro_engine.planet_mpl_wage) / max(0.35, (self.planet_cpi * self.cpi_chain_factor) / 100.0), 3
            )
            self.scarcity_driver = max(self.basket.items(), key=lambda kv: kv[1])[0]
        else:
            # Fallback 6-Good Basket when called standalone
            wf_util = min(1.6, N / wf_cap)
            bio_discount = 1.0 - 0.28 * min(1.0, float(atmosphere.biomass))
            agri_tech = 1.0 / (1.0 + 0.18 * t_lvl + (0.14 if "agriculture" in unlocked else 0.0) + (0.14 if "biotech" in unlocked else 0.0))
            food_cpi = (88.0 + 75.0 * (wf_util ** 1.2)) * bio_discount * agri_tech

            hab = max(0.0, min(1.0, float(atmosphere.habitability)))
            celss_disc = 0.82 if "closed_loop_celss" in unlocked else 1.0
            life_support_cpi = (78.0 + 82.0 * (1.0 - hab)) * celss_disc * (1.0 + 0.15 * max(0.0, N / hab_cap - 0.9))

            e_util = min(1.6, N / e_cap)
            e_tech_disc = 1.0 / (1.0 + 0.16 * t_lvl + (0.16 if "electricity" in unlocked else 0.0) + (0.20 if "fusion" in unlocked else 0.0))
            energy_cpi = (92.0 + 88.0 * (e_util ** 1.15)) * e_tech_disc

            ore_ratio = min(1.5, min_stock / (0.65 * min_init))
            asteroid_relief = 1.0 / (1.0 + offworld_metals / 250_000.0)
            materials_cpi = (84.0 + 68.0 * max(0.0, 1.15 - ore_ratio)) * asteroid_relief * (1.0 + 0.18 * max(0.0, N / hab_cap - 0.85))

            prod_mult = 1.0 / (1.0 + 0.22 * t_lvl + (0.12 if "computers" in unlocked else 0.0) + (0.15 if "ai" in unlocked else 0.0))
            goods_cpi = (86.0 + 28.0 * psi + 18.0 / max(0.4, W)) * prod_mult

            prop_disc = 0.68 if getattr(solar_system, "active_propulsion_mode", "") == "fusion_brachistochrone" else (
                0.82 if getattr(solar_system, "active_propulsion_mode", "") == "nuclear_thermal" else 1.0
            )
            vol_relief = 1.0 / (1.0 + offworld_vols / 180_000.0)
            transit_cpi = (96.0 + 24.0 * e_util) * prop_disc * vol_relief

            raw_basket = {
                "food": round(max(45.0, min(350.0, food_cpi)), 1),
                "life_support": round(max(45.0, min(350.0, life_support_cpi)), 1),
                "energy": round(max(45.0, min(350.0, energy_cpi)), 1),
                "materials": round(max(45.0, min(350.0, materials_cpi)), 1),
                "goods": round(max(45.0, min(350.0, goods_cpi)), 1),
                "transit": round(max(45.0, min(350.0, transit_cpi)), 1),
            }

            alpha = min(1.0, 0.35 * dt)
            for k, val in raw_basket.items():
                self.basket[k] = round(self.basket.get(k, 100.0) + (val - self.basket.get(k, 100.0)) * alpha, 1)

            new_cpi = sum(self.basket[k] * w for k, w in BASKET_WEIGHTS.items())
            self.prev_planet_cpi = self.planet_cpi
            self.planet_cpi = round(new_cpi, 1)
            self.inflation_pct = round(((self.planet_cpi - self.prev_planet_cpi) / max(1.0, self.prev_planet_cpi * dt)) * 100.0, 2)
            self.real_purchasing_power = round(W / max(0.4, self.planet_cpi / 100.0), 3)
            self.scarcity_driver = max(self.basket.items(), key=lambda kv: kv[1])[0]

        # 1B. Planet-Wide GDP (Qamar) in Million Credits (M Cr)
        if macro_engine is not None and macro_engine.settlements:
            home_setts = [s for s in macro_engine.settlements.values() if s.body_id == "homeworld"]
            hamdi_gdp = sum(s.gdp_real for s in home_setts) if home_setts else 0.02
            hamdi_inf = round(float(macro_engine.planet_inflation_pct), 2)
            hamdi_rate = round(float(macro_engine.planet_avg_nominal_rate_pct), 2)
        else:
            hamdi_gdp = (
                N * W * (0.012 + 0.048 * t_lvl) * max(0.25, 1.0 - 0.28 * min(1.0, psi))
                + offworld_metals * 0.0022
                + offworld_vols * 0.0014
            ) / 1000.0
            hamdi_inf = self.inflation_pct
            hamdi_rate = 3.5
        prev_hamdi_gdp = max(1e-6, self.planet_gdp) if self.planet_gdp > 0 else hamdi_gdp
        self.planet_gdp = round(hamdi_gdp, 3)
        self.planet_gdp_growth_pct = round(((hamdi_gdp - prev_hamdi_gdp) / max(1e-6, prev_hamdi_gdp * dt)) * 100.0, 2)
        hamdi_k = float(effective_k) if effective_k is not None else float(atmosphere.carrying_capacity(t_lvl, tech_unlocked=unlocked))
        self.planet_gdp_meta["homeworld"] = {
            "id": "homeworld",
            "name": "Qamar",
            "gdp": self.planet_gdp,
            "gdp_per_capita": round((self.planet_gdp * 1000.0) / max(1.0, N), 3),
            "growth_pct": self.planet_gdp_growth_pct,
            "population": int(round(N)),
            "k": int(round(hamdi_k)),
            "psi": round(psi, 3),
            "cpi": self.planet_cpi,
            "inflation_pct": hamdi_inf,
            "nominal_rate_pct": hamdi_rate,
        }

        # 2. Per-Settlement CPI & GDP on Qamar
        state_by_id = {s.id: s for s in world.states}
        cent_by_state: dict[int, float] = {}
        if spatial_network is not None and hasattr(spatial_network, "trade_graph"):
            for sid in state_by_id:
                deg = spatial_network.trade_graph.degree(sid) if sid in spatial_network.trade_graph else 1
                cent_by_state[sid] = min(1.0, deg / max(1.0, len(world.states) * 0.5))

        s_rows: list[dict[str, Any]] = []
        base_food = self.basket.get("food_nonalc", self.basket.get("food", 100.0))
        base_energy = self.basket.get("housing_utilities", self.basket.get("energy", 100.0))
        base_mat = self.basket.get("furnishings_maint", self.basket.get("materials", 100.0))
        base_goods = self.basket.get("clothing_footwear", self.basket.get("goods", 100.0))
        for c in world.cities:
            if getattr(c, "abandoned", False):
                continue
            st = state_by_id.get(c.state_id)
            s_psi = float(st.instability) if st else psi
            s_dev = float(c.development)
            s_cent = cent_by_state.get(c.state_id, 0.25)
            sid_key = f"hamdi-{c.id}"
            ms = macro_engine.settlements.get(sid_key) if macro_engine else None
            if ms is not None:
                c_food = round(ms.category_prices.get("food_nonalc", base_food), 1)
                c_energy = round(ms.category_prices.get("housing_utilities", base_energy), 1)
                c_mat = round(ms.category_prices.get("furnishings_maint", base_mat), 1)
                c_cpi = round(ms.cpi_headline, 1)
                s_gdp = round(ms.gdp_real, 3)
                s_gdp_pc = round(ms.gdp_per_capita, 3)
                s_growth = round(ms.gdp_growth_rate * 100.0, 2)
                s_inf = round(ms.inflation_pct, 2)
                s_rate = round(ms.nominal_rate_i * 100.0, 2)
                s_debt_r = round(ms.debt_to_gdp, 3)
                s_fx = round(ms.fx_rate, 3)
                s_curr = ms.currency_code
            else:
                local_mult = (1.0 + 0.16 * s_psi - 0.10 * s_cent - 0.06 * s_dev + 0.06 * float(sdt.elite_tax))
                c_food = round(base_food * local_mult, 1)
                c_energy = round(base_energy * (1.0 + 0.12 * s_psi - 0.08 * s_dev), 1)
                c_mat = round(base_mat * (1.0 + 0.10 * s_psi - 0.09 * s_cent), 1)
                c_cpi = round(
                    0.35 * c_food + 0.25 * c_energy + 0.20 * c_mat + 0.20 * (base_goods * local_mult),
                    1,
                )
                s_gdp = round(
                    (float(c.population) * W * (0.012 + 0.048 * t_lvl) * (0.72 + 0.68 * s_dev) * (0.85 + 0.35 * s_cent) * max(0.30, 1.0 - 0.25 * s_psi)) / 1000.0,
                    3,
                )
                s_gdp_pc = round((s_gdp * 1000.0) / max(1.0, float(c.population)), 3)
                prev_sgdp = self.settlement_gdp_meta.get(sid_key, {}).get("gdp", s_gdp)
                s_growth = round(((s_gdp - prev_sgdp) / max(1e-6, prev_sgdp * dt)) * 100.0, 2) if prev_sgdp > 0 else 0.0
                s_inf = self.inflation_pct
                s_rate = 3.5
                s_debt_r = 0.0
                s_fx = 1.0
                s_curr = "QMR"
            self.settlement_gdp_meta[sid_key] = {
                "id": sid_key,
                "name": c.name,
                "body_id": "homeworld",
                "body_name": "Qamar",
                "gdp": s_gdp,
                "gdp_per_capita": s_gdp_pc,
                "growth_pct": s_growth,
                "population": int(round(c.population)),
                "k": int(round(max(c.population * 1.15, hamdi_k / max(1, len(world.cities))))),
                "psi": round(s_psi, 3),
                "cpi": c_cpi,
                "inflation_pct": s_inf,
                "nominal_rate_pct": s_rate,
                "debt_to_gdp": s_debt_r,
                "fx_rate": s_fx,
                "currency_code": s_curr,
            }
            s_rows.append({
                "id": sid_key,
                "name": c.name,
                "body_id": "homeworld",
                "body_name": "Qamar",
                "polity": st.name if st else "Qamar",
                "population": int(round(c.population)),
                "cpi": c_cpi,
                "gdp": s_gdp,
                "gdp_per_capita": s_gdp_pc,
                "growth_pct": s_growth,
                "inflation_pct": s_inf,
                "nominal_rate_pct": s_rate,
                "debt_to_gdp": s_debt_r,
                "currency_code": s_curr,
                "food_cpi": c_food,
                "energy_cpi": c_energy,
                "materials_cpi": c_mat,
                "driver": "unrest_premium" if s_psi > 0.45 else ("trade_hub_discount" if s_cent > 0.55 else self.scarcity_driver),
            })
        s_rows.sort(key=lambda r: r["gdp"], reverse=True)
        self.settlement_cpis = s_rows

        # 3. Per-Colony & Per-Colony-Settlement CPI & GDP (Thurayya & Off-World Worlds)
        c_rows: list[dict[str, Any]] = []
        for bid, col in solar_system.colonies.items():
            body = solar_system.bodies.get(bid)
            hab_obj = celss.habitats.get(bid) if celss else None
            tw = solar_system.homeworld_transfers.get(bid)

            scarcity = float(hab_obj.scarcity_index) if hab_obj else 0.20
            eroi = float(hab_obj.eroi) if hab_obj else 4.0
            dv = float(tw.effective_dv_kms) if tw else 8.0
            vol_rich = float(body.volatile_richness) if body else 0.5
            met_rich = float(body.metal_richness) if body else 0.5

            col_food = round(base_food * (0.95 + 0.55 * scarcity + 0.15 * (1.0 - vol_rich)), 1)
            col_energy = round(base_energy * (0.90 + 1.2 / max(1.5, eroi)), 1)
            col_mat = round(base_mat * (0.78 + 0.35 * (1.0 - met_rich) + 0.015 * dv), 1)
            col_cpi = round(0.34 * col_food + 0.30 * col_energy + 0.36 * col_mat, 1)

            col_macro_setts = [s for s in macro_engine.settlements.values() if s.body_id == bid] if macro_engine else []
            if col_macro_setts:
                col_gdp = round(sum(s.gdp_real for s in col_macro_setts), 3)
                col_inf = round(sum(s.inflation_pct for s in col_macro_setts) / len(col_macro_setts), 2)
                col_rate = round(sum(s.nominal_rate_i * 100.0 for s in col_macro_setts) / len(col_macro_setts), 2)
                col_cpi = round(sum(s.cpi_headline for s in col_macro_setts) / len(col_macro_setts), 1)
            else:
                col_gdp = round(
                    (float(col.population) * (0.018 + 0.055 * float(col.infrastructure_level) + 0.025 * t_lvl)
                     * max(0.35, min(1.8, eroi / 6.0)) * max(0.35, 1.0 - 0.30 * float(col.local_instability))) / 1000.0,
                    3,
                )
                col_inf = self.inflation_pct
                col_rate = 4.5
            prev_cgdp = self.planet_gdp_meta.get(bid, {}).get("gdp", col_gdp)
            col_growth = round(((col_gdp - prev_cgdp) / max(1e-6, prev_cgdp * dt)) * 100.0, 2) if prev_cgdp > 0 else 0.0
            col_k = float(getattr(col, "carrying_capacity", max(col.population * 1.25, 25_000.0)))
            self.planet_gdp_meta[bid] = {
                "id": bid,
                "name": body.name if body else bid,
                "gdp": col_gdp,
                "gdp_per_capita": round((col_gdp * 1000.0) / max(1.0, float(col.population)), 3),
                "growth_pct": col_growth,
                "population": int(round(col.population)),
                "k": int(round(col_k)),
                "psi": round(float(col.local_instability), 3),
                "cpi": col_cpi,
                "inflation_pct": col_inf,
                "nominal_rate_pct": col_rate,
            }

            sub_settlements = []
            tot_col_pop = max(1.0, float(col.population))
            for s in (col.settlements or []):
                role_mult = 1.12 if s["role"] in ("dome_capital", "isru_mine", "spaceport") else 0.95
                ss_gdp = round(col_gdp * (float(s["population"]) / tot_col_pop) * role_mult, 3)
                ss_cpi = round(col_cpi * (0.92 if s["role"] == "isru_mine" else (0.95 if s["role"] == "solar_array" else 1.03)), 1)
                prev_ssg = self.settlement_gdp_meta.get(s["id"], {}).get("gdp", ss_gdp)
                ss_growth = round(((ss_gdp - prev_ssg) / max(1e-6, prev_ssg * dt)) * 100.0, 2) if prev_ssg > 0 else 0.0
                self.settlement_gdp_meta[s["id"]] = {
                    "id": s["id"],
                    "name": s["name"],
                    "body_id": bid,
                    "body_name": body.name if body else bid,
                    "gdp": ss_gdp,
                    "growth_pct": ss_growth,
                    "population": s["population"],
                    "k": int(round(max(s["population"] * 1.1, col_k / max(1, len(col.settlements or []))))),
                    "psi": round(float(col.local_instability), 3),
                    "cpi": ss_cpi,
                }
                sub_settlements.append({
                    "id": s["id"],
                    "name": s["name"],
                    "role": s["role"],
                    "population": s["population"],
                    "cpi": ss_cpi,
                    "gdp": ss_gdp,
                    "growth_pct": ss_growth,
                })

            c_rows.append({
                "id": f"col-{bid}",
                "name": col.name,
                "body_id": bid,
                "body_name": body.name if body else bid,
                "polity": col.autonomy_stage.replace("_", " ").title(),
                "population": int(round(col.population)),
                "cpi": col_cpi,
                "gdp": col_gdp,
                "growth_pct": col_growth,
                "food_cpi": col_food,
                "energy_cpi": col_energy,
                "materials_cpi": col_mat,
                "driver": hab_obj.limiting_bottleneck if hab_obj else "import_dv",
                "settlements": sub_settlements,
            })
        c_rows.sort(key=lambda r: r["gdp"], reverse=True)
        self.colony_cpis = c_rows

        # 4. Record GDP, Population, Carrying Capacity K, & PSI History Series (~every 2 simulated years)
        if (year - self._last_gdp_year) >= 2.0 or not self.planet_gdp_history:
            self._last_gdp_year = year
            yr_r = round(year, 1)
            for pid, meta in self.planet_gdp_meta.items():
                arr = self.planet_gdp_history.setdefault(pid, [])
                arr.append({
                    "year": yr_r,
                    "gdp": meta["gdp"],
                    "pop": meta["population"],
                    "k": meta.get("k", meta["population"]),
                    "psi": meta.get("psi", 0.05),
                    "inflation_pct": meta.get("inflation_pct", self.inflation_pct),
                    "nominal_rate_pct": meta.get("nominal_rate_pct", 3.5),
                })
                if len(arr) > 90:
                    arr.pop(0)
            for sid, meta in self.settlement_gdp_meta.items():
                arr = self.settlement_gdp_history.setdefault(sid, [])
                arr.append({
                    "year": yr_r,
                    "gdp": meta["gdp"],
                    "pop": meta["population"],
                    "k": meta.get("k", meta["population"]),
                    "psi": meta.get("psi", 0.05),
                    "inflation_pct": meta.get("inflation_pct", self.inflation_pct),
                    "nominal_rate_pct": meta.get("nominal_rate_pct", 3.5),
                })
                if len(arr) > 90:
                    arr.pop(0)

        if (year - self._last_hist_year) >= 2.0 or not self.history:
            self._last_hist_year = year
            self.history.append({
                "year": round(year, 1),
                "planet_cpi": self.planet_cpi,
                "inflation_pct": self.inflation_pct,
                "food": self.basket.get("food_nonalc", self.basket.get("food", 100.0)),
                "energy": self.basket.get("housing_utilities", self.basket.get("energy", 100.0)),
                "materials": self.basket.get("furnishings_maint", self.basket.get("materials", 100.0)),
            })
            if len(self.history) > 120:
                self.history.pop(0)

    def summary_dict(self) -> dict[str, Any]:
        planet_series = []
        for pid, meta in sorted(self.planet_gdp_meta.items(), key=lambda kv: kv[1]["gdp"], reverse=True):
            planet_series.append({
                **meta,
                "points": self.planet_gdp_history.get(pid, []),
            })
        settlement_series = []
        for sid, meta in sorted(self.settlement_gdp_meta.items(), key=lambda kv: kv[1]["gdp"], reverse=True)[:30]:
            settlement_series.append({
                **meta,
                "points": self.settlement_gdp_history.get(sid, []),
            })
        return {
            "planet_cpi": self.planet_cpi,
            "cpi_base_year": self.cpi_base_year,
            "cpi_chain_factor": round(self.cpi_chain_factor, 4),
            "inflation_pct": self.inflation_pct,
            "real_purchasing_power": self.real_purchasing_power,
            "scarcity_driver": self.scarcity_driver,
            "planet_gdp": self.planet_gdp,
            "planet_gdp_growth_pct": self.planet_gdp_growth_pct,
            "basket": dict(self.basket),
            "basket_weights": dict(self.basket_weights),
            "settlement_cpis": self.settlement_cpis[:24],
            "colony_cpis": self.colony_cpis,
            "planet_gdp_series": planet_series,
            "settlement_gdp_series": settlement_series,
            "history": self.history[-60:],
        }
