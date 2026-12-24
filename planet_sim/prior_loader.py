"""
planet_sim/prior_loader.py
Prior Embedding Loader & Semantic Geometry Engine (100% Torch-Free, Zero-LLM).

Loads precomputed TF-IDF + TruncatedSVD embeddings and structural metadata from
`prior_embeddings/` (or any archived run under `prior_embeddings/runs/<run_tag>/`):
  - prior_embeddings.npz      : (N, D) float32 L2-normalized concept vectors
  - concepts.json             : N concept records (id, source_file, traditions, structural_scores, excerpt)
  - tradition_centroids.json  : 8 tradition centroid vectors in R^D
  - structural_axes.json      : 6 structural axes specification & tradition profiles in [-1, 1]^6
  - manifest.json             : active run metadata & corpus counts

Provides deterministic, microsecond-scale NumPy cosine similarity, vector drift,
interpolation, structural axis distance, environmental attractor synthesis,
and vectorized top-k analogical concept retrieval.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import numpy as np


CANONICAL_STRUCTURAL_AXES: tuple[str, ...] = (
    "commons_vs_enclosure",
    "autonomy_vs_centralism",
    "social_solidarity_vs_individualism",
    "orthodoxy_vs_syncretism",
    "precaution_vs_acceleration",
    "institutional_order_vs_critical_rupture",
)

# Maps fine-grained theoretical / religious aliases onto canonical corpus centroid keys
TRADITION_ALIASES: dict[str, str] = {
    "constitutional_law": "constitutional_law",
    "constitutional": "constitutional_law",
    "science_cosmos_paradigms": "science_cosmos_paradigms",
    "science_cosmos": "science_cosmos_paradigms",
    "science": "science_cosmos_paradigms",
    "epistemic": "science_cosmos_paradigms",
    "political_economy_inequality": "political_economy_inequality",
    "marxist": "political_economy_inequality",
    "socialist": "political_economy_inequality",
    "political_economy": "political_economy_inequality",
    "critical_surveillance_tech": "critical_surveillance_tech",
    "critical_theory": "critical_surveillance_tech",
    "critical": "critical_surveillance_tech",
    "surveillance": "critical_surveillance_tech",
    "general_intellectual": "general_intellectual",
    "humanist": "general_intellectual",
    "humanism": "general_intellectual",
    "islamic_thought": "islamic_thought",
    "islamic": "islamic_thought",
    "islamic_maqasid": "islamic_thought",
    "maqasid": "islamic_thought",
    "waqf": "islamic_thought",
    "liberal_republican_statecraft": "liberal_republican_statecraft",
    "liberal_republican": "liberal_republican_statecraft",
    "liberal": "liberal_republican_statecraft",
    "republican": "liberal_republican_statecraft",
    "postcolonial_decolonial": "postcolonial_decolonial",
    "postcolonial": "postcolonial_decolonial",
    "decolonial": "postcolonial_decolonial",
}

_SPACE_CACHE: dict[tuple[str, str], "PriorEmbeddingSpace"] = {}


def normalize_vec(vec: np.ndarray | list[float]) -> np.ndarray:
    """Returns an L2-normalized float32 vector (safe against zero-norm inputs)."""
    arr = np.asarray(vec, dtype=np.float32).ravel()
    norm = float(np.linalg.norm(arr))
    if norm > 1e-12:
        return (arr / norm).astype(np.float32)
    out = np.zeros_like(arr, dtype=np.float32)
    if out.size > 0:
        out[0] = 1.0
    return out


def cosine_similarity(vec_a: np.ndarray | list[float], vec_b: np.ndarray | list[float]) -> float:
    """Computes cosine similarity in [-1.0, 1.0] between two vectors."""
    a = normalize_vec(vec_a)
    b = normalize_vec(vec_b)
    return float(np.clip(np.dot(a, b), -1.0, 1.0))


def interpolate_vectors(
    vec_a: np.ndarray | list[float],
    vec_b: np.ndarray | list[float],
    alpha: float = 0.5,
) -> np.ndarray:
    """Normalized convex combination: norm((1 - alpha) * a + alpha * b)."""
    w = float(np.clip(alpha, 0.0, 1.0))
    a = normalize_vec(vec_a)
    b = normalize_vec(vec_b)
    return normalize_vec((1.0 - w) * a + w * b)


def drift_vector(
    current_vec: np.ndarray | list[float],
    target_vec: np.ndarray | list[float],
    step_rate: float = 0.03,
) -> np.ndarray:
    """Nudges current_vec toward target_vec by step_rate in [0, 1] and re-normalizes."""
    return interpolate_vectors(current_vec, target_vec, alpha=float(np.clip(step_rate, 0.0, 1.0)))


def structural_axis_distance(
    axes_a: dict[str, float],
    axes_b: dict[str, float],
    axis_names: tuple[str, ...] = CANONICAL_STRUCTURAL_AXES,
) -> float:
    """Computes Euclidean (L2) distance across the 6 structural axes."""
    diffs = [float(axes_a.get(k, 0.0)) - float(axes_b.get(k, 0.0)) for k in axis_names]
    return float(np.linalg.norm(diffs))


def default_prior_dir() -> Path:
    """Resolves `<workspace_root>/prior_embeddings` relative to `planet_sim/`."""
    planet_sim_dir = Path(__file__).resolve().parent
    workspace_root = planet_sim_dir.parent
    return workspace_root / "prior_embeddings"


def list_available_runs(prior_dir: str | Path | None = None) -> list[dict[str, Any]]:
    """Lists all archived prior_embeddings runs from runs_index.json and runs/ subdirectories."""
    base = Path(prior_dir) if prior_dir else default_prior_dir()
    runs_index_path = base / "runs_index.json"
    indexed: dict[str, dict[str, Any]] = {}

    if runs_index_path.is_file():
        try:
            with open(runs_index_path, "r", encoding="utf-8") as f:
                entries = json.load(f)
            if isinstance(entries, list):
                for entry in entries:
                    tag = entry.get("active_run_tag")
                    if tag:
                        indexed[tag] = entry
        except Exception:
            pass

    runs_dir = base / "runs"
    if runs_dir.is_dir():
        for child in sorted(runs_dir.iterdir()):
            if child.is_dir() and (child / "prior_embeddings.npz").is_file():
                if child.name not in indexed:
                    manifest_file = child / "manifest.json"
                    meta = {"active_run_tag": child.name, "archive_path": str(child)}
                    if manifest_file.is_file():
                        try:
                            with open(manifest_file, "r", encoding="utf-8") as f:
                                meta.update(json.load(f))
                        except Exception:
                            pass
                    indexed[child.name] = meta

    return list(indexed.values())


class PriorEmbeddingSpace:
    """
    In-memory representation of the precomputed ideological & conceptual vector space.
    """

    def __init__(self, prior_dir: str | Path | None = None, run_tag: str | None = None):
        self.root_dir: Path = Path(prior_dir) if prior_dir else default_prior_dir()
        self.requested_run_tag: str | None = run_tag
        self.bundle_dir: Path = self._resolve_bundle_dir(self.root_dir, run_tag)

        self.manifest: dict[str, Any] = {}
        self.axes_spec: dict[str, dict[str, Any]] = {}
        self.tradition_structural_profiles: dict[str, dict[str, float]] = {}
        self.tradition_centroids: dict[str, np.ndarray] = {}
        self.concepts: list[dict[str, Any]] = []
        self.embeddings: np.ndarray = np.zeros((1, 128), dtype=np.float32)
        self.explained_variance_ratio: np.ndarray = np.zeros((128,), dtype=np.float32)
        self.concept_axis_matrix: np.ndarray = np.zeros((1, 6), dtype=np.float32)
        self.tradition_to_indices: dict[str, np.ndarray] = {}
        self.is_synthetic_fallback: bool = False

        self._load_bundle()

    @staticmethod
    def _resolve_bundle_dir(root_dir: Path, run_tag: str | None) -> Path:
        if run_tag:
            candidate = root_dir / "runs" / run_tag
            if (candidate / "prior_embeddings.npz").is_file():
                return candidate
            raise FileNotFoundError(
                f"Archived prior_embeddings run '{run_tag}' not found under {root_dir / 'runs'}"
            )
        return root_dir

    def _load_bundle(self) -> None:
        npz_path = self.bundle_dir / "prior_embeddings.npz"
        concepts_path = self.bundle_dir / "concepts.json"
        centroids_path = self.bundle_dir / "tradition_centroids.json"
        axes_path = self.bundle_dir / "structural_axes.json"
        manifest_path = self.bundle_dir / "manifest.json"

        if not npz_path.is_file():
            self._init_synthetic_fallback()
            return

        # 1. Load manifest
        if manifest_path.is_file():
            with open(manifest_path, "r", encoding="utf-8") as f:
                self.manifest = json.load(f)

        # 2. Load embeddings matrix (N, D)
        with np.load(npz_path, allow_pickle=False) as npz:
            raw_emb = np.asarray(npz["embeddings"], dtype=np.float32)
            norms = np.linalg.norm(raw_emb, axis=1, keepdims=True)
            norms = np.where(norms > 1e-12, norms, 1.0)
            self.embeddings = (raw_emb / norms).astype(np.float32)
            if "explained_variance_ratio" in npz.files:
                self.explained_variance_ratio = np.asarray(
                    npz["explained_variance_ratio"], dtype=np.float32
                )
            else:
                self.explained_variance_ratio = np.zeros((self.embeddings.shape[1],), dtype=np.float32)

        # 3. Load structural axes
        if axes_path.is_file():
            with open(axes_path, "r", encoding="utf-8") as f:
                axes_data = json.load(f)
            self.axes_spec = axes_data.get("axes_spec", {})
            raw_profiles = axes_data.get("tradition_structural_profiles", {})
            self.tradition_structural_profiles = {
                t_key: {
                    ax: float(np.clip(prof.get(ax, 0.0), -1.0, 1.0))
                    for ax in CANONICAL_STRUCTURAL_AXES
                }
                for t_key, prof in raw_profiles.items()
            }

        # 4. Load tradition centroids
        if centroids_path.is_file():
            with open(centroids_path, "r", encoding="utf-8") as f:
                raw_centroids = json.load(f)
            self.tradition_centroids = {
                k: normalize_vec(v) for k, v in raw_centroids.items()
            }

        # 5. Load concepts & precompute fast indexers
        if concepts_path.is_file():
            with open(concepts_path, "r", encoding="utf-8") as f:
                self.concepts = json.load(f)

        n_concepts = len(self.concepts)
        n_emb = self.embeddings.shape[0]
        if n_concepts != n_emb and n_concepts > 0:
            limit = min(n_concepts, n_emb)
            self.concepts = self.concepts[:limit]
            self.embeddings = self.embeddings[:limit]
            n_concepts = limit

        axis_mat = np.zeros((max(1, n_concepts), len(CANONICAL_STRUCTURAL_AXES)), dtype=np.float32)
        buckets: dict[str, list[int]] = {}
        for idx, c in enumerate(self.concepts):
            scores = c.get("structural_scores") or {}
            for a_i, ax_name in enumerate(CANONICAL_STRUCTURAL_AXES):
                axis_mat[idx, a_i] = float(scores.get(ax_name, 0.0))
            for t_name in c.get("traditions") or []:
                buckets.setdefault(t_name, []).append(idx)

        self.concept_axis_matrix = axis_mat
        self.tradition_to_indices = {
            k: np.asarray(idxs, dtype=np.int32) for k, idxs in buckets.items()
        }

    def _init_synthetic_fallback(self) -> None:
        """Deterministic fallback only used if prior_embeddings/ files are absent."""
        self.is_synthetic_fallback = True
        rng = np.random.default_rng(20261213)
        dim = 128
        traditions = [
            "constitutional_law",
            "science_cosmos_paradigms",
            "political_economy_inequality",
            "critical_surveillance_tech",
            "general_intellectual",
            "islamic_thought",
            "liberal_republican_statecraft",
            "postcolonial_decolonial",
        ]
        self.embeddings = np.zeros((len(traditions) * 8, dim), dtype=np.float32)
        self.concepts = []
        for t_i, t_key in enumerate(traditions):
            c_vec = normalize_vec(rng.normal(0.0, 1.0, size=(dim,)))
            self.tradition_centroids[t_key] = c_vec
            self.tradition_structural_profiles[t_key] = {
                ax: float(np.round(rng.uniform(-0.35, 0.35), 4))
                for ax in CANONICAL_STRUCTURAL_AXES
            }
            for k in range(8):
                row = t_i * 8 + k
                v = normalize_vec(c_vec + 0.15 * rng.normal(0.0, 1.0, size=(dim,)))
                self.embeddings[row] = v
                self.concepts.append({
                    "id": f"synth_{t_i}_{k}",
                    "run_tag": "synthetic_fallback",
                    "source_file": f"synthetic/{t_key}.txt",
                    "chunk_index": k,
                    "traditions": [t_key],
                    "structural_scores": dict(self.tradition_structural_profiles[t_key]),
                    "word_count": 250,
                    "excerpt": f"Synthetic doctrinal anchor for {t_key} (#{k}).",
                })
            self.tradition_to_indices[t_key] = np.arange(t_i * 8, (t_i + 1) * 8, dtype=np.int32)

        self.concept_axis_matrix = np.zeros((len(self.concepts), 6), dtype=np.float32)
        self.manifest = {
            "active_run_tag": "synthetic_fallback",
            "dimensions": dim,
            "num_concepts": len(self.concepts),
            "structural_axes": list(CANONICAL_STRUCTURAL_AXES),
        }

    @property
    def dimensions(self) -> int:
        return int(self.embeddings.shape[1])

    @property
    def num_concepts(self) -> int:
        return int(len(self.concepts))

    @property
    def active_run_tag(self) -> str:
        return str(self.manifest.get("active_run_tag") or self.requested_run_tag or "root_bundle")

    def resolve_tradition_key(self, name_or_alias: str) -> str:
        key = name_or_alias.strip().lower()
        mapped = TRADITION_ALIASES.get(key, key)
        if mapped in self.tradition_centroids:
            return mapped
        # Fallback to first available centroid
        return next(iter(self.tradition_centroids))

    def get_tradition_centroid(self, name_or_alias: str) -> np.ndarray:
        canonical = self.resolve_tradition_key(name_or_alias)
        return self.tradition_centroids[canonical].copy()

    def get_tradition_axes(self, name_or_alias: str) -> dict[str, float]:
        canonical = self.resolve_tradition_key(name_or_alias)
        prof = self.tradition_structural_profiles.get(canonical, {})
        return {ax: float(prof.get(ax, 0.0)) for ax in CANONICAL_STRUCTURAL_AXES}

    def blend_traditions(
        self,
        weights: dict[str, float],
        axis_offsets: dict[str, float] | None = None,
    ) -> tuple[np.ndarray, dict[str, float]]:
        """
        Computes an L2-normalized semantic centroid blend and 6-axis structural
        profile from weighted tradition aliases/keys plus optional axis offsets.
        """
        dim = self.dimensions
        accum_vec = np.zeros((dim,), dtype=np.float32)
        accum_axes = {ax: 0.0 for ax in CANONICAL_STRUCTURAL_AXES}
        total_w = 0.0

        for key, raw_w in weights.items():
            w = max(0.0, float(raw_w))
            if w <= 0.0:
                continue
            c_vec = self.get_tradition_centroid(key)
            c_axes = self.get_tradition_axes(key)
            accum_vec += w * c_vec
            for ax in CANONICAL_STRUCTURAL_AXES:
                accum_axes[ax] += w * c_axes[ax]
            total_w += w

        if total_w <= 1e-12:
            first_key = next(iter(self.tradition_centroids))
            accum_vec = self.tradition_centroids[first_key].copy()
            accum_axes = self.get_tradition_axes(first_key)
        else:
            for ax in CANONICAL_STRUCTURAL_AXES:
                accum_axes[ax] /= total_w

        if axis_offsets:
            for ax, delta in axis_offsets.items():
                if ax in accum_axes:
                    accum_axes[ax] = float(np.clip(accum_axes[ax] + float(delta), -1.0, 1.0))

        for ax in CANONICAL_STRUCTURAL_AXES:
            accum_axes[ax] = round(float(np.clip(accum_axes[ax], -1.0, 1.0)), 4)

        return normalize_vec(accum_vec), accum_axes

    def similarity(self, vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        return cosine_similarity(vec_a, vec_b)

    def axis_distance(self, axes_a: dict[str, float], axes_b: dict[str, float]) -> float:
        return structural_axis_distance(axes_a, axes_b, CANONICAL_STRUCTURAL_AXES)

    def drift(self, current_vec: np.ndarray, target_vec: np.ndarray, step_rate: float = 0.03) -> np.ndarray:
        return drift_vector(current_vec, target_vec, step_rate=step_rate)

    def nearest_traditions(self, query_vec: np.ndarray, top_k: int = 3) -> list[dict[str, Any]]:
        """Ranks canonical tradition centroids by cosine similarity to query_vec."""
        q = normalize_vec(query_vec)
        scored = [
            {"tradition": t_key, "similarity": round(float(np.dot(c_vec, q)), 4)}
            for t_key, c_vec in self.tradition_centroids.items()
        ]
        scored.sort(key=lambda item: item["similarity"], reverse=True)
        return scored[: max(1, int(top_k))]

    def top_matching_concepts(
        self,
        query_vec: np.ndarray,
        top_k: int = 5,
        tradition_filter: str | None = None,
        max_excerpt_chars: int = 260,
    ) -> list[dict[str, Any]]:
        """
        Fast vectorized top-k analogical concept retrieval over the 21,000-chunk matrix.
        """
        if not self.concepts:
            return []
        q = normalize_vec(query_vec)
        k = max(1, int(top_k))

        if tradition_filter:
            canonical = self.resolve_tradition_key(tradition_filter)
            cand_idxs = self.tradition_to_indices.get(canonical)
            if cand_idxs is not None and cand_idxs.size > 0:
                sub_scores = self.embeddings[cand_idxs] @ q
                k_eff = min(k, sub_scores.size)
                if sub_scores.size > k_eff:
                    part = np.argpartition(sub_scores, -k_eff)[-k_eff:]
                    order = part[np.argsort(sub_scores[part])[::-1]]
                else:
                    order = np.argsort(sub_scores)[::-1]
                chosen = [(int(cand_idxs[i]), float(sub_scores[i])) for i in order]
            else:
                chosen = []
        else:
            scores = self.embeddings @ q
            k_eff = min(k, scores.size)
            if scores.size > k_eff:
                part = np.argpartition(scores, -k_eff)[-k_eff:]
                order = part[np.argsort(scores[part])[::-1]]
            else:
                order = np.argsort(scores)[::-1]
            chosen = [(int(i), float(scores[i])) for i in order]

        results: list[dict[str, Any]] = []
        for idx, sim in chosen:
            c = self.concepts[idx]
            excerpt = str(c.get("excerpt", "")).strip()
            if max_excerpt_chars and len(excerpt) > max_excerpt_chars:
                excerpt = excerpt[: max_excerpt_chars - 3].rstrip() + "..."
            results.append({
                "index": idx,
                "id": c.get("id", f"idx_{idx}"),
                "similarity": round(sim, 4),
                "source_file": c.get("source_file", ""),
                "chunk_index": c.get("chunk_index", 0),
                "traditions": c.get("traditions", []),
                "structural_scores": c.get("structural_scores", {}),
                "excerpt": excerpt,
            })
        return results

    def sample_concept_near_tradition(
        self,
        rng: np.random.Generator,
        tradition_key: str | None = None,
    ) -> tuple[int, np.ndarray, dict[str, Any]]:
        """Samples a real corpus concept vector & metadata record deterministically using `rng`."""
        if tradition_key:
            canonical = self.resolve_tradition_key(tradition_key)
            cand = self.tradition_to_indices.get(canonical)
            if cand is not None and cand.size > 0:
                idx = int(cand[int(rng.integers(0, cand.size))])
                return idx, self.embeddings[idx].copy(), self.concepts[idx]
        idx = int(rng.integers(0, len(self.concepts)))
        return idx, self.embeddings[idx].copy(), self.concepts[idx]

    @staticmethod
    def extract_clean_sentence(text: str, max_chars: int = 260) -> str:
        """
        Extracts a readable, complete sentence from a corpus chunk—skipping
        truncated mid-sentence openings, page headers, and trailing fragments.
        """
        import re as _re
        raw = _re.sub(r"\s+", " ", str(text or "")).strip()
        if not raw:
            return ""
        # Drop leading non-alphabetic/lowercase fragment up to first sentence break
        if raw[0].islower() or not raw[0].isalpha():
            m = _re.search(r"[.!?]\s+([A-Z][^.!?]{24,})", raw)
            if m:
                raw = raw[m.start(1):].strip()
        # Split into candidate sentences and pick the best substantive complete one
        parts = _re.split(r"(?<=[.!?])\s+", raw)
        good = [
            p.strip() for p in parts
            if len(p.strip()) >= 42
            and p.strip()[0].isupper()
            and p.strip()[-1] in ".!?"
            and not p.strip().lower().startswith(("chapter ", "figure ", "table ", "see ", "ibid", "copyright"))
        ]
        if good:
            chosen = good[0]
            if len(chosen) > max_chars:
                # Trim cleanly on a clause or word boundary
                cut = chosen[:max_chars - 1].rsplit(" ", 1)[0].rstrip(",;:")
                return cut + "."
            return chosen
        # Fallback: word-boundary slice ending cleanly
        if len(raw) > max_chars:
            raw = raw[:max_chars - 3].rsplit(" ", 1)[0].rstrip(",;:") + "..."
        return raw

    def query_nearest_excluding(
        self,
        query_vec: np.ndarray,
        exclude_sources: set[str] | None = None,
        top_k: int = 3,
        max_excerpt_chars: int = 260,
    ) -> list[dict[str, Any]]:
        """
        Vectorized nearest-neighbor lookup excluding specified source filenames
        so dialectical synthesis discovers a genuinely complementary third bridge book.
        """
        if not self.concepts:
            return []
        excl = {str(x) for x in (exclude_sources or set()) if x}
        q = normalize_vec(query_vec)
        scores = self.embeddings @ q
        # Inspect top candidate pool large enough to skip excluded parent books
        pool_k = min(len(self.concepts), max(top_k * 12, 80))
        if len(self.concepts) > pool_k:
            part = np.argpartition(scores, -pool_k)[-pool_k:]
            order = part[np.argsort(scores[part])[::-1]]
        else:
            order = np.argsort(scores)[::-1]

        out: list[dict[str, Any]] = []
        seen_src = set(excl)
        for idx in order:
            c = self.concepts[int(idx)]
            sf = str(c.get("source_file", ""))
            if sf in seen_src:
                continue
            seen_src.add(sf)
            out.append({
                "index": int(idx),
                "id": c.get("id", f"idx_{int(idx)}"),
                "similarity": round(float(scores[int(idx)]), 4),
                "source_file": sf,
                "traditions": c.get("traditions", []),
                "excerpt": self.extract_clean_sentence(str(c.get("excerpt", "")), max_chars=max_excerpt_chars),
                "vec": self.embeddings[int(idx)].copy(),
            })
            if len(out) >= max(1, int(top_k)):
                break
        return out

    def summary_dict(self) -> dict[str, Any]:
        return {
            "active_run_tag": self.active_run_tag,
            "bundle_dir": str(self.bundle_dir),
            "num_concepts": self.num_concepts,
            "dimensions": self.dimensions,
            "traditions": list(self.tradition_centroids.keys()),
            "structural_axes": list(CANONICAL_STRUCTURAL_AXES),
            "tradition_counts": self.manifest.get("tradition_counts", {}),
            "is_synthetic_fallback": self.is_synthetic_fallback,
            "available_runs": [r.get("active_run_tag") for r in list_available_runs(self.root_dir)],
        }


def get_prior_space(
    run_tag: str | None = None,
    prior_dir: str | Path | None = None,
    force_reload: bool = False,
) -> PriorEmbeddingSpace:
    """Returns a cached PriorEmbeddingSpace singleton for `(prior_dir, run_tag)`."""
    resolved_dir = str((Path(prior_dir) if prior_dir else default_prior_dir()).resolve())
    cache_key = (resolved_dir, run_tag or "__ACTIVE_ROOT__")
    if force_reload or cache_key not in _SPACE_CACHE:
        _SPACE_CACHE[cache_key] = PriorEmbeddingSpace(prior_dir=resolved_dir, run_tag=run_tag)
    return _SPACE_CACHE[cache_key]


def resolve_default_doctrinal_run_tag(prior_dir: str | Path | None = None) -> str | None:
    """
    Picks the richest multi-tradition doctrinal bundle (e.g. Law_Section or READING_COLLECTION)
    when the active root bundle is a specialized small run (< 1,000 concepts) so doctrinal
    diversity (`islamic_thought`, `constitutional_law`, `general_intellectual`) is preserved.
    """
    base = Path(prior_dir) if prior_dir else default_prior_dir()
    root_manifest = base / "manifest.json"
    root_concepts = 0
    if root_manifest.is_file():
        try:
            with open(root_manifest, "r", encoding="utf-8") as f:
                root_concepts = int(json.load(f).get("num_concepts", 0))
        except Exception:
            pass
    if root_concepts >= 1000:
        return None  # Active root is already a rich doctrinal bundle

    runs = list_available_runs(base)
    preferred = [
        r for r in runs
        if int(r.get("num_concepts", 0)) >= 1000
        and "space_econom" not in str(r.get("active_run_tag", "")).lower()
    ]
    if preferred:
        # Prefer largest doctrinal bundle with balanced tradition counts (e.g. Law_Section / READING_COLLECTION)
        preferred.sort(
            key=lambda r: (
                int(r.get("num_concepts", 0)),
                min((r.get("tradition_counts") or {"_": 0}).values()) if r.get("tradition_counts") else 0,
            ),
            reverse=True,
        )
        return str(preferred[0]["active_run_tag"])
    return None


def resolve_default_space_economy_run_tag(prior_dir: str | Path | None = None) -> str | None:
    """Finds the archived Isaac Arthur space-economy SVD run if present."""
    runs = list_available_runs(prior_dir)
    for r in runs:
        tag = str(r.get("active_run_tag", ""))
        if "space_econom" in tag.lower():
            return tag
    return None


class DualPriorSubstrate:
    """
    Two-channel semantic grounding wrapper keeping incompatible SVD vector spaces
    strictly isolated:
      - `doctrinal`: large multi-tradition doctrinal/legal/intellectual corpus
      - `space_economy`: specialized orbital/ISRU/megastructure economics corpus
    Never averages or mixes raw vectors across channels.
    """

    def __init__(
        self,
        doctrinal_run_tag: str | None = None,
        space_economy_run_tag: str | None = None,
        prior_dir: str | Path | None = None,
        single_run_mode: bool = False,
    ):
        self.prior_dir = str((Path(prior_dir) if prior_dir else default_prior_dir()).resolve())
        self.single_run_mode = bool(single_run_mode)

        eff_doc_tag = doctrinal_run_tag if doctrinal_run_tag is not None else resolve_default_doctrinal_run_tag(self.prior_dir)
        self.doctrinal_run_tag: str | None = eff_doc_tag
        self.doctrinal: PriorEmbeddingSpace = get_prior_space(run_tag=eff_doc_tag, prior_dir=self.prior_dir)

        if self.single_run_mode:
            self.space_economy_run_tag: str | None = eff_doc_tag
            self.space_economy: PriorEmbeddingSpace = self.doctrinal
        else:
            eff_space_tag = space_economy_run_tag if space_economy_run_tag is not None else resolve_default_space_economy_run_tag(self.prior_dir)
            self.space_economy_run_tag = eff_space_tag
            try:
                self.space_economy = get_prior_space(run_tag=eff_space_tag, prior_dir=self.prior_dir)
            except Exception:
                self.space_economy = self.doctrinal

    def get_channel(self, channel: str = "doctrinal") -> PriorEmbeddingSpace:
        return self.space_economy if str(channel).lower() in ("space_economy", "space") else self.doctrinal

    def query_channel(
        self,
        channel: str = "doctrinal",
        query_vec: np.ndarray | None = None,
        tradition: str = "constitutional_law",
        top_k: int = 5,
        tradition_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        """Queries a single isolated vector channel without cross-space vector mixing."""
        space = self.get_channel(channel)
        q = query_vec
        if q is None or len(np.asarray(q).ravel()) != space.dimensions:
            q = space.get_tradition_centroid(tradition)
        return space.top_matching_concepts(q, top_k=top_k, tradition_filter=tradition_filter)

    def summary_dict(self) -> dict[str, Any]:
        doc_s = self.doctrinal.summary_dict()
        spc_s = self.space_economy.summary_dict()
        is_dual = (not self.single_run_mode) and (doc_s["active_run_tag"] != spc_s["active_run_tag"])
        out = dict(doc_s)
        out["mode"] = "dual_channel" if is_dual else "single_run"
        out["doctrinal_run_tag"] = doc_s["active_run_tag"]
        out["space_economy_run_tag"] = spc_s["active_run_tag"]
        out["space_economy_num_concepts"] = spc_s["num_concepts"]
        out["space_economy_dimensions"] = spc_s["dimensions"]
        out["dual_bundle"] = {
            "mode": out["mode"],
            "doctrinal": {
                "active_run_tag": doc_s["active_run_tag"],
                "num_concepts": doc_s["num_concepts"],
                "dimensions": doc_s["dimensions"],
                "tradition_counts": doc_s.get("tradition_counts", {}),
            },
            "space_economy": {
                "active_run_tag": spc_s["active_run_tag"],
                "num_concepts": spc_s["num_concepts"],
                "dimensions": spc_s["dimensions"],
                "tradition_counts": spc_s.get("tradition_counts", {}),
            },
        }
        return out


def get_dual_prior_substrate(
    doctrinal_run_tag: str | None = None,
    space_economy_run_tag: str | None = None,
    prior_dir: str | Path | None = None,
    single_run_mode: bool = False,
) -> DualPriorSubstrate:
    """Creates a lightweight two-channel DualPriorSubstrate backed by cached PriorEmbeddingSpace singletons."""
    return DualPriorSubstrate(
        doctrinal_run_tag=doctrinal_run_tag,
        space_economy_run_tag=space_economy_run_tag,
        prior_dir=prior_dir,
        single_run_mode=single_run_mode,
    )
