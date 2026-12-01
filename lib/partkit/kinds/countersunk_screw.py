"""
countersunk_screw: a flat or bugle head wood / drywall screw.

Screw frame (the cutter and the dummy share it): origin at the centre of the
head's top, +Z out of the hole (toward the head), the shank along -Z.

    hole = library.get("screw.wood.10").cutter(
        at=(x, y, FRONT_Z),     # model point where the head's top sits
        axis=(0, 0, -1),        # model direction from the head toward the tip
        orientation=ORIENTATION,
        depth=FRONT_Z + 1,      # shank hole length below `at`
        bore=1.0)               # head-size bore above `at` (a recess, or overshoot)
    body = body.cut(hole.shape)
    PART = Part(..., cuts=[hole])

A 90 deg countersink is a 45 deg overhang when the head side prints face
down, so it needs no bridge layers; keep csk_angle <= 90.
"""

import math

import cadquery as cq

from ..cutter import Section, make_cut
from ..library import Entry, register
from ..profile import load_profile

HOLE_DIMS = {"clearance_d", "csk_d", "csk_angle"}
SCREW_DIMS = {"thread_d", "head_d", "length"}


@register("countersunk_screw")
class CountersunkScrew(Entry):
    def __init__(self, raw, file):
        super().__init__(raw, file)
        missing = (HOLE_DIMS | SCREW_DIMS) - set(self.dims)
        if missing:
            raise ValueError(f"{self.id}: countersunk_screw needs dimensions {sorted(missing)}")
        d = self.dims
        if d["csk_d"] <= d["clearance_d"]:
            raise ValueError(f"{self.id}: csk_d must be larger than clearance_d")

    def _csk_h(self, big_d, small_d):
        return (big_d - small_d) / 2 / math.tan(math.radians(self.dims["csk_angle"] / 2))

    def cutter(self, at, axis, orientation, profile=None, depth=10.0, bore=1.0):
        """The hole as a partkit.Cut (shape in model coordinates, no bridge layers)."""
        d = self.dims
        rc, rk = d["clearance_d"] / 2, d["csk_d"] / 2
        h = self._csk_h(d["csk_d"], d["clearance_d"])
        if depth <= h:
            raise ValueError(f"{self.id}: depth {depth} must be more than the countersink ({h:.2f})")
        sections = [Section(-depth, rc, -h, rc), Section(-h, rc, 0.0, rk)]
        if bore > 0:
            sections.append(Section(0.0, rk, bore, rk))
        return make_cut(self.id, sections, at, axis, orientation, profile or load_profile())

    def dummy(self):
        """The screw (head cone and a plain shank) in the screw frame."""
        d = self.dims
        rt, rh = d["thread_d"] / 2, d["head_d"] / 2
        h = self._csk_h(d["head_d"], d["thread_d"])
        head = cq.Solid.makeCone(rt, rh, h, cq.Vector(0, 0, -h))
        shank = cq.Solid.makeCylinder(rt, d["length"] - h, cq.Vector(0, 0, -d["length"]))
        return cq.Workplane("XY").add(head.fuse(shank).clean())
