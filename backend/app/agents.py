"""All 16 OMNIVISION agents (MASTER PROMPT v1.0 Module 2 roster).

Each agent is a pure function that takes a shared `context` dict and
returns a structured dict. The orchestrator (orchestrator.py) chains them.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import io
import uuid
import math
import os

import numpy as np
from PIL import Image

from . import analyzer as ana
from . import vector_store
from .schemas import (
    OmnivisionJSON, Metadata, Resolution, LayoutMeta, TypographyEntry,
    Colors, Effects, Subject, Composition, Block, DepthMap, Embeddings,
    Metrics, QualityScore, DebugReport, ChecklistItem,
)


# -------------------- Module 1 --------------------
def requirement_analyst(ctx: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "goal": "Reverse-engineer an approved visual into machine-readable Module 5 JSON.",
        "input": [ctx.get("filename", "uploaded_image")],
        "output": ["omnivision_json", "quality_score", "checklist"],
        "constraints": [
            "Reject low-quality / abstract / heavily-flattened images",
            "Preserve layout fidelity, hierarchy, typography",
            "Validate JSON against schema",
        ],
        "validation_rules": [
            "JSON must conform to Module 5 schema",
            "Block types must be in the 15 allowed values",
            "Quality scores >= 0.7 across all dims",
        ],
        "success_criteria": ["validated final JSON", "no retry required"],
    }


# -------------------- Module 2 --------------------
def planning(ctx: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "plan": [
            "1. Build checklist",
            "2. Analyze image (OCR/segmentation/layout/depth — heuristic CV)",
            "3. Parse layout blocks",
            "4. Extract typography hints",
            "5. Extract color system",
            "6. Segment depth layers",
            "7. Build Module 5 JSON",
            "8. Compute statistics",
            "9. Validate output",
            "10. Debug if needed",
        ]
    }


# -------------------- Module 3 --------------------
def checklist_builder(ctx: Dict[str, Any]) -> List[ChecklistItem]:
    items = [
        ChecklistItem(section="REQUIREMENT", label="Goal identified", done=True),
        ChecklistItem(section="REQUIREMENT", label="Input validated", done=ctx.get("input_ok", False)),
        ChecklistItem(section="REQUIREMENT", label="Constraints identified", done=True),
        ChecklistItem(section="REQUIREMENT", label="Output format defined", done=True),
        ChecklistItem(section="EXECUTION", label="Subtasks generated", done=True),
        ChecklistItem(section="EXECUTION", label="Agents assigned", done=True),
        ChecklistItem(section="EXECUTION", label="Pipeline initialized", done=ctx.get("input_ok", False)),
        ChecklistItem(section="EXECUTION", label="Intermediate outputs stored", done=False),
        ChecklistItem(section="VALIDATION", label="Output structure validated", done=False),
        ChecklistItem(section="VALIDATION", label="Similarity checked", done=False),
        ChecklistItem(section="VALIDATION", label="OCR checked", done=False),
        ChecklistItem(section="VALIDATION", label="Layout consistency checked", done=False),
        ChecklistItem(section="DEBUG", label="Errors detected", done=False),
        ChecklistItem(section="DEBUG", label="Root cause identified", done=False),
        ChecklistItem(section="DEBUG", label="Retry executed", done=False),
        ChecklistItem(section="DEBUG", label="Validation passed", done=False),
    ]
    return items


# -------------------- Module 4 — Image Analysis --------------------
def image_analyzer(ctx: Dict[str, Any]) -> ana.ImageReport:
    report = ana.analyze(ctx["image_bytes"])
    return report


def layout_parser(ctx: Dict[str, Any]) -> Dict[str, Any]:
    r: ana.ImageReport = ctx["report"]
    return {
        "grid": "rule_of_thirds" if r.symmetry_score > 0.7 else "freeform",
        "spacing_consistency": r.spacing_consistency,
        "symmetry_score": r.symmetry_score,
        "negative_space_ratio": r.negative_space_ratio,
        "block_count": len(r.blocks),
    }


def typography_agent(ctx: Dict[str, Any]) -> Dict[str, TypographyEntry]:
    r: ana.ImageReport = ctx["report"]
    typo: Dict[str, TypographyEntry] = {}
    for b in r.blocks:
        t = b["type"]
        if t in ("headline", "subtitle", "cta"):
            typo[t] = TypographyEntry(
                font_family="sans-serif" if t != "cta" else "bold sans-serif",
                font_weight=800 if t == "headline" else 600 if t == "subtitle" else 700,
                alignment="center",
                outline=t == "headline" and r.contrast_ratio > 4.0,
                shadow=t == "headline",
                tracking=0.0,
                line_height=1.1 if t == "headline" else 1.25,
            )
    return typo


def color_analysis(ctx: Dict[str, Any]) -> Colors:
    r: ana.ImageReport = ctx["report"]
    return Colors(
        primary=r.primary, secondary=r.secondary, accent=r.accent,
        palette=r.palette, dominant=r.dominant,
        contrast_ratio=r.contrast_ratio,
        saturation=r.saturation, brightness=r.brightness,
    )


def segmentation_agent(ctx: Dict[str, Any]) -> Dict[str, Any]:
    r: ana.ImageReport = ctx["report"]
    return {"depth_layers": r.depth_layers, "method": "heuristic_edge_band"}


# -------------------- Module 5 — JSON Builder --------------------
def json_builder(ctx: Dict[str, Any]) -> OmnivisionJSON:
    r: ana.ImageReport = ctx["report"]
    seg = ctx["segmentation"]
    typo = ctx["typography"]
    layout = ctx["layout"]
    colors = ctx["colors"]

    blocks = [Block(**b) for b in r.blocks]

    return OmnivisionJSON(
        metadata=Metadata(
            id=ctx["job_id"],
            category=ctx.get("category", "unknown"),
            designer=None,
            approved_by=None,
            created_date=datetime.now(timezone.utc).isoformat(),
            aspect_ratio=r.aspect_ratio,
            resolution=Resolution(width=r.width, height=r.height),
        ),
        layout=LayoutMeta(**layout),
        typography=typo,
        colors=colors,
        effects=Effects(
            glow=r.brightness > 0.55 and r.saturation > 0.4,
            bloom=r.brightness > 0.6,
            particles=r.edge_density > 0.18,
            reflections=False,
            shadow_softness=round(min(1.0, r.noise_level * 4), 3),
            blur_amount=round(max(0.0, 0.4 - r.sharpness * 30), 3),
            glassmorphism=r.brightness > 0.55 and r.symmetry_score > 0.6,
        ),
        subject=Subject(
            pose=None, face_angle=None,
            lighting=("soft" if r.brightness > 0.5 else "moody"),
            camera_angle=None, emotion=None, body_position=None,
        ),
        composition=Composition(
            focus=r.focus, balance=r.balance,
            depth_layers=seg["depth_layers"],
            visual_hierarchy=[b["type"] for b in r.blocks[:5]],
        ),
        blocks=blocks,
        depth_map=DepthMap(available=True, layers=seg["depth_layers"], method=seg["method"]),
        embeddings=Embeddings(
            style_vector=r.style_vector,
            dim=len(r.style_vector),
            method="hsv_histogram_16d",
        ),
        metrics=Metrics(
            sharpness=r.sharpness,
            noise_level=r.noise_level,
            ocr_confidence=0.0,  # no OCR backend wired
            text_density=r.text_density,
            edge_density=r.edge_density,
        ),
    )


# -------------------- Module 6 — Statistics --------------------
def statistics_agent(ctx: Dict[str, Any]) -> Dict[str, Any]:
    om: OmnivisionJSON = ctx["omnivision"]
    block_types: Dict[str, int] = {}
    for b in om.blocks:
        block_types[b.type] = block_types.get(b.type, 0) + 1
    return {
        "block_type_histogram": block_types,
        "palette_size": len(om.colors.palette),
        "depth_layers": om.composition.depth_layers,
        "hierarchy_depth": len(om.composition.visual_hierarchy),
    }


# -------------------- Module 7 — Similarity --------------------
def _iou(a: Dict[str, float], b: Dict[str, float]) -> float:
    ax1, ay1, ax2, ay2 = a["x"], a["y"], a["x"] + a["width"], a["y"] + a["height"]
    bx1, by1, bx2, by2 = b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    area_a = max(0.0, (ax2 - ax1)) * max(0.0, (ay2 - ay1))
    area_b = max(0.0, (bx2 - bx1)) * max(0.0, (by2 - by1))
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _ssim_compare(img_bytes: bytes, neighbor_path: Optional[str]) -> Optional[float]:
    if not neighbor_path or not os.path.exists(neighbor_path):
        return None
    try:
        from skimage.metrics import structural_similarity as ssim
        cur = Image.open(io.BytesIO(img_bytes)).convert("L").resize((256, 256), Image.BILINEAR)
        nei = Image.open(neighbor_path).convert("L").resize((256, 256), Image.BILINEAR)
        val = float(ssim(np.array(cur), np.array(nei), data_range=255))
        return round(max(0.0, min(1.0, val)), 3)
    except Exception:
        return None


def similarity_agent(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Compare current asset against nearest neighbor in vector memory.

    When the memory is empty, returns a `no_neighbor` envelope so the validator
    knows similarity is not informative yet. Real metrics computed:
      - palette_similarity (cosine of HSV-histogram style vector)
      - layout_overlap (avg best-match IoU over normalized blocks)
      - SSIM (grayscale 256×256 of original vs neighbor source image)
    LPIPS / CLIP / OCR_match / pose_similarity require heavier models (torch,
    CLIP, OCR backend) and are surfaced as null instead of fake 1.0s.
    """
    om: OmnivisionJSON = ctx["omnivision"]
    style_vec = om.embeddings.style_vector
    neighbors = vector_store.query_similar(style_vec, k=3, exclude_id=ctx["job_id"])

    if not neighbors:
        return {
            "neighbor_id": None,
            "neighbor_filename": None,
            "neighbor_category": None,
            "top_neighbors": [],
            "SSIM": None,
            "LPIPS": None,
            "CLIP": None,
            "OCR_match": None,
            "layout_overlap": None,
            "pose_similarity": None,
            "palette_similarity": None,
            "note": "memory empty — first asset of its kind",
        }

    top = neighbors[0]
    meta = top["metadata"]
    palette_sim = max(0.0, min(1.0, top["similarity"]))

    # Compute layout overlap on normalized coordinates.
    cur_w = float(om.metadata.resolution.width or 1.0)
    cur_h = float(om.metadata.resolution.height or 1.0)
    cur_norm = [{
        "x": b.x / cur_w, "y": b.y / cur_h,
        "width": b.width / cur_w, "height": b.height / cur_h,
    } for b in om.blocks]
    neighbor_blocks = meta.get("blocks_norm", [])
    layout_iou = _bare_layout_iou(cur_norm, neighbor_blocks)

    ssim_val = _ssim_compare(ctx["image_bytes"], meta.get("source_path"))

    return {
        "neighbor_id": top["id"],
        "neighbor_filename": meta.get("filename"),
        "neighbor_category": meta.get("category"),
        "top_neighbors": neighbors,
        "SSIM": ssim_val,
        "LPIPS": None,
        "CLIP": None,
        "OCR_match": None,
        "layout_overlap": round(layout_iou, 3),
        "pose_similarity": None,
        "palette_similarity": round(palette_sim, 3),
    }


