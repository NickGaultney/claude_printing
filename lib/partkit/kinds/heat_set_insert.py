"""
heat_set_insert: a brass threaded insert pressed into a printed hole with a
soldering iron (M3, M4). A machine screw then threads into it.

Insert frame (the cutter and the dummy share it): origin at the centre of
the hole on the face the insert goes in through (it ends flush there), +Z
out of the hole, the insert along -Z.

    hole = library.get("insert.m4").cutter(
        at=(x, y, 0),           # model point on the face the insert enters
        axis=(0, 0, 1),         # model direction from that face into the part
        orientation=ORIENTATION)
    body = body.cut(hole.shape)
    PART = Part(..., cuts=[hole])

The hole is `hole_d` (the maker's recommended size) and `insert_len` +
`relief` deep, so molten plastic has somewhere to go. `tip=True` (default)
ends it in a 45 deg cone: a blind hole that opens toward the bed then has no
flat ceiling at its far end. Keep at least `min_wall` of plastic around it.
"""

import cadquery as cq

from ..cutter import Section, make_cut, situation
from ..library import Entry, register
from ..profile import load_profile

DIMS = {"hole_d", "insert_d", "insert_len", "thread_d", "relief", "min_wall"}
TIP_R = 0.05   # the cone's point (a true point lofts badly as a teardrop)


@register("heat_set_insert")
class HeatSetInsert(Entry):
    def __init__(self, raw, file):
        super().__init__(raw, file)
        missing = DIMS - set(self.dims)
        if missing:
            raise ValueError(f"{self.id}: heat_set_insert needs dimensions {sorted(missing)}")
        d = self.dims
        if not d["thread_d"] < d["hole_d"] < d["insert_d"]:
            raise ValueError(f"{self.id}: need thread_d < hole_d < insert_d")

    @property
    def depth(self):
        """Hole depth below the entry face (not counting the cone tip)."""
        return self.dims["insert_len"] + self.dims["relief"]

    @property
    def boss_d(self):
        """The smallest round boss that leaves min_wall around the hole."""
        return self.dims["hole_d"] + 2 * self.dims["min_wall"]

    def cutter(self, at, axis, orientation, profile=None, depth=None, bore=1.0, tip=True):
        """The hole as a partkit.Cut. `depth` defaults to insert_len + relief;
        `bore` overshoots the entry face; `tip` adds the 45 deg cone end."""
        r = self.dims["hole_d"] / 2
        depth = self.depth if depth is None else depth
        if depth < self.dims["insert_len"]:
            raise ValueError(f"{self.id}: depth {depth} is shorter than the insert ({self.dims['insert_len']})")
        sections = [Section(-depth, r, max(bore, 0.0), r)]
        if tip:
            # A round cone comes to a true point (a tiny flat disc would be a ceiling);
            # a sideways teardrop can't loft to a point, and its tiny end face is vertical.
            t = TIP_R if situation(axis, orientation) == "sideways" else 0.0
            sections.append(Section(-depth - (r - t), t, -depth, r))
        return make_cut(self.id, sections, at, axis, orientation, profile or load_profile())

    def dummy(self):
        """The insert (a plain cylinder) in the insert frame."""
        d = self.dims
        return cq.Workplane("XY").add(
            cq.Solid.makeCylinder(d["insert_d"] / 2, d["insert_len"], cq.Vector(0, 0, -d["insert_len"])))
