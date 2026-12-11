# GitHub Pages

A game can have its own web page on GitHub Pages, where anyone can read about it, play it in the
browser, and download it for their school. `edugame pages` builds the site:

```bash
edugame pages my-game -o site --repo your-name/my-game
```

```
site/
  index.html   the front page: title, description, Play, the languages, where to get the game
  play/        the game itself (saves stay in the visitor's browser)
```

A game with `packages` in its `edugame.json` gets each package at `play/<package id>/`, and the
front page lists them, each with its own Play button. A game with packages can have a menu page of
its own instead: see [A site with a menu](#a-site-with-a-menu-games-with-packages).

The kit publishes one of its own examples this way: Number Hunt, at
`https://togetherings.github.io/edugame-kit/` (see `.github/workflows/pages.yml`, which calls
`game-pages.yml` as games do).

## Setting it up for a game's repository

1. Make the repository with the game folder at its top (`edugame.json`, `index.html`, `lang/` ...).
   The quickest way is **Use this template** on
   [edugame-template](https://github.com/togetherings/edugame-template), which has everything already.
   `edugame new my-game --github` adds the workflow for you, as `.github/workflows/pages.yml` (with
   `build.yml`, which builds the zips).
   For a game made earlier, copy
   [`edugame/templates/github/pages.yml`](../../edugame/templates/github/pages.yml) there (see
   [UPDATING.md](../UPDATING.md)). It calls the kit's `game-pages.yml` at a kit release, which
   Dependabot keeps up to date.
2. Push it to GitHub. Free GitHub Pages need a public repository.
3. In the repository, open **Settings > Pages**, and under **Build and deployment** set
   **Source** to **GitHub Actions**.
4. Push to `main` (or run the workflow from the **Actions** tab). The site appears at
   `https://<your account>.github.io/<repository>/`.

The `.github` folder is never put in the game's zips.

Put the site's address at the top of the game's README, where people look first: `edugame new --repo
owner/name` writes a README that starts with **Play it** (the site) and **Download {game}** (the
latest release).

Once, in the repository's **Settings** (the starter's README lists them too):

- **General > Pull Requests:** tick **Automatically delete head branches**, so merged branches go away.
- **Rules > Rulesets > New ruleset > Import a ruleset:** [`docs/rulesets/protect-main.json`](../rulesets/README.md).
  Changes then reach `main` through pull requests, and only when the Build workflow's **Checks passed** job
  passes. A pull request that changes only documents skips the slow checks and still passes, so the ruleset
  never needs changing.

## A site with a menu (games with packages)

A game made of packages (LIT's lessons, SINGE's maps) can have its own menu page, in the game's
own look, and a site where **each package in each language has its own address**:

```
site/
  index.html            goes to the menu in the visitor's language
  en/                   the menu in English
  en/lesson-03/         lesson 3 in English
  en-gb/lesson-03/      lesson 3 in British English
  fr/                   the menu in French (only the packages that are in French)
  play/lesson-03/       an address from before the menu: goes to the new one
```

The language's part of an address is its code in lower case (`en-GB` is `en-gb`). The bare address
goes to the menu in the language chosen last on the site, then `?lang=`, then the browser's
languages, then the game's default. All the pages share one save, since they're one website.

The quickest start is the kit's starter menu:

```
edugame menu my-game        # adds menu.html and menu/ (menu.js, menu.css), and pages.menu in edugame.json
```

It lists the packages as buttons (a tick once a package is done, the first one not done as "Next"),
with "3 of 8 done" and "Download {game}" (below). Its words are the kit's (`kit.menu_heading`
"Lessons", `kit.menu_done`, `kit.menu_next`, `kit.menu_more`): change any of them in the game's
`lang/` files, like `"kit.menu_heading": "Maps"`. A package's `config.menu` changes how it shows:
`{"wide": true}` takes a whole row, `{"count": false}` leaves it out of "3 of 8 done",
`{"mark": "★"}` shows in its circle in place of its number, and `{"review": true}` is all three, for a review
of the lessons before it (below). Then change the page as you like, or
write your own (LIT has its own menu, in its own look).

To use a menu page of your own, add it to the game and name it in `edugame.json`:

```json
"pages": { "menu": { "page": "menu.html", "files": ["js/menu.js"] } }
```

- `page`: the menu page, at the top of the game folder. Like the start page, it loads
  `edugame-config.js` and `edugame.js`.
- `files`: files only the menu uses. They, and the menu page, are never in a zip.

(`offline`, which named the standalone copy before 0.3.12, is still allowed but does nothing: the copy is
always `<game>-standalone-<version>.zip`.)

