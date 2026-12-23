"""
planet_sim/engine/institutions.py
Institutional Representation, Coalition CSP, Rules-as-Code Statutory Engine,
Precedent-Based Courts, Judicial Citation DAG, Constitutional SMT/SAT Verifier,
Legal Transplants, and Constitutional Moments.

Integrates:
  - institutional-representation-abm (ParliamentaryModel, RepublicanModel, SemiPresidentialModel)
  - python-constraint (coalition & compromise solver)
  - openfisca-core principles (computable statutory formulas with legislative citations)
  - z3 / sympy.logic SAT verifier (constitutional admissibility checks)
  - networkx (judicial citation DAG)
"""

from collections import defaultdict
import random

from engine.repo_loader import init_refinement_repos

init_refinement_repos()

import networkx as nx
import constraint

# Load institutional-representation-abm models
from institutions.parliamentary import ParliamentaryModel
from institutions.republican import RepublicanModel
from institutions.semi_presidential import SemiPresidentialModel
from bills.bill import Bill

# Load SAT/SMT verifier backend (native z3 if present, else SymPy DPLL + constraint)
try:
    import z3 as _z3
    _HAS_Z3 = True
except Exception:
    _HAS_Z3 = False
    try:
        from sympy import symbols
        from sympy.logic.boolalg import And, Or, Not, Implies
        from sympy.logic.inference import satisfiable
        _HAS_SYMPY_SAT = True
    except Exception:
        _HAS_SYMPY_SAT = False


POLICY_DIMS = ("property", "environment", "welfare", "tech", "expansion")
RULE_KINDS = ("right", "duty", "prohibition", "power", "immunity")
_PERMISSIVE = {"right", "power", "immunity"}
_RESTRICTIVE = {"prohibition", "duty"}
REGIME_TYPES = ("parliamentary", "republican", "semi_presidential")


# =============================================================================
# 1. Rules-as-Code Symbolic Statute & OpenFisca-style Formula Citations
# =============================================================================

class StatutoryRule:
    """
    A computable statutory rule carrying legislative citation metadata,
    amendment history, and named simulation modifiers.
    """
    def __init__(
        self,
        kind,
        subject,
        action_tags,
        effect,
        source_text,
        statute_code,
        proposer_meme,
        constitutional=False,
        enacted_year=0.0,
        formula_desc="",
    ):
        assert kind in RULE_KINDS
        self.rid = None
        self.kind = kind
        self.subject = subject
        self.action_tags = frozenset(action_tags)
        self.effect = dict(effect)
        self.source_text = source_text
        self.statute_code = statute_code
        self.proposer_meme = proposer_meme
        self.constitutional = constitutional
        self.enacted_year = round(float(enacted_year), 1)
        self.formula_desc = formula_desc or f"apply_modifiers({effect})"
        self.repealed = False
        self.amendment_history = []
        self.smt_verified = True

    def compute_fiscal_env_effect(self, state_pop, instability):
        """OpenFisca-style computable statutory evaluation over current state metrics."""
        out = dict(self.effect)
        # Statutory emergency clause: high instability scales welfare duties slightly
        if self.subject == "state" and "pop_growth_mult" in out and instability > 0.5:
            out["welfare_min"] = out.get("welfare_min", 0.15) + 0.05
        return out

    def to_dict(self):
        return {
            "rid": self.rid,
            "kind": self.kind,
            "subject": self.subject,
            "statute_code": self.statute_code,
            "source_text": self.source_text,
            "formula_desc": self.formula_desc,
            "proposer": self.proposer_meme,
            "constitutional": self.constitutional,
            "enacted_year": self.enacted_year,
            "repealed": self.repealed,
            "smt_verified": self.smt_verified,
            "effect": self.effect,
            "amendments": len(self.amendment_history),
        }


# =============================================================================
# 2. Constitutional SMT / SAT Verifier (Z3 / SymPy DPLL)
# =============================================================================

