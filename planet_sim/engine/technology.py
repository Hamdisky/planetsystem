"""
planet_sim/engine/technology.py
26-tier technology tree across 5 strategic branches:
Energy, Biology, Computing, Materials, and Space.
Includes research accumulation, prereq resolution, and civilization buffs.
"""

TECH_TREE = {
    # 1. Energy Branch
    'fire': {
        'id': 'fire', 'branch': 'energy', 'tier': 0, 'prereqs': [],
        'cost': 80.0, 'boost': 0.04, 'display': 'Controlled Fire',
        'desc': 'Basic thermal mastery and cooking.'
    },
    'combustion': {
        'id': 'combustion', 'branch': 'energy', 'tier': 1, 'prereqs': ['fire'],
        'cost': 450.0, 'boost': 0.08, 'display': 'Combustion Engines',
        'desc': 'Fossil and chemical thermodynamic power cycles.'
    },
    'electricity': {
        'id': 'electricity', 'branch': 'energy', 'tier': 2, 'prereqs': ['combustion'],
        'cost': 1800.0, 'boost': 0.14, 'display': 'Electrical Grid',
        'desc': 'Centralized power distribution and electromagnetism.'
    },
    'nuclear': {
        'id': 'nuclear', 'branch': 'energy', 'tier': 3, 'prereqs': ['electricity'],
        'cost': 9000.0, 'boost': 0.22, 'display': 'Fission Reactors',
        'desc': 'Heavy-element nuclear energy for power and isotopic heat.'
    },
    'fusion': {
        'id': 'fusion', 'branch': 'energy', 'tier': 4, 'prereqs': ['nuclear'],
        'cost': 55000.0, 'boost': 0.32, 'display': 'Controlled Fusion',
        'desc': 'Magnetic confinement deuterium-helium3 planetary power.'
    },

    # 2. Biological Branch
    'agriculture': {
        'id': 'agriculture', 'branch': 'bio', 'tier': 0, 'prereqs': [],
        'cost': 80.0, 'boost': 0.04, 'display': 'Selective Agriculture',
        'desc': 'Domestication of crops and soil nutrient management.'
    },
    'medicine': {
        'id': 'medicine', 'branch': 'bio', 'tier': 1, 'prereqs': ['agriculture'],
        'cost': 450.0, 'boost': 0.08, 'display': 'Germ Theory & Medicine',
        'desc': 'Sanitation, antisepsis, and microbial control.'
    },
    'genetics': {
        'id': 'genetics', 'branch': 'bio', 'tier': 2, 'prereqs': ['medicine'],
        'cost': 1800.0, 'boost': 0.14, 'display': 'Genetics & Hybridization',
        'desc': 'Mendelian and molecular understanding of heredity.'
    },
    'biotech': {
        'id': 'biotech', 'branch': 'bio', 'tier': 3, 'prereqs': ['genetics'],
        'cost': 9000.0, 'boost': 0.22, 'display': 'Engineered Extremophiles',
        'desc': 'Genetically tuned microbes for regolith detoxification.'
    },
    'eco_eng': {
        'id': 'eco_eng', 'branch': 'bio', 'tier': 4, 'prereqs': ['biotech'],
        'cost': 55000.0, 'boost': 0.32, 'display': 'Ecological Engineering',
        'desc': 'Macro-scale biosphere design and climate-hardy biomes.'
    },

    # 3. Computing Branch
    'writing': {
        'id': 'writing', 'branch': 'comp', 'tier': 0, 'prereqs': [],
        'cost': 80.0, 'boost': 0.04, 'display': 'Symbolic Writing',
        'desc': 'Codified records, law, and knowledge persistence.'
    },
    'mathematics': {
        'id': 'mathematics', 'branch': 'comp', 'tier': 1, 'prereqs': ['writing'],
        'cost': 450.0, 'boost': 0.08, 'display': 'Formal Mathematics',
        'desc': 'Calculus, geometry, and systematic book-keeping.'
    },
    'printing': {
        'id': 'printing', 'branch': 'comp', 'tier': 2, 'prereqs': ['mathematics'],
        'cost': 1800.0, 'boost': 0.14, 'display': 'Movable Type Press',
        'desc': 'Mass dissemination of technical and cultural literacy.'
    },
    'computers': {
        'id': 'computers', 'branch': 'comp', 'tier': 3, 'prereqs': ['printing'],
        'cost': 9000.0, 'boost': 0.22, 'display': 'Digital Computing',
        'desc': 'Silicon transistors, microprocessors, and automation.'
    },
    'ai': {
        'id': 'ai', 'branch': 'comp', 'tier': 4, 'prereqs': ['computers'],
        'cost': 55000.0, 'boost': 0.32, 'display': 'Artificial General Intelligence',
        'desc': 'Autonomous neural research agents and macro-governance.'
    },

    # 4. Materials Branch
    'metallurgy': {
        'id': 'metallurgy', 'branch': 'mats', 'tier': 0, 'prereqs': [],
        'cost': 80.0, 'boost': 0.04, 'display': 'Pyrometallurgy',
        'desc': 'Smelting copper and native metals.'
    },
    'bronze': {
        'id': 'bronze', 'branch': 'mats', 'tier': 1, 'prereqs': ['metallurgy'],
        'cost': 450.0, 'boost': 0.08, 'display': 'Bronze & Alloys',
        'desc': 'Tin-copper alloying for hardened tools and structural arms.'
    },
    'steel': {
        'id': 'steel', 'branch': 'mats', 'tier': 2, 'prereqs': ['bronze'],
        'cost': 1800.0, 'boost': 0.14, 'display': 'Bessemer Steel',
        'desc': 'High-tensile iron-carbon alloys for heavy industry.'
    },
    'nanotech': {
        'id': 'nanotech', 'branch': 'mats', 'tier': 3, 'prereqs': ['steel'],
        'cost': 9000.0, 'boost': 0.22, 'display': 'Molecular Nanotechnology',
        'desc': 'Carbon nanotubes, metamaterials, and precise synthesis.'
    },
    'smart_matter': {
        'id': 'smart_matter', 'branch': 'mats', 'tier': 4, 'prereqs': ['nanotech'],
        'cost': 55000.0, 'boost': 0.32, 'display': 'Programmable Smart Matter',
        'desc': 'Self-assembling femtotech and ultra-dense structural lattice.'
    },

    # 5. Space & Megastructures Branch
    'astronomy': {
        'id': 'astronomy', 'branch': 'space', 'tier': 0, 'prereqs': [],
        'cost': 80.0, 'boost': 0.04, 'display': 'Celestial Astronomy',
        'desc': 'Planetary calendars and observational orbital tracking.'
    },
    'navigation': {
        'id': 'navigation', 'branch': 'space', 'tier': 1, 'prereqs': ['astronomy'],
        'cost': 450.0, 'boost': 0.08, 'display': 'Global Navigation',
        'desc': 'Sextants, chronometers, and trans-oceanic cartography.'
    },
    'telescopes': {
        'id': 'telescopes', 'branch': 'space', 'tier': 2, 'prereqs': ['navigation'],
        'cost': 1800.0, 'boost': 0.14, 'display': 'Optical & Radio Telescopes',
        'desc': 'Deep-sky spectroscopy and atmospheric observation.'
    },
    'rocketry': {
        'id': 'rocketry', 'branch': 'space', 'tier': 3, 'prereqs': ['telescopes'],
        'cost': 9000.0, 'boost': 0.22, 'display': 'Chemical Rocketry',
        'desc': 'Staged boosters, satellites, and interplanetary probes.'
    },
    'space_elev': {
        'id': 'space_elev', 'branch': 'space', 'tier': 4, 'prereqs': ['rocketry', 'nanotech'],
        'cost': 55000.0, 'boost': 0.35, 'display': 'Space Elevator',
        'desc': 'Equatorial tether providing cheap surface-to-orbit logistics.'
    },
    'dyson': {
        'id': 'dyson', 'branch': 'space', 'tier': 5, 'prereqs': ['space_elev', 'fusion'],
        'cost': 350000.0, 'boost': 0.50, 'display': 'Dyson Swarm Collector',
        'desc': 'Orbital star-harvesting megastructures and beam power.'
    }
}


