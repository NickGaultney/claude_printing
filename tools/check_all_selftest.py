"""
Self-test for tools/check_all.py. It runs check-all as a user would and
asserts on the printed table and the exit code. Nothing here imports the
checker's internals, so the library and checks can be refactored freely; the
one scenario that reads device features asks `partkit.library` the way a part
script does, in a subprocess. The check columns are read from the table's
header, so a new check-all column is covered automatically.

It never touches a real workshop: every run points PARTKIT_WORKSHOP at a temp
copy of tests/workshop (plus the starter calibration project from
templates/workshop), and it checks at the end that nothing in the template
was written.

Usage:  python tools/check_all_selftest.py

Takes a few minutes: every scenario runs check-all in a fresh process, which
rebuilds the parts it checks.
"""

import atexit
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK_ALL = ROOT / "tools" / "check_all.py"
TEST_WORKSHOP = ROOT / "tests" / "workshop"
STARTER = ROOT / "templates" / "workshop"
TEMPLATE = ROOT / "templates" / "part_template.py"
SAMPLES_DIR = TEST_WORKSHOP / "projects" / "samples"
GENERATED = shutil.ignore_patterns("__pycache__", "reference", "preview_*.png", "*.stl", "*.step")

failures = []


def make_workshop(dest):
    """A fresh test workshop at `dest`: tests/workshop plus the starter's calibration project."""
    shutil.copytree(TEST_WORKSHOP, dest, ignore=GENERATED)
    shutil.copytree(STARTER / "projects" / "calibration", dest / "projects" / "calibration", ignore=GENERATED)
    return dest


def snapshot():
    """Bytes of every template file a check-all run could conceivably write."""
    files = [p for d in ("reference", "library", "templates", "tests", "lib", "tools") for p in (ROOT / d).rglob("*")
             if p.is_file() and "__pycache__" not in p.parts]
    return {p: p.read_bytes() for p in files}


TMP_ROOT = Path(tempfile.mkdtemp(prefix="check_all_selftest_"))
atexit.register(shutil.rmtree, TMP_ROOT, ignore_errors=True)
WORKSHOP = make_workshop(TMP_ROOT / "workshop")
os.environ["PARTKIT_WORKSHOP"] = str(WORKSHOP)
BEFORE = snapshot()


def run(*args, env=None):
    p = subprocess.run([sys.executable, str(CHECK_ALL), *map(str, args)],
                       capture_output=True, text=True, cwd=ROOT, env=env)
    return p.returncode, p.stdout + p.stderr


def run_copy(tmp, *args):
    """check-all from a temp copy of the template (tmp/tools/check_all.py)."""
    p = subprocess.run([sys.executable, str(tmp / "tools" / "check_all.py"), *map(str, args)],
                       capture_output=True, text=True, cwd=tmp)
    return p.returncode, p.stdout + p.stderr


def copy_template(tmp, *dirs):
    for d in dirs:
        shutil.copytree(ROOT / d, tmp / d, ignore=shutil.ignore_patterns("__pycache__"))


def table(out):
    """Rows of the `| a | b |` table as dicts keyed by the header row."""
    lines = [l for l in out.splitlines() if l.startswith("|")]
    if not lines:
        return {}
    header = [c.strip() for c in lines[0].strip("|").split("|")]
    rows = {}
    for l in lines[1:]:
        cells = [c.strip() for c in l.strip("|").split("|")]
        if set("".join(cells)) <= set("-: "):
            continue
        row = dict(zip(header, cells))
        rows[row["part"]] = row
    return rows


def check_cols(rows):
    """The check columns of a table, read from its header: everything
    between `orientation` and `result`, so a new check-all column is covered
    without editing this file."""
    header = list(next(iter(rows.values()), {}))
    if "orientation" not in header or "result" not in header:
        return []
    return header[header.index("orientation") + 1:header.index("result")]


def number(cell):
    m = re.search(r"-?\d+(\.\d+)?", cell)
    return float(m.group()) if m else None


def seated(cell):
    m = re.search(r"seated (-?[\d.]+)", cell)
    return float(m.group(1)) if m else None


