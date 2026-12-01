"""
Fixture (meant to WARN, not fail): a part larger than the MK3 bed.

A 300 x 20 x 5 mm bar, longer than the 250 mm bed either way round.
check-all must warn on bed size and pass everything else.

Test-only: tests/workshop/projects/_fixtures is skipped by a normal check-all run. No export.
"""

import sys
from pathlib import Path

import cadquery as cq

# partkit is in the template's lib/, in a folder somewhere above this script
sys.path.insert(0, str(next((p / "lib" for p in Path(__file__).resolve().parents
                             if (p / "lib" / "partkit").is_dir()), Path("lib"))))
from partkit import Orientation, Part  # noqa: E402

bar = cq.Workplane("XY").box(300, 20, 5, centered=(True, True, False))

PART = Part(name="fixture_oversize", version=1, material="PLA",
            orientation=Orientation.back_face_down(), model=bar)
