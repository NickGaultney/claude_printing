"""
Fit tests: does the device fit where the part says it sits, and can it be
inserted and removed along the stated path?

A part declares one in its Part:

    FIT = FitTest(
        device="device.test.fob",            # a library id with a dummy()
        at=(0, -FOB_L / 2, 0),               # model point where the device-frame origin sits
        path=(0, 0, -1), travel=FOB_D + 5,   # the way it comes out (model coords), and how far
        allowed_overlap=[AllowedOverlap.box((x0, y0, z0), (x1, y1, z1), note="crush rib")],
    )
    PART = Part(..., fit=FIT)

All coordinates are modeling coordinates (wall = XY, +Z out of the wall,
+Y up). The device frame is the kind's (boxy_device: x centred, y from the
bottom end, z from the back face); `rotate` turns it first if the device is
not mounted upright, back to the wall.

Overlap is the volume shared by the part and the dummy, minus whatever lies
inside a declared allowed-overlap region. It must be 0 seated and at every
step along the path.
"""

from dataclasses import dataclass, field

import cadquery as cq

from . import library
from .common import as_shape as _shape, unit

OVERLAP_TOL = 0.01  # mm^3 of overlap tolerated (kernel noise on tangent faces)


@dataclass(frozen=True)
class AllowedOverlap:
    """A region (model coordinates) where the part may press into the device,
    such as a crush rib. Only overlap inside the region is excused."""
    shape: object
    note: str = ""

    @classmethod
    def box(cls, lo, hi, note=""):
        lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
        size = [b - a for a, b in zip(lo, hi)]
        centre = [(a + b) / 2 for a, b in zip(lo, hi)]
        return cls(cq.Workplane("XY").box(*size).translate(tuple(centre)), note)


@dataclass(frozen=True)
class FitResult:
    seated: float        # mm^3 of undeclared overlap with the device seated
    path: float          # the worst undeclared overlap along the path
    path_at: float       # how far along the path that worst overlap is
    allowed: float       # mm^3 of overlap inside the allowed regions, seated

    @property
    def ok(self):
        return self.seated <= OVERLAP_TOL and self.path <= OVERLAP_TOL


@dataclass
class FitTest:
    device: str
    at: tuple
    path: tuple
    travel: float
    rotate: tuple = ()               # ((axis, angle_deg), ...) applied to the device frame first
    allowed_overlap: list = field(default_factory=list)
    step: float = None               # path sampling; default half the dummy's smallest size

    def entry(self):
        return library.get(self.device)

    def seated_dummy(self, offset=0.0):
        """The device dummy in model coordinates, seated (or `offset` mm along the path)."""
        d = _shape(self.entry().dummy())
        for axis, angle in self.rotate:
            d = d.rotate(cq.Vector(0, 0, 0), cq.Vector(*axis), angle)
        u = unit(self.path)
        return d.translate(cq.Vector(*(a + offset * k for a, k in zip(self.at, u))))

    def measure(self, model):
        """FitResult for a part body (Workplane or Shape, model coordinates)."""
        body = _shape(model)
        seated = self.seated_dummy()
        disallowed = body
        allowed = 0.0
        if self.allowed_overlap:
            region = _shape(self.allowed_overlap[0].shape)
            for a in self.allowed_overlap[1:]:
                region = region.fuse(_shape(a.shape))
            disallowed = body.cut(region)
            allowed = body.intersect(region).intersect(seated).Volume()

        def overlap(dummy):
            return max(0.0, disallowed.intersect(dummy).Volume())

        bb = seated.BoundingBox()
        step = self.step or max(0.5, min(bb.xlen, bb.ylen, bb.zlen) / 2)
        n = max(1, int(-(-self.travel // step)))
        worst, worst_at = 0.0, 0.0
        for i in range(1, n + 1):
            t = min(self.travel, i * step)
            v = overlap(self.seated_dummy(t))
            if v > worst:
                worst, worst_at = v, t
        return FitResult(seated=overlap(seated), path=worst, path_at=worst_at, allowed=allowed)
