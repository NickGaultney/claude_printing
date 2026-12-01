---
name: add-to-library
description: Add or update a device, screw or other hardware entry in the library (the user's workshop/library/*.yaml, or the shared library/*.yaml when they maintain the template and ask to share it) from a photo, a spec link or caliper numbers, record where the numbers came from, and regenerate the reference docs. Use when the user gives measurements, a product link or photo of something to mount or fasten with, when a part needs an item the library lacks, or on /add-to-library.
---

# /add-to-library

The library YAML is the only source of dimensions. Two places hold it:

- `workshop/library/*.yaml`: the user's own entries. **New entries go here**,
  and so do updates to entries that are already here.
- `library/*.yaml` (template): shared entries that ship to everyone. Change
  it only when the user asks to share an entry or to fix a shared one; it is
  committed in the template repo and reaches others only when the template
  is pushed (ask before pushing). If the user just has different numbers for
  a shared item, add a workshop entry with its own id instead.

An id may appear only once across both. The field schema is in the header of
`library/devices.yaml`; each kind's dimensions are in the header of the
shared file that holds it (`library/hardware.yaml` for screws).

## 1. Get the numbers

- **Caliper numbers:** use them as given. `source: measured`,
  `measured_with: calipers` (or what the user says), `date: <today>`.
- **Spec link:** read the page. `source: spec`, `url:` the link(s).
- **Photo:** scale from a known size in the shot. `source: estimated`, and say
  in the `note` what it was estimated from.
- A single value whose source differs from the entry's default is written
  `{value: 2.0, source: estimated, note: "..."}`. Never upgrade a value to
  measured or spec unless it was.
- Missing a value a cutter or dummy needs? Ask for it, or estimate it and
  mark it estimated.

## 2. Write the entry

- **Updating:** change the value, its `source`, and the entry's `date` and
  `measured_with`. Keep the `id` (parts use it). Then check the parts using
  it (the "Used in" column of `workshop/reference/*.md`); a changed value
  changes their geometry, which is a `/redesign` for each part the user
  wants updated.
- **New size of an existing kind** (another screw, another device): a new
  YAML entry only. Copy a sibling entry; ids are dotted and stable
  (`screw.wood.12`, `device.<brand>.<model>`). Millimetres, with the
  imperial size in `imperial`. Create `workshop/library/<category>.yaml`
  (`entries:` list, short header) if it doesn't exist yet.
- **New kind** (magnet, nut, interface, stock): this is template code. Add
  `lib/partkit/kinds/<kind>.py` with an `@register("<kind>")` Entry subclass:
  validate dims in `__init__`, `dummy()`, and `cutter(...)` built from
  `partkit.cutter` (`Section`, `Seat`, `make_cut`) so holes adapt to the
  print orientation. Model it on `countersunk_screw.py`. Document its dims
  in the shared YAML header. Tell the user it is a template change.
- Devices: also the `datum` and named `features` (positions `from_top` /
  `from_bottom` / `from_centre`, a number or `[lo, hi]`, plus `face`,
  `source`, `note`).
- Fill `notes` (advice, gotchas). Don't list which parts use it: check-all
  finds that from the part scripts.

## 3. Regenerate and commit

- `python tools/check_all.py` must exit 0. It rewrites
  `workshop/reference/*.md`; check the row changed as expected. A value
  change may fail a part that uses it: report that, don't hide it.
- Tell the user what changed and the **caliper checklist** for what is
  still estimated in that entry (`library.get(id).estimates()` and features
  with `source: estimated`): what to measure, where the jaws go, which field
  and which parts' parameters it feeds.
- Workshop entry: commit the YAML and the regenerated docs in the workshop
  repo (`git -C workshop ...`), no tag (tags are for delivered part
  versions), and push if it has a remote: `git -C workshop push origin HEAD`.
  If the push fails, report it; never force-push.
- Shared entry or new kind: commit in the template repo, and push only when
  the user asks.
