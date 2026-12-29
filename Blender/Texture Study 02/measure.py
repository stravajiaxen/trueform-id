from pathlib import Path
import numpy as np
from PIL import Image
d=Path(__file__).resolve().parent
prev=d.parent/'Texture Study 01'
art=d.parent/'Commanding Alignment'
refs=d.parents[1]/'References'
regions={'front':[(202,111,286,158),(175,223,211,251),(300,223,332,251),(218,271,290,295)],'Front body':[(300,198,467,247),(328,299,437,412),(206,349,237,428),(283,659,335,769)]}
def measure():
    for name,boxes in regions.items():
        for path in [art/'Reference - front.png' if name=='front' else refs/'Zoth Unarmored Body Study - Front 02.png',prev/(name+'.png'),d/'Balanced'/(name+'.png'),d/'Warm'/(name+'.png'),d/'Strong'/(name+'.png')]:
            if not path.exists(): continue
            im=Image.open(path).convert('RGB')
            a=np.array([np.median(np.asarray(im.crop(box)),axis=(0,1)) for box in boxes])
            print(path.parent.name,name,a.tolist(),a.mean(0))
if __name__=='__main__':measure()


