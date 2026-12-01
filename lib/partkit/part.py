"""
The part declaration: what check-all (and the export) needs to know about a
part, declared once at the bottom of its script.

    ORIENTATION = Orientation.front_face_down(front_z=BODY_D)
    PART = Part(
        name=PART_NAME, version=VERSION, material="PETG",
        orientation=ORIENTATION, model=mount,
        bridge_layers=[BridgeLayer.from_model(ORIENTATION, (0, y, SEAT_Z), radius=8)],
    )
    print_part = PART.print_shape()

    if __name__ == "__main__":
        export(PART, Path(__file__).resolve().parent)

`model` is the body in modeling coordinates (wall = XY at z = 0, +Z out of
the wall, +Y up). The orientation turns it into print coordinates (+Z up
from the bed). Keep the export under `__main__`, so check-all can import the
script without writing files.
"""

import math
from dataclasses import dataclass, field
from pathlib import Path

import cadquery as cq


# ---------------------------------------------------------------------------
# Print orientation (a named choice, not a raw rotation)
# ---------------------------------------------------------------------------
def _rotate(v, axis, angle_deg):
    """Rodrigues rotation of vector v about a unit axis through the origin."""
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    kx, ky, kz = axis
    vx, vy, vz = v
    dot = kx * vx + ky * vy + kz * vz
    cross = (ky * vz - kz * vy, kz * vx - kx * vz, kx * vy - ky * vx)
    return tuple(
        _clean(vi * c + ci * s + ki * dot * (1 - c))
        for vi, ci, ki in zip(v, cross, axis)
    )


def _clean(x):
    r = round(x)
    return float(r) if abs(x - r) < 1e-12 else x


@dataclass(frozen=True)
class Orientation:
    """How the modeling body is laid on the bed.

    print = rotate(model, about `axis` through the origin, by `angle` deg),
            then lift by `lift` along +Z.

    `lift` is part of the declaration, not computed, so a part that floats
    above the bed (or sinks into it) is caught by check-all.
    """
    name: str
    axis: tuple
    angle: float
    lift: float = 0.0

    @classmethod
    def front_face_down(cls, front_z):
        """Front face (model z = front_z) on the bed; print +Z = model -Z."""
        return cls("front_face_down", (0, 1, 0), 180, front_z)

    @classmethod
    def bottom_end_down(cls, bottom_y=0.0):
        """Standing on the bottom end or floor (model y = bottom_y); print +Z = model +Y."""
        return cls("bottom_end_down", (1, 0, 0), 90, -bottom_y)

    @classmethod
    def left_face_down(cls, left_x, turn=False):
        """Left side (model x = left_x, the -X side seen from the front) on the
        bed; print +Z = model +X. For boxes open on the right side.
        turn=True also lays the model's length (Y) along the bed's long X
        axis, for parts longer than the bed's Y."""
        if turn:  # model x -> print z, y -> print x, z -> print y
            k = 1 / math.sqrt(3)
            return cls("left_face_down", (k, k, k), -120, -left_x)
        return cls("left_face_down", (0, 1, 0), -90, -left_x)

    @classmethod
    def right_face_down(cls, right_x):
        """Right side (model x = right_x, the +X side seen from the front) on
        the bed; print +Z = model -X. For side lids printed outer face down."""
        return cls("right_face_down", (0, 1, 0), 90, right_x)

    @classmethod
    def back_face_down(cls, back_z=0.0):
        """Wall side (model z = back_z) on the bed; print +Z = model +Z.
        Avoid when the part has a front frame or lips (they become bridges)."""
        return cls("back_face_down", (0, 0, 1), 0, -back_z)

    def apply(self, shape):
        """Turn a Workplane or Shape in modeling coordinates into print coordinates."""
        out = shape
        if self.angle:
            out = out.rotate((0, 0, 0), self.axis, self.angle)
        if self.lift:
            out = out.translate((0, 0, self.lift))
        return out

    def to_print_vector(self, v):
        """A direction (hole axis, insert path) in print coordinates."""
        return _rotate(v, self.axis, self.angle)

    def to_print_point(self, p):
        x, y, z = _rotate(p, self.axis, self.angle)
        return (x, y, z + self.lift)

    @property
    def up_in_model(self):
        """The model direction that points up (+Z) in the print."""
        return _rotate((0, 0, 1), self.axis, -self.angle)


# ---------------------------------------------------------------------------
# Intended flat ceilings
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class BridgeLayer:
    """A flat downward-facing ceiling the part means to have.

    In print coordinates: the ceiling at height z, within `radius` of
    (x, y) in plan. check-all accepts flat ceilings that match one of these.
    """
    z: float
    x: float
    y: float
    radius: float
    note: str = ""

    @classmethod
    def from_model(cls, orientation, point, radius, note=""):
        """Declare a ceiling by a model-coordinate point at its height and centre."""
        x, y, z = orientation.to_print_point(point)
        return cls(z=z, x=x, y=y, radius=radius, note=note)

    def accepts(self, x, y, z, z_tol=0.01):
        return abs(z - self.z) <= z_tol and math.hypot(x - self.x, y - self.y) <= self.radius


# ---------------------------------------------------------------------------
# The declaration
# ---------------------------------------------------------------------------
@dataclass
class Part:
    name: str                 # PART_NAME
    version: int              # 1 = first design (plain file name)
    material: str             # a material in the printer profile: PLA, PETG, TPU
    orientation: Orientation
    model: object             # Workplane in modeling coordinates
    bridge_layers: list = field(default_factory=list)
    fit: object = None        # a partkit.FitTest (device, seated placement, path), a list of them, or None
    cuts: list = field(default_factory=list)  # partkit.Cut from library cutters (their bridge layers count)
    supports: str = ""        # only when the USER approved printing with supports: what needs them and why.
                              # check-all then warns on overhangs instead of failing. Never set it just to pass.
    _print: object = field(default=None, init=False, repr=False)

    @property
    def all_bridge_layers(self):
        """Hand-declared bridge layers plus the ones the library cutters added."""
        return list(self.bridge_layers) + [b for c in self.cuts for b in c.bridge_layers]

    @property
    def fit_tests(self):
        """The declared fit tests as a list (an enclosure holds several devices)."""
        if self.fit is None:
            return []
        return list(self.fit) if isinstance(self.fit, (list, tuple)) else [self.fit]

    @property
    def out_name(self):
        return self.name if self.version == 1 else f"{self.name}_v{self.version}"

    def print_shape(self):
        """The body in print orientation (what is exported and checked)."""
        if self._print is None:
            self._print = self.orientation.apply(self.model)
        return self._print

    def material_profile(self, profile):
        return profile.material(self.material)


def export(part, out_dir, shape=None):
    """Write <out_name>.stl and .step. `shape` overrides the print shape."""
    shape = part.print_shape() if shape is None else shape
    out_dir = Path(out_dir)
    stl, step = out_dir / f"{part.out_name}.stl", out_dir / f"{part.out_name}.step"
    cq.exporters.export(shape, str(stl), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(shape, str(step))
    return stl, step
