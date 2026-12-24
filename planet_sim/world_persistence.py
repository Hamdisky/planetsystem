"""
planet_sim/world_persistence.py
Portable `.simworld` Zip Archive Persistence & Counterfactual Timeline Branching
(100% Torch-Free, Offline-Safe).

Bundles every simulation run into a single portable `.simworld` zip archive:
  - `manifest.json`       : Archive schema version, seed, year, checkpoint reason, prior_run_tag
  - `state.json`          : Human-readable JSON snapshot of solar system, bodies, factions,
                            organizations, geniuses, tech DAG, CELSS, spacers, & space law
  - `history.ttl`         : Full RDFLib PlanetaryKnowledgeGraph serialized in Turtle (.ttl)
  - `network.graphml`     : Unified NetworkX topology (ideology lineage, orgs, schools,
                            emergent sector dependencies, orbital transit, tech DAG, space law)
  - `spatial_urban.json`  : Spatial econometrics + city & urban morphology metadata
  - `narratives.json`     : Cached DeepSeek / grounded narrative artifacts & budget ledger
  - `prior_snapshot.json` : Active `prior_embeddings/` metadata & tradition centroid summary
  - `engine_snapshot.pkl` : Exact deterministic binary snapshot for lossless counterfactual reload

Supports automatic timestamped checkpointing on:
  - Constitutional Moments (`constitutional_moment`, `constitutional_rupture`)
  - Great Schisms (`schism`, `org_schism`)
  - Paradigm Shifts (`paradigm_shift`, `genius_breakthrough`)
  - Off-World Independence (`colonial_independence`)
"""

from __future__ import annotations

import io
import json
import os
import pickle
import re
import threading
import time
import zipfile
from typing import Any

try:
    from engine.repo_loader import init_refinement_repos
    from prior_loader import get_prior_space, get_dual_prior_substrate
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos
    from planet_sim.prior_loader import get_prior_space, get_dual_prior_substrate

init_refinement_repos()

import networkx as nx


ARCHIVE_VERSION = "3.0"
DEFAULT_SAVES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saves")
DEFAULT_CHECKPOINTS_DIR = os.path.join(DEFAULT_SAVES_DIR, "checkpoints")

# In-memory cache: full_path -> (mtime, size_bytes, manifest_dict)
_MANIFEST_CACHE: dict[str, tuple[float, int, dict[str, Any]]] = {}

from config import CHECKPOINT_EVENT_MAP

CHECKPOINT_EVENT_TYPES: dict[str, str] = dict(CHECKPOINT_EVENT_MAP)


def _ensure_dirs() -> None:
    os.makedirs(DEFAULT_SAVES_DIR, exist_ok=True)
    os.makedirs(DEFAULT_CHECKPOINTS_DIR, exist_ok=True)


def _safe_graphml_val(val: Any) -> Any:
    if isinstance(val, (str, int, float, bool)):
        return val
    return json.dumps(val, default=str)


def build_unified_networkx_graph(sim: Any) -> nx.DiGraph:
    """
    Merges all multi-scale NetworkX graphs into a single GraphML-safe DiGraph
    with `layer` tags for portable inspection and archival.
    """
    unified = nx.DiGraph()
    layers: list[tuple[str, nx.Graph | None]] = [
        ("ideology_lineage", getattr(sim.ideology, "lineage_graph", None)),
        ("organizations", getattr(sim.orgs_geniuses, "org_graph", None)),
        ("intellectual_schools", getattr(sim.orgs_geniuses, "intellectual_graph", None)),
        ("emergence_sectors", getattr(sim.emergence, "dependency_graph", None)),
        ("orbital_transit", getattr(sim.solar_system, "transit_graph", None)),
        ("tech_dag", getattr(sim.tech, "dag", None)),
        ("space_law_citations", getattr(sim.space_law, "citation_graph", None)),
        ("space_economy_supply", getattr(getattr(sim, "space_economy", None), "supply_graph", None)),
        ("settlement_arbitrage_trade", getattr(getattr(sim, "macro", None), "trade_graph", None)),
        ("spatial_trade", getattr(getattr(sim, "spatial_network", None), "trade_graph", None)),
        ("spatial_alliances", getattr(getattr(sim, "spatial_network", None), "alliance_graph", None)),
    ]
    # Add per-state judicial precedent citation DAGs
    inst_mgr = getattr(sim, "institutions", None)
    if inst_mgr is not None and getattr(inst_mgr, "systems", None):
        for sid, sys_s in inst_mgr.systems.items():
            court = getattr(sys_s, "court", None)
            cg = getattr(court, "citation_graph", None) if court is not None else None
            if cg is not None:
                layers.append((f"judicial_citations_{sid}", cg))

    for layer_name, g in layers:
        if g is None:
            continue
        for nid, attrs in g.nodes(data=True):
            u_id = f"{layer_name}::{nid}"
            clean_attrs = {"layer": layer_name, "orig_id": str(nid)}
            for k, v in attrs.items():
                clean_attrs[str(k)] = _safe_graphml_val(v)
            unified.add_node(u_id, **clean_attrs)
        for u, v, attrs in g.edges(data=True):
            clean_e = {"layer": layer_name}
            for k, val in attrs.items():
                clean_e[str(k)] = _safe_graphml_val(val)
            unified.add_edge(f"{layer_name}::{u}", f"{layer_name}::{v}", **clean_e)

    return unified


