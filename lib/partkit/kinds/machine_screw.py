"""
machine_screw: a pan head machine screw (M3) that either passes through a
part (clearance hole) or threads straight into printed plastic (pilot hole).

Screw frame (the cutter and the dummy share it): origin at the centre of the
surface the head bears on (or where the pilot hole starts), +Z out of the
hole (toward the head), the shank along -Z.

    lid_hole = library.get("screw.m3.pan.10").cutter(
        at=(x, y, OUTER_Z),     # model point on the face the head sits on
        axis=(0, 0, -1),        # model direction from the head toward the tip
        orientation=ORIENTATION,
        depth=LID_T + 1)        # clearance hole length below `at`
    boss_hole = library.get("screw.m3.pan.10").cutter(
        at=(x, y, BOSS_TOP), axis=(0, 0, -1), orientation=ORIENTATION,
        depth=8, hole="pilot")  # the screw cuts its own thread in this
    body = body.cut(lid_hole.shape)
    PART = Part(..., cuts=[lid_hole])

The head sits on the surface (no counterbore), so no hole has a flat seat
and no bridge layers are needed in any orientation. A sideways hole is a
teardrop (the cutter does it from the orientation).
"""

import cadquery as cq

from ..cutter import Section, make_cut
from ..library import Entry, register
from ..profile import load_profile

HOLE_DIMS = {"clearance_d", "pilot_d"}
SCREW_DIMS = {"thread_d", "head_d", "head_h", "length"}
HOLES = ("clearance", "pilot")


@register("machine_screw")
class MachineScrew(Entry):
    def __init__(self, raw, file):
        super().__init__(raw, file)
        missing = (HOLE_DIMS | SCREW_DIMS) - set(self.dims)
        if missing:
            raise ValueError(f"{self.id}: machine_screw needs dimensions {sorted(missing)}")
        d = self.dims
        if not d["pilot_d"] < d["thread_d"] < d["clearance_d"] < d["head_d"]:
            raise ValueError(f"{self.id}: need pilot_d < thread_d < clearance_d < head_d")

    def cutter(self, at, axis, orientation, profile=None, depth=10.0, bore=0.0, hole="clearance"):
        """The hole as a partkit.Cut. `hole` is "clearance" (the screw passes
        through) or "pilot" (the screw threads into the plastic). `bore`
        extends the hole above `at` (overshoot through a face)."""
        if hole not in HOLES:
            raise ValueError(f"{self.id}: hole must be one of {HOLES}, got {hole!r}")
        r = self.dims[f"{hole}_d"] / 2
        sections = [Section(-depth, r, max(bore, 0.0), r)]
        return make_cut(self.id, sections, at, axis, orientation, profile or load_profile())

    def dummy(self):
        """The screw (pan head as a cylinder, a plain shank) in the screw frame."""
        d = self.dims
        head = cq.Solid.makeCylinder(d["head_d"] / 2, d["head_h"], cq.Vector(0, 0, 0))
        shank = cq.Solid.makeCylinder(d["thread_d"] / 2, d["length"], cq.Vector(0, 0, -d["length"]))
        return cq.Workplane("XY").add(head.fuse(shank).clean())
