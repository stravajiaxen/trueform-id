"""Measurements shared by the image-only solver and its review report."""
import numpy as np


def view_weights(views):
    frontal = [v for v in ("front", "back") if v in views]
    weights = {v: float(v == frontal[0]) for v in frontal}
    if "right" in views:
        weights["right"] = 1.
    return {v: w / sum(weights.values()) for v, w in weights.items()}


def intervals(row):
    indices = np.flatnonzero(row)
    return [(int(group[0]), int(group[-1])) for group in
            np.split(indices, np.flatnonzero(np.diff(indices) > 1) + 1) if len(group)]


def skull(mask, neck_y, scale):
    """Measure the upper cranium, avoiding the ear and beard bands."""
    occupied = np.flatnonzero(mask.any(axis=1))
    if not len(occupied):
        return None
    top = occupied[0]
    height = neck_y * scale[1] - top
    if height < 8:
        return None
    centers, widths, rows = [], [], []
    for fraction in (.18, .27, .36, .45):
        y = int(np.clip(round(top + height * fraction), 0, len(mask)-1))
        runs = intervals(mask[y])
        if len(runs) != 1:
            continue
        left, right = runs[0]
        centers.append((left + right) / (2 * scale[0]))
        widths.append((right-left+1) / scale[0])
        rows.append(y / scale[1])
    if len(set(rows)) < 2:
        return None
    return dict(height=float(height/scale[1]), width=float(np.median(widths)),
                center=float(np.mean(centers)), axis=float(np.degrees(np.arctan(np.polyfit(rows,centers,1)[0]))),
                head_to_stature=float(height/max(1,occupied[-1]-top)))


