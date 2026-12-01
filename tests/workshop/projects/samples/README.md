# samples (test-only)

Small parts that must PASS, each built around one declaration the checker
has to honour. The self-test removes the declaration in a temp copy and
expects the matching column to fail.

| Script | Part | Declares | Without it |
|---|---|---|---|
| `bridged_tunnel.py` | `sample_bridged` | a `BridgeLayer` for the tunnel roof | `ceilings` fails |
| `ribbed_tray.py` | `sample_ribbed` | its crush ribs as `AllowedOverlap` | `fit` fails by the rib volume |

Run: `python tools/check_all.py --workshop tests/workshop samples`
