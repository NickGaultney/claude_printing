"""
Printability checks for one declared part. Used by tools/check_all.py.

Each check returns a Check(column, status, text, detail). Status is "ok",
"warn" or "fail"; only "fail" fails the part. New checks (fit, ...) add a
function here and a column in check_all.COLUMNS.
"""

from dataclasses import dataclass

import numpy as np

from OCP.Standard import Standard_Failure
from OCP.StdFail import StdFail_NotDone

from .common import as_shape
from .fit import OVERLAP_TOL

BED_TOL = 0.3          # ignore down faces within this of the bed (the first layer)
ZMIN_TOL = 0.01        # how far zmin may sit from 0
STEEP_AREA_TOL = 1.0   # mm^2 of steep slope tolerated (tessellation slivers)
CEILING_AREA_TOL = 0.01
FLAT_NZ = -0.999       # n_z below this = flat ceiling
LAYER_STEP_TOL = 0.01  # bridge-layer step may differ from the profile layer height by this
# What a fit test may fail with and still be reported as a failed fit: an
# unknown device id (KeyError), a kind with no dummy (NotImplementedError), a
# bad value (ValueError), or an OpenCascade failure. Anything else (TypeError,
# NameError, AttributeError, ...) is a programming error and is raised.
FIT_ERRORS = (KeyError, ValueError, NotImplementedError, Standard_Failure, StdFail_NotDone)


@dataclass
class Check:
    column: str
    status: str        # ok | warn | fail
    text: str          # short table cell (without the status word)
    detail: str = ""   # longer explanation printed under the table

    @property
    def cell(self):
        word = {"ok": "ok", "warn": "WARN", "fail": "FAIL"}[self.status]
        return f"{word} {self.text}".strip()


def solid_of(wp):
    """(shape, solids) for a Workplane or Shape."""
    shape = as_shape(wp)
    return shape, shape.Solids()


def tessellated_faces(shape):
    """Tessellate a print-orientation shape for the face checks.

    Returns (area, normal, centroid, zmin): per-triangle areas (n,), unit
    normals (n, 3) and centroids (n, 3) as numpy arrays, and the lowest
    vertex z (the bed)."""
    V, T = shape.tessellate(0.05, 0.1)
    V = np.array([[v.x, v.y, v.z] for v in V])
    tri = V[np.array(T)]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(n, axis=1) / 2
    n = n / (2 * area + 1e-12)[:, None]
    return area, n, tri.mean(axis=1), V[:, 2].min()


def check_solid(shape, solids):
    if not shape.isValid():
        return Check("solid", "fail", "invalid", "The shape is not valid B-rep geometry.")
    if len(solids) != 1:
        return Check("solid", "fail", f"{len(solids)} solids",
                     "The part must be one solid; fuse or remove the loose pieces.")
    return Check("solid", "ok", "1 solid")


def check_on_bed(bb):
    if abs(bb.zmin) > ZMIN_TOL:
        return Check("on bed", "fail", f"zmin {bb.zmin:.3f}",
                     "The part does not sit at z = 0: check the orientation's lift.")
    return Check("on bed", "ok", "zmin 0")


def check_bed_size(bb, profile):
    bx, by, bz = profile.bed
    size = f"{bb.xlen:.1f}x{bb.ylen:.1f}x{bb.zlen:.1f}"
    flat_fits = (bb.xlen <= bx and bb.ylen <= by) or (bb.xlen <= by and bb.ylen <= bx)
    if not flat_fits or bb.zlen > bz:
        return Check("bed size", "warn", size,
                     f"Larger than the {profile.name} bed ({bx:.0f} x {by:.0f} x {bz:.0f} mm).")
    return Check("bed size", "ok", size)


def check_overhang(faces, profile, supports=""):
    """`supports`: the part's user-approved reason to print with supports
    (Part.supports). It turns a fail into a warning; nothing else does."""
    area, n, c, zmin = faces
    off_bed = c[:, 2] > zmin + BED_TOL
    flat = (n[:, 2] < FLAT_NZ) & off_bed
    limit = profile.max_overhang_deg + profile.tessellation_allowance_deg
    steep = (n[:, 2] < -np.sin(np.radians(limit))) & off_bed & ~flat
    a = area[steep].sum()
    if a > STEEP_AREA_TOL:
        zs = np.unique(np.round(c[steep, 2], 1))[:15].tolist()
        if supports:
            return Check("overhang", "warn", f"{a:.2f} mm2",
                         f"Needs supports (user-approved exception: {supports}).")
        return Check("overhang", "fail", f"{a:.2f} mm2",
                     f"Sloped overhang past {profile.max_overhang_deg:.0f} deg at z {zs}: "
                     "teardrop, chamfer or reorient.")
    return Check("overhang", "ok", f"{a:.2f} mm2")


