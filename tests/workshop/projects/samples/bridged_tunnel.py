"""
Sample (must PASS): a flat ceiling that is declared as a bridge layer.

The same block as _fixtures/ceiling.py (30 x 20 x 15 mm on its back face,
a 10 x 5 mm tunnel along X), but the tunnel roof is declared with a
BridgeLayer, so check-all accepts it. The selftest empties the declared
list in a temp copy and expects the ceilings column to fail.

Test-only. No export.
"""

import sys
from pathlib import Path

import cadquery as cq

# partkit is in the template's lib/, in a folder somewhere above this script
sys.path.insert(0, str(next((p / "lib" for p in Path(__file__).resolve().parents
                             if (p / "lib" / "partkit").is_dir()), Path("lib"))))
from partkit import BridgeLayer, Orientation, Part  # noqa: E402

TUNNEL_Z, TUNNEL_H = 3.0, 5.0          # tunnel floor height and tunnel height
ORIENTATION = Orientation.back_face_down()

block = (cq.Workplane("XY").box(30, 20, 15, centered=(True, True, False))
         .cut(cq.Workplane("XY").box(40, 10, TUNNEL_H, centered=(True, True, False)).translate((0, 0, TUNNEL_Z))))

BRIDGE_LAYERS = [BridgeLayer.from_model(ORIENTATION, (0, 0, TUNNEL_Z + TUNNEL_H), radius=16,
                                        note="tunnel roof, 10 mm span")]

PART = Part(name="sample_bridged", version=1, material="PLA", orientation=ORIENTATION,
            model=block, bridge_layers=BRIDGE_LAYERS)
