"""
<Part title>: <one line on what it holds and where>.

How it works
------------
<How the device goes in, what holds it, how it is installed.>

Printing (FDM, no supports)
---------------------------
<Orientation, and why every surface is <= 45 deg / bridge-free.>

Modelling coordinates: wall = XY plane at z = 0, +Z out of the wall, +Y up.

Run:  python workshop/projects/<project>/<part_name>.py -> writes <part_name>.stl and .step
Check: python tools/check_all.py <project>
"""

from pathlib import Path
import sys

import cadquery as cq

# partkit is in the template's lib/, in a folder somewhere above this script
sys.path.insert(0, str(next((p / "lib" for p in Path(__file__).resolve().parents
                             if (p / "lib" / "partkit").is_dir()), Path("lib"))))
from partkit import FitTest, Orientation, Part, export, library, load_profile  # noqa: E402

PART_NAME = "part_name"         # file and Part name (snake_case); the STL is <PART_NAME>[_v<N>].stl
VERSION = 1                    # 1 = first design; bump on each redesign (git keeps the old script)
MATERIAL = "PLA"               # PLA indoors, PETG outdoors or in heat, TPU for flex/grip (workshop/printer.yaml)

# ---------------------------------------------------------------------------
# Device (library/ or workshop/library/devices.yaml; estimated values go on the caliper checklist)
# ---------------------------------------------------------------------------
DEVICE = library.get("device.espressif.esp32_devkitc_38p")   # the device this part holds; swap the id for yours
DEV_W = DEVICE.dims["width"]             # across the device (x); change it in the YAML, not here
DEV_H = DEVICE.dims["length"]            # bottom end to top end as mounted (y)
DEV_D = DEVICE.dims["thickness"]         # back (wall side) to front (z)
DEV_CORNER_R = DEVICE.dims["corner_r"]   # front-view corner radius; the pocket corners follow it
# Windows and cutouts: DEVICE.feature("led") etc. give positions in the device frame.

# ---------------------------------------------------------------------------
# Fit (printer profile, per material)
# ---------------------------------------------------------------------------
FIT = load_profile().fit(MATERIAL, "slide")   # fit type: "slide", "trapped" or "cradle" (see workshop/reference/fit-and-clearance.md)
CLEARANCE = FIT.clearance      # gap per side; lower in 0.1 steps for a tighter fit
DEPTH_CLEARANCE = FIT.depth_clearance   # extra pocket depth beyond DEV_D; raise if the device stands proud

# ---------------------------------------------------------------------------
# Body
# ---------------------------------------------------------------------------
WALL = 2.5                     # side wall around the pocket; >= the material's min_wall
BACK = 4.5                     # back plate under the device; holds the countersinks, thicker = stiffer
HEAD_RECESS = 0.5              # screw head sits this far below the back plate's surface
CUT_OVERSHOOT = 1.0            # cuts run this far past the faces they open (clean through)
FIT_TRAVEL_MARGIN = 1.0        # the fit test lifts the device this far past fully out

# ---------------------------------------------------------------------------
# Screws (library/hardware.yaml, or your own in workshop/library/hardware.yaml)
# ---------------------------------------------------------------------------
SCREW = library.get("screw.wood.10")   # the screw; its cutter makes the hole (sizes in the YAML)
SCREW_INSET = 4.0              # pocket end to the nearest countersink edge; keeps the heads in the pocket floor

# ---------------------------------------------------------------------------
# Derived sizes
# ---------------------------------------------------------------------------
POCKET_W = DEV_W + 2 * CLEARANCE     # pocket = device + clearance
POCKET_H = DEV_H + 2 * CLEARANCE
POCKET_D = DEV_D + DEPTH_CLEARANCE
BODY_W = POCKET_W + 2 * WALL         # body = pocket + walls
BODY_H = POCKET_H + 2 * WALL
BODY_D = BACK + POCKET_D
SCREW_SPACING = POCKET_H - SCREW.dims["csk_d"] - 2 * SCREW_INSET   # screw centres along y

# Print orientation: back on the bed (open pocket faces up).
ORIENTATION = Orientation.back_face_down()


def build_part():
    body = (
        cq.Workplane("XY")
        .box(BODY_W, BODY_H, BODY_D, centered=(True, True, False))
        .edges("|Z")
        .fillet(DEV_CORNER_R + CLEARANCE + WALL)
    )
    pocket = (
        cq.Workplane("XY", origin=(0, 0, BACK))
        .sketch().rect(POCKET_W, POCKET_H).vertices().fillet(DEV_CORNER_R + CLEARANCE).finalize()
        .extrude(POCKET_D + CUT_OVERSHOOT)
    )
    body = body.cut(pocket)
    cuts = [SCREW.cutter(at=(0, y, BACK - HEAD_RECESS), axis=(0, 0, -1), orientation=ORIENTATION,
                         depth=BACK + CUT_OVERSHOOT, bore=HEAD_RECESS + CUT_OVERSHOOT)
            for y in (-SCREW_SPACING / 2, SCREW_SPACING / 2)]
    for c in cuts:
        body = body.cut(c.shape)
    return body, cuts


part, CUTS = build_part()

PART = Part(
    name=PART_NAME, version=VERSION, material=MATERIAL, orientation=ORIENTATION,
    model=part, cuts=CUTS,
    # The device sits on the back plate and lifts straight out (+Z).
    fit=FitTest(device=DEVICE.id, at=(0, -DEV_H / 2, BACK), path=(0, 0, 1), travel=DEV_D + FIT_TRAVEL_MARGIN),
)
print_part = PART.print_shape()

if __name__ == "__main__":
    stl, step = export(PART, Path(__file__).resolve().parent)
    print(f"Overall: {BODY_W:.1f} x {BODY_H:.1f} x {BODY_D:.1f} mm")
    print(f"Wrote {stl.name} and {step.name}")