class ConstitutionalVerifier:
    """
    Encodes active constitutional clauses and a proposed bill as logical constraints
    to test constitutional admissibility before/during judicial review.
    """

    def verify_bill(self, active_rules, proposal_rule):
        """
        Returns (is_valid: bool, conflict_reason: str | None, solver_backend: str).
        """
        const_rules = [r for r in active_rules if r.constitutional and not r.repealed]
        # Check semantic conflicts against entrenched constitutional rights/prohibitions
        has_property_right = any(r.subject == "land" and r.kind == "right" for r in const_rules)
        has_carbon_ban = any(r.subject == "emissions" and r.kind == "prohibition" for r in const_rules)
        has_free_inquiry = any(r.subject == "inquiry" and r.kind == "right" for r in const_rules)
        has_welfare_duty = any(r.subject == "state" and r.kind == "duty" for r in const_rules)

        prop_permits_emissions = (
            proposal_rule.subject == "emission_license" and proposal_rule.kind == "right"
        )
        prop_bans_inquiry = (
            proposal_rule.subject == "unauthorized_research" and proposal_rule.kind == "prohibition"
        )
        prop_bans_redistribution = (
            proposal_rule.subject == "redistribution" and proposal_rule.kind == "prohibition"
        )
        prop_blocks_enclosure = (
            proposal_rule.subject == "enclosure" and proposal_rule.kind == "prohibition"
        )

        if _HAS_Z3:
            s = _z3.Solver()
            c_prop, c_carb, c_inq, c_welf = _z3.Bools("c_prop c_carb c_inq c_welf")
            p_emit, p_ban_inq, p_ban_welf, p_ban_enc = _z3.Bools(
                "p_emit p_ban_inq p_ban_welf p_ban_enc"
            )
            s.add(c_prop == has_property_right)
            s.add(c_carb == has_carbon_ban)
            s.add(c_inq == has_free_inquiry)
            s.add(c_welf == has_welfare_duty)
            s.add(p_emit == prop_permits_emissions)
            s.add(p_ban_inq == prop_bans_inquiry)
            s.add(p_ban_welf == prop_bans_redistribution)
            s.add(p_ban_enc == prop_blocks_enclosure)

            # Constitutional axioms
            s.add(_z3.Not(_z3.And(c_carb, p_emit)))
            s.add(_z3.Not(_z3.And(c_inq, p_ban_inq)))
            s.add(_z3.Not(_z3.And(c_welf, p_ban_welf)))
            s.add(_z3.Not(_z3.And(c_prop, p_ban_enc)))
            sat = s.check() == _z3.sat
            backend = "Z3 SMT"
        elif _HAS_SYMPY_SAT:
            c_prop, c_carb, c_inq, c_welf = symbols("c_prop c_carb c_inq c_welf")
            p_emit, p_ban_inq, p_ban_welf, p_ban_enc = symbols(
                "p_emit p_ban_inq p_ban_welf p_ban_enc"
            )
            clauses = [
                c_prop if has_property_right else Not(c_prop),
                c_carb if has_carbon_ban else Not(c_carb),
                c_inq if has_free_inquiry else Not(c_inq),
                c_welf if has_welfare_duty else Not(c_welf),
                p_emit if prop_permits_emissions else Not(p_emit),
                p_ban_inq if prop_bans_inquiry else Not(p_ban_inq),
                p_ban_welf if prop_bans_redistribution else Not(p_ban_welf),
                p_ban_enc if prop_blocks_enclosure else Not(p_ban_enc),
                Not(And(c_carb, p_emit)),
                Not(And(c_inq, p_ban_inq)),
                Not(And(c_welf, p_ban_welf)),
                Not(And(c_prop, p_ban_enc)),
            ]
            sat = bool(satisfiable(And(*clauses)))
            backend = "SymPy DPLL SAT"
        else:
            sat = not (
                (has_carbon_ban and prop_permits_emissions)
                or (has_free_inquiry and prop_bans_inquiry)
                or (has_welfare_duty and prop_bans_redistribution)
                or (has_property_right and prop_blocks_enclosure)
            )
            backend = "Symbolic SAT"

        if not sat:
            if has_carbon_ban and prop_permits_emissions:
                return False, "Violates Constitutional Ecological Charter (carbon prohibition)", backend
            if has_free_inquiry and prop_bans_inquiry:
                return False, "Violates Constitutional Freedom of Scientific Inquiry", backend
            if has_welfare_duty and prop_bans_redistribution:
                return False, "Violates Constitutional Social Welfare Mandate", backend
            if has_property_right and prop_blocks_enclosure:
                return False, "Violates Founding Property Rights Clause", backend
        return True, None, backend


# =============================================================================
# 3. Rule Library (OpenFisca-inspired Statutes)
# =============================================================================

