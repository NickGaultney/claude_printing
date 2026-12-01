---
name: redesign
description: Change an existing 3D-printed part in the user's workshop and deliver it as the next version (_vN files, README row, git tag in the workshop repo), keeping every older version's files. Use when the user asks to modify, fix, tweak or re-measure an existing part (any geometry change, including a clearance or hole-size tweak), or types /redesign.
---

# /redesign

Rules: `conventions/naming-and-versioning.md`. A new variant alongside the
old part is a new part name (use `/new-part`), not a version bump. Parts live
in `workshop/projects/`; every git command here runs in the workshop repo
(`git -C workshop ...`), never the template's.

## 1. Bump

1. Find the part script (`PART_NAME`, `VERSION` near the top) and the latest
   tag: `git -C workshop tag -l "<part_name>-v*"`. Parts delivered before
   tagging began have no tag; `VERSION` in the script is then the latest.
2. Set `VERSION = N+1` (keep it at the start of the line). Edit the script
   in place: git keeps the old script (tag `<part_name>-v<N>`); don't copy
   it to a history folder.
3. Never touch, rename or regenerate older `<part>_v<N>` STL/STEP/preview
   files. The new export writes `<part>_v<N+1>.*` beside them.

## 2. Change

- Ask only the questions the change needs (see `/new-part` step 1).
- Bring what you touch onto the library: hardware by id with
  `.cutter(...)` (orientation-aware holes and bridge layers one profile layer
  apart), device sizes and features from `library.get(...)`, clearances from
  `load_profile().fit(...)`. Leave untouched geometry alone.
- New caliper numbers? Run `/add-to-library` first, then use the entry.

## 3. Check and look

- `python tools/check_all.py <project>`: every column ok, exit 0. Fix the
  geometry on a FAIL (see `/new-part` step 4); never loosen the check.
- Read the new `preview_<part>_v<N+1>.png` and look at all three views.
- `python workshop/projects/<project>/<script>.py` to export the STL and STEP.
- `git -C workshop status`: only the new `_v<N+1>` files, the script, the
  README and the reference docs should change. If an older file shows as
  modified, restore it with `git -C workshop checkout -- <file>`.

## 4. Record and deliver

- Project `README.md`: update the Parts table's Latest column and add a
  Version history row: `| <part> | v<N+1> | <date> | <change> | <why> |`.
- Delivery summary as in `/new-part` step 5 (size, orientation and why no
  supports, material, install steps with screw order and anchors, parameters
  to tune, sources, caliper checklist for estimates), plus what changed.
- Then without asking: rerun check-all (regenerates `workshop/reference/`),
  commit the project and docs in the workshop repo, tag
  `<part_name>-v<N+1>`, and, if the workshop has a remote, push both:
  `git -C workshop push origin HEAD <part_name>-v<N+1>`. If the push fails,
  report it; never force-push.
