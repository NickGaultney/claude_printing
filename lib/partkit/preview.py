"""
Three-view preview PNG for a declared Part.

    render(part, profile, out_dir) -> Path of preview_<out_name>.png

Views, each labeled with the overall size:
  1. on the wall: part.model in modeling coordinates (wall = XY, +Y up,
     +Z out of the wall), with the wall plane drawn behind it;
  2. on the bed: part.print_shape() centred on the printer bed outline
     (profile.bed), to scale;
  3. with the device: the part (see-through) and part.fit.seated_dummy(),
     where the fit test seats it. Parts without a fit test say so.

The file name follows the version rule through part.out_name, so a newer
version never writes over an older version's preview.
"""

from pathlib import Path

import cadquery as cq
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

from .common import as_shape as _shape  # noqa: E402

PART_RGB = np.array([0.35, 0.55, 0.80])
DEVICE_RGB = np.array([0.95, 0.55, 0.15])
BED_LIGHT = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])
LIGHT = np.array([0.35, 0.6, 0.7]) / np.linalg.norm([0.35, 0.6, 0.7])


def preview_path(part, out_dir):
    return Path(out_dir) / f"preview_{part.out_name}.png"


def _polys(shape, offset=(0, 0, 0)):
    verts, tris = _shape(shape).tessellate(0.1, 0.2)
    V = np.array([[v.x, v.y, v.z] for v in verts]) + np.asarray(offset, float)
    return V[np.array(tris)]