On every page of the site, `EduGame.site()` says where the others are (it's `null` in a zip):

```js
{
  language: "en", package: "lesson-03",       // this page (package is null on the menu)
  home: "../../en/",                          // this language's menu
  next: "../../en/lesson-04/",                // the next package in this language, or null
  languages: [{code: "fr", name: "Français", url: "../../fr/", packages: 1, separate: false}, ...],
  packages: [{id: "lesson-01", title: "...", description: "...", url: "../../en/lesson-01/",
              config: {lesson: "01"}, done: true}, ...],   // the packages in this language, in order
  links: {release: "https://github.com/owner/game/releases/latest",   // with --repo (game-pages.yml
          code: "https://github.com/owner/game",                      // gives it), else null
          standalone: "my-game-standalone-1.0.0.zip"}                 // the standalone copy
}
```

A language is `separate` when it's in `separate_languages` (it has packages of its own:
[LANGUAGES.md](../LANGUAGES.md)): the starter menu never suggests it for another language's packages,
or the other way round. A package is `done` once its page called `EduGame.complete()` (kept in the site's shared save); ask
for `EduGame.site()` after `EduGame.ready()` to see it.

**"Download {game}"**: put `<section data-eg="get"></section>` in the menu, and the helper fills
it in, in the page's language: where to download the game (the latest release), that the same zip
works in Kolibri, Moodle and other SCORM systems, and RACHEL, the standalone copy, and the game's code.
Its words are `kit.get_*`, which the game's `lang/` files can change (LIT says "Each lesson is its own
zip"). Without a release link (no `--repo`), it's hidden.

The menu page lists `site.packages` and opens one with `EduGame.goTo(p.url)` (or a link). The
results of every package are in `EduGame.ready()`'s `results`, one board each, as the game names
them. The helper also:

- adds a link back to the menu at the start of the header on a package's page. Its word is
  `kit.menu` ("Menu"): a game can say "Lessons" instead in its `lang/` files.
- makes Options' language go to the same package in that language, or to that language's menu
  if the package isn't in it.
- gives each page its own title in the browser's tab: the package's title (or the game's, on the menu).

### Cards, headings, pictures and "Coming soon"

The starter menu lists every package in one card. A game with many can arrange them (Singe Maps' menu has three
cards, its country maps under continent headings with their flags, and each set by its short name):

A package's `config.menu` can name a `group`, any name you like, and each group is a card of its own, titled by
the word `menu.<group>_heading` in `lang/` (`"group": "countries"` is titled by `menu.countries_heading`), in the
order the packages come. `pages.menu.groups` is only needed to change that: the cards' order, another title word, or
`"count": false` for a card without "x of y done". Numbers run on through every card, in the order the menu shows
the packages, unless `pages.menu` has
`"numbers": "card"`: then each card starts at 1, as for units of lessons (FLAME: Rhythm 1 to 8, then The staff 1 to
7). The number keys 1-9 open the package with that number, and 0 the one numbered 10: with `"numbers": "card"`, the
one in the card you're in (the card with the keyboard's focus, or else the one with "Next"), so every unit's first ten
have keys. `"number_keys": false` in `pages.menu` turns them off. A package with its own `mark` (a letter, a symbol)
or a `picture` has no number, so no number key; every other package's mark is its number.

`"mark_keys": true` in `pages.menu` makes a mark of one letter or sign a key too: a package marked "A" opens with A,
in either case, in the card you're in or the whole menu, as for numbers. ★, ✓, `?` and `/` (the list of keys) are
never keys. `edugame check` says when two packages would share a mark's key, or a mark is a digit the number keys
already use. It's off by default: screen readers take single letters for themselves (ACCESSIBILITY.md).

The menu's keys are in the kit's list of keys (⌨, `?` and `/`), only those the menu has.

"Next" is the first package not done after the last one done, in `edugame.json`'s order (or, when there's none
after it, the first one not done). A review can be "Next"; a package with `"count": false`, a `mark` or a `picture`
can't.

```json
"pages": {"menu": {"page": "menu.html", "files": ["menu/*"],
  "groups": [{"id": "physical", "title": "menu.globes"}, {"id": "countries", "count": false}],
  "headings": ["menu.europe", "menu.asia", "menu.africa", "menu.oceania"],
  "soon": [{"title": "menu.soon_oceania", "about": "menu.soon", "group": "countries", "heading": "menu.oceania"}]}}
```

