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
import math
import random

BOBBITT_MODALITIES = ("historical", "textual", "structural", "doctrinal", "ethical", "prudential")

# Canonical 6D prototype vectors over BOBBITT_MODALITIES (strictly summing to 1.0)
JUDICIAL_PROTOTYPES = {
    "Originalist (Historicist)":   (0.48, 0.24, 0.12, 0.10, 0.03, 0.03),
    "Textualist / Neo-Formalist":  (0.14, 0.50, 0.16, 0.14, 0.03, 0.03),
    "Common-Law Precedentialist":  (0.10, 0.12, 0.12, 0.50, 0.08, 0.08),
    "Structuralist":               (0.12, 0.14, 0.48, 0.12, 0.07, 0.07),
    "Principled Interpretivist":   (0.06, 0.08, 0.12, 0.26, 0.40, 0.08),
    "Legal Pragmatist":            (0.05, 0.07, 0.12, 0.16, 0.12, 0.48),
}

_PHILOSOPHY_AXES = {
    "Originalist (Historicist)":              ("static", "rule_bound", "conventionalist"),
    "Textualist / Neo-Formalist":             ("static", "rule_bound", "conventionalist"),
    "Common-Law Precedentialist":             ("dynamic", "rule_bound", "conventionalist"),
    "Structuralist":                          ("dynamic", "principle_balancing", "integrity"),
    "Principled Interpretivist":              ("dynamic", "principle_balancing", "integrity"),
    "Legal Pragmatist":                       ("dynamic", "principle_balancing", "pragmatic"),
    "Proportionality / Multi-Valenced Balancer": ("dynamic", "principle_balancing", "integrity"),
}


def _cos_dist(u, v) -> float:
    if not u or not v or len(u) != len(v):
        return 0.0
    dot = sum(a * b for a, b in zip(u, v))
    nu = math.sqrt(sum(a * a for a in u))
    nv = math.sqrt(sum(b * b for b in v))
    if nu < 1e-8 or nv < 1e-8:
        return 0.0
    return max(0.0, min(2.0, 1.0 - (dot / (nu * nv))))


def _blend_vec(v_old, v_new, alpha: float):
    if not v_new:
        return list(v_old) if v_old else None
    if not v_old or len(v_old) != len(v_new):
        return [round(float(x), 6) for x in v_new]
    a = max(0.0, min(1.0, float(alpha)))
    out = [(1.0 - a) * float(x) + a * float(y) for x, y in zip(v_old, v_new)]
    nrm = math.sqrt(sum(x * x for x in out))
    if nrm > 1e-8:
        out = [x / nrm for x in out]
    return [round(x, 6) for x in out]


def classify_judicial_philosophy(weights: dict[str, float]) -> tuple[str, float, tuple[str, str, str]]:
    """
    Non-arbitrary 7-type judicial classifier:
      1. Computes normalized Shannon entropy H(w) in [0, 1]; if H > 0.90 -> Proportionality / Multi-Valenced Balancer.
      2. Otherwise assigns nearest 6D Euclidean prototype across the 6 specialized philosophies.
    """
    vals = [max(0.0, float(weights.get(m, 0.0))) for m in BOBBITT_MODALITIES]
    s = sum(vals) or 1.0
    probs = [v / s for v in vals]
    ent = -sum(p * math.log(p + 1e-12) for p in probs) / math.log(6.0)
    ent = max(0.0, min(1.0, ent))
    if ent > 0.90:
        label = "Proportionality / Multi-Valenced Balancer"
    else:
        best_lbl, best_d = "Structuralist", 1e9
        for lbl, proto in JUDICIAL_PROTOTYPES.items():
            d = math.sqrt(sum((a - b) ** 2 for a, b in zip(probs, proto)))
            if d < best_d:
                best_d = d
                best_lbl = lbl
        label = best_lbl
    return label, round(ent, 3), _PHILOSOPHY_AXES.get(label, ("dynamic", "principle_balancing", "integrity"))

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


from config import GOV_FORMS_7, VERTICAL_STRUCTURES, PARTY_SYSTEMS

POLICY_DIMS = ("property", "environment", "welfare", "tech", "expansion")
RULE_KINDS = ("right", "duty", "prohibition", "power", "immunity")
_PERMISSIVE = {"right", "power", "immunity"}
_RESTRICTIVE = {"prohibition", "duty"}
# Batch 14: 7 mutually exclusive horizontal government forms (single source of truth from config.py)
REGIME_TYPES = GOV_FORMS_7

# Baseline (E, L, J) separation-of-powers targets (strictly summing to 1.0)
ELJ_BASELINES = {
    "parliamentary":     (0.30, 0.50, 0.20),
    "presidential":      (0.42, 0.34, 0.24),
    "semi_presidential": (0.45, 0.35, 0.20),
    "directorial":       (0.25, 0.55, 0.20),
    "absolute_monarchy": (0.76, 0.14, 0.10),
    "dictatorship":      (0.82, 0.08, 0.10),
    "theocratic":        (0.34, 0.26, 0.40),
}

# Baseline Selectorate Theory (sel_W, sel_S) per horizontal form
# NOTE: Prefixed sel_W / sel_S so they never collide with SDT real wage W / fiscal health S.
SELECTORATE_BASELINES = {
    "parliamentary":     (0.74, 0.90),
    "presidential":      (0.70, 0.90),
    "semi_presidential": (0.68, 0.88),
    "directorial":       (0.78, 0.92),
    "absolute_monarchy": (0.14, 0.32),
    "dictatorship":      (0.10, 0.72),
    "theocratic":        (0.24, 0.60),
}

_LEADER_FIRST_NAMES = (
    "Tariq", "Layla", "Amina", "Yusuf", "Nadia", "Kamil", "Samira", "Zayd",
    "Farah", "Idris", "Hana", "Omar", "Salma", "Rami", "Mona", "Daud",
    "Safa", "Karim", "Lina", "Malik",
)
_LEADER_TITLES = {
    "parliamentary": "Prime Minister",
    "presidential": "President",
    "semi_presidential": "President",
    "directorial": "Council Chair",
    "absolute_monarchy": "Sovereign",
    "dictatorship": "Supreme Director",
    "theocratic": "Chief Jurist",
}


# =============================================================================
# 1. Rules-as-Code Symbolic Statute & OpenFisca-style Formula Citations
# =============================================================================

