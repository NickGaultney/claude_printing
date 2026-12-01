"""
Calibration coupon for your printer (designed for a 0.4 mm nozzle).

Print it once in PLA and once in PETG, measure it with calipers (see
MEASURING.md), and the results replace the estimated clearances in
workshop/printer.yaml. Two parts, printed together on one plate:

    coupon      flat plate, back (wall side) on the bed
    coupon_key  the gauge: one Ø10 peg and one 8 mm slide bar on a tab

Features on the coupon, each with an embossed label on the top face:

    SLIDE  .1-.6   notches from the front edge, 8 mm + 2 x clearance wide
    PEG    .1-.6   through holes, Ø10 + 2 x clearance (clearance per side)
    V3 V5 V8       Ø3 / Ø5 / Ø8 holes printed vertically
    S3 S5 S8       the same holes printed sideways (teardrops) through the
                   back wall; labels on the wall's top face
    CSK            the #6-#10 hole: Ø5 with the Ø10 90 deg countersink
                   (library screw.wood.10)
    TEKS           the Teks #9 hole from the bed side: Ø17 driver
                   counterbore, Ø15 flat seat with 0.15 mm stepped bridge
                   layers, Ø5 shank (library screw.teks.9)

Every hole comes from a library cutter, so it gets the print-orientation
shape automatically (plain, teardrop, or bridge layers). The declared
material is PLA; the same files are printed in PETG for the PETG results
(the geometry does not depend on the material).

Run:  python workshop/projects/calibration/coupon.py      (exports STL/STEP)
      python tools/check_all.py calibration
"""

from pathlib import Path
import sys

import cadquery as cq

# partkit is in the template's lib/, in a folder somewhere above this script
sys.path.insert(0, str(next((p / "lib" for p in Path(__file__).resolve().parents
                             if (p / "lib" / "partkit").is_dir()), Path("lib"))))
from partkit import FitTest, Orientation, Part, export, library, load_profile  # noqa: E402
from partkit.cutter import Section, make_cut  # noqa: E402

PART_NAME = "coupon"
VERSION = 1          # 1 = first design (plain name); bump on each redesign
MATERIAL = "PLA"     # also printed in PETG from the same files

PROFILE = load_profile()
ORIENTATION = Orientation.back_face_down()     # print = model: plate on the bed

# ---------------------------------------------------------------------------
# Body (mm; model x = left to right, y = front edge to back edge, z = up)
# ---------------------------------------------------------------------------
PLATE_W = 120.0               # plate width (x); room for the ladders, holes and the Teks boss
PLATE_L = 84.0                # plate depth (y), front edge (notches) to back edge (wall)
PLATE_T = 4.0                 # plate thickness; the ladders and V holes cut through it
WALL_X0, WALL_X1 = 22.0, 68.0  # x span of the back wall that carries the sideways holes
WALL_Y0 = 76.0                # wall's front face (y); the sideways holes start here
WALL_T = 8.0                  # wall thickness (y) = the sideways holes' length
WALL_H = 17.0                 # wall top above the bed; keep above SIDE_Z + the biggest teardrop
SIDE_Z = 9.5                  # centre height of the sideways holes; above the plate
OVERSHOOT = 1.0               # every cut runs this far past the faces it opens (clean through)

# ---------------------------------------------------------------------------
# Fit ladders (one rung per clearance; the key's peg and bar test them)
# ---------------------------------------------------------------------------
LADDER = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]   # clearance per side, a rung each; widen if an end rung is wrong
LADDER_X0 = 30.0              # x of the first (tightest) rung
LADDER_PITCH = 15.0           # rung spacing; keep > PEG_D + 2 x max(LADDER) + a wall
PEG_D = 10.0                  # the key's peg; PEG holes are PEG_D + 2c
PEG_Y = 31.0                  # y of the PEG hole row
BAR_W = 8.0                   # the key's slide bar; SLIDE notches are BAR_W + 2c wide
NOTCH_L = 12.0                # notch length in from the front edge (y = 0)

# ---------------------------------------------------------------------------
# Holes (plain round holes through the cutter machinery: V vertical, S sideways)
# ---------------------------------------------------------------------------
HOLE_DS = [3.0, 5.0, 8.0]     # hole diameters, each printed once vertically and once sideways
HOLE_XS = [30.0, 45.0, 60.0]  # x of each V hole, and of the S hole in the wall behind it
HOLE_Y = 53.0                 # y of the V hole row (and of the CSK and Teks holes)

