"""
Check that every declared part is print ready, and print a pass/fail table.

Usage:
    python tools/check_all.py                  every project in workshop/projects/
    python tools/check_all.py wall-mount       one project (by folder name)
    python tools/check_all.py path/to/folder   any folder of part scripts
    --no-preview                               skip rendering the previews (faster)
    --workshop DIR                             use another workshop (default:
                                               $PARTKIT_WORKSHOP, else workshop/)

The workshop is the user's own folder (projects/, library/, printer.yaml,
reference/); /setup-workshop creates it. The test suite uses
`--workshop tests/workshop`.

A part is any top-level script in a project folder that imports `partkit`
and defines PART (a partkit.Part) or PARTS (a list of them). The script is
imported, not run, so it must keep its export under `if __name__ ==
"__main__":`. Project folders starting with "_" (test fixtures) are skipped
unless named explicitly.

Checks, against the workshop's printer profile (workshop/printer.yaml):
    material   the declared material exists in the profile
    solid      valid, and exactly one solid
    on bed     zmin = 0 in print orientation
    bed size   fits the bed (warning only)
    overhang   sloped down faces past 45 deg (+2 deg tessellation allowance)
    ceilings   flat down faces, minus the declared bridge layers
    fit        device dummy overlap, seated and along the insert/remove path,
               minus the declared allowed overlap (crush ribs)

It also renders each part's three-view preview, preview_<out_name>.png
beside its script (on the wall / on the bed / with the device). The name
follows the version rule, so an older version's preview is never touched.
Fixture folders ("_"-prefixed) get no preview.

Every run also rewrites workshop/reference/*.md from the library YAML, the
printer profile and the part scripts (lib/partkit/refdocs.py). Nothing in
the template is written. A doc it can't regenerate fails the run.

Exit code: 0 when every part passes (warnings allowed), 1 when any part
fails, 2 for a usage error (including: no workshop yet).
"""

import importlib.util
import os
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))

from partkit import Part, load_profile  # noqa: E402
from partkit.checks import check_part  # noqa: E402
from partkit.common import WORKSHOP_ENV, workshop_dir  # noqa: E402
from partkit.preview import render as render_preview  # noqa: E402
from partkit.refdocs import regenerate as regenerate_docs  # noqa: E402

COLUMNS = ["material", "solid", "on bed", "bed size", "overhang", "ceilings", "fit"]
NO_WORKSHOP = ("check_all: no workshop at {w}. Run /setup-workshop in Claude Code to create one "
               "(or pass --workshop DIR).")


def shown(p):
    """A path relative to the template when it is inside it."""
    try:
        return Path(p).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)


def project_dirs(arg):
    projects = workshop_dir() / "projects"
    if arg is None:
        if not projects.is_dir():
            print(NO_WORKSHOP.format(w=shown(workshop_dir())), file=sys.stderr)
            sys.exit(2)
        return sorted(d for d in projects.iterdir()
                      if d.is_dir() and not d.name.startswith(("_", ".")))
    for cand in (projects / arg, Path(arg)):
        if cand.is_dir():
            return [cand.resolve()]
    print(f"check_all: no project named {arg!r} (looked in {shown(projects)} and as a path)", file=sys.stderr)
    sys.exit(2)


def part_scripts(project):
    for py in sorted(project.glob("*.py")):
        if "partkit" in py.read_text(encoding="utf-8", errors="replace"):
            yield py


def load_parts(py):
    """Import a part script and return its declared Parts."""
    mod_name = f"_part_{py.parent.name}_{py.stem}".replace("-", "_")
    spec = importlib.util.spec_from_file_location(mod_name, py)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    parts = list(getattr(mod, "PARTS", [])) or [getattr(mod, "PART", None)]
    parts = [p for p in parts if isinstance(p, Part)]
    if not parts:
        raise ValueError(f"{py.name} imports partkit but declares no PART")
    return parts


def main(argv):
    previews = "--no-preview" not in argv
    argv = [a for a in argv if a != "--no-preview"]
    if "--workshop" in argv:
        i = argv.index("--workshop")
        if i + 1 >= len(argv):
            print("check_all: --workshop needs a folder", file=sys.stderr)
            return 2
        os.environ[WORKSHOP_ENV] = str(Path(argv[i + 1]).resolve())
        argv = argv[:i] + argv[i + 2:]
    if len(argv) > 1 or (argv and argv[0] in ("-h", "--help")):
        print(__doc__)
        return 2
    dirs = project_dirs(argv[0] if argv else None)
    profile = load_profile()
    print(f"Workshop: {shown(workshop_dir())}" + ("" if workshop_dir().is_dir() else " (none)"))
    print(f"Printer profile: {profile.name} ({profile.source}), {profile.nozzle_d} mm nozzle, "
          f"{profile.layer_height} mm layers, bed {' x '.join(f'{v:.0f}' for v in profile.bed)} mm")
    try:
        changed = regenerate_docs()
        print("Reference docs: " + ("no workshop, skipped" if changed is None else
                                    ", ".join(shown(p) for p in changed) + " updated"
                                    if changed else "up to date"))
        docs_ok = True
    except Exception as e:  # report it, check the parts anyway, fail at the end
        print(f"Reference docs: could not regenerate: {e}")
        docs_ok = False

    header = ["part", "project", "orientation"] + COLUMNS + ["result"]
    rows, notes, any_fail, written = [], [], False, []
    for project in dirs:
        for py in part_scripts(project):
            t0 = time.time()
            try:
                parts = load_parts(py)
            except Exception as e:  # a broken script is a failed part, not a crash
                any_fail = True
                rows.append([py.stem, project.name, "?"] + ["-"] * len(COLUMNS) + ["FAIL"])
                notes.append(f"{py.stem}: could not import {py.name}: {e!r}\n"
                             + traceback.format_exc(limit=-3))
                continue
            for part in parts:
                checks = check_part(part, profile)
                failed = any(c.status == "fail" for c in checks)
                any_fail |= failed
                cells = {c.column: (c.text if c.column == "material" and c.status == "ok" else c.cell)
                         for c in checks}
                rows.append([part.out_name, project.name, part.orientation.name]
                            + [cells[col] for col in COLUMNS] + ["FAIL" if failed else "PASS"])
                notes += [f"{part.out_name}: {c.column}: {c.detail}" for c in checks
                          if c.detail]
                if previews and not project.name.startswith("_"):  # no previews for fixtures
                    try:
                        written.append(render_preview(part, profile, py.parent))
                    except Exception as e:  # a preview problem is reported, not a check failure
                        notes.append(f"{part.out_name}: preview: could not render: {e!r}")
            print(f"  checked {py.relative_to(project.parent)} in {time.time() - t0:.1f} s",
                  file=sys.stderr)

    if not rows:
        print("No declared parts found.")
        return 1
    widths = [max(len(str(r[i])) for r in [header] + rows) for i in range(len(header))]
    fmt = lambda r: "| " + " | ".join(str(c).ljust(w) for c, w in zip(r, widths)) + " |"  # noqa: E731
    print(fmt(header))
    print("|" + "|".join("-" * (w + 2) for w in widths) + "|")
    for r in rows:
        print(fmt(r))
    for n in notes:
        print("  " + n)
    for w in written:
        print(f"  preview: {w}")
    n_fail = sum(r[-1] == "FAIL" for r in rows)
    print(f"{len(rows) - n_fail} of {len(rows)} parts pass" + ("" if not n_fail else f"; {n_fail} FAIL"))
    return 1 if any_fail or not docs_ok else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
