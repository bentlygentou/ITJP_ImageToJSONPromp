# Visual Intelligence Statistical System (掌握系統)

## Objective

Build a system capable of:

```text
Image
→ Analyze
→ Convert to JSON
→ Store visual structure
→ Statistical analysis
→ AI regenerate
→ Similarity evaluation
```

The goal is to preserve and reconstruct approved designs with the highest possible fidelity.

---

# 1. Core System Modules

## 1. Asset Manager

Manage:

* approved images
* PSD/Figma source files
* categories
* designers
* versions
* timestamps

---

## 2. Visual Analyzer

Analyze image structure using AI:

* OCR
* segmentation
* object detection
* edge detection
* depth estimation
* layout parsing

Output:

```json
layout
typography
color
effects
subject
composition
```

---

## 3. JSON Generator

Convert image analysis into machine-readable JSON.

Example:

```json
{
  "layout": {},
  "typography": {},
  "effects": {},
  "subject": {}
}
```

---

## 4. Metrics Engine

Calculate visual statistics.

### Image Metrics

* sharpness
* resolution
* contrast
* saturation
* noise level

### Layout Metrics

* block count
* spacing consistency
* symmetry score
* negative space ratio

### Typography Metrics

* font size
* font weight
* OCR confidence
* text density

### Color Metrics

* dominant palette
* contrast ratio
* brightness histogram

### Subject Metrics

* pose
* camera angle
* emotion
* face direction

---

## 5. Similarity Engine

Evaluate similarity between:

* original image
* regenerated image

Metrics:

* SSIM
* LPIPS
* CLIP similarity
* layout similarity
* OCR similarity
* color similarity
* pose similarity

---

## 6. AI Regenerator

Generate images using:

* SDXL
* Flux
* ControlNet
* IPAdapter
* img2img

Purpose:

* reconstruct approved design
* preserve style consistency
* regenerate layout accurately

---

# 2. Required Database Structure

## Images Table

Store:

* image_id
* category
* designer
* approval status
* source path
* resolution

---

## Analysis Table

Store:

* sharpness
* layout score
* OCR score
* symmetry score
* dominant colors

---

## Blocks Table

Store layout coordinates:

```json
x
y
width
height
block_type
```

Examples:

* headline
* CTA
* logo
* product
* background

---

## Regeneration Test Table

Store AI reconstruction results:

* SSIM
* CLIP similarity
* OCR match
* layout overlap

---

# 3. Dashboard System

## Overview Dashboard

Display:

* total approved images
* top design styles
* average similarity score
* most common layouts

---

## Style Analytics

Analyze:

* color palettes
* typography systems
* composition structures
* design families

---

## Similarity Analytics

Visualize:

* image similarity graph
* style clustering
* reusable structure groups

---

## Block Heatmap

Analyze:

* common CTA positions
* headline positions
* logo placement trends

---

# 4. AI Analysis Pipeline

```text
IMAGE
↓
OCR
↓
Segmentation
↓
Object Detection
↓
Depth Estimation
↓
Layout Parsing
↓
Feature Extraction
↓
JSON Conversion
↓
Statistics
↓
AI Regeneration
↓
Similarity Evaluation
```

---

# 5. Recommended Technology Stack

| Layer         | Technology           |
| ------------- | -------------------- |
| Frontend      | React + Tailwind     |
| Backend       | FastAPI              |
| Visualization | Bokeh / ECharts      |
| AI Framework  | PyTorch              |
| OCR           | PaddleOCR            |
| Detection     | YOLO / GroundingDINO |
| Segmentation  | SAM                  |
| Database      | PostgreSQL           |
| Vector DB     | Qdrant               |
| Storage       | MinIO                |
| Queue         | Redis                |

---

# 6. Final Goal

Create a:

```text
Design Intelligence Platform
```

capable of:

* understanding design language
* rebuilding layouts
* preserving brand consistency
* learning approved visual styles
* regenerating images accurately
* creating AI visual memory
* building reusable design systems
