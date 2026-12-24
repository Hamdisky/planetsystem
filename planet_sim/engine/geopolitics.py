"""
planet_sim/engine/geopolitics.py
Diplomacy, inter-state trade networks, geopolitical conflicts,
civilization milestone tracking, and chronological news feed management.
"""

import random
from config import MILESTONES, N_STATES


class GeopoliticalManager:
    def __init__(self, states, rng_seed=42):
        self.states = states
        self.rng = random.Random(rng_seed)
        # Relations matrix: -100 (Hostile / War) to +100 (Alliance)
        self.relations = {}
        for i in range(len(states)):
            for j in range(len(states)):
                if i != j:
                    self.relations[(i, j)] = 20.0  # Initial cautious peace
                    
        self.unlocked_milestones = set()
        self.milestone_years = {}
        self.active_wars = set()
        self.news_feed = []
        self.kg = None

    def attach_kg(self, kg):
        self.kg = kg

    def log_event(self, year, event_type, severity, msg, state_name=None, causes=None, metadata=None):
        """Adds a news item to the rolling event feed and logs RDF provenance."""
        event_id = None
        if self.kg is not None:
            event_id = self.kg.record_event(
                year, event_type, severity, msg,
                state_name=state_name, causes=causes, metadata=metadata
            )
        entry = {
            'event_id': event_id,
            'year': round(year, 1),
            'type': event_type,
            'severity': severity,  # 'minor', 'major', 'critical'
            'state_name': state_name,
            'causes': list(causes or []),
            'msg': msg
        }
        self.news_feed.insert(0, entry)
        if len(self.news_feed) > 500:
            self.news_feed.pop()
        return event_id

    def get_news_in_range(self, min_year=None, max_year=None, limit=250):
        """Returns logged events filtered by inclusive [min_year, max_year] Simulation Year range."""
        out = []
        for entry in self.news_feed:
            yr = float(entry.get('year', 0.0))
            if min_year is not None and yr < min_year:
                continue
            if max_year is not None and yr > max_year:
                continue
            out.append(entry)
            if len(out) >= limit:
                break
        return out

    def update(self, dt, year, planet, tech_engine, sdt_engine, total_system_pop=None):
        """
        Updates bilateral diplomatic trust, evaluates trade flow and conflict risk,
        and checks for civilization milestone progression.
        """
        # Ensure relations matrix includes any newly sovereign off-world states
        rng = getattr(self, 'rng', None)
        if rng is None:
            rng = random.Random(42)
            self.rng = rng
        for i in range(len(self.states)):
            for j in range(i + 1, len(self.states)):
                if (i, j) not in self.relations:
                    self.relations[(i, j)] = round(float(rng.uniform(-10.0, 25.0)), 1)
                if (j, i) not in self.relations:
                    self.relations[(j, i)] = self.relations[(i, j)]
        # 1. Update diplomacy & trade based on stability and ideological alignment
        for i, s1 in enumerate(self.states):
            for j, s2 in enumerate(self.states):
                if i >= j:
                    continue
                pair = (i, j)
                rev_pair = (j, i)
                current_rel = self.relations.get(pair, 20.0)
                
                # Ideological resonance: similar environmental stance builds trust
                alignment = 1.0 - abs(s1.environmental_stance - s2.environmental_stance)
                d_rel = (alignment * 2.0 - 0.8) * dt
                
                # High instability in either state creates friction & scapegoating
                if s1.instability > 0.65 or s2.instability > 0.65:
                    d_rel -= 3.0 * dt
                    
                new_rel = max(-100.0, min(100.0, current_rel + d_rel))
                self.relations[pair] = new_rel
                self.relations[rev_pair] = new_rel
                
                # War / conflict declaration
                if new_rel < -60.0 and current_rel >= -60.0:
                    self.active_wars.add(pair)
                    self.log_event(
                        year, 'war', 'critical',
                        f"Hostilities Erupted! {s1.name} and {s2.name} have entered active border conflict.",
                        state_name=s1.name,
                        causes=['high_psi_crisis', 'border_contagion']
                    )
                # Peace treaty
                elif new_rel > 40.0 and current_rel <= 40.0:
                    self.active_wars.discard(pair)
                    self.log_event(
                        year, 'peace', 'major',
                        f"Non-Aggression Pact signed between {s1.name} and {s2.name}.",
                        state_name=s1.name,
                        causes=['diplomatic_alignment']
                    )

        # 2. Check civilization milestones (system-wide population for K-1 / K-2!)
        total_pop = sum(s.population for s in self.states)
        eff_pop = max(total_pop, float(total_system_pop)) if total_system_pop is not None else total_pop
        avg_instab = sum(s.instability * s.population for s in self.states) / max(1.0, total_pop)
        
        k_float = float(getattr(tech_engine, 'kardashev_float', 0.10))
        for key, req in MILESTONES.items():
            if key in self.unlocked_milestones:
                continue
                
            # Check prerequisites
            if 'requires' in req:
                if not all(r in self.unlocked_milestones for r in req['requires']):
                    continue
            
            # Primary gate: continuous Sagan Kardashev float K(t); fallback: tech_tier
            k_min = req.get('kardashev_min')
            if k_min is not None:
                if k_float < float(k_min):
                    continue
            elif tech_engine.total_tech_level < req['tech_tier']:
                continue
            if eff_pop < req['pop_req']:
                continue
            if avg_instab > req['max_instab']:
                continue
            if planet.habitability < req['min_habit']:
                continue
                
            # Milestone achieved!
            self.unlocked_milestones.add(key)
            self.milestone_years[key] = year
            self.log_event(
                year, 'milestone', 'critical',
                f"HISTORIC ACHIEVEMENT: {req['label']} achieved in Year {int(year)}! {req['desc']}",
                causes=['technological_research']
            )

    def to_dict(self):
        # Format relations list
        rel_list = []
        for (i, j), score in self.relations.items():
            if i < j:
                rel_list.append({
                    'source': i,
                    'target': j,
                    'score': round(score, 1),
                    'status': 'Allied' if score > 50 else ('Hostile' if score < -30 else 'Neutral')
                })
        return {
            'relations': rel_list,
            'unlocked_milestones': list(self.unlocked_milestones),
            'milestone_years': {k: round(v, 1) for k, v in self.milestone_years.items()},
            'news': self.news_feed[:30]
        }
