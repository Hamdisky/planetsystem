"""
planet_sim/atmosphere_gcm.py
High-resolution (128x64) deterministic Coriolis atmospheric & weather engine
for Qamar (100% torch-free, zero-LLM, pure numpy).

Models:
  - Exact spherical Coriolis parameter f(phi) = 2 * Omega * sin(phi)
  - 3-cell Hadley / Ferrel / Polar circulation (trade winds, westerlies, polar easterlies)
  - Subtropical desert belts (~20-32 deg), equatorial ITCZ rainforest band, mid-latitude storm tracks
  - Dynamic spiral typhoons / tropical cyclones with counter-clockwise NH / clockwise SH rotation,
    low-pressure eyes, spiral rain bands, convective anvil intensity, and lightning activity
  - Compact base64-encoded 128x64 RGBA texture (32 KB) for offline Three.js WebGPU/TSL DataTexture:
      R = cloud cover (0..255)
      G = storm / precipitation intensity (0..255)
      B = convective lightning energy (0..255)
      A = normalized wind speed (0..255)
"""

from __future__ import annotations

import base64
import math
from typing import Any

import numpy as np


class AtmosphericGCM:
    def __init__(self, lon_res: int = 128, lat_res: int = 64, seed: int = 42):
        self.lon_res = int(lon_res)
        self.lat_res = int(lat_res)
        self.seed = int(seed)
        self.rng = np.random.default_rng(self.seed + 9091)

        # Spherical grid coordinates
        self.lons = np.linspace(0.0, 2.0 * math.pi, self.lon_res, endpoint=False, dtype=np.float32)
        self.lats = np.linspace(-0.5 * math.pi, 0.5 * math.pi, self.lat_res, dtype=np.float32)
        self.lon_grid, self.lat_grid = np.meshgrid(self.lons, self.lats)  # (lat, lon)

        # Exact Coriolis parameter f(phi) = 2 * Omega * sin(phi) (normalized)
        self.omega = 1.0
        self.coriolis = (2.0 * self.omega * np.sin(self.lat_grid)).astype(np.float32)

        # Zonal wind profile (3-cell circulation):
        #  - Tropics (|lat| < 30°): westward Trade Winds (u < 0)
        #  - Mid-latitudes (30°–60°): eastward Westerlies (u > 0)
        #  - Polar (|lat| > 60°): westward Polar Easterlies (u < 0)
        abs_lat = np.abs(self.lat_grid)
        self.base_u = (
            -0.85 * np.exp(-((abs_lat - 0.24) / 0.22) ** 2)
            + 1.25 * np.exp(-((abs_lat - 0.78) / 0.20) ** 2)
            - 0.55 * np.exp(-((abs_lat - 1.32) / 0.20) ** 2)
        ).astype(np.float32)
        # Meridional wind (Hadley/Ferrel convergence toward ITCZ & polar front)
        self.base_v = (-0.28 * np.sin(3.0 * self.lat_grid) * np.cos(self.lat_grid)).astype(np.float32)

        # Climate moisture band (ITCZ wet, ~25° deserts dry, ~52° storm tracks wet)
        itcz = np.exp(-((self.lat_grid) / 0.18) ** 2)
        subtrop_dry = np.exp(-((abs_lat - 0.46) / 0.14) ** 2)
        midlat_wet = np.exp(-((abs_lat - 0.90) / 0.19) ** 2)
        self.base_moisture = np.clip(0.22 + 0.72 * itcz - 0.42 * subtrop_dry + 0.46 * midlat_wet, 0.04, 1.0).astype(np.float32)

        # Dynamic fields
        self.phase = 0.0
        self.u = self.base_u.copy()
        self.v = self.base_v.copy()
        self.cloud = self.base_moisture.copy()
        self.storm = np.zeros((self.lat_res, self.lon_res), dtype=np.float32)
        self.lightning = np.zeros((self.lat_res, self.lon_res), dtype=np.float32)
        self.pressure_anom = np.zeros((self.lat_res, self.lon_res), dtype=np.float32)

        # Active spiral cyclones / typhoons
        self.cyclones: list[dict[str, float]] = []
        self._seed_initial_cyclones()

    def _seed_initial_cyclones(self) -> None:
        self.cyclones = [
            {
                "id": 1,
                "lon": float(self.rng.uniform(0.4, 2.2)),
                "lat": float(self.rng.uniform(0.22, 0.42)),   # Northern Hemisphere (CCW spin)
                "radius": 0.24,
                "intensity": 0.85,
                "age": 0.0,
                "max_age": 32.0,
            },
            {
                "id": 2,
                "lon": float(self.rng.uniform(3.4, 5.4)),
                "lat": float(-self.rng.uniform(0.22, 0.42)),  # Southern Hemisphere (CW spin)
                "radius": 0.22,
                "intensity": 0.78,
                "age": 4.0,
                "max_age": 30.0,
            },
        ]

    def _wrapped_dlon(self, dlon: np.ndarray) -> np.ndarray:
        return (dlon + math.pi) % (2.0 * math.pi) - math.pi

    def step(
        self,
        dt: float,
        temperature_c: float = 15.0,
        pressure_atm: float = 1.0,
        habitability: float = 0.5,
        fast_skip: bool = False,
    ) -> None:
        if dt <= 0:
            return
        step_dt = float(min(dt, 2.5 if not fast_skip else 0.6))
        self.phase += step_dt * 0.65

        # Thermal & baric drive: visible dust/cirrus bands even in early thin atmospheres,
        # ramping up to lush tropical/cyclone storms as Qamar terraforms
        atm_scale = float(np.clip(0.38 + (pressure_atm / 0.70) * 0.95, 0.38, 1.65))
        warm_drive = float(np.clip(0.42 + (temperature_c + 60.0) / 85.0, 0.42, 1.45))
        weather_energy = float(np.clip(atm_scale * warm_drive, 0.35, 1.65))

        # Rossby wave modulation along mid-latitude jet streams
        rossby_1 = np.sin(4.0 * self.lon_grid - 1.35 * self.phase + 2.2 * self.lat_grid)
        rossby_2 = np.cos(7.0 * self.lon_grid + 0.90 * self.phase - 3.1 * self.lat_grid)
        rossby_3 = np.sin(11.0 * self.lon_grid - 2.10 * self.phase + 5.0 * self.lat_grid)
        wave = 0.55 * rossby_1 + 0.30 * rossby_2 + 0.15 * rossby_3

        # Base wind + Rossby eddy deflection
        u = self.base_u * (0.7 + 0.3 * weather_energy) + 0.22 * rossby_2 * np.cos(self.lat_grid)
        v = self.base_v + 0.34 * rossby_1 * np.exp(-((np.abs(self.lat_grid) - 0.72) / 0.30) ** 2)

        # Base cloud & storm fields from Hadley/ITCZ/Rossby physics
        moisture_wave = np.clip(self.base_moisture + 0.20 * wave * (0.35 + 0.65 * self.base_moisture), 0.0, 1.0)
        cloud = np.clip(moisture_wave * weather_energy * (0.55 + 0.45 * habitability), 0.0, 1.0)
        storm = np.clip((cloud - 0.58) / 0.42, 0.0, 1.0) ** 1.45 * weather_energy
        lightning = np.zeros_like(cloud)
        pres_anom = -0.15 * wave * weather_energy

        # Update & imprint active spiral typhoons (exact Coriolis rotation sign!)
        target_cyclones = int(np.clip(round(1.0 + 3.0 * weather_energy), 1, 5)) if weather_energy > 0.22 else 0
        new_cyclones: list[dict[str, float]] = []
        for cyc in self.cyclones:
            cyc["age"] += step_dt
            if cyc["age"] > cyc["max_age"]:
                continue
            lat = cyc["lat"]
            hem = 1.0 if lat >= 0.0 else -1.0  # +1 NH (CCW), -1 SH (CW)
            # Advect along trades/westerlies with gentle poleward beta-drift
            zonal_drift = -0.18 if abs(lat) < 0.48 else 0.26
            cyc["lon"] = float((cyc["lon"] + zonal_drift * step_dt * 0.45) % (2.0 * math.pi))
            cyc["lat"] = float(np.clip(lat + hem * 0.012 * step_dt, -1.05, 1.05))
            # Lifecycle envelope (spin-up -> mature eye -> dissipation)
            life = cyc["age"] / cyc["max_age"]
            env = float(math.sin(math.pi * min(1.0, max(0.0, life))))
            strength = cyc["intensity"] * env * min(1.25, weather_energy)
            rad = cyc["radius"]

            dlon = self._wrapped_dlon(self.lon_grid - cyc["lon"]) * np.cos(lat)
            dlat = self.lat_grid - cyc["lat"]
            dist = np.hypot(dlon, dlat)
            angle = np.arctan2(dlat, dlon)

            # Eye wall + logarithmic spiral rain bands (Coriolis twist sign = hem!)
            eye_wall = np.exp(-((dist - rad * 0.26) / (rad * 0.14)) ** 2)
            outer_env = np.exp(-(dist / rad) ** 2)
            spiral = 0.5 + 0.5 * np.sin(3.0 * angle - hem * 9.5 * (dist / max(0.05, rad)) - hem * 2.4 * self.phase)
            eye_clear = np.clip((dist - rad * 0.07) / (rad * 0.11), 0.12, 1.0)

            band_cloud = strength * (0.48 * eye_wall + 0.72 * outer_env * (0.35 + 0.65 * spiral)) * eye_clear
            cloud = np.clip(cloud + band_cloud, 0.0, 1.0)
            storm_core = strength * (0.85 * eye_wall + 0.50 * outer_env * spiral) * eye_clear
            storm = np.clip(np.maximum(storm, storm_core), 0.0, 1.0)
            # Lightning peaks sharply in the eyewall & intense spiral feeders
            lt_pulse = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(self.phase * 17.0 + cyc["id"] * 3.1))
            lightning = np.clip(lightning + storm_core * eye_wall * lt_pulse * 1.4, 0.0, 1.0)

            # Tangential cyclonic wind field (CCW in NH, CW in SH)
            tang = strength * 1.65 * np.exp(-((dist - rad * 0.28) / (rad * 0.35)) ** 2)
            u += -hem * np.sin(angle) * tang
            v += hem * np.cos(angle) * tang
            pres_anom -= 0.85 * strength * outer_env
            new_cyclones.append(cyc)

        while len(new_cyclones) < target_cyclones:
            hem = 1.0 if self.rng.random() < 0.5 else -1.0
            new_cyclones.append({
                "id": int(self.rng.integers(10, 99999)),
                "lon": float(self.rng.uniform(0.0, 2.0 * math.pi)),
                "lat": float(hem * self.rng.uniform(0.18, 0.52)),
                "radius": float(self.rng.uniform(0.18, 0.30)),
                "intensity": float(self.rng.uniform(0.65, 1.0)),
                "age": 0.0,
                "max_age": float(self.rng.uniform(24.0, 42.0)),
            })

        self.cyclones = new_cyclones
        self.u = u.astype(np.float32)
        self.v = v.astype(np.float32)
        self.cloud = cloud.astype(np.float32)
        self.storm = storm.astype(np.float32)
        self.lightning = lightning.astype(np.float32)
        self.pressure_anom = pres_anom.astype(np.float32)

    def get_rgba_base64(self) -> str:
        """Pack (cloud, storm, lightning, wind_speed) into compact 128x64 RGBA uint8 base64 (32 KB raw)."""
        wind_spd = np.clip(np.hypot(self.u, self.v) / 2.2, 0.0, 1.0)
        rgba = np.empty((self.lat_res, self.lon_res, 4), dtype=np.uint8)
        rgba[..., 0] = np.clip(self.cloud * 255.0, 0, 255).astype(np.uint8)
        rgba[..., 1] = np.clip(self.storm * 255.0, 0, 255).astype(np.uint8)
        rgba[..., 2] = np.clip(self.lightning * 255.0, 0, 255).astype(np.uint8)
        rgba[..., 3] = np.clip(wind_spd * 255.0, 0, 255).astype(np.uint8)
        return base64.b64encode(rgba.tobytes()).decode("ascii")

    def summary_dict(self) -> dict[str, Any]:
        return {
            "lon_res": self.lon_res,
            "lat_res": self.lat_res,
            "active_cyclones": len(self.cyclones),
            "avg_cloud_cover": round(float(np.mean(self.cloud)), 3),
            "peak_storm_intensity": round(float(np.max(self.storm)), 3),
            "peak_lightning": round(float(np.max(self.lightning)), 3),
            "max_wind_speed": round(float(np.max(np.hypot(self.u, self.v))), 3),
            "cyclones": [
                {
                    "id": int(c["id"]),
                    "lon_deg": round(math.degrees(c["lon"]), 1),
                    "lat_deg": round(math.degrees(c["lat"]), 1),
                    "hemisphere": "NH (CCW)" if c["lat"] >= 0 else "SH (CW)",
                    "intensity": round(float(c["intensity"]), 2),
                }
                for c in self.cyclones
            ],
        }

    def get_weather_payload(self) -> dict[str, Any]:
        return {
            **self.summary_dict(),
            "rgba_b64": self.get_rgba_base64(),
        }
