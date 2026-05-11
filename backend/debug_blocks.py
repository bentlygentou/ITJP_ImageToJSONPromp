"""Debug: what does the block detector see on the synthetic banner?"""
import sys, io
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
from PIL import Image, ImageDraw
from skimage import filters, morphology, measure

img = Image.new("RGB", (1200, 628), (10, 15, 28))
d = ImageDraw.Draw(img)
d.rectangle((120, 80, 720, 200), fill=(78, 166, 255))
d.rectangle((120, 240, 600, 280), fill=(223, 239, 255))
d.rectangle((120, 460, 380, 540), fill=(248, 113, 113))
d.rectangle((850, 100, 1100, 500), fill=(164, 139, 255))
d.ellipse((50, 50, 100, 100), fill=(250, 204, 21))

gray = np.array(img.convert("L"))
H, W = gray.shape
edges = filters.sobel(gray.astype(np.float64) / 255.0)
print(f"edges range: {edges.min():.4f} .. {edges.max():.4f}")
print(f"p50/p70/p90/p95: {np.percentile(edges, [50,70,90,95])}")

thr = max(0.08, float(np.percentile(edges, 70)))
print(f"chosen threshold: {thr:.4f}")
binary = edges > thr
print(f"binary fraction: {binary.mean():.4f}")

closed = morphology.binary_closing(binary, morphology.disk(3))
print(f"closed fraction: {closed.mean():.4f}")

cleaned = morphology.remove_small_objects(closed, min_size=max(64, (H * W) // 1500))
print(f"cleaned fraction: {cleaned.mean():.4f}")

labels = measure.label(cleaned)
props = measure.regionprops(labels)
print(f"# connected components: {len(props)}")
for i, p in enumerate(sorted(props, key=lambda x:-x.area)[:10]):
    minr, minc, maxr, maxc = p.bbox
    print(f"  cc{i}: area={p.area}, bbox=({minc},{minr},{maxc-minc}x{maxr-minr})")

min_area = (H * W) * 0.005
print(f"min_area gate: {min_area}")
