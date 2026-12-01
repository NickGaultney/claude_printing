---
name: new-part
description: Design a new 3D-printed part (wall mount, cradle, bracket, holder) in the user's workshop, from the questions through a checked, committed and tagged delivery. Use when the user asks for a new part or a new variant of an existing one, or types /new-part.
---

# /new-part

A new variant of an existing part (another orientation, indoor vs. outdoor)
is a new part name at version 1. Changing an existing part is `/redesign`.

Parts live in the user's workshop (`workshop/`, their own git repo), never in
the template. No `workshop/` yet? Run `/setup-workshop` first.

## 1. Ask only what changes the design

Ask in one message, and skip any question the request already answers:

- **Mounting:** screws (which; into what wall), adhesive, magnets. Anchors for plasterboard?
- **Retention:** trapped / theft-resistant, or quick release?
- **Orientation and access:** which face shows; where ports and cables go; which buttons must stay pressable.
- **Environment:** indoor, or outdoor / sun / heat (outdoor: drainage, UV note).

Material follows from the answers. Don't ask unless it's unclear:
PLA indoors, PETG outdoors or in heat, TPU for flex or grip (TPU fits:
stretch / grip / bumper, thicker walls). See `default_material` and
`materials` in the printer profile (`workshop/printer.yaml` on its base in
`library/printers/`).

## 2. Look things up in the library

- Tables (generated): `workshop/reference/devices.md`, `fasteners.md`,
  `fit-and-clearance.md`. Know-how: `reference/*.md`.
- Missing device or screw? Run `/add-to-library` first. Never type a raw
  dimension of a library item into the part.

## 3. Build from the template

1. Create `workshop/projects/<project>/` (kebab-case) and copy
   `templates/part_template.py` to `<part_name>.py` (snake_case).
   Layout, README template: `conventions/naming-and-versioning.md`.
2. Follow `conventions/modeling-workflow.md` and `conventions/fdm-design-rules.md`.
   - Device: `DEVICE = library.get("device....")`, sizes from `DEVICE.dims`;
     windows and cutouts from `DEVICE.feature("led")` etc. (positions in the
     device frame), never hand-measured offsets.
   - Hardware: `library.get("screw....").cutter(at, axis, ORIENTATION, ...)`.
     The cutter picks plain / teardrop / bridged seat from the orientation and
     reports its bridge layers. Pass every cut in `Part(cuts=[...])`.
   - Clearances: `load_profile().fit(MATERIAL, "trapped" | "slide" | "cradle")`.
   - Declare `ORIENTATION` once (`Orientation.front_face_down`,
     `.bottom_end_down`, `.back_face_down`) and the `FitTest` (device, seated
     `at`, exit `path`, `travel`, any `allowed_overlap`).
   - Tunables are named parameters at the top, each with a comment.
3. Write the project `README.md`: requirements, Parts table, Version history
   row (v1), device dimensions with sources, Sources.

## 4. Check and look

- `python tools/check_all.py <project>` must exit 0 with every column ok.
  On a FAIL, read its note line, fix the geometry (not the check), rerun.
  Typical fixes: fail ceilings -> missing `cuts=` or an unbridged flat roof,
  rework the shape or reorient; fail overhang -> 45° chamfer / teardrop;
  fail seated -> pocket too small; fail path -> exit blocked; WARN bed -> split
  or reorient. Never declare a `BridgeLayer` or `AllowedOverlap` just to pass.
- Open the preview it writes (`preview_<part>.png`) with Read and look at all
  three views: on the wall, on the bed, with the device in place.
- `python workshop/projects/<project>/<part_name>.py` writes the STL and STEP.

## 5. Deliver

Message with the STL, STEP and preview paths, and:

- what it does; overall size (W x H x D mm);
- print orientation, and why it needs no supports;
- material (and why);
- install steps: screw order, pilot holes, anchors;
- parameters to tune first (clearance, estimates);
- sources (device spec links, measured / estimated);
- **caliper checklist** for every estimated value the part depends on
  (`library.get(id).estimates()`, and features with `source: estimated`):
  what to measure, where the jaws go, which parameter / library field it
  feeds. Example: "Board width: calipers across the two pin rows ->
  `device.espressif.esp32_devkitc_38p width`, feeds the pocket width."

Then, without asking, in the workshop repo (never the template repo):

1. Rerun check-all (it regenerates `workshop/reference/`) and add the project
   to the Projects table in `workshop/README.md` if it's new.
2. `git -C workshop add projects/<project> reference README.md library`,
   commit, and tag `<part_name>-v1`.
3. If the workshop has a remote (`git -C workshop remote get-url origin`),
   push both: `git -C workshop push origin HEAD <part_name>-v1`. If it has
   none, say so. If the push fails, report it; never force-push.
