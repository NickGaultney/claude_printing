---
name: setup-workshop
description: Create the user's own workshop (workshop/: projects, own library entries, printer profile) in a fresh copy of the claude_printing template, as its own git repo, optionally with a private GitHub remote, and print the calibration coupon files. Use on a new clone of the template, when check-all says there is no workshop, when the user asks to set up or start using the template, or on /setup-workshop.
---

# /setup-workshop

The template (this repo) holds the shared code, rules and library. Each
person's own work lives in `workshop/`: a folder the template's git ignores,
with its own git repo. That keeps everyone's projects private, and pulling
template updates never conflicts with them.

If `workshop/` already exists, stop: say so and show what's in it.

## 1. Ask (one message)

- **Printer:** which one? List the bases in `library/printers/`. If theirs
  isn't there, get nozzle size, layer height they print parts at, and bed
  size (x, y, z); you'll write a complete profile.
- **Slicer and filament brands** (for reference only; no slicer files are
  produced).
- **Backup:** a private GitHub repo for the workshop? Default name
  `<template folder>-workshop`. Needs `gh` logged in (`gh auth status`).

## 2. Create it

1. Copy `templates/workshop/` to `workshop/` (everything, including the
   dotfiles).
2. `workshop/printer.yaml`: set `base:` to their printer's base file name.
   No base for their printer: remove `base:` and write a complete profile,
   copying the structure of `library/printers/prusa_mk3.yaml` with their
   nozzle, layer height and bed. Keep the base's clearances as the
   estimated starting point. Add `slicer:` and `filament_brands:` if given.
3. `workshop/README.md`: put their name or handle in the title if they
   gave one.
4. `git -C workshop init -b main`. If `gh` is logged in, offer their GitHub
   noreply address as the workshop's commit email (`gh api user --jq .id`
   and `.login` give `<id>+<login>@users.noreply.github.com`); set it with
   `git -C workshop config user.email ...`.

## 3. Check and calibrate

1. `python tools/check_all.py` must exit 0 (it checks the coupon and writes
   `workshop/reference/`).
2. `python workshop/projects/calibration/coupon.py` writes `coupon.stl` and
   `coupon_key.stl` (and STEPs).
3. `git -C workshop add -A`, commit "Start workshop", tag `coupon-v1`.
4. Private remote, if they said yes:
   `gh repo create <name> --private --source workshop --remote origin --push`,
   then `git -C workshop push origin coupon-v1`. Never make it public.

## 4. Tell them

- Where things are: `workshop/projects/`, `workshop/library/`,
  `workshop/printer.yaml`, `workshop/reference/` (generated).
- Next: print `coupon.stl` + `coupon_key.stl` and measure them
  (`workshop/projects/calibration/MEASURING.md`); paste the results and
  Claude records them in `workshop/printer.yaml`. Then `/new-part`.
- Template updates: `/update`.