def _colors(polys, rgb, alpha=1.0, light=LIGHT):
    n = np.cross(polys[:, 1] - polys[:, 0], polys[:, 2] - polys[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    shade = 0.35 + 0.65 * np.clip(np.abs(n @ light), 0, 1)
    return np.c_[shade[:, None] * rgb, np.full(len(polys), alpha)]


def _size(polys):
    pts = polys.reshape(-1, 3)
    return pts.min(0), pts.max(0)


def _fmt(lo, hi):
    return " x ".join(f"{v:.1f}" for v in hi - lo).replace(" x ", " × ") + " mm"


def _cube_limits(ax, lo, hi, pad=0.08):
    centre, half = (lo + hi) / 2, (hi - lo).max() / 2 * (1 + pad)
    for setlim, c in zip((ax.set_xlim, ax.set_ylim, ax.set_zlim), centre):
        setlim(c - half, c + half)
    ax.set_box_aspect((1, 1, 1))


def _wall(lo, hi, margin):
    x0, x1, y0, y1 = lo[0] - margin, hi[0] + margin, lo[1] - margin, hi[1] + margin
    return np.array([[[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0]]])


def _draw(ax, backdrop, backdrop_rgba, polys, colors, title):
    """The backdrop (wall or bed) is always drawn behind the part: mplot3d's
    depth sort would otherwise put the big plane in front of some faces."""
    ax.computed_zorder = False
    ax.add_collection3d(Poly3DCollection(backdrop, facecolors=[backdrop_rgba], edgecolor="none", zorder=1))
    ax.add_collection3d(Poly3DCollection(polys, facecolors=colors, edgecolor="none", zorder=2))
    ax.axis("off")
    ax.set_title(title, fontsize=10, loc="center")


def _wall_view(ax):
    # vertical_axis="y": +Y (up the wall) is screen-up; look from in front, up and to the left.
    ax.view_init(elev=22, azim=-35, vertical_axis="y")


def render(part, profile, out_dir):
    """Write the three-view preview for `part` and return its path."""
    dst = preview_path(part, out_dir)
    model = _polys(part.model)
    lo, hi = _size(model)
    margin = 0.15 * (hi - lo)[:2].max()
    wall = _wall(lo, hi, margin)
    wall_c = (0.86, 0.84, 0.80, 1.0)

    fig = plt.figure(figsize=(15, 5.6))
    fig.suptitle(f"{part.out_name}  ({part.material}, prints {part.orientation.name.replace('_', ' ')})",
                 fontsize=13, fontweight="bold")

    # 1. On the wall
    ax = fig.add_subplot(1, 3, 1, projection="3d")
    _draw(ax, wall, wall_c, model, _colors(model, PART_RGB),
          f"1. On the wall (grey)\nW × H × D = {_fmt(lo, hi)}")
    _cube_limits(ax, np.r_[lo[:2] - margin, min(lo[2], 0)], np.r_[hi[:2] + margin, hi[2]])
    _wall_view(ax)

    # 2. On the bed, to scale, centred like PrusaSlicer's arrange
    bx, by, _ = profile.bed
    pr = _polys(part.print_shape())
    plo, phi = _size(pr)
    pr = pr + np.array([bx / 2 - (plo[0] + phi[0]) / 2, by / 2 - (plo[1] + phi[1]) / 2, 0])
    bed = np.array([[[0, 0, 0], [bx, 0, 0], [bx, by, 0], [0, by, 0]]], float)
    ax = fig.add_subplot(1, 3, 2, projection="3d")
    _draw(ax, bed, (0.90, 0.90, 0.90, 1.0), pr, _colors(pr, PART_RGB, light=BED_LIGHT),
          f"2. On the {profile.name} bed ({bx:.0f} × {by:.0f} mm outline)\n"
          f"X × Y × Z = {_fmt(plo, phi)}")
    ax.plot([0, bx, bx, 0, 0], [0, 0, by, by, 0], [0, 0, 0, 0, 0], color="0.25", lw=1.2)
    zt = max(phi[2] - plo[2], 20.0)
    ax.set_xlim(0, bx), ax.set_ylim(0, by), ax.set_zlim(0, zt)
    ax.set_box_aspect((bx, by, zt), zoom=0.92)
    ax.view_init(elev=32, azim=-60)

    # 3. With the device seated
    ax = fig.add_subplot(1, 3, 3, projection="3d")
    tests = part.fit_tests
    if not tests:
        _draw(ax, wall, wall_c, model, _colors(model, PART_RGB),
              "3. With the device\n(no fit test declared)")
        dlo, dhi = lo, hi
    else:
        dummies = [_polys(f.seated_dummy()) for f in tests]
        dummy = np.concatenate(dummies)
        dlo, dhi = _size(dummy)
        if len(tests) == 1:
            title = (f"3. With the device seated (orange)\n{tests[0].entry().name}\n"
                     f"device {_fmt(dlo, dhi)}, comes out {_fmt_path(tests[0].path)}")
        else:
            paths = sorted({_fmt_path(f.path) for f in tests})
            title = (f"3. With the {len(tests)} devices seated (orange)\n"
                     f"bounds {_fmt(dlo, dhi)}, they come out {' / '.join(paths)}")
        _draw(ax, wall, wall_c, [*model, *dummy],
              np.vstack([_colors(model, PART_RGB, alpha=0.28), _colors(dummy, DEVICE_RGB)]),
              title)
    alo, ahi = np.minimum(lo, dlo), np.maximum(hi, dhi)
    _cube_limits(ax, np.r_[alo[:2] - margin, min(alo[2], 0)], np.r_[ahi[:2] + margin, ahi[2]])
    _wall_view(ax)

    fig.subplots_adjust(left=0.01, right=0.99, bottom=0.02, top=0.86, wspace=0.02)
    fig.savefig(dst, dpi=100)
    plt.close(fig)
    return dst


def _fmt_path(v):
    names = {(1, 0, 0): "+X", (-1, 0, 0): "-X", (0, 1, 0): "+Y (up)", (0, -1, 0): "-Y (down)",
             (0, 0, 1): "+Z (off the wall)", (0, 0, -1): "-Z (into the wall)"}
    return names.get(tuple(int(round(k)) for k in v) if all(abs(k - round(k)) < 1e-9 for k in v) else None,
                     str(tuple(v)))