def path(cell):
    m = re.search(r"path (-?[\d.]+)", cell)
    return float(m.group(1)) if m else None


def allowed(cell):
    m = re.search(r"([\d.]+) allowed", cell)
    return float(m.group(1)) if m else None


def scratch_copy(src, pattern, repl, what):
    """Copy one part script into a temp project folder with one text edit.
    Returns (tmp, project_dir); remove tmp when done."""
    tmp = Path(tempfile.mkdtemp(prefix="check_all_selftest_"))
    proj = tmp / f"scratch-{src.stem}"
    proj.mkdir()
    changed, n = re.subn(pattern, repl, src.read_text(encoding="utf-8"), flags=re.M)
    expect(n == 1, what)
    (proj / src.name).write_text(changed, encoding="utf-8")
    return tmp, proj


def expect(cond, what, out=""):
    print(("  ok    " if cond else "  FAIL  ") + what)
    if not cond:
        failures.append(what)
        if out:
            print("        output was:\n" + "\n".join("        " + l for l in out.splitlines()))


def edit(p, pattern, repl, what):
    src = p.read_text(encoding="utf-8")
    new, n = re.subn(pattern, repl, src, count=1, flags=re.M | re.S)
    expect(n == 1, what)
    p.write_text(new, encoding="utf-8")


SAMPLES = {"sample_bridged", "sample_ribbed"}
COUPON = {"coupon", "coupon_key"}         # the starter's calibration project, built from the library only
RIB_VOLUME = None

print("Scenario: no argument checks every project in the workshop, and all pass")
code, out = run("--no-preview")
rows = table(out)
normal_rows = rows
expect(set(rows) == SAMPLES | COUPON, f"lists exactly the samples and the calibration coupon (got {sorted(rows)})", out)
expect(code == 0, f"exit code 0 (got {code})", out)
expect("Workshop: " in out and "workshop/printer.yaml on library/printers/prusa_mk3.yaml" in out,
       "it names the workshop and the printer profile it merged", out)
for name in sorted((SAMPLES | COUPON) & set(rows)):
    expect(rows[name]["result"] == "PASS", f"{name} passes (got {rows[name]['result']})")
if "sample_bridged" in rows:
    r = rows["sample_bridged"]
    declared = re.search(r"([\d.]+) declared", r["ceilings"])
    expect(number(r["ceilings"]) == 0.0 and declared and abs(float(declared.group(1)) - 300.0) < 5.0,
           f"sample_bridged: no undeclared ceiling, ~300 mm^2 declared ({r['ceilings']})")
if "sample_ribbed" in rows:
    fit = rows["sample_ribbed"]["fit"]
    RIB_VOLUME = allowed(fit)
    expect(fit.startswith("ok") and seated(fit) == 0.0 and path(fit) == 0.0 and (RIB_VOLUME or 0) > 0.5,
           f"sample_ribbed: no undeclared overlap; the ribs' overlap is reported as allowed ({fit!r})")

print("Scenario: a project name checks only that project")
code, out = run("--no-preview", "samples")
rows = table(out)
expect(set(rows) == SAMPLES, f"only the samples are listed (got {sorted(rows)})", out)
expect(code == 0, f"exit code 0 (got {code})", out)

print("Scenario: without a workshop, check-all exits 2 and says how to make one")
code, out = run(env={**os.environ, "PARTKIT_WORKSHOP": str(TMP_ROOT / "no-such-workshop")})
expect(code == 2, f"exit code 2 (got {code})", out)
expect("/setup-workshop" in out, "the message points to /setup-workshop", out)

print("Scenario: a broken declaration (bridge layer removed) fails the ceiling check and exits non-zero")
tmp, proj = scratch_copy(SAMPLES_DIR / "bridged_tunnel.py", r"bridge_layers=BRIDGE_LAYERS", "bridge_layers=[]",
                         "bridged_tunnel.py declares bridge_layers=BRIDGE_LAYERS")