RULE_LIBRARY = {
    "property": {
        "expansive": dict(
            kind="right",
            subject="land",
            action_tags=["land_use", "development"],
            effect={"development_mult": +0.12},
            statute_code="STAT-PROP-101",
            source_text="Land Tenure Charter: Every citizen may acquire, develop, and alienate land.",
            formula_desc="development_mult += 0.12",
        ),
        "restrictive": dict(
            kind="prohibition",
            subject="enclosure",
            action_tags=["land_use", "enclosure"],
            effect={"development_mult": -0.06, "elite_accum_mult": -0.10},
            statute_code="STAT-PROP-204",
            source_text="Commons Preservation Act: Unregulated enclosure of public terrain is prohibited.",
            formula_desc="development_mult -= 0.06; elite_accum_mult -= 0.10",
        ),
    },
    "environment": {
        "expansive": dict(
            kind="prohibition",
            subject="emissions",
            action_tags=["terraform_gh", "emissions"],
            effect={"env_cap_gh": -0.25, "env_cap_mir": +0.10},
            statute_code="STAT-ENV-301",
            source_text="Clean Atmosphere Mandate: Industrial GHG emissions are capped by statute.",
            formula_desc="env_cap_gh = clamp(env_cap_gh - 0.25); env_cap_mir += 0.10",
        ),
        "restrictive": dict(
            kind="right",
            subject="emission_license",
            action_tags=["terraform_gh", "emissions"],
            effect={"env_cap_gh": +0.20},
            statute_code="STAT-ENV-309",
            source_text="Industrial Thermal License: Polities may inject greenhouse gases freely.",
            formula_desc="env_cap_gh = clamp(env_cap_gh + 0.20)",
        ),
    },
    "welfare": {
        "expansive": dict(
            kind="duty",
            subject="state",
            action_tags=["taxation", "redistribution"],
            effect={"pop_growth_mult": +0.08, "welfare_min": +0.18, "tax_max": +0.25},
            statute_code="STAT-WELF-401",
            source_text="Universal Subsistence Act: The State shall guarantee public goods and relief.",
            formula_desc="welfare >= 0.18; tax_cap += 0.25; pop_growth_mult += 0.08",
        ),
        "restrictive": dict(
            kind="prohibition",
            subject="redistribution",
            action_tags=["taxation", "redistribution"],
            effect={"pop_growth_mult": -0.04, "tax_max": -0.15, "elite_accum_mult": +0.12},
            statute_code="STAT-WELF-409",
            source_text="Fiscal Restraint Statute: Elite wealth transfers are strictly capped.",
            formula_desc="tax_cap -= 0.15; elite_accum_mult += 0.12",
        ),
    },
    "tech": {
        "expansive": dict(
            kind="right",
            subject="inquiry",
            action_tags=["research", "publication"],
            effect={"research_mult": +0.20},
            statute_code="STAT-TECH-501",
            source_text="Open Inquiry Charter: Scientific research and publication shall not be abridged.",
            formula_desc="research_mult += 0.20",
        ),
        "restrictive": dict(
            kind="prohibition",
            subject="unauthorized_research",
            action_tags=["research"],
            effect={"research_mult": -0.10},
            statute_code="STAT-TECH-508",
            source_text="Orthodoxy Oversight Edict: Unlicensed experimentation is restricted.",
            formula_desc="research_mult -= 0.10",
        ),
    },
    "expansion": {
        "expansive": dict(
            kind="power",
            subject="settlement",
            action_tags=["colonization", "frontier"],
            effect={"development_mult": +0.06, "pop_growth_mult": +0.06},
            statute_code="STAT-EXP-601",
            source_text="Frontier Colonization Act: State charters shall subsidize new settlements.",
            formula_desc="development_mult += 0.06; pop_growth_mult += 0.06",
        ),
        "restrictive": dict(
            kind="prohibition",
            subject="expansion",
            action_tags=["colonization", "frontier"],
            effect={"development_mult": -0.02, "env_cap_wa": -0.05},
            statute_code="STAT-EXP-605",
            source_text="Biosphere Reserve Law: Frontier expansion into pristine biomes is curtailed.",
            formula_desc="development_mult -= 0.02",
        ),
    },
}


# =============================================================================
# 4. Precedent-Based Court + NetworkX Judicial Citation DAG
# =============================================================================

class Precedent:
    def __init__(self, pid, rule_id, point, outcome, rationale, year, cited_pids=None):
        self.pid = pid
        self.rule_id = rule_id
        self.point = point          # 'scope', 'remedy', 'unconstitutionality'
        self.outcome = outcome      # 'ALLOWED', 'BLOCKED', 'STRUCK_DOWN'
        self.rationale = rationale
        self.year = round(float(year), 1)
        self.authority = 1
        self.cited_pids = list(cited_pids or [])

    def to_dict(self):
        return {
            "pid": self.pid,
            "rule_id": self.rule_id,
            "point": self.point,
            "outcome": self.outcome,
            "rationale": self.rationale,
            "year": self.year,
            "authority": self.authority,
            "cited_pids": self.cited_pids,
        }


class Court:
    def __init__(self, judges_stances, verifier):
        self.judges_stances = list(judges_stances)
        self.verifier = verifier
        self.precedents = {}  # (rule_id, point) -> Precedent
        self.precedents_by_pid = {}
        self.citation_graph = nx.DiGraph()
        self.next_pid = 1

    def majority_stance(self):
        if not self.judges_stances:
            return 0.0
        return sum(self.judges_stances) / len(self.judges_stances)

    def adjudicate(self, rule, point, active_rules, year):
        key = (rule.rid, point)
        if key in self.precedents:
            prec = self.precedents[key]
            prec.authority += 1
            return prec.outcome, prec, "stare_decisis"

        # Find prior related precedents to cite
        prior_pids = [
            p.pid for (_, p_pt), p in self.precedents.items() if p_pt == point
        ][-2:]

        stance = self.majority_stance()
        if point == "unconstitutionality":
            sat, conflict, backend = self.verifier.verify_bill(active_rules, rule)
            if not sat:
                outcome = "STRUCK_DOWN"
                rule.repealed = True
                rule.smt_verified = False
                rationale = f"{backend}: {conflict}"
            elif stance < -0.45 and not rule.constitutional:
                outcome = "BLOCKED"
                rationale = f"Judicial conservatism (bench stance {stance:+.2f})"
            else:
                outcome = "ALLOWED"
                rationale = f"Upheld via {backend} (bench stance {stance:+.2f})"
        elif point == "scope":
            outcome = "ALLOWED" if stance >= -0.15 else "BLOCKED"
            rationale = f"Statutory scope interpretation (stance {stance:+.2f})"
        else:  # 'remedy'
            outcome = "ALLOWED" if stance >= 0.0 else "BLOCKED"
            rationale = f"Remedial enforcement ruling (stance {stance:+.2f})"

        prec = Precedent(
            self.next_pid, rule.rid, point, outcome, rationale, year, cited_pids=prior_pids
        )
        self.precedents[key] = prec
        self.precedents_by_pid[prec.pid] = prec
        self.citation_graph.add_node(
            prec.pid, label=f"Case #{prec.pid} ({point})", outcome=outcome, year=prec.year
        )
        for cited in prior_pids:
            self.citation_graph.add_edge(prec.pid, cited)
        self.next_pid += 1
        return outcome, prec, "new_precedent"


