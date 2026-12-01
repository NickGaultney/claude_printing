"""
Orientation-aware cutters for library hardware.

A hardware kind builds its hole as a stack of round sections along the
screw, in the screw frame:

    origin  where the head bears (a countersunk head's top, a washer's face)
    +Z      out of the hole, toward the head (the opposite of `axis`)
    -Z      into the part, toward the tip

`make_cut` places the stack at a model point and hole axis. The hole's
situation (`situation()`, also `Cut.situation`) comes from the part's print
orientation and picks the shape:

    vertical    the axis is print -Z (the head side up): plain round sections
    sideways    the axis is horizontal in the print: every section is a
                teardrop with its 45 deg peak toward print +Z
    face_down   the axis is print +Z (the head side toward the bed).
                Plain round sections; if the kind has a flat seat, the seat
                is a ceiling, so stepped bridge layers (a slot, then a
                square, one profile layer each) are added above it and
                reported in `Cut.bridge_layers`

The result is a Cut: subtract `cut.shape` from the body, and pass the Cut
to the Part (`Part(..., cuts=[...])`) so check-all accepts its bridge layers.
"""

import math
from dataclasses import dataclass, field

import cadquery as cq

from .common import unit as _unit
from .part import BridgeLayer

AXIS_TOL = 1e-6


@dataclass(frozen=True)
class Section:
    """A round section of the hole: radius r0 at z0 to r1 at z1 (screw frame)."""
    z0: float
    r0: float
    z1: float
    r1: float


@dataclass(frozen=True)
class Seat:
    """A flat annular seat at z = 0 (screw frame), from the shank radius out
    to `outer_d` / 2, with the part's material below it (z < 0)."""
    shank_d: float
    outer_d: float


@dataclass
class Cut:
    """What a cutter returns. `shape` is in model coordinates (subtract it
    from the body); `bridge_layers` are in print coordinates."""
    entry_id: str
    situation: str            # vertical | sideways | face_down (see situation())
    shape: object             # cq.Workplane
    bridge_layers: list = field(default_factory=list)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def situation(axis, orientation):
    """'vertical', 'face_down' or 'sideways' for a hole axis (model
    coordinates, head toward tip) in this print orientation (see the module
    docstring). An oblique axis raises ValueError."""
    az = _unit(orientation.to_print_vector(_unit(axis)))[2]
    if az < -1 + AXIS_TOL:
        return "vertical"
    if az > 1 - AXIS_TOL:
        return "face_down"
    if abs(az) < AXIS_TOL:
        return "sideways"
    raise ValueError(f"hole axis {tuple(axis)} is oblique in the {orientation.name} print "
                     f"(print z component {az:.3f}); cutters handle vertical or sideways holes only")


def _plane(at, axis, orientation):
    """The screw frame as a cq.Plane in model coordinates. For a sideways hole
    its +Y is print +Z (the teardrop peak direction)."""
    n = tuple(-k for k in _unit(axis))
    up = _unit(orientation.up_in_model)
    if abs(sum(a * b for a, b in zip(up, n))) < 1 - AXIS_TOL:
        x = _cross(up, n)                       # then n x x = up
    else:
        ref = min(((1, 0, 0), (0, 1, 0), (0, 0, 1)), key=lambda e: abs(sum(a * b for a, b in zip(e, n))))
        x = _cross(ref, n)
    return cq.Plane(origin=tuple(at), xDir=_unit(x), normal=n)


def _teardrop_wire(r, z):
    k = r / math.sqrt(2)
    p = lambda x, y: cq.Vector(x, y, z)  # noqa: E731
    return cq.Wire.assembleEdges([
        cq.Edge.makeThreePointArc(p(-k, k), p(0, -r), p(k, k)),
        cq.Edge.makeLine(p(k, k), p(0, r * math.sqrt(2))),
        cq.Edge.makeLine(p(0, r * math.sqrt(2)), p(-k, k)),
    ])


def _section_solid(s, teardrop):
    h = s.z1 - s.z0
    if teardrop:
        return cq.Solid.makeLoft([_teardrop_wire(s.r0, s.z0), _teardrop_wire(s.r1, s.z1)], True)
    if abs(s.r0 - s.r1) < 1e-9:
        return cq.Solid.makeCylinder(s.r0, h, cq.Vector(0, 0, s.z0))
    return cq.Solid.makeCone(s.r0, s.r1, h, cq.Vector(0, 0, s.z0))


def _bridge_solids(seat, layer):
    """Slot (outer_d x shank_d) one layer above the seat in the print, then a
    square (shank_d x shank_d) one layer above that. Into the material = -Z."""
    slot = cq.Solid.makeBox(seat.outer_d, seat.shank_d, layer,
                            cq.Vector(-seat.outer_d / 2, -seat.shank_d / 2, -layer))
    square = cq.Solid.makeBox(seat.shank_d, seat.shank_d, layer,
                              cq.Vector(-seat.shank_d / 2, -seat.shank_d / 2, -2 * layer))
    return [slot, square]


def make_cut(entry_id, sections, at, axis, orientation, profile, seat=None):
    """Place a hole (a list of Sections, plus an optional flat Seat) at model
    point `at` along model direction `axis` (head toward tip)."""
    where = situation(axis, orientation)
    solids = [_section_solid(s, where == "sideways") for s in sections]
    layers = []
    if seat is not None and where == "face_down":
        h = profile.layer_height
        solids += _bridge_solids(seat, h)
        u = _unit(axis)
        radius = math.hypot(seat.outer_d / 2, seat.shank_d / 2) + 0.1
        notes = ("seat", "bridge layer: slot", "bridge layer: square")
        for k in range(3):
            p = tuple(a + k * h * d for a, d in zip(at, u))
            layers.append(BridgeLayer.from_model(orientation, p, radius=radius,
                                                 note=f"{entry_id} {notes[k]}"))
    local = solids[0]
    for s in solids[1:]:
        local = local.fuse(s)
    local = local.clean()
    shape = local.moved(cq.Location(_plane(at, axis, orientation)))
    return Cut(entry_id=entry_id, situation=where, shape=cq.Workplane("XY").add(shape),
               bridge_layers=layers)
