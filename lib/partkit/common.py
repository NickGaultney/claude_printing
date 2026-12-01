"""Small helpers shared by the partkit modules (no partkit imports here)."""

import math
import os
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[2]   # the template: lib/, library/, reference/, tools/
WORKSHOP_ENV = "PARTKIT_WORKSHOP"


def workshop_dir():
    """The user's own workshop (projects/, library/, printer.yaml, reference/):
    $PARTKIT_WORKSHOP when set, else <template>/workshop. The template repo
    never tracks it; it is the user's own (private) git repo."""
    env = os.environ.get(WORKSHOP_ENV)
    return Path(env).resolve() if env else ROOT / "workshop"


def as_shape(x):
    """A cq.Shape for a Workplane (its shapes, compounded if several) or a Shape."""
    if isinstance(x, cq.Workplane):
        vals = [v for v in x.vals() if isinstance(v, cq.Shape)]
        return vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)
    return x


def unit(v):
    """v scaled to length 1 (a hole axis, an insert path)."""
    n = math.sqrt(sum(k * k for k in v))
    if n == 0:
        raise ValueError(f"direction {tuple(v)} has zero length")
    return tuple(k / n for k in v)
