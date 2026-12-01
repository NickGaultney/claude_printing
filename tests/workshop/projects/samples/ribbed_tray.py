"""
Sample (must PASS): a tray whose crush ribs press into the device, declared
as allowed overlap.

An open tray for the test fob, printed back face down with the pocket facing
up. The pocket has the profile's "trapped" clearance all round, and one
crush rib on each long wall stands `crush_rib` proud of it (more than the
clearance), so each rib presses into the fob. The ribs are declared as
AllowedOverlap, so the fit passes and reports the rib volume as allowed. The
selftest empties the declared list in a temp copy and expects the fit to
fail by that volume.

Test-only. No export.
"""

import sys
from pathlib import Path

import cadquery as cq

# partkit is in the template's lib/, in a folder somewhere above this script
sys.path.insert(0, str(next((p / "lib" for p in Path(__file__).resolve().parents
                             if (p / "lib" / "partkit").is_dir()), Path("lib"))))
from partkit import AllowedOverlap, FitTest, Orientation, Part, library, load_profile  # noqa: E402

DEVICE = "device.test.fob"
FOB = library.get(DEVICE).dims
MATERIAL = "PLA"
FIT = load_profile().fit(MATERIAL, "trapped")
CLEARANCE = FIT.clearance            # per side
CRUSH_RIB = FIT.crush_rib            # how far each rib stands proud of the pocket wall
RIB_W = FIT.crush_rib_width
RIB_STOP = 1.0                       # ribs stop this far short of the entry face
FLOOR = 2.0
WALL = 2.5

POCKET_W = FOB["width"] + 2 * CLEARANCE
POCKET_L = FOB["length"] + 2 * CLEARANCE
POCKET_D = FOB["thickness"] + FIT.depth_clearance

tray = (cq.Workplane("XY")
        .box(POCKET_W + 2 * WALL, POCKET_L + 2 * WALL, FLOOR + POCKET_D, centered=(True, True, False))
        .cut(cq.Workplane("XY").box(POCKET_W, POCKET_L, POCKET_D + 1, centered=(True, True, False))
             .translate((0, 0, FLOOR))))

RIBS = []
for side in (-1, 1):
    lo = (side * (POCKET_W / 2 - CRUSH_RIB), -RIB_W / 2, FLOOR)
    hi = (side * POCKET_W / 2, RIB_W / 2, FLOOR + POCKET_D - RIB_STOP)
    rib = cq.Workplane("XY").box(*(abs(b - a) for a, b in zip(lo, hi)), centered=False) \
        .translate(tuple(min(a, b) for a, b in zip(lo, hi)))
    tray = tray.union(rib)
    RIBS.append(AllowedOverlap.box(lo, hi, note="crush rib"))

PART = Part(name="sample_ribbed", version=1, material=MATERIAL,
            orientation=Orientation.back_face_down(), model=tray,
            fit=FitTest(device=DEVICE, at=(0, -FOB["length"] / 2, FLOOR), path=(0, 0, 1),
                        travel=POCKET_D + 1, allowed_overlap=RIBS))
