# Keeping games up to date with the kit

A game's GitHub workflows don't hold the kit's steps themselves: they call the kit's own
workflows, at a kit release. `edugame new --github` and the template repository set this up:

```yaml
# .github/workflows/build.yml
jobs:
  kit:
    uses: togetherings/edugame-kit/.github/workflows/game.yml@v0.3.0
```

`game.yml` checks the game, builds the zips and plays the game in a real Kolibri
(`edugame kolibri-test`); `game-pages.yml` publishes it to GitHub Pages. They install the kit
of the same release, so `@v0.3.0` means kit 0.3.0 throughout: the save helper in the zips, the
build, the checks.

## When the kit has a new release

Each game has `.github/dependabot.yml`. Within a day of a kit release, Dependabot opens a pull
request in the game called something like "Bump togetherings/edugame-kit/.github/workflows/game.yml
from 0.3.0 to 0.3.1", with the kit's release notes in it. (To have it look now: the game's
**Insights > Dependency graph > Dependabot > Check for updates**.)

1. The game's checks run on the pull request with the new kit: its own tests, `edugame check`,
   the build, and playing it in a real Kolibri.
2. Read the release notes' **What games need to do**. Usually nothing: fixes in the save helper
   reach the game through its next build. When a game must change its own code (say, a new
   way to save), make that change on the same pull request, or on another one.
3. When **Checks passed** passes, merge it. The next release of the game has the new kit.

Dependabot also keeps the GitHub actions (checkout, setup-python ...) up to date, in one pull
request for all of them.

To be told about every kit release yourself, choose **Watch > Custom > Releases** on the kit's
GitHub page.

## Moving to 0.5.0

Nothing has to change; CHANGELOG.md's 0.5.0 "What games need to do" lists what's worth doing: About's words
(`about`, `credits`), text in `rem`, `edugame check`'s contrast notes, "Download {game}" for games that changed the
kit's `kit.get_title`, and draft languages marked only with `"_draft"`.

## Moving to 0.4.0

0.4.0 changes the starter's `build.yml`, which Dependabot doesn't touch (it only moves the `@vX.Y.Z`). Once, by hand
(or ask for a pull request), copy these from the starter ([`edugame/templates/github/build.yml`](../edugame/templates/github/build.yml)):

1. `push:` only for `main` (`branches: [main]`): pull requests run the checks themselves, so they ran twice.
2. The `concurrency:` section: a newer push to a pull request stops the older run's checks.
3. `games-page: true`, to play the game on the Kolibri Games games page too (its play steps may need
   `game.where == "games-page"`: see [platforms/KOLIBRI.md](platforms/KOLIBRI.md)).
4. A game with many packages: `kolibri-jobs: N` to play them in N jobs at once. Pull requests that change only
   some packages already play only those.
5. A browser test of its own job: use the `browser-tests:` input instead, and `edugame.testing` (`open_game`
   waits for the test page to settle: tests that clicked straight after changing its controls could fail now and
   then).

A game's own slow jobs (SINGE's Geodata, Plenty Heaps' Map maker) can skip pull requests that change only
documents too: check out with `fetch-depth: 2`, run
`git diff --name-only HEAD^1 HEAD > changed.txt && edugame changes --files changed.txt`, and skip the rest when
it prints `game=false`. (Waiting for the kit's job with `needs: kit` would make them wait for every kit job.)

## Moving a game made before 0.3.0

Games made before 0.3.0 have the kit's steps in their own `build.yml` and `pages.yml`, with
`KIT_VERSION: main`. Once, by hand (or ask for a pull request):

1. Replace `.github/workflows/build.yml` and `pages.yml` with the starter's
   ([`edugame/templates/github/`](../edugame/templates/github/)). Keep anything the game added:
   its own tests go in `with: tests: ...` (like `tests: node tests/run-tests.js`), browser tests
   that need Playwright in `browser-tests: ...` (they run with the same kit release), and a game that
   also built one zip per language (`edugame build --each-language`) adds `each-language: true`,
   and a game with many packages that are the same game with other words can play only the first
   in Kolibri with `kolibri-packages: 1` (every package is played by default), and attach bundles
   to its releases instead of every package's zip with `release-bundles: true`;
   other jobs stay as jobs of their own, listed in **Checks passed**'s `needs`.
2. Add [`dependabot.yml`](../edugame/templates/github/dependabot.yml) as `.github/dependabot.yml`.
3. Add `tests/kolibri_play.py` (see [platforms/KOLIBRI.md](platforms/KOLIBRI.md)) so the
   real-Kolibri test checks saving, or `kolibri: false` to skip it.

The check jobs are then called **Kit / Build** and **Kit / Real Kolibri**; **Checks passed** keeps
its name, so the "Protect main" ruleset doesn't change.

## Releasing the kit

1. `python tools/bump_version.py 0.3.1` (it changes `__version__`, the workflows' `KIT_REF` and the
   starter's `@v...`), and add `## 0.3.1` to CHANGELOG.md with a **What games need to do** part.
2. Merge that, then publish a release on GitHub with the tag `v0.3.1`. The Release workflow
   attaches the files and the notes; the Template repository workflow updates edugame-template;
   Dependabot opens pull requests in the games.

Between merging and publishing, the starter names a release that doesn't exist yet, so publish
soon after merging.
