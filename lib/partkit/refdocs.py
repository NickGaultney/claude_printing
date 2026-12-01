"""
Generated reference docs: workshop/reference/*.md are rebuilt from the
library YAML (shared and the workshop's own), the printer profile and the
workshop's part scripts, so the docs can't disagree with the code.
tools/check_all.py calls `regenerate()` on every run.

They are whole generated files: never edit them. Hand-written know-how
lives in the template's reference/*.md, which nothing here touches (so a
`git pull` of the template never conflicts with a run).

"Used in" is found, not stored: every part script in workshop/projects/
(not the `_`-prefixed test folders) that names a library id in quotes
(`library.get("screw.wood.10")`, `DEVICE = "device.x.y"`) uses it.
"""

import re
from pathlib import Path

from .common import workshop_dir
from .library import load_library
from .profile import load_profile

# Column labels for dimension names; an unknown name is shown as `name`.
DIM_LABELS = {
    "clearance_d": "Clearance hole Ø", "csk_d": "Countersink Ø", "csk_angle": "Countersink angle",
    "seat_d": "Seat Ø", "driver_d": "Driver counterbore Ø",
    "thread_d": "Thread OD", "head_d": "Head Ø", "washer_d": "Washer Ø", "head_h": "Head height",
    "length": "Length", "width": "Width", "thickness": "Thickness", "corner_r": "Corner radius",
}
ANGLE_DIMS = {"csk_angle"}
FIT_META = {"use", "source", "date", "filament", "measured_with"}
QUOTED_ID = re.compile(r"""["']([a-z0-9_]+(?:\.[a-z0-9_]+)+)["']""")


def num(v):
    """15.0 -> '15.0', 0.25 -> '0.25', 0.3 -> '0.3'."""
    s = f"{float(v):.2f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def _dim(entry, key):
    v = entry.dims[key]
    s = f"{v:g}°" if key in ANGLE_DIMS else num(v)
    return s + (" *est.*" if entry.source_of(key) == "estimated" else "")


def _table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def _one_line(text):
    return " ".join(str(text or "").split())


def usage(projects_dir=None, ids=None):
    """{library id: ["project/script", ...]} for the part scripts that name it."""
    projects_dir = Path(projects_dir or workshop_dir() / "projects")
    ids = set(ids if ids is not None else load_library())
    found = {}
    if not projects_dir.is_dir():
        return found
    for py in sorted(projects_dir.glob("*/*.py")):
        if py.parent.name.startswith(("_", ".")):
            continue
        text = py.read_text(encoding="utf-8", errors="replace")
        for eid in {m.group(1) for m in QUOTED_ID.finditer(text)} & ids:
            found.setdefault(eid, []).append(f"{py.parent.name}/{py.stem}")
    return found


class _Ctx:
    def __init__(self):
        self.lib = load_library()
        self.used = usage(ids=self.lib)

    def entries_in(self, yaml_name):
        return [e for e in self.lib.values() if e.file.name == yaml_name]

    def used_in(self, entry):
        return ", ".join(f"`{u}`" for u in self.used.get(entry.id, [])) or "—"


def _origin(entry):
    return "shared" if entry.shared else "yours"


def gen_screws(ctx):
    lines = ["Hole and screw sizes from `library/hardware.yaml` (shared) and",
             "`workshop/library/hardware.yaml` (yours). Hole columns are what the cutters",
             "make; *est.* marks a nominal catalogue value that hasn't been measured.",
             "Know-how (driver clearance, seats, anchors): `reference/fasteners.md`.", ""]
    by_kind = {}
    for e in ctx.entries_in("hardware.yaml"):
        by_kind.setdefault(e.kind, []).append(e)
    if not by_kind:
        lines.append("No hardware entries yet.")
    for kind, entries in by_kind.items():
        dims = list(dict.fromkeys(k for e in entries for k in e.dims))
        lines += [f"## {kind}", ""]
        if dims:
            header = (["Screw", "id"] + [DIM_LABELS.get(k, f"`{k}`") for k in dims]
                      + ["Source", "Library", "Used in"])
            rows = [[e.name, f"`{e.id}`"] + [_dim(e, k) if k in e.dims else "—" for k in dims]
                    + [e.source, _origin(e), ctx.used_in(e)] for e in entries]
            lines += _table(header, rows)
        else:
            lines += [f"- `{e.id}`: {e.name} ({_origin(e)}; used in {ctx.used_in(e)})" for e in entries]
        lines.append("")
    return lines


def _position(f):
    for key, where in (("from_top", "below the top end"), ("from_bottom", "above the bottom end"),
                       ("from_centre", "from the centre")):
        v = f.get(key)
        if v is None:
            continue
        if isinstance(v, (list, tuple)):
            return f"{num(v[0])}–{num(v[1])} mm {where}"
        return f"{num(v)} mm {where}"
    return "—"


