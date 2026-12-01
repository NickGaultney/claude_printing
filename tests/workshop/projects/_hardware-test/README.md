# _hardware-test (test-only)

Test parts for the library hardware cutters; not meant to be printed. One
wall block with a #10 wood screw (`screw.wood.10`) and a Teks #9
(`screw.teks.9`), declared in three print orientations so each hole meets
each situation the cutters handle:

| Part | Orientation | Holes |
|---|---|---|
| `hw_vertical` | back face down | vertical, heads up: plain holes |
| `hw_sideways` | standing on its bottom end | sideways: teardrops |
| `hw_face_down` | front face down | face down: the Teks seat gets stepped bridge layers |

Each part also fit-tests a screw dummy seated in its hole and backed out.
A normal `python tools/check_all.py` skips this folder (it starts with `_`).

Run:

```bash
python tools/check_all.py --workshop tests/workshop _hardware-test   # all three must PASS
python tools/check_all_selftest.py         # also re-runs it with a YAML-only new screw size
```

The self-test edits the text `library.get("screw.wood.10")` in
`screw_situations.py`, so keep that call as written.