def _serialize_graphml(g: nx.DiGraph) -> str:
    buf = io.BytesIO()
    nx.write_graphml(g, buf)
    return buf.getvalue().decode("utf-8", errors="replace")


def _build_spatial_urban_payload(sim: Any) -> dict[str, Any]:
    cities_morph: dict[str, Any] = {}
    for city in getattr(sim.world, "cities", [])[:12]:
        try:
            morph = sim.get_city_morphology(city.id)
            if morph:
                cities_morph[str(city.id)] = morph.get("metrics", {})
        except Exception:
            pass
    return {
        "spatial_network": sim.spatial_network.to_dict(sim.world.states),
        "city_morphology_metrics": cities_morph,
    }


def _build_prior_snapshot(sim: Any) -> dict[str, Any]:
    if hasattr(sim, "dual_prior") and sim.dual_prior is not None:
        summary = sim.dual_prior.summary_dict()
        summary["manifest"] = getattr(sim.prior, "manifest", {})
        summary["tradition_names"] = list(getattr(sim.prior, "tradition_centroids", {}).keys())
        return summary
    p = sim.prior
    summary = p.summary_dict()
    summary["manifest"] = getattr(p, "manifest", {})
    summary["tradition_names"] = list(getattr(p, "tradition_centroids", {}).keys())
    return summary


def _detach_and_pickle_sim(sim: Any) -> bytes:
    """
    Pickles `PlanetSimulator` cleanly by temporarily detaching cached
    `PriorEmbeddingSpace` channels (doctrinal + space_economy), re-attached on load.
    """
    prior_ref = sim.prior
    space_prior_ref = getattr(sim, "space_prior", None)
    dual_ref = getattr(sim, "dual_prior", None)
    holders = [
        (sim, "prior", prior_ref),
        (sim, "space_prior", space_prior_ref),
        (sim, "dual_prior", dual_ref),
        (sim.ideology, "prior", prior_ref),
        (sim.orgs_geniuses, "prior", prior_ref),
        (sim.emergence, "prior", prior_ref),
    ]
    saved_running = sim.running
    sim.running = False
    try:
        for obj, attr, _ref in holders:
            if hasattr(obj, attr):
                setattr(obj, attr, None)
        return pickle.dumps(sim, protocol=pickle.HIGHEST_PROTOCOL)
    finally:
        sim.running = saved_running
        for obj, attr, ref in holders:
            if hasattr(obj, attr):
                setattr(obj, attr, ref)