# ---------------------------------------------------------------------------
# Screws (library/hardware.yaml)
# ---------------------------------------------------------------------------
CSK = library.get("screw.wood.10")   # the #6-#10 countersunk hole
CSK_X = 77.0                  # x of the CSK hole, right of the V holes
TEKS = library.get("screw.teks.9")   # the Teks hole, cut head side toward the bed
TEKS_X = 103.0                # x of the Teks boss and hole, at the right end of the plate
TEKS_Y = HOLE_Y               # in the hole row
TEKS_BOSS_D = 24.0            # local boss around the Teks hole; keep > the driver counterbore
TEKS_BOSS_H = 6.0             # boss height; leaves TEKS_BOSS_H - TEKS_SEAT_Z of plastic above the seat
TEKS_DRIVER_BORE = 1.5        # straight driver counterbore from the bed up to the 45 deg step
TEKS_STEP_H = (TEKS.dims["driver_d"] - TEKS.dims["seat_d"]) / 2   # the cutter's 45 deg step, driver to seat
TEKS_SEAT_Z = TEKS_DRIVER_BORE + TEKS_STEP_H                       # seat height above the bed

# ---------------------------------------------------------------------------
# Labels (embossed on up-facing faces)
# ---------------------------------------------------------------------------
TEXT_SIZE = 4.5               # cap height ~3.2 mm; bold Arial strokes ~0.7 mm; smaller gets unreadable
TEXT_H = 0.6                  # embossed height (4 layers)
FONT, FONT_KIND = "Arial", "bold"
ROW_LABEL_X = 12.0            # x of the row names (SLIDE, PEG), left of the first rung
LABEL_GAP = 3.5               # label centre this far past the edge of the feature it names
PEG_LABEL_GAP = 4.0           # the same for the PEG rungs, past the widest hole
VERSION_LABEL_X = 95.0        # "v1" label, right of the wall ...
VERSION_LABEL_Y = WALL_Y0 + WALL_T / 2   # ... on the wall's centre line

# ---------------------------------------------------------------------------
# Key (the gauge: peg and bar on a tab, printed flat)
# ---------------------------------------------------------------------------
KEY_W, KEY_L, KEY_T = 22.0, 52.0, 3.0   # tab width, length and thickness
KEY_PEG_H = 9.0               # peg height above the tab; keep > PLATE_T so it goes through
KEY_PEG_Y = 9.0               # peg centre from the tab's front end
KEY_BAR_H = 9.0               # bar height above the tab
KEY_BAR_L = 18.0              # bar length; keep > NOTCH_L so it bottoms in the notch
KEY_BAR_END = 2.0             # bar stops this short of the tab's back end
KEY_PEG_LABEL_Y = 19.5        # peg-size label, between the peg and the bar
TIP_CHAMFER = 0.5             # lead-in on the peg and bar tips

# ---------------------------------------------------------------------------
# Derived sizes
# ---------------------------------------------------------------------------
HOLE_LABEL_DY = CSK.dims["csk_d"] / 2 + LABEL_GAP   # V/CSK labels clear the widest hole in the row


def label(wp_z, x, y, text):
    """Raised text standing on the up-facing plane z = wp_z."""
    return (cq.Workplane("XY").workplane(offset=wp_z).center(x, y)
            .text(text, TEXT_SIZE, TEXT_H, combine=False, font=FONT, kind=FONT_KIND,
                  halign="center", valign="center"))


def plain_hole(d, at, axis, length):
    """A round hole of diameter d through the library cutter machinery, so it
    is plain when vertical and a teardrop when sideways."""
    r = d / 2
    return make_cut(f"coupon.hole.{d:g}", [Section(-length, r, OVERSHOOT, r)], at, axis,
                    ORIENTATION, PROFILE)


def rungs():
    return [(LADDER_X0 + i * LADDER_PITCH, c) for i, c in enumerate(LADDER)]


