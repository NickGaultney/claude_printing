# Fit and clearance

Hand-written rules of thumb. The clearance tables for your printer (per
material and fit, minimum walls, and your calibration coupon results) are
generated into `workshop/reference/fit-and-clearance.md` by
`python tools/check_all.py`.

The clearances live only in the printer profile: the template's base
(`library/printers/<printer>.yaml`) with your own values on top
(`workshop/printer.yaml`). A part declares its material and gets that
material's fits (`load_profile().fit("PLA", "slide")`). When a print comes
back too tight or too loose, put the better value in `workshop/printer.yaml`,
marked `source: measured` with the date and filament, so the next project
starts from it.

## Fit types

- **trapped:** the device is held in a pocket by the part's walls (often with
  crush ribs), for example a theft-resistant outdoor mount.
- **slide:** the device slides into a channel.
- **cradle:** a larger device drops into an open cradle.
- **TPU:** `stretch`, `grip` and `bumper` use zero or negative clearance:
  the TPU stretches over the device.

## Calibration

The calibration coupon (`workshop/projects/calibration`, measuring steps in
its `MEASURING.md`) replaces the estimated clearances with measured ones:
its results go into `calibration_log` in `workshop/printer.yaml`. Screw
clearance holes (Ø5.0 for #6–#10) are in `reference/fasteners.md`.

## Rules of thumb

- Make the pocket corner radius ≤ the device's own corner radius. A larger
  radius pinches the device's corners.
- To make a fit tighter, lower `CLEARANCE` in 0.1 mm steps. For a looser
  fit, raise it in the same steps. Change one variable per test print.
- Crush ribs let a pocket keep a forgiving clearance and still hold the
  device firmly. Set `CRUSH_RIB = 0` to turn them off.