def capture_simworld_payload(
    sim: Any,
    label: str = "Manual Save",
    checkpoint_reason: str | None = None,
    verbose_log: bool = False,
) -> dict[str, Any]:
    """
    Captures all simulation state into an in-memory payload dict.
    Designed to run under `sim_lock`, followed by lock-free zip compression.
    """
    t0 = time.perf_counter()
    if verbose_log:
        print(f"[.simworld SAVE] Starting snapshot capture (year={sim.year:.1f}, label={label!r})", flush=True)

    t_tick = time.perf_counter()
    tick_state = sim.get_tick_state()
    dt_tick = (time.perf_counter() - t_tick) * 1000.0

    manifest = {
        "archive_version": ARCHIVE_VERSION,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "label": label,
        "checkpoint_reason": checkpoint_reason,
        "seed": int(sim.seed),
        "year": round(float(sim.year), 2),
        "prior_run_tag": sim.prior_run_tag,
        "space_prior_run_tag": getattr(sim, "space_prior_run_tag", None),
        "single_prior_mode": bool(getattr(sim, "single_prior_mode", False)),
        "active_run_tag": sim.prior.active_run_tag,
        "colonized_count": len(sim.solar_system.colonies),
        "unlocked_techs": len(sim.tech.unlocked),
        "rdf_triples": len(sim.kg.graph),
    }

    t_ttl = time.perf_counter()
    history_ttl = sim.kg.graph.serialize(format="turtle")
    dt_ttl = (time.perf_counter() - t_ttl) * 1000.0

    t_gml = time.perf_counter()
    unified_g = build_unified_networkx_graph(sim)
    graphml_str = _serialize_graphml(unified_g)
    dt_gml = (time.perf_counter() - t_gml) * 1000.0

    t_sp = time.perf_counter()
    spatial_urban = _build_spatial_urban_payload(sim)
    prior_snap = _build_prior_snapshot(sim)
    narrator_state = sim.narrator.export_state() if hasattr(sim, "narrator") and sim.narrator else {}
    dt_sp = (time.perf_counter() - t_sp) * 1000.0

    t_pkl = time.perf_counter()
    engine_pkl = _detach_and_pickle_sim(sim)
    dt_pkl = (time.perf_counter() - t_pkl) * 1000.0

    if verbose_log:
        print(
            f"[.simworld SAVE] Snapshot captured in {(time.perf_counter() - t0)*1000:.1f}ms | "
            f"tick={dt_tick:.1f}ms, ttl={dt_ttl:.1f}ms ({len(sim.kg.graph)} triples), "
            f"graphml={dt_gml:.1f}ms ({unified_g.number_of_nodes()} nodes), "
            f"spatial={dt_sp:.1f}ms, pkl={dt_pkl:.1f}ms ({len(engine_pkl)/1024:.1f} KB)",
            flush=True,
        )

    return {
        "manifest": manifest,
        "tick_state": tick_state,
        "history_ttl": history_ttl,
        "graphml_str": graphml_str,
        "spatial_urban": spatial_urban,
        "narrator_state": narrator_state,
        "prior_snap": prior_snap,
        "engine_pkl": engine_pkl,
    }


def compress_simworld_payload(
    payload: dict[str, Any],
    verbose_log: bool = False,
) -> tuple[bytes, dict[str, Any]]:
    """Compresses a captured payload into `.simworld` zip bytes (safe to run outside `sim_lock`)."""
    t0 = time.perf_counter()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        zf.writestr("manifest.json", json.dumps(payload["manifest"], indent=2))
        zf.writestr("state.json", json.dumps(payload["tick_state"], indent=2, default=str))
        zf.writestr("history.ttl", payload["history_ttl"])
        zf.writestr("network.graphml", payload["graphml_str"])
        zf.writestr("spatial_urban.json", json.dumps(payload["spatial_urban"], indent=2, default=str))
        zf.writestr("narratives.json", json.dumps(payload["narrator_state"], indent=2, default=str))
        zf.writestr("prior_snapshot.json", json.dumps(payload["prior_snap"], indent=2, default=str))
        zf.writestr("engine_snapshot.pkl", payload["engine_pkl"])

    raw = buf.getvalue()
    if verbose_log:
        print(
            f"[.simworld SAVE] Zip compressed in {(time.perf_counter() - t0)*1000:.1f}ms "
            f"-> {len(raw)/1024:.1f} KB",
            flush=True,
        )
    return raw, payload["manifest"]


def write_simworld_bytes(
    raw_bytes: bytes,
    manifest: dict[str, Any],
    filename: str | None = None,
    label: str = "Manual Save",
    checkpoint_reason: str | None = None,
    is_checkpoint: bool = False,
    verbose_log: bool = False,
) -> dict[str, Any]:
    """Writes compressed `.simworld` bytes to disk (safe to run outside `sim_lock`)."""
    _ensure_dirs()
    target_dir = DEFAULT_CHECKPOINTS_DIR if is_checkpoint else DEFAULT_SAVES_DIR

    if not filename:
        yr_tag = f"y{int(round(manifest.get('year', 0))):04d}"
        ts_tag = time.strftime("%Y%m%d_%H%M%S")
        slug = re.sub(r"[^A-Za-z0-9_-]+", "_", (checkpoint_reason or label).lower()).strip("_")[:28]
        filename = f"{yr_tag}_{slug or 'world'}_{ts_tag}.simworld"
    elif not filename.endswith(".simworld"):
        filename = f"{filename}.simworld"

    safe_name = os.path.basename(filename)
    full_path = os.path.join(target_dir, safe_name)

    t0 = time.perf_counter()
    with open(full_path, "wb") as fh:
        fh.write(raw_bytes)
    if verbose_log:
        print(
            f"[.simworld SAVE] Wrote {safe_name} ({len(raw_bytes)/1024:.1f} KB) in "
            f"{(time.perf_counter() - t0)*1000:.1f}ms",
            flush=True,
        )

    return {
        "filename": safe_name,
        "path": full_path,
        "is_checkpoint": is_checkpoint,
        "size_kb": round(len(raw_bytes) / 1024.0, 1),
        "manifest": manifest,
    }