def build_coupon():
    body = cq.Workplane("XY").box(PLATE_W, PLATE_L, PLATE_T, centered=False)
    body = body.union(cq.Workplane("XY").box(WALL_X1 - WALL_X0, WALL_T, WALL_H, centered=False)
                      .translate((WALL_X0, WALL_Y0, 0)))
    body = body.union(cq.Workplane("XY").circle(TEKS_BOSS_D / 2).extrude(TEKS_BOSS_H)
                      .translate((TEKS_X, TEKS_Y, 0)))

    # Ladders: peg holes and slide notches (plain vertical cuts).
    for x, c in rungs():
        body = body.cut(cq.Workplane("XY").circle(PEG_D / 2 + c).extrude(PLATE_T + 2 * OVERSHOOT)
                        .translate((x, PEG_Y, -OVERSHOOT)))
        w = BAR_W + 2 * c
        body = body.cut(cq.Workplane("XY").box(w, NOTCH_L + OVERSHOOT, PLATE_T + 2 * OVERSHOOT,
                                               centered=(True, False, False))
                        .translate((x, -OVERSHOOT, -OVERSHOOT)))

    cuts = []
    for d, x in zip(HOLE_DS, HOLE_XS):
        cuts.append(plain_hole(d, (x, HOLE_Y, PLATE_T), (0, 0, -1), PLATE_T + OVERSHOOT))   # vertical
        cuts.append(plain_hole(d, (x, WALL_Y0, SIDE_Z), (0, 1, 0), WALL_T + OVERSHOOT))     # sideways
    # The sideways cutter's OVERSHOOT runs out the front of the wall; its
    # depth overshoots out the back edge.
    cuts.append(CSK.cutter(at=(CSK_X, HOLE_Y, PLATE_T), axis=(0, 0, -1), orientation=ORIENTATION,
                           profile=PROFILE, depth=PLATE_T + OVERSHOOT, bore=OVERSHOOT))
    # Teks: head side toward the bed, so the seat is a ceiling and the cutter
    # adds (and reports) the stepped bridge layers.
    cuts.append(TEKS.cutter(at=(TEKS_X, TEKS_Y, TEKS_SEAT_Z), axis=(0, 0, 1), orientation=ORIENTATION,
                            profile=PROFILE, depth=TEKS_BOSS_H - TEKS_SEAT_Z + OVERSHOOT,
                            bore=TEKS_SEAT_Z + OVERSHOOT))
    for cut in cuts:
        body = body.cut(cut.shape)

    labels = [label(PLATE_T, ROW_LABEL_X, NOTCH_L / 2, "SLIDE"),
              label(PLATE_T, ROW_LABEL_X, PEG_Y, "PEG")]
    for x, c in rungs():
        t = f"{c:.1f}"[1:]                     # ".1"
        labels.append(label(PLATE_T, x, NOTCH_L + LABEL_GAP, t))
        labels.append(label(PLATE_T, x, PEG_Y + PEG_D / 2 + max(LADDER) + PEG_LABEL_GAP, t))
    for d, x in zip(HOLE_DS, HOLE_XS):
        labels.append(label(PLATE_T, x, HOLE_Y + HOLE_LABEL_DY, f"V{d:g}"))
        labels.append(label(WALL_H, x, WALL_Y0 + WALL_T / 2, f"S{d:g}"))
    labels.append(label(PLATE_T, CSK_X, HOLE_Y + HOLE_LABEL_DY, "CSK"))
    labels.append(label(PLATE_T, TEKS_X, TEKS_Y + TEKS_BOSS_D / 2 + LABEL_GAP, "TEKS"))
    labels.append(label(PLATE_T, VERSION_LABEL_X, VERSION_LABEL_Y, f"v{VERSION}"))
    for lb in labels:
        body = body.union(lb)
    return body, cuts


def build_key():
    """Tab with the Ø10 peg at one end and the 8 mm slide bar at the other.
    Flip it over to use: the peg drops into the PEG holes from the top face,
    the bar slides into the SLIDE notches from the front edge."""
    body = cq.Workplane("XY").box(KEY_W, KEY_L, KEY_T, centered=(True, False, False))
    peg = (cq.Workplane("XY").circle(PEG_D / 2).extrude(KEY_PEG_H)
           .faces(">Z").edges().chamfer(TIP_CHAMFER).translate((0, KEY_PEG_Y, KEY_T)))
    bar = (cq.Workplane("XY").box(BAR_W, KEY_BAR_L, KEY_BAR_H, centered=(True, False, False))
           .faces(">Z").edges().chamfer(TIP_CHAMFER).translate((0, KEY_L - KEY_BAR_L - KEY_BAR_END, KEY_T)))
    body = body.union(peg).union(bar)
    body = body.union(label(KEY_T, 0, KEY_PEG_LABEL_Y, f"{PEG_D:g}"))             # peg diameter
    body = body.union(label(KEY_T, BAR_W / 2 + LABEL_GAP, KEY_L - KEY_BAR_L / 2 - KEY_BAR_END,
                            f"{BAR_W:g}"))                                      # bar width
    return body


coupon, COUPON_CUTS = build_coupon()
key = build_key()

# The Teks screw seated in its hole (head toward the bed), backed out downward.
TEKS_FIT = FitTest(device=TEKS.id, at=(TEKS_X, TEKS_Y, TEKS_SEAT_Z), path=(0, 0, -1),
                   travel=TEKS.dims["length"] + TEKS_BOSS_H,
                   rotate=(((1, 0, 0), 180),))   # screw frame +Z (toward the head) = model -Z

PARTS = [
    Part(name=PART_NAME, version=VERSION, material=MATERIAL, orientation=ORIENTATION,
         model=coupon, cuts=COUPON_CUTS, fit=TEKS_FIT),
    Part(name="coupon_key", version=1, material=MATERIAL, orientation=ORIENTATION, model=key),
]

if __name__ == "__main__":
    out = Path(__file__).resolve().parent
    for p in PARTS:
        print(*export(p, out))
