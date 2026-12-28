"""Compare baseline and macro-only build with the same saved cameras."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
segment_review = "--segments" in sys.argv
joint_review = "--joint" in sys.argv
results_path = "joint-results.json" if joint_review else "segment-results.json" if segment_review else "macro-results.json"
results = json.loads((HERE / results_path).read_text(encoding="utf-8"))
views = ("front", "right", "back")
references = {
    view: Image.open(ROOT / "References" / f"Zoth Unarmored Body Study - {view.title()} 02.png").convert("RGB")
    for view in views
}
try:
    font = ImageFont.truetype("segoeui.ttf", 17)
except OSError:
    font = ImageFont.load_default()

width, height, gap, margin = 278, 372, 7, 15
headers = ("Unarmored reference", "Shared pose · starting macros", "Macro fit · pose rechecked")
if segment_review:
    headers = ("Unarmored reference", "Macro fit", "Segment and stance fit")
if joint_review:
    headers = ("Unarmored reference", "Staged regional fit", "Joint body fit")
board = Image.new("RGB", (3*width+2*gap+2*margin, 42+3*height+2*gap+margin), "#202124")
draw = ImageDraw.Draw(board)
for i, heading in enumerate(headers):
    draw.text((margin+i*(width+gap), 10), heading, font=font, fill="#f4f4f4")

for row, view in enumerate(views):
    y = 42+row*(height+gap)
    prefixes = (("leg-final", "joint-final") if joint_review else
                ("macro-final", "segment-final") if segment_review else ("macro-baseline", "macro-final"))
    images = [references[view], *(Image.open(HERE / f"{prefix}-{view}.png") for prefix in prefixes)]
    for col, image in enumerate(images):
        board.paste(image.resize((width, height), Image.Resampling.LANCZOS),
                    (margin+col*(width+gap), y))
    draw.rounded_rectangle((margin+5, y+5, margin+68, y+28), 3, fill="#202124")
    draw.text((margin+10, y+4), view.title(), font=font, fill="#f4f4f4")
board.save(HERE / ("joint-comparison.jpg" if joint_review else
                  "segment-comparison.jpg" if segment_review else "macro-comparison.jpg"), quality=94)
if joint_review:
    sys.exit(0)

leg = Image.new("RGB", (900, 403), "#202124")
leg_labels = ImageDraw.Draw(leg)
legend = (
    (12, "Original image pick", "#ffc666"),
    (200, "Reviewed image pick", "#6fe3fb"),
    (404, "Initial model joint", "#e1a8fc"),
    (583, "Final model joint", "#b8ec77"),
)
if segment_review:
    legend = (
        (12, "Reviewed image pick", "#6fe3fb"), (220, "Macro fit joint", "#e1a8fc"),
        (410, "Segment fit joint", "#b8ec77"),
    )
for x, label, color in legend:
    leg_labels.text((x, 7), label, font=font, fill=color)

for i, view in enumerate(views):
    image = references[view].copy()
    ink = ImageDraw.Draw(image)
    final_stage = "shared_pose" if segment_review else "macro_2"
    final = {row["mark"]: row["projected"] for row in results["stages"][final_stage]["joints"][view]}
    baseline_rows = (results["stages"]["macro_baseline"]["joints"][view] if segment_review
                     else results["knee_ankle_recheck"][view])
    for row in baseline_rows:
        if not row["mark"].startswith(("knee.", "ankle.")):
            continue
        points = [(row["target"], "#6fe3fb"), (row["projected"], "#e1a8fc"),
                  (final[row["mark"]], "#b8ec77")]
        if not segment_review:
            points.insert(0, (row["original"], "#ffc666"))
        for xy, color in points:
            x, y = xy
            ink.ellipse((x-4, y-4, x+4, y+4), fill=color, outline="#202124")
    leg.paste(image.crop((234, 644, 534, 1006)), (i*300, 30))
    leg_labels.text((i*300+10, 378), view.title(), font=font, fill="white",
                    stroke_width=1, stroke_fill="#202124")
leg.save(HERE / ("segment-alignment.jpg" if segment_review else "leg-landmark-review.jpg"), quality=95)
