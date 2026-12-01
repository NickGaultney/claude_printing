# Measuring the calibration coupon

Print `coupon.stl` and `coupon_key.stl` together, flat as exported, no
supports, 0.15 mm layers. Print once in PLA and once in PETG, and write the
material and the filament brand on the back with a marker. Let the parts cool
before you measure, and clean off any elephant foot on the bottom edges first.

Every clearance on the coupon is **per side**, which is how the printer
profile stores it. So `.3` means the hole is 0.6 mm bigger than the peg.

## What to check

| Label | Feature | What to do | What to report |
|---|---|---|---|
| `PEG .1`–`.6` | Holes for the key's Ø10 peg | Turn the key over and push the peg into each hole **from the top face**. | **snug**: the smallest clearance the peg goes into by hand. **slides**: the smallest one it drops into and turns freely in. |
| `SLIDE .1`–`.6` | Notches for the key's 8 mm bar | Slide the bar into each notch from the front edge, along the full length of the notch. | **snug** and **slides**, the same way as for the pegs. |
| `V3` `V5` `V8` | Ø3, Ø5 and Ø8 holes printed vertically | Measure the inside diameter with the small caliper jaws. Take two readings 90° apart and report the smaller one. | Each measured diameter, for example `V5 4.82`. |
| `S3` `S5` `S8` | The same holes printed sideways (teardrops) through the back wall | Measure the **width** of the hole, side to side (horizontal). The pointed top is the teardrop, so don't measure across it. | Each measured width, for example `S5 4.90`. |
| `CSK` | Ø5 hole with a Ø10, 90° countersink (#6–#10 screws) | Drive a #8 or #10 wood screw through it into scrap wood. | Does the head sit flush, proud or sunk? Does the shank pass freely? |
| `TEKS` | Teks #9 hole, from the **bottom**: Ø17 counterbore, Ø15 flat seat with 0.15 mm bridge layers, Ø5 shank | Look at the bridge layers from below. Then drive a Teks #9 through it from the bottom with the 1/4 in nut driver. | Did the bridge print clean, or does it sag or have loose strands? Does the washer sit flat on the seat? Does the nut driver fit in the counterbore? |

Also check the key itself: `10` is the peg (measure its diameter) and `8` is
the bar (measure its width). If either is more than 0.05 mm off, report it,
because it shifts every rung of the ladder.

## Reply format

One line per material. Leave out anything you didn't check.

```
PLA (eSun), 2026-11-02: peg 0.2 snug, 0.3 slides; slide 0.2 snug, 0.3 slides;
V3 2.78 V5 4.82 V8 7.85; S3 2.90 S5 4.90 S8 7.92; key peg 9.98, bar 7.97;
CSK flush; TEKS bridge clean, washer flat, driver fits
```

## What happens with the results

Claude records each line as one entry in `calibration_log` in
`workshop/printer.yaml`, with the date and the filament brand. It
then sets that material's fits in the same file (they override the base
profile's estimates):

- **trapped** and **cradle** come from `peg`;
- **slide** comes from `slide`.

Each updated fit gets `source: measured`. The hole readings show how
undersize the printer makes holes, vertical vs. sideways. They go into the
log, and from there into the hole sizes of future library entries.
