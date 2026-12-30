"""Local image measurements for the studio's upright humanoid reference views."""
import sys
from pathlib import Path

from reference_masks import foreground
import mediapipe as mp
import numpy as np
from PIL import Image

from download_models import MODEL_DIR

VISION = mp.tasks.vision
FACE = {
    "front": {"outer eye · image left": 33, "outer eye · image right": 263,
              "nose wing · image left": 98, "mouth corner · image left": 61,
              "jaw angle · image left": 172, "chin edge · image left": 148},
    "right": {"outer eye": 33, "nose tip": 1, "mouth corner": 61,
              "jaw angle": 172, "chin edge": 152},
}
JOINT = {"shoulder": 11, "elbow": 13, "wrist": 15, "hip": 23, "knee": 25,
         "ankle": 27, "heel": 29, "toe": 31}


def span(mask, y, middle=None):
    xs = np.flatnonzero(mask[y])
    if not xs.size:
        return None
    if middle is None:
        return xs[0], xs[-1]
    intervals = np.split(xs, np.flatnonzero(np.diff(xs) > 1) + 1)
    for run in intervals:
        if run[0] <= middle <= run[-1]:
            return run[0], run[-1]
    return None


def measure(slot, rgb, original, detector):
    view = slot.split("-")[1]
    height, width = rgb.shape[:2]
    scale = np.array(original) / [width, height]
    marks, notes, contour = {}, [], {}
    def put(name, xy, uncertainty=.012):
        if np.isfinite(xy).all() and np.all(np.array(xy) >= 0) and np.all(np.array(xy) < [width,height]):
            marks[name] = [*np.round(np.array(xy) * scale, 2).tolist(), round(max(1, uncertainty * original[1]), 2)]
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = detector.detect(image)
    mask = foreground(rgb)
    if slot.startswith("head"):
        if result.face_landmarks:
            pts = np.array([(p.x*width,p.y*height) for p in result.face_landmarks[0]])
            for name, index in FACE[view].items():
                put(name, pts[index], .025 if "jaw" in name or "chin" in name else .012)
            if view == "front":
                put("skin sample", (pts[50]+pts[101])/2)
        else:
            notes.append("No face detection in this view.")
        if mask is not None:
            top = np.flatnonzero(mask.any(axis=1))[0]
            left, right = span(mask, top)
            contour["crown"] = [float((left+right)*.5*scale[0]),float(top*scale[1])]
            if view == "right" and "nose tip" not in marks:
                # Frontmost point in the central facial band of a tight, right-facing portrait.
                rows = [(span(mask,y)[1],y) for y in range(int(top+.35*(height-top)),int(top+.72*(height-top))) if span(mask,y)]
                if rows:
                    x,y = max(rows)
                    put("nose tip",(x,y),.045)
                    notes.append("Profile alignment uses a silhouette estimate of the nose.")
            anchor = marks.get("nose tip") or marks.get("nose wing · image left")
            if anchor:
                nose_y = anchor[1] / scale[1]
                contour["rows"] = []
                for y in np.linspace(top+(nose_y-top)*.18, min(height-1,top+(nose_y-top)*1.22), 14).astype(int):
                    edges = span(mask,y)
                    if edges:
                        contour["rows"].append([float(y*scale[1]),*[float(x*scale[0]) for x in edges]])
        if view == "right":
            notes.append("Ear canal is available as a manual observation.")
        return marks, contour, notes

    if not result.pose_landmarks:
        return marks, contour, ["No human pose detected. Supply joint observations for this view."]
    lm = result.pose_landmarks[0]
    pts = np.array([(p.x*width,p.y*height) for p in lm])
    # Orientation is known from the named view; verify anatomical side assignment.
    right_index = 1
    if view != "right" and (pts[12,0] < pts[11,0]) != (view == "front"):
        right_index = 0
    if view == "right":
        right_index = int(sum(lm[i+1].visibility for i in JOINT.values()) >=
                          sum(lm[i].visibility for i in JOINT.values()))
    for side, offset in (("R",right_index),("L",1-right_index)):
        if side == "L" and view == "right":
            continue
        for name,index in JOINT.items():
            if (name == "heel" and view == "front") or (name == "toe" and view == "back"):
                continue
            i = index+offset
            if lm[i].visibility >= .35:
                put(name+"."+side,pts[i],.012 + .045*(1-lm[i].visibility))
        finger = (pts[17+offset]+pts[19+offset])/2
        if min(lm[17+offset].visibility,lm[19+offset].visibility) >= .35:
            put("finger."+side,finger,.025)
            put("knuckle."+side,(pts[15+offset]+finger)/2,.025)
    shoulder = (pts[11]+pts[12])/2
    hip = (pts[23]+pts[24])/2
    put("neck",shoulder+(shoulder-hip)*.09,.025)
    if view != "back":
        put("nose",pts[0],.025)
    if mask is None and result.segmentation_masks:
        mask = result.segmentation_masks[0].numpy_view() > .55
    if mask is not None and mask.any():
        ys = np.flatnonzero(mask.any(axis=1))
        top = ys[0]
        put("crown",(np.mean(span(mask,top)),top))
        # Restrict the floor search to the foot region to discount cast shadows.
        foot = pts[[27,28,29,30,31,32],:]
        lo, hi = np.clip([foot[:,0].min()-width*.025,foot[:,0].max()+width*.025],0,width-1).astype(int)
        floor_rows = np.flatnonzero(mask[:,lo:hi+1].any(axis=1))
        if floor_rows.size:
            put("floor",(foot[:,0].mean(),floor_rows[-1]))
        for region,t in (("shoulders",.05),("waist",.69),("hips",1.0)):
            center = shoulder*(1-t)+hip*t
            y = int(np.clip(center[1],0,height-1))
            edges = span(mask,y,None if region=="shoulders" else center[0])
            if edges:
                for edge,x in zip(("left","right"),edges):
                    put(region+" · "+edge+" edge",(x,y),.02)
    return marks, contour, notes


def main(folder, slots):
    report = {"marks":{}, "contours":{}, "notes":{}, "mediapipe":mp.__version__}
    for kind,model,options,cls in (
        ("body","pose_landmarker_full",VISION.PoseLandmarkerOptions,VISION.PoseLandmarker),
        ("head","face_landmarker",VISION.FaceLandmarkerOptions,VISION.FaceLandmarker)):
        views = [s for s in slots if s.startswith(kind+"-")]
        if not views:
            continue
        base = mp.tasks.BaseOptions(model_asset_buffer=(MODEL_DIR/(model+".task")).read_bytes())
        settings = {"output_segmentation_masks":True} if kind == "body" else {}
        with cls.create_from_options(options(base_options=base,**settings)) as detector:
            for slot in views:
                with Image.open(folder/(slot+".png")) as source:
                    original = source.size
                    image = source.convert("RGB")
                    image.thumbnail((1024,1024))
                marks, contour, notes = measure(slot,np.asarray(image),original,detector)
                report["marks"][slot] = marks
                report["contours"][slot] = contour
                report["notes"][slot] = notes
    from workflow import write
    write(folder/"detection-results.json",report)


if __name__ == "__main__":
    main(Path(sys.argv[1]),sys.argv[2:])