`headings` sets the order of the headings in each card, whatever order the packages come in `edugame.json`; headings
it doesn't list come after, in the order their packages come, and packages with no heading come first in their card.
Without it, keep packages with the same heading together in `edugame.json`.

In each package's `config.menu`:

| | |
|---|---|
| `group` | the card it's in (any name; the first card, "Lessons", without one). Each card has its own "x of y done" unless `"count": false` |
| `heading` | a heading inside the card (a word in `lang/`), in `pages.menu.headings`' order. One alone under its heading takes the whole row |
| `picture` | a file of the package (a flag, an icon) in place of the numbered circle; it has no number. A picture that can't load is left out |
| `name` | its name on the menu (a word in `lang/`), when that's shorter than its title: Kolibri shows "Singe Maps: France", the menu "France" |
| `wide`, `count`, `mark` | as before: the whole row, left out of "x of y done", a symbol in place of the number |
| `review` | a review of the lessons before it (LIT's, FLAME's): the whole row, a ★ (or its own `mark`), and left out of "x of y done". It's "Next" after the lessons before it are done, but a learner who goes on without it
isn't stopped: a review is recommended, not required. A wide package always starts a row of its own, so after an odd number of lessons the space beside the last one stays empty, and every review looks the same |

In each button the text starts at the top, and the circle or picture at its left sits in the middle.

`soon` lists greyed-out lines for what's planned (`title` and `about`: words in `lang/`), after a package
(`"after": "africa"`) or at the end of a card (`"group"`), under a `heading` if you like. They aren't buttons.

### The standalone copy

`<game>-standalone-<version>.zip` is the whole site in one zip, to use without Kolibri or another
learning system (and without the internet): unzip it and open `index.html`. Pages opened from a folder
(`file://`) can't share a save in every browser (Firefox keeps one for each file), so the standalone
copy is one page: `index.html` shows the menu at `#en` and a package at
`#en/lesson-03`, with every package's files in one folder. `edugame bundle` makes it with the
bundles, so `release-bundles: true` attaches it to releases. `site.home`, `site.next` and the
languages' `url`s are then `#` addresses, and `EduGame.goTo()` loads them.

## Counting visits with GoatCounter

[GoatCounter](https://www.goatcounter.com/) counts visits without cookies and without collecting
personal data, so visitors don't need to accept anything. It has a free plan; check its site for
the current terms.

**Counting is only added to the GitHub Pages site.** The zips for Kolibri, Moodle and other
learning systems, RACHEL, Sugarizer and Kiwix never contain it: `edugame build` doesn't know about
it, and a test checks.

### Once, for your GitHub account

1. Sign up at [goatcounter.com](https://www.goatcounter.com/) and choose a **code**, for example
   `togetherings`. Your counts are then at `https://togetherings.goatcounter.com`.
2. That's all the account needs. Every GitHub Pages site of an account has the same address,
   `https://<account>.github.io/`, with each repository in its own folder
   (`/edugame-kit/`, `/lit/`, `/sparkle/` ...). GoatCounter shows each page's path, so **one code
   counts every repository's site**, and you can tell them apart by the first part of the path.
   (A repository with its own domain would need its own GoatCounter site, made from the same login.)

### For each repository

1. Open **Settings > Secrets and variables > Actions**, choose the **Variables** tab, and click
   **New repository variable**.
2. Name: `GOATCOUNTER_CODE`. Value: your code, like `togetherings`. (It isn't a secret: it ends up
   in the page anyway.)
3. Run the workflow again. The front page's footer then says visits are counted.

Personal GitHub accounts have no account-wide variables, so each repository needs its own. (An
organization can set it once, as an organization variable.) Instead of the variable, you can also
write the code into `edugame.json`, which only `edugame pages` reads:

```json
"pages": { "goatcounter": "togetherings" }
```

or pass `--goatcounter togetherings` to `edugame pages`.

### What's counted

- **Page views:** the front page (`/my-game/`) and the game (`/my-game/play/`); on a site with a
  menu, each menu and package page (`/my-game/en/`, `/my-game/en/lesson-03/`), but not the bare
  address, which only goes to a menu.
- **Rounds**, as events: the save helper announces when a round starts and finishes, and the
  site counts `round-started` and `round-finished` under the game's path. Use `--no-events` to
  count page views only.

### Sites not made with the kit

Any GitHub Pages site of the account can be counted with the same code: put this in each page's
`<head>`:

```html
<script data-goatcounter="https://togetherings.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
```

For a site that's also packed into zips for Kolibri or another platform (like the Lessons In
Typing site), add it only in the step that builds the site, never in the zips: those run offline,
and they shouldn't report anything outside the school.
