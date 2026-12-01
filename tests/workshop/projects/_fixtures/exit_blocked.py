"""
Fixture (meant to FAIL): a pocket whose exit is blocked.

An open tray for the test fob, printed back face down with the pocket facing
up. The fob sits on the floor with clearance all round (seated overlap 0),
but the fit test says it slides out through the top end (+Y), and the tray's
top end wall is in the way. check-all must fail the path fit only: seated 0,
path > 0, every other column ok.

Test-only: tests/workshop/projects/_fixtures is skipped by a normal check-all run. No export.
"""

import sys
from pathlib import Path

import cadquery as cq

# partkit is in the template's lib/, in a folder somewhere above this script
sys.path.insert(0, str(next((p / "lib" for p in Path(__file__).resolve().parents
                             if (p / "lib" / "partkit").is_dir()), Path("lib"))))
from partkit import FitTest, Orientation, Part, library  # noqa: E402

DEVICE = "device.test.fob"
FOB = library.get(DEVICE).dims
CLEARANCE = 0.3
FLOOR = 2.0
WALL = 2.0
DEPTH = 10.0                                    # pocket wall height above the floor
POCKET_W = FOB["width"] + 2 * CLEARANCE
POCKET_L = FOB["length"] + 2 * CLEARANCE

tray = (cq.Workplane("XY")
        .box(POCKET_W + 2 * WALL, POCKET_L + 2 * WALL, FLOOR + DEPTH, centered=(True, True, False))
        .cut(cq.Workplane("XY").box(POCKET_W, POCKET_L, DEPTH, centered=(True, True, False))
             .translate((0, 0, FLOOR))))

FIT = FitTest(device=DEVICE,
              at=(0, -FOB["length"] / 2, FLOOR),  # on the floor, centred in the pocket
              path=(0, 1, 0), travel=POCKET_L + 2 * WALL)  # out through the top end wall

PART = Part(name="fixture_exit_blocked", version=1, material="PLA",
            orientation=Orientation.back_face_down(), model=tray, fit=FIT)