try:
    code, out = run("--no-preview", proj)
    r = table(out).get("sample_bridged")
    expect(code != 0, f"exit code non-zero (got {code})", out)
    expect(r is not None and r["result"] == "FAIL", "sample_bridged fails", out)
    if r:
        expect(r["ceilings"].startswith("FAIL"), f"it fails on ceilings ({r['ceilings']})")
        expect(all(r[c].startswith("ok") for c in ("solid", "on bed", "overhang")), "and on nothing else")
    expect(not list(proj.glob("*.st*")), "checking a part does not export files")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: an undersize pocket (negative clearance) fails the seated fit, and only the fit")
tmp, proj = scratch_copy(TEMPLATE, r"^CLEARANCE = FIT\.clearance\b", "CLEARANCE = -0.3",
                         "part_template.py sets CLEARANCE = FIT.clearance")
try:
    code, out = run("--no-preview", proj)
    r = table(out).get("part_name")
    expect(code != 0, f"exit code non-zero (got {code})", out)
    expect(r is not None and r["result"] == "FAIL", "the template part fails", out)
    if r:
        expect(r.get("fit", "").startswith("FAIL") and (seated(r.get("fit", "")) or 0) > 1.0,
               f"it fails on the seated fit with a real overlap ({r['fit']!r})")
        expect(all(r[c].startswith("ok") for c in ("solid", "on bed", "overhang", "ceilings")),
               "and on nothing else", out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: crush ribs not declared as allowed overlap fail the fit by the rib volume")
tmp, proj = scratch_copy(SAMPLES_DIR / "ribbed_tray.py", r"allowed_overlap=RIBS", "allowed_overlap=[]",
                         "ribbed_tray.py declares its ribs as allowed_overlap=RIBS")
try:
    code, out = run("--no-preview", proj)
    r = table(out).get("sample_ribbed")
    expect(code != 0, f"exit code non-zero (got {code})", out)
    expect(r is not None, "sample_ribbed is listed", out)
    if r and RIB_VOLUME:
        expect(r.get("fit", "").startswith("FAIL") and abs((seated(r.get("fit", "")) or 0) - RIB_VOLUME) < 0.1,
               f"it fails on the seated fit by the rib volume, ~{RIB_VOLUME} mm^3 ({r['fit']!r})")
        expect(not r["ceilings"].startswith("FAIL"), "its ceilings still pass")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: the _fixtures project (parts meant to fail) is skipped by a normal run")
expect(normal_rows and not any(name.startswith("fixture_") for name in normal_rows),
       f"no fixture_* part is listed (got {sorted(normal_rows)})")

print("Scenario: each fixture in tests/workshop/projects/_fixtures fails exactly its one check")
FIXTURE_FAILS = {                      # part -> the one column it must fail
    "fixture_ceiling": "ceilings",     # flat ceiling, no bridge layers declared
    "fixture_overhang": "overhang",    # 60 deg sloped overhang
    "fixture_floating": "on bed",      # lifted 1 mm off the bed
    "fixture_pocket_small": "fit",     # pocket floor too high: seated overlap only
    "fixture_exit_blocked": "fit",     # end wall across the exit: path overlap only
}
code, out = run("--no-preview", "_fixtures")
rows = table(out)
CHECK_COLS = check_cols(rows)
expect("fit" in CHECK_COLS and "ceilings" in CHECK_COLS, f"the table has check columns ({CHECK_COLS})", out)
expect(set(rows) == set(FIXTURE_FAILS) | {"fixture_oversize"},
       f"lists exactly the fixtures (got {sorted(rows)})", out)
expect(code == 1, f"exit code 1 (got {code})", out)
for name, col in FIXTURE_FAILS.items():
    r = rows.get(name)
    if not r:
        continue
    expect(r["result"] == "FAIL", f"{name} fails ({r['result']})")
    expect(r[col].startswith("FAIL"), f"{name} fails on {col} ({r[col]!r})")
    others = {c: r[c] for c in CHECK_COLS if c != col and r[c].startswith(("FAIL", "WARN"))}
    expect(not others, f"{name} passes every other check ({others})")
r = rows.get("fixture_pocket_small")
if r:
    expect((seated(r["fit"]) or 0) > 1.0 and path(r["fit"]) == 0.0,
           f"fixture_pocket_small: overlap seated, none along the path ({r['fit']!r})")
r = rows.get("fixture_exit_blocked")
if r:
    expect(seated(r["fit"]) == 0.0 and (path(r["fit"]) or 0) > 1.0,
           f"fixture_exit_blocked: no overlap seated, overlap along the path ({r['fit']!r})")
r = rows.get("fixture_overhang")
if r:
    expect(number(r["overhang"]) > 10.0, f"fixture_overhang reports a real steep area ({r['overhang']!r})")
r = rows.get("fixture_oversize")
if r:
    expect(r["result"] == "PASS", f"fixture_oversize passes ({r['result']})")
    expect(r["bed size"].startswith("WARN"), f"fixture_oversize warns on bed size ({r['bed size']!r})")
    others = {c: r[c] for c in CHECK_COLS if c != "bed size" and r[c].startswith(("FAIL", "WARN"))}
    expect(not others, f"fixture_oversize passes every other check ({others})")
expect(not list((WORKSHOP / "projects" / "_fixtures").glob("*.st*")), "the fixtures export no files")

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

print("Scenario: check-all renders a preview named for the part's version, beside its script")
tmp, proj = scratch_copy(TEMPLATE, r"^VERSION = 1\b", "VERSION = 1", "part_template.py sets VERSION = 1")
try:
    code, out = run(proj)
    png = proj / "preview_part_name.png"
    expect(code == 0, f"exit code 0 (got {code})", out)
    expect(png.is_file() and png.read_bytes()[:8] == PNG_MAGIC, "it writes preview_part_name.png (v1: plain name)", out)
    expect(png.is_file() and png.stat().st_size > 20_000, "the preview is a real render, not a stub")
    expect("preview_part_name.png" in out, "the output names the preview it wrote", out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: a version bump writes a new preview and leaves the older version's preview alone")
tmp, proj = scratch_copy(TEMPLATE, r"^VERSION = 1\b", "VERSION = 2", "part_template.py sets VERSION = 1")
try:
    old = proj / "preview_part_name.png"
    old.write_bytes(PNG_MAGIC + b"older version, keep me")
    code, out = run(proj)
    expect(code == 0, f"exit code 0 (got {code})", out)
    new = proj / "preview_part_name_v2.png"
    expect(new.is_file() and new.read_bytes()[:8] == PNG_MAGIC, "it writes preview_part_name_v2.png", out)
    expect(old.read_bytes() == PNG_MAGIC + b"older version, keep me", "preview_part_name.png is untouched")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: --no-preview skips rendering")
tmp, proj = scratch_copy(TEMPLATE, r"^VERSION = 1\b", "VERSION = 1", "part_template.py sets VERSION = 1")
try:
    code, out = run("--no-preview", proj)
    expect(code == 0, f"exit code 0 (got {code})", out)
    expect(not list(proj.glob("*.png")), "no PNG is written", out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: library screws cut into test parts in every hole situation pass (_hardware-test)")
code, out = run("_hardware-test")
rows = table(out)
HW = {"hw_vertical", "hw_sideways", "hw_face_down"}
expect(HW <= set(rows), f"lists the hardware test parts (got {sorted(rows)})", out)
for folder in ("_hardware-test", "_fixtures"):
    readme = TEST_WORKSHOP / "projects" / folder / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    expect("test" in text.lower() and f"tools/check_all.py --workshop tests/workshop {folder}" in text,
           f"tests/workshop/projects/{folder}/README.md says it is test-only and how to run it")
expect(code == 0, f"exit code 0 (got {code})", out)
for name in sorted(HW & set(rows)):
    expect(rows[name]["result"] == "PASS", f"{name} passes (got {rows[name]['result']})", out)
if "hw_vertical" in rows:
    r = rows["hw_vertical"]
    expect(r["orientation"] == "back_face_down", "hw_vertical prints back face down (holes vertical)")
    expect(number(r["ceilings"]) == 0.0 and "declared" not in r["ceilings"],
           f"hw_vertical: plain holes, no ceilings and no bridge layers ({r['ceilings']})")
if "hw_sideways" in rows:
    r = rows["hw_sideways"]
    expect(r["orientation"] == "bottom_end_down", "hw_sideways stands on its bottom end (holes sideways)")
    expect(r["overhang"].startswith("ok") and number(r["ceilings"]) == 0.0 and "declared" not in r["ceilings"],
           f"hw_sideways: teardrops leave no overhang and no ceiling ({r['overhang']}, {r['ceilings']})")
if "hw_face_down" in rows:
    r = rows["hw_face_down"]
    expect(r["orientation"] == "front_face_down", "hw_face_down prints front face down (heads toward the bed)")
    declared = re.search(r"([\d.]+) declared", r["ceilings"])
    expect(r["ceilings"].startswith("ok") and number(r["ceilings"]) == 0.0 and declared
           and float(declared.group(1)) > 50,
           f"hw_face_down: the Teks seat's bridge layers are accepted without a hand declaration ({r['ceilings']})")
    m = re.search(r"hw_face_down: ceilings: bridge layers at z ([\d./]+)", out)
    zs = [float(z) for z in m.group(1).split("/")] if m else []
    steps = [round(b - a, 3) for a, b in zip(zs, zs[1:])]
    expect(len(zs) == 3 and all(abs(s - 0.15) < 0.005 for s in steps),
           f"hw_face_down: seat + 2 bridge layers, 0.15 mm apart (the profile layer height) (z {zs})", out)

print("Scenario: the calibration coupon passes, its only ceilings are the cutter's bridge layers, and it fits the bed")
code, out = run("--no-preview", "calibration")
rows = table(out)
expect(set(rows) == COUPON, f"lists the coupon and its key (got {sorted(rows)})", out)
expect(code == 0, f"exit code 0 (got {code})", out)
for name in sorted(COUPON & set(rows)):
    r = rows[name]
    expect(r["result"] == "PASS", f"{name} passes (got {r['result']})", out)
    bad = {c: r[c] for c in check_cols(rows) if r[c].startswith(("FAIL", "WARN"))}
    expect(not bad, f"{name}: no check fails or warns, so it also fits the bed ({bad})")
if "coupon" in rows:
    r = rows["coupon"]
    declared = re.search(r"([\d.]+) declared", r["ceilings"])
    expect(number(r["ceilings"]) == 0.0 and declared and float(declared.group(1)) > 50,
           f"coupon: no undeclared ceiling; the Teks seat's bridge layers are accepted ({r['ceilings']})")
    m = re.search(r"coupon: ceilings: bridge layers at z ([\d./]+)", out)
    zs = [float(z) for z in m.group(1).split("/")] if m else []
    steps = [round(b - a, 3) for a, b in zip(zs, zs[1:])]
    expect(len(zs) == 3 and all(abs(s - 0.15) < 0.005 for s in steps),
           f"coupon: the only ceilings are the Teks seat + 2 bridge layers, 0.15 mm apart (z {zs})", out)
    src = (STARTER / "projects" / "calibration" / "coupon.py").read_text(encoding="utf-8")
    expect("BridgeLayer" not in src, "coupon.py declares no bridge layer by hand (the cutter reports them)")
if "coupon_key" in rows:
    c = rows["coupon_key"]["ceilings"]
    expect(number(c) == 0.0 and "declared" not in c, f"coupon_key has no ceilings ({c})")

print("Scenario: the starter workshop, copied as /setup-workshop does, checks clean and gets its docs")
tmp = Path(tempfile.mkdtemp(prefix="check_all_selftest_"))
try:
    ws = tmp / "workshop"
    shutil.copytree(STARTER, ws, ignore=GENERATED)
    for f in ("README.md", "printer.yaml", ".gitignore", "library/devices.yaml", "library/hardware.yaml",
              "projects/calibration/coupon.py", "projects/calibration/MEASURING.md"):
        expect((ws / f).is_file(), f"the starter has {f}")
    code, out = run("--no-preview", "--workshop", ws)
    rows = table(out)
    expect(code == 0 and set(rows) == COUPON, f"its calibration project passes (exit {code}, {sorted(rows)})", out)
    expect(all((ws / "reference" / n).is_file() for n in ("fasteners.md", "devices.md", "fit-and-clearance.md")),
           "check-all writes the three reference docs into it", out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: library growth: a new screw size added in YAML only is usable and passes")
# A copy of the code (lib/, library/, tools/) unchanged, plus one new YAML entry and a
# test part that uses it. Any code change needed for a new size would show here.
NEW_SIZE = """
  - id: screw.wood.12
    kind: countersunk_screw
    name: "#12 wood screw (selftest only)"
    imperial: "#12"
    source: estimated
    dimensions: {clearance_d: 5.8, csk_d: 11.5, csk_angle: 90, thread_d: 5.5, head_d: 11.0, length: 50}
    notes: Added by check_all_selftest.py in a temp copy; not a real entry.
"""
tmp = Path(tempfile.mkdtemp(prefix="check_all_selftest_"))
try:
    copy_template(tmp, "lib", "library", "tools")
    hw = tmp / "library" / "hardware.yaml"
    hw.write_text(hw.read_text(encoding="utf-8") + NEW_SIZE, encoding="utf-8")
    proj = tmp / "projects" / "_growth"
    proj.mkdir(parents=True)
    src = (TEST_WORKSHOP / "projects" / "_hardware-test" / "screw_situations.py").read_text(encoding="utf-8")
    src, n = re.subn(r'library\.get\("screw\.wood\.10"\)', 'library.get("screw.wood.12")', src)
    expect(n == 1, 'screw_situations.py picks its countersunk screw with library.get("screw.wood.10")')
    (proj / "screw_situations.py").write_text(src, encoding="utf-8")
    code, out = run_copy(tmp, proj)
    rows = table(out)
    expect(code == 0 and HW <= set(rows) and all(rows[n]["result"] == "PASS" for n in HW),
           f"all hardware test parts pass with screw.wood.12 (exit {code})", out)
    if "hw_sideways" in rows:
        expect(rows["hw_sideways"]["fit"].startswith("ok"),
               f"the #12 dummy fits its own hole and backs out ({rows['hw_sideways']['fit']!r})")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: a device feature's position across the width (from_centre) becomes x in the device frame")
# A copy of lib/ and library/ plus one test device; the library is asked for
# its features the way a part script would.
TEST_DEVICE = """
  - id: device.selftest.box
    kind: boxy_device
    name: Selftest box (selftest only)
    source: spec
    dimensions: {length: 50, width: 30, thickness: 10}
    datum: Top end, centre line of the front face.
    features:
      port:   {from_bottom: 0, from_centre: 8, face: bottom}
      slot:   {from_top: [5, 10], from_centre: [-6, -2], face: front}
      button: {from_top: 20, from_centre: null, face: front}
"""
FEATURE_PROBE = """
import sys
sys.path.insert(0, "lib")
from partkit import library
d = library.get("device.selftest.box")
for name in ("port", "slot", "button"):
    f = d.feature(name)
    print(name, "x=" + repr(f.get("x", "absent")), "y=" + repr(f.get("y")))
print("shared", d.shared, library.get("device.test.fob").shared)
"""
tmp = Path(tempfile.mkdtemp(prefix="check_all_selftest_"))
try:
    copy_template(tmp, "lib", "library")
    dev = tmp / "library" / "devices.yaml"
    dev.write_text(dev.read_text(encoding="utf-8") + TEST_DEVICE, encoding="utf-8")
    p = subprocess.run([sys.executable, "-c", FEATURE_PROBE], capture_output=True, text=True, cwd=tmp)
    out = p.stdout + p.stderr
    feats = dict(l.split(" ", 1) for l in p.stdout.splitlines() if " " in l)
    expect(p.returncode == 0, f"the library loads the test device (exit {p.returncode})", out)
    expect(feats.get("port") == "x=8.0 y=0.0",
           f"port: 8 mm right of the centre line is x = 8 ({feats.get('port')!r})", out)
    expect(feats.get("slot") == "x=(-6.0, -2.0) y=(40.0, 45.0)",
           f"slot: a range across the width is an x range, sorted ({feats.get('slot')!r})", out)
    expect(feats.get("button") == "x='absent' y=30.0",
           f"button: from_centre null (unknown) gives no x ({feats.get('button')!r})", out)
    expect(feats.get("shared") == "True False",
           f"an entry knows whether it is shared or the workshop's own ({feats.get('shared')!r})", out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: the shared library has all four categories, no used_in lists, and empty ones load cleanly")
for n in ("devices.yaml", "hardware.yaml", "interfaces.yaml", "stock.yaml"):
    f = ROOT / "library" / n
    text = f.read_text(encoding="utf-8") if f.is_file() else ""
    expect(f.is_file() and text.lstrip().startswith("#"), f"library/{n} exists with a schema header")
    expect(not re.search(r"^\s+used_in:", text, flags=re.M), f"library/{n} stores no used_in (it is found, not kept)")
for n in ("interfaces.yaml", "stock.yaml"):
    text = (ROOT / "library" / n).read_text(encoding="utf-8") if (ROOT / "library" / n).is_file() else ""
    expect(re.search(r"^entries: \[\]\s*$", text, flags=re.M), f"library/{n} has no entries yet (entries: [])")
code, out = run("--no-preview", "_fixtures")
expect("Reference docs:" in out and "could not regenerate" not in out,
       "check-all loads every category and writes the docs", out)

print("Scenario: an id defined in both the shared library and the workshop's is an error")
tmp = Path(tempfile.mkdtemp(prefix="check_all_selftest_"))
try:
    ws = make_workshop(tmp / "ws")
    dev = ws / "library" / "devices.yaml"
    dev.write_text(dev.read_text(encoding="utf-8").replace("id: device.test.fob", "id: device.generic.fan_3010"),
                   encoding="utf-8")
    code, out = run("--no-preview", "--workshop", ws, "samples")
    expect(code != 0, f"exit code non-zero (got {code})", out)
    expect("defined twice" in out and "library/devices.yaml" in out,
           "the message names the id's two files", out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: check-all writes the workshop's reference docs from the YAML and the part scripts")
# A copy of lib/, library/, tools/ and a fresh test workshop. Edit dimensions in
# the shared YAML, the workshop's YAML and printer.yaml, run check-all, read the docs.
tmp = Path(tempfile.mkdtemp(prefix="check_all_selftest_"))
try:
    copy_template(tmp, "lib", "library", "tools")
    ws = make_workshop(tmp / "ws")
    ref = ws / "reference"
    DOCS = ("fasteners.md", "devices.md", "fit-and-clearance.md")
    code, out = run_copy(tmp, "--no-preview", "--workshop", ws)
    expect(code == 0, f"exit code 0 (got {code})", out)
    for n in DOCS:
        text = (ref / n).read_text(encoding="utf-8") if (ref / n).is_file() else ""
        expect(text.startswith("# ") and "Do not edit" in text, f"workshop/reference/{n} is written, marked generated")
    dev = (ref / "devices.md").read_text(encoding="utf-8")
    fas = (ref / "fasteners.md").read_text(encoding="utf-8")
    expect("`device.test.fob` (boxy_device, yours), used in `samples/ribbed_tray`" in dev,
           "devices.md marks the workshop's own device and finds the script that uses it", dev[:2000])
    teks = next((l for l in fas.splitlines() if l.startswith("|") and "screw.teks.9" in l), "")
    expect("shared" in teks and "`calibration/coupon`" in teks,
           f"fasteners.md marks shared entries and finds their users ({teks!r})")
    edit(tmp / "library" / "hardware.yaml", r"(id: screw\.teks\.9.*?seat_d: )15\.0", r"\g<1>15.5",
         "hardware.yaml gives screw.teks.9 seat_d: 15.0")
    edit(ws / "library" / "devices.yaml", r"(id: device\.test\.fob.*?thickness: )14\b", r"\g<1>14.5",
         "the test workshop gives device.test.fob thickness: 14")
    pr = ws / "printer.yaml"
    pr.write_text(pr.read_text(encoding="utf-8") + "\nmaterials:\n  PETG:\n    fits:\n      slide:\n"
                  "        {clearance: 0.25, source: measured, date: 2026-12-01, filament: Selftest}\n",
                  encoding="utf-8")
    (ref / "fasteners.md").write_text(fas + "\nHand-written line; check-all must overwrite it.\n", encoding="utf-8")
    code, out = run_copy(tmp, "--no-preview", "--workshop", ws)
    fas = (ref / "fasteners.md").read_text(encoding="utf-8")
    dev = (ref / "devices.md").read_text(encoding="utf-8")
    fit = (ref / "fit-and-clearance.md").read_text(encoding="utf-8")
    teks = next((l for l in fas.splitlines() if l.startswith("|") and "screw.teks.9" in l), "")
    expect("15.5" in teks and "15.0" not in teks, f"the Teks row shows the new seat (15.5) ({teks!r})", out)
    fob = dev.split("device.test.fob", 1)[-1]
    thick = next((l for l in fob.splitlines() if l.startswith("|") and "thickness" in l), "")
    expect("14.5" in thick, f"the test fob's thickness row shows 14.5 ({thick!r})", out)
    petg = next((l for l in fit.splitlines() if l.startswith("|") and "PETG" in l and "slide" in l), "")
    pla = next((l for l in fit.splitlines() if l.startswith("|") and "PLA" in l and "slide" in l), "")
    expect("0.25" in petg and "measured" in petg and "0.3" in pla,
           f"printer.yaml overrides PETG slide (0.25, measured); PLA keeps the base 0.3 ({petg!r}, {pla!r})", out)
    cal = next((l for l in fit.splitlines() if l.startswith("| PLA") and "not measured yet" in l), "")
    expect(bool(cal), "fit-and-clearance.md shows the PLA calibration_log entry as not measured yet", out)
    expect("Hand-written line" not in fas, "a hand edit in a generated doc is overwritten")
    expect("fasteners.md" in out and "updated" in out, "the output names the docs it updated", out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: the part template, copied unchanged into a new project, passes check-all")
# /new-part starts from templates/part_template.py, so the template itself must
# be print ready, and it must take its hardware and device sizes from the library.
tmp = Path(tempfile.mkdtemp(prefix="check_all_selftest_"))
try:
    copy_template(tmp, "lib", "library", "tools")
    proj = tmp / "projects" / "template-test"
    proj.mkdir(parents=True)
    src = TEMPLATE.read_text(encoding="utf-8")
    (proj / "part_name.py").write_text(src, encoding="utf-8")
    code, out = run_copy(tmp, proj)
    rows = table(out)
    expect(code == 0 and rows.get("part_name", {}).get("result") == "PASS",
           f"the template part passes (exit {code})", out)
    if "part_name" in rows:
        bad = {c: v for c, v in rows["part_name"].items() if v.startswith(("FAIL", "WARN"))}
        expect(not bad, f"the template: no check fails or warns ({bad})")
        expect(rows["part_name"]["fit"].startswith("ok seated"),
               f"the template declares a device fit test ({rows['part_name']['fit']!r})")
    expect((proj / "preview_part_name.png").exists(), "check-all renders the template's preview", out)
    expect(re.search(r'library\.get\("screw\.', src) and re.search(r'library\.get\("device\.', src),
           "the template takes its screw and device from the library by id")
    dev_id = re.search(r'library\.get\("(device\.[^"]+)"\)', src)
    shared_text = (ROOT / "library" / "devices.yaml").read_text(encoding="utf-8")
    expect(dev_id and f"id: {dev_id.group(1)}" in shared_text,
           "the template's device is in the shared library, so it works in any workshop")
    expect(not re.search(r"(?i)(hole|csk|countersink|clearance_d)\w*\s*=\s*\d", src),
           "the template has no raw screw-hole numbers")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("Scenario: nothing in the template was written by any of these runs")
after = snapshot()
changed = sorted(str(p.relative_to(ROOT)) for p in set(BEFORE) | set(after) if BEFORE.get(p) != after.get(p))
expect(not changed, f"template files unchanged (changed: {changed})")

print()
if failures:
    print(f"{len(failures)} expectation(s) failed")
    sys.exit(1)
print("All expectations met")
