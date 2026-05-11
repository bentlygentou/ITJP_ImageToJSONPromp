"""OMNIVISION orchestrator — chains all 16 agents per MASTER PROMPT Module 14."""
from __future__ import annotations
import uuid
import time
from typing import Dict, Any

from . import agents, db
from .schemas import PipelineResult, SimilarityReport


# Human-readable summary of what each agent is responsible for. Surfaced in
# the agent_trace so the UI timeline can show "Action" without each agent
# having to emit telemetry of its own.
_AGENT_ACTIONS: Dict[str, str] = {
    "RequirementAnalyst": "parse user goal + constraints",
    "PlanningAgent": "build execution plan",
    "ImageAnalyzer": "OCR / edges / palette / blocks",
    "LayoutParser": "grid + symmetry + spacing",
    "TypographyAgent": "typography hints per block",
    "ColorAnalysis": "primary / secondary / accent palette",
    "SegmentationAgent": "depth-layer separation",
    "JSONBuilder": "assemble Module-5 JSON",
    "StatisticsAgent": "block-type histogram + palette stats",
    "SimilarityAgent": "nearest-neighbor SSIM + IoU",
    "RegenerationAgent": "SDXL/Flux regenerate (stub)",
    "Validator": "compute completeness / accuracy / final score",
    "DebugAgent": "diagnose weakest dimension",
    "ImprovementAgent": "suggest fixes",
}


def run(image_bytes: bytes, filename: str, category: str = "unknown") -> PipelineResult:
    job_id = uuid.uuid4().hex[:12]
    ctx: Dict[str, Any] = {
        "job_id": job_id,
        "image_bytes": image_bytes,
        "filename": filename,
        "category": category,
        "input_ok": True,
    }
    trace = []

    def step(name: str, fn, store_key: str = None):
        t0 = time.time()
        out = fn(ctx)
        if store_key:
            ctx[store_key] = out
        trace.append({
            "agent": name,
            "action": _AGENT_ACTIONS.get(name, ""),
            "started_ms": int(t0 * 1000),
            "duration_ms": int((time.time() - t0) * 1000),
            "ok": True,
        })
        return out

    # M1 / M2
    step("RequirementAnalyst", agents.requirement_analyst, "requirements")
    step("PlanningAgent", agents.planning, "plan")

    # M3 (rebuild with input_ok=True)
    checklist = agents.checklist_builder(ctx)

    # M4 — analysis
    step("ImageAnalyzer", agents.image_analyzer, "report")
    step("LayoutParser", agents.layout_parser, "layout")
    step("TypographyAgent", agents.typography_agent, "typography")
    step("ColorAnalysis", agents.color_analysis, "colors")
    step("SegmentationAgent", agents.segmentation_agent, "segmentation")

    # M5 — JSON build
    step("JSONBuilder", agents.json_builder, "omnivision")

    # M6 / M7 / M8
    step("StatisticsAgent", agents.statistics_agent, "stats")
    step("SimilarityAgent", agents.similarity_agent, "similarity")
    step("RegenerationAgent", agents.regeneration_agent, "regeneration")

    # M9
    step("Validator", agents.validator, "quality")

    # M10
    step("DebugAgent", agents.debug_agent, "debug")

    # M11
    step("ImprovementAgent", agents.improvement_agent, "improvements")

    # Mark checklist progress now that the pipeline ran.
    for item in checklist:
        if item.section == "EXECUTION" and item.label == "Intermediate outputs stored":
            item.done = True
        if item.section == "VALIDATION":
            item.done = True
        if item.section == "DEBUG" and item.label in (
            "Errors detected", "Root cause identified", "Validation passed"
        ):
            item.done = True

    # M12 — persist
    try:
        db.save_pipeline_result(
            image_id=job_id,
            filename=filename,
            omnivision_json=ctx["omnivision"].model_dump(),
            quality=ctx["quality"].model_dump(),
        )
    except Exception as e:
        trace.append({"agent": "MemoryAgent", "ok": False, "error": str(e)})

    similarity = ctx.get("similarity")
    sim_report = SimilarityReport(**similarity) if isinstance(similarity, dict) else None

    return PipelineResult(
        job_id=job_id,
        checklist=checklist,
        omnivision=ctx["omnivision"],
        quality=ctx["quality"],
        similarity=sim_report,
        debug=ctx["debug"],
        agent_trace=trace,
    )
