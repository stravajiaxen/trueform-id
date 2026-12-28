"""Compare the torso fit and its projected scanlines with the locked baseline."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
stem = next((name for flag, name in (("--arms", "arm"), ("--waist", "waist"), ("--legs", "leg"),
                                    ("--feet", "foot"))
             if flag in sys.argv), "torso")
previous_render, baseline_state, previous_label, result_label, crop = {
    "torso": ("segment", "segment_base", "Segment fit", "Torso and shoulder fit", (190, 106, 579, 377)),
    "waist": ("torso", "torso_base", "Torso fit", "Waist and pelvis fit", (166, 320, 602, 576)),
    "arm": ("waist", "waist_base", "Waist and pelvis fit", "Upper-arm and forearm fit", (169, 208, 600, 500)),
    "leg": ("arm", "arm_base", "Arm fit", "Thigh and calf fit", (231, 515, 535, 1008)),
    "foot": ("joint", "joint_base", "Joint body fit", "Foot and ankle fit", (230, 873, 539, 1008)),
}[stem]
report = json.loads((HERE / f"{stem}-results.json").read_text(encoding="utf-8"))
views = ("front", "right", "back")
references = {
    view: Image.open(ROOT / "References" / f"Zoth Unarmored Body Study - {view.title()} 02.png").convert("RGB")
    for view in views
}
try:
    font = ImageFont.truetype("segoeui.ttf", 17)
except OSError:
    font = ImageFont.load_default()

width, gap = (244 if stem == "leg" else 350), 8
height = round((crop[3]-crop[1])*width/(crop[2]-crop[0]))
board = Image.new("RGB", (3*width+4*gap, 3*height+4*gap+28), "#202124")
draw = ImageDraw.Draw(board)
titles = ("Unarmored reference", previous_label, result_label)
for i, title in enumerate(titles):
    draw.text((i*(width+gap)+gap+4, 7), title, font=font, fill="#f4f4f4")

overlay = Image.new("RGB", (3*width+4*gap, height+36+gap), "#202124")
legend = ImageDraw.Draw(overlay)
colors = ("#f8c466", "#bfa7fa", "#75eaaf")
edge_labels = ("Reference edge", "Previous fit edge", "New fit edge")
for x, (title, color) in zip((gap+4, 180, 350), zip(edge_labels, colors)):
    legend.text((x, 7), title, font=font, fill=color)

for n, view in enumerate(views):
    y = 28+gap+n*(height+gap)
    stages = (previous_render, stem)
    images = [references[view], *(Image.open(HERE / f"{stage}-final-{view}.png").convert("RGB")
                                  for stage in stages)]
    for i, image in enumerate(images):
        if image.size != (768, 1024):
            image = image.resize((768, 1024), Image.Resampling.LANCZOS)
        board.paste(image.crop(crop).resize((width, height), Image.Resampling.LANCZOS),
                    (gap+i*(width+gap), y))
    draw.rounded_rectangle((gap+5, y+4, gap+72, y+28), 3, fill="#202124")
    draw.text((gap+10, y+3), view.title(), font=font, fill="#f4f4f4")

    image = references[view].copy()
    ink = ImageDraw.Draw(image)
    if stem == "foot":
        start = report["stages"][baseline_state]["landmarks"][view]
        end = report["stages"]["foot_fit"]["landmarks"][view]
        for base, fit in zip(start, end):
            points = (fit["target"], base["actual"], fit["actual"])
            ink.line([tuple(point) for point in points], fill="#edecea", width=1)
            for (x, y), color in zip(points, colors):
                ink.ellipse((x-2.8, y-2.8, x+2.8, y+2.8), fill=color, outline="#202124")
        overlay.paste(image.crop(crop).resize((width, height), Image.Resampling.LANCZOS),
                      (gap+n*(width+gap), 32))
        continue
    start = report["stages"][baseline_state]["outlines"][view]
    end = report["stages"][f"{stem}_fit"]["outlines"][view]
    for base, fit in zip(start, end):
        for side in range(2):
            x = [fit["target"][side], base["actual"][side], fit["actual"][side]]
            y = fit["y"]
            ink.line((min(x), y, max(x), y), fill="#edecea", width=1)
            for coord, color in zip(x, colors):
                ink.ellipse((coord-2.8, y-2.8, coord+2.8, y+2.8), fill=color, outline="#202124")
    overlay.paste(image.crop(crop).resize((width, height), Image.Resampling.LANCZOS),
                  (gap+n*(width+gap), 32))

board.save(HERE / f"{stem}-comparison.jpg", quality=95)
overlay.save(HERE / f"{stem}-outline-review.jpg", quality=95)
