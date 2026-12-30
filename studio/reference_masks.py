"""Extract the foreground before normalizing the studio's body views."""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from workflow import read, write


def foreground(rgb):
    """Estimate the backdrop from both borders of each row."""
    border = max(2, rgb.shape[1] // 50)
    edges = np.concatenate((rgb[:, :border], rgb[:, -border:]), axis=1)
    background = np.median(edges, axis=1, keepdims=True)
    distance = np.linalg.norm(rgb - background, axis=2)
    limit = max(24, np.percentile(np.linalg.norm(edges - background, axis=2), 90) * 2)
    mask = cv2.medianBlur((distance > limit).astype("uint8"), 5)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    if count < 2:
        return None
    mask = labels == (1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return mask if .025 < mask.mean() < .92 else None


def main(folder):
    transforms = read(folder/"appearance.json").get("body_image_transforms",{})
    masks, omitted = {}, []
    for slot in ("body-front","body-right","body-back","head-front","head-right"):
        kind, view = slot.split("-")
        mapped = kind=="body" and view in transforms
        source = folder/(f"original-{view}.png" if mapped else slot+".png")
        with Image.open(source) as im:
            size = im.size
            im.thumbnail((1280,1280))
            mask = foreground(np.asarray(im.convert("RGB")))
        if mask is None:
            omitted.append(slot)
            continue
        mask = mask.astype("uint8")
        if mapped:
            scale, dx, dy = transforms[view]
            mat = np.array([[scale*size[0]/mask.shape[1],0,dx],[0,scale*size[1]/mask.shape[0],dy]])
            mask = cv2.warpAffine(mask, mat, (768,1024), flags=cv2.INTER_NEAREST)
        masks[slot] = mask
    if masks:
        np.savez_compressed(folder/"silhouettes.npz",**masks)
    write(folder/"mask-results.json",{"method":"Row-wise border color threshold and largest component",
                                      "views":list(masks),"omitted":omitted})

if __name__=="__main__":
    main(Path(sys.argv[1]))