def bridge_steps(bridge_layers):
    """Sorted distinct z steps between stacked bridge layers. A stack is the
    layers sharing one plan centre (a seat and the slot and square above it)."""
    stacks = {}
    for b in bridge_layers:
        stacks.setdefault((round(b.x, 2), round(b.y, 2)), set()).add(round(b.z, 3))
    steps = set()
    for zs in stacks.values():
        zs = sorted(zs)
        steps |= {round(hi - lo, 3) for lo, hi in zip(zs, zs[1:])}
    return sorted(steps)


def check_ceilings(faces, bridge_layers, layer_height):
    area, n, c, zmin = faces
    flat = (n[:, 2] < FLAT_NZ) & (c[:, 2] > zmin + BED_TOL)
    idx = np.nonzero(flat)[0]
    declared = np.array([any(b.accepts(*c[i]) for b in bridge_layers) for i in idx], dtype=bool)
    a_decl = area[idx[declared]].sum()
    bad = idx[~declared]
    a_bad = area[bad].sum()
    text = f"{a_bad:.2f} mm2" + (f" (+{a_decl:.2f} declared)" if a_decl > CEILING_AREA_TOL else "")
    if a_bad > CEILING_AREA_TOL:
        zs = np.unique(np.round(c[bad, 2], 2))[:15].tolist()
        return Check("ceilings", "fail", text,
                     f"Undeclared flat ceilings at z {zs}. Use stepped bridge layers and "
                     "declare them (BridgeLayer), or remove the ceiling.")
    detail = ""
    if a_decl > CEILING_AREA_TOL:  # an info line, so the layer heights can be read off
        zs = np.unique(np.round(c[idx[declared], 2], 2)).tolist()
        detail = "bridge layers at z " + "/".join(f"{z:.2f}" for z in zs)
    off = [s for s in bridge_steps(bridge_layers) if abs(s - layer_height) > LAYER_STEP_TOL]
    if off:  # prints, but each bridge layer is not one layer: a warning, not a failure
        steps = "/".join(f"{s:.2f}" for s in off)
        return Check("ceilings", "warn", text,
                     f"bridge layers {steps} mm, profile layer {layer_height:.2f} mm; "
                     "fix at next redesign" + (f" ({detail})" if detail else ""))
    return Check("ceilings", "ok", text, detail)


def check_material(part, profile):
    try:
        part.material_profile(profile)
    except KeyError as e:
        return Check("material", "fail", part.material, str(e))
    return Check("material", "ok", part.material)


def check_fit(part):
    """Device dummy overlap seated and along the path (model coordinates), for
    every declared fit test. The cell sums them; the detail names each failure."""
    tests = part.fit_tests
    if not tests:
        return Check("fit", "ok", "no device")
    seated = path = allowed = 0.0
    where = []
    for fit in tests:
        try:
            r = fit.measure(part.model)
        except FIT_ERRORS as e:  # a bad declaration or a kernel failure; code bugs propagate
            return Check("fit", "fail", "error", f"fit test for {fit.device} could not run: {e!r}")
        seated, path, allowed = seated + r.seated, max(path, r.path), allowed + r.allowed
        if r.seated > OVERLAP_TOL:
            where.append(f"{r.seated:.2f} mm^3 with {fit.device} seated (pocket too small?)")
        if r.path > OVERLAP_TOL:
            where.append(f"{r.path:.2f} mm^3 at {r.path_at:.1f} mm along the path {fit.path} "
                         f"for {fit.device} (exit blocked?)")
    text = f"seated {seated:.2f} / path {path:.2f} mm3"
    if len(tests) > 1:
        text += f" ({len(tests)} devices)"
    if allowed > OVERLAP_TOL:
        text += f" (+{allowed:.2f} allowed)"
    if not where:
        return Check("fit", "ok", text)
    return Check("fit", "fail", text, "Device overlaps the part: " + "; ".join(where)
                 + ". Declare intended interference with AllowedOverlap.")


def check_part(part, profile):
    """All printability checks for one Part, in table-column order."""
    shape, solids = solid_of(part.print_shape())
    bb = shape.BoundingBox()
    faces = tessellated_faces(shape)
    return [
        check_material(part, profile),
        check_solid(shape, solids),
        check_on_bed(bb),
        check_bed_size(bb, profile),
        check_overhang(faces, profile, part.supports),
        check_ceilings(faces, part.all_bridge_layers, profile.layer_height),
        check_fit(part),
    ]
