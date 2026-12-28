"""Run the stock upper-arm and forearm fit on the saved waist and pelvis scene."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).with_name("fit_fixed_region.py")),
               init_globals={"FIT_REGION": "arm"})
