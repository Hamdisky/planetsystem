---
name: prior-embeddings-substrate
description: Guides building, archiving, switching, and querying prior_embeddings/ SVD concept bundles, tradition centroids, and 6 structural axes via prior_loader.py. Use when working with semantic embeddings, corpus retrieval, or archived runs in prior_embeddings/. Do not use for simulation tick physics (use terraform-sim-invariants) or UI rendering (use offline-multi-scale-ui).
---

# Prior Embeddings Substrate

## Goal
Load, switch, and query deterministic SVD semantic embedding bundles (`prior_embeddings/`) in `planet_sim/prior_loader.py` without PyTorch or runtime LLM calls.

## Bundle Layout
- Active root bundle: `prior_embeddings/` (`prior_embeddings.npz`, `concepts.json`, `tradition_centroids.json`, `structural_axes.json`, `manifest.json`).
- Archived runs: `prior_embeddings/runs/<run_tag>/` (indexed in `prior_embeddings/runs_index.json`), such as `isaac_arthur_space_economies_20261214_222932` (`227` chunks × `128` dims).
- Structural axes: 6 axes normalized in `[-1, 1]` (`structural_axes.json`).

## Usage Protocol
1. **Loading & Caching:**
   - Use `get_prior_space(run_tag=...)` from `planet_sim/prior_loader.py` to obtain the cached `PriorEmbeddingSpace` singleton.
   - Use `list_available_runs()` to enumerate archived runs in `prior_embeddings/runs/`.
2. **Querying:**
   - `get_tradition_centroid(tradition_key)` for tradition vectors.
   - `top_matching_concepts(q_vec, top_k=5, tradition_filter=...)` for fast `numpy` cosine similarity retrieval of grounded corpus excerpts.
3. **Persistence Safety:**
   - Never serialize the full `PriorEmbeddingSpace` numpy arrays inside `.simworld` `engine_snapshot.pkl`; detach in `__getstate__` and re-attach via `get_prior_space(run_tag=...)` in `__setstate__`.
4. **Always Update `LOG.md` & Relevant Domain Docs Per Prompt:** Whenever `prior_embeddings/` bundles or `prior_loader.py` are substantively modified, update `LOG.md` AND the matching domain docs (`master_project_details/MASTER_PROJECT_DETAILS.md`, `ARCHITECTURE.md`, `README.md`) in the same prompt even if not explicitly requested.

## Verification
```powershell
python -c "import sys; sys.path.insert(0, 'planet_sim'); from prior_loader import get_prior_space, list_available_runs; p = get_prior_space(); print(p.summary_dict(), len(list_available_runs()))"
```
