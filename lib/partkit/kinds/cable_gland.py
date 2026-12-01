"""
cable_gland: a threaded cable gland (PG7 and up) through a flat panel,
held by its lock nut on the inside.

Gland frame (the cutter and the dummy share it): origin at the centre of
the hole on the panel's outer face, +Z out of the panel (toward the dome
nut), the thread and lock nut along -Z.

    hole = library.get("gland.pg7").cutter(
        at=(x, y, OUTER_Z),     # model point on the panel's outer face
        axis=(0, 0, -1),        # model direction from outside to inside
        orientation=ORIENTATION,
        depth=PANEL_T + 1)      # how far the hole runs into the panel
    body = body.cut(hole.shape)
    PART = Part(..., cuts=[hole])

Print the panel flat (the hole vertical) where you can: a sideways hole
becomes a teardrop, and the gland's sealing washer then can't close the
peak. Keep the panel no thicker than `max_panel`; leave `nut_af` / cos 30
(the nut's corner-to-corner size) clear around the hole on the inside.
"""

import math

import cadquery as cq

from ..cutter import Section, make_cut
from ..library import Entry, register
from ..profile import load_profile

DIMS = {"hole_d", "thread_len", "max_panel", "body_af", "outside_h", "nut_af", "nut_h",
        "cable_min", "cable_max"}


@register("cable_gland")
class CableGland(Entry):
    def __init__(self, raw, file):
        super().__init__(raw, file)
        missing = DIMS - set(self.dims)
        if missing:
            raise ValueError(f"{self.id}: cable_gland needs dimensions {sorted(missing)}")
        d = self.dims
        if not d["hole_d"] < d["body_af"] <= d["nut_af"] / math.cos(math.radians(30)):
            raise ValueError(f"{self.id}: need hole_d < body_af, and a nut at least as big as the body")

    @property
    def nut_corner_d(self):
        """The lock nut's corner-to-corner size: the clear circle it needs inside."""
        return self.dims["nut_af"] / math.cos(math.radians(30))

    def cutter(self, at, axis, orientation, profile=None, depth=5.0, bore=1.0):
        """The panel hole as a partkit.Cut (`bore` overshoots the outer face)."""
        r = self.dims["hole_d"] / 2
        return make_cut(self.id, [Section(-depth, r, bore, r)], at, axis, orientation,
                        profile or load_profile())

    def dummy(self, panel=3.0):
        """The gland on a panel `panel` mm thick: hex body and dome outside,
        thread through the panel, lock nut inside (gland frame)."""
        d = self.dims
        body = (cq.Workplane("XY").polygon(6, d["body_af"] / math.cos(math.radians(30)))
                .extrude(d["outside_h"]))
        thread = cq.Workplane("XY").circle(d["hole_d"] / 2 - 0.1).extrude(-d["thread_len"])
        nut = (cq.Workplane("XY", origin=(0, 0, -panel)).polygon(6, self.nut_corner_d)
               .extrude(-d["nut_h"]))
        return body.union(thread).union(nut)
