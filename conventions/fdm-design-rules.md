# FDM design rules (no supports)

Every part must print without supports. Decide the print orientation first,
then shape the part around it.

The one exception: the user explicitly approves supports for a part (for
example a replica that must match an original's shape). Declare it with
`Part(supports="<what needs them and why>")` and record it in the project
README; check-all then warns on that part's overhangs instead of failing.
Never set it on your own to get a part to pass.

## Orientation

- Pick the orientation that puts the largest flat face on the bed and
  turns the walls vertical. Wall mounts usually print:
  - **front face down:** the window and frame are the first layers, and the
    pocket opens upward.
  - **standing on the bottom end or floor:** good for slide-ins and cradles,
    parts that are mostly walls and channels. Tall and thin parts need a
    brim (5 mm).
  - **back face down:** avoid this when the part has a front frame or lips.
    Every lip becomes a floating overhang or a long bridge (a slide-in printed
    this way fails in the slicer).
- Export the STL/STEP already in print orientation, so the user never has to
  rotate it in the slicer.

## Overhangs

- Keep every downward-facing surface at **45° from vertical or less**.
- Holes that run sideways in the print use a **teardrop** profile: a 45°
  peak pointing up (+Z in the print). Library cutters
  (`library.get(id).cutter(...)`) make them automatically from the part's
  declared orientation.
- Countersinks: a 90° included angle (45° per side) is fine when the cone
  widens toward the top of the print.
- Finger notches and scoops: use a **45° wedge**. Use a round scoop only when
  everything on it faces up in the print orientation.
- Bed edges: **chamfer** them (45°), don't fillet them. A fillet on a bed
  edge prints as an overhang. Fillet only the edges away from the bed.
  `BoxSelector` helps pick them.

## Bridges and ceilings

- Avoid bridges. When a flat ceiling can't be avoided (for example a flat
  screw-head seat at the bottom of a counterbore in a face-down print), use
  **stepped sacrificial bridge layers**:
  - a slot the width of the shank and the length of the head diameter, one
    layer thick;
  - then a square the size of the shank, one layer thick.
  This way every bridged strand is anchored at both ends. Each step is one
  print layer: the printer profile's `layer_height` (0.15 mm on the
  `prusa_mk3` base). The washer-head cutter adds them and reports them to the
  checker. A stack of bridge layers stepped more than 0.01 mm off the layer
  height gets a WARN (not a failure) on the ceilings column: fix it at the
  part's next redesign.
- Every flat ceiling that isn't a declared bridge layer fails
  `tools/check_all.py`.

## Strength and fit

- Minimum wall: 2.5 mm around pockets; 3 mm for load-bearing cradle walls.
- Plastic under a screw head: at least 4 mm (`SCREW_SEAT`).
- Leave ≥ 2.5 mm of plastic between a counterbore and a pocket or outer edge.
- Crush ribs (0.35 mm proud, 1.2 mm wide) hold a device that is otherwise
  a clearance fit. Stop the ribs about 1 mm short of the entry face.
- Clearances are in `workshop/reference/fit-and-clearance.md` (generated) and
  `reference/fit-and-clearance.md` (rules of thumb).

## Outdoor parts

- Add drain grooves at the low end of any pocket that faces the wall.
- Recommend PETG or ASA, not PLA, for sun and heat.
- For theft resistance: trap the device between the part and the wall, so it
  only comes out when the screws are removed. Counterbores can be filled
  with silicone.

## Comfort

- Round every edge a hand touches (fillet 1–1.5 mm on edges away from the
  bed; chamfer 0.8–1 mm on bed edges).
- Button windows: round or chamfer the window edge so a finger reaches the
  button.
