"""Pydantic models mirroring schemas/omnivision.schema.json (Module 5)."""
from __future__ import annotations
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class Resolution(BaseModel):
    width: int
    height: int


class Metadata(BaseModel):
    id: str
    category: str = "unknown"
    designer: Optional[str] = None
    approved_by: Optional[str] = None
    created_date: str
    aspect_ratio: str
    resolution: Resolution


class LayoutMeta(BaseModel):
    grid: str = "freeform"
    spacing_consistency: float = 0.0
    symmetry_score: float = 0.0
    negative_space_ratio: float = 0.0
    block_count: int = 0


class TypographyEntry(BaseModel):
    font_family: str = "unknown"
    font_weight: int = 400
    alignment: str = "left"
    outline: bool = False
    shadow: bool = False
    tracking: float = 0.0
    line_height: float = 1.2


class Colors(BaseModel):
    primary: str = "#000000"
    secondary: str = "#ffffff"
    accent: str = "#888888"
    palette: List[str] = Field(default_factory=list)
    dominant: str = "#000000"
    contrast_ratio: float = 1.0
    saturation: float = 0.0
    brightness: float = 0.0


class Effects(BaseModel):
    glow: bool = False
    bloom: bool = False
    particles: bool = False
    reflections: bool = False
    shadow_softness: float = 0.0
    blur_amount: float = 0.0
    glassmorphism: bool = False


class Subject(BaseModel):
    pose: Optional[str] = None
    face_angle: Optional[str] = None
    lighting: Optional[str] = None
    camera_angle: Optional[str] = None
    emotion: Optional[str] = None
    body_position: Optional[str] = None


class Composition(BaseModel):
    focus: str = "center"
    balance: str = "asymmetrical"
    depth_layers: int = 1
    visual_hierarchy: List[str] = Field(default_factory=list)


class Block(BaseModel):
    block_id: str
    type: str
    x: float
    y: float
    width: float
    height: float
    z_index: int = 0
    confidence: float = 0.5


class DepthMap(BaseModel):
    available: bool = False
    layers: int = 1
    method: str = "heuristic"


class Embeddings(BaseModel):
    style_vector: List[float] = Field(default_factory=list)
    dim: int = 0
    method: str = "color_histogram"


class Metrics(BaseModel):
    sharpness: float = 0.0
    noise_level: float = 0.0
    ocr_confidence: float = 0.0
    text_density: float = 0.0
    edge_density: float = 0.0


class OmnivisionJSON(BaseModel):
    """Module 5 — final output structure."""
    metadata: Metadata
    layout: LayoutMeta
    typography: Dict[str, TypographyEntry] = Field(default_factory=dict)
    colors: Colors
    effects: Effects
    subject: Subject
    composition: Composition
    blocks: List[Block] = Field(default_factory=list)
    depth_map: DepthMap
    embeddings: Embeddings
    metrics: Metrics


class QualityScore(BaseModel):
    """Module 9 output."""
    completeness: float = 0.0
    accuracy: float = 0.0
    layout_consistency: float = 0.0
    visual_similarity: float = 0.0
    usability: float = 0.0
    final_score: float = 0.0


class DebugReport(BaseModel):
    """Module 10 output."""
    error: str = ""
    root_cause: str = ""
    affected_module: str = ""
    fix_strategy: str = ""
    retry_required: bool = False


class ChecklistItem(BaseModel):
    section: str
    label: str
    done: bool


class SimilarityReport(BaseModel):
    """Module 7 output — comparison against the nearest neighbor in memory."""
    neighbor_id: Optional[str] = None
    neighbor_filename: Optional[str] = None
    neighbor_category: Optional[str] = None
    top_neighbors: List[Dict[str, Any]] = Field(default_factory=list)
    SSIM: Optional[float] = None
    LPIPS: Optional[float] = None
    CLIP: Optional[float] = None
    OCR_match: Optional[float] = None
    layout_overlap: Optional[float] = None
    pose_similarity: Optional[float] = None
    palette_similarity: Optional[float] = None
    note: Optional[str] = None


class PipelineResult(BaseModel):
    """Top-level response from the orchestrator."""
    job_id: str
    checklist: List[ChecklistItem]
    omnivision: Optional[OmnivisionJSON] = None
    quality: Optional[QualityScore] = None
    similarity: Optional[SimilarityReport] = None
    debug: Optional[DebugReport] = None
    agent_trace: List[Dict[str, Any]] = Field(default_factory=list)
    error: Optional[str] = None
