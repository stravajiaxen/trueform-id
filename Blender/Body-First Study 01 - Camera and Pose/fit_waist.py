"""Run the stock waist, abdomen and pelvis fit on the saved torso scene."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).with_name("fit_fixed_region.py")),
               init_globals={"FIT_REGION": "waist"})
