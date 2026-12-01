"""
partkit: the part declaration, the printer profile, the parts library, fit
tests and the printability checks shared by every part script and
tools/check_all.py.

Part scripts find lib/ in a folder above them and put it on sys.path (see
templates/part_template.py), then:

    from partkit import Part, Orientation, BridgeLayer, FitTest, AllowedOverlap, export
    from partkit import library          # library.get("screw.wood.10")
"""

from . import library
from .cutter import Cut
from .fit import AllowedOverlap, FitTest
from .part import BridgeLayer, Orientation, Part, export
from .profile import Fit, Material, Profile, load_profile

__all__ = ["BridgeLayer", "Orientation", "Part", "export",
           "Fit", "Material", "Profile", "load_profile",
           "FitTest", "AllowedOverlap", "library", "Cut"]
