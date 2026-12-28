"""Small shared producer contract for future optimization scripts.

Call publish(study_dir, manifest) after saving the declared artifacts. It does
not inspect or change results.json, and can be imported from Blender Python.
"""
import json, math, os, tempfile
from pathlib import Path

def validate(manifest):
    version=manifest.get("schema_version")
    if version not in (1,2):
        raise ValueError("schema_version must be 1 or 2")
    states=manifest.get("states")
    if not isinstance(states,dict) or not states:
        raise ValueError("Define at least one explicitly identified state")
    if manifest.get("default_state") not in states:
        raise ValueError("default_state must identify an existing state")
    for name,state in states.items():
        if not isinstance(state,dict) or not isinstance(state.get("renders",{}),dict):
            raise ValueError("Invalid state: "+name)
        if not state.get("label"):
            raise ValueError("State requires a human-readable label: "+name)
    for p in manifest.get("parameters",[]):
        if not isinstance(p.get("name"),str): raise ValueError("Parameter requires name")
        for k in ("initial","optimized","lower","upper"):
            v=p.get(k)
            if v is not None and (not isinstance(v,(int,float)) or not math.isfinite(v)):
                raise ValueError("Invalid numeric parameter field "+k)
    for record in manifest.get("history",[]):
        if not isinstance(record.get("iteration"),int) or not isinstance(record.get("value"),(int,float)) or not math.isfinite(record["value"]):
            raise ValueError("History requires iteration and finite value")
    if version==2:
        roles=manifest.get("state_roles",{})
        if not isinstance(roles,dict) or "initial" not in roles:
            raise ValueError("An initial state role is required")
        if any(state not in states for state in roles.values()):
            raise ValueError("State role references an unknown state")
        ids=[p.get("id") for p in manifest.get("parameters",[])]
        if any(not isinstance(p,str) or not p for p in ids) or len(ids)!=len(set(ids)):
            raise ValueError("Parameter IDs must be unique nonempty strings")
        for state in states.values():
            if "parameters" in state and set(state["parameters"])!=set(ids):
                raise ValueError("State parameter IDs do not match experiment definition")
        if not isinstance(manifest.get("history_file"),str):
            raise ValueError("Version 2 requires a structured history file")
        objective=manifest.get("objective",{})
        if not objective.get("id") or objective.get("direction") not in ("minimize","maximize"):
            raise ValueError("Version 2 requires an objective identity and direction")
    # Reject NaN and Infinity anywhere, including raw component metadata.
    json.dumps(manifest,allow_nan=False)

def publish(folder,manifest,artifact_root=None):
    folder=Path(folder).resolve()
    validate(manifest)
    if not folder.is_dir(): raise ValueError("Study directory must exist")
    root=Path(artifact_root).resolve() if artifact_root else next((p for p in folder.parents if p.name=="Blender"),folder.parent)
    folder.relative_to(root)
    # Require references and declared model artifacts to exist. In-progress states
    # should omit unavailable paths, so they remain honestly discoverable.
    paths=list(manifest.get("references",{}).values())
    paths.extend(manifest.get("diagnostics",{}).values())
    if manifest.get("raw_result"): paths.append(manifest["raw_result"])
    for state in manifest["states"].values():
        paths.extend(state.get("renders",{}).values())
        if state.get("blend"): paths.append(state["blend"])
    if manifest.get("history_file"): paths.append(manifest["history_file"])
    for path in paths:
        if not isinstance(path,str) or Path(path).is_absolute() or not (folder/path).is_file():
            raise ValueError("Declared relative artifact unavailable: "+str(path))
        (folder/path).resolve().relative_to(root)
    target=folder/"inspector.json"
    fd,temp=tempfile.mkstemp(prefix=".inspector-",suffix=".tmp",dir=str(folder))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(manifest,f,indent=2,allow_nan=False);f.write("\n")
        os.replace(temp,target)
    finally:
        if os.path.exists(temp): os.unlink(temp)
    return target
