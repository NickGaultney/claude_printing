"""
Fixture (meant to FAIL): a 60 deg sloped overhang.

A wall standing on the bed whose upper part leans out over a slope 60 deg
from vertical (30 deg from horizontal), past the 45 deg limit. The slope is
not flat, so check-all must fail the overhang column and nothing else.

Test-only: tests/workshop/projects/_fixtures is skipped by a normal check-all run. No export.
"""

import math
import sys
from pathlib import Path

import cadquery as cq

# partkit is in the template's lib/, in a folder somewhere above this script
sys.path.insert(0, str(next((p / "lib" for p in Path(__file__).resolve().parents
                             if (p / "lib" / "partkit").is_dir()), Path("lib"))))
from partkit import Orientation, Part  # noqa: E402

ANGLE_FROM_VERTICAL = 60
RUN = 10                                                  # horizontal reach of the overhang
RISE = RUN / math.tan(math.radians(ANGLE_FROM_VERTICAL))  # 5.77 mm

# Profile in model X/Z (z = height off the bed when back face down), 20 mm deep in Y.
PROFILE = [(0, 0), (10, 0), (10, 5), (10 + RUN, 5 + RISE), (10 + RUN, 15), (0, 15)]
wall = cq.Workplane("XZ").polyline(PROFILE).close().extrude(-20)

PART = Part(name="fixture_overhang", version=1, material="PLA",
            orientation=Orientation.back_face_down(), model=wall)
