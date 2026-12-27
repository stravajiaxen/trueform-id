from pathlib import Path
import json
import numpy as np
from PIL import Image

import sys
study = Path(__file__).resolve().parent
native = "--native" in sys.argv
folder = study.parent/"Native Fit" if native else study
previous = study if native else study.parent/"Surface Fit"
data = json.loads((folder/"results.json").read_text())
trace = json.loads((study/"profile.json").read_text())
x,y = np.array(trace["jaw"]).T
jaw = np.array(data["contours"]["jaw"]["target"])
# Compare to the nearest segment, including the almost-horizontal lower edge.
points = np.column_stack((x,y))
edges = np.diff(points,axis=0)
offsets = jaw[:,None,:]-points[:-1]
u = np.clip((offsets*edges).sum(axis=2)/(edges*edges).sum(axis=1),0,1)
distance = np.linalg.norm(offsets-u[:,:,None]*edges,axis=2).min(axis=1)
print("maximum radial resampling deviation from jaw polyline",max(distance))
assert max(distance)<1
for path,key in [(previous,"previous"),(folder,"fitted")]:
    alpha = np.array(Image.open(path/"side.png").getchannel("A"))
    assert alpha.shape == (1170,1002)
    diff = []
    for x,y in data["contours"]["nose"][key]:
        row = alpha[int(y)*2-1:int(y)*2+1].mean(axis=0)
        edge = (np.flatnonzero(row>=128)[-1]+1)/2
        diff.append(abs(edge-x))
    print(key,"mean and maximum nose discrepancy against rendered alpha",np.mean(diff),max(diff))
    assert np.mean(diff)<.6 and max(diff)<2
