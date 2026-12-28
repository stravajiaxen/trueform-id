"""Run the stock upper-torso fit on the saved grounded segment scene."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).with_name("fit_fixed_region.py")),
               init_globals={"FIT_REGION": "torso"})
