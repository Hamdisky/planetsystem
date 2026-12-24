"""
planet_sim/engine/memetics.py
Cultural evolution, religious and ideological transmission across state networks,
environmental awareness, and autonomous civilization policy computation.
"""

import math
import random


class Meme:
    def __init__(self, name, category, env_stance, description):
        self.name = name
        self.category = category      # 'religion' or 'ideology'
        self.env_stance = env_stance  # -1.0 (anti-nature / hyper-industrial) to +1.0 (biocentric / preservationist)
        self.description = description
        self.adherents = set()        # State IDs


MEME_CATALOG = [
    # Religions / Spiritual Worldviews
    Meme("Biocentric Gaianism", "religion", +0.85, "Reverence for living ecosystems as sacred living organisms."),
    Meme("Solar Transcendence", "religion", +0.40, "Worship of the sun and cosmic order; favors orbital harmony."),
    Meme("Promethean Creed", "religion", -0.60, "Belief that raw nature exists solely to be conquered and reshaped."),
    Meme("Animist Communion", "religion", +0.70, "Spiritual kinship with planetary elements, winds, and waters."),
    Meme("Void Asceticism", "religion", -0.10, "Focus on spiritual detachment; largely indifferent to terrestrial ecology."),

    # Ideologies / Political Philosophies
    Meme("Techno-Ecological Synthesis", "ideology", +0.90, "Harnessing advanced engineering to nurture a stable biosphere."),
    Meme("Hyper-Industrial Productivism", "ideology", -0.80, "Prioritizing maximum GDP and resource extraction above all else."),
    Meme("Agrarian Traditionalism", "ideology", +0.30, "Preserving rural equilibrium and low-impact soil cultivation."),
    Meme("Technocratic Rationalism", "ideology", +0.50, "Data-driven systemic optimization of planetary carrying capacity."),
    Meme("Autarkic Extractionism", "ideology", -0.70, "Militarized state independence fueled by rapid fossil and mineral burn.")
]


class MemeticEngine:
    def __init__(self, rng_seed=777):
        self.rng = random.Random(rng_seed)
        self.memes = list(MEME_CATALOG)
        self.last_spread_year = 0.0

    def init_state_memes(self, states):
        """Initializes states with starting traditional cultural memes."""
        religions = [m for m in self.memes if m.category == 'religion']
        ideologies = [m for m in self.memes if m.category == 'ideology']
        
        for s in states:
            s.religion = self.rng.choice(religions)
            s.religion.adherents.add(s.id)
            s.ideology = self.rng.choice(ideologies)
            s.ideology.adherents.add(s.id)
            s.environmental_stance = 0.5 * (s.religion.env_stance + s.ideology.env_stance)

    def update(self, dt, year, states, climate_disasters, tech_engine):
        """
        Simulates cultural diffusion between states, awareness growth from disasters,
        and emergent societal policies.
        """
        events = []
        
        # 1. Awareness grows naturally with literacy/tech and sharply during disasters
        tech_frac = tech_engine.progress_fraction()
        for s in states:
            # Ensure newly sovereign off-world states have default memes (safe for legacy saves too)
            if getattr(s, 'religion', None) is None or getattr(s, 'ideology', None) is None:
                self.init_state_memes([s])
            # Baseline awareness drift from scientific understanding
            s.environmental_awareness = min(1.0, s.environmental_awareness + 0.003 * (1.0 + 2.0 * tech_frac) * dt)
            
            # Disaster shock: floods, heatwaves, famines awaken public concern
            if climate_disasters:
                s.environmental_awareness = min(1.0, s.environmental_awareness + 0.04 * len(climate_disasters))
                # Shocks can trigger conversion to ecological ideologies
                if s.environmental_awareness > 0.60 and s.environmental_stance < 0.2:
                    eco_ideology = next(m for m in self.memes if m.name == "Techno-Ecological Synthesis")
                    s.ideology = eco_ideology
                    rel_stance = s.religion.env_stance if getattr(s, 'religion', None) is not None else 0.0
                    s.environmental_stance = 0.5 * (rel_stance + s.ideology.env_stance)
                    events.append({
                        'type': 'meme',
                        'severity': 'minor',
                        'msg': f"Cultural Shift in {s.name}! Climate pressures prompted adoption of {eco_ideology.name}."
                    })

        # 2. Diffusion across borders every ~5 years
        if year - self.last_spread_year >= 5.0:
            self.last_spread_year = year
            source = self.rng.choice(states)
            target = self.rng.choice(states)
            
            if source.id != target.id and source.development > target.development:
                # Prestige-biased cultural transmission (null-safe for newly spawned / legacy states)
                if getattr(source, 'ideology', None) is None:
                    self.init_state_memes([source])
                if getattr(target, 'religion', None) is None:
                    self.init_state_memes([target])
                if self.rng.random() < 0.35 and source.ideology is not None:
                    target.ideology = source.ideology
                    rel_stance = target.religion.env_stance if getattr(target, 'religion', None) is not None else 0.0
                    target.environmental_stance = 0.5 * (rel_stance + target.ideology.env_stance)
                    events.append({
                        'type': 'culture',
                        'severity': 'minor',
                        'msg': f"Ideological Diffusion: {source.name}'s ideas ({source.ideology.name}) took root in {target.name}."
                    })

        return events

    def compute_civilization_desired_sliders(self, states, planet):
        """
        Computes what the civilization collectively desires based on population-weighted
        environmental awareness and stance.
        """
        total_pop = sum(s.population for s in states) or 1.0
        avg_awareness = sum(s.environmental_awareness * s.population for s in states) / total_pop
        avg_stance = sum(s.environmental_stance * s.population for s in states) / total_pop
        
        # If awareness is low, society makes no organized terraforming demands
        if avg_awareness < 0.05:
            return {
                'gh': 0.0, 'ox': 0.0, 'wa': 0.0, 'mir': 0.0,
                'avg_awareness': avg_awareness, 'avg_stance': avg_stance
            }
            
        # Target CO2 based on environmental stance
        # Pro-nature wants stable climate around ~1.2; extractionist pushes industrial heat
        target_co2 = 1.45 - 0.50 * avg_stance
        co2_gap = target_co2 - planet.co2
        gh = min(1.0, max(0.0, co2_gap / 0.30)) * avg_awareness if co2_gap > 0.02 else 0.0
        
        # Oxygen: society always desires breathable atmosphere (0.21)
        o2_gap = 0.209 - planet.oxygen
        ox = min(1.0, max(0.0, o2_gap * 5.0)) * avg_awareness if o2_gap > 0.005 else 0.0
        
        # Water: society desires liquid oceans
        wa_gap = 0.65 - planet.water_liquid
        wa = min(1.0, max(0.0, wa_gap * 2.0)) * avg_awareness if wa_gap > 0.02 else 0.0
        
        # Mirror: regulate towards 288 Kelvin
        target_T = 288.15 - 4.0 * avg_stance
        temp_err = planet.temperature - target_T
        if abs(temp_err) < 4.0:
            mir = 0.0
        else:
            mir = min(1.0, max(-1.0, temp_err / 25.0)) * avg_awareness
            
        return {
            'gh': round(gh, 3),
            'ox': round(ox, 3),
            'wa': round(wa, 3),
            'mir': round(mir, 3),
            'avg_awareness': round(avg_awareness, 3),
            'avg_stance': round(avg_stance, 3)
        }
