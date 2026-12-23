"""
planet_sim/era_progression.py
Emergent Civilization Phase Descriptor (Non-Teleological).

Instead of imposing rigid historical stages or artificial population ceilings,
this module observes continuous demographic, technological, and ecological
state to describe the civilization's emergent morphology and organically
awaken formal institutions once codified records and settlement scale exist.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


EMERGENT_PHASES: tuple[dict[str, str], ...] = (
    {
        "id": "outpost_pods",
        "label": "Outpost Pods",
        "desc": "Bare-bones landing pods & starter domes on an uninhabitable world; oral customs and survival rationing.",
    },
    {
        "id": "domed_enclaves",
        "label": "Domed Enclaves",
        "desc": "Expanding interconnected pressurized domes, hydroponic trays, and kin councils.",
    },
    {
        "id": "chartered_settlement",
        "label": "Chartered Settlement",
        "desc": "Codified records, formal courts, and multi-dome civic institutions.",
    },
    {
        "id": "terraforming_commonwealth",
        "label": "Industrial Terraforming Era",
        "desc": "Industrial-scale atmospheric engineering, expanding open-air habitability, and planetary networks.",
    },
    {
        "id": "biospheric_interplanetary",
        "label": "Biospheric & Interplanetary",
        "desc": "Self-sustaining open biosphere with orbital & multi-body off-world colonies.",
    },
)


@dataclass
class EraTransitionRecord:
    year: float
    from_era: str
    to_era: str
    to_label: str
    trigger_summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "year": round(float(self.year), 1),
            "from_era": self.from_era,
            "to_era": self.to_era,
            "to_label": self.to_label,
            "trigger_summary": self.trigger_summary,
        }


class EraProgressionEngine:
    """
    Observes emergent demographic, technological, and biospheric state without
    imposing rigid teleological timers or artificial K(t) step ceilings.
    """

    def __init__(self):
        self.era_index: int = 0
        self.institutions_active: bool = False
        self.formal_orgs_active: bool = False
        self.industrial_habitats_active: bool = True  # Pod/dome expansion is always continuous
        self.transitions: list[EraTransitionRecord] = []

    @property
    def current_spec(self) -> dict[str, str]:
        return EMERGENT_PHASES[self.era_index]

    @property
    def current_id(self) -> str:
        return self.current_spec["id"]

    @property
    def current_label(self) -> str:
        return self.current_spec["label"]

    def step(
        self,
        year: float,
        population: float,
        real_wage: float,
        tech_unlocked: set[str],
        habitability: float = 0.05,
        offworld_colonies: int = 0,
    ) -> dict[str, Any] | None:
        pop = float(population)

        # Organic institutional awakenings driven by actual scale & literacy (no rigid era ladder)
        if not self.formal_orgs_active and (pop >= 60.0 or "writing" in tech_unlocked):
            self.formal_orgs_active = True

        if not self.institutions_active and pop >= 150.0 and "writing" in tech_unlocked:
            self.institutions_active = True

        # Descriptive phase classification from emergent state
        old_idx = self.era_index
        old_id = self.current_id

        if offworld_colonies > 0 or (habitability >= 0.55 and "rocketry" in tech_unlocked):
            target_idx = 4
        elif habitability >= 0.28 or ("electricity" in tech_unlocked and pop >= 2_500.0):
            target_idx = 3
        elif self.institutions_active:
            target_idx = 2
        elif pop >= 45.0:
            target_idx = 1
        else:
            target_idx = 0

        if target_idx <= old_idx:
            return None

        self.era_index = target_idx
        spec = self.current_spec
        trigger_msg = f"Pop={int(round(pop)):,}, Hab={habitability*100:.1f}%, Techs={len(tech_unlocked)}"
        rec = EraTransitionRecord(
            year=year,
            from_era=old_id,
            to_era=spec["id"],
            to_label=spec["label"],
            trigger_summary=trigger_msg,
        )
        self.transitions.append(rec)
        return {
            "type": "era_transition",
            "severity": "major",
            "from_era": old_id,
            "to_era": spec["id"],
            "to_label": spec["label"],
            "causes": ["technological_research"],
            "msg": f"EMERGENT PHASE (Yr {year:.0f}): '{spec['label']}' ({trigger_msg}). {spec['desc']}",
        }

    def summary_dict(self) -> dict[str, Any]:
        spec = self.current_spec
        return {
            "era_index": self.era_index,
            "era_id": spec["id"],
            "era_label": spec["label"],
            "era_desc": spec["desc"],
            "institutions_active": self.institutions_active,
            "formal_orgs_active": self.formal_orgs_active,
            "industrial_habitats_active": self.industrial_habitats_active,
            "transitions": [t.to_dict() for t in self.transitions],
        }
