# _fixtures (test-only)

Parts built to fail exactly one check-all column each, so the self-test can
prove every check catches what it should. Nothing here is meant to be
printed; the scripts have no export, and check-all renders no previews for
them. A normal `python tools/check_all.py` skips this folder (it starts
with `_`).

| Script | Part | Must |
|---|---|---|
| `ceiling.py` | `fixture_ceiling` | fail `ceilings` (a flat tunnel roof, no bridge layers) |
| `overhang.py` | `fixture_overhang` | fail `overhang` (a 60° slope) |
| `floating.py` | `fixture_floating` | fail `on bed` (lifted 1 mm) |
| `pocket_small.py` | `fixture_pocket_small` | fail `fit` (seated overlap only) |
| `exit_blocked.py` | `fixture_exit_blocked` | fail `fit` (overlap along the path only) |
| `oversize.py` | `fixture_oversize` | warn `bed size`, and pass |

Run:

```bash
python tools/check_all.py --workshop tests/workshop _fixtures   # exits 1: they fail, as intended
python tools/check_all_selftest.py       # asserts each one fails only its column
```

To add a fixture: one self-contained script per rule, with `fixture_` in the
part name, then an entry in `FIXTURE_FAILS` in `tools/check_all_selftest.py`.
