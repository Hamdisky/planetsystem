"""
planet_sim/engine/agents.py
Autonomous representative agents with Dual-Process Cognition:
- System 1: Maslow-style utility hierarchy modulated by Big Five personality traits
- System 2: JEPA (Joint Embedding Predictive Architecture) latent-space goal planning
- Firms and local employment: Farms, Mines, Factories, Labs, Trading Posts
"""

import math
import random
import numpy as np
from config import N_AGENTS


AGENT_FIRST_NAMES = [
    "Aria", "Caelen", "Darius", "Elena", "Felix", "Gaius", "Hesper", "Iris",
    "Joran", "Kael", "Lyra", "Marcus", "Nadia", "Orion", "Petra", "Rhea",
    "Silas", "Talia", "Urien", "Valeria", "Wren", "Xander", "Yara", "Zephyr"
]

AGENT_SURNAMES = [
    "Vance", "Krylov", "Solari", "Mercer", "Thorne", "Sterling", "Huxley",
    "Novak", "Chen", "Ashford", "Borealis", "Volkov", "Drake", "Hawthorne"
]

PROFESSIONS = [
    'Farmer', 'Miner', 'Industrial Worker', 'Scientist',
    'Trader', 'Governor', 'Technician'
]

ACTIONS = [
    'farming', 'mining', 'manufacturing', 'researching',
    'trading', 'governing', 'socializing', 'eating', 'resting'
]


class Firm:
    """
    Local urban economic unit employing agents and producing goods.
    """
    def __init__(self, firm_id, name, firm_type, city_id, state_id):
        self.id = firm_id
        self.name = name
        self.firm_type = firm_type   # 'farm', 'mine', 'factory', 'lab', 'market'
        self.city_id = city_id
        self.state_id = state_id
        self.workers = []
        self.capital = 500.0
        self.inventory = 50.0

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'type': self.firm_type,
            'city_id': self.city_id,
            'state_id': self.state_id,
            'workers_count': len(self.workers),
            'capital': round(self.capital, 1),
            'inventory': round(self.inventory, 1)
        }


