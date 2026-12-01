# Modeling workflow (CadQuery)

## Script layout

Each part is one self-contained script, laid out in this order:

1. A docstring covering:
   - what the part does and how it is installed;
   - the print orientation and why it needs no supports;
   - the modeling coordinates;
   - the `Run:` line, with the output filenames.
2. Named parameters at the top, grouped under comment banners:
   - **Device:** dimensions read from the library entry
     (`library.get("device....").dims`; see workshop/reference/devices.md).
   - **Fit:** clearances from the printer profile (`load_profile().fit(MATERIAL, fit)`).
   - **Body:** walls, lips, fillets.
   - **Screws:** a library entry (`library.get("screw.wood.10")`); its
     `cutter(...)` makes the hole. Screw sizes live only in the library
     (`library/hardware.yaml`, `workshop/library/hardware.yaml`).
   Every parameter gets a short comment saying what it does and which way to
   change it.
3. Derived sizes. Nothing below this point uses an unexplained number.
4. Helper functions, then `build_<part>()`, which returns the body in
   modeling coordinates.
5. The `PART = partkit.Part(...)` declaration (material, orientation, fit
   test, cuts), then export through `partkit.export(PART, out_dir)` under
   `if __name__ == "__main__":` (it applies the version naming). See
   `templates/part_template.py`.
6. An `if __name__ == "__main__":` block that prints the overall size, the
   pocket size, the screw spacing and the files written.

## Coordinates

- **Modeling:** the wall is the XY plane at z = 0, **+Z points out of the
  wall** toward the viewer, and **+Y points up**.
- **Print:** rotate so that +Z is up on the bed and zmin = 0.
  - Front face down: `rotate((0,0,0),(0,1,0),180).translate((0,0,BODY_D))`
  - Standing on the bottom: `rotate((0,0,0),(1,0,0),90).translate((0,0,-Y_BOTTOM))`
  - With these rotations, a teardrop in modeling coordinates has its peak
    toward +Y, which is up in the print.

## Fillets

- Wrap purely cosmetic fillets in `try/except` so a kernel failure doesn't
  block the export. Check afterwards that they were applied.
- Exclude bed edges with `cq.selectors.BoxSelector`.

## Verification (every version)

`python tools/check_all.py <project>` checks what the part declares, and it
must exit 0:

1. valid, and exactly 1 solid;
2. on the bed (zmin = 0), and fits the printer's bed (a warning, not a failure);
3. no down-facing slope past 45° (2° tessellation allowance);
4. no flat ceiling except declared bridge layers (cutters declare theirs);
5. fit: the `FitTest` device dummy (with the device's own corner radius)
   overlaps the body by 0 seated and along the insert/remove path, apart
   from declared `AllowedOverlap` regions such as crush ribs.

It also writes `preview_<part>.png` (wall, bed and device views). Look at
it yourself.

## Measurements

Caliper numbers go into the library entry (`/add-to-library`: `source:
measured`, `date`, `measured_with`), never into the part script. check-all
then regenerates `workshop/reference/`. Parts pick the value up from the entry; a
part whose geometry changes gets a new version (`/redesign`).
