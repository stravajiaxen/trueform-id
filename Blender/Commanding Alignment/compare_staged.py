from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

folder=Path('Blender/Commanding Alignment')
def make_comparison():
    ref=Image.open(folder/'Commanding crop.png').convert('RGBA')
    base=Image.open(folder/'Aligned render.png').convert('RGBA')
    fit=Image.open(folder/'Staged fit render.png').convert('RGBA')
    width,height=ref.size
    canvas=Image.new('RGB',(width*3,height+36),'#23262c')
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    for index,(label,img) in enumerate([
        ('Commanding reference',ref),('Original alignment',base),('Staged fit',fit)
    ]):
        offset=index*width
        draw.text((offset+12,6),label,font=font,fill='white')
        canvas.paste(img,(offset,36),img)
    canvas.save(folder/'Staged fit comparison.png')
make_comparison()
