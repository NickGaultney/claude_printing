"""
Test parts for the library hardware cutters (run by tools/check_all_selftest.py;
check-all skips this folder unless it is named).

One block, wall-mounted like a real part, with a #10 wood screw
(countersunk_screw) and a Teks #9 (washer_head_screw) driven straight into
the wall. The same block is declared in three print orientations, so each
screw's hole meets each situation the cutters handle:

    hw_vertical   back face down: holes vertical, heads on top (plain holes)
    hw_sideways   standing on its bottom end: holes horizontal (teardrops)
    hw_face_down  front face down: holes vertical, heads toward the bed; the
                  Teks seat is a ceiling (stepped bridge layers)

Each part also fit-tests one screw dummy: seated in its hole, and backed out
along the hole, it must not touch the part.

Run:  python tools/check_all.py --workshop tests/workshop _hardware-test
"""

from pathlib import Path
import sys

import cadquery as cq

# partkit is in the template's lib/, in a folder somewhere above this script
sys.path.insert(0, str(next((p / "lib" for p in Path(__file__).resolve().parents
                             if (p / "lib" / "partkit").is_dir()), Path("lib"))))
from partkit import FitTest, Orientation, Part, library  # noqa: E402

BLOCK_W = 46.0           # x
BLOCK_L = 28.0           # y (up the wall)
BLOCK_D = 16.0           # z (out of the wall)
SCREW_SEAT = 4.0         # plastic under the Teks seat
CSK_X, TEKS_X = -11.0, 11.0
SCREW_Y = BLOCK_L / 2
AXIS = (0, 0, -1)        # head toward tip: into the wall

CSK = library.get("screw.wood.10")
TEKS = library.get("screw.teks.9")


def build(orientation):
    body = cq.Workplane("XY").box(BLOCK_W, BLOCK_L, BLOCK_D, centered=(True, False, False))
    csk = CSK.cutter(at=(CSK_X, SCREW_Y, BLOCK_D), axis=AXIS, orientation=orientation,
                     depth=BLOCK_D + 1, bore=1.0)
    teks = TEKS.cutter(at=(TEKS_X, SCREW_Y, SCREW_SEAT), axis=AXIS, orientation=orientation,
                       depth=SCREW_SEAT + 1, bore=BLOCK_D - SCREW_SEAT + 1)
    body = body.cut(csk.shape).cut(teks.shape)
    return body, [csk, teks]


def fit_for(entry, at):
    """The screw seated in its hole, backed out along the hole (-AXIS)."""
    return FitTest(device=entry.id, at=at, path=tuple(-k for k in AXIS),
                   travel=entry.dims["length"] + BLOCK_D)


def declare(name, orientation, fit):
    model, cuts = build(orientation)
    return Part(name=name, version=1, material="PLA", orientation=orientation,
                model=model, cuts=cuts, fit=fit)


PARTS = [
    declare("hw_vertical", Orientation.back_face_down(),
            fit_for(TEKS, (TEKS_X, SCREW_Y, SCREW_SEAT))),
    declare("hw_sideways", Orientation.bottom_end_down(),
            fit_for(CSK, (CSK_X, SCREW_Y, BLOCK_D))),
    declare("hw_face_down", Orientation.front_face_down(front_z=BLOCK_D),
            fit_for(TEKS, (TEKS_X, SCREW_Y, SCREW_SEAT))),
]
