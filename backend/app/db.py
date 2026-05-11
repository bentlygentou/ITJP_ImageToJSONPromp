"""Module 12 memory — SQLite implementation of the four required tables.

Tables follow Visual Intelligence Statistical System.md §2:
  - images
  - analysis
  - blocks
  - regeneration
"""
from __future__ import annotations
import sqlite3
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "omnivision.db"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS images (
                id TEXT PRIMARY KEY,
                filename TEXT,
                category TEXT,
                designer TEXT,
                approved_by TEXT,
                created_date TEXT,
                aspect_ratio TEXT,
                width INTEGER,
                height INTEGER,
                source_path TEXT,
                approved INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS analysis (
                image_id TEXT PRIMARY KEY,
                sharpness REAL,
                noise_level REAL,
                ocr_score REAL,
                layout_score REAL,
                contrast_score REAL,
                hierarchy_score REAL,
                symmetry_score REAL,
                dominant_colors TEXT,
                final_score REAL,
                full_json TEXT,
                FOREIGN KEY(image_id) REFERENCES images(id)
            );
            CREATE TABLE IF NOT EXISTS blocks (
                block_id TEXT PRIMARY KEY,
                image_id TEXT,
                type TEXT,
                x REAL, y REAL, width REAL, height REAL,
                z_index INTEGER,
                confidence REAL,
                FOREIGN KEY(image_id) REFERENCES images(id)
            );
            CREATE TABLE IF NOT EXISTS regeneration (
                regen_id TEXT PRIMARY KEY,
                image_id TEXT,
                ssim REAL, lpips REAL, clip REAL,
                ocr_match REAL, layout_overlap REAL,
                pose_similarity REAL, palette_similarity REAL,
                created_at TEXT,
                FOREIGN KEY(image_id) REFERENCES images(id)
            );
            CREATE INDEX IF NOT EXISTS idx_blocks_image ON blocks(image_id);
            CREATE INDEX IF NOT EXISTS idx_analysis_score ON analysis(final_score);
            """
        )


def save_pipeline_result(
    image_id: str,
    filename: str,
    omnivision_json: Dict[str, Any],
    quality: Dict[str, Any],
    source_path: Optional[str] = None,
) -> None:
    _ensure_init()
    meta = omnivision_json["metadata"]
    colors = omnivision_json["colors"]
    layout = omnivision_json["layout"]
    metrics = omnivision_json["metrics"]
    blocks = omnivision_json.get("blocks", [])
    with _connect() as c:
        c.execute(
            """INSERT OR REPLACE INTO images
               (id, filename, category, designer, approved_by, created_date,
                aspect_ratio, width, height, source_path, approved)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                image_id, filename, meta.get("category"), meta.get("designer"),
                meta.get("approved_by"), meta.get("created_date"),
                meta.get("aspect_ratio"),
                meta["resolution"]["width"], meta["resolution"]["height"],
                source_path, 0,
            ),
        )
        c.execute(
            """INSERT OR REPLACE INTO analysis
               (image_id, sharpness, noise_level, ocr_score, layout_score,
                contrast_score, hierarchy_score, symmetry_score,
                dominant_colors, final_score, full_json)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                image_id,
                metrics.get("sharpness", 0.0),
                metrics.get("noise_level", 0.0),
                metrics.get("ocr_confidence", 0.0),
                quality.get("layout_consistency", 0.0),
                colors.get("contrast_ratio", 0.0),
                quality.get("accuracy", 0.0),
                layout.get("symmetry_score", 0.0),
                json.dumps(colors.get("palette", [])),
                quality.get("final_score", 0.0),
                json.dumps(omnivision_json),
            ),
        )
        c.execute("DELETE FROM blocks WHERE image_id=?", (image_id,))
        for b in blocks:
            c.execute(
                """INSERT INTO blocks
                   (block_id, image_id, type, x, y, width, height, z_index, confidence)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (
                    f"{image_id}::{b['block_id']}", image_id, b["type"],
                    b["x"], b["y"], b["width"], b["height"],
                    b.get("z_index", 0), b.get("confidence", 0.5),
                ),
            )


def list_images(limit: int = 50) -> List[Dict[str, Any]]:
    _ensure_init()
    with _connect() as c:
        rows = c.execute(
            """SELECT i.id, i.filename, i.category, i.created_date,
                      i.width, i.height, a.final_score
               FROM images i
               LEFT JOIN analysis a ON a.image_id = i.id
               ORDER BY i.created_date DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_image(image_id: str) -> Optional[Dict[str, Any]]:
    _ensure_init()
    with _connect() as c:
        row = c.execute(
            "SELECT full_json FROM analysis WHERE image_id=?", (image_id,)
        ).fetchone()
        if not row:
            return None
        return json.loads(row["full_json"])


_initialized = False


def _ensure_init() -> None:
    global _initialized
    if not _initialized:
        init_db()
        _initialized = True


def stats_summary(category: Optional[str] = None) -> Dict[str, Any]:
    """Dashboard aggregation. Pass `category` to scope counts to that bucket only.

    `category` matches the stored `images.category` exactly; `None` means "all".
    """
    _ensure_init()
    with _connect() as c:
        # Always compute the per-category breakdown across the whole table so the
        # selector remains useful even when a single bucket is in focus.
        by_cat = c.execute(
            "SELECT category, COUNT(*) AS n FROM images GROUP BY category"
        ).fetchall()

        if category:
            total = c.execute(
                "SELECT COUNT(*) AS n FROM images WHERE category=?", (category,)
            ).fetchone()["n"]
            avg = c.execute(
                """SELECT AVG(a.final_score) AS a
                   FROM analysis a JOIN images i ON i.id = a.image_id
                   WHERE i.category=?""",
                (category,),
            ).fetchone()["a"] or 0
            block_types = c.execute(
                """SELECT b.type, COUNT(*) AS n
                   FROM blocks b JOIN images i ON i.id = b.image_id
                   WHERE i.category=?
                   GROUP BY b.type ORDER BY n DESC""",
                (category,),
            ).fetchall()
        else:
            total = c.execute("SELECT COUNT(*) AS n FROM images").fetchone()["n"]
            avg = c.execute("SELECT AVG(final_score) AS a FROM analysis").fetchone()["a"] or 0
            block_types = c.execute(
                "SELECT type, COUNT(*) AS n FROM blocks GROUP BY type ORDER BY n DESC"
            ).fetchall()

        return {
            "category": category,
            "total_images": total,
            "average_final_score": round(float(avg), 3),
            "categories": {r["category"] or "unknown": r["n"] for r in by_cat},
            "block_type_histogram": {r["type"]: r["n"] for r in block_types},
        }
