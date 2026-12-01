---
name: update
description: Pull the latest claude_printing template (code, rules, shared library, skills) into this checkout, then re-check the user's workshop parts against it and report anything that changed or broke. Use when the user asks to update, sync or pull the template, get the latest changes, or on /update.
---

# /update

The template is this repo; the user's parts are in `workshop/`, which the
template ignores, so a pull never touches them. What can change for them:
the checker, the shared library, the base printer profile, the rules and
the skills.

## 1. Pull

1. Upstream remote: `upstream` if it exists (a fork), else `origin`. Branch:
   that remote's default (`git remote show <remote>` → HEAD branch).
2. `git status --porcelain` in the template. Local changes to template files
   (not `workshop/`, which is ignored)? List them and ask: keep them (stash,
   pull, pop) or drop them. Never discard them without a yes.
3. `git fetch <remote>`, then show what's coming:
   `git log --oneline HEAD..<remote>/<branch>` and
   `git diff --stat HEAD..<remote>/<branch>`.
4. `git merge --ff-only <remote>/<branch>`. If it can't fast-forward (the
   user has their own template commits), `git merge <remote>/<branch>`;
   on a conflict, stop and show it rather than guessing.

## 2. Re-check the workshop

- `python tools/check_all.py --no-preview`. Compare with before the pull:
  a part that used to pass and now fails, or whose fit numbers changed,
  is a result of the update. Name the change that caused it (a shared
  library value, a new check, a base profile clearance).
- Don't change any part on your own: each fix is a `/redesign` the user
  decides on.
- Changes in `templates/workshop/` (the starter: calibration coupon,
  printer.yaml layout) don't reach an existing workshop by themselves. Say
  what changed and offer to apply it.
- New or changed skills: mention them in one line each.

## 3. Commit the regenerated docs

check-all rewrote `workshop/reference/`. If it changed, commit it in the
workshop repo ("Regenerate reference after template update") and push if
the workshop has a remote: `git -C workshop push origin HEAD`.
