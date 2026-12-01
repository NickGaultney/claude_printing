"""
washer_head_screw: a hex washer head screw (Teks roofing screw) driven with a
nut driver.

Screw frame (the cutter and the dummy share it): origin at the centre of the
flat seat the washer bears on, +Z out of the hole (toward the head), the
shank along -Z.

The hole: the shank, a flat seat of seat_d, a 45 deg step out to driver_d,
then the driver counterbore.

    hole = library.get("screw.teks.9").cutter(
        at=(x, y, SEAT_Z),      # model point at the centre of the flat seat
        axis=(0, 0, -1),        # model direction from the head toward the tip
        orientation=ORIENTATION,
        depth=SEAT_Z + 1,       # shank hole length below the seat
        bore=FRONT_Z - SEAT_Z + 1)   # counterbore length above the seat
    body = body.cut(hole.shape)
    PART = Part(..., cuts=[hole])

When the head side prints face down the seat is a ceiling; the cutter adds
stepped bridge layers (profile layer height each) and reports them in
`hole.bridge_layers`.
"""

import cadquery as cq

from ..cutter import Seat, Section, make_cut
from ..library import Entry, register
from ..profile import load_profile

HOLE_DIMS = {"clearance_d", "seat_d", "driver_d"}
SCREW_DIMS = {"thread_d", "washer_d", "head_h", "length"}


@register("washer_head_screw")
class WasherHeadScrew(Entry):
    def __init__(self, raw, file):
        super().__init__(raw, file)
        missing = (HOLE_DIMS | SCREW_DIMS) - set(self.dims)
        if missing:
            raise ValueError(f"{self.id}: washer_head_screw needs dimensions {sorted(missing)}")
        d = self.dims
        if not d["clearance_d"] < d["seat_d"] <= d["driver_d"]:
            raise ValueError(f"{self.id}: need clearance_d < seat_d <= driver_d")

    @property
    def step_h(self):
        return (self.dims["driver_d"] - self.dims["seat_d"]) / 2

    def cutter(self, at, axis, orientation, profile=None, depth=10.0, bore=10.0):
        """The hole as a partkit.Cut; `bridge_layers` is filled in when the
        seat is a downward-facing ceiling in the print."""
        d = self.dims
        rc, rs, rd = d["clearance_d"] / 2, d["seat_d"] / 2, d["driver_d"] / 2
        if bore < self.step_h:
            raise ValueError(f"{self.id}: bore {bore} must be at least the step ({self.step_h:.2f})")
        sections = [Section(-depth, rc, 0.0, rc)]
        if self.step_h > 0:
            sections.append(Section(0.0, rs, self.step_h, rd))
        if bore > self.step_h:
            sections.append(Section(self.step_h, rd, bore, rd))
        return make_cut(self.id, sections, at, axis, orientation, profile or load_profile(),
                        seat=Seat(shank_d=d["clearance_d"], outer_d=d["seat_d"]))

    def dummy(self):
        """The screw (washer and head as one cylinder, a plain shank) in the screw frame."""
        d = self.dims
        head = cq.Solid.makeCylinder(d["washer_d"] / 2, d["head_h"], cq.Vector(0, 0, 0))
        shank = cq.Solid.makeCylinder(d["thread_d"] / 2, d["length"], cq.Vector(0, 0, -d["length"]))
        return cq.Workplane("XY").add(head.fuse(shank).clean())