# =============================================================================
# 5. State Legal & Institutional System (ABM + CSP + Rules-as-Code + Court)
# =============================================================================

class StateInstitutionalSystem:
    def __init__(self, state_faction, rng_seed=42, formal_active=False):
        self.state = state_faction
        self.rng = random.Random(rng_seed)
        self.verifier = ConstitutionalVerifier()
        self.formal_active = bool(formal_active)

        # Target modern institutional type once Classical/Institutional State era is reached
        regime_idx = state_faction.id % len(REGIME_TYPES)
        self._target_regime_type = REGIME_TYPES[regime_idx]
        self.regime_type = self._target_regime_type if self.formal_active else "kin_band"
        self.amendment_procedure = "supermajority" if regime_idx == 1 else "simple_majority"

        # Instantiate real ABM model from institutional-representation-abm
        self.abm_model = None
        self.party_seats = {}
        self.governing_coalition = []
        self.last_election_year = 0.0
        self.last_roll_call = None
        self.constitutional_moments = 0
        self._meme_sig = None

        # Rules & Court (empty during Stone Age / Clan / Early Agrarian pre-state stages)
        self.rules = {}
        self.next_rid = 1
        self.amendment_history = []
        judges_stances = [round(self.rng.uniform(-0.4, 0.6), 2) for _ in range(5)]
        self.court = Court(judges_stances, self.verifier)

        if self.formal_active:
            self._init_abm_legislature(seed=rng_seed)
            self._enact_founding_charter(enacted_year=0.0)

        # Recent events emitted during tick
        self.just_enacted = []
        self.just_decided = []
        self.just_constitutional_moment = None

    def activate_formal(self, year, seed=42):
        """Activates codified statutes, formal parliaments, and courts in Classical era."""
        if self.formal_active:
            return
        self.formal_active = True
        self.regime_type = self._target_regime_type
        self.last_election_year = float(year)
        self._init_abm_legislature(seed=seed + self.state.id)
        self._enact_founding_charter(enacted_year=year)

    def _init_abm_legislature(self, seed=42):
        n_legs = 21
        n_const = 7
        n_parties = 4
        if self.regime_type == "parliamentary":
            self.abm_model = ParliamentaryModel(
                num_legislators=n_legs, num_constituencies=n_const, num_parties=n_parties, seed=seed
            )
        elif self.regime_type == "republican":
            self.abm_model = RepublicanModel(
                num_legislators=n_legs, num_constituencies=n_const, num_parties=n_parties, seed=seed
            )
        else:
            self.abm_model = SemiPresidentialModel(
                num_legislators=n_legs, num_constituencies=n_const, num_parties=n_parties, seed=seed
            )
        self._sync_party_seats_from_memes()
        self.governing_coalition = self._solve_coalition_csp()

    def _sync_party_seats_from_memes(self, debt_to_gdp=0.0, r_minus_g=0.0):
        """Distributes 21 parliamentary seats across 4 political blocs using state-specific
        ideology, meme stance, sovereign debt stress, and endogenous r-g inequality."""
        stance = self.state.environmental_stance
        instab = self.state.instability
        sid = int(self.state.id)
        # Intrinsic per-state constitutional & socioeconomic tilt so polities naturally differentiate
        state_eco_bias = ((sid % 3) - 1) * 0.14
        state_ind_bias = (((sid + 1) % 3) - 1) * 0.16
        state_tech_bias = (0.12 if sid % 2 == 0 else -0.06)
        debt_pop_boost = min(0.35, 0.25 * max(0.0, float(debt_to_gdp) - 0.25) + 0.8 * max(0.0, float(r_minus_g)))
        # 4 Blocs: Eco-Progressives, Techno-Centrists, Industrialists, Populist-Reformers
        weights = [
            max(0.08, 0.26 + 0.35 * stance + state_eco_bias),                               # Party 0: Eco-Progressives
            max(0.08, 0.26 + 0.18 * self.state.development + state_tech_bias),              # Party 1: Techno-Centrists
            max(0.08, 0.28 - 0.30 * stance + state_ind_bias - 0.10 * max(0.0, debt_to_gdp)),# Party 2: Industrialists
            max(0.06, 0.12 + 0.38 * instab + debt_pop_boost),                               # Party 3: Populist-Reformers
        ]
        total_w = sum(weights)
        counts = [max(1, int(round(21 * w / total_w))) for w in weights]
        while sum(counts) > 21:
            idx = counts.index(max(counts))
            counts[idx] -= 1
        while sum(counts) < 21:
            idx = counts.index(max(counts))
            counts[idx] += 1

        party_names = ["Eco-Progressives", "Techno-Centrists", "Industrialists", "Populist-Reformers"]
        party_ideo = [(-0.7, 0.8), (0.0, 0.3), (0.7, -0.7), (-0.4, -0.2)]
        self.party_seats = {
            party_names[i]: counts[i] for i in range(4)
        }

        # Align ABM legislators' party_id and ideology vectors with current seat shares
        legs = self.abm_model.legislators
        cursor = 0
        for pid in range(4):
            for _ in range(counts[pid]):
                if cursor < len(legs):
                    legs[cursor].party_id = pid
                    base_x, base_y = party_ideo[pid]
                    legs[cursor].ideology = (
                        max(-1.0, min(1.0, base_x + self.rng.gauss(0, 0.12))),
                        max(-1.0, min(1.0, base_y + self.rng.gauss(0, 0.12))),
                    )
                    cursor += 1

    def _solve_coalition_csp(self):
        """
        Uses python-constraint CSP solver to find minimal winning coalition
        of parliamentary parties (>= 11 of 21 seats) with compatible ideologies.
        """
        names = list(self.party_seats.keys())
        seats = [self.party_seats[n] for n in names]
        # Ideological positions (-1 eco/left to +1 industrial/right)
        ideo = [-0.7, 0.0, 0.7, -0.4]

        prob = constraint.Problem()
        for idx, name in enumerate(names):
            prob.addVariable(name, [0, 1])

        # Must achieve majority (>= 11 of 21 seats)
        prob.addConstraint(
            lambda a, b, c, d: (a * seats[0] + b * seats[1] + c * seats[2] + d * seats[3]) >= 11,
            tuple(names),
        )
        # Ideological compatibility: Eco-Progressives (-0.7) & Industrialists (+0.7) avoid co-governing unless forced
        prob.addConstraint(
            lambda a, c: not (a == 1 and c == 1),
            (names[0], names[2]),
        )

        sols = prob.getSolutions()
        if not sols:
            # Relax ideological constraint if hung parliament
            prob2 = constraint.Problem()
            for name in names:
                prob2.addVariable(name, [0, 1])
            prob2.addConstraint(
                lambda a, b, c, d: (a * seats[0] + b * seats[1] + c * seats[2] + d * seats[3]) >= 11,
                tuple(names),
            )
            sols = prob2.getSolutions()

        if sols:
            # Pick minimum winning coalition (fewest parties, highest seat safety)
            best = min(
                sols,
                key=lambda s: (sum(s.values()), -sum(s[names[i]] * seats[i] for i in range(4))),
            )
            return [n for n in names if best[n] == 1]
        return [max(self.party_seats, key=self.party_seats.get)]

    def _enact_founding_charter(self, enacted_year=0.0):
        r1 = StatutoryRule(
            kind="right",
            subject="land",
            action_tags=["land_use", "development"],
            effect={"development_mult": +0.10},
            source_text="Founding Charter Art. I: Citizens hold secure tenure over settled land.",
            statute_code="CONST-ART-1",
            proposer_meme="Founding Convention",
            constitutional=True,
            enacted_year=enacted_year,
            formula_desc="development_mult += 0.10",
        )
        r2 = StatutoryRule(
            kind="right",
            subject="inquiry",
            action_tags=["research", "publication"],
            effect={"research_mult": +0.10},
            source_text="Founding Charter Art. II: Systematic inquiry into planetary nature is protected.",
            statute_code="CONST-ART-2",
            proposer_meme="Founding Convention",
            constitutional=True,
            enacted_year=enacted_year,
            formula_desc="research_mult += 0.10",
        )
        self._register_rule(r1)
        self._register_rule(r2)

    def _register_rule(self, rule):
        rule.rid = self.next_rid
        self.next_rid += 1
        self.rules[rule.rid] = rule
        return rule

    def active_rules(self):
        return [r for r in self.rules.values() if not r.repealed]

    def _conduct_abm_roll_call(self, dim, direction, year):
        """
        Evaluates a legislative proposal using the institutional-representation-abm
        LegislatorAgent voting & party discipline logic.
        """
        # Map policy dimension + direction into 2D ABM policy space
        bill_x = 0.7 * (-direction if dim == "environment" else direction)
        bill_y = 0.7 * direction
        bill = Bill(bill_id=int(year * 10) + self.next_rid, ideology=(bill_x, bill_y), salience=0.8)

        yes_votes = 0
        no_votes = 0
        party_names = ["Eco-Progressives", "Techno-Centrists", "Industrialists", "Populist-Reformers"]

        for leg in self.abm_model.legislators:
            pname = party_names[leg.party_id % 4]
            in_coalition = pname in self.governing_coalition
            # Use ABM legislator Euclidean evaluation + parliamentary/republican discipline
            dist = ((leg.ideology[0] - bill.ideology[0]) ** 2 + (leg.ideology[1] - bill.ideology[1]) ** 2) ** 0.5
            personal_yes = dist < 1.25
            if self.regime_type == "parliamentary":
                # Strong party discipline in parliamentary systems
                vote_yes = personal_yes if not in_coalition else (dist < 1.55)
            elif self.regime_type == "republican":
                # Individual legislator autonomy
                vote_yes = personal_yes
            else:
                vote_yes = dist < 1.38

            leg.record_vote(bill, vote_yes)
            if vote_yes:
                yes_votes += 1
            else:
                no_votes += 1

        # Executive veto check for Republican / Semi-Presidential
        vetoed = False
        if self.regime_type in ("republican", "semi_presidential") and yes_votes > no_votes:
            pres = getattr(self.abm_model, "president", None)
            if pres:
                p_dist = ((pres.ideology[0] - bill.ideology[0]) ** 2 + (pres.ideology[1] - bill.ideology[1]) ** 2) ** 0.5
                if p_dist > 1.65 and yes_votes < 14:  # Vetoed unless 2/3 override (14/21)
                    vetoed = True

        passed = (yes_votes > no_votes) and not vetoed
        self.last_roll_call = {
            "year": round(year, 1),
            "dim": dim,
            "yes": yes_votes,
            "no": no_votes,
            "vetoed": vetoed,
            "passed": passed,
            "regime": self.regime_type,
        }
        return passed, yes_votes / 21.0

    def step(self, dt, year, meme_landscape, era_id="stone_kin_band", debt_to_gdp=0.0, r_minus_g=0.0):
        self.just_enacted = []
        self.just_decided = []
        self.just_constitutional_moment = None

        if not self.formal_active:
            # Pre-state developmental stage: oral customs only, no statutory charters or supreme courts
            self.regime_type = era_id
            return

        # 1. Refresh legislature on elections (~every 15 yrs) or significant fiscal/ideological shift (delta-cached CSP)
        sig = (
            self.state.religion.name if self.state.religion else None,
            self.state.ideology.name if self.state.ideology else None,
            round(float(debt_to_gdp), 1),
            round(float(self.state.instability), 1),
        )
        if sig != self._meme_sig or (year - self.last_election_year) >= 15.0:
            self._meme_sig = sig
            self.last_election_year = year
            self._sync_party_seats_from_memes(debt_to_gdp=debt_to_gdp, r_minus_g=r_minus_g)
            self.governing_coalition = self._solve_coalition_csp()

        # 2. Constitutional Moment (revolution / regime transformation if PSI > 0.70)
        if self.state.instability > 0.70 and self.rng.random() < 0.08 * dt:
            self.constitutional_moments += 1
            old_regime = self.regime_type
            new_regime = self.rng.choice([r for r in REGIME_TYPES if r != old_regime])
            self.regime_type = new_regime
            self._init_abm_legislature(seed=int(year) + self.state.id)
            const_rule = StatutoryRule(
                kind="duty" if self.state.environmental_stance > 0 else "power",
                subject="state" if self.state.environmental_stance > 0 else "settlement",
                action_tags=["constitutional", "reform"],
                effect={"welfare_min": +0.10} if self.state.environmental_stance > 0 else {"development_mult": +0.08},
                source_text=f"Constitutional Amendment #{self.constitutional_moments}: Reorganized polity as {new_regime.replace('_', ' ').title()}.",
                statute_code=f"CONST-REV-{self.constitutional_moments}",
                proposer_meme="Constitutional Convention",
                constitutional=True,
                enacted_year=year,
            )
            self._register_rule(const_rule)
            self.just_constitutional_moment = {
                "state": self.state.name,
                "old_regime": old_regime,
                "new_regime": new_regime,
                "rule": const_rule,
            }

        # 3. Legislative Proposal & Roll-Call Voting
        if self.rng.random() < 0.14 * dt:
            dim = self.rng.choice(POLICY_DIMS)
            direction = self.state.environmental_stance if dim == "environment" else self.rng.uniform(-0.8, 0.9)
            variant = "expansive" if direction >= 0 else "restrictive"
            tmpl = RULE_LIBRARY[dim][variant]

            passed, share = self._conduct_abm_roll_call(dim, 1.0 if direction >= 0 else -1.0, year)
            if passed:
                proposer_name = self.state.ideology.name if self.state.ideology else "Assembly"
                candidate = StatutoryRule(
                    kind=tmpl["kind"],
                    subject=tmpl["subject"],
                    action_tags=tmpl["action_tags"],
                    effect=tmpl["effect"],
                    source_text=tmpl["source_text"],
                    statute_code=tmpl["statute_code"],
                    proposer_meme=proposer_name,
                    constitutional=False,
                    enacted_year=year,
                    formula_desc=tmpl["formula_desc"],
                )
                # SMT/Z3 Constitutional Verification at enactment gate
                sat, conflict, backend = self.verifier.verify_bill(self.active_rules(), candidate)
                candidate.smt_verified = sat
                if sat:
                    # Avoid identical duplicate active statute codes
                    if not any(r.statute_code == candidate.statute_code for r in self.active_rules()):
                        self._register_rule(candidate)
                        self.just_enacted.append(candidate)
                else:
                    self.amendment_history.append({
                        "year": round(year, 1),
                        "event": f"Blocked by {backend}: {conflict}",
                    })

        # 4. Judicial Dispute Adjudication (Court + Citation DAG)
        active = self.active_rules()
        if active and self.rng.random() < 0.10 * dt:
            rule = self.rng.choice(active)
            point = self.rng.choice(["scope", "remedy", "unconstitutionality"])
            verdict, prec, how = self.court.adjudicate(rule, point, active, year)
            self.just_decided.append((rule, point, verdict, prec, how))

    def try_transplant(self, target_system, year):
        """Attempts cross-border legal transplant if ideological alignment is high."""
        if abs(self.state.environmental_stance - target_system.state.environmental_stance) > 0.35:
            return None
        candidates = [r for r in self.active_rules() if not r.constitutional]
        if not candidates:
            return None
        src = self.rng.choice(candidates)
        if any(r.statute_code == src.statute_code for r in target_system.active_rules()):
            return None
        copy_rule = StatutoryRule(
            kind=src.kind,
            subject=src.subject,
            action_tags=src.action_tags,
            effect=src.effect,
            source_text=f"[Transplanted from {self.state.name}] {src.source_text}",
            statute_code=src.statute_code,
            proposer_meme=f"Legal Transplant ({self.state.name})",
            constitutional=False,
            enacted_year=year,
            formula_desc=src.formula_desc,
        )
        sat, _, _ = target_system.verifier.verify_bill(target_system.active_rules(), copy_rule)
        if sat:
            target_system._register_rule(copy_rule)
            return copy_rule
        return None

    def rule_of_law_index(self):
        active = self.active_rules()
        coverage = min(1.0, len(active) / 8.0)
        prec_strength = min(1.0, len(self.court.precedents) / 6.0)
        stability = max(0.0, 1.0 - self.state.instability)
        return round(0.4 * coverage + 0.3 * prec_strength + 0.3 * stability, 3)

    def aggregate_modifiers(self):
        mods = {
            "development_mult": 1.0,
            "elite_accum_mult": 1.0,
            "pop_growth_mult": 1.0,
            "research_mult": 1.0,
            "env_cap_gh": 1.0,
            "env_cap_ox": 1.0,
            "env_cap_wa": 1.0,
            "env_cap_mir": 1.0,
            "tax_max": 0.65,
            "welfare_min": 0.05,
        }
        for rule in self.active_rules():
            eff = rule.compute_fiscal_env_effect(self.state.population, self.state.instability)
            for k, val in eff.items():
                if k in mods:
                    mods[k] += val

        for k in ("development_mult", "elite_accum_mult", "pop_growth_mult", "research_mult"):
            mods[k] = round(max(0.2, min(2.5, mods[k])), 3)
        for k in ("env_cap_gh", "env_cap_ox", "env_cap_wa", "env_cap_mir"):
            mods[k] = round(max(0.15, min(1.3, mods[k])), 3)
        mods["tax_max"] = round(max(0.15, min(0.95, mods["tax_max"])), 3)
        mods["welfare_min"] = round(max(0.0, min(0.50, mods["welfare_min"])), 3)
        mods["rule_of_law"] = self.rule_of_law_index()
        return mods

    def to_dict(self):
        mods = self.aggregate_modifiers()
        citations = [
            {"from": u, "to": v} for u, v in self.court.citation_graph.edges()
        ]
        return {
            "state_id": self.state.id,
            "state_name": self.state.name,
            "regime_type": self.regime_type,
            "amendment_procedure": self.amendment_procedure,
            "party_seats": self.party_seats,
            "governing_coalition": self.governing_coalition,
            "last_roll_call": self.last_roll_call,
            "constitutional_moments": self.constitutional_moments,
            "rule_of_law": mods["rule_of_law"],
            "modifiers": mods,
            "active_rules": [r.to_dict() for r in self.active_rules()],
            "precedents": [p.to_dict() for p in self.court.precedents_by_pid.values()],
            "citation_edges": citations,
            "court_stance": round(self.court.majority_stance(), 2),
        }


