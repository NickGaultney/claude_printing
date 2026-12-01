"""
Printer profile: the printer's facts and per-material fits.

Base profiles live in the template, library/printers/<name>.yaml. The user's
own printer is workshop/printer.yaml: `base: <name>` plus anything that
differs on their machine (measured clearances, the calibration log), merged
on top of the base key by key. Without `base:` it must be a complete
profile. Without a workshop, the default base is used.

    from partkit import load_profile
    p = load_profile()                 # the workshop's printer
    p.layer_height                     # 0.15
    p.fit("PLA", "slide").clearance    # 0.3
    load_profile("prusa_mk3")          # a base profile as shipped
"""

from dataclasses import dataclass, field
from functools import lru_cache

import yaml

from .common import ROOT, workshop_dir

PRINTERS_DIR = ROOT / "library" / "printers"
DEFAULT_PRINTER = "prusa_mk3"


def printer_file():
    """The workshop's own printer profile."""
    return workshop_dir() / "printer.yaml"


@dataclass(frozen=True)
class Fit:
    name: str
    clearance: float              # per side, mm; negative = interference (TPU)
    depth_clearance: float = 0.0
    source: str = "estimated"     # spec | measured | estimated
    extras: dict = field(default_factory=dict)  # crush_rib, use, date, filament, ...

    def __getattr__(self, key):
        if key == "extras":
            raise AttributeError(key)
        try:
            return self.extras[key]
        except KeyError:
            raise AttributeError(key) from None


@dataclass(frozen=True)
class Material:
    name: str
    min_wall: float
    min_wall_load: float
    use: str
    fits: dict  # name -> Fit


@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    nozzle_d: float
    layer_height: float
    line_width: float
    bed: tuple            # (x, y, z) mm
    max_overhang_deg: float
    tessellation_allowance_deg: float
    materials: dict       # name -> Material
    raw: dict             # the whole YAML (merged), for reference-only fields
    source: str = ""      # where it came from, e.g. "workshop/printer.yaml on library/printers/prusa_mk3.yaml"

    def material(self, name):
        try:
            return self.materials[name]
        except KeyError:
            raise KeyError(f"material {name!r} is not in printer profile {self.id} "
                           f"(has {', '.join(self.materials)})") from None

    def fit(self, material, fit):
        m = self.material(material)
        try:
            return m.fits[fit]
        except KeyError:
            raise KeyError(f"{material} has no {fit!r} fit (has {', '.join(m.fits)})") from None


def _fit(name, d):
    d = dict(d)
    return Fit(name=name, clearance=float(d.pop("clearance")),
               depth_clearance=float(d.pop("depth_clearance", 0.0)),
               source=d.pop("source", "estimated"), extras=d)


def _merge(base, over):
    """`over` on top of `base`: dicts merge key by key, anything else replaces."""
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def _read(path):
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _base(name):
    path = PRINTERS_DIR / f"{name}.yaml"
    if not path.is_file():
        have = ", ".join(sorted(p.stem for p in PRINTERS_DIR.glob("*.yaml")))
        raise FileNotFoundError(f"no base printer profile {name!r} in library/printers/ (have {have})")
    return _read(path)


def load_profile(name=None):
    """The workshop's printer (name=None), or a base profile from library/printers/ by name."""
    own = printer_file()
    if name is None and own.is_file():
        return _load_profile(own.resolve(), None)
    return _load_profile(None, name or DEFAULT_PRINTER)


@lru_cache(maxsize=None)
def _load_profile(own_file, base_name):
    if own_file is not None:                      # the workshop's printer.yaml
        own = _read(own_file)
        base = own.pop("base", None)
        raw = _merge(_base(base), own) if base else own
        source = "workshop/printer.yaml" + (f" on library/printers/{base}.yaml" if base else "")
    else:
        raw, source = _base(base_name), f"library/printers/{base_name}.yaml"
    materials = {
        m: Material(name=m, min_wall=float(d["min_wall"]), min_wall_load=float(d["min_wall_load"]),
                    use=d.get("use", ""), fits={f: _fit(f, fd) for f, fd in d["fits"].items()})
        for m, d in raw["materials"].items()
    }
    bed = raw["bed"]
    return Profile(
        id=raw["id"], name=raw["name"], nozzle_d=float(raw["nozzle_d"]),
        layer_height=float(raw["layer_height"]), line_width=float(raw["line_width"]),
        bed=(float(bed["x"]), float(bed["y"]), float(bed["z"])),
        max_overhang_deg=float(raw["rules"]["max_overhang_deg"]),
        tessellation_allowance_deg=float(raw["rules"]["tessellation_allowance_deg"]),
        materials=materials, raw=raw, source=source,
    )
