"""
round_shaft: a plain round shaft or pin a part is pushed onto (a propeller
shaft, an axle).

Dimensions:
    diameter   shaft diameter
    engage     how far the shaft goes into the part (the bore depth it needs)

Shaft frame (the dummy is built in it): the shaft's end face at the origin,
the shaft running along +Z for `engage`.
"""

import cadquery as cq

from ..library import Entry, register


@register("round_shaft")
class RoundShaft(Entry):
    def __init__(self, raw, file):
        super().__init__(raw, file)
        missing = {"diameter", "engage"} - set(self.dims)
        if missing:
            raise ValueError(f"{self.id}: round_shaft needs dimensions {sorted(missing)}")

    def dummy(self):
        """The engaged length of the shaft, in the shaft frame."""
        return cq.Workplane("XY").circle(self.dims["diameter"] / 2).extrude(self.dims["engage"])
