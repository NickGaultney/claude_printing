"""
The parts library: library/*.yaml is the only source of dimensions. The
loader turns a stable dotted id into an entry, built by the generator class
for its `kind`.

    from partkit import library
    esp = library.get("device.espressif.esp32_devkitc_38p")
    esp.dims["length"]          # 55.0
    esp.source_of("width")      # "estimated"
    esp.estimates()             # [("length", 55.0, note), ...] for the caliper checklist
    esp.dummy()                 # solid stand-in for fit checks (kind-specific)
    esp.shared                  # True: from the template's library/, not workshop/library/

Two folders are read, in this order: the shared library (library/*.yaml in
the template) and the user's own (workshop/library/*.yaml). Each file holds a
list under `entries:` (the subfolders, so printers/, are not read). An id may
appear only once across both. A new size of an existing kind is a new YAML
entry; no code. Which parts use an entry is not stored: the reference docs
find it by scanning the part scripts (refdocs.usage).

A new kind is a module in lib/partkit/kinds/ with a subclass of Entry
registered under the kind name:

    from ..library import Entry, register

    @register("countersunk_screw")
    class CountersunkScrew(Entry):
        def dummy(self): ...
        def cutter(self, at, axis, orientation, profile): ...

Modules in kinds/ are imported automatically.
"""

import importlib
import pkgutil
from functools import lru_cache
from pathlib import Path

import yaml

from .common import ROOT, workshop_dir

LIBRARY_DIR = ROOT / "library"                 # shared entries, part of the template
SOURCES = ("spec", "measured", "estimated")


def library_dirs():
    """(shared library, the workshop's library), in load order."""
    return (LIBRARY_DIR, workshop_dir() / "library")

KINDS = {}  # kind name -> Entry subclass


def register(kind):
    """Class decorator: build entries of this `kind` with the decorated class."""
    def deco(cls):
        if kind in KINDS:
            raise ValueError(f"kind {kind!r} is registered twice ({KINDS[kind].__name__}, {cls.__name__})")
        cls.kind_name = kind
        KINDS[kind] = cls
        return cls
    return deco


class Entry:
    """One library entry. Subclasses (one per kind) add the generators:
    `dummy()` (a solid for fit checks) and, for kinds that are cut into a
    part, `cutter(...)`. The raw YAML stays available as `raw`."""

    kind_name = None

    def __init__(self, raw, file):
        self.raw = raw
        self.file = file
        self.id = raw["id"]
        self.kind = raw["kind"]
        self.name = raw.get("name", self.id)
        self.imperial = raw.get("imperial")
        self.source = raw.get("source", "estimated")
        self.url = raw.get("url")
        self.date = raw.get("date")
        self.measured_with = raw.get("measured_with")
        self.notes = raw.get("notes", "")
        self.dims, self._dim_source, self._dim_note = {}, {}, {}
        for key, v in (raw.get("dimensions") or {}).items():
            if isinstance(v, dict):
                self.dims[key] = float(v["value"])
                self._dim_source[key] = v.get("source", self.source)
                self._dim_note[key] = v.get("note", "")
            else:
                self.dims[key] = float(v)
                self._dim_source[key] = self.source
        bad = {s for s in [self.source, *self._dim_source.values()] if s not in SOURCES}
        if bad:
            raise ValueError(f"{self.id} ({file.name}): source must be one of {SOURCES}, got {sorted(bad)}")

    @property
    def shared(self):
        """True for an entry from the template's library/, False for the workshop's own."""
        return Path(self.file).resolve().parent == LIBRARY_DIR.resolve()

    def source_of(self, dim):
        return self._dim_source[dim]

    def estimates(self):
        """(dimension, value, note) for every estimated dimension."""
        return [(k, self.dims[k], self._dim_note.get(k, "")) for k in self.dims
                if self._dim_source[k] == "estimated"]

    def dummy(self):
        raise NotImplementedError(f"kind {self.kind!r} has no dummy")

    def cutter(self, *args, **kwargs):
        raise NotImplementedError(f"kind {self.kind!r} has no cutter")

    def __repr__(self):
        return f"<{type(self).__name__} {self.id}>"


def _load_kinds():
    from . import kinds
    for m in pkgutil.iter_modules(kinds.__path__):
        importlib.import_module(f"{kinds.__name__}.{m.name}")


def _where(f):
    f = Path(f).resolve()
    for base in (ROOT, workshop_dir().parent):
        try:
            return f.relative_to(base.resolve()).as_posix()
        except ValueError:
            pass
    return str(f)


def load_library(directories=None):
    """{id: Entry} for every entry in <dir>/*.yaml of each directory
    (default: the shared library, then the workshop's)."""
    return _load(tuple(Path(d).resolve() for d in (directories or library_dirs())))


@lru_cache(maxsize=None)
def _load(directories):
    _load_kinds()
    entries = {}
    for f in (f for d in directories for f in sorted(d.glob("*.yaml"))):
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for raw in data.get("entries") or []:
            eid = raw.get("id")
            if eid in entries:
                raise ValueError(f"library id {eid!r} is defined twice "
                                 f"({_where(entries[eid].file)}, {_where(f)}); ids must be unique "
                                 "across the shared library and the workshop's")
            cls = KINDS.get(raw.get("kind"))
            if cls is None:
                raise ValueError(f"{eid} ({f.name}): unknown kind {raw.get('kind')!r} "
                                 f"(known: {', '.join(sorted(KINDS))})")
            entries[eid] = cls(raw, f)
    return entries


def get(entry_id):
    """The library entry with this id (an instance of its kind's class)."""
    lib = load_library()
    try:
        return lib[entry_id]
    except KeyError:
        raise KeyError(f"no library entry {entry_id!r} (have {', '.join(sorted(lib))})") from None
