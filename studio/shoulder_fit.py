"""Fit the bilateral neck-to-cap outline on the current MPFB rest body."""
import numpy as np

from check_targets import crossings, normals
from silhouette import MaskView, Silhouette


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def fit_shoulders(folder, rest_points, measure, valid_geometry):
    from fit_macros import body, rig, skin, project, tris, original

    base = skin()[0]
    rest = rest_points()
    pivots = np.array([rig.matrix_world @ rig.data.bones["upperarm01."+side].head_local
                       for side in ("L", "R")])
    center = pivots.mean(axis=0)
    span = float(abs(pivots[0, 0]-pivots[1, 0])/2)
    x, y, z = ((rest-center)/span).T
    u = abs(x)
    # Zoth Stage 4's ridge and cap, expressed about the rest shoulder pivots.
    ridge = smooth((u-.38)/.55)*smooth((1.52-u)/.38)*smooth((z+.53)/.60)*smooth((.88-z)/.25)
    cap = smooth((u-.86)/.32)*smooth((1.80-u)/.32)*np.exp(-((z+.17)/.30)**2)
    trap = smooth((u-.18)/.18)*smooth((1.14-u)/.72)*smooth((z+.20)/.48)*smooth((.95-z)/.26)

    # Preserve the underarm fold inside the upper-arm pivot. The outer
    # deltoid can still expand below the pivot without pushing into the torso.
    axilla_taper = np.maximum(smooth((z+.18)/.42), smooth((u-1.06)/.30))

    # Small head weights extend over the clavicles on MPFB. A hard nonzero
    # cutoff would freeze the inner ridge and crease the deltoid boundary.
    head_group = body.vertex_groups.get("head")
    neck_groups = {group.index for group in body.vertex_groups if group.name.startswith("neck")}
    influence = np.ones(len(rest))
    for vertex in body.data.vertices[:len(rest)]:
        head = sum(g.weight for g in vertex.groups if head_group and g.group == head_group.index)
        neck = sum(g.weight for g in vertex.groups if g.group in neck_groups)
        influence[vertex.index] = (1-smooth((head-.025)/.20))*max(0., 1-neck)

    influence *= axilla_taper

    def shoulder_top(mask, cols, rows):
        # Walk up from inside the torso so detached hair above the shoulder
        # cannot hide the visible neck-to-cap boundary.
        heights = np.arange(mask.shape[0])[:,None]
        return np.max(np.where((heights<=rows) & ~mask[:,cols],heights,-1),axis=0)+1

    renderer = Silhouette(tris)
    profiles = {}
    with np.load(folder/"silhouettes.npz") as masks:
        for view in (("front",) if "body-front" in masks else ("back",)):
            if "body-"+view not in masks:
                continue
            obs = MaskView(masks["body-"+view], [768, 1024], long_edge=1024)
            marks = original[view]
            neck = marks["neck"][0]
            columns = []
            anchors = []
            slopes = []
            for side in ("L", "R"):
                if "shoulder."+side not in marks:
                    continue
                end = marks["shoulder."+side][0]
                cols = np.unique(np.rint((neck+(end-neck)*np.linspace(.36, 1.22, 60))*obs.scale[0]).astype(int))
                cols = cols[(cols >= 0) & (cols < obs.target.shape[1])]
                shoulder_y = marks["shoulder."+side][1]
                anchor = int(np.clip(round((shoulder_y+.15*abs(end-neck))*obs.scale[1]),0,len(obs.target)-1))
                top = shoulder_top(obs.target,cols,anchor)/obs.scale[1]
                cols = cols[(top > shoulder_y-.82*abs(end-neck)) & (top < shoulder_y+.30*abs(end-neck))]
                cols = cols[obs.target[anchor,cols]]
                columns.extend(cols)
                anchors.extend([anchor]*len(cols))
                radii = abs(cols/obs.scale[0]-neck)
                inner = cols[(radii >= .43*abs(end-neck)) & (radii <= .96*abs(end-neck))]
                if len(inner) >= 6:
                    radius = abs(inner/obs.scale[0]-neck)
                    centered = radius-radius.mean()
                    slopes.append((inner, anchor, centered/(centered@centered)))
            if columns:
                profiles[view] = obs, np.array(columns), np.array(anchors), slopes
    if not profiles:
        return {}, {"status":"No observable front or back shoulder contour"}

    def errors(points):
        result = {}
        angles = {}
        for view, (obs, cols, anchors, slopes) in profiles.items():
            model = renderer.render(project(view, points)*obs.scale, obs.target.shape)
            top = shoulder_top(model,cols,anchors)
            target = shoulder_top(obs.target,cols,anchors)
            result[view] = float(np.mean(np.minimum(abs(top-target)/obs.scale[1], 32)))
            angle_errors = []
            for inner, anchor, weights in slopes:
                def angle(mask):
                    top = shoulder_top(mask,inner,anchor)/obs.scale[1]
                    return np.degrees(np.arctan(weights@top))
                angle_errors.append(abs(angle(model)-angle(obs.target)))
            if angle_errors:
                angles[view] = float(np.mean(angle_errors))
        return result, angles

    def objective(contour, angles):
        # Balance vertical placement with the inclination of each visible shoulder.
        return np.mean(list(contour.values())) + (.65*np.mean(list(angles.values())) if angles else 0.)

    def safe(points, ref_normals, hits):
        return (not np.any(np.sum(normals(points, tris)*ref_normals, axis=1)<0)
                and not crossings(points, tris)-hits)

    before, before_angles = errors(base)
    baseline_iou = {v: m[0] for v,m in measure(base).items()}
    posed_normals, rest_normals = normals(base,tris), normals(rest,tris)
    posed_hits, rest_hits = crossings(base,tris), crossings(rest,tris)
    local = np.linalg.inv(np.array(body.matrix_world)[:3,:3])
    vertical = np.zeros_like(rest)
    vertical[:,2] = 1
    outward = np.column_stack((np.sign(x),np.tanh(y/.25),np.zeros_like(x)))
    # The outer shoulder crest needs vertical travel independent of the
    # medial slope. Keep the added volume above the armpit and off the head.
    crest = ridge*smooth((u-.79)/.34)
    bulk = trap[:,None]*(.5*outward+.5*vertical)
    fields = [("Shoulder ridge drop", -ridge[:,None]*vertical, .23),
              ("Trapezius rise", trap[:,None]*vertical, .14),
              ("Deltoid cap", cap[:,None]*outward, .075),
              ("Outer cap height", crest[:,None]*vertical, .15),
              ("Trapezius fullness", bulk, .10)]
    keys = []
    for name, field, limit in fields:
        key = body.shape_key_add(name=name, from_mix=False)
        key.value = 0.
        coords = np.empty((len(key.data),3), dtype=np.float32)
        key.relative_key.data.foreach_get("co", coords.ravel())
        coords[:len(rest)] += (span*limit*field*influence[:,None]) @ local.T
        key.data.foreach_set("co", coords.ravel())
        keys.append(key)
    assert np.max(abs(skin()[0]-base)) < 1e-6
    best = objective(before, before_angles)
    for step in (1., .5, .25, .125, .0625):
        # A ridge drop and inner rise can jointly match a slope even where
        # either move on its own misplaces the whole shoulder.
        for group in ([keys[0],keys[1]], [keys[0],keys[3]], [keys[0],keys[4]], *([key] for key in keys)):
            start = chosen = np.array([key.value for key in group])
            for values in (start-step,start+step):
                if np.any((values<0) | (values>1)):
                    continue
                for key,value in zip(group,values):
                    key.value = float(value)
                trial = skin()[0]
                err, angles = errors(trial)
                score = objective(err, angles)
                if any(angles[v]>before_angles[v]+.25 for v in angles):
                    continue
                if score >= best-.005 or any(err[v]>before[v]+.5 for v in err):
                    continue
                if any(m[0]<baseline_iou[v]-.002 for v,m in measure(trial).items() if v!="back" or "front" not in baseline_iou):
                    continue
                if not safe(trial,posed_normals,posed_hits):
                    continue
                trial_rest = rest_points()
                if safe(trial_rest,rest_normals,rest_hits) and valid_geometry(trial, trial_rest):
                    chosen, best = values, score
            for key,value in zip(group,chosen):
                key.value = float(value)
    after, after_angles = errors(skin()[0])
    assert abs(objective(after,after_angles)-best) < .001
    values = {k.name:float(k.value) for k in keys}
    fitted_rest = rest_points()
    inactive = (ridge+cap+trap)*influence == 0
    protected_delta = float(np.max(np.linalg.norm((fitted_rest-rest)[inactive],axis=1), initial=0))
    assert protected_delta < 1e-6
    return values, dict(before_px=before, after_px=after, before_angle_error_deg=before_angles,
                        after_angle_error_deg=after_angles, controls=values,
                        max_displacement_scale_m={name:span*limit for name,_,limit in fields},
                        protected_rest_max_delta_m=protected_delta,
                        samples={v:len(cols) for v,(_,cols,_,_) in profiles.items()},
                        metric="Mean absolute top contour error in 768 x 1024 camera pixels, capped at 32 px")