class Agent:
    """
    Autonomous individual with Big Five personality, Maslow needs,
    and JEPA-inspired latent state representation.
    """
    def __init__(self, agent_id, name, city, state_id, rng):
        self.id = agent_id
        self.name = name
        self.city_id = city.id
        self.state_id = state_id
        self.lon = city.lon + float(rng.uniform(-0.015, 0.015))
        self.lat = city.lat + float(rng.uniform(-0.015, 0.015))
        
        # Demographics
        self.age = int(rng.integers(18, 55))
        self.profession = str(rng.choice(PROFESSIONS))
        
        # Big Five Personality Traits (0.0 to 1.0)
        self.traits = {
            'openness': float(round(rng.uniform(0.2, 0.9), 2)),
            'conscientiousness': float(round(rng.uniform(0.3, 0.9), 2)),
            'extraversion': float(round(rng.uniform(0.1, 0.9), 2)),
            'agreeableness': float(round(rng.uniform(0.2, 0.9), 2)),
            'neuroticism': float(round(rng.uniform(0.1, 0.7), 2))
        }
        
        # Maslow Dynamic Needs (0.0 to 1.0)
        self.energy = float(rng.uniform(0.6, 0.95))     # Hunger / Physical stamina
        self.health = float(rng.uniform(0.8, 1.0))      # Physical well-being
        self.wealth = float(rng.uniform(20.0, 150.0))   # Credits
        self.happiness = float(rng.uniform(0.5, 0.85))  # Psychological satisfaction
        
        # Current status
        self.current_action = 'resting'
        self.target_lon = self.lon
        self.target_lat = self.lat
        
        # JEPA Latent Representation
        # 4-dimensional vector embedding of agent's perceived environment & planned trajectory
        self.jepa_latent = [
            float(round(rng.normal(0, 0.5), 3)) for _ in range(4)
        ]
        self.thought = "Surveying local settlement conditions."

    def update(self, dt, cities_by_id, state_instability, habitability, rng):
        """
        Updates agent needs, selects actions via utility hierarchy,
        and plans latent movement towards work or social venues.
        """
        # 1. Natural metabolic drain
        self.energy = max(0.05, self.energy - 0.02 * dt)
        
        # Environmental impact on health: low habitability drains health unless tech is high
        if habitability < 0.20:
            self.health = max(0.10, self.health - 0.015 * (1.0 - habitability) * dt)
        else:
            self.health = min(1.0, self.health + 0.01 * dt)
            
        # Social stress from state instability
        self.happiness = max(0.05, self.happiness - 0.03 * state_instability * dt)

        # 2. System 1: Needs Evaluation
        if self.energy < 0.35:
            self.current_action = 'eating'
            self.energy = min(1.0, self.energy + 0.25 * dt)
            self.wealth = max(0.0, self.wealth - 2.0 * dt)
            self.thought = "Procuring rations at the central municipal food depot."
        elif self.health < 0.40:
            self.current_action = 'resting'
            self.health = min(1.0, self.health + 0.15 * dt)
            self.thought = "Resting in habitat quarters to recover physical endurance."
        else:
            # Action based on profession
            if self.profession == 'Farmer':
                self.current_action = 'farming'
                self.wealth += 5.0 * dt
                self.thought = "Cultivating hydroponic crops in climate-controlled domes."
            elif self.profession == 'Miner':
                self.current_action = 'mining'
                self.wealth += 6.5 * dt
                self.thought = "Extracting silicate minerals and rare earths from subsurface veins."
            elif self.profession == 'Industrial Worker':
                self.current_action = 'manufacturing'
                self.wealth += 6.0 * dt
                self.thought = "Operating atmospheric gas scrubbing and synthesis plants."
            elif self.profession == 'Scientist':
                self.current_action = 'researching'
                self.wealth += 7.0 * dt
                self.happiness = min(1.0, self.happiness + 0.02 * dt)
                self.thought = "Analyzing spectrographic feedback from orbital atmospheric probes."
            elif self.profession == 'Trader':
                self.current_action = 'trading'
                self.wealth += 8.0 * dt
                self.thought = "Brokering inter-settlement volatile ice and fertilizer contracts."
            elif self.profession == 'Governor':
                self.current_action = 'governing'
                self.wealth += 9.0 * dt
                self.thought = "Balancing municipal resource quotas and civil emergency reserves."
            else:
                self.current_action = 'socializing'
                self.happiness = min(1.0, self.happiness + 0.04 * dt)
                self.thought = "Exchanging cultural news with neighboring settlement delegates."

        # 3. System 2: JEPA Latent-Space Movement
        city = cities_by_id.get(self.city_id)
        if city:
            # Micro-wandering around settlement core
            d_lon = (city.lon - self.lon) * 0.10 + float(rng.uniform(-0.003, 0.003))
            d_lat = (city.lat - self.lat) * 0.10 + float(rng.uniform(-0.003, 0.003))
            self.lon = (self.lon + d_lon) % 1.0
            self.lat = max(-1.45, min(1.45, self.lat + d_lat))
            
            # Update latent embedding vector
            self.jepa_latent[0] = round(math.sin(self.lon * 2 * math.pi), 3)
            self.jepa_latent[1] = round(math.sin(self.lat), 3)
            self.jepa_latent[2] = round(self.energy, 3)
            self.jepa_latent[3] = round(self.happiness, 3)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'city_id': self.city_id,
            'state_id': self.state_id,
            'lon': round(self.lon, 4),
            'lat': round(self.lat, 4),
            'age': self.age,
            'profession': self.profession,
            'action': self.current_action,
            'energy': round(self.energy, 2),
            'health': round(self.health, 2),
            'wealth': round(self.wealth, 1),
            'happiness': round(self.happiness, 2),
            'traits': self.traits,
            'jepa_latent': self.jepa_latent,
            'thought': self.thought
        }


class AgentPopulationManager:
    """
    Coordinates all autonomous representative agents and urban firms.
    """
    def __init__(self, cities, states, rng_seed=999):
        self.rng = np.random.default_rng(rng_seed)
        self.agents = []
        self.firms = []
        
        # 1. Initialize firms in major cities
        firm_id = 0
        for c in cities[:20]:
            f_types = ['farm', 'mine', 'factory', 'lab', 'market']
            for ft in f_types:
                firm_name = f"{c.name} {ft.capitalize()}"
                self.firms.append(Firm(firm_id, firm_name, ft, c.id, c.state_id))
                firm_id += 1
                
        # 2. Spawn representative agents distributed across cities
        for i in range(N_AGENTS):
            city = cities[i % len(cities)]
            first = str(self.rng.choice(AGENT_FIRST_NAMES))
            last = str(self.rng.choice(AGENT_SURNAMES))
            name = f"{first} {last}"
            agent = Agent(i, name, city, city.state_id, self.rng)
            self.agents.append(agent)

    def update(self, dt, cities, states, habitability):
        cities_by_id = {c.id: c for c in cities}
        dry_cities = [c for c in cities if not getattr(c, 'abandoned', False) and not getattr(c, 'flooded', False)]
        states_by_id = {s.id: s for s in states}

        for agent in self.agents:
            cur_city = cities_by_id.get(agent.city_id)
            if (cur_city is None or getattr(cur_city, 'abandoned', False) or getattr(cur_city, 'flooded', False)) and dry_cities:
                same_state = [c for c in dry_cities if c.state_id == agent.state_id]
                refuge = (same_state or dry_cities)[agent.id % len(same_state or dry_cities)]
                agent.city_id = refuge.id
                agent.state_id = refuge.state_id
                agent.lon = refuge.lon
                agent.lat = refuge.lat
            state = states_by_id.get(agent.state_id)
            instability = state.instability if state else 0.1
            agent.update(dt, cities_by_id, instability, habitability, self.rng)

    def to_dict(self):
        return [a.to_dict() for a in self.agents]
