"""
Fixture (meant to FAIL): a flat ceiling with no declared bridge layers.

A 30 x 20 x 15 mm block on its back face with a 10 x 5 mm tunnel along X.
The tunnel roof is a flat ceiling 8 mm up, and no BridgeLayer declares it,
so check-all must fail the ceilings column and nothing else.

Test-only: tests/workshop/projects/_fixtures is skipped by a normal check-all run. No export.
"""

import sys
from pathlib import Path

import cadquery as cq

# partkit is in the template's lib/, in a folder somewhere above this script
sys.path.insert(0, str(next((p / "lib" for p in Path(__file__).resolve().parents
                             if (p / "lib" / "partkit").is_dir()), Path("lib"))))
from partkit import Orientation, Part  # noqa: E402

block = (cq.Workplane("XY").box(30, 20, 15, centered=(True, True, False))
         .cut(cq.Workplane("XY").box(40, 10, 5, centered=(True, True, False)).translate((0, 0, 3))))

PART = Part(name="fixture_ceiling", version=1, material="PLA",
            orientation=Orientation.back_face_down(), model=block)
