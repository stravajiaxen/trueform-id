from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_targets import test
test(bpy.context.active_object, Path(__file__).with_name("MakeOrc-Mandible.zip"))
