from pathlib import Path
import csv
from PIL import Image, ImageDraw

folder = Path(__file__).resolve().parent
# Coordinates are hand-picked in the crop and the original Blender render.
marks = [
    ("Crown", (255, 5), (247, 54), True),
    ("Near eye center", (276, 228), (269, 214), True),
    ("Nose tip", (373, 267), (337, 246), True),
    ("Near outer eye corner", (242, 220), (228, 210), False),
    ("Far eye center", (416, 240), (359, 210), False),
    ("Near ear tip", (52, 96), (44, 147), False),
    ("Near ear lower root", (147, 244), (151, 243), False),
    ("Far ear tip", (448, 128), (420, 124), False),
    ("Near tusk tip", (291, 289), (245, 238), False),
    ("Near tusk visible base", (278, 374), (269, 321), False),
    ("Far tusk tip", (439, 302), (397, 231), False),
    ("Mouth seam center", (351, 336), (324, 292), False),
    ("Chin above beard", (352, 398), (326, 346), False),
    ("Beard silhouette bottom", (366, 518), (313, 396), False),
]

anchors = [(ref, model) for _, ref, model, anchor in marks if anchor]
ref_center = tuple(sum(pair[0][axis] for pair in anchors)/len(anchors) for axis in range(2))
model_center = tuple(sum(pair[1][axis] for pair in anchors)/len(anchors) for axis in range(2))
denom = sum((model[axis]-model_center[axis])**2 for _, model in anchors for axis in range(2))
scale = sum((ref[axis]-ref_center[axis])*(model[axis]-model_center[axis])
            for ref, model in anchors for axis in range(2))/denom
tx, ty = (ref_center[axis]-scale*model_center[axis] for axis in range(2))

reference = Image.open(folder/'Commanding crop.png').convert('RGBA')
render = Image.open(folder/'Opposite-angle render.png').convert('RGBA')
aligned = render.transform(reference.size, Image.Transform.AFFINE,
                           (1/scale, 0, -tx/scale, 0, 1/scale, -ty/scale),
                           resample=Image.Resampling.BICUBIC)
aligned.save(folder/'Aligned render.png')
ghost = aligned.copy()
ghost.putalpha(ghost.getchannel('A').point(lambda opacity: opacity*.50))
Image.alpha_composite(reference, ghost).save(folder/'Commanding overlay.png')

with (folder/'Landmarks.csv').open('w', newline='', encoding='utf-8') as out:
    writer = csv.writer(out)
    writer.writerow(['landmark', 'reference_x', 'reference_y', 'render_x', 'render_y',
                     'aligned_x', 'aligned_y', 'delta_x', 'delta_y', 'used_for_alignment'])
    drawing = Image.new('RGB', (reference.width, reference.height))
    drawing.paste(reference)
    draw = ImageDraw.Draw(drawing)
    for index, (label, (rx,ry), (mx,my), anchor) in enumerate(marks, 1):
        ax, ay = round(scale*mx+tx, 2), round(scale*my+ty, 2)
        writer.writerow([label,rx,ry,mx,my,ax,ay,round(ax-rx,2),round(ay-ry,2),anchor])
        draw.line((rx,ry,ax,ay), fill='#f1e6b3', width=1)
        for x,y,color in [(rx,ry,'#ffe077'),(ax,ay,'#59e9ff')]:
            draw.ellipse((x-4,y-4,x+4,y+4),fill=color,outline='black')
        draw.text((rx+6,ry+3),str(index),fill='#fff2bb',stroke_width=2,stroke_fill='black')

drawing.save(folder/'Landmark comparison.png')
(folder/'Alignment.txt').write_text(
    f'Source crop in sheet pixels: left 28, top 483, right 195, bottom 678. Enlarged 3x.\n'
    f'Coordinates start at the upper left. Uniform render scale: {scale:.6f}.\n'
    f'Translation in crop pixels: x {tx:.4f}, y {ty:.4f}.\n'
    'Yellow dots mark reference targets. Cyan dots mark aligned sculpt landmarks.\n'
    'Three manually selected anchors determine scale and translation. Other points are visual checks.\n',
    encoding='utf-8')
print(f'Scale {scale:.4f}. Translation {tx:.2f}, {ty:.2f}.')
