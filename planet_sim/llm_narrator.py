"""
planet_sim/llm_narrator.py
Optional Toggleable DeepSeek Narrative Sidecar (Default: Off, Zero-LLM Core).

Four explicit modes (strictly defaulting to `Off`):
  - `Off`             : Zero API calls; 100% deterministic simulation.
  - `On-Demand`       : Triggered only when the user clicks "Narrate" on a
                        selected event, schism, ruling, faction, or organization.
  - `Milestones`      : Auto-triggered only on Constitutional Moments, Schisms,
                        Paradigm Shifts, or Black Swans, bounded by strict
                        per-run call and token budget caps.
  - `Periodic Digest` : Auto-triggered every `digest_interval_years` when within
                        budget.

Every prompt is grounded strictly in hard simulation state (`rdflib` causal
provenance, `openfisca` statutes, `z3`/SAT rulings, `structural_axes` values)
plus top-k matching passages retrieved from `prior_embeddings/` (`prior_loader.py`),
hashed via SHA-256 for zero-cost cache hits, and outputs structured JSON for:
  1. Doctrinal Treatise
  2. Parliamentary Debate
  3. Syncretic Manifesto
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from typing import Any


NARRATOR_MODES: tuple[str, ...] = ("Off", "On-Demand", "Milestones", "Periodic Digest")
NARRATIVE_KINDS: tuple[str, ...] = ("doctrinal_treatise", "parliamentary_debate", "syncretic_manifesto")

MILESTONE_TRIGGER_TYPES: set[str] = {
    "constitutional_moment",
    "constitutional_rupture",
    "schism",
    "org_schism",
    "paradigm_shift",
    "genius_breakthrough",
    "black_swan",
    "colonial_independence",
}

DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_MODEL = "deepseek-chat"
# Approximate blended DeepSeek-V3/Chat pricing ($/1M tokens) for budget telemetry
COST_PER_1M_PROMPT_USD = 0.27
COST_PER_1M_COMPLETION_USD = 1.10


class DeepSeekNarrator:
    """
    Grounded, budget-capped, SHA-256-cached narrative generator.
    Strictly read-only with respect to simulation physics, SAT constraints, and state.
    """

    def __init__(self):
        self.mode: str = "Off"
        self.api_key: str = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        self.model: str = DEEPSEEK_MODEL

        # Strict per-run budget caps
        self.max_calls_per_run: int = 20
        self.max_tokens_per_run: int = 30_000
        self.digest_interval_years: float = 15.0
        self._last_digest_year: float = 0.0

        # Usage ledger
        self.calls_used: int = 0
        self.prompt_tokens_used: int = 0
        self.completion_tokens_used: int = 0
        self.cache_hits: int = 0
        self.estimated_cost_usd: float = 0.0
        self.last_error: str | None = None

        # SHA-256 cache & ordered artifact list
        self.cache: dict[str, dict[str, Any]] = {}
        self.narratives: list[dict[str, Any]] = []

    def configure(
        self,
        mode: str | None = None,
        max_calls_per_run: int | None = None,
        max_tokens_per_run: int | None = None,
        digest_interval_years: float | None = None,
        api_key: str | None = None,
    ) -> dict[str, Any]:
        if mode is not None and mode in NARRATOR_MODES:
            self.mode = mode
        if max_calls_per_run is not None:
            self.max_calls_per_run = max(1, min(200, int(max_calls_per_run)))
        if max_tokens_per_run is not None:
            self.max_tokens_per_run = max(500, min(500_000, int(max_tokens_per_run)))
        if digest_interval_years is not None:
            self.digest_interval_years = max(5.0, min(100.0, float(digest_interval_years)))
        if api_key is not None and api_key.strip():
            self.api_key = api_key.strip()
        return self.summary_dict()

    def _within_budget(self) -> bool:
        total_tok = self.prompt_tokens_used + self.completion_tokens_used
        return self.calls_used < self.max_calls_per_run and total_tok < self.max_tokens_per_run

    def build_grounded_context(
        self,
        sim: Any,
        target_type: str = "polity",
        target_id: str | int | None = None,
        top_k_concepts: int = 3,
    ) -> dict[str, Any]:
        """
        Extracts hard simulation state (RDF lineage, OpenFisca statutes, Z3/SAT
        rulings, structural_axes) and top-k `prior_embeddings` corpus excerpts.
        """
        states = sim.world.states
        sel_state = states[0] if states else None
        if target_type == "polity" and target_id is not None:
            try:
                sid = int(target_id)
                sel_state = next((s for s in states if s.id == sid), sel_state)
            except (TypeError, ValueError):
                pass

        # 1. Ideological factions & structural axes
        factions_data: list[dict[str, Any]] = []
        query_vec = None
        if sel_state is not None:
            for f in sim.ideology.polity_factions.get(sel_state.id, []):
                factions_data.append({
                    "faction_id": f.faction_id,
                    "name": f.name,
                    "tradition": f.tradition_key,
                    "seats": f.seats,
                    "founder_drift": round(f.founder_drift, 4),
                    "axes": {k: round(v, 3) for k, v in f.axes.items()},
                    "immutable_axioms": sorted(list(f.immutable_axioms)),
                })
                if target_type == "faction" and str(target_id) == f.faction_id:
                    query_vec = f.vec
            if query_vec is None and sim.ideology.polity_factions.get(sel_state.id):
                query_vec = sim.ideology.polity_factions[sel_state.id][0].vec

        # 2. Institutional statutes (OpenFisca) & Supreme Court precedents
        statutes: list[dict[str, Any]] = []
        if sel_state is not None and sel_state.id in sim.institutions.systems:
            inst_s = sim.institutions.systems[sel_state.id]
            for r in inst_s.active_rules()[:6]:
                statutes.append({
                    "code": r.statute_code,
                    "kind": r.kind,
                    "subject": r.subject,
                    "constitutional": r.constitutional,
                    "text": r.source_text,
                })

        # 3. RDFLib provenance & recent Space Law SAT rulings
        rdf_lineage = None
        if target_type == "event" and target_id:
            rdf_lineage = sim.kg.get_causal_lineage(str(target_id), max_depth=3)

        recent_news = sim.geopolitics.news[-5:] if getattr(sim.geopolitics, "news", None) else []
        space_rulings = sim.space_law.recent_rulings[-3:] if hasattr(sim, "space_law") else []

        # 4. Top-k prior_embeddings corpus passages
        if query_vec is None:
            query_vec = sim.prior.get_tradition_centroid("constitutional_law")
        corpus_passages = sim.prior.top_matching_concepts(query_vec, top_k=top_k_concepts)

        return {
            "year": round(float(sim.year), 1),
            "target_type": target_type,
            "target_id": str(target_id) if target_id is not None else "",
            "planetary": {
                "habitability_pct": round(sim.atmosphere.habitability * 100.0, 1),
                "temperature_k": round(sim.atmosphere.temperature, 1),
                "psi": round(sim.sdt.psi, 3),
                "real_wages": round(sim.sdt.W, 3),
            },
            "polity": sel_state.to_dict() if sel_state else {},
            "basic_structure_invariants": (
                {k: f"{op} {val}" for k, (op, val) in sim.ideology.basic_structure_invariants.get(sel_state.id, {}).items()}
                if sel_state else {}
            ),
            "factions": factions_data,
            "active_statutes": statutes,
            "space_law_rulings": space_rulings,
            "rdf_lineage": rdf_lineage,
            "recent_events": [
                {"year": n.get("year"), "type": n.get("type"), "msg": n.get("msg")}
                for n in recent_news
            ],
            "corpus_passages": [
                {"id": c["id"], "source_file": c["source_file"], "similarity": c["similarity"], "excerpt": c["excerpt"]}
                for c in corpus_passages
            ],
        }

    @staticmethod
    def compute_state_hash(narrative_kind: str, grounded_ctx: dict[str, Any]) -> str:
        payload = json.dumps({"kind": narrative_kind, "ctx": grounded_ctx}, sort_keys=True, default=str)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]

    def _deterministic_grounded_synthesis(
        self,
        narrative_kind: str,
        ctx: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Produces a structured, 100% deterministic grounded synthesis from simulation
        state + corpus excerpts when no DeepSeek API key is present or mode is Off.
        """
        pol = ctx.get("polity", {})
        pol_name = pol.get("name", "Planetary Assembly")
        yr = ctx.get("year", 0.0)
        facs = ctx.get("factions", [])
        lead = facs[0] if facs else {"name": "Vanguard", "tradition": "science_cosmos", "axes": {}, "immutable_axioms": []}
        opp = facs[1] if len(facs) > 1 else lead
        passages = ctx.get("corpus_passages", [])
        cite = passages[0] if passages else {"id": "corpus_0", "source_file": "prior_embeddings", "excerpt": ""}

        if narrative_kind == "parliamentary_debate":
            return {
                "narrative_kind": "parliamentary_debate",
                "motion_title": f"Year {yr}: Statutory Review in {pol_name}",
                "coalition_position": (
                    f"{lead['name']} ({lead.get('seats', 0)} seats) defends policy grounded in "
                    f"{', '.join(lead.get('immutable_axioms', [])[:2]) or 'constitutional order'} "
                    f"(PSI={ctx['planetary']['psi']}, Hab={ctx['planetary']['habitability_pct']}%)."
                ),
                "opposition_rebuttal": (
                    f"{opp['name']} challenges fiscal & ecological allocation, citing drift={opp.get('founder_drift', 0)} "
                    f"and passage [{cite['id']}] from {cite['source_file']}."
                ),
                "constitutional_constraints": list(ctx.get("basic_structure_invariants", {}).keys()) or ["Separation of Powers"],
                "vote_outlook": f"Coalition margins hinge on real wages W={ctx['planetary']['real_wages']}.",
            }
        if narrative_kind == "syncretic_manifesto":
            return {
                "narrative_kind": "syncretic_manifesto",
                "manifesto_title": f"The {pol_name} Syncretic Accord (Year {yr})",
                "bridged_traditions": [f.get("tradition", "") for f in facs[:3]],
                "shared_principles": [
                    f"Converging around corpus anchor {cite['id']} ({cite['source_file']})",
                    f"Maintaining planetary habitability ({ctx['planetary']['habitability_pct']}%)",
                ],
                "contested_red_lines": [ax for f in facs[:2] for ax in f.get("immutable_axioms", [])[:1]],
                "institutional_program": "Harmonizes OpenFisca statutory mandates with multi-world CELSS trusteeship.",
            }
        return {
            "narrative_kind": "doctrinal_treatise",
            "title": f"Treatise on {lead['name']} & Structural Drift (Year {yr})",
            "tradition_lineage": f"{lead.get('tradition', 'general')} in {pol_name}",
            "thesis": (
                f"With founder semantic drift at {lead.get('founder_drift', 0)} and planetary stress PSI={ctx['planetary']['psi']}, "
                f"axioms ({', '.join(lead.get('immutable_axioms', [])[:2])}) anchor normative legitimacy."
            ),
            "axiomatic_stakes": f"Axes snapshot: {json.dumps(lead.get('axes', {}))}",
            "corpus_resonances": [f"[{p['id']}] {p['source_file']} (cos={p['similarity']}): {p['excerpt'][:110]}" for p in passages[:2]],
            "dissent_risk": "Elevated" if ctx["planetary"]["psi"] > 0.55 else "Moderate",
        }

    def _call_deepseek_api(self, narrative_kind: str, ctx: dict[str, Any]) -> tuple[dict[str, Any], int, int]:
        schema_hint = {
            "doctrinal_treatise": "JSON keys: title, tradition_lineage, thesis, axiomatic_stakes, corpus_resonances (list), dissent_risk",
            "parliamentary_debate": "JSON keys: motion_title, coalition_position, opposition_rebuttal, constitutional_constraints (list), vote_outlook",
            "syncretic_manifesto": "JSON keys: manifesto_title, bridged_traditions (list), shared_principles (list), contested_red_lines (list), institutional_program",
        }[narrative_kind]

        sys_prompt = (
            "You are a constitutional, philosophical, and historical chronicler for a deterministic "
            "planetary & solar-system simulator. Ground EVERY claim strictly in the provided JSON state, "
            "RDFLib causal lineage, OpenFisca statutes, Z3/SAT rulings, and prior_embeddings corpus excerpts. "
            "Never invent numbers or laws absent from the input. Output valid JSON only. "
            f"{schema_hint}."
        )
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": json.dumps(ctx, default=str)},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.4,
            "max_tokens": 550,
        }
        req = urllib.request.Request(
            DEEPSEEK_API_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = json.loads(resp.read().decode("utf-8"))

        usage = raw.get("usage", {})
        p_tok = int(usage.get("prompt_tokens", 0))
        c_tok = int(usage.get("completion_tokens", 0))
        content_str = raw["choices"][0]["message"]["content"]
        parsed = json.loads(content_str)
        parsed["narrative_kind"] = narrative_kind
        return parsed, p_tok, c_tok

    def generate_narrative(
        self,
        sim: Any,
        narrative_kind: str = "doctrinal_treatise",
        target_type: str = "polity",
        target_id: str | int | None = None,
        force_on_demand: bool = False,
    ) -> dict[str, Any]:
        if narrative_kind not in NARRATIVE_KINDS:
            narrative_kind = "doctrinal_treatise"

        ctx = self.build_grounded_context(sim, target_type=target_type, target_id=target_id)
        state_hash = self.compute_state_hash(narrative_kind, ctx)

        # 1. Exact SHA-256 Cache Hit
        if state_hash in self.cache:
            self.cache_hits += 1
            cached_entry = dict(self.cache[state_hash])
            cached_entry["cached"] = True
            return cached_entry

        # 2. Respect Mode & Budget Guardrails
        can_call_api = (
            bool(self.api_key)
            and (self.mode != "Off" or force_on_demand)
            and self._within_budget()
        )
        if self.mode == "Off" and not force_on_demand:
            can_call_api = False

        source = "deterministic_grounded_preview"
        p_tok, c_tok = 0, 0
        self.last_error = None

        if can_call_api and self.api_key:
            try:
                content, p_tok, c_tok = self._call_deepseek_api(narrative_kind, ctx)
                source = "deepseek_api"
                self.calls_used += 1
                self.prompt_tokens_used += p_tok
                self.completion_tokens_used += c_tok
                self.estimated_cost_usd += (
                    (p_tok / 1_000_000.0) * COST_PER_1M_PROMPT_USD
                    + (c_tok / 1_000_000.0) * COST_PER_1M_COMPLETION_USD
                )
            except (urllib.error.URLError, TimeoutError, ValueError, KeyError, Exception) as exc:
                self.last_error = str(exc)
                content = self._deterministic_grounded_synthesis(narrative_kind, ctx)
                source = "deterministic_fallback_after_error"
        else:
            content = self._deterministic_grounded_synthesis(narrative_kind, ctx)
            if self.mode == "Off" and not force_on_demand:
                source = "off_deterministic_stub"
            elif not self.api_key:
                source = "no_api_key_grounded_preview"
            elif not self._within_budget():
                source = "budget_cap_grounded_preview"

        entry = {
            "state_hash": state_hash,
            "year": ctx["year"],
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "narrative_kind": narrative_kind,
            "target_type": target_type,
            "target_id": str(target_id) if target_id is not None else "",
            "source": source,
            "cached": False,
            "tokens": p_tok + c_tok,
            "content": content,
            "corpus_citations": ctx["corpus_passages"],
        }
        self.cache[state_hash] = entry
        self.narratives.append(entry)
        if len(self.narratives) > 40:
            self.narratives.pop(0)
        return entry

    def step(self, sim: Any, events: list[dict[str, Any]]) -> None:
        """
        Called at end of `PlanetSimulator.update(dt)`.
        Strictly does NOTHING when mode is `Off` or `On-Demand`.
        """
        if self.mode in ("Off", "On-Demand") or not self._within_budget():
            return

        if self.mode == "Milestones":
            for ev in events:
                etype = ev.get("type", "")
                if etype in MILESTONE_TRIGGER_TYPES:
                    kind = (
                        "parliamentary_debate"
                        if "constitutional" in etype
                        else ("syncretic_manifesto" if "schism" in etype else "doctrinal_treatise")
                    )
                    self.generate_narrative(
                        sim,
                        narrative_kind=kind,
                        target_type="polity",
                        target_id=ev.get("state_id", 0),
                    )
                    break
        elif self.mode == "Periodic Digest":
            if (sim.year - self._last_digest_year) >= self.digest_interval_years:
                self._last_digest_year = float(sim.year)
                self.generate_narrative(sim, narrative_kind="syncretic_manifesto", target_type="polity", target_id=0)

    def export_state(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "max_calls_per_run": self.max_calls_per_run,
            "max_tokens_per_run": self.max_tokens_per_run,
            "digest_interval_years": self.digest_interval_years,
            "calls_used": self.calls_used,
            "prompt_tokens_used": self.prompt_tokens_used,
            "completion_tokens_used": self.completion_tokens_used,
            "cache_hits": self.cache_hits,
            "estimated_cost_usd": round(self.estimated_cost_usd, 6),
            "narratives": list(self.narratives),
            "cache": dict(self.cache),
        }

    def import_state(self, data: dict[str, Any]) -> None:
        if not data:
            return
        self.mode = data.get("mode", "Off")
        if self.mode not in NARRATOR_MODES:
            self.mode = "Off"
        self.max_calls_per_run = int(data.get("max_calls_per_run", 20))
        self.max_tokens_per_run = int(data.get("max_tokens_per_run", 30000))
        self.digest_interval_years = float(data.get("digest_interval_years", 15.0))
        self.calls_used = int(data.get("calls_used", 0))
        self.prompt_tokens_used = int(data.get("prompt_tokens_used", 0))
        self.completion_tokens_used = int(data.get("completion_tokens_used", 0))
        self.cache_hits = int(data.get("cache_hits", 0))
        self.estimated_cost_usd = float(data.get("estimated_cost_usd", 0.0))
        self.narratives = list(data.get("narratives", []))
        self.cache = dict(data.get("cache", {}))

    def summary_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "available_modes": list(NARRATOR_MODES),
            "narrative_kinds": list(NARRATIVE_KINDS),
            "api_key_configured": bool(self.api_key),
            "calls_used": self.calls_used,
            "max_calls_per_run": self.max_calls_per_run,
            "tokens_used": self.prompt_tokens_used + self.completion_tokens_used,
            "max_tokens_per_run": self.max_tokens_per_run,
            "digest_interval_years": self.digest_interval_years,
            "cache_hits": self.cache_hits,
            "estimated_cost_usd": round(self.estimated_cost_usd, 6),
            "last_error": self.last_error,
            "narratives": list(self.narratives[-12:]),
        }
