"""
Fixture (meant to FAIL): a part floating above the bed.

A plain 20 x 20 x 5 mm block whose orientation declares the wrong back-face
datum, which lifts it 1 mm, so its bottom sits at z = 1. check-all must fail
the on-bed column and nothing else.

Test-only: tests/workshop/projects/_fixtures is skipped by a normal check-all run. No export.
"""

import sys
from pathlib import Path

import cadquery as cq

# partkit is in the template's lib/, in a folder somewhere above this script
sys.path.insert(0, str(next((p / "lib" for p in Path(__file__).resolve().parents
                             if (p / "lib" / "partkit").is_dir()), Path("lib"))))
from partkit import Orientation, Part  # noqa: E402

block = cq.Workplane("XY").box(20, 20, 5, centered=(True, True, False))

PART = Part(name="fixture_floating", version=1, material="PLA",
            orientation=Orientation.back_face_down(back_z=-1.0),  # the back is at z = 0: lifts 1 mm
            model=block)
