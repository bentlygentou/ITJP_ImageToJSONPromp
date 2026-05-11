"""Pure-Python visual analyzer (Module 4 implementation).

Uses PIL + numpy + scikit-image only. No PyTorch / SAM / YOLO required.
Heavy AI models are pluggable but optional — the spec mentions them as
recommended tools; this MVP uses CV heuristics that run on any machine.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Tuple, Dict
import io
import math
import uuid

import numpy as np
from PIL import Image, ImageFilter, ImageStat
from skimage import color as skcolor, filters, measure, morphology
from sklearn.cluster import KMeans


# ---------- low-level helpers ----------

def _to_rgb(img: Image.Image) -> Image.Image:
    if img.mode != "RGB":
        return img.convert("RGB")
    return img


def _rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def _luminance(rgb: Tuple[int, int, int]) -> float:
    r, g, b = [c / 255.0 for c in rgb]
    def f(x): return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _contrast_ratio(c1: Tuple[int, int, int], c2: Tuple[int, int, int]) -> float:
    l1, l2 = _luminance(c1), _luminance(c2)
    lo, hi = sorted([l1, l2])
    return (hi + 0.05) / (lo + 0.05)


# ---------- analyzer ----------

@dataclass
class ImageReport:
    width: int
    height: int
    aspect_ratio: str
    palette: List[str]
    dominant: str
    primary: str
    secondary: str
    accent: str
    contrast_ratio: float
    saturation: float
    brightness: float
    sharpness: float
    noise_level: float
    edge_density: float
    text_density: float
    symmetry_score: float
    negative_space_ratio: float
    spacing_consistency: float
    blocks: List[Dict] = field(default_factory=list)
    depth_layers: int = 1
    focus: str = "center"
    balance: str = "asymmetrical"
    style_vector: List[float] = field(default_factory=list)
    quality_signal: float = 0.0  # for low-quality rejection


def _gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return a


def _aspect_ratio(w: int, h: int) -> str:
    g = _gcd(w, h)
    return f"{w // g}:{h // g}"


def _palette(arr: np.ndarray, k: int = 6) -> List[Tuple[int, int, int]]:
    """KMeans dominant-color extraction. Downscale for speed."""
    h, w = arr.shape[:2]
    target = 200
    if max(h, w) > target:
        scale = target / max(h, w)
        new_h, new_w = int(h * scale), int(w * scale)
        small = np.array(Image.fromarray(arr).resize((new_w, new_h), Image.BILINEAR))
    else:
        small = arr
    pixels = small.reshape(-1, 3).astype(np.float32)
    k_actual = min(k, max(2, pixels.shape[0] // 8))
    km = KMeans(n_clusters=k_actual, n_init=4, random_state=42).fit(pixels)
    counts = np.bincount(km.labels_, minlength=k_actual)
    order = np.argsort(-counts)
    centers = km.cluster_centers_[order]
    return [tuple(int(x) for x in c) for c in centers]


def _sharpness(gray: np.ndarray) -> float:
    """Variance of Laplacian — bigger = sharper."""
    lap = filters.laplace(gray.astype(np.float64) / 255.0)
    return float(np.var(lap))


def _noise_level(gray: np.ndarray) -> float:
    """High-frequency residual after gaussian blur."""
    blurred = filters.gaussian(gray.astype(np.float64) / 255.0, sigma=1.2)
    residual = gray.astype(np.float64) / 255.0 - blurred
    return float(np.std(residual))


def _edge_density(gray: np.ndarray) -> float:
    edges = filters.sobel(gray.astype(np.float64) / 255.0)
    return float(np.mean(edges > 0.1))


def _symmetry_score(gray: np.ndarray) -> float:
    """Compare left half vs mirrored right half."""
    h, w = gray.shape
    half = w // 2
    if half == 0:
        return 0.0
    left = gray[:, :half].astype(np.float32)
    right = np.fliplr(gray[:, w - half:]).astype(np.float32)
    diff = np.abs(left - right).mean() / 255.0
    return float(max(0.0, 1.0 - diff * 2.0))


def _negative_space(gray: np.ndarray) -> float:
    """Fraction of low-edge area."""
    edges = filters.sobel(gray.astype(np.float64) / 255.0)
    flat_mask = edges < 0.05
    return float(np.mean(flat_mask))


def _detect_blocks(arr: np.ndarray, gray: np.ndarray) -> List[Dict]:
    """Heuristic block detector: connected-components on edge-energy map."""
    h, w = gray.shape
    edges = filters.sobel(gray.astype(np.float64) / 255.0)
    binary = edges > max(0.08, float(np.percentile(edges, 70)))
    binary = morphology.binary_closing(binary, morphology.disk(3))
    binary = morphology.remove_small_objects(binary, min_size=max(64, (h * w) // 1500))
    labels = measure.label(binary)
    props = measure.regionprops(labels)

    # rank by area, keep up to 12
    props = sorted(props, key=lambda p: -p.area)[:12]
    blocks = []
    # area gate is on connected-component pixel count (often a thin outline),
    # not bbox area; keep it low or solid rectangles with no interior edges
    # get filtered out.
    min_area = max(400, (h * w) * 0.001)
    for i, p in enumerate(props):
        if p.area < min_area:
            continue
        minr, minc, maxr, maxc = p.bbox
        bw, bh = maxc - minc, maxr - minr
        if bw < 16 or bh < 16:
            continue
        # also gate by bbox area so we don't keep ribbon-thin noise
        if bw * bh < (h * w) * 0.002:
            continue
        block_type = _classify_block(minc, minr, bw, bh, w, h, i, len(props))
        blocks.append({
            "block_id": f"blk_{i:02d}",
            "type": block_type,
            "x": float(minc),
            "y": float(minr),
            "width": float(bw),
            "height": float(bh),
            "z_index": i,
            "confidence": float(min(1.0, p.area / (h * w) * 10.0)),
        })
    return blocks


def _classify_block(x: int, y: int, w: int, h: int, W: int, H: int, idx: int, total: int) -> str:
    """Spatial heuristic block classifier — maps to Module 5 allowed types."""
    cx, cy = x + w / 2, y + h / 2
    rel_x, rel_y = cx / W, cy / H
    rel_w, rel_h = w / W, h / H
    aspect = w / max(1, h)

    # Top wide thin → headline
    if rel_y < 0.35 and aspect > 2.5 and rel_w > 0.3:
        return "headline"
    # Just below headline, narrower, thin
    if 0.2 < rel_y < 0.55 and aspect > 3.0 and rel_w > 0.25:
        return "subtitle"
    # Bottom centered medium → CTA / button
    if rel_y > 0.7 and 0.2 < rel_w < 0.55 and aspect > 1.5:
        return "cta"
    # Corners small → logo
    if (rel_x < 0.2 or rel_x > 0.8) and (rel_y < 0.2 or rel_y > 0.8) and rel_w < 0.2:
        return "logo"
    # Tall central → character / product
    if 0.3 < rel_x < 0.7 and rel_h > 0.4 and aspect < 1.5:
        return "character" if rel_h > 0.5 else "product"
    # Very large bg
    if rel_w > 0.7 and rel_h > 0.7:
        return "background"
    # Default
    return "decoration"


def _focus(gray: np.ndarray) -> str:
    """Center-of-mass of edge energy → focus region."""
    edges = filters.sobel(gray.astype(np.float64) / 255.0)
    h, w = edges.shape
    total = edges.sum()
    if total <= 1e-6:
        return "center"
    ys, xs = np.mgrid[0:h, 0:w]
    cx = (xs * edges).sum() / total / w
    cy = (ys * edges).sum() / total / h
    # rule of thirds tolerance
    if 0.4 < cx < 0.6 and 0.4 < cy < 0.6:
        return "center"
    if cx < 0.4: return "left"
    if cx > 0.6: return "right"
    if cy < 0.4: return "top"
    if cy > 0.6: return "bottom"
    return "rule_of_thirds"


def _balance(symmetry: float) -> str:
    if symmetry > 0.75: return "symmetrical"
    if symmetry > 0.5: return "asymmetrical"
    return "asymmetrical"


def _depth_layers(blocks: List[Dict]) -> int:
    """Cluster z-positions heuristically by block size band."""
    if not blocks:
        return 1
    areas = sorted({round(math.log2(max(2.0, b["width"] * b["height"])), 0) for b in blocks})
    return min(7, max(1, len(areas)))


def _style_vector(arr: np.ndarray) -> List[float]:
    """16-d color histogram + 4-d HSV stats. Cheap embedding for similarity."""
    hsv = skcolor.rgb2hsv(arr / 255.0)
    h_hist, _ = np.histogram(hsv[..., 0], bins=8, range=(0, 1), density=True)
    s_hist, _ = np.histogram(hsv[..., 1], bins=4, range=(0, 1), density=True)
    v_hist, _ = np.histogram(hsv[..., 2], bins=4, range=(0, 1), density=True)
    vec = np.concatenate([h_hist, s_hist, v_hist]).astype(np.float32)
    vec = vec / (np.linalg.norm(vec) + 1e-9)
    return [float(x) for x in vec]


def _spacing_consistency(blocks: List[Dict], W: int, H: int) -> float:
    if len(blocks) < 2:
        return 1.0
    # measure horizontal gaps between consecutive blocks sorted by y
    sorted_b = sorted(blocks, key=lambda b: b["y"])
    gaps = []
    for a, b in zip(sorted_b, sorted_b[1:]):
        gap = b["y"] - (a["y"] + a["height"])
        if gap > 0:
            gaps.append(gap)
    if not gaps:
        return 0.5
    std = float(np.std(gaps))
    mean = float(np.mean(gaps))
    if mean <= 1.0:
        return 0.5
    cv = std / mean
    return float(max(0.0, min(1.0, 1.0 - cv)))


def analyze(image_bytes: bytes) -> ImageReport:
    img = _to_rgb(Image.open(io.BytesIO(image_bytes)))
    W, H = img.size
    arr = np.array(img)
    gray = np.array(img.convert("L"))

    palette_rgb = _palette(arr, k=6)
    palette_hex = [_rgb_to_hex(c) for c in palette_rgb]
    dominant = palette_rgb[0]
    # primary = darkest non-dominant; secondary = lightest; accent = most saturated remaining
    remaining = palette_rgb[1:]
    if remaining:
        primary = min(remaining, key=_luminance)
        secondary = max(remaining, key=_luminance)
        def sat(c):
            mx, mn = max(c), min(c)
            return (mx - mn) / (mx + 1e-6)
        accent_candidates = [c for c in remaining if c not in (primary, secondary)] or [primary]
        accent = max(accent_candidates, key=sat)
    else:
        primary = secondary = accent = dominant

    stat = ImageStat.Stat(img)
    brightness = float(sum(stat.mean) / (3 * 255.0))

    hsv = skcolor.rgb2hsv(arr / 255.0)
    saturation = float(np.mean(hsv[..., 1]))
    sharpness = _sharpness(gray)
    noise = _noise_level(gray)
    edge_d = _edge_density(gray)
    symmetry = _symmetry_score(gray)
    neg_space = _negative_space(gray)
    blocks = _detect_blocks(arr, gray)
    depth = _depth_layers(blocks)
    focus = _focus(gray)
    balance = _balance(symmetry)
    style_vec = _style_vector(arr)
    spacing = _spacing_consistency(blocks, W, H)

    # text density heuristic — small repetitive edge regions in top half
    top_edges = filters.sobel(gray[: H // 2].astype(np.float64) / 255.0)
    text_density = float(np.mean(top_edges > 0.15))

    contrast = _contrast_ratio(primary, secondary)

    # quality signal: sharpness + edges + saturation contribute, noise penalizes
    quality = max(0.0, min(1.0,
        0.5 * min(1.0, sharpness * 50) +
        0.2 * min(1.0, edge_d * 5) +
        0.2 * min(1.0, saturation * 1.5) +
        0.1 * (1.0 - min(1.0, noise * 8))
    ))

    return ImageReport(
        width=W, height=H,
        aspect_ratio=_aspect_ratio(W, H),
        palette=palette_hex,
        dominant=_rgb_to_hex(dominant),
        primary=_rgb_to_hex(primary),
        secondary=_rgb_to_hex(secondary),
        accent=_rgb_to_hex(accent),
        contrast_ratio=round(contrast, 2),
        saturation=round(saturation, 3),
        brightness=round(brightness, 3),
        sharpness=round(sharpness, 5),
        noise_level=round(noise, 5),
        edge_density=round(edge_d, 4),
        text_density=round(text_density, 4),
        symmetry_score=round(symmetry, 3),
        negative_space_ratio=round(neg_space, 3),
        spacing_consistency=round(spacing, 3),
        blocks=blocks,
        depth_layers=depth,
        focus=focus,
        balance=balance,
        style_vector=style_vec,
        quality_signal=round(quality, 3),
    )
