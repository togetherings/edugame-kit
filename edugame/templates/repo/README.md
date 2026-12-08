# {{title}}

**[Play it]({{site}})** · [Download {{title}}]({{releases}})

{{description}}

A {{type}} Game made with [EduGame Kit](https://github.com/togetherings/edugame-kit): one zip works in Kolibri
(through Kolibri Studio, with Kolibri Games scoreboards for Scored Games), in Moodle and other SCORM 1.2 learning
systems, and unzipped on RACHEL.

## How it plays

(What the learner does, what it teaches, and how it saves or scores. For a game with levels or lessons, a table of
them and their scoreboards.)

## Languages

{{languages}}. Every word is in `lang/<code>.json`; `edugame translate . es` adds a language to translate.

## Download {{title}}

Anyone can use it: download the latest zip from the [releases]({{releases}}).

- **Kolibri**: upload it to a channel in Kolibri Studio as an HTML5 app.
- **Moodle** and other learning systems: add it as a SCORM package.
- **RACHEL**: unzip it into the modules folder.

## Working on it

```bash
pip install git+https://github.com/togetherings/edugame-kit
edugame preview .                  # play it on the kit's test page
edugame check .                    # problems, and missing words
python -m tests.e2e_browser        # the browser test (pip install playwright)
edugame kolibri-test .             # play it in a real Kolibri (pip install kolibri playwright)
edugame build . -o dist            # the zip
```

On GitHub, the **Build** workflow checks, builds and plays the game on every pull request and every change to
`main`, and attaches the zips to each release. A pull request that changes only documents skips the slow checks.

### Setting up the repository (once)

- **Settings > Pages > Source: GitHub Actions**, for the game's web page.
- **Settings > General > Pull Requests: Automatically delete head branches.**
- **Settings > Rules > Rulesets > New ruleset > Import a ruleset**: `protect-main.json` from EduGame Kit's
  [docs/rulesets](https://github.com/togetherings/edugame-kit/tree/main/docs/rulesets). Changes then reach `main`
  only through pull requests, once **Checks passed** passes.

## Releasing

Bump `version` in `edugame.json`, add a section to `CHANGELOG.md`, and merge. Then **Releases > Draft a new
release** with a tag like `v0.1.0` that matches the version: the zips are attached to it.