def gen_devices(ctx):
    lines = ["Sizes from `library/devices.yaml` (shared) and `workshop/library/devices.yaml`",
             "(yours), in mm. **Source**: *spec* (manufacturer), *measured* (calipers) or",
             "*estimated* (from a photo). The datum is where feature positions are measured from.", ""]
    entries = ctx.entries_in("devices.yaml")
    if not entries:
        lines.append("No device entries yet: add one with `/add-to-library`.")
    for e in entries:
        raw = e.raw
        lines += [f"## {e.name}", "", f"`{e.id}` ({e.kind}, {_origin(e)}), used in {ctx.used_in(e)}.", ""]
        rows = [[DIM_LABELS.get(k, k) + f" (`{k}`)", num(e.dims[k]), e.source_of(k),
                 _one_line(e._dim_note.get(k, ""))] for k in e.dims]
        lines += _table(["Dimension", "Value", "Source", "Note"], rows)
        for k, v in (raw.get("properties") or {}).items():
            lines.append(f"\nProperty `{k}`: {v}")
        lines.append("")
        if raw.get("datum"):
            lines += [f"Datum: {_one_line(raw['datum'])}", ""]
        feats = raw.get("features") or {}
        if feats:
            rows = [[f"`{n}`", _position(f), f.get("face", "—"), f.get("source", e.source),
                     _one_line(f.get("note", ""))] for n, f in feats.items()]
            lines += _table(["Feature", "Position", "Face", "Source", "Note"], rows) + [""]
        if e.notes:
            lines += [_one_line(e.notes), ""]
        urls = e.url if isinstance(e.url, list) else [e.url] if e.url else []
        if urls:
            lines += ["Sources:"] + [f"- {u}" for u in urls] + [""]
    return lines


def gen_fits(ctx):
    p = load_profile()
    lines = [f"From {p.source}: {p.name}, {num(p.nozzle_d)} mm nozzle, {num(p.layer_height)} mm layers. "
             "Clearances are per side; negative = interference (TPU stretches over the device).",
             "Rules of thumb: `reference/fit-and-clearance.md`.", ""]
    rows = []
    for m in p.materials.values():
        for f in m.fits.values():
            extras = ", ".join(f"{k} {num(v) if isinstance(v, (int, float)) else v}"
                               for k, v in f.extras.items() if k not in FIT_META) or "—"
            src = " ".join(str(x) for x in (f.source, f.extras.get("date"), f.extras.get("filament")) if x)
            rows.append([m.name, f.name, num(f.clearance), num(f.depth_clearance) if f.depth_clearance else "—",
                         extras, src, _one_line(f.extras.get("use", ""))])
    lines += _table(["Material", "Fit", "Clearance", "Depth clearance", "Extras", "Source", "Use"], rows)
    lines += ["", "## Walls per material", ""]
    lines += _table(["Material", "Min wall", "Min wall (load-bearing)", "Use"],
                    [[m.name, num(m.min_wall), num(m.min_wall_load), _one_line(m.use)]
                     for m in p.materials.values()])
    log = p.raw.get("calibration_log") or []
    lines += ["", "## Calibration coupon results", ""]
    if not log:
        lines.append("No coupon has been logged yet (`calibration_log` in `workshop/printer.yaml` is empty).")
    else:
        def pair(d):
            d = d or {}
            return " / ".join("—" if d.get(k) is None else num(d[k]) for k in ("snug", "slides"))

        def holes(d):
            got = {k: v for k, v in (d or {}).items() if v is not None}
            return ", ".join(f"{k} {num(v)}" for k, v in got.items()) or "—"

        rows = []
        for e in log:
            measured = e.get("date") is not None
            rows.append([e.get("material", "?"), e.get("date") or "not measured yet", e.get("filament") or "—",
                         e.get("coupon") or "—", pair(e.get("peg")), pair(e.get("slide")), holes(e.get("holes")),
                         _one_line(e.get("csk")) or "—", _one_line(e.get("teks")) or "—",
                         _one_line(e.get("notes")) or ("—" if measured else "print and measure the coupon")])
        lines += _table(["Material", "Date", "Filament", "Coupon", "Peg snug / slides", "Slide snug / slides",
                         "Holes (v = vertical, s = sideways)", "Countersink", "Teks seat", "Notes"], rows)
    return lines


# doc -> (title, generator)
DOCS = {
    "fasteners.md": ("Fasteners", gen_screws),
    "devices.md": ("Devices", gen_devices),
    "fit-and-clearance.md": ("Fit and clearance", gen_fits),
}
BANNER = ("<!-- Generated by tools/check_all.py from the library YAML, the printer profile and "
          "the part scripts. Do not edit: edit the YAML and run check-all. -->")


def regenerate(reference_dir=None):
    """Write workshop/reference/*.md. Returns the paths that changed, or None
    when there is no workshop (nothing to write into)."""
    if reference_dir is None:
        if not workshop_dir().is_dir():
            return None
        reference_dir = workshop_dir() / "reference"
    reference_dir = Path(reference_dir)
    reference_dir.mkdir(parents=True, exist_ok=True)
    ctx = _Ctx()
    changed = []
    for doc, (title, gen) in DOCS.items():
        path = reference_dir / doc
        new = "\n".join([f"# {title}", "", BANNER, "", *gen(ctx)]).rstrip() + "\n"
        old = path.read_text(encoding="utf-8") if path.is_file() else None
        if new != old:
            path.write_text(new, encoding="utf-8", newline="\n")
            changed.append(path)
    return changed
