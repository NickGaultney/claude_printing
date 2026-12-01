# claude_printing

A template for designing 3D-printed parts (wall mounts, cradles, brackets,
enclosures) with [Claude Code](https://claude.com/claude-code) and
[CadQuery](https://cadquery.readthedocs.io). You describe the part; Claude
writes a parametric script from the template, takes every screw and device
size from a shared library, checks that it prints without supports on your
printer, renders a preview, and exports the STL and STEP.

Your own parts, measurements and printer settings stay in your **workshop**:
a folder inside your copy that this repo ignores, with its own (private) git
repo. You pull template updates without touching your work, and nobody sees
your projects unless you share them.

## Getting started

1. Install Python 3.10+ and the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Get a copy and open it in Claude Code:

   ```bash
   git clone https://github.com/NickGaultney/claude_printing.git
   cd claude_printing
   claude
   ```

   Fork it on GitHub first if you plan to send changes back.

3. Run `/setup-workshop`. Claude asks for your printer, creates `workshop/`
   with its own git repo (and a private GitHub repo if you want one), and
   exports a calibration coupon.
4. Print the coupon, measure it (`workshop/projects/calibration/MEASURING.md`)
   and paste the results to Claude: your clearances become measured values.
5. Ask for a part, or run `/new-part`.

## Working with Claude

| Command | What it does |
|---|---|
| `/setup-workshop` | creates your workshop: printer profile, calibration coupon, git repo |
| `/new-part` | asks what matters, builds from the template and the library, checks, exports, commits and tags `<part>-v1` in your workshop |
| `/redesign` | the next `<part>_v<N>` files beside the old ones, a README version row, a commit and a tag |
| `/add-to-library` | a device or screw from a photo, spec link or caliper numbers, with its source recorded |
| `/update` | pulls the latest template and re-checks your parts against it |

## What's where

```
claude_printing/              this repo: the template (shared)
├── CLAUDE.md                 how Claude works here (read automatically)
├── .claude/skills/           the commands above
├── lib/partkit/              part declaration, library loader, cutters, checks, previews
├── tools/check_all.py        checks every part, renders previews, writes your reference docs
├── library/                  shared entries: screws, inserts, glands, boards and modules
│   └── printers/             base printer profiles (prusa_mk3)
├── reference/                hand-written know-how (fasteners, fits, devices)
├── conventions/              design rules: no supports, modeling workflow, versioning
├── templates/
│   ├── part_template.py      starting point for every part
│   └── workshop/             what /setup-workshop copies to workshop/
├── tests/workshop/           a stand-in workshop for the self-test
└── workshop/                 YOURS (ignored by this repo; its own git repo)
    ├── projects/             one folder per project: script, STL/STEP, preview, README
    ├── library/              devices and hardware only you use
    ├── printer.yaml          your printer: a base profile plus your measurements
    └── reference/            tables generated from the library and your parts
```

## By hand

- Check: `python tools/check_all.py [project]` (exit 0 = print ready;
  `--no-preview` skips the PNGs).
- Export: `python workshop/projects/<project>/<part>.py` writes the STL and
  STEP.
- Old versions: `git -C workshop tag` lists them;
  `git -C workshop checkout <part>-v<N>`.
- Update the template: `git pull` (or `/update`). Your workshop is never
  touched by it.
- Self-test of the checker (after changing `lib/` or `tools/`):
  `python tools/check_all_selftest.py`.

## Contributing

Improvements to the code, rules or shared library are welcome as pull
requests from a fork. Keep personal things (your projects, your printer's
numbers) in your workshop, not in the template.

## License

[MIT](LICENSE)
