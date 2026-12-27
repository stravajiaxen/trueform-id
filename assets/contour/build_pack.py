"""MakeHuman skin displacements in decimeters. Positive d faces forward."""
from pathlib import Path
import heapq
import math
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from target_pack import build


def fade(u):
    t = min(1.,max(0.,u))
    return t*t*(3-2*t)


def bell(t,r):
    return math.exp(-.5*(t/r)**2)


def tip_field(path):
    # Follow the folded rim rather than the nearby scalp.
    vertices, graph = [], {}
    for line in path.read_text().splitlines():
        if line.startswith("v "):
            vertices.append(tuple(map(float,line.split()[1:4])))
        elif line.startswith("f "):
            ids = [int(t.split("/")[0])-1 for t in line.split()[1:]]
            for i,j in zip(ids,ids[1:]+ids[:1]):
                graph.setdefault(i,set()).add(j)
                graph.setdefault(j,set()).add(i)
    queue = [(0,i) for i in (5416,5422,12015,12021)]
    field = {}
    while queue:
        r,i = heapq.heappop(queue)
        if i in field or r>.24:
            continue
        field[i] = fade(1-r/.24)
        for j in graph[i]:
            heapq.heappush(queue,(r+math.dist(vertices[i],vertices[j]),j))
    return {vertices[i]:w for i,w in field.items()}


def weights(x,h,d):
    apex = tips.get((x,h,d),0)
    side = math.copysign(1,x)
    x = abs(x)
    chin = fade((6.54-h)/.24)*fade((h-5.97)/.17)*fade((d-.99)/.29)
    breadth = chin*fade(x/.25)*fade((.56-x)/.30)
    ledge = chin*bell(h-6.36,.10)*fade((.44-x)/.25)
    # Carry the underside from the symphysis back toward the mandibular angle.
    jaw = bell(d-1.18,.145)*fade((d-.98)/.16)*fade((6.60-h)/.29)*fade((h-6.07)/.16)
    jaw *= fade((.69-x)/.27)*fade(x/.38)
    ear = max(0,min(1,(x-.36)/.49))*fade((.80-d)/.32)*fade((d+.12)/.38)
    root = ear*bell(h-7.04,.26)
    rim = ear*bell(h-7.16,.155)
    mouth = fade((d-1.32)/.16)*fade((.32-x)/.145)
    upper = mouth*bell(h-6.684,.033)
    bow = mouth*bell(h-6.681,.056)*(bell(x-.072,.041)-.35*bell(x,.031))
    lower = mouth*bell(h-6.545,.041)
    corners = mouth*bell(x-.163,.057)*bell(h-6.62,.058)
    return {
        "Jaw_chin_breadth": (side*.087*breadth,0,0),
        "Jaw_chin_shelf": (0,.023*ledge,.082*ledge),
        "Jaw_body_slope": (side*.035*jaw,-.135*jaw,.068*jaw),
        "Ear_root_pitch": (0,-.086*root,.062*root),
        "Ear_rim_turn": (-side*.062*rim,0,.043*rim),
        "Ear_apex": (0,.069*apex,-.046*apex),
        "Lip_border": (0,.006*upper,.045*upper),
        "Lip_bow": (0,.028*bow,.023*bow),
        "Lip_cushion": (0,-.006*lower,.031*lower),
        "Lip_corner_press": (0,-.24*(h-6.62)*corners,0),
    }


if __name__=="__main__":
    source = Path(sys.argv[1])
    tips = tip_field(source)
    build(source,Path(__file__).resolve().parent,"Contour",weights)
