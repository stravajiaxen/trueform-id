"""Lay out the canonical references and both saved head states."""

import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

folder = Path(sys.argv[-1]).resolve()
study = json.loads((folder / "inspector.json").read_text(encoding="utf-8"))
views = {"front": "Front", "side": "Profile", "commanding": "Three-quarter · review only"}
columns = ("Reference", "Body baseline", "Head proportions")
width, height = 330, 385
gap, margin = 12, 20
sheet = Image.new("RGB", (3 * width + 2 * gap + 2 * margin, 3 * (height + 40) + 70), "#171717")
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype("segoeui.ttf", 19)
heading = ImageFont.truetype("segoeuib.ttf", 20)
for i, label in enumerate(columns):
    draw.text((margin + i * (width + gap), 20), label, font=heading, fill="#f2eee8")

for row, (view, label) in enumerate(views.items()):
    y = 59 + row * (height + 40)
    draw.text((margin, y), label, font=font, fill="#e0b98f")
    paths = [study["references"][view], *(state["renders"][view] for state in study["states"].values())]
    for column, path in enumerate(paths):
        with Image.open(folder / path) as source:
            tile = ImageOps.contain(source.convert("RGB"), (width, height), Image.Resampling.LANCZOS)
        sheet.paste(tile, (margin + column * (width + gap), y + 29))

sheet.save(folder / "Head proportions comparison.jpg", quality=92, optimize=True)

paths = [folder / f"integrated-{view}.png" for view in ("front", "right", "back")]
if all(path.exists() for path in paths):
    review = Image.new("RGB", (1216, 360), "#171717")
    for i, path in enumerate(paths):
        with Image.open(path) as src:
            review.paste(src.crop((184, 0, 584, 360)), (408 * i, 0))
    review.save(folder / "Neck review.jpg", quality=95)
