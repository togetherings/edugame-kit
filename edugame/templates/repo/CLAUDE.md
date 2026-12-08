# Notes for working on this repository

- {{title}} is a **{{type}} Game** made with EduGame Kit (github.com/togetherings/edugame-kit). Read the kit's
  docs/MAKING_GAMES.md, docs/HELPER.md (saving) and docs/SCORING.md (scores) before changing saving or scoring.
- The game's files are at the top of the repository; `exclude` in `edugame.json` keeps the README, tests and other
  repository files out of the zip.
- Plain JavaScript that runs on old phones: no build step, no libraries loaded from other servers.
- Games run in sandboxed frames (Kolibri): no forms that submit, `alert()`, pop-ups or downloads, and no
  `focus()` without a tap. Save as the learner plays: a save made as they leave may never arrive.
- 0 is a value: never test a time, index, level or score for truth (`if (!value)`).
- High contrast where it matters, in both themes: text 4.5:1, things to press 3:1 (`edugame check` notes the rest).
  Size text in `rem`, so the kit's Text size option reaches it. The About panel (ⓘ) shows `about` and `credits`
  from `lang/`.
- Every word players see is in `lang/*.json`, in every language. Sentence case for everything (titles, buttons,
  labels too), plain words, active voice, and the Oxford comma in English lists.
- Every update: bump `version` in `edugame.json`, add a CHANGELOG section (a plain `## X.Y.Z` heading), and run
  `edugame check .` and `python -m tests.e2e_browser`. GitHub also plays it in a real Kolibri and on the
  Kolibri Games games page.
- Changes reach `main` through pull requests only; the owner merges and publishes releases (tag `vX.Y.Z`).