def _bare_layout_iou(a_norm: List[Dict[str, float]], b_norm: List[Dict[str, float]]) -> float:
    """Greedy best-match IoU over already-normalized block lists."""
    if not a_norm or not b_norm:
        return 0.0
    used = set()
    scores: List[float] = []
    for a in a_norm:
        best, best_i = 0.0, -1
        for i, b in enumerate(b_norm):
            if i in used:
                continue
            v = _iou(a, b)
            if v > best:
                best, best_i = v, i
        if best_i >= 0:
            used.add(best_i)
            scores.append(best)
    return float(np.mean(scores)) if scores else 0.0


# -------------------- Module 8 — Regeneration (stub) --------------------
def regeneration_agent(ctx: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "status": "not_executed",
        "reason": "Module 8 requires SDXL/Flux/ControlNet — out of scope for local MVP.",
        "tools_recommended": ["SDXL", "Flux", "ControlNet", "IPAdapter", "img2img"],
    }


# -------------------- Module 9 — Validator --------------------
def validator(ctx: Dict[str, Any]) -> QualityScore:
    om: OmnivisionJSON = ctx["omnivision"]
    r: ana.ImageReport = ctx["report"]

    # Completeness: how many M5 fields are populated meaningfully
    completeness = sum([
        bool(om.metadata.id), bool(om.layout.block_count >= 0),
        bool(om.typography), bool(om.colors.palette),
        bool(om.composition.visual_hierarchy), bool(om.blocks),
        bool(om.embeddings.style_vector), bool(om.metrics.sharpness >= 0),
    ]) / 8.0

    # Accuracy: derived from image quality signal
    accuracy = r.quality_signal

    # Layout consistency: combine spacing + symmetry
    layout_consistency = round((r.spacing_consistency * 0.5 + r.symmetry_score * 0.5), 3)

    # Visual similarity: derived from neighbor comparison if available.
    # SSIM is the most faithful structural signal; fall back to palette cosine
    # if SSIM was not computable (no source image on disk for the neighbor).
    sim = ctx.get("similarity", {}) or {}
    ssim_v = sim.get("SSIM")
    palette_v = sim.get("palette_similarity")
    layout_v = sim.get("layout_overlap")
    if ssim_v is not None:
        visual_similarity = float(ssim_v)
    elif palette_v is not None and layout_v is not None:
        visual_similarity = round(0.6 * palette_v + 0.4 * layout_v, 3)
    elif palette_v is not None:
        visual_similarity = float(palette_v)
    else:
        # No memory yet — abstain rather than inflate. 0.5 is a neutral signal.
        visual_similarity = 0.5

    # Usability: contrast + brightness mid-band
    cr_score = min(1.0, om.colors.contrast_ratio / 7.0)
    br_score = 1.0 - abs(om.colors.brightness - 0.5) * 1.5
    usability = round(max(0.0, min(1.0, (cr_score + br_score) / 2)), 3)

    final = round((completeness * 0.25 + accuracy * 0.25 +
                   layout_consistency * 0.2 + visual_similarity * 0.1 +
                   usability * 0.2), 3)

    return QualityScore(
        completeness=round(completeness, 3),
        accuracy=round(accuracy, 3),
        layout_consistency=layout_consistency,
        visual_similarity=visual_similarity,
        usability=usability,
        final_score=final,
    )