def save_simworld_bytes(
    sim: Any,
    label: str = "Manual Save",
    checkpoint_reason: str | None = None,
    verbose_log: bool = False,
) -> tuple[bytes, dict[str, Any]]:
    """Serializes `sim` into an in-memory `.simworld` zip archive and returns `(bytes, manifest)`."""
    payload = capture_simworld_payload(sim, label=label, checkpoint_reason=checkpoint_reason, verbose_log=verbose_log)
    return compress_simworld_payload(payload, verbose_log=verbose_log)


def save_simworld(
    sim: Any,
    filename: str | None = None,
    label: str = "Manual Save",
    checkpoint_reason: str | None = None,
    is_checkpoint: bool = False,
    verbose_log: bool = False,
) -> dict[str, Any]:
    """Saves a `.simworld` archive to disk under `planet_sim/saves/` (or `checkpoints/`)."""
    raw_bytes, manifest = save_simworld_bytes(
        sim, label=label, checkpoint_reason=checkpoint_reason, verbose_log=verbose_log
    )
    return write_simworld_bytes(
        raw_bytes,
        manifest,
        filename=filename,
        label=label,
        checkpoint_reason=checkpoint_reason,
        is_checkpoint=is_checkpoint,
        verbose_log=verbose_log,
    )


def load_simworld_from_bytes(raw_bytes: bytes) -> tuple[Any, dict[str, Any]]:
    """Loads a `PlanetSimulator` instance and manifest from `.simworld` zip bytes."""
    buf = io.BytesIO(raw_bytes)
    with zipfile.ZipFile(buf, "r") as zf:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        engine_pkl = zf.read("engine_snapshot.pkl")
        narrator_raw = zf.read("narratives.json").decode("utf-8") if "narratives.json" in zf.namelist() else "{}"

    restored_sim = pickle.loads(engine_pkl)

    # Re-attach cached DualPriorSubstrate (doctrinal + space_economy channels)
    run_tag = manifest.get("prior_run_tag")
    space_tag = manifest.get("space_prior_run_tag")
    single_mode = bool(manifest.get("single_prior_mode", False))
    dual = get_dual_prior_substrate(
        doctrinal_run_tag=run_tag,
        space_economy_run_tag=space_tag,
        single_run_mode=single_mode,
    )
    restored_sim.dual_prior = dual
    restored_sim.prior = dual.doctrinal
    restored_sim.space_prior = dual.space_economy
    restored_sim.prior_run_tag = dual.doctrinal_run_tag
    restored_sim.space_prior_run_tag = dual.space_economy_run_tag
    restored_sim.single_prior_mode = single_mode
    restored_sim.ideology.prior = dual.doctrinal
    restored_sim.orgs_geniuses.prior = dual.doctrinal
    restored_sim.emergence.prior = dual.doctrinal
    if hasattr(restored_sim, "space_economy") and restored_sim.space_economy is not None:
        restored_sim.space_economy.corpus_prior = dual.space_economy
    if hasattr(restored_sim, "tech") and hasattr(restored_sim.tech, "_ensure_batch15_defaults"):
        restored_sim.tech._ensure_batch15_defaults()
    if hasattr(restored_sim, "macro") and restored_sim.macro is not None:
        # Force live_equations rebuild with latest LaTeX & Batch 15/16 bindings on next /api/state
        restored_sim.macro.live_equations = []
    restored_sim.running = False  # Pause on branch load so user can inspect before advancing

    if hasattr(restored_sim, "narrator") and restored_sim.narrator and narrator_raw:
        try:
            restored_sim.narrator.import_state(json.loads(narrator_raw))
        except Exception:
            pass

    return restored_sim, manifest