class TechnologyEngine:
    """
    Legacy 26-node linear tech engine (superseded at runtime by
    `planet_sim.tech_emergence.CombinatorialTechEngine`).
    Kept for backwards compatibility; `TECH_TREE` remains the read-only
    canonical Base 26 catalog imported by `CombinatorialTechEngine`.
    """
    def __init__(self):
        self.unlocked = set()
        self.current_research = 'fire'
        self.accumulated_points = 0.0
        self.total_tech_level = 0.0

    def available_techs(self):
        """Returns list of tech IDs whose prerequisites are fully met."""
        available = []
        for tech_id, data in TECH_TREE.items():
            if tech_id not in self.unlocked:
                if all(req in self.unlocked for req in data['prereqs']):
                    available.append(tech_id)
        return available

    def progress_fraction(self):
        return len(self.unlocked) / float(len(TECH_TREE))

    def update(self, dt, population, instability):
        """
        DEPRECATED: Runtime ticks execute `CombinatorialTechEngine.update()`.
        Retained solely as a standalone fallback; returns unlocked tech events.
        """
        events = []
        
        # 1. Calculate research rate per year
        # Diminishing returns on raw population + literacy multiplier - instability penalty
        base_rate = (population ** 0.52) * 2.5e-4
        literacy_mult = 1.0 + 2.0 * self.progress_fraction()
        stability_factor = max(0.05, 1.0 - 0.75 * instability)
        
        rate = base_rate * literacy_mult * stability_factor
        self.accumulated_points += rate * dt

        # 2. Pick next research target if current is already unlocked or invalid
        avail = self.available_techs()
        if not avail:
            return events

        if self.current_research not in avail:
            # Prioritize lowest cost available tech
            avail.sort(key=lambda t: TECH_TREE[t]['cost'])
            self.current_research = avail[0]

        # 3. Check for tech unlock
        target_cost = TECH_TREE[self.current_research]['cost']
        if self.accumulated_points >= target_cost:
            self.accumulated_points -= target_cost
            unlocked_id = self.current_research
            self.unlocked.add(unlocked_id)
            
            # Recompute total tech level
            self.total_tech_level = sum(TECH_TREE[t]['boost'] for t in self.unlocked)
            
            tech_info = TECH_TREE[unlocked_id]
            events.append({
                'type': 'tech',
                'severity': 'minor',
                'id': unlocked_id,
                'name': tech_info['display'],
                'branch': tech_info['branch'],
                'msg': f"Scientific Breakthrough! Discovered: {tech_info['display']} ({tech_info['branch'].upper()} Tier {tech_info['tier']})."
            })
            
            # Select new target
            new_avail = self.available_techs()
            if new_avail:
                new_avail.sort(key=lambda t: TECH_TREE[t]['cost'])
                self.current_research = new_avail[0]
            else:
                self.current_research = None

        return events

    def to_dict(self):
        return {
            'unlocked': list(self.unlocked),
            'available': self.available_techs(),
            'current': self.current_research,
            'current_cost': TECH_TREE[self.current_research]['cost'] if self.current_research else 0,
            'points': round(self.accumulated_points, 1),
            'progress_fraction': round(self.progress_fraction(), 3),
            'total_tech_level': round(self.total_tech_level, 3)
        }
