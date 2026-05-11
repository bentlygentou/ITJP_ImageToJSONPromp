"""Module 12 (extended) — local vector memory for visual style embeddings.

Brute-force cosine over a JSON-persisted vector list. Zero deps beyond numpy
(already required by the pipeline). For up to ~10k entries this completes in
under 50ms on commodity hardware. When the catalog outgrows this, swap the
backend for Qdrant / Chroma / Weaviate as the master spec recommends — the
public surface (`upsert`, `query_similar`, `query_by_id`) was kept narrow on
purpose to make that swap mechanical.
"""
from __future__ import annotations
import json
import threading
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import numpy as np

VEC_PATH = Path(__file__).resolve().parents[2] / "data" / "embeddings.json"
_lock = threading.Lock()


def _load() -> List[Dict[str, Any]]:
    if not VEC_PATH.exists():
        return []
    try:
        return json.loads(VEC_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save(entries: List[Dict[str, Any]]) -> None:
    VEC_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = VEC_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    tmp.replace(VEC_PATH)


def upsert(image_id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
    """Insert or replace an entry. Empty vectors are ignored."""
    if not vector:
        return
    with _lock:
        entries = _load()
        entries = [e for e in entries if e.get("id") != image_id]
        entries.append({"id": image_id, "vector": vector, "metadata": metadata})
        _save(entries)


def count() -> int:
    with _lock:
        return len(_load())


def query_similar(
    vector: List[float],
    k: int = 5,
    exclude_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Top-k nearest neighbors by cosine similarity.

    Returns `[{id, similarity, metadata}, ...]` sorted desc.
    """
    if not vector:
        return []
    with _lock:
        entries = _load()
    if not entries:
        return []

    q = np.asarray(vector, dtype=np.float32)
    qn = float(np.linalg.norm(q)) + 1e-9
    scored: List[Tuple[float, Dict[str, Any]]] = []
    for e in entries:
        if exclude_id is not None and e.get("id") == exclude_id:
            continue
        v = np.asarray(e.get("vector", []), dtype=np.float32)
        if v.shape != q.shape:
            continue
        sim = float(np.dot(q, v) / (qn * (float(np.linalg.norm(v)) + 1e-9)))
        scored.append((sim, e))
    scored.sort(key=lambda x: -x[0])

    out: List[Dict[str, Any]] = []
    for sim, e in scored[:k]:
        out.append({
            "id": e["id"],
            "similarity": round(sim, 4),
            "metadata": e.get("metadata", {}),
        })
    return out


def query_by_id(image_id: str, k: int = 5) -> List[Dict[str, Any]]:
    with _lock:
        entries = _load()
    me = next((e for e in entries if e.get("id") == image_id), None)
    if me is None:
        return []
    return query_similar(me["vector"], k=k, exclude_id=image_id)
