"""Refine all stock regional controls together on the grounded body."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).with_name("fit_fixed_region.py")),
               init_globals={"FIT_REGION": "joint"})
