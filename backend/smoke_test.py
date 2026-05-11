"""Smoke test — runs the full Module 1→11 pipeline on a synthetic banner."""
from pathlib import Path
import sys
import io

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import orchestrator, db  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


def main() -> int:
    img = Image.new("RGB", (1200, 628), (10, 15, 28))
    d = ImageDraw.Draw(img)
    d.rectangle((120, 80, 720, 200), fill=(78, 166, 255))    # headline
    d.rectangle((120, 240, 600, 280), fill=(223, 239, 255))  # subtitle
    d.rectangle((120, 460, 380, 540), fill=(248, 113, 113))  # CTA
    d.rectangle((850, 100, 1100, 500), fill=(164, 139, 255)) # character
    d.ellipse((50, 50, 100, 100), fill=(250, 204, 21))       # logo dot

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    res = orchestrator.run(buf.getvalue(), filename="synthetic_test.png", category="banner")

    print("=" * 60)
    print(f"job_id        : {res.job_id}")
    print(f"blocks        : {len(res.omnivision.blocks)}")
    print(f"block_types   : {[b.type for b in res.omnivision.blocks]}")
    print(f"palette[:3]   : {res.omnivision.colors.palette[:3]}")
    print(f"primary       : {res.omnivision.colors.primary}")
    print(f"contrast      : {res.omnivision.colors.contrast_ratio}")
    print(f"focus/balance : {res.omnivision.composition.focus} / {res.omnivision.composition.balance}")
    print(f"final_score   : {res.quality.final_score}")
    print(f"  completeness:{res.quality.completeness}  accuracy:{res.quality.accuracy}")
    print(f"  layout:{res.quality.layout_consistency}  usability:{res.quality.usability}")
    print(f"agents_ok     : {sum(1 for a in res.agent_trace if a.get('ok'))}/{len(res.agent_trace)}")
    print(f"checklist_done: {sum(1 for c in res.checklist if c.done)}/{len(res.checklist)}")
    print(f"debug retry   : {res.debug.retry_required}")
    print(f"DB summary    : {db.stats_summary()}")
    print("=" * 60)
    return 0 if not res.debug.retry_required else 1


if __name__ == "__main__":
    sys.exit(main())
