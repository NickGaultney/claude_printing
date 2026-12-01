"""
panel_component: something mounted through a hole in a wall of an
enclosure: a jack or rotary encoder held by a nut (round hole), or a
snap-in rocker switch (rectangular cutout).

Panel frame (the cutter and the dummy share it): origin at the centre of
the hole on the panel's OUTER face, +Z out of the panel, the body behind it
along -Z. For a sideways hole the cutter turns the frame so +Y is print up
(as for every library cutter); a rectangular cutout is cut_w along X and
cut_h along Y.

    hole = library.get("device.generic.kcd1_rocker").cutter(
        at=(x, Y_OUT, z),       # model point on the panel's outer face
        axis=(0, 1, 0),         # model direction from outside to inside
        orientation=ORIENTATION,
        panel=WALL)             # the wall's thickness there
    body = body.cut(hole.shape)
    PART = Part(..., cuts=[hole])

Printability, when the hole runs sideways in the print:
- round holes are teardrops (peak up), like every library cutter;
- a rectangular cutout keeps its exact size on the outer face, and its top
  edge rises at 45 deg toward the inside (a sloped ceiling across the wall,
  not a flat bridge).
A wall thicker than `max_panel` is thinned from the inside around the hole
(a recess `recess_margin` bigger all round), so the nut or the snap clips
still reach.

Dimensions:
    hole_d, or cut_w and cut_h     the panel hole
    max_panel                      thickest panel it mounts in
    recess_margin                  recess around the hole for thick walls (optional)
    body_w, body_h, body_d         envelope behind the panel (X, Y, and depth
                                   from the panel's OUTER face)
    body_cx, body_cy               envelope centre offset from the hole (optional)
    front_w, front_h, front_t      bezel outside the panel (snap-in parts)
`mount`: back = pushed through from inside, nut on the outside (the dummy
leaves the nut off, so a fit test can pull it back inward); front = snapped
in from outside (the dummy includes the bezel; it comes out outward).
"""

import cadquery as cq

from ..cutter import Cut, Section, _plane, make_cut, situation
from ..library import Entry, register
from ..profile import load_profile

BODY = {"max_panel", "body_w", "body_h", "body_d"}
DUMMY_PANEL = 3.0     # panel thickness the dummy assumes
THREAD_SLACK = 0.2    # the dummy's thread is this much under the hole radius


@register("panel_component")
class PanelComponent(Entry):
    def __init__(self, raw, file):
        super().__init__(raw, file)
        d = self.dims
        missing = BODY - set(d)
        self.round = "hole_d" in d
        if not self.round:
            missing |= {"cut_w", "cut_h"} - set(d)
        self.mount = raw.get("mount", "back")
        if self.mount not in ("back", "front"):
            raise ValueError(f"{self.id}: mount must be back or front, got {self.mount!r}")
        if self.mount == "front":
            missing |= {"front_w", "front_h", "front_t"} - set(d)
        if missing:
            raise ValueError(f"{self.id}: panel_component needs dimensions {sorted(missing)}")
        self.datum = raw.get("datum", "")
        self.features = dict(raw.get("features") or {})

    # -- the hole -------------------------------------------------------------
    def _rect_prism(self, w, h, z_out, z_in, slope):
        """A w x h rectangle from z_out down to z_in (panel frame). With
        `slope`, its +Y edge rises 45 deg going inward (-Z)."""
        t = z_out - z_in
        if slope:
            pts = [(-h / 2, z_out), (h / 2, z_out), (h / 2 + t, z_in), (-h / 2, z_in)]
        else:
            pts = [(-h / 2, z_out), (h / 2, z_out), (h / 2, z_in), (-h / 2, z_in)]
        # "YZ" plane: local x = frame Y, local y = frame Z, extruded along frame X.
        return (cq.Workplane("YZ", origin=(-w / 2, 0, 0)).polyline(pts).close().extrude(w).val())

    def cutter(self, at, axis, orientation, profile=None, panel=3.0, bore=1.0):
        """The hole (and recess, for a wall thicker than max_panel) as a partkit.Cut."""
        profile = profile or load_profile()
        d = self.dims
        deep = panel + bore                       # how far past the inner face the cut runs
        thin = panel > d["max_panel"] + 1e-9 and d.get("recess_margin", 0) > 0
        m = d.get("recess_margin", 0.0)
        if self.round:
            r = d["hole_d"] / 2
            sections = [Section(-deep, r, bore, r)]
            if thin:
                sections.append(Section(-deep, r + m, -d["max_panel"], r + m))
            return make_cut(self.id, sections, at, axis, orientation, profile)
        where = situation(axis, orientation)
        slope = where == "sideways"
        local = self._rect_prism(d["cut_w"], d["cut_h"], bore, -deep, slope)
        if thin:
            recess = self._rect_prism(d["cut_w"] + 2 * m, d["cut_h"] + 2 * m, -d["max_panel"], -deep, slope)
            local = local.fuse(recess)
        local = local.clean()
        shape = local.moved(cq.Location(_plane(at, axis, orientation)))
        return Cut(entry_id=self.id, situation=where, shape=cq.Workplane("XY").add(shape))

    # -- the stand-in for fit checks ------------------------------------------
    def dummy(self, panel=DUMMY_PANEL):
        """The part in the panel frame: the body behind a `panel` mm wall,
        what passes through the hole, and (snap-in parts) the bezel."""
        d = self.dims
        cx, cy = d.get("body_cx", 0.0), d.get("body_cy", 0.0)
        if self.round:
            body = cq.Solid.makeBox(d["body_w"], d["body_h"], d["body_d"] - panel,
                                    cq.Vector(cx - d["body_w"] / 2, cy - d["body_h"] / 2, -d["body_d"]))
            thread = cq.Solid.makeCylinder(d["hole_d"] / 2 - THREAD_SLACK, panel, cq.Vector(0, 0, -panel))
            out = body.fuse(thread)
        else:
            out = cq.Solid.makeBox(d["body_w"], d["body_h"], d["body_d"],
                                   cq.Vector(cx - d["body_w"] / 2, cy - d["body_h"] / 2, -d["body_d"]))
        if self.mount == "front":
            bezel = cq.Solid.makeBox(d["front_w"], d["front_h"], d["front_t"],
                                     cq.Vector(-d["front_w"] / 2, -d["front_h"] / 2, 0))
            out = out.fuse(bezel)
        return cq.Workplane("XY").add(out.clean())
