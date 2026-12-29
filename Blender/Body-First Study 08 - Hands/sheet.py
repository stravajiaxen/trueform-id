from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
h=Path(__file__).resolve().parent
root=h.parents[1]
crops=[('front',160),('right',340),('back',500),('front',500),('back',160)]
def grid():
    sheet=Image.new('RGB',(5*300,580),'white')
    for i,(view,x) in enumerate(crops):
        im=Image.open(root/f'References/Zoth Unarmored Body Study - {view.title()} 02.png').resize((768,1024)).crop((x,420,x+100,610)).resize((300,570)).convert('RGB')
        dr=ImageDraw.Draw(im,'RGBA')
        for y in range(430,610,10):
            t=3*(y-420)
            dr.line((0,t,300,t),fill=(0,180,250,110))
            dr.text((0,t),str(y),'black')
        for u in range(0,100,10):
            dr.line((3*u,0,3*u,570),fill=(50,90,250,90))
            dr.text((3*u,0),str(u+x),'black')
        sheet.paste(im,(i*300,0))
    sheet.save(h/'grid.png')
if __name__=='__main__':grid()

def comparison():
    data=json.loads((h/'measurements.json').read_text())
    sheet=Image.new('RGB',(1016,1340),'#17232e')
    dr=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('arialbd.ttf',21)
    for i,title in enumerate(['Reference','A   Original','B   Uniform','C   Regional']):
        dr.text((i*254+10,10),title,font=font,fill='#83e3ca' if i==3 else '#edf3fa')
    for j,(v,x) in enumerate([('front',150),('right',330),('back',495)]):
        im=Image.open(root/f'References/Zoth Unarmored Body Study - {v.title()} 02.png').resize((768,1024)).crop((x,410,x+125,625)).resize((250,430))
        sheet.paste(im,(2,40+433*j))
        for i,tag in enumerate('ABC'):
            sheet.paste(Image.open(h/(tag+'-'+v+'.png')),(256+254*i,40+433*j))
    sheet.save(h/'Hands.jpg',quality=94)
    for tag in 'ABC':
        views=data[tag]['views']
        print(tag,[(v,round(s['mae'],2),round(s['tip_error'],2)) for v,s in views.items()])
        print('mean',sum(s['mae'] for s in views.values())/5,'edge',sum(s['edge_mae'] for s in views.values())/5)
if __name__=='__main__':comparison()