def load_simworld(filename: str, is_checkpoint: bool = False) -> tuple[Any, dict[str, Any]]:
    """Loads a `.simworld` archive from `saves/` or `saves/checkpoints/`."""
    _ensure_dirs()
    safe_name = os.path.basename(filename)
    candidates = [
        os.path.join(DEFAULT_CHECKPOINTS_DIR if is_checkpoint else DEFAULT_SAVES_DIR, safe_name),
        os.path.join(DEFAULT_SAVES_DIR, safe_name),
        os.path.join(DEFAULT_CHECKPOINTS_DIR, safe_name),
    ]
    target = next((p for p in candidates if os.path.isfile(p)), None)
    if not target:
        raise FileNotFoundError(f"Archive '{safe_name}' not found.")
    with open(target, "rb") as fh:
        return load_simworld_from_bytes(fh.read())


def list_simworlds(limit: int = 30) -> dict[str, list[dict[str, Any]]]:
    """
    Lists recent saved `.simworld` worlds and automatic counterfactual checkpoints.
    Uses an in-memory `(mtime, size)` manifest cache and caps scanned files to `limit`
    so polling `/api/world/list` stays < 2ms even with large checkpoint histories.
    """
    _ensure_dirs()

    def _scan(folder: str, is_cp: bool) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        entries: list[tuple[float, str, str]] = []
        for fname in os.listdir(folder):
            if not fname.endswith(".simworld"):
                continue
            fpath = os.path.join(folder, fname)
            try:
                st = os.stat(fpath)
                entries.append((st.st_mtime, fname, fpath))
            except OSError:
                continue

        entries.sort(key=lambda x: x[0], reverse=True)
        for mtime, fname, fpath in entries[:limit]:
            try:
                sz = os.path.getsize(fpath)
                cached = _MANIFEST_CACHE.get(fpath)
                if cached and cached[0] == mtime and cached[1] == sz:
                    manifest = cached[2]
                else:
                    with zipfile.ZipFile(fpath, "r") as zf:
                        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                    _MANIFEST_CACHE[fpath] = (mtime, sz, manifest)
                out.append({
                    "filename": fname,
                    "is_checkpoint": is_cp,
                    "size_kb": round(sz / 1024.0, 1),
                    "manifest": manifest,
                })
            except Exception:
                continue
        return out

    return {
        "saves": _scan(DEFAULT_SAVES_DIR, False),
        "checkpoints": _scan(DEFAULT_CHECKPOINTS_DIR, True),
    }


def _prune_old_checkpoints(max_checkpoints: int = 25) -> None:
    try:
        files = [
            os.path.join(DEFAULT_CHECKPOINTS_DIR, f)
            for f in os.listdir(DEFAULT_CHECKPOINTS_DIR)
            if f.endswith(".simworld")
        ]
        if len(files) <= max_checkpoints:
            return
        files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        for old_p in files[max_checkpoints:]:
            _MANIFEST_CACHE.pop(old_p, None)
            os.remove(old_p)
    except Exception:
        pass


def auto_checkpoint_if_milestone(
    sim: Any,
    events: list[dict[str, Any]],
    min_year_gap: float = 100.0,
    max_checkpoints: int = 25,
) -> list[dict[str, Any]]:
    """
    Captures a counterfactual `.simworld` checkpoint when a major milestone occurs
    (throttled to at most once every `min_year_gap` years) and offloads zip
    compression + disk I/O to a background thread so `sim.update()` never stalls.
    """
    if not events:
        return []
    last_cp_yr = getattr(sim, "_last_checkpoint_year", -100.0)
    if (sim.year - last_cp_yr) < min_year_gap:
        return []

    for ev in events:
        etype = ev.get("type", "")
        reason = CHECKPOINT_EVENT_TYPES.get(etype)
        if reason:
            sim._last_checkpoint_year = float(sim.year)
            lbl = f"{reason} (Yr {sim.year:.0f})"
            payload = capture_simworld_payload(sim, label=lbl, checkpoint_reason=reason, verbose_log=False)

            def _bg_write(pl=payload, rsn=reason, lb=lbl):
                raw_bytes, manifest = compress_simworld_payload(pl, verbose_log=False)
                write_simworld_bytes(
                    raw_bytes,
                    manifest,
                    label=lb,
                    checkpoint_reason=rsn,
                    is_checkpoint=True,
                    verbose_log=False,
                )
                _prune_old_checkpoints(max_checkpoints=max_checkpoints)

            threading.Thread(target=_bg_write, daemon=True).start()
            return [{"label": lbl, "checkpoint_reason": reason, "async": True}]
    return []
