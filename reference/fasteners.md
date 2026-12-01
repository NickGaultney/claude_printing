# Fasteners

Hand-written know-how for screws and holes. The size tables (every screw,
hole and insert in the shared and your own library, and which of your parts
use each) are generated into `workshop/reference/fasteners.md` by
`python tools/check_all.py`. Screw and hole sizes live only in
`library/hardware.yaml` (shared) and `workshop/library/hardware.yaml`
(yours). Parts get their holes from the library by id
(`library.get("screw.wood.10").cutter(...)`), so the hole a part cuts and the
table can't disagree. When you measure a real screw, update its entry
(`source: measured`, `date`, `measured_with`).

## The shared #6–#10 hole

One Ø5.0 clearance hole with a Ø10 / 90° countersink fits #6 drywall and
#8 or #10 wood screws. It is the default for indoor wall mounts.

## Driver clearance

- **Hex washer heads** (Teks, roofing screws) are driven with a 1/4" nut
  driver. A counterbore just big enough for the head does **not** leave room
  for the driver. Use a counterbore ≥ the driver OD + 3 mm: **Ø17**, with a
  **Ø15 flat seat** and a 45° step between them.
- **Phillips or square-drive countersunk screws** have no extra driver
  clearance requirement when the countersink is open to the front. In a
  deep counterbore, keep the bore ≥ the head Ø + 0.5 mm.

## Seats and recesses

- At least 4 mm of plastic under any head (`SCREW_SEAT` in the parts). With
  a 1" Teks screw this leaves ~21 mm in the wall.
- When a device sits over the head (a slide-in back plate, a cradle back),
  recess the head 0.4–0.5 mm below the surface (`HEAD_RECESS`). With a
  library cutter, put `at` that far below the surface and give `bore`
  enough to clear it.
- A flat seat in a face-down print needs stepped bridge layers. The
  washer-head cutter adds them, one profile layer each, and reports them to
  the checker; see `conventions/fdm-design-rules.md`.

## Wall anchors

- Drywall: use plastic or self-drilling anchors for anything heavier than a
  key fob (a 250 g speaker plus a cable pull needs them).
- Wood or studs: drive the screw directly; pilot ~3 mm.
- Metal siding or framing: Teks self-drilling screws.

## To add

A new size of an existing kind is a new library entry (no code):
`/add-to-library` puts it in `workshop/library/hardware.yaml`. A new kind
(magnets, nuts) is a module in `lib/partkit/kinds/`.