class InstitutionsManager:
    """Coordinates institutional systems across all sovereign states & emergent One-World Federation."""
    def __init__(self, states, seed=42, formal_active=False):
        self.seed = seed
        self.systems = {
            s.id: StateInstitutionalSystem(s, rng_seed=seed + s.id * 31, formal_active=formal_active)
            for s in states
        }
        self.rng = random.Random(seed + 555)
        self.last_transplant_year = 0.0
        # Emergent One-World Government / Planetary Federation state
        self.one_world_gov = {
            "active": False,
            "formed_year": None,
            "name": "Qamar Planetary Federation",
            "chokepoint_authority": False,
            "party_seats": {},
            "governing_coalition": [],
            "federated_units": [],
            "total_seats": 100,
        }

    def proclaim_one_world_government(self, states, year, reason="Constitutional Planetary Compact"):
        if self.one_world_gov["active"]:
            return None
        self.activate_formal_institutions(year)
        self.one_world_gov["active"] = True
        self.one_world_gov["formed_year"] = round(float(year), 1)
        self.one_world_gov["chokepoint_authority"] = True
        self._refresh_one_world_parliament(states)
        return {
            "type": "constitution",
            "severity": "critical",
            "causes": ["constitutional_moment", "diplomatic_alignment"],
            "msg": f"ONE-WORLD GOVERNMENT PROCLAIMED ({reason}, Yr {year:.1f}): Sovereign states federated into {self.one_world_gov['name']} with unified Parliament and orbital chokepoint regulatory authority.",
        }

    def _refresh_one_world_parliament(self, states):
        if not self.one_world_gov["active"]:
            return
        party_totals = defaultdict(float)
        tot_pop = sum(max(1.0, s.population) for s in states) or 1.0
        fed_units = []
        for s in states:
            sys_s = self.systems[s.id]
            w = max(1.0, s.population) / tot_pop
            for p_name, seats in (sys_s.party_seats or {}).items():
                party_totals[p_name] += seats * w
            fed_units.append({
                "state_id": s.id,
                "state_name": s.name,
                "regime_type": sys_s.regime_type,
                "party_seats": dict(sys_s.party_seats),
                "governing_coalition": list(sys_s.governing_coalition),
                "rule_of_law": sys_s.rule_of_law_index(),
            })
        t_sum = sum(party_totals.values()) or 1.0
        ow_seats = {p: max(1, int(round(100 * v / t_sum))) for p, v in party_totals.items()}
        # Normalize exactly to 100 seats
        while sum(ow_seats.values()) > 100 and ow_seats:
            k_max = max(ow_seats, key=ow_seats.get)
            ow_seats[k_max] -= 1
        while sum(ow_seats.values()) < 100 and ow_seats:
            k_max = max(ow_seats, key=ow_seats.get)
            ow_seats[k_max] += 1
        sorted_p = sorted(ow_seats.items(), key=lambda kv: kv[1], reverse=True)
        coal, acc = [], 0
        for p, cnt in sorted_p:
            coal.append(p)
            acc += cnt
            if acc >= 51:
                break
        self.one_world_gov["party_seats"] = ow_seats
        self.one_world_gov["governing_coalition"] = coal
        self.one_world_gov["federated_units"] = fed_units

    def activate_formal_institutions(self, year):
        for sys_s in self.systems.values():
            sys_s.activate_formal(year=year, seed=self.seed + int(round(year)))

    def step(
        self, dt, year, states, meme_landscape,
        era_id="stone_kin_band", formal_active=False,
        debt_by_state=None, r_minus_g_by_state=None,
        ecumenopolis_active=False, avg_rule_of_law=0.0,
    ):
        events = []
        debt_map = debt_by_state or {}
        rg_map = r_minus_g_by_state or {}
        if formal_active:
            self.activate_formal_institutions(year)
        for s in states:
            sys_s = self.systems[s.id]
            sys_s.step(
                dt, year, meme_landscape, era_id=era_id,
                debt_to_gdp=debt_map.get(s.id, 0.0),
                r_minus_g=rg_map.get(s.id, 0.0),
            )
            for rule in sys_s.just_enacted:
                events.append({
                    "type": "law",
                    "severity": "major",
                    "state_id": s.id,
                    "state_name": s.name,
                    "rule": rule.to_dict(),
                    "causes": ["legislative_majority", "meme_pressure"],
                    "msg": f"[{s.name} Parliament] Enacted {rule.statute_code}: \"{rule.source_text}\"",
                })
            for rule, point, verdict, prec, how in sys_s.just_decided:
                sev = "critical" if verdict == "STRUCK_DOWN" else "minor"
                events.append({
                    "type": "court",
                    "severity": sev,
                    "state_id": s.id,
                    "state_name": s.name,
                    "precedent": prec.to_dict(),
                    "causes": ["judicial_review", f"statute_{rule.statute_code}"],
                    "msg": f"[{s.name} Supreme Court] Ruling on {rule.statute_code} ({point}): {verdict} — {prec.rationale}",
                })
            if sys_s.just_constitutional_moment:
                cm = sys_s.just_constitutional_moment
                events.append({
                    "type": "constitution",
                    "severity": "critical",
                    "state_id": s.id,
                    "state_name": s.name,
                    "causes": ["high_psi_crisis", "counter_elite_surge"],
                    "msg": f"CONSTITUTIONAL MOMENT in {s.name}! Regime shifted from {cm['old_regime']} to {cm['new_regime']}.",
                })

        # Periodic cross-border legal transplants (only once formal codified law exists)
        if formal_active and year - self.last_transplant_year >= 12.0 and len(states) >= 2:
            self.last_transplant_year = year
            s_src, s_dst = self.rng.sample(states, 2)
            trans = self.systems[s_src.id].try_transplant(self.systems[s_dst.id], year)
            if trans:
                events.append({
                    "type": "transplant",
                    "severity": "minor",
                    "state_id": s_dst.id,
                    "state_name": s_dst.name,
                    "causes": ["diplomatic_alignment", f"source_{s_src.name}"],
                    "msg": f"Legal Transplant: {s_dst.name} adopted {trans.statute_code} from {s_src.name}.",
                })

        # Check emergent One-World Government threshold (Ecumenopolis OR high planetary Rule-of-Law federation)
        if formal_active and not self.one_world_gov["active"]:
            rol_avg = sum(sys_s.rule_of_law_index() for sys_s in self.systems.values()) / max(1, len(self.systems))
            if ecumenopolis_active or (rol_avg >= 0.78 and year >= 180.0 and len(states) >= 2):
                ow_ev = self.proclaim_one_world_government(
                    states, year, reason="Ecumenopolis Unification" if ecumenopolis_active else "Planetary Constitutional Convergence"
                )
                if ow_ev:
                    events.append(ow_ev)
        if self.one_world_gov["active"]:
            self._refresh_one_world_parliament(states)

        return events

    def planetary_aggregate_modifiers(self, states):
        total_pop = sum(s.population for s in states) or 1.0
        agg = defaultdict(float)
        for s in states:
            w = s.population / total_pop
            for k, v in self.systems[s.id].aggregate_modifiers().items():
                agg[k] += v * w
        return {k: round(v, 3) for k, v in agg.items()}

    def to_dict(self):
        out = {
            str(sid): sys_s.to_dict() for sid, sys_s in self.systems.items()
        }
        out["one_world_gov"] = dict(self.one_world_gov)
        return out
