"""Build a portable ZIP offline from trusted local MPFB authoring files."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

from inputs import SLOTS, DETAIL, PACK, fields, traits, unpack, validate, validate_pack
from workflow import BLENDER, SITE

def package(args):
    with tempfile.TemporaryDirectory() as temp:
        source=Path(temp)/"source"
        source.mkdir()
        info,marks=unpack(source,args.inputs.read_bytes())
        if args.settings:
            overrides=json.loads(args.settings.read_text(encoding="utf8"))
            info["features"]=overrides.get("features",traits(info))
            for view,entries in overrides.get("marks",{}).items():
                marks.setdefault(view,{}).update(entries)
        info["use_saved"]=True
        validate(source,marks)
        features=traits(info)
        for slot in SLOTS:
            if not slot.startswith("armor"):
                missing=set(fields(slot,True,features))-set(marks.get(slot,{}))
                if missing:
                    raise ValueError(f"Missing {slot} points: {sorted(missing)}")
        if any(not (source/name).exists() for name in DETAIL):
            raise ValueError("The input ZIP must include the full body measurements")
        pack=Path(temp)/"refinements"
        command=[BLENDER,"-b","--factory-startup","--disable-autoexec",str(args.approved.resolve()),
                 "--python-exit-code","1","-P",str(SITE/"export_recipe.py"),"--",
                 str(args.baseline.resolve()),str(pack),str(args.groom.resolve()) if args.groom else ""]
        if args.settings:
            command.append(str(args.settings.resolve()))
        subprocess.run(command,check=True)
        validate_pack(pack)
        with zipfile.ZipFile(args.output,"x",zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("character.json",json.dumps(info))
            archive.writestr("marks.json",json.dumps(marks))
            for directory,names in [(source,DETAIL+[slot+".png" for slot in SLOTS]),(pack,PACK)]:
                for name in names:
                    if (directory/name).is_file():
                        archive.write(directory/name,name)
        print("Created",args.output)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("inputs","approved","baseline","output","groom","settings"):
        parser.add_argument("--"+key,type=Path,required=key not in ("groom","settings"))
    package(parser.parse_args())
