"""
boxy_device: a device that is a rounded box (a key fob, a speakerphone).

Device frame (the dummy is built in it):
    x across the width, 0 = centre line
    y along the length, 0 = bottom end, length = top end (as mounted)
    z through the thickness, 0 = back (wall side), thickness = front
The corners seen from the front (the |z edges) are rounded by `corner_r`.
"""

import cadquery as cq

from ..library import Entry, register


@register("boxy_device")
class BoxyDevice(Entry):
    def __init__(self, raw, file):
        super().__init__(raw, file)
        missing = {"width", "length", "thickness"} - set(self.dims)
        if missing:
            raise ValueError(f"{self.id}: boxy_device needs dimensions {sorted(missing)}")
        self.datum = raw.get("datum", "")
        self.features = dict(raw.get("features") or {})

    def dummy(self):
        """The device as a solid, in the device frame."""
        d = self.dims
        body = cq.Workplane("XY").box(d["width"], d["length"], d["thickness"], centered=(True, False, False))
        r = d.get("corner_r", 0.0)
        return body.edges("|Z").fillet(r) if r > 0 else body

    def feature(self, name):
        """A named feature with its position in the device frame, plus its raw
        fields. Each position is a number or a (low, high) range:
            y   along the length, from `from_top` / `from_bottom`
            x   across the width, from `from_centre` (+ = right, seen from the front)
        A position that is null in the YAML (not known yet) is left out."""
        try:
            f = dict(self.features[name])
        except KeyError:
            raise KeyError(f"{self.id} has no feature {name!r} (has {', '.join(self.features)})") from None
        L = self.dims["length"]
        conv = {"from_top": ("y", lambda v: L - v), "from_bottom": ("y", lambda v: v),
                "from_centre": ("x", lambda v: v)}
        for key, (axis, fn) in conv.items():
            v = f.get(key)
            if v is not None:
                f[axis] = (tuple(sorted(float(fn(x)) for x in v)) if isinstance(v, (list, tuple))
                           else float(fn(v)))
        f.setdefault("source", self.source)
        return f
