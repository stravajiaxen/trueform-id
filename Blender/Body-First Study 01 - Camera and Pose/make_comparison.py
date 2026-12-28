"""Build a comparison sheet and landmark overlays at reference resolution."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIT = json.loads((HERE / "fit-results.json").read_text(encoding="utf-8"))
VIEWS = ("front", "right", "back")
try:
    label = ImageFont.truetype("segoeui.ttf", 18)
except OSError:
    label = ImageFont.load_default()

if "--hands" in sys.argv:
    crops = json.loads((HERE / "hand-review-crops.json").read_text(encoding="utf-8"))
    width, height, gap = 156, 270, 6
    sheet = Image.new("RGB", (len(crops)*(width+gap)+gap, 3*(height+36)+gap), "#202124")
    ink = ImageDraw.Draw(sheet)
    for row, title in enumerate(("Unarmored reference", "Initial preset curl", "Fitted finger and thumb pose")):
        y = row*(height+36)
        ink.text((gap+3, y+6), title, font=label, fill="#f4f4f4")
        for column, (view, side, box) in enumerate(crops):
            x = gap+column*(width+gap)
            if row == 0:
                source = ROOT / "References" / f"Zoth Unarmored Body Study - {view.title()} 02.png"
                image = Image.open(source).crop(box)
            else:
                stage = "before" if row == 1 else "refined"
                image = Image.open(HERE / f"hands-{stage}-{view}-{side}.png")
            sheet.paste(image.convert("RGB").resize((width, height), Image.Resampling.LANCZOS), (x, y+32))
            if row == 0:
                ink.rounded_rectangle((x+4, y+37, x+87, y+60), 3, fill="#202124")
                ink.text((x+9, y+35), f"{view.title()} · {side}", font=label, fill="#f4f4f4")
    sheet.save(HERE / "hand-comparison.jpg", quality=94)
    sys.exit(0)

width, height, gap, margin = 278, 372, 7, 15
headers = ("Unarmored reference", "Neutral base", "Shared fitted pose")
board = Image.new("RGB", (3*width+2*gap+2*margin, 42+3*height+2*gap+margin), "#202124")
draw = ImageDraw.Draw(board)
for i, heading in enumerate(headers):
    draw.text((margin+i*(width+gap), 10), heading, font=label, fill="#f4f4f4")

for row, view in enumerate(VIEWS):
    reference = Image.open(ROOT / "References" / f"Zoth Unarmored Body Study - {view.title()} 02.png").convert("RGB")
    images = [
        reference,
        Image.open(HERE / f"neutral-{view}.png").convert("RGB"),
        Image.open(HERE / f"posed-{view}.png").convert("RGB"),
    ]
    y = 42+row*(height+gap)
    for col, im in enumerate(images):
        x = margin+col*(width+gap)
        board.paste(im.resize((width, height), Image.Resampling.LANCZOS), (x, y))
    draw.rounded_rectangle((margin+5, y+5, margin+68, y+28), 3, fill="#202124")
    draw.text((margin+10, y+4), view.title(), font=label, fill="#f4f4f4")

    overlay = reference.copy()
    ink = ImageDraw.Draw(overlay)
    for mark in FIT["stages"]["pose_camera_2"][view]["marks"].values():
        x, y = mark["target"]
        u, v = mark["projected"]
        ink.line((x, y, u, v), fill="#ffffff", width=2)
        ink.ellipse((x-4, y-4, x+4, y+4), fill="#f7b550", outline="#212121")
        ink.ellipse((u-4, v-4, u+4, v+4), fill="#5befff", outline="#212121")
    ink.rectangle((0, 0, 262, 30), fill="#202124")
    ink.text((9, 3), "Reference", font=label, fill="#f7b550")
    ink.text((100, 3), "Projected MPFB landmarks", font=label, fill="#5befff")
    overlay.save(HERE / f"landmarks-{view}.png")

board.save(HERE / "pose-comparison.jpg", quality=94)