class BodyEvidence:
    def __init__(self, obs, marks, transform, view='front'):
        self.obs = obs
        self.source_scale = transform[0]
        self.neck_y = marks["neck"][1]
        self.head = skull(obs.target,self.neck_y,obs.scale)
        self.rows = []
        self.gaps = {}
        self.expected = set()
        self.hands = {}
        self.visible_hands=set()
        for side in ("L","R"):
            wrist = marks.get("wrist."+side)
            hand = marks.get("finger."+side)
            if wrist and hand:
                w, h = np.array(wrist[:2]), np.array(hand[:2])
                radius = max(8, np.linalg.norm(h-w)*.45)
                lo = np.maximum(0,np.floor((np.minimum(w,h)-radius)*obs.scale).astype(int))
                hi = np.minimum(obs.target.shape[::-1],np.ceil((np.maximum(w,h)+radius)*obs.scale).astype(int))
                if np.all(hi>lo):
                    self.hands[side] = [*lo.tolist(),*hi.tolist()]
                    left,top=lo
                    right,bottom=hi
                    crop=obs.target[top:bottom,left:right]
                    if .03<crop.mean()<.97:
                        self.visible_hands.add(side)
            for start,end in (("shoulder","elbow"),("elbow","wrist"),("hip","knee"),("knee","ankle")):
                a,b = marks.get(start+"."+side),marks.get(end+"."+side)
                if not a or not b:
                    continue
                arm = start in ("shoulder","elbow")
                # In profile the visible torso envelope is not arm thickness.
                if arm and view == "right":
                    continue
                label = start+"-"+end+"."+side
                self.expected.add(label)
                pa,pb = np.array(a[:2])*obs.scale,np.array(b[:2])*obs.scale
                length = np.linalg.norm(pb-pa)
                if pb[1]-pa[1] < max(5, .45*length):
                    continue
                first,last = np.rint(pa[1]+np.array([.10,.95])*(pb[1]-pa[1])).astype(int)
                mid = int(np.clip(round(marks["neck"][0]*obs.scale[0]),0,obs.target.shape[1]-1))
                split = []
                for y in range(max(first,0),min(last+1,len(obs.target))):
                    x = pa[0]+(pb[0]-pa[0])*(y-pa[1])/(pb[1]-pa[1])
                    runs = intervals(obs.target[y])
                    if start=="shoulder" and len(runs):
                        split.append((y,self.separated(runs,mid,x>mid)))
                    for left,right in runs:
                        if left-1<=x<=right+1 and right-left+1<.82*length:
                            # A span crossing the torso midline is not a single arm.
                            if arm and left<=mid<=right:
                                continue
                            self.rows.append((label,y,left,right,.82*length))
                            break
                if split and self.first_gap(split) is not None:
                    self.gaps[side]=(mid,pa[0]>mid,split,self.first_gap(split))
        self.groups={}
        for i,(label,*_) in enumerate(self.rows):
            self.groups.setdefault(label,[]).append(i)
        if self.rows:
            self.y,self.left,self.right,self.limit=np.array([r[1:] for r in self.rows]).T
            self.y=self.y.astype(int)
        self.unit=obs.scale[0]*self.source_scale

    @staticmethod
    def separated(runs,mid,right):
        return any(a>mid if right else b<mid for a,b in runs if b-a>=2) and any(a<=mid<=b for a,b in runs)

    @staticmethod
    def first_gap(split):
        return next((y for (y,a),(_,b) in zip(split,split[1:]) if a and b),None)

    def contours(self,pred,details):
        # Find adjacent occupied runs in all scanlines at once. A merged or
        # missing prediction must cost something even if it yields no width.
        h,w=pred.shape
        yy,xx=np.nonzero(np.diff(np.pad(pred,((0,0),(1,1))),axis=1))
        starts,ends=xx[::2],xx[1::2]-1
        lines=yy[::2]
        px=self.unit
        gap={}
        for side,(mid,right,split,target) in self.gaps.items():
            rows=np.arange(split[0][0],split[-1][0]+1)
            exposed=starts>mid if right else ends<mid
            present=np.bincount(lines[exposed & (ends-starts>=2)],minlength=h)>0
            visible=present[rows]&pred[rows,mid]
            hits=np.flatnonzero(visible[:-1]&visible[1:])
            actual=int(rows[hits[0]]) if hits.size else None
            gap[side]=dict(reference_grid=target,model_grid=actual,
                           error_px=((actual if actual is not None else rows[-1]+1)-target)/
                                    (self.obs.scale[1]*self.source_scale))
        result=dict(gaps=gap,limbs={},width_error_px=None,center_error_px=None,contour_cost=0.)
        if details:
            result.update(rows=[],hand_crops_grid=self.hands,grid=list(pred.shape[::-1]))
        if not self.rows:
            return result
        y=self.y
        centers=(self.left+self.right)*.5
        if len(starts):
            # Search by row then midpoint. Do not let an adjacent row win.
            stride=2*w
            keys=lines*stride+(starts+ends)*.5
            goal=y*stride+centers
            hi=np.searchsorted(keys,goal)
            lo=np.maximum(0,hi-1)
            hi=np.minimum(len(keys)-1,hi)
            ix=np.where(abs(keys[lo]-goal)<abs(keys[hi]-goal),lo,hi)
            valid=(lines[ix]==y)&(ends[ix]-starts[ix]+1<self.limit)&(abs(keys[ix]-goal)<self.limit*.65)
            dl,dr=starts[ix]-self.left,ends[ix]-self.right
        else:
            valid=np.zeros(len(y),bool)
            dl=dr=np.zeros(len(y))
        center=(dl+dr)*.5
        width=dr-dl
        costs=[]
        penalty=.45*abs(width)+.25*abs(center)+.30*(abs(dl)+abs(dr))*.5
        edge=(abs(dl)+abs(dr))*.5
        for label,ids in self.groups.items():
            ids=np.asarray(ids)
            good=ids[valid[ids]]
            mae=lambda a:float(np.mean(abs(a[good]))/px) if len(good) else None
            result["limbs"][label]=dict(samples=len(ids),visible=len(good),width_mae=mae(width),
                center_mae=mae(center),edge_mae=mae(edge),
                width_bias=float(np.mean(width[good])/px) if len(good) else None)
            costs.append(float(np.mean(np.where(valid[ids],np.minimum(penalty[ids],9),10))))
        for key,errors in [("center",center),("width",width)]:
            if valid.any():
                result[key+"_error_px"]=float(np.mean(abs(errors[valid]))/px)
        result["contour_cost"]=float(np.mean(costs)/self.obs.scale[0])
        if details:
            result["rows"]=[dict(limb=self.rows[i][0],y_grid=int(y[i]),left_px=float(dl[i]/px),
                right_px=float(dr[i]/px),center_px=float(center[i]/px),width_px=float(width[i]/px))
                for i in np.flatnonzero(valid)]
        return result

    def measure(self, pred, neck_y, details=False):
        head = skull(pred,neck_y,self.obs.scale)
        result = dict(head=head, reference_head=self.head, hands={})
        if head and self.head:
            result["head_error"] = {k:head[k]-self.head[k] for k in head}
        for side,(x,y,r,b) in self.hands.items():
            if side not in self.visible_hands:
                continue
            a,c = self.obs.target[y:b,x:r],pred[y:b,x:r]
            result["hands"][side] = np.count_nonzero(a&c)/max(1,np.count_nonzero(a|c))
        result.update(self.contours(pred,details))
        return result

def regional_review(info, weights, evidence):
    """Review each observed segment independently in calibrated camera pixels."""
    problems=[]
    for v,m in info.items():
        if not weights[v]:
            continue
        d=m["directional"]
        ev=evidence[v]
        pixel=1/ev.obs.scale[0]
        for label in sorted(ev.expected-d["limbs"].keys()):
            problems.append(f"{v} {label} unobservable")
        for label,overlap in m.get("regions",{}).items():
            if overlap<.80:
                problems.append(f"{v} {label} overlap")
        for side,overlap in d.get("hands",{}).items():
            if overlap<.70:
                problems.append(f"{v} hand {side} overlap")
        for label,stats in d["limbs"].items():
            if stats["samples"]<4 or stats["visible"]<.8*stats["samples"]:
                problems.append(f"{v} {label} visibility")
                continue
            for key in ("width","center","edge"):
                if stats[key+"_mae"]*ev.source_scale>2*pixel:
                    problems.append(f"{v} {label} {key}")
        for side,g in d["gaps"].items():
            if g["model_grid"] is None or abs(g["error_px"])*ev.source_scale>4*pixel:
                problems.append(f"{v} underarm gap {side}")
    return problems