def fit_inner_contours(folder, rest_points, measure, valid_geometry):
    """Fit the medial limb edges without scaling an entire arm or leg."""
    from fit_macros import body,rig,project,skin,tris,original
    from body_evidence import BodyEvidence
    renderer=Silhouette(tris)
    with np.load(folder/"silhouettes.npz") as masks:
        view="front" if "body-front" in masks else "back"
        if "body-"+view not in masks:
            return {}
        obs=MaskView(masks["body-"+view],[768,1024],long_edge=1024)
    evidence=BodyEvidence(obs,original[view],[1,0,0],view)
    base=skin()[0]
    rest=rest_points()
    baseline=measure(base)
    local=np.linalg.inv(np.asarray(body.matrix_world)[:3,:3])
    def errors(points):
        model=renderer.render(project(view,points)*obs.scale,obs.target.shape)
        return evidence.contours(model,False)
    def loss(d,region):
        rows=[m for k,m in d["limbs"].items() if k.startswith(region)]
        if not rows:
            return None
        cost=0.
        for m in rows:
            # Losing a predicted span must not improve the local mean.
            coverage=m["visible"]/m["samples"]
            cost+=coverage*((m["edge_mae"] or 0)+.55*(m["width_mae"] or 0))+(1-coverage)*32
        if region=="shoulder":
            cost+=.055*sum(abs(g["error_px"]) for g in d["gaps"].values())
        return cost/len(rows)
    result={}
    for label,region,start,end,support,limit in [
            ("Inner upper arm","shoulder","upperarm01","lowerarm01","upperarm",.070),
            ("Inner thigh","hip","upperleg01","lowerleg01","upperleg",.045)]:
        initial=loss(errors(skin()[0]),region)
        if initial is None:
            continue
        delta=np.zeros_like(rest)
        for side in ("L","R"):
            def pivot(stem):
                return np.asarray(rig.matrix_world@rig.data.bones[stem+"."+side].head_local)
            a,b=pivot(start),pivot(end)
            length=np.linalg.norm(b-a)
            axis=(b-a)/length
            inward=np.array([-np.sign(a[0]),0.,0.])
            inward-=axis*(axis@inward)
            inward/=max(np.linalg.norm(inward),1e-8)
            t=(rest-a)@axis/length
            radial=(rest-a)@inward/length
            ids={g.index for g in body.vertex_groups if g.name.startswith(support) and g.name.endswith("."+side)}
            weights=np.array([sum(g.weight for g in v.groups if g.group in ids)
                              for v in body.data.vertices[:len(rest)]])
            taper=smooth((t+.02)/.32)*smooth((1.08-t)/.32)
            # The medial arm is already in close contact with the torso at
            # the axilla. Grow the belly below that fold, not into the ribs.
            if region=="shoulder":
                taper*=smooth((t-.28)/.20)
            delta+=(limit*length*weights*taper*smooth((radial+.03)/.14))[:,None]*inward
        if not np.any(delta):
            continue
        key=body.shape_key_add(name=label,from_mix=False)
        key.slider_min=-1.
        coords=np.empty((len(key.data),3),np.float32)
        key.relative_key.data.foreach_get("co",coords.ravel())
        coords[:len(rest)]+=delta@local.T
        key.data.foreach_set("co",coords.ravel())
        best=initial
        chosen=0.
        for step in (.5,.25,.125,.0625):
            for value in (chosen-step,chosen+step):
                if abs(value)>1:
                    continue
                key.value=value
                posed=skin()[0]
                score=loss(errors(posed),region)
                if score>=best-.01:
                    continue
                if any(iou<baseline[v][0]-.002 for v,(iou,_) in measure(posed).items() if v in (view,"right")):
                    continue
                if valid_geometry(posed,rest_points()):
                    best,chosen=score,value
            key.value=chosen
        result[label]=dict(value=chosen,before=initial,after=best,peak_m=float(np.linalg.norm(delta,axis=1).max()))
    return result