class StatutoryRule:
    """
    A computable statutory rule carrying legislative citation metadata,
    amendment history, dual-channel corpus citations, Overton status, and named modifiers.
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
        corpus_source="",
        corpus_excerpt="",
        overton_status="acceptable",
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
        self.corpus_source = corpus_source
        self.corpus_excerpt = corpus_excerpt
        self.overton_status = overton_status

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
            "corpus_source": getattr(self, "corpus_source", ""),
            "corpus_excerpt": getattr(self, "corpus_excerpt", ""),
            "overton_status": getattr(self, "overton_status", "acceptable"),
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
    def __init__(
        self, pid, rule_id, point, outcome, rationale, year,
        cited_pids=None, relation_type="cites", doctrine_vec=None,
        corpus_source="", corpus_excerpt="", author_justice="",
    ):
        self.pid = pid
        self.rule_id = rule_id
        self.point = point          # 'scope', 'remedy', 'unconstitutionality'
        self.outcome = outcome      # 'ALLOWED', 'BLOCKED', 'STRUCK_DOWN'
        self.rationale = rationale
        self.year = round(float(year), 1)
        self.authority = 1
        self.cited_pids = list(cited_pids or [])
        self.relation_type = relation_type  # cites | distinguishes | narrows | overrules
        self.doctrine_vec = list(doctrine_vec) if doctrine_vec else None
        self.corpus_source = corpus_source
        self.corpus_excerpt = corpus_excerpt
        self.author_justice = author_justice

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
            "relation_type": getattr(self, "relation_type", "cites"),
            "corpus_source": getattr(self, "corpus_source", ""),
            "corpus_excerpt": getattr(self, "corpus_excerpt", ""),
            "author_justice": getattr(self, "author_justice", ""),
        }


class Court:
    def __init__(self, judges_stances, verifier, state_id=0, rng=None):
        self.judges_stances = list(judges_stances)
        self.verifier = verifier
        self.state_id = state_id
        self.rng = rng or random.Random(42 + state_id)
        self.precedents = {}  # (rule_id, point) -> Precedent
        self.precedents_by_pid = {}
        self.citation_graph = nx.DiGraph()
        self.next_pid = 1
        self._justice_seq = 1
        self.founding_vec = None
        self.justices = []
        self._init_justices(year=0.0)

    def _make_justice(self, year=0.0, formative_vec=None, lineages_engine=None, appointed_by="Founding Charter"):
        seq = getattr(self, "_justice_seq", 1)
        self._justice_seq = seq + 1
        jid = f"J-{self.state_id}-{seq}"
        fname = _LEADER_FIRST_NAMES[(self.state_id * 11 + seq * 5) % len(_LEADER_FIRST_NAMES)]
        lin_id, lin_name = "LIN-0", "Founding Commons"
        if lineages_engine is not None and getattr(lineages_engine, "lineages", None):
            pool = list(lineages_engine.lineages)
            chosen = self.rng.choices(pool, weights=[max(0.01, float(l.share)) for l in pool], k=1)[0]
            lin_id, lin_name = chosen.id, chosen.founder_name
            fname = f"{fname} {chosen.founder_name.split()[-1]}"
        # Generate Bobbitt 6-modality weights (occasionally balanced comparative jurists, otherwise specialized)
        if seq % 5 == 0:
            raw = [self.rng.uniform(0.85, 1.15) for _ in range(6)]
        else:
            pick = (self.state_id + seq) % 6
            lbl = list(JUDICIAL_PROTOTYPES.keys())[pick]
            proto = JUDICIAL_PROTOTYPES[lbl]
            raw = [max(0.01, p + self.rng.uniform(-0.04, 0.04)) for p in proto]
        tot = sum(raw) or 1.0
        b_weights = {m: round(v / tot, 3) for m, v in zip(BOBBITT_MODALITIES, raw)}
        phil, ent, axes3 = classify_judicial_philosophy(b_weights)
        vec_list = list(formative_vec) if formative_vec else None
        return {
            "justice_id": jid,
            "name": fname,
            "lineage_id": lin_id,
            "lineage_name": lin_name,
            "appointed_year": round(float(year), 1),
            "appointed_by": appointed_by,
            "age": round(float(self.rng.uniform(44.0, 62.0)), 1),
            "bobbitt": b_weights,
            "philosophy_label": phil,
            "entropy": ent,
            "axes3": list(axes3),
            "formative_vec": vec_list,
            "vec": list(vec_list) if vec_list else None,
            "landmarks_authored": 0,
            "notability_score": 0.1,
        }

    def _init_justices(self, year=0.0):
        n_j = max(5, len(self.judges_stances) or 5)
        self.justices = [self._make_justice(year=year) for _ in range(n_j)]

    def _ensure_batch14b_defaults(self):
        if not hasattr(self, "state_id"):
            self.state_id = 0
        if not hasattr(self, "rng"):
            self.rng = random.Random(42 + self.state_id)
        if not hasattr(self, "_justice_seq"):
            self._justice_seq = 1
        if not hasattr(self, "founding_vec"):
            self.founding_vec = None
        if not hasattr(self, "justices") or not self.justices:
            self._init_justices(year=0.0)

    def bench_mean_bobbitt(self) -> dict[str, float]:
        self._ensure_batch14b_defaults()
        n = max(1, len(self.justices))
        return {
            m: round(sum(float(j["bobbitt"].get(m, 0.0)) for j in self.justices) / n, 3)
            for m in BOBBITT_MODALITIES
        }

    def bench_dominant_philosophy(self) -> tuple[str, float]:
        mean_w = self.bench_mean_bobbitt()
        lbl, ent, _ = classify_judicial_philosophy(mean_w)
        return lbl, ent

    def nondelegation_gate(self) -> float:
        """Strength of Structuralist/Textualist specificity enforcement resisting L -> E delegation."""
        self._ensure_batch14b_defaults()
        bw = self.bench_mean_bobbitt()
        return max(0.05, min(0.95, 1.15 * (bw["structural"] + bw["textual"])))

    def bench_doctrine_vec(self):
        self._ensure_batch14b_defaults()
        vecs = [j.get("vec") for j in self.justices if j.get("vec")]
        if not vecs:
            return None
        dim = len(vecs[0])
        acc = [sum(float(v[i]) for v in vecs) / len(vecs) for i in range(dim)]
        nrm = math.sqrt(sum(x * x for x in acc))
        return [round(x / nrm, 6) for x in acc] if nrm > 1e-8 else None

    def step_bench(self, dt, year, leg_vec=None, psi=0.1, lineages_engine=None, appointed_by="Executive"):
        """Ages justices, applies Ackerman intra-tenure realignment on PSI > 0.70, and handles retirements."""
        self._ensure_batch14b_defaults()
        if self.founding_vec is None and leg_vec:
            self.founding_vec = list(leg_vec)
        mandate_persist = 1.0 if psi > 0.70 else 0.0
        for idx, j in enumerate(self.justices):
            j["age"] = round(float(j.get("age", 50.0)) + dt, 1)
            if j.get("vec") is None and leg_vec:
                j["formative_vec"] = list(leg_vec)
                j["vec"] = list(leg_vec)
            elif leg_vec and j.get("vec"):
                bw = j["bobbitt"]
                drift_rate = (0.005 * (bw["ethical"] + bw["prudential"]) + 0.06 * mandate_persist) * min(3.0, dt)
                if drift_rate > 1e-5:
                    j["vec"] = _blend_vec(j["vec"], leg_vec, drift_rate)
            # Retirement / turnover (~78–86 yrs)
            if j["age"] >= 82.0 or (j["age"] >= 74.0 and self.rng.random() < 0.14 * min(3.0, dt)):
                self.justices[idx] = self._make_justice(
                    year=year, formative_vec=leg_vec, lineages_engine=lineages_engine, appointed_by=appointed_by,
                )

    def majority_stance(self):
        if not self.judges_stances:
            return 0.0
        return sum(self.judges_stances) / len(self.judges_stances)

    def adjudicate(
        self, rule, point, active_rules, year,
        psi=0.1, debt_to_gdp=0.0, exec_const_drag=0.0,
        overshoot_sev=0.0, flood_evac_share=0.0, habitability=0.5,
        corpus_source="", corpus_excerpt="",
    ):
        self._ensure_batch14b_defaults()
        key = (rule.rid, point)
        bw = self.bench_mean_bobbitt()
        bench_phil, _ = self.bench_dominant_philosophy()
        bench_v = self.bench_doctrine_vec()
        is_orig = bench_phil.startswith("Originalist")
        is_prec = bench_phil.startswith("Common-Law")
        lead_j = max(self.justices, key=lambda x: x.get("notability_score", 0.0)) if self.justices else None
        author_name = lead_j["name"] if lead_j else "Apex Bench"

        # Find prior related precedents to determine non-binary DAG relation
        prior_precs = [p for (_, p_pt), p in self.precedents.items() if p_pt == point][-2:]
        prior_pids = [p.pid for p in prior_precs]
        relation_type = "cites"
        is_landmark = False
        d_eff = 0.0
        theta_overrule = max(
            0.12,
            0.38 * (1.0 + 0.60 * bw["doctrinal"] - 0.35 * bw["prudential"] * min(1.5, psi + debt_to_gdp * 0.5) - (0.30 if is_orig else 0.0))
            + 0.25 * exec_const_drag,
        )
        if prior_precs:
            ref_p = prior_precs[-1]
            ref_vec = self.founding_vec if is_orig else bench_v
            if ref_vec and getattr(ref_p, "doctrine_vec", None):
                d_eff = _cos_dist(ref_vec, ref_p.doctrine_vec)
            else:
                d_eff = 0.0
            if d_eff > theta_overrule and not (is_prec and d_eff < 1.35 * theta_overrule):
                relation_type = "overrules"
                is_landmark = True
            elif d_eff > 0.65 * theta_overrule or (is_prec and d_eff > 0.45 * theta_overrule):
                relation_type = "narrows"
            elif d_eff > 0.35 * theta_overrule:
                relation_type = "distinguishes"
            else:
                relation_type = "cites"

        # If exact precedent exists and is NOT overruled, follow stare decisis
        if key in self.precedents and relation_type != "overrules":
            prec = self.precedents[key]
            prec.authority += 1
            return prec.outcome, prec, "stare_decisis", False, None

        # Intergenerational standing pressure (Stone / Oposa v. Factoran)
        p_intergen = min(1.0, bw["ethical"] * (0.4 * overshoot_sev + 0.4 * flood_evac_share + 0.2 * max(0.0, 1.0 - habitability)))

        stance = self.majority_stance()
        if point == "unconstitutionality":
            sat, conflict, backend = self.verifier.verify_bill(active_rules, rule)
            if not sat:
                outcome = "STRUCK_DOWN"
                rule.repealed = True
                rule.smt_verified = False
                rationale = f"{backend}: {conflict}"
            elif is_landmark and exec_const_drag < 0.25:
                outcome = "STRUCK_DOWN" if getattr(rule, "overton_status", "acceptable") == "radical" else "ALLOWED"
                rationale = f"Landmark {bench_phil} ruling (d_eff={d_eff:.2f} > θ={theta_overrule:.2f})"
            elif p_intergen > 0.22 and "enclosure" in rule.action_tags:
                outcome = "STRUCK_DOWN"
                rule.repealed = True
                rationale = f"Intergenerational/Ecosystem Standing ({p_intergen:.2f})"
            elif stance < -0.45 and not rule.constitutional and exec_const_drag < 0.20:
                outcome = "BLOCKED"
                rationale = f"Judicial restraint ({bench_phil}, stance {stance:+.2f})"
            else:
                outcome = "ALLOWED"
                rationale = f"Upheld ({bench_phil}, drag={exec_const_drag:.2f})"
        elif point == "scope":
            outcome = "ALLOWED" if stance >= -0.15 else "BLOCKED"
            rationale = f"Statutory scope ({bench_phil}, {relation_type})"
        else:
            outcome = "ALLOWED" if stance >= 0.0 else "BLOCKED"
            rationale = f"Remedial order ({bench_phil}, {relation_type})"

        prec = Precedent(
            self.next_pid, rule.rid, point, outcome, rationale, year,
            cited_pids=prior_pids, relation_type=relation_type, doctrine_vec=bench_v,
            corpus_source=corpus_source, corpus_excerpt=corpus_excerpt, author_justice=author_name,
        )
        self.precedents[key] = prec
        self.precedents_by_pid[prec.pid] = prec
        self.citation_graph.add_node(
            prec.pid, label=f"Case #{prec.pid} ({point})", outcome=outcome, year=prec.year, relation=relation_type
        )
        for cited in prior_pids:
            self.citation_graph.add_edge(prec.pid, cited, relation=relation_type)
        self.next_pid += 1

        promoted_justice = None
        if is_landmark and lead_j is not None:
            lead_j["landmarks_authored"] = int(lead_j.get("landmarks_authored", 0)) + 1
            lead_j["notability_score"] = round(min(1.0, float(lead_j.get("notability_score", 0.1)) + 0.35), 3)
            if lead_j["landmarks_authored"] >= 2 or d_eff >= 1.45 * theta_overrule:
                promoted_justice = dict(lead_j)

        return outcome, prec, ("landmark_overrule" if is_landmark else "new_precedent"), is_landmark, promoted_justice


# =============================================================================
# 5. State Legal & Institutional System (ABM + CSP + Rules-as-Code + Court)
# =============================================================================

def _heaviside(x: float) -> int:
    return 1 if x >= 0.0 else 0


def compute_parliament_seats(
    s_prev: int,
    population: float,
    education: float = 0.2,
    mobilization: float = 0.35,
    accountability: float = 0.35,
    regime_type: str = "republic",
    state_capacity: float = 0.35,
    corruption_index: float = 0.12,
    corruption_stage: int = 1,
    f_ideo: int = 4,
    psi: float = 0.1,
    municipalist_commons: bool = False,
    accelerated_politics: bool = False,
    ecumenopolis_active: bool = False,
    light_lag_min: float = 0.0,
    num_units: int = 1,
    asymmetrical_veto: bool = False,
    codified: bool = True,
    rule_of_law: float = 0.50,
    mutual_toleration: float = 0.75,
    institutional_forbearance: float = 0.75,
) -> tuple[int, int]:
    """
    Closed-form dynamic parliament size formula with odd-seat parity and
    codified vs. uncodified constitutional amendment gates.
    Returns (next_seats, target_seats).
    """
    n_pop = max(1.0, float(population))
    active_weight = max(0.15, 0.4 * float(education) + 0.4 * float(mobilization) + 0.2 * float(accountability))
    eff_pop_pow = math.pow(n_pop * active_weight, 0.45)

    reg_low = str(regime_type).lower()
    if any(k in reg_low for k in ("auto", "despot", "dictat", "monarch")):
        phi_regime = 0.35
    elif any(k in reg_low for k in ("olig", "paper")):
        phi_regime = 0.55
    elif any(k in reg_low for k in ("feder", "parliam")):
        phi_regime = 1.15
    else:
        phi_regime = 1.00

    i_mun = 1.0 if municipalist_commons else 0.0
    i_accel = 1.0 if accelerated_politics else 0.0
    i_ecum = 1.0 if ecumenopolis_active else 0.0
    i_veto = 1.0 if asymmetrical_veto else 0.0

    phi_state = (
        (0.75 + 0.35 * float(state_capacity) + 0.25 * float(corruption_index) * max(0, int(corruption_stage) - 1))
        * (1.0 + 0.03 * max(0, int(f_ideo) - 2) + 0.12 * float(psi) - 0.25 * i_mun)
        * (0.85 + 0.25 * i_accel)
    )
    phi_spatial = (1.0 + 0.15 * i_ecum) / (1.0 + 0.08 * math.log(1.0 + max(0.0, float(light_lag_min))))

    base_term = int(math.floor((150.0 * eff_pop_pow) / (1500.0 + 0.10 * eff_pop_pow) * phi_regime * phi_state * phi_spatial + 0.5))
    floor_units = int(round(max(1, int(num_units)) * (1.0 + i_veto)))
    floor_ideo = 2 * max(1, int(f_ideo)) + 1
    s_clamp = min(1499, max(5, floor_units, floor_ideo, base_term))
    s_target = s_clamp + (1 - (s_clamp % 2))

    s_t = max(5, int(s_prev))
    if not codified:
        s_tilde = int(math.floor(s_t + (0.50 + 0.30 * float(institutional_forbearance)) * (s_target - s_t) + 0.5))
    else:
        i_despotic = 1 if ("despot" in reg_low or "auto" in reg_low) else 0
        g_collapse = max(_heaviside(0.25 - float(rule_of_law)), i_despotic)
        g_drift = _heaviside((abs(s_target - s_t) / max(1.0, float(s_t))) - (0.15 + 0.20 * float(rule_of_law)))
        g_align = max(_heaviside(float(mutual_toleration) - 0.45), _heaviside(float(mobilization) - 0.70) * _heaviside(float(psi) - 0.65))
        step_frac = min(1.0, float(g_collapse + g_drift * g_align))
        s_tilde = int(round(s_t + step_frac * (s_target - s_t)))

    s_tilde = min(1499, max(5, s_tilde))
    s_next = s_tilde + (1 - (s_tilde % 2))
    if s_next > 1499:
        s_next = 1499
    return s_next, s_target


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
        self.total_seats = 21
        self.target_seats = 21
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
        self.court = Court(judges_stances, self.verifier, state_id=state_faction.id, rng=self.rng)

        if self.formal_active:
            self._init_abm_legislature(seed=rng_seed)
            self._enact_founding_charter(enacted_year=0.0)

        # Batch 14: Orthogonal axes, quantitative (E, L, J), Selectorate (sel_W, sel_S), & Executive Leader
        self.vertical_structure = VERTICAL_STRUCTURES[state_faction.id % len(VERTICAL_STRUCTURES)]
        self.party_system = "multiparty"
        self.technocracy_index = round(0.28 + 0.06 * (state_faction.id % 4), 3)
        self.ceremonial_monarch = bool(self._target_regime_type == "parliamentary" and state_faction.id % 2 == 0)
        b_e, b_l, b_j = ELJ_BASELINES.get(self._target_regime_type, (0.34, 0.44, 0.22))
        self.elj_balance = {"E": b_e, "L": b_l, "J": b_j}
        sw, ss = SELECTORATE_BASELINES.get(self._target_regime_type, (0.50, 0.80))
        self.selectorate = {
            "sel_W": sw,
            "sel_S": ss,
            "sel_ratio": round(sw / max(0.01, ss), 3),
            "loyalty_norm": round(1.0 - (sw / max(0.01, ss)), 3),
            "slack_ratio": 0.05,
            "public_goods_share_x": 0.65,
            "private_goods_share_g": 0.35,
            "unearned_rent_ratio": 0.0,
            "democratic_lock_in": bool(sw >= 0.62 and (sw / max(0.01, ss)) >= 0.68),
            "optimal_tax_rate": 0.20,
        }
        self._leader_seq = 1
        self.former_leaders = []
        self.executive_leader = self._spawn_executive_leader(year=0.0, reason="founding")
        # Batch 14B: Rossiter crisis hysteresis, exec_const_drag, lagged legislative doctrine vector
        self.crisis_hysteresis = 0.0
        self.exec_const_drag = 0.0
        self.leg_doctrine_vec = None
        self.last_overton_status = "acceptable"

        # Recent events emitted during tick
        self.just_enacted = []
        self.just_decided = []
        self.just_constitutional_moment = None
        self.just_leader_event = None

    def _ensure_batch14_defaults(self):
        """Backwards-compatibility guard for older `.simworld` saves loaded without Batch 14 fields."""
        if not hasattr(self, "vertical_structure"):
            self.vertical_structure = VERTICAL_STRUCTURES[self.state.id % len(VERTICAL_STRUCTURES)]
        if not hasattr(self, "party_system"):
            self.party_system = "multiparty"
        if not hasattr(self, "technocracy_index"):
            self.technocracy_index = 0.32
        if not hasattr(self, "ceremonial_monarch"):
            self.ceremonial_monarch = False
        if not hasattr(self, "elj_balance"):
            b_e, b_l, b_j = ELJ_BASELINES.get(self.regime_type, (0.34, 0.44, 0.22))
            self.elj_balance = {"E": b_e, "L": b_l, "J": b_j}
        if not hasattr(self, "selectorate"):
            sw, ss = SELECTORATE_BASELINES.get(self.regime_type, (0.50, 0.80))
            sr = round(sw / max(0.01, ss), 3)
            self.selectorate = {
                "sel_W": sw, "sel_S": ss, "sel_ratio": sr, "loyalty_norm": round(1.0 - sr, 3),
                "slack_ratio": 0.05, "public_goods_share_x": 0.65, "private_goods_share_g": 0.35,
                "unearned_rent_ratio": 0.0, "democratic_lock_in": bool(sw >= 0.62 and sr >= 0.68),
                "optimal_tax_rate": 0.20,
            }
        if not hasattr(self, "_leader_seq"):
            self._leader_seq = 1
        if not hasattr(self, "former_leaders"):
            self.former_leaders = []
        if not hasattr(self, "executive_leader") or not self.executive_leader:
            self.executive_leader = self._spawn_executive_leader(year=0.0, reason="restored")
        if not hasattr(self, "just_leader_event"):
            self.just_leader_event = None
        if not hasattr(self, "crisis_hysteresis"):
            self.crisis_hysteresis = 0.0
        if not hasattr(self, "exec_const_drag"):
            self.exec_const_drag = 0.0
        if not hasattr(self, "leg_doctrine_vec"):
            self.leg_doctrine_vec = None
        if not hasattr(self, "last_overton_status"):
            self.last_overton_status = "acceptable"
        if hasattr(self.court, "_ensure_batch14b_defaults"):
            self.court._ensure_batch14b_defaults()

    def _spawn_executive_leader(self, year=0.0, reason="election", lineages_engine=None, keep_lineage=None):
        seq = getattr(self, "_leader_seq", 1)
        self._leader_seq = seq + 1
        lid = f"L-{self.state.id}-{seq}"
        fname = _LEADER_FIRST_NAMES[(self.state.id * 7 + seq * 3) % len(_LEADER_FIRST_NAMES)]

        lin_id = "LIN-0"
        lin_name = "Founding Commons"
        if keep_lineage is not None:
            lin_id, lin_name = keep_lineage
        elif lineages_engine is not None and getattr(lineages_engine, "lineages", None):
            pool = list(lineages_engine.lineages)
            weights = [max(0.01, float(l.share)) for l in pool]
            chosen = self.rng.choices(pool, weights=weights, k=1)[0]
            lin_id = chosen.id
            lin_name = chosen.founder_name
            surname = chosen.founder_name.split()[-1]
            fname = f"{fname} {surname}"

        coal = getattr(self, "ideological_coalition_names", None) or self.governing_coalition or ["Non-Partisan"]
        fac_name = coal[0] if reason != "coup" else (coal[-1] if len(coal) > 1 else "Security Junta")
        title = _LEADER_TITLES.get(self.regime_type, "Chief Executive")
        if not self.formal_active:
            title = "Expedition Lead"
        elif self.regime_type == "parliamentary" and self.ceremonial_monarch:
            title = "Prime Minister"

        return {
            "leader_id": lid,
            "name": fname,
            "title": title,
            "lineage_id": lin_id,
            "lineage_name": lin_name,
            "faction_name": fac_name,
            "term_start_year": round(float(year), 1),
            "age": round(float(self.rng.uniform(34.0, 56.0)), 1),
            "terms_served": 1,
            "illness_risk": 0.02,
            "approval": round(max(0.25, min(0.85, 0.62 - 0.35 * float(self.state.instability))), 3),
            "fiscal_prudence": round(float(self.rng.uniform(0.25, 0.90)), 2),
            "cohabitation": False,
            "survival_hazard": 0.03,
            "exit_reason": None,
            "entry_reason": reason,
        }

    def _update_elj_and_selectorate(
        self, dt, year, debt_to_gdp=0.0, r_minus_g=0.0, unearned_rent_ratio=0.0,
        active_war=False, lineages_engine=None, top1_share=0.22,
        one_world_reg=False, metal_price_chg=0.0,
    ):
        """
        Batch 14A/14B core update (Sections 2.1–2.2):
          1. Rossiter crisis hysteresis H_crisis, technocratic delegation gated by nondelegation_gate, & exec_const_drag
          2. Effective winning coalition sel_W_eff (Top 1% & lineage HHI capture), space PSNR/common-heritage rents, & Δhazard_glut
          3. Executive Leader age/illness/approval/cohabitation/survival hazard & succession
        """
        self._ensure_batch14_defaults()
        self.just_leader_event = None
        base_reg = self.regime_type if self.regime_type in ELJ_BASELINES else self._target_regime_type
        t_e, t_l, t_j = ELJ_BASELINES.get(base_reg, (0.34, 0.44, 0.22))
        psi = float(self.state.instability)

        # Lineage HHI concentration (C_lineage in [0, 1])
        c_lineage = 0.15
        if lineages_engine is not None and getattr(lineages_engine, "lineages", None):
            shares = [max(0.0, float(l.share)) for l in lineages_engine.lineages]
            sh_sum = sum(shares) or 1.0
            c_lineage = sum((s / sh_sum) ** 2 for s in shares)

        # Terrestrial PSNR vs outer-space common-heritage rents (one_world_reg=1 removes unilateral space rent!)
        r_terr = min(0.55, float(unearned_rent_ratio) * 0.55)
        r_space = float(unearned_rent_ratio) * 0.45
        unearned_eff = max(0.0, min(1.0, r_terr + (0.0 if one_world_reg else r_space)))

        # Rossiter sticky crisis hysteresis H_crisis (τ_decay = 55 yr)
        gamma_term = 1.0 if self.elj_balance["L"] >= self.elj_balance["E"] else 0.10
        h_decay = self.crisis_hysteresis * math.exp(-max(0.0, dt) / 55.0)
        h_add = 0.015 * max(0.0, psi - 0.65) * (1.0 - gamma_term) * min(5.0, dt)
        self.crisis_hysteresis = round(max(0.0, min(0.35, h_decay + h_add)), 4)

        # Executive Constitutionalism legitimacy drag & Judicial nondelegation gate
        self.exec_const_drag = round(max(0.0, self.elj_balance["E"] - 0.48) * (1.0 - self.elj_balance["J"]), 4)
        nd_gate = self.court.nondelegation_gate() if hasattr(self.court, "nondelegation_gate") else 0.35
        del_erosion = 0.14 * self.technocracy_index * (1.0 - nd_gate)

        # Selectorate Theory with Oligarchic Capture (sel_W_eff)
        sw_base, ss_base = SELECTORATE_BASELINES.get(base_reg, (0.50, 0.80))
        if self.party_system == "one_party":
            sw_base = max(0.08, sw_base * 0.42)
            ss_base = max(sw_base + 0.08, ss_base * 0.85)
        elif self.vertical_structure in ("federal", "municipalist_council"):
            sw_base = min(0.92, sw_base + 0.08)
        if sw_base < 0.50:
            sw_base = max(0.06, sw_base - 0.08 * unearned_eff)
        sel_w = float(max(0.05, min(0.95, sw_base)))
        sel_s = float(max(sel_w + 0.02, min(1.0, ss_base)))
        sel_w_eff = float(max(0.04, min(1.0, sel_w * (1.0 - 0.45 * max(0.0, min(1.0, top1_share))) * (1.0 - 0.30 * c_lineage))))
        sel_ratio = sel_w_eff / sel_s
        loyalty_norm = 1.0 - sel_ratio
        x_share = float(max(0.05, min(0.95, sel_w_eff / (sel_w_eff + (1.0 - sel_w_eff) * (1.0 + loyalty_norm)))))
        g_share = float(1.0 - x_share)
        slack = float(max(0.0, min(0.65, (1.0 - x_share) * loyalty_norm * (0.65 + 0.35 * unearned_eff))))
        opt_tax = float(max(0.08, min(0.55, 0.14 + 0.28 * (1.0 - sel_w_eff) + 0.10 * loyalty_norm - 0.08 * unearned_eff)))
        eta_war = float(0.35 + 0.65 * sel_w_eff)
        lock_in = bool(sel_w_eff >= 0.52 and sel_ratio >= 0.55)
        self.selectorate = {
            "sel_W": round(sel_w, 3),
            "sel_W_eff": round(sel_w_eff, 3),
            "sel_S": round(sel_s, 3),
            "sel_ratio": round(sel_ratio, 3),
            "loyalty_norm": round(loyalty_norm, 3),
            "slack_ratio": round(slack, 3),
            "public_goods_share_x": round(x_share, 3),
            "private_goods_share_g": round(g_share, 3),
            "unearned_rent_ratio": round(unearned_eff, 3),
            "democratic_lock_in": lock_in,
            "optimal_tax_rate": round(opt_tax, 3),
            "war_efficiency_eta": round(eta_war, 3),
            "lineage_hhi": round(c_lineage, 3),
        }

        # Raw (E, L, J) targets with crisis hysteresis, technocratic delegation, & exec_const_drag
        war_e = 0.08 if active_war else 0.0
        rent_e = 0.10 * unearned_eff
        crisis_e = 0.09 * max(0.0, psi - 0.45)
        e_raw = max(0.05, t_e + war_e + rent_e + crisis_e + del_erosion + self.crisis_hysteresis)
        l_raw = max(0.05, t_l + 0.08 * sel_w_eff - del_erosion - 0.50 * self.crisis_hysteresis)
        j_raw = max(0.05, t_j + 0.08 * (self.rule_of_law_index() - 0.5) + (0.04 if self.vertical_structure == "federal" else 0.0) - 0.25 * self.exec_const_drag)
        tot_elj = e_raw + l_raw + j_raw
        alpha = min(1.0, 0.18 * max(0.25, dt))
        e_new = (1.0 - alpha) * self.elj_balance["E"] + alpha * (e_raw / tot_elj)
        l_new = (1.0 - alpha) * self.elj_balance["L"] + alpha * (l_raw / tot_elj)
        j_new = (1.0 - alpha) * self.elj_balance["J"] + alpha * (j_raw / tot_elj)
        norm_elj = e_new + l_new + j_new
        e_r = round(e_new / norm_elj, 3)
        l_r = round(l_new / norm_elj, 3)
        self.elj_balance = {"E": e_r, "L": l_r, "J": round(max(0.0, 1.0 - e_r - l_r), 3)}

        self.technocracy_index = round(float(max(0.10, min(0.95, 0.25 + 0.55 * float(self.state.development) + 0.12 * self.elj_balance["J"]))), 3)

        # Executive Leader dynamics (+ asteroid market-glut shock Δhazard_glut)
        ld = self.executive_leader
        ld["age"] = round(float(ld["age"]) + dt, 1)
        ld["illness_risk"] = round(float(max(0.01, min(0.98, 0.02 + max(0.0, (ld["age"] - 62.0) / 38.0) ** 1.6))), 3)
        coal = getattr(self, "ideological_coalition_names", None) or self.governing_coalition or []
        ld["cohabitation"] = bool(self.regime_type in ("semi_presidential", "presidential") and coal and ld["faction_name"] not in coal)
        wage_ok = float(getattr(self.state, "real_wages", 1.0))
        ld["approval"] = round(float(max(0.05, min(0.98, 0.58 + 0.20 * (wage_ok - 1.0) - 0.35 * psi - 0.12 * max(0.0, float(debt_to_gdp) - 0.6) - (0.08 if ld["cohabitation"] else 0.0)))), 3)

        glut_haz = 0.45 * unearned_eff * max(0.0, -float(metal_price_chg))
        base_haz = 0.03 + 0.08 * sel_w_eff * max(0.0, 1.0 - wage_ok) + 0.05 * psi + glut_haz
        if sel_w_eff < 0.35:
            base_haz = max(0.01, base_haz - 0.06 * slack) + 0.14 * ld["illness_risk"]
        elif ld["cohabitation"]:
            base_haz += 0.04
        ld["survival_hazard"] = round(float(max(0.005, min(0.65, base_haz))), 3)

        exit_reason = None
        if ld["age"] >= 86.0 or (ld["illness_risk"] > 0.72 and self.rng.random() < 0.22 * min(3.0, dt)):
            exit_reason = "hereditary_succession" if self.regime_type == "absolute_monarchy" else "death_in_office"
        elif self.formal_active and not lock_in and sel_w < 0.35 and (ld["illness_risk"] > 0.45 or psi > 0.68) and self.rng.random() < 0.06 * min(3.0, dt):
            exit_reason = "coup"
        elif self.formal_active and self.regime_type == "parliamentary" and ld["approval"] < 0.32 and self.rng.random() < 0.12 * min(3.0, dt):
            exit_reason = "no_confidence"
        elif self.formal_active and self.regime_type in ("presidential", "semi_presidential") and self.elj_balance["L"] > 0.32 and ld["approval"] < 0.22 and self.rng.random() < 0.08 * min(3.0, dt):
            exit_reason = "impeachment"
        elif self.formal_active and self.regime_type not in ("absolute_monarchy", "dictatorship") and (year - ld["term_start_year"]) >= (8.0 if self.regime_type == "directorial" else 10.0):
            exit_reason = "term_expiry"

        if exit_reason:
            old_ld = dict(ld)
            old_ld["exit_reason"] = exit_reason
            old_ld["term_end_year"] = round(float(year), 1)
            self.former_leaders.append(old_ld)
            if len(self.former_leaders) > 12:
                self.former_leaders = self.former_leaders[-12:]
            keep_lin = (old_ld["lineage_id"], old_ld["lineage_name"]) if exit_reason == "hereditary_succession" else None
            self.executive_leader = self._spawn_executive_leader(
                year=year, reason=exit_reason, lineages_engine=lineages_engine, keep_lineage=keep_lin,
            )
            ev_type = "coup" if exit_reason == "coup" else ("no_confidence" if exit_reason == "no_confidence" else ("impeachment" if exit_reason == "impeachment" else "leader_succession"))
            self.just_leader_event = {
                "type": ev_type,
                "severity": "critical" if exit_reason in ("coup", "impeachment") else "minor",
                "state_id": self.state.id,
                "state_name": self.state.name,
                "causes": ["selectorate_coup" if exit_reason == "coup" else ("cohabitation_crisis" if ld["cohabitation"] else "legislative_majority")],
                "msg": f"[{self.state.name}] Executive transition ({exit_reason.replace('_', ' ')}): {old_ld['name']} ({old_ld['lineage_name']}) → {self.executive_leader['name']} ({self.executive_leader['lineage_name']}, {self.executive_leader['title']}).",
            }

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
        if self.regime_type in ("parliamentary", "directorial"):
            self.abm_model = ParliamentaryModel(
                num_legislators=n_legs, num_constituencies=n_const, num_parties=n_parties, seed=seed
            )
        elif self.regime_type in ("presidential", "absolute_monarchy", "dictatorship", "theocratic"):
            self.abm_model = RepublicanModel(
                num_legislators=n_legs, num_constituencies=n_const, num_parties=n_parties, seed=seed
            )
        else:
            self.abm_model = SemiPresidentialModel(
                num_legislators=n_legs, num_constituencies=n_const, num_parties=n_parties, seed=seed
            )
        self._sync_party_seats_from_memes()
        self.governing_coalition = self._solve_coalition_csp()

    def _sync_party_seats_from_memes(self, debt_to_gdp=0.0, r_minus_g=0.0, pd=None, ecumenopolis_active=False):
        """Distributes dynamic odd `self.total_seats` parliamentary seats across 4 political blocs
        using the closed-form seat formula + state ideology, debt stress, and r-g inequality."""
        stance = self.state.environmental_stance
        instab = self.state.instability
        sid = int(self.state.id)
        if pd:
            codified = str(self.amendment_procedure).lower() != "uncodified"
            s_next, s_tgt = compute_parliament_seats(
                s_prev=self.total_seats,
                population=max(1.0, float(self.state.population)),
                education=float(self.state.development),
                mobilization=float(pd.get("societal_mobilization_M", 0.35)),
                accountability=float(pd.get("accountability_A", 0.35)),
                regime_type=str(pd.get("narrow_corridor_regime", self.regime_type)),
                state_capacity=float(pd.get("state_capacity_S", 0.35)),
                corruption_index=float(pd.get("corruption_index", 0.12)),
                corruption_stage=int(pd.get("corruption_stage", 1)),
                f_ideo=max(2, int(getattr(self, "ideological_factions_count", 4) or 4)),
                psi=float(instab),
                municipalist_commons=bool(pd.get("municipalist_commons", {}).get("participatory_budgeting", False)),
                accelerated_politics=(pd.get("constitutional_speed_mode") == "accelerated_politics"),
                ecumenopolis_active=bool(ecumenopolis_active),
                light_lag_min=0.0,
                num_units=1,
                asymmetrical_veto=bool(pd.get("asymmetrical_plurinational_veto", False)),
                codified=codified,
                rule_of_law=float(pd.get("rule_of_law_L", self.rule_of_law_index())),
                mutual_toleration=float(pd.get("mutual_toleration", 0.75)),
                institutional_forbearance=float(pd.get("institutional_forbearance", 0.75)),
            )
            self.total_seats = s_next
            self.target_seats = s_tgt
        n_seats = max(5, int(self.total_seats))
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
        counts = [max(1, int(round(n_seats * w / total_w))) for w in weights]
        while sum(counts) > n_seats:
            idx = counts.index(max(counts))
            counts[idx] -= 1
        while sum(counts) < n_seats:
            idx = counts.index(max(counts))
            counts[idx] += 1

        party_names = ["Eco-Progressives", "Techno-Centrists", "Industrialists", "Populist-Reformers"]
        party_ideo = [(-0.7, 0.8), (0.0, 0.3), (0.7, -0.7), (-0.4, -0.2)]
        self.party_seats = {
            party_names[i]: counts[i] for i in range(4)
        }

        # Synchronize ideological faction seat total to dynamic total_seats when present
        ideol_seats = getattr(self, "ideology_faction_seats", None)
        if isinstance(ideol_seats, dict) and ideol_seats:
            s_tot = max(5, int(self.total_seats))
            if sum(ideol_seats.values()) != s_tot:
                raw_sum = float(sum(max(1, v) for v in ideol_seats.values())) or 1.0
                scaled = {k: max(1, int(round(s_tot * max(1, v) / raw_sum))) for k, v in ideol_seats.items()}
                while sum(scaled.values()) > s_tot:
                    km = max(scaled, key=scaled.get)
                    scaled[km] -= 1
                while sum(scaled.values()) < s_tot:
                    km = max(scaled, key=scaled.get)
                    scaled[km] += 1
                self.ideology_faction_seats = scaled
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
        of parliamentary parties (dynamic majority = total_seats // 2 + 1) with compatible ideologies.
        """
        names = list(self.party_seats.keys())
        seats = [self.party_seats[n] for n in names]
        # Ideological positions (-1 eco/left to +1 industrial/right)
        ideo = [-0.7, 0.0, 0.7, -0.4]

        prob = constraint.Problem()
        for idx, name in enumerate(names):
            prob.addVariable(name, [0, 1])

        maj = (sum(seats) // 2) + 1
        # Must achieve majority (>= floor(total/2) + 1 seats)
        prob.addConstraint(
            lambda a, b, c, d: (a * seats[0] + b * seats[1] + c * seats[2] + d * seats[3]) >= maj,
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
                lambda a, b, c, d: (a * seats[0] + b * seats[1] + c * seats[2] + d * seats[3]) >= maj,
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
            if self.regime_type in ("parliamentary", "directorial"):
                # Strong party discipline in parliamentary/directorial systems
                vote_yes = personal_yes if not in_coalition else (dist < 1.55)
            elif self.regime_type == "presidential":
                # Individual legislator autonomy in presidential systems
                vote_yes = personal_yes
            else:
                vote_yes = dist < 1.38

            leg.record_vote(bill, vote_yes)
            if vote_yes:
                yes_votes += 1
            else:
                no_votes += 1

        # Executive veto check for Presidential / Semi-Presidential
        vetoed = False
        if self.regime_type in ("presidential", "semi_presidential") and yes_votes > no_votes:
            pres = getattr(self.abm_model, "president", None)
            if pres:
                p_dist = ((pres.ideology[0] - bill.ideology[0]) ** 2 + (pres.ideology[1] - bill.ideology[1]) ** 2) ** 0.5
                if p_dist > 1.50 and yes_votes < 14:  # Vetoed unless 2/3 override (14/21)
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

    def _lookup_dual_citation(self, dim: str, query_vec, dual_prior=None) -> tuple[str, str]:
        """Dual-channel corpus citation lookup (never blends space & doctrinal embeddings)."""
        if dual_prior is None or not query_vec:
            return "", ""
        try:
            import numpy as _np
            is_space = (dim == "expansion")
            channel = getattr(dual_prior, "space_economy", None) if is_space else getattr(dual_prior, "doctrinal", None)
            if channel is None:
                channel = getattr(dual_prior, "doctrinal", None)
            if channel is None or len(query_vec) != channel.dimensions:
                return "", ""
            q = _np.array(query_vec, dtype=_np.float32)
            hits = channel.top_matching_concepts(q, top_k=1)
            if hits:
                h = hits[0]
                return str(h.get("source_file", "")), str(h.get("excerpt", h.get("text", "")))[:180]
        except Exception:
            pass
        return "", ""

    def step(
        self, dt, year, meme_landscape, era_id="outpost_pods",
        debt_to_gdp=0.0, r_minus_g=0.0, pd=None, ecumenopolis_active=False,
        unearned_rent_ratio=0.0, active_war=False, lineages_engine=None,
        ideology_engine=None, dual_prior=None, orgs_geniuses=None,
        top1_share=0.22, one_world_reg=False, metal_price_chg=0.0,
        overshoot_sev=0.0, flood_evac_share=0.0, habitability=0.5,
    ):
        self._ensure_batch14_defaults()
        self.just_enacted = []
        self.just_decided = []
        self.just_constitutional_moment = None
        self.just_leader_event = None
        self.just_landmark_event = None
        self.just_promoted_genius = None

        self._update_elj_and_selectorate(
            dt, year, debt_to_gdp=debt_to_gdp, r_minus_g=r_minus_g,
            unearned_rent_ratio=unearned_rent_ratio, active_war=active_war,
            lineages_engine=lineages_engine, top1_share=top1_share,
            one_world_reg=one_world_reg, metal_price_chg=metal_price_chg,
        )

        # Lagged legislative zeitgeist & Apex Court bench update (always safe when doctrine vec exists)
        pol_vec = ideology_engine.get_polity_vec(self.state.id) if (ideology_engine and hasattr(ideology_engine, "get_polity_vec")) else None
        if pol_vec:
            veto_heavy = 1.0 if (pd or {}).get("constitutional_speed_mode") == "veto_heavy" else 0.0
            accel_pol = 1.0 if (pd or {}).get("constitutional_speed_mode") == "accelerated_politics" else 0.0
            alpha_leg = min(1.0, max(0.04, dt / (18.0 * (1.0 + 0.5 * veto_heavy) * (1.0 - 0.4 * accel_pol))))
            self.leg_doctrine_vec = _blend_vec(self.leg_doctrine_vec, pol_vec, alpha_leg)
        self.court.step_bench(
            dt, year, leg_vec=self.leg_doctrine_vec or pol_vec,
            psi=float(self.state.instability), lineages_engine=lineages_engine,
            appointed_by=str(self.executive_leader.get("name", "Executive")),
        )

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
            self._sync_party_seats_from_memes(debt_to_gdp=debt_to_gdp, r_minus_g=r_minus_g, pd=pd, ecumenopolis_active=ecumenopolis_active)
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

        # 3. Legislative Proposal Driven by Ideology Coalition Axes + Selectorate + Overton Window Gate
        if self.rng.random() < 0.14 * dt:
            coal_axes = ideology_engine.get_polity_coalition_axes(self.state.id) if (ideology_engine and hasattr(ideology_engine, "get_polity_coalition_axes")) else {}
            ov_win = ideology_engine.get_polity_overton(self.state.id) if (ideology_engine and hasattr(ideology_engine, "get_polity_overton")) else {}
            dim = self.rng.choice(POLICY_DIMS)
            axis_map = {
                "property": ("commons_vs_enclosure", 1.0),
                "environment": ("precaution_vs_acceleration", -1.0),
                "welfare": ("social_solidarity_vs_individualism", -1.0),
                "tech": ("precaution_vs_acceleration", 1.0),
                "expansion": ("autonomy_vs_centralism", 1.0),
            }
            ax_key, ax_sign = axis_map[dim]
            if ax_key in coal_axes:
                direction = float(coal_axes[ax_key]) * ax_sign
                if dim == "welfare":
                    direction += 0.35 * (float(self.selectorate.get("public_goods_share_x", 0.6)) - 0.5)
            else:
                direction = float(self.state.environmental_stance) if dim == "environment" else (float(self.selectorate.get("public_goods_share_x", 0.55)) - 0.45)

            # Overton Window eligibility gate (with autocratic sel_W_eff < 0.20 & Ackerman PSI > 0.70 bypasses)
            ov_status = "acceptable"
            gate_pass = True
            if ax_key in ov_win:
                w_info = ov_win[ax_key]
                d_ov = abs(float(coal_axes.get(ax_key, 0.0)) - float(w_info["center"])) / max(0.08, float(w_info["width"]))
                if d_ov <= 1.0:
                    ov_status = "acceptable"
                elif d_ov <= 1.5:
                    ov_status = "radical"
                    gate_pass = (self.rng.random() < 0.72)
                else:
                    ov_status = "unthinkable"
                    autocrat_bypass = (float(self.selectorate.get("sel_W_eff", 0.5)) < 0.20)
                    ack_bypass = (float(self.state.instability) > 0.70)
                    gate_pass = autocrat_bypass or ack_bypass
            self.last_overton_status = ov_status

            variant = "expansive" if direction >= 0 else "restrictive"
            tmpl = RULE_LIBRARY[dim][variant]

            if gate_pass:
                passed, share = self._conduct_abm_roll_call(dim, 1.0 if direction >= 0 else -1.0, year)
            else:
                passed, share = False, 0.0
            if passed:
                coal_names = getattr(self, "ideological_coalition_names", None) or []
                proposer_name = coal_names[0] if coal_names else str(self.executive_leader.get("name", "Assembly"))
                c_src, c_exc = self._lookup_dual_citation(dim, self.leg_doctrine_vec or pol_vec, dual_prior=dual_prior)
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
                    corpus_source=c_src,
                    corpus_excerpt=c_exc,
                    overton_status=ov_status,
                )
                # SMT/Z3 Constitutional Verification at enactment gate
                sat, conflict, backend = self.verifier.verify_bill(self.active_rules(), candidate)
                candidate.smt_verified = sat
                if sat:
                    if not any(r.statute_code == candidate.statute_code for r in self.active_rules()):
                        self._register_rule(candidate)
                        self.just_enacted.append(candidate)
                else:
                    self.amendment_history.append({
                        "year": round(year, 1),
                        "event": f"Blocked by {backend}: {conflict}",
                    })

        # 4. Judicial Dispute Adjudication (Bobbitt 6-Modality Bench + Non-Binary Citation DAG + Dual-Channel Citations)
        active = self.active_rules()
        if active and self.rng.random() < 0.10 * dt:
            rule = self.rng.choice(active)
            point = self.rng.choice(["scope", "remedy", "unconstitutionality"])
            c_src, c_exc = self._lookup_dual_citation("law", self.court.bench_doctrine_vec() or pol_vec, dual_prior=dual_prior)
            verdict, prec, how, is_landmark, promoted_j = self.court.adjudicate(
                rule, point, active, year,
                psi=float(self.state.instability), debt_to_gdp=debt_to_gdp,
                exec_const_drag=self.exec_const_drag, overshoot_sev=overshoot_sev,
                flood_evac_share=flood_evac_share, habitability=habitability,
                corpus_source=c_src, corpus_excerpt=c_exc,
            )
            self.just_decided.append((rule, point, verdict, prec, how))
            if is_landmark:
                self.just_landmark_event = {
                    "type": "landmark_ruling",
                    "severity": "critical",
                    "state_id": self.state.id,
                    "state_name": self.state.name,
                    "causes": ["landmark_supersession", "judicial_review"],
                    "msg": f"[{self.state.name} Apex Court] LANDMARK RULING ({prec.author_justice}): Case #{prec.pid} ({prec.relation_type}) on {rule.statute_code} — {prec.rationale}.",
                }
            if promoted_j and orgs_geniuses is not None and hasattr(orgs_geniuses, "register_paradigm_justice"):
                g_ev = orgs_geniuses.register_paradigm_justice(
                    promoted_j, self.state, year, ruling_excerpt=c_exc or prec.rationale, corpus_source=c_src,
                )
                if g_ev:
                    self.just_promoted_genius = g_ev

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
        self._ensure_batch14_defaults()
        mods = self.aggregate_modifiers()
        citations = [
            {"from": u, "to": v, "relation": d.get("relation", "cites")}
            for u, v, d in self.court.citation_graph.edges(data=True)
        ]
        bench_phil, bench_ent = self.court.bench_dominant_philosophy()
        return {
            "state_id": self.state.id,
            "state_name": self.state.name,
            "regime_type": self.regime_type,
            "vertical_structure": self.vertical_structure,
            "party_system": self.party_system,
            "technocracy_index": self.technocracy_index,
            "ceremonial_monarch": self.ceremonial_monarch,
            "elj_balance": dict(self.elj_balance),
            "crisis_hysteresis": self.crisis_hysteresis,
            "exec_const_drag": self.exec_const_drag,
            "last_overton_status": self.last_overton_status,
            "selectorate": dict(self.selectorate),
            "executive_leader": dict(self.executive_leader),
            "former_leaders": list(self.former_leaders[-5:]),
            "court_profile": {
                "dominant_philosophy": bench_phil,
                "entropy": bench_ent,
                "mean_bobbitt": self.court.bench_mean_bobbitt(),
                "nondelegation_gate": round(self.court.nondelegation_gate(), 3),
                "has_founding_vec": bool(self.court.founding_vec),
                "has_leg_vec": bool(self.leg_doctrine_vec),
                "justices": [
                    {k: v for k, v in j.items() if k not in ("vec", "formative_vec")}
                    for j in self.court.justices
                ],
            },
            "amendment_procedure": self.amendment_procedure,
            "party_seats": self.party_seats,
            "ideology_faction_seats": dict(getattr(self, "ideology_faction_seats", {}) or {}),
            "ideological_coalition_names": list(getattr(self, "ideological_coalition_names", []) or []),
            "total_seats": self.total_seats,
            "target_seats": self.target_seats,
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
        # Batch 13C: State Power, Decay, Guardrails, & Plural Governance Toggles (zero hard-coded year timers)
        self.political_dynamics = {
            "narrow_corridor_regime": "absent",  # absent | despotic | shackled | paper_leviathan
            "state_capacity_S": 0.25,
            "rule_of_law_L": 0.40,
            "accountability_A": 0.30,
            "societal_mobilization_M": 0.35,
            "asabiyyah_cohesion": 0.82,
            "bennabi_synthesis": 0.65,
            "jabri_triad": {"qabila": 0.45, "ghanima": 0.20, "aqida": 0.35},
            "corruption_stage": 1,               # 1=isolated, 2=transactive/systemic, 3=tidal
            "corruption_index": 0.12,
            "mutual_toleration": 0.78,           # T_mut (Levitsky & Ziblatt)
            "institutional_forbearance": 0.76,   # F_inst
            "relative_autonomy": 0.50,           # Poulantzas vs Miliband
            "reserve_privilege_index": 0.15,     # Dalio exorbitant privilege & run risk
            "reserve_run_risk": 0.05,
            "imperial_modality": "multipolar_restraint",  # Go imperial modality
            "ecological_masking_risk": 0.0,      # Diamond ecological masking
            "asymmetrical_plurinational_veto": True,      # Rejects uniform cafe-para-todos
            "constitutional_speed_mode": "veto_heavy",    # veto_heavy | accelerated_politics (Unger)
            "municipalist_commons": {
                "participatory_budgeting": False,
                "bound_mandates": False,
            },
        }

    @staticmethod
    def compute_nested_council_tiers(population: float) -> dict:
        """
        Preserves the realistic 1499-seat deliberative ceiling per chamber while
        scaling representation for billion- to quadrillion-scale federations via
        nested council tiers: T(N) = 1 + max(0, ceil(log10(N / 1e7) / 3)).
        """
        n_pop = max(1.0, float(population))
        if n_pop <= 1.0e7:
            tiers = 1
        else:
            tiers = 1 + max(0, int(math.ceil(math.log10(n_pop / 1.0e7) / 3.0)))
        labels = [
            "Local Citizen Assemblies",
            "Regional / District Councils",
            "Planetary Parliament",
            "Orbital & System Senate",
            "Interstellar Confederation Council",
        ]
        return {
            "chamber_seat_cap": 1499,
            "tier_count": tiers,
            "tier_labels": labels[:min(len(labels), tiers)],
        }

    def register_sovereign_state(self, state_obj, year: float = 0.0, formal_active: bool = True):
        """Registers a newly independent off-world sovereign state with full institutions."""
        if state_obj.id in self.systems:
            return self.systems[state_obj.id]
        sys_s = StateInstitutionalSystem(state_obj, rng_seed=self.seed + state_obj.id * 31 + int(year), formal_active=formal_active)
        self.systems[state_obj.id] = sys_s
        return sys_s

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

    def _refresh_one_world_parliament(self, states, psi_global=0.15, ecumenopolis_active=False):
        if not self.one_world_gov["active"]:
            return
        party_totals = defaultdict(float)
        tot_pop = sum(max(1.0, s.population) for s in states) or 1.0
        fed_units = []
        for s in states:
            sys_s = self.systems[s.id]
            w = max(1.0, s.population) / tot_pop
            src_seats = getattr(sys_s, "ideology_faction_seats", None) or sys_s.party_seats or {}
            src_coal = getattr(sys_s, "ideological_coalition_names", None) or sys_s.governing_coalition
            for p_name, seats in src_seats.items():
                party_totals[p_name] += seats * w
            fed_units.append({
                "state_id": s.id,
                "state_name": s.name,
                "regime_type": sys_s.regime_type,
                "party_seats": dict(src_seats),
                "governing_coalition": list(src_coal),
                "rule_of_law": sys_s.rule_of_law_index(),
            })
        t_sum = sum(party_totals.values()) or 1.0
        pd = self.political_dynamics
        # Propagate live One-World Parliament inputs
        s_next_ow, _ = compute_parliament_seats(
            s_prev=int(self.one_world_gov.get("total_seats", 101)),
            population=tot_pop,
            education=float(pd.get("state_capacity_S", 0.5)),
            mobilization=float(pd.get("societal_mobilization_M", 0.5)),
            accountability=float(pd.get("accountability_A", 0.5)),
            regime_type="parliamentary_federation",
            state_capacity=float(pd.get("state_capacity_S", 0.5)),
            corruption_index=float(pd.get("corruption_index", 0.12)),
            corruption_stage=int(pd.get("corruption_stage", 1)),
            f_ideo=max(2, len(party_totals)),
            psi=float(psi_global),
            municipalist_commons=bool(pd.get("municipalist_commons", {}).get("participatory_budgeting", False)),
            accelerated_politics=(pd.get("constitutional_speed_mode") == "accelerated_politics"),
            ecumenopolis_active=bool(ecumenopolis_active or tot_pop >= 5.0e11),
            light_lag_min=0.0,
            num_units=len(states),
            asymmetrical_veto=bool(pd.get("asymmetrical_plurinational_veto", True)),
            codified=True,
            rule_of_law=float(pd.get("rule_of_law_L", 0.65)),
            mutual_toleration=float(pd.get("mutual_toleration", 0.75)),
            institutional_forbearance=float(pd.get("institutional_forbearance", 0.75)),
        )
        self.one_world_gov["total_seats"] = s_next_ow
        ow_seats = {p: max(1, int(round(s_next_ow * v / t_sum))) for p, v in party_totals.items()}
        # Normalize exactly to dynamic odd total_seats
        while sum(ow_seats.values()) > s_next_ow and ow_seats:
            k_max = max(ow_seats, key=ow_seats.get)
            ow_seats[k_max] -= 1
        while sum(ow_seats.values()) < s_next_ow and ow_seats:
            k_max = max(ow_seats, key=ow_seats.get)
            ow_seats[k_max] += 1
        maj_ow = (s_next_ow // 2) + 1
        sorted_p = sorted(ow_seats.items(), key=lambda kv: kv[1], reverse=True)
        coal, acc = [], 0
        for p, cnt in sorted_p:
            coal.append(p)
            acc += cnt
            if acc >= maj_ow:
                break
        self.one_world_gov["party_seats"] = ow_seats
        self.one_world_gov["governing_coalition"] = coal
        self.one_world_gov["federated_units"] = fed_units

    def activate_formal_institutions(self, year):
        for sys_s in self.systems.values():
            sys_s.activate_formal(year=year, seed=self.seed + int(round(year)))

    def step(
        self, dt, year, states, meme_landscape,
        era_id="outpost_pods", formal_active=False,
        debt_by_state=None, r_minus_g_by_state=None,
        ecumenopolis_active=False, avg_rule_of_law=0.0,
        institutional_pillars=None, psi_global=0.1,
        gini_global=0.30, omega_eco=1.0, gdp_growth_g=0.02,
        unearned_rent_ratio=0.0, active_wars=None, lineages_engine=None,
        ideology_engine=None, dual_prior=None, orgs_geniuses=None,
        top1_share=0.22, metal_price_chg=0.0, overshoot_sev=0.0,
        flood_evac_share=0.0, habitability=0.5, max_light_lag_min=0.0,
    ):
        events = []
        debt_map = debt_by_state or {}
        rg_map = r_minus_g_by_state or {}
        war_pairs = active_wars or set()
        warring_states = {sid for pair in war_pairs for sid in pair}
        one_world_reg = bool(self.one_world_gov.get("active") and self.one_world_gov.get("chokepoint_authority"))
        if formal_active:
            self.activate_formal_institutions(year)
        for s in states:
            sys_s = self.systems[s.id]
            sys_s.step(
                dt, year, meme_landscape, era_id=era_id,
                debt_to_gdp=debt_map.get(s.id, 0.0),
                r_minus_g=rg_map.get(s.id, 0.0),
                pd=self.political_dynamics,
                ecumenopolis_active=ecumenopolis_active,
                unearned_rent_ratio=unearned_rent_ratio,
                active_war=(s.id in warring_states),
                lineages_engine=lineages_engine,
                ideology_engine=ideology_engine,
                dual_prior=dual_prior,
                orgs_geniuses=orgs_geniuses,
                top1_share=top1_share,
                one_world_reg=one_world_reg,
                metal_price_chg=metal_price_chg,
                overshoot_sev=overshoot_sev,
                flood_evac_share=flood_evac_share,
                habitability=habitability,
            )
            if getattr(sys_s, "just_leader_event", None):
                events.append(sys_s.just_leader_event)
            if getattr(sys_s, "just_landmark_event", None):
                events.append(sys_s.just_landmark_event)
            if getattr(sys_s, "just_promoted_genius", None):
                events.append(sys_s.just_promoted_genius)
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

        # Light-lag autonomy requirement A_req(tau) & QMU market-federalism gap (Section 2.6)
        tau_s = max(0.0, float(max_light_lag_min) * 60.0)
        self.political_dynamics["light_lag_autonomy_req"] = round(1.0 - math.exp(-tau_s / 120.0), 3)
        self.political_dynamics["global_market_federalism_gap"] = round(
            max(0.0, float(gini_global) - 0.18) if one_world_reg else 0.0, 3
        )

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
            self._refresh_one_world_parliament(states, psi_global=psi_global, ecumenopolis_active=ecumenopolis_active)

        # --- Batch 13C: Update Narrow Corridor, Cohesion, Corruption, Guardrails, & Pluralism ---
        # Canonical (S, L, A): InstitutionsManager owns rule_of_law_L from actual statutes/courts,
        # blended gently with fiscal debt stress from MacroEconomyEngine (P-03 unification).
        pd = self.political_dynamics
        pil = institutional_pillars or {}
        actual_rol_avg = (
            sum(sys_s.rule_of_law_index() for sys_s in self.systems.values()) / max(1, len(self.systems))
            if self.systems else 0.40
        )
        avg_debt_tmp = (sum(debt_map.values()) / max(1, len(debt_map))) if debt_map else 0.0
        debt_rol_drag = 0.25 * min(1.0, avg_debt_tmp)
        s_cap = float(pil.get("state_capacity_S", pd["state_capacity_S"]))
        l_law = max(0.05, min(1.0, 0.70 * actual_rol_avg + 0.30 * float(pil.get("rule_of_law_L", actual_rol_avg)) - debt_rol_drag))
        a_acc = float(pil.get("accountability_A", pd["accountability_A"]))
        pd["state_capacity_S"] = round(s_cap, 3)
        pd["rule_of_law_L"] = round(l_law, 3)
        pd["accountability_A"] = round(a_acc, 3)

        # Societal mobilization M_t (Red Queen counterweight)
        mob = max(0.05, min(1.0, 0.25 + 0.45 * a_acc + 0.25 * min(1.0, float(psi_global)) + (0.10 if formal_active else 0.0)))
        pd["societal_mobilization_M"] = round(mob, 3)
        if s_cap < 0.30 and mob >= 0.30:
            pd["narrow_corridor_regime"] = "absent"
        elif s_cap < 0.35 and mob < 0.30:
            pd["narrow_corridor_regime"] = "paper_leviathan"
        elif s_cap - mob > 0.22:
            pd["narrow_corridor_regime"] = "despotic"
        else:
            pd["narrow_corridor_regime"] = "shackled"

        # Ibn Khaldun / Bennabi cohesion & luxury-decay (state-driven, zero year timers)
        avg_debt = (sum(debt_map.values()) / max(1, len(debt_map))) if debt_map else 0.0
        luxury_decay = max(0.0, 0.012 * s_cap + 0.015 * max(0.0, float(gini_global) - 0.35))
        crisis_renewal = 0.020 * max(0.0, float(psi_global) - 0.50) * (1.0 - pd["asabiyyah_cohesion"])
        pd["asabiyyah_cohesion"] = round(max(0.10, min(1.0, pd["asabiyyah_cohesion"] + (crisis_renewal - luxury_decay) * min(2.0, dt))), 3)
        pd["bennabi_synthesis"] = round(max(0.10, min(1.0, 0.45 * pd["asabiyyah_cohesion"] + 0.35 * l_law + 0.20 * float(omega_eco))), 3)

        # Jabri deep-structure triad (Qabila / Ghanima / Aqida)
        qab = max(0.05, 0.55 - 0.35 * s_cap)
        gha = max(0.05, 0.15 + 0.45 * min(1.0, avg_debt + float(gini_global) * 0.5))
        aqi = max(0.05, 0.30 + 0.25 * pd["asabiyyah_cohesion"])
        tri_sum = qab + gha + aqi
        pd["jabri_triad"] = {"qabila": round(qab / tri_sum, 3), "ghanima": round(gha / tri_sum, 3), "aqida": round(aqi / tri_sum, 3)}

        # Alatas corruption stages (1=isolated, 2=transactive/systemic, 3=tidal)
        corr = max(0.02, min(1.0, 0.40 * (1.0 - l_law) + 0.35 * float(gini_global) + 0.25 * min(1.0, avg_debt) - 0.20 * a_acc))
        pd["corruption_index"] = round(corr, 3)
        pd["corruption_stage"] = 3 if corr >= 0.62 else (2 if corr >= 0.34 else 1)

        # Levitsky & Ziblatt democratic guardrails (T_mut, F_inst)
        pol_drag = max(0.0, float(psi_global) - 0.35) * 0.35 + max(0.0, float(gini_global) - 0.45) * 0.25
        guard_recover = 0.04 * l_law * a_acc
        pd["mutual_toleration"] = round(max(0.05, min(1.0, pd["mutual_toleration"] + (guard_recover - pol_drag * 0.12) * min(2.0, dt))), 3)
        pd["institutional_forbearance"] = round(max(0.05, min(1.0, pd["institutional_forbearance"] + (guard_recover - pol_drag * 0.15) * min(2.0, dt))), 3)

        # Poulantzas vs Miliband relative state autonomy (expands with pressure from below)
        pd["relative_autonomy"] = round(max(0.10, min(0.95, 0.30 + 0.45 * mob * (1.0 - corr) + 0.20 * min(1.0, float(psi_global)))), 3)

        # Dalio reserve-currency privilege & Go imperial modality
        priv = max(0.0, min(1.0, (0.55 if self.one_world_gov["active"] else 0.20) + 0.35 * s_cap - 0.25 * corr))
        pd["reserve_privilege_index"] = round(priv, 3)
        pd["reserve_run_risk"] = round(max(0.0, min(1.0, priv * max(0.0, avg_debt - 0.60) * 0.90 + 0.25 * max(0.0, float(psi_global) - 0.55))), 3)
        pd["imperial_modality"] = "unipolar_hegemony" if (self.one_world_gov["active"] or len(states) <= 1) else ("multipolar_intervention" if float(psi_global) >= 0.45 else "multipolar_restraint")

        # Diamond ecological masking (overshoot hidden while growth stays positive)
        pd["ecological_masking_risk"] = round(max(0.0, min(1.0, max(0.0, 1.0 - float(omega_eco)) * (1.0 + max(0.0, float(gdp_growth_g)) * 8.0))), 3)

        # Unger constitutional speed & Municipalist commons triggers
        pd["constitutional_speed_mode"] = "accelerated_politics" if (mob >= 0.62 and pd["mutual_toleration"] >= 0.45) else "veto_heavy"
        pd["municipalist_commons"]["participatory_budgeting"] = bool(a_acc >= 0.55 and mob >= 0.50)
        pd["municipalist_commons"]["bound_mandates"] = bool(a_acc >= 0.65 and pd["narrow_corridor_regime"] == "shackled")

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
        out = {}
        total_pop = 0.0
        for sid, sys_s in self.systems.items():
            d = sys_s.to_dict()
            p_est = float(getattr(sys_s.state, "population", 100.0))
            total_pop += p_est
            d["nested_council_tiers"] = self.compute_nested_council_tiers(p_est)
            out[str(sid)] = d
        owg = dict(self.one_world_gov)
        owg["nested_council_tiers"] = self.compute_nested_council_tiers(total_pop)
        out["one_world_gov"] = owg
        out["political_dynamics_13c"] = dict(self.political_dynamics)
        return out
