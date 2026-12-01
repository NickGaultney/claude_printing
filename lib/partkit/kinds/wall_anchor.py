"""
wall_anchor: advice entries for what goes in the wall behind a part (plastic
or self-drilling drywall anchors). Notes only: the anchor sits in the wall
and the screw passes through the part's own clearance hole, so there is no
cutter or dummy.
"""

from ..library import Entry, register


@register("wall_anchor")
class WallAnchor(Entry):
    def cutter(self, *args, **kwargs):
        raise NotImplementedError(f"{self.id} is a wall anchor (notes only): "
                                  "cut the screw's hole instead")
