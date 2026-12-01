# Devices

Hand-written notes on device entries. The per-device tables (dimensions,
features, sources, and which of your parts use each device) are generated
into `workshop/reference/devices.md` by `python tools/check_all.py`.

Device sizes live only in the library: `library/devices.yaml` (shared
modules and boards that ship with the template) and
`workshop/library/devices.yaml` (your own devices). An id may appear in only
one of them.

The **Source** of every value is *spec* (manufacturer), *measured*
(calipers) or *estimated* (from a photo). Replace estimates with
measurements when you get them, and set the entry's `date` and
`measured_with` (`/add-to-library` does this).

## Using a device in a part

- Sizes: `DEVICE = library.get("device.<brand>.<model>")`, then
  `DEVICE.dims["width"]` and so on. Never copy a number into the part.
- Windows and cutouts: `DEVICE.feature("led")` gives the position in the
  device frame (boxy_device: x across the width from the centre line, y up
  from the bottom end, z out from the back face).
- Fit test: `FitTest(device=DEVICE.id, at=..., path=..., travel=...)`
  checks the device's dummy seated and along its way in and out.
- Parts that copy library values into named parameters pick up a YAML
  change only when they are next redesigned; their fit tests always read
  the YAML.
