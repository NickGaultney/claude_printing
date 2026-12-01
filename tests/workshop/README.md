# Test workshop

A stand-in for a user's workshop, used by `tools/check_all_selftest.py` (it
copies this folder to a temp dir, adds the starter calibration project from
`templates/workshop/`, and runs check-all with `--workshop` pointed at the
copy). Nothing here is meant to be printed.

| Path | What |
|---|---|
| `printer.yaml` | the `prusa_mk3` base, with empty calibration entries |
| `library/devices.yaml` | `device.test.fob`, a 68 × 26 × 14 mm box for the fit tests |
| `projects/samples/` | parts that must pass: a declared bridge layer, crush ribs |
| `projects/_fixtures/` | parts that must fail exactly one check each |
| `projects/_hardware-test/` | the library screw cutters in every print orientation |

By hand, from the template folder:

```bash
python tools/check_all.py --workshop tests/workshop samples
python tools/check_all.py --workshop tests/workshop _fixtures      # exits 1, as intended
```

A run by hand writes `reference/` and previews here; git ignores them.
