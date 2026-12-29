"""Publish the armor comparison to the local Inspector."""
from pathlib import Path
import sys
import json

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parents[1]))
from inspector.manifest import publish

parent = folder.parent / "Texture Study 02"
source = json.loads((parent / "inspector.json").read_text())
views = ["Front", "Right", "Back"]
prefix = "../Texture Study 02/Fitted/"
refs = {v.lower(): prefix + v + " body.png" for v in views}
publish(folder, dict(
    schema_version=1, scope="body", name="Zoth | Armor Study 01",
    description="Compare the approved body with the default Jupiter7 kit.",
    algorithm="MPFB clothing fit and rig transfer", status="Prototype review",
    landmark_grid=source["landmark_grid"], references=refs,
    model_cameras=source["model_cameras"], default_state="fit",
    states=dict(
        fit=dict(label="Default armor", blend="Default armor.blend",
                 renders={v.lower(): v + ".png" for v in views}),
        original=dict(label="Approved unarmored", blend=prefix + "Zoth - Olive.blend",
                      renders=refs)),
    diagnostics={"STL preview": "Prototype.png"},
    notes=["Check cuffs, boots and upper arms. The STL uses a solid beard and base."]))