# -------------------- Module 10 — Debug --------------------
def debug_agent(ctx: Dict[str, Any]) -> DebugReport:
    quality: QualityScore = ctx["quality"]
    if quality.final_score >= 0.7:
        return DebugReport(retry_required=False)
    # find weakest dim
    dims = {
        "completeness": quality.completeness,
        "accuracy": quality.accuracy,
        "layout_consistency": quality.layout_consistency,
        "usability": quality.usability,
    }
    weakest, val = min(dims.items(), key=lambda kv: kv[1])
    fix_map = {
        "completeness": "Re-run Module 5 builder; check missing fields.",
        "accuracy": "Image likely low-quality. Reject or request higher-res asset.",
        "layout_consistency": "Re-tune block detector thresholds; check edge density.",
        "usability": "Color contrast too weak; flag palette extraction.",
    }
    return DebugReport(
        error=f"Quality below threshold ({quality.final_score:.2f} < 0.7)",
        root_cause=f"Weakest dim: {weakest} = {val:.2f}",
        affected_module={"completeness": "Module 5", "accuracy": "Module 4",
                         "layout_consistency": "Module 4", "usability": "Module 4"}[weakest],
        fix_strategy=fix_map[weakest],
        retry_required=False,  # MVP does not auto-retry; flagged for caller
    )


# -------------------- Module 11 — Improvement --------------------
def improvement_agent(ctx: Dict[str, Any]) -> Dict[str, Any]:
    quality: QualityScore = ctx["quality"]
    suggestions = []
    if quality.completeness < 0.9:
        suggestions.append("Plug a real OCR backend (PaddleOCR) to populate text fields.")
    if quality.accuracy < 0.7:
        suggestions.append("Swap heuristic block detector for SAM / GroundingDINO.")
    if quality.layout_consistency < 0.7:
        suggestions.append("Add Figma/PSD parser for ground-truth coordinates.")
    if quality.usability < 0.7:
        suggestions.append("Re-cluster palette with CIELAB distance.")
    return {"suggestions": suggestions or ["No critical improvements; pipeline healthy."]}


# -------------------- Module 12 — Memory --------------------
# implemented via db.py (SQLite)
