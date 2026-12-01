# Calibration coupon

A flat coupon for your printer (0.4 mm nozzle, your profile's layers). It is
printed once in PLA and once in PETG and measured with calipers, so the
clearances in `workshop/printer.yaml` become measured values
instead of estimates. It is the first part built only from the library and
the part declaration: every screw hole comes from a library cutter.

How to measure it and how to report the results: [MEASURING.md](MEASURING.md).

## Parts

| Part | Latest | Prints | Notes |
|---|---|---|---|
| `coupon` | v1 | flat, back on the bed | 120 × 84 × 17.6 mm (the plate is 4 mm thick; the back wall for the sideways holes is 17 mm high). It has the peg and slide ladders (0.1–0.6 mm per side), Ø3/5/8 holes printed vertical and sideways, the #6–#10 countersink and the Teks seat with bridge layers. |
| `coupon_key` | v1 | flat, tab on the bed | 22 × 52 × 12 mm: a Ø10 peg and an 8 mm slide bar on a 3 mm tab. Print it with the coupon. |

No supports are needed. The sideways holes are teardrops (45° peak). The
countersink widens upward. The Teks counterbore opens onto the bed, and its
seat is bridged by two stepped 0.15 mm layers that the cutter reports to
check-all. The labels are raised 0.6 mm on up-facing faces, in Arial Bold
4.5 mm (strokes ~0.7 mm).

The declared material is PLA. Print the same files in PETG; nothing in the
geometry depends on the material.

## Version history

| Part | Version | Date | Change | Why |
|---|---|---|---|---|
| coupon | v1 | 2026-10-30 | First design | — |
| coupon_key | v1 | 2026-10-30 | First design | — |

## Library entries used

- `screw.wood.10`: the countersunk #6–#10 hole.
- `screw.teks.9`: the Teks counterbore and seat. The fit test seats its
  dummy in the hole and backs it out downward.
