# Changelog

## 0.6.3

### What games need to do

- Nothing.

### New

- **HTML pages in content folders:** a content folder can hold `.html` files as well as `.json`. The build makes a
  script of each (`page.html.js`), so `EduGame.load("sites/en/index.html")` gives the page's text, even when the
  game is opened straight from its folder. Pages in a language's folder (`sites/fr/...`) stay out of builds
  without that language. Faya Digital Skills uses it for its pretend websites.

### Fixed

- `edugame preview` and the test page's server found no file whose name has accents or spaces (`Forêt.html`):
  they now read the %-encoded names browsers send.

## 0.6.2

### What games need to do

- Nothing. A game with a site menu gets the new settings below by copying the kit's `menu/menu.js` again
  (`edugame menu` adds a menu only where there's none). Singe Maps does, and drops its own changes to it.

### New

- **A package's short name on the menu:** `"menu": {"name": "menu.france"}` (a word in `lang/`) shows "France"
  rather than its title ("Singe Maps: France", which Kolibri shows).
- **The headings' order:** `pages.menu.headings` lists the headings in the order they show in each card
  (`["menu.europe", "menu.asia", ...]`), so packages no longer need to be kept together by heading in
  `edugame.json`. Headings it doesn't list come after; packages with no heading come first.
- **A picture that can't load is left out**, not shown as a broken image.
- Numbers run on in the order the menu shows the packages (card by card); "Next" still follows `edugame.json`.
- `edugame check` says when a menu heading or name isn't a word in the first language, or a package's `heading`,
  `name` or `picture` isn't text.
- **SINGE is now Singe Maps** in About's "More games", in each language's agreed name ("Cartes Singe" in French,
  "Mapas Singe" in Spanish and Portuguese). About shows every game there by its agreed name.

## 0.6.1

### What games need to do

- **Games that check whether a panel is open** should ask `EduGame.panelOpen()` (or `EduGame.panelOpen(e)` for a
  key or click) instead of looking for the kit's elements. LIT and FLAME looked for any `.eg-overlay` or
  `[role=dialog]` on the page; SINGE looks around the event's target for `.eg-overlay`, which works but relies on a
  class name of the kit's.
- Nothing else: with this version LIT's check works again unchanged (below).

### Fixes

- **The list of keys and About leave the page when they close**, as Options always has. They used to stay, hidden,
  so a game that looked for an open panel on the page found one for the rest of the visit: in LIT, after the ⌨
  list or About had been opened once, typing did nothing; in FLAME the computer keyboard stopped playing the piano.

### New

- **`EduGame.panelOpen(e)`**: true while a modal panel shows (Options, the list of keys, About, the save problem, a
  game's `EduGame.dialog`, anything with `aria-modal="true"`), or, given an event, when it came from inside a
  dialog. The kit's own keys (`addKeys`, `arrowNav`) use it too.

## 0.6.0

**Kolibri Games is now Edugame Hub** (github.com/togetherings/edugame-hub, version 0.3.0, game API 3), and the
kit is **Edugame Kit**. Edugame Hub also runs on its own, without Kolibri. The kit follows the hub's new names, with
no fallbacks for the old ones.

### What games need to do

- **Games that check `info.platform`:** the hub's games page is now `"edugame-hub"` (was `"kolibri-games"`). The
  starters' `WHERE` lists in `game.js` use the new name: change yours the same way.
- **Games whose own tests talk to the hub** (like a scoreboard check in a games-page test): the SDK is
  `window.EdugameHub` (was `KolibriGames`), the hub's package is `edugame-hub` (`pip install "edugame-hub @
  git+https://github.com/togetherings/edugame-hub"`, import `edugame_hub`) and its settings are `EDUGAME_HUB_*`.
- Nothing else: zips made with 0.6.0 have an `edugame-hub.json` (was `kolibri-game.json`) for Edugame Hub 0.3 or
  later, and `game.yml`'s `games-page` job installs Edugame Hub.

### Changed

- The helper finds the hub's SDK at `__edugame_hub__/sdk.js` and uses `window.EdugameHub`; its platform is
  `"edugame-hub"`. `Project.hub_manifest` writes `edugame-hub.json` with `requires_platform: ">=0.3"`.
- `edugame games-page-test` plays the game on Edugame Hub's games page (`edugame_hub`, `EDUGAME_HUB_PATH`).
- "Edugame" in all text: Edugame Kit, Edugame Hub, Edugame Template (the JavaScript object is still `EduGame`).

## 0.5.2

### What games need to do

- Nothing, usually. Two fixes found while moving FLAME to 0.5.1, menu settings FLAME needed, and help for keys and
  screen readers. A game whose menu was made by `edugame menu` before 0.5.2 gets the new menu by copying the kit's
  `menu/menu.js` again (`edugame menu` adds a menu only where there's none).
- A browser test that uses `testing.watch` now fails when two rows of `EduGame.addKeys` in use have the same key and
  the kit runs one of them: the warning names the key and the parts. Give one of them another key, or a `when` so
  they're never in use together.

### New

- **Reviews in the menu:** `{"review": true}` in a package's `config.menu` takes the whole row (always starting a
  row of its own), shows a ★ (or its own `mark`), and leaves it out of "x of y done".
- **"Next" follows on from the last package done:** the first one not done after it (or else the first one not done),
  a review too. Before, it was the first one not done, so a skipped lesson stayed "Next" however far a learner went.
- **Numbers per card:** `"numbers": "card"` in `pages.menu` numbers each card from 1, for games whose cards are units
  of lessons, and the number keys 1-9 open the packages in the card you're in (with the keyboard's focus, or else
  the one with "Next"). The default (`"game"`) counts on through every card, as before. `edugame check` allows only
  these two.
- **0 opens the package numbered 10**, in the starter menu and in `EduGame.arrowNav` with `numbers: true`.
- **`"number_keys": false`** in `pages.menu` turns the number keys off. A package's own `mark` already shows in place
  of its number (and it has no number key).
- **`"mark_keys": true`** in `pages.menu`: a mark of one letter or sign is a key too ("A" or "a" opens the package
  marked A). Off by default. `edugame check` says when two packages would share one, or a mark is a number key.
- **The starter menu's keys are in the list of keys** (⌨, `?` and `/`).
- **Warnings for a key in two places at once:** two rows of `EduGame.addKeys` in use (or a row and the kit's `?`
  and `/`) with the same key, where the kit runs one of them, so only the first runs. Rows without `run` on both
  sides are the game's to route (SINGE's arrows), so they aren't warned about. A console warning, which `edugame.testing`'s browser
  tests fail on, `EduGame.keyConflicts()`, and `testing.key_conflicts(where)`; `testing.check_keys_list` checks too.
- **`EduGame.prompt(el, {controls, urgent, text})`** for screen readers: reads a new question out, after a line
  `EduGame.say` is about to read, in one breath ("Right. Find Ghana"); `urgent: true` reads it at once and drops
  polite lines still waiting, for timed games; `controls` makes it the description of the text field or board the
  keys go to, so a screen reader's "where am I" key reads it again. ACCESSIBILITY.md now says how screen readers take
  keys for themselves, and what to do about it (a real text field for typing, `role="application"` where a game
  takes letters).
- A row of `EduGame.addKeys` can have a `label` function giving its text.

### Fixes

- **The About panel is about the whole game:** in a package's zip its title said "About" and the package's title
  ("About Half notes", one of FLAME's lessons). It's the game's title now ("About FLAME").
- **`edugame check` doesn't read other people's code for words:** files in a `vendor/` or `lib/` folder, and `.min.js`
  files, are libraries (FLAME's abcjs has `t("continue")` in it, which looked like a missing word).

## 0.5.1

### What games need to do

- Nothing, unless the game has Portuguese: its `pt` should now be as Portugal and the African countries write it,
  with any Brazilian words in `pt-BR` (SINGE does this). Fixes found while moving LIT, SINGE, and WICK to 0.5.0.

### Fixes

- **`edugame check`'s colour notes** took a dark-theme rule's background for the page's (LIT's
  `:root[data-theme=dark] .side-image { background: #fff }` made the whole dark page white, so most dark notes were
  wrong). Only a rule for the page itself (`body`, `html`, `:root`) sets it now.
- **The Title Case note** allows an agreed name to start a label with a capital ("Îles Britanniques : régions", where
  the name is "îles Britanniques"), as French and Spanish names that start with a small letter do.
- **The Title Case note in a regional file** (`pt-BR`, `en-GB`), which has only the words that differ, counts the
  names its base language uses in sentences too ("Caribe: Pequenas Antilhas").
- **The About panel's list of games** says "Kolibri, Moodle, and RACHEL", with the Oxford comma.

### Portuguese

- **The kit's Portuguese (`pt`) is now as Portugal and the African Lusophone countries write it** (the 1990 spelling
  agreement), addressed as tu like the French: "Transferir {game}", "Escolhe um idioma nas Opções". **`pt-BR`** has
  the words Brazil says differently ("Baixar {game}", "Escolha um idioma em Opções"), and the rest come from `pt`.
  More speakers follow Portugal's spelling across more countries (Angola, Mozambique, Guinea-Bissau, Cabo Verde, São
  Tomé and Príncipe, East Timor), and their devices (`pt-AO`, `pt-MZ` ...) fall back to `pt` on their own.
- Portuguese now has the save problem panel's words too (they were in English).
- The kit's words and agreed names look in the learner's language first, then its base language, then English, so a
  regional set like `pt-BR` only needs what differs.

## 0.5.0

### What games need to do

- **Nothing has to change**, but every game gets the new header (⌨ ⓘ ⚙), the About panel and the text size choice.
  Check them once in each game, in both themes and at the largest text size.
- **Words for About:** add `"about"` (a paragraph, or a list of them) and, if the game uses other people's work,
  `"credits"` (a list) to `lang/`. Without `about`, the panel shows the game's `description`.
- **Text size** scales the page's root font size: sizes in `rem` and `em` grow, sizes in `px` don't. Change a
  game's `font: 18px` to `font: 1.125rem` (the starters did).
- **Contrast:** run `edugame check` and fix what it notes (text 4.5:1, things to press 3:1 against the page), in
  both themes. For green and orange text use `var(--eg-good-text)` and `var(--eg-bad-text)`.
- **"Use it in your school" is now "Download {game}"** (`kit.get_title`). Games that changed the kit's word
  (LIT's "Use LIT in your school") should change theirs. In the dark theme the header's buttons are edged in the
  text's colour, unless the game sets `--eg-accent-dark`.
- **Draft languages** need no mark where learners choose them: take "(draft)" out of `_language.name` and keep
  `"_draft"` in the file (SINGE). SINGE's keyboard key names can come out of `_names`: the kit has them. FLAME's `edugame.json` can
  say MIT to match its LICENSE. WICK can stop excluding `LICENSE` from its zip.
- A game with its own copy of the starter menu (SINGE) can move to the kit's, which now has cards, headings,
  pictures and "Coming soon".

### The header and the About panel

- **The header's buttons are symbols only:** ⌨ (the list of keys), **ⓘ** (About, new) and **⚙** (Options, which
  was the word "Options"). Each has its name in the learner's language for screen readers and as a tooltip.
- **A symbol font in the helper** (`tools/symbol_font.py`): ⓘ ⚙ ⌨ ✓ ✔ ✗ ✘ ★ ☆ arrows ⇄ ⌂ ⏎ ⇧ ⌫, cut from Noto
  fonts (SIL Open Font License, `edugame/runtime/OFL.txt`), 5.5 KB inside `edugame.js`. Old phones without these
  symbols show them, newer ones don't swap in coloured emoji, and they take the text's colour. Games can use it
  with `class="eg-symbol"`.
- **About (ⓘ, or `EduGame.openAbout()`):** the game's `about` words, its `credits`, its version, licence and
  authors (edugame.json), "Made with EduGame Kit", and for togetherings' games (ids starting
  `org.togetherings.`, or `"about": {"more_games": true}`), the other games with a line about each. On the website
  and in the standalone copy they're links; in a zip (Kolibri, Moodle, RACHEL), where the game runs offline and
  can't open links, their addresses are written out.

### Accessibility

- **High contrast by default where it matters:** the kit's panels, the starters, the starter menu and the examples
  reach 4.5:1 for text and 3:1 for the edges of things to press, in both themes. New colours for text:
  `--eg-good-text` and `--eg-bad-text` (darker in light, lighter in dark).
- **`edugame check` notes colours that may be hard to see** in either theme (`edugame/contrast.py`): text under
  4.5:1 against its background or the page's, things to press whose edge and fill are both under 3:1 against the
  page, and the game's `color` as the header's edge and under white text. It reads the CSS only.
- **Text size** in Options: Normal, Larger, Largest (118.75% and 137.5%), kept on the device like the theme
  (`EduGame.textSize()`, the `textsizechange` event). The kit's panels grow with it.
- A game's own styles for `input` no longer reach the radio buttons in the kit's panels.

### Languages

- **Review spreadsheets** (`edugame review`): one CSV per language (File, Key, English, Translation, Suggestion,
  Note for translators) for a language expert to open in any spreadsheet program, covering the game's words, its
  content's translations and, where the kit lacks the language, the kit's own words. `--check` for the Build
  workflow, `--drafts` for drafts only.
- **Putting a review back:** `edugame review my-game --apply es.csv` writes each Suggestion (or a changed
  Translation) into its file, after checking it keeps every `{name}` and its `**` pairs, and lists the rows it
  left. Running it twice with the same spreadsheet changes nothing.
- **Drafts:** `"_draft"` in a language file marks a draft for the people working on the game: `edugame check`
  lists drafts, and learners see nothing.
- **Agreed names:** one list of words with one name in each language, which keep their capitals: the kit's keys,
  languages, keyboards, and games and apps, and a game's own in `_names`, in groups in the default language
  (`{"Places": ["Sierra Leone"]}`) and as each language's name in the others (`{"Ivory Coast": "Côte d'Ivoire"}`).
  `EduGame.name("English")` is anglais in French; `EduGame.keyName("Enter")` is Entrée in French ... (a row of the
  list of keys with no `label` is named from its keys). The review spreadsheet has a row for each name, and
  `edugame check` notes a translation that words an agreed name its own way (short words in square
  brackets, like LIT's `[Backspace]`, are left alone). A key's name is what's printed on it when it has words, or
  else the name manuals use (Retour arrière for ←); a game can change any of them in its `_names`. A plain `_names` list still works.
- **The Title Case note knows French, Spanish and Portuguese** too, and leaves each language's agreed names alone.
- **Fonts for other scripts** (`edugame fonts`): cuts a font (Noto Sans JP, Arabic ...) to the characters the
  game's text uses and writes `fonts/<name>.woff2` with `fonts/fonts.css`; `--check` notices new characters.
  From SINGE's `tools/cjk_fonts.py`. Needs `fonttools`.

### Menu

- **Cards, headings, pictures and "Coming soon"** in the starter menu (`edugame menu`), from SINGE's: packages can
  have a `group` (any name: a card of its own titled by the word `menu.<group>_heading`, with its own "x of y done";
  `pages.menu.groups` can change the cards' order, title word and count), a `heading` inside it
  (one package alone under a heading takes the whole row), and a `picture` (a flag) in place of the number;
  `pages.menu.soon` lists greyed-out "Coming soon" lines. `edugame check` checks each card has its title word and that the packages
  named are there. In each button the text starts at the top and the circle or picture sits in the middle.

### Wording

- "Use it in your school" is now **"Download {game}"** (the site's section, the starter README, the front page),
  and the save problem panel no longer says "ask your teacher": anyone can use these games, at school or not.

### Also

- `edugame check`'s Title Case note leaves keyboard keys alone ("Tab or Arrows", "Page Up"), found on SINGE's list
  of keys (they're the agreed names' Keys group).
- **The starters' licence is MIT** (it was CC BY 4.0, picked without a reason when the kit began), like every
  togetherings game and the kit's examples. `edugame new` writes the matching MIT `LICENSE` file (with the year and
  the authors), and it goes in the zips: MIT asks for the notice to go with every copy. MAKING_GAMES.md has a
  section on licences, including Kolibri Studio's nearest choice to MIT, CC BY.

## 0.4.0

### What games need to do

- **Copy three things from the starter's `build.yml`** (Dependabot only moves the `@v...`; see "Moving to 0.4.0" in
  docs/UPDATING.md): `push:` only for `main`, so pull requests no longer run every check twice; the
  `concurrency:` section, so a newer push stops the older run; and `games-page: true`, to play the game on the
  Kolibri Games games page too.
- A game with many packages can add `kolibri-jobs: N` to play them in N jobs at once.
- A game with its own browser job (Sparkle, Bobo na Mi) can move it to the `browser-tests:` input, and its test
  to `edugame.testing` (`open_game`, `watch`, `saved`, `fits`, `play_steps`).
- Nothing else: a pull request that changes only documents now skips the slow checks by itself, and pull requests
  that change only some packages play only those.

### Checks (game.yml and the kit's own)

- **What changed:** a first job looks at a pull request's files. When they're all documents (`*.md`, `docs/`,
  `LICENSE`, `NOTICE`, `.github/dependabot.yml`: the `skip-for` input; `""` never skips), the Browser, Real Kolibri
  and Games page jobs are skipped; Build still runs, and **Checks passed** passes, so the ruleset doesn't change.
  `edugame changes --files changed.txt` does the deciding (it prints `game=true` or `game=false`).
- **Only the packages a pull request changes** are played in Kolibri (`kolibri-changed-only`, on by default): a
  change to a map or a lesson plays that package; a change shared by every package (the game's code, words,
  `edugame.json`, the play steps, the workflows) plays them as `kolibri-packages` says, as do changes to `main`
  and releases. `edugame kolibri-test --only-changed changed.txt`.
- **Several Kolibri jobs at once:** `kolibri-jobs: 3` splits the packages into three parts
  (`edugame kolibri-test --part 2/3`), shown as "Real Kolibri (2 of 3)".
- **Games page:** `games-page: true` plays the game's `tests/kolibri_play.py` on the Kolibri Games games page
  (`edugame games-page-test`): the save helper must use the plugin, the save must come back, and after a finished
  round of a Scored Game the learner must be on a scoreboard. Play steps get `game.where` ("kolibri",
  "games-page" or "test-page"). Number Hunt's play steps check its "already played" message there.
- Every job has a time limit (`timeout-minutes`), and pip's and Playwright's downloads are cached.
- The kit's own Tests workflow: the same "What changed" job (the unit tests always run), a newer push to a pull
  request stops the older run, and its Game workflow job plays Number Hunt on the games page.

### Browser tests

- **The test page says when the game is ready:** `<body data-game="open">` once the game it opened last has
  loaded ("opening", "closing" before). Each control reopens the game, and "Delete the save" only after the game
  has closed, so a test that clicked straight after changing them could click in a page on its way out (WICK's
  test failed now and then this way).
- **`edugame.testing`** has the parts of a browser test: `serve(folder)`, `watch(page_or_context)` (errors, and
  warnings but the test page's sandbox one), `open_game(page, base, mode, lang, kolibri, fresh)` (waits for the
  game), `saved(page, id)`, `fits(frame)` and `play_steps(page, base, folder)` (the Kolibri play steps on the test
  page first).
- **The starters have `tests/e2e_browser.py`:** every language opens and fits a phone, the play steps work, and
  the browser shows no errors. The starter's `build.yml` runs it (`browser-tests:`).

### Starters (`edugame new`)

- **Repository files:** `README.md` (starting with **Play it**, the game's web page, and **Download it for your
  school**, its latest release; `--repo owner/name` fills them in), `CHANGELOG.md` (from `## 0.1.0`), `CLAUDE.md`
  (the rules a game runs under), and `.gitignore`. `edugame.json`'s `exclude` keeps them, the tests and
  screenshots out of the zips. `edugame new --github` lists the repository's settings to make once (Pages,
  automatically delete head branches, the `protect-main.json` ruleset); so does the README.
- **The Scored Game starter has levels:** sums to 10, 20 and 100, each its own scoreboard, with a total board.
  The three screens most Scored Games need: the levels (best result, ✓ once passed, **Next** on the first not
  passed), a round, and the result (**Next level** only after a pass, **Play again**, **Levels**; "That's your
  best yet!" only when an earlier result was beaten). A round below the pass mark (8 of 10) isn't kept.
- **Help that steps back:** `EduGame.addHelpOption()` adds **Help: Until I know it / Always / Never** to Options
  (kept with the learner; words in English, French, Spanish and Portuguese), and `EduGame.helpOn(known)` says
  whether to show it. The Scored Game starter shows a hint until a level's best has 9 right.
- **Style:** the starters' `style.css` lists the kit's colour-blind-safe colours (Okabe-Ito: `--eg-good`,
  `--eg-bad` ...) with a dark theme; their `lang/en.json` has the writing style (`_style`): sentence case for
  everything players see, plain words, active voice, and the Oxford comma. `edugame check` notes English words
  in Title Case ("Play Again"); names keep their capitals (`_names` in the lang file, language names, and
  words the file capitalises in its sentences).

### Docs

- MAKING_GAMES.md: the starters, the words players see, browser tests, and "0 is a value" (WICK's 12 o'clock
  button did nothing because 12 o'clock was time 0).
- platforms/KOLIBRI.md: testing on the games page, many packages, documents-only pull requests, and Kolibri's
  "Resource completed" window, which covers the game after a round that completes it (play steps must stop
  there).
- HELPER.md: help that steps back. UPDATING.md: moving to 0.4.0. GITHUB_PAGES.md: the README's link and the
  repository's settings.

## 0.3.12

### What games need to do

- **The offline copy is now the standalone copy**: `<game>-standalone-<version>.zip`, whatever `pages.menu.offline`
  says. That setting does nothing now, so you can remove it from `edugame.json` (it's still allowed). If a page of
  your own reads `EduGame.site().links.offline`, it still works; `links.standalone` is the new name.
- If your `lang/` files change the word `kit.get_offline`, rename it `kit.get_standalone`.
- If a game has a language with packages of its own, list it in `separate_languages` (below).

### Changes

- **The standalone copy** (was "the offline copy"): the site in one zip, to use without Kolibri or another learning
  system, is always named `<game>-standalone-<version>.zip`, so every game's release reads the same way:
  `<game>-all-languages-...`, `<game>-<language>-...` and `<game>-standalone-...`. "Use it in your school" says
  "To use it without Kolibri or the internet, download ..." (the word `kit.get_standalone`), and now always
  names the file when the game has a menu, since `edugame bundle` always makes it.
- **Separate languages**: `"separate_languages": ["en-gallium"]` in `edugame.json` is for a language that has packages
  of its own, never offered for the others (LIT's Gallium keyboard). A package without `languages` is in every
  language but those; the all-languages bundle leaves them out, so they have only their own bundle; and on the site
  `EduGame.site().languages` marks them `separate`, so the starter menu never suggests one for another language's
  packages, or the other way round. `edugame check` makes sure each is one of the game's languages, not the
  default, and listed by some package.

## 0.3.11

### What games need to do

- Nothing.

### Changes

- **Fixed: `edugame kolibri-test` broke its own Kolibri when it played four or more packages.** It read and damaged
  the learner's record by starting a second Kolibri (`kolibri manage shell`) while the first was running; each one
  culls the process cache they share as it starts, and after a dozen of those the running Kolibri found its cache
  "malformed" and answered Learn with errors (500), so the fourth package's "no errors on the page" check failed,
  whatever the package (SINGE, with Asia as its fourth). The record is now read and damaged straight in Kolibri's
  database (`read_record` and `damage_record` in `kolibri_test.py`, with sqlite3), so no second Kolibri runs while it
  plays. `edugame/kolibri/read_record.py` and `damage_record.py` are gone; `setup_channel.py` still runs inside
  Kolibri, before it starts.

## 0.3.10

### What games need to do

- Nothing. The header's Options button is now inside `<div class="eg-buttons">`: a game whose own CSS styles
  `.eg-header > button` should style `.eg-header .eg-options-button` instead.

### Changes

- **`EduGame.addKeys`: a game's list of keys.** A game describes its keys in parts; the kit puts a ⌨ button
  beside Options, opens the list of keys with it and with `?` and `/` (lined up, a heading per part when more than
  one is in use, a row only where it applies), runs the keys given a `run`, matches digits by their place on the
  keyboard (for French keyboards), and shows a line of help the first time a key is pressed. Also
  `EduGame.openKeys()`, `closeKeys()`, `keysOpen()` and `showKeyHint(word)`. New kit words: `kit.keys_button`,
  `kit.keys_title`, `kit.keys_help`, `kit.keys_help_does`, `kit.keys_close` (in English, French, Spanish and
  Portuguese).
- **Colour starting points** in the kit's styles: `--eg-good`, `--eg-retry`, `--eg-bad` (Okabe-Ito), the pointing
  outline (`--eg-point`, `--eg-point-edge`, `.eg-point`, `.eg-point-edge`, `.eg-point-band`), `.eg-flash` (stops
  under "reduce motion") and `.eg-sr-only`.
- **Hover on the kit's buttons**: Options, the link to the menu and the Options panel's buttons fill with the accent
  colour on hover and with the keyboard alike, and a choice in the panel is shaded on hover.
- **`edugame.testing`**: checks for a game's browser test: the list of keys (`check_keys_list`) and any panel
  (`check_panel`: it has the keyboard, keeps it, closes with Escape and gives it back).
- docs/ACCESSIBILITY.md covers all of these.

## 0.3.9

### What games need to do

- Nothing. A game that made its menu with `edugame menu` before this release can add its keys with one line in
  its `menu/menu.js`: `EduGame.arrowNav(el("egMenuList"), ".eg-menu-item", { numbers: true, start: ".next" });`
  (and give each package button its `data-number`, as `edugame/templates/menu/menu/menu.js` does).

### Changes

- **docs/ACCESSIBILITY.md**: what the kit does and what a game must do for keyboard play, screen readers, colour
  blindness, motion and touch, with colour-blind-friendly palettes (Okabe-Ito, and Paul Tol's bright, vibrant,
  muted, light and high contrast, with every colour) and SINGE's colours as an example.
- **`EduGame.say(text)`**: screen readers read the text out (a hidden live region).
- **`EduGame.dialog(el, {close, focus})`**: a panel that holds the keyboard while it's open (Tab stays inside,
  Escape and its backdrop close it) and gives it back to whatever had it.
- **`EduGame.arrowNav(container, selector, {numbers, start})`**: the arrow keys move between buttons in a grid
  (to the nearest one that way), Home and End to the first and last, and 1-9 press numbered buttons.
- **Options: Enter on a choice applies**, as in most dialogs. Before, Enter did nothing until Apply had the keyboard.
- **The starter menu's keys**: the arrow keys go to the nearest package in that direction (from nowhere, to "Next"),
  Home and End to the first and last, and 1-9 open the package with that number. Tab and Enter work as before.

## 0.3.8

### What games need to do

- Nothing. Games used in learning systems should take this release.

### Changes

- **Fixed: a learner could get another learner's progress on a shared computer.** When a learning system's SCORM
  connection turned up late (more than 1.5 seconds after the game opened), the helper had started saving in the
  browser, and then copied everything the browser had kept into a learner with nothing saved yet, including what a
  previous learner left there. Now only what changed since the page opened goes across: the learner's own play
  while the connection was late. Found by a review of SINGE.

## 0.3.7

### What games need to do

- Nothing. A game with packages can add a menu with `edugame menu`, and a menu page can show "Use it in your
  school" with `<section data-eg="get"></section>`.

### Changes

- **`edugame menu`**: adds a starter menu (`menu.html` and `menu/`) to a game with packages and names it in
  `edugame.json`'s `pages.menu`. It lists the packages as buttons (a tick once done, the next one highlighted),
  "3 of 8 done", and "Use it in your school". A package's `config.menu` can make it take a whole row (`wide`), leave it
  out of the count (`count: false`) or show a mark in place of its number (`mark`).
- **"Use it in your school" from the helper**: an element with `data-eg="get"` on a site's page gets the download
  links, what the zips work in, the offline copy and the game's code, in the page's language (`kit.get_*` words in
  English, French, Spanish and Portuguese; games can change them).
- **`EduGame.site().links`**: the latest release and the code on GitHub (with `--repo`: `game-pages.yml` already gives
  it, and `game.yml` now gives it to `edugame bundle` for the offline copy), and the offline copy's file name.
- **`EduGame.site().packages[].done`**: a package is done once its page called `EduGame.complete()` (kept in the
  site's shared save).
- New kit words: `kit.menu_heading`, `kit.menu_done`, `kit.menu_next`, `kit.menu_more` and `kit.get_*`.

## 0.3.6

### What games need to do

- Nothing. Games with a menu page (`pages.menu`) should take this release: with 0.3.5 their GitHub Pages
  workflow never finished.

### Changes

- **Fixed: a site with a menu copied itself into itself.** `game-pages.yml` runs `edugame pages . -o _site`,
  so for a game at the repository's top the site was written inside the game's folder, and each page built
  after the first took the pages already written as game files (LIT's site reached gigabytes until the runner
  stopped). `edugame pages` now builds in a folder of its own and moves the site into place, and a `_site`
  folder is never part of a game (like `dist` and `bundles`).

## 0.3.5

### What games need to do

- Nothing. A game with packages can now have a site with its own menu page, and each package in
  each language at its own address (docs/platforms/GITHUB_PAGES.md, "A site with a menu").

### Changes

- **A site with a menu, for games with packages.** With `"pages": {"menu": {"page": "menu.html"}}`
  in `edugame.json`, `edugame pages` makes the menu in each language (`/en/`), each package in each
  language (`/en/lesson-03/`, `/en-gb/lesson-03/`), a bare address that goes to the menu in the
  visitor's language, and redirects from the old `play/<package>/` addresses. The menu page and the
  files it alone uses (`files`) are never in a zip.
- **The offline copy of the site**: `edugame bundle` also makes `<game>-<offline>-<version>.zip`
  (`"offline": "all-lessons"`), one page that shows every package at `#en/lesson-03`, since pages
  opened from a folder can't share a save in every browser. `release-bundles` attaches it.
- **The helper on a site's pages**: `EduGame.site()` (where the other pages are; `null` in a zip)
  and `EduGame.goTo(url)`. The header gets a link back to the menu (the word `kit.menu`), Options'
  language goes to the same package (or the menu) in that language, and each page has its own title.
- **Tests**: `tests/test_site.py`, and the browser test plays a site and its offline copy.
- **Docs:** docs/LANGUAGES.md gives `es-la` as the example code for Latin American Spanish (LIT's
  code), not `es-419`.

## 0.3.4

### What games need to do

- Nothing. Games with `release-bundles: true` should take this release before their next release.

### Changes

- **Fixed: bundles made inside the game's folder ended up inside each other.** The Build workflow
  runs `edugame bundle . -o bundles`, and each package zip made after the first bundle took the
  bundles already written as game files (LIT's Spanish bundle came to 16 MB, not 130 KB). A
  `bundles` folder is now never part of a game (like `dist`), and every package's zip is made
  before any bundle is written.

## 0.3.3

### What games need to do

- Nothing. A game with packages can attach a few bundles to its releases instead of every
  package's zip: `with: release-bundles: true` in `.github/workflows/build.yml`.

### Changes

- **`edugame bundle`**: for a game with packages, zips of zips for releases: one with every
  package's zip in every language (`<game>-all-languages-<version>.zip`), and one for each language
  with the packages that have it (`<game>-<language>-<version>.zip`), each with a README.txt
  listing its zips. (LIT will have 15 lessons or more in several languages: 75 files a release.)
- **`game.yml`**: a `release-bundles` input. The Build job also makes the bundles (in the run's
  Artifacts, release-bundles) and attaches them to a release instead of the separate zips.
- **Docs:** Chromium warns about the test page's sandboxed frame on every page; browser tests that
  fail on console warnings should skip that one (docs/HELPER.md). (Found running LIT's browser test
  through `browser-tests`.)

## 0.3.2

### What games need to do

- **Games with packages** (one zip per lesson, map or level pack): nothing, but the Real Kolibri
  job now plays every package's zip, which takes a few minutes each. To play fewer, add
  `kolibri-packages: 1` (or another number) to `with:` in `.github/workflows/build.yml`. Play steps
  (`tests/kolibri_play.py`) can see which package is playing in `game.package`.
- A game that builds one zip per language on its releases can now say so to `game.yml`:
  `with: each-language: true`. A game with its own browser tests (Playwright) can run them with
  the same kit release: `browser-tests: python -m tests.e2e_browser`, instead of a job of its own.
- A game that shows a scoreboard with `EduGame.scoreboard({board})` should check the answer's
  `board` (below).

### Changes

- **`edugame kolibri-test` plays a game with packages as its packages.** It used to build the game
  without a package, so the zip it played left out every package's own files: for LIT, a lesson
  with no lesson in it; for SINGE, a map game with no maps. It still "passed" without play steps.
  Now each package's zip gets a channel of its own in the same throwaway Kolibri, and each is
  played in turn: `--packages all` (the default), `--packages N` for the first N, or `--package ID`.
  (Found moving LIT to the kit's workflows.)
- **`game.yml`**: a `kolibri-packages` input (`"all"` by default, or a number); an
  `each-language` input: the Build job also makes one zip per language, and attaches them to a
  release with the others; and a `browser-tests` input: a **Browser** job runs the game's own
  browser tests with this kit release, Playwright and Chromium (screenshots/ in its Artifacts).
- **Docs:** a scoreboard for each language, with `scoring.boards` (docs/SCORING.md), and
  `EduGame.scoreboard({board})` answering with another board's scoreboard when the one asked for is
  empty on the Kolibri Games games page (docs/HELPER.md). Sparkle's scoring in the tests' `EXISTING` and
  in SCORING.md is now Sparkle 0.2.0's: a board for each language. (Found while moving Sparkle to the
  kit and adding French.)

## 0.3.1

### What games need to do

- Nothing.

### Changes

- **Test page:** **Delete the save** and **Damage the save** close the game first. A game that saves as it
  closes (on `leave`) used to write its save back straight after, so the save wasn't deleted or damaged.
  (Found while trying Plenty Heaps' message for a damaged save.)

## 0.3.0

### What games need to do

- **Once, to get kit updates as pull requests:** replace `.github/workflows/build.yml` and `pages.yml`
  with the starter's, which call the kit's workflows at this release, and add `.github/dependabot.yml`.
  See docs/UPDATING.md. From then on, Dependabot opens a pull request in the game for each kit release.
- **Save as the learner plays**, not only when the page closes: in Kolibri Learn a save made as the page
  closes is lost (below). Games that save after every step need nothing.
- Add `tests/kolibri_play.py` so the real-Kolibri test checks the game's saving (docs/platforms/KOLIBRI.md).
- **A game with its own save format** should check it when it loads, and never save over one it couldn't read
  without asking the learner (docs/HELPER.md, "When a save can't be read"). The kit now does this for its record.

### Changes

- **A save that can't be read is never written over.** When what the platform kept is damaged (not
  JSON) or from a newer version of the game, the helper used to treat it as no save, and the game's
  first save replaced it. Now `ready()` says `saveProblem` ("unreadable" or "newer"), nothing is saved
  over it, and the helper asks the learner (Play without saving, or Start over), unless the game shows
  its own message with `EduGame.on("saveproblem")` and `EduGame.startOver()`. The test page has a
  **Damage the save** button, and `edugame kolibri-test` checks a damaged save survives in a real
  Kolibri. (Found while looking at saving in Plenty Heaps.)
- **Kit updates reach games as pull requests.** Games' workflows now call the kit's own
  `.github/workflows/game.yml` (check, build, real Kolibri) and `game-pages.yml` (GitHub Pages) at a kit
  release (`@v0.3.0`), and the starter has a `.github/dependabot.yml`, so Dependabot opens a pull request
  in each game when the kit has a new release, with the game's checks run on it. docs/UPDATING.md says
  how, and how to move a game made earlier. `tools/bump_version.py` changes the version everywhere it's
  named. The template repository is now updated when a kit release is published, not on every change
  to main.
- **Languages:** the kit's own words (the Options panel) are no longer in Kiswahili; they're in English,
  French, Spanish and Portuguese.
- **GitHub actions on Node.js 24:** actions/checkout v7, setup-python v7, upload-artifact v7,
  upload-pages-artifact v5 and deploy-pages v5, in the kit's workflows and the starter's (GitHub stops
  running actions on Node.js 20). Dependabot keeps them up to date in the kit too.
- **Kolibri:** a game that isn't finished on the learner's first visit now shows as started. The
  helper sets `incomplete` when the game opens, but only if the status read "not attempted"; Kolibri
  answers "" for a status not set yet, so nothing was set. The test page's Kolibri box now answers
  like Kolibri. (Found by the real-Kolibri test in Bobo na Mi, the first game that isn't finished on
  its first visit.)
- **GitHub Pages:** the front page's "Play in" links name each language in itself ("English ·
  Français"), not by the game's title in that language, which many games keep the same in every
  language (they all read "Bobo na Mi"). (Found while putting Bobo na Mi on GitHub Pages.)
- **Docs:** in Kolibri Learn, a save made as the page closes (`pagehide`, `EduGame.on("leave")`) never
  arrives: Kolibri stops listening before it closes the game's page. HELPER.md and KOLIBRI.md now say
  to save as the learner plays. (Found by the real-Kolibri test in Plenty Heaps.)
- **SCORM:** the helper sets `cmi.core.exit` to `suspend`, so learning systems keep the save for next
  time (Moodle and others may start a fresh attempt without it).
- **Saving as the page closes:** a new event, `EduGame.on("leave", fn)`, runs when the page closes,
  before the helper ends the SCORM session, so the game's last save arrives. Once the helper is ready,
  `EduGame.save()` writes at once instead of after a Promise step. Saves after the session has ended
  are refused with a clear message. The test page now refuses saves after `LMSFinish`, like learning
  systems do.
- **`edugame kolibri-test`** plays a game in a real Kolibri: it adds the zip to a channel in a
  throwaway Kolibri, opens it in Learn as a learner, and checks the save reaches Kolibri, fits
  SCORM 1.2, comes back on the next visit, and that the resource counts as done when it should.
  The game's play steps go in `tests/kolibri_play.py` (never put in the zip). See
  docs/platforms/KOLIBRI.md.
- The starters come with play steps, and the starter's Build workflow has a **Real Kolibri** job
  (so the jobs are now **Build**, **Real Kolibri** and **Checks passed**). The kit's own tests play
  both starters and Number Hunt in a real Kolibri.
- **Forms work in Kolibri.** Kolibri's sandboxed frame never submits forms, so in Learn the
  Scored starter and Number Hunt couldn't take an answer (found by the new test). The helper now
  sends forms' `submit` events itself, on every platform. The test page's frame is sandboxed as
  Kolibri's is, so `edugame preview` shows problems like this.

## 0.2.0

- **Rulesets** for game repositories in `docs/rulesets/`: one for repositories with code (pull requests only, and
  the check **Checks passed** must pass), one for repositories a workflow writes to. The kit's tests and the
  starter's Build workflow have a **Checks passed** job, so new games fit the ruleset from the start.

- **Options:** the helper adds a header with the game's title and an Options button (only the
  button on the Kolibri Games games page). The panel lays over the game: Appearance (light, dark or
  auto, as `data-theme` on the page), Language (each in its own name), and options of the game's
  own (`EduGame.addOption`). Appearance and options show at once; the language changes on Apply;
  Back puts things back.
- **Languages:** the learner's choice is kept in their save, and comes before `?lang=`, the
  platform's language (Kolibri's, from the Kolibri Games plugin), the browser's and the default.
  Lang files take lists of paragraphs, plural sets, `_language` (the language's own name and
  direction) and `_notes` for translators. A regional file (`en-GB`) only needs the words that
  differ. New calls: `lines`, `number`, `language`, `languages`, `setLanguage`, `on("languagechange")`.
- **Content:** folders listed under `content` are built into small scripts the game loads when it
  needs them (`EduGame.load`, `EduGame.loadLanguage`), as translations or as editions. The build
  lists the files it put in, so the helper never asks for one that isn't there.
- **Packages:** several zips from one folder (`packages`, `package_files`), with `edugame build
  --package`, `--lang` and `--each-language`. The GitHub Pages site lists every package.
- `exclude` in `edugame.json` leaves files out of the game (tools, notes).
- `edugame check` lists words the code uses that the lang files don't have.
- The templates and examples use the header, the theme and translated words throughout. Memory
  Match has an option of its own.
- Guide: docs/LANGUAGES.md (it replaces TRANSLATING.md).
- **Template repository:** github.com/togetherings/edugame-template, made from the saved starter and kept up to
  date by a workflow, for making a game without installing anything.
- `edugame new --github` also adds a Build workflow: it checks the game, keeps the zips from each push, and attaches
  them to each release.

## 0.1.0

First version.

- **Saved Games and Scored Games**, made from a folder with `edugame.json`, `lang/` and web files.
- **The save helper** (`edugame.js`): saves progress and scores on the Kolibri Games games page
  (through its SDK), in SCORM 1.2 learning systems (Kolibri channels, Moodle and others), in
  Sugarizer's Journal (with sugar-web) or in the browser. Inside a frame it waits for a late SCORM
  connection, as Kolibri's can be.
- **Scores of every kind** (docs/SCORING.md): one score, or several `fields` each ranked its own
  way (`rank_by`: the first ranks, the next ones break ties), with or without a time; the first,
  best or latest round, or every round added up (`counts`); rounds that aren't passed; and levels,
  each with its own result and Kolibri Games scoreboard, plus a total scoreboard. The kit can
  describe the scoring of Lessons In Typing, Studies In Geography and Sparkle.
- **Kolibri gets no score** (it would read one as how much is done): only the status, `incomplete`
  then `passed`. Other learning systems get a 0-100 grade when `scoring.grade` says how.
- **The build tool** (`edugame`): `new`, `check`, `preview`, `build` and `translate`. `build`
  makes the universal zip (Kolibri, Kolibri Games, SCORM 1.2, RACHEL), and with `--sugarizer` and
  `--zim` a Sugarizer activity and a ZIM file for Kiwix.
- **Translations:** every game lists its languages; the helper picks the learner's language and
  fills in `data-t` text, and sets right-to-left for Arabic, Persian, Hebrew and Urdu.
- **The test page:** plays a game as a learning system or a website and shows what it saves.
- Templates for both kinds, and two examples moved from Kolibri Games: Number Hunt and Memory
  Match, now in English and French.
- **GitHub Pages:** `edugame pages` makes a site with a front page and the game, and
  `edugame new --github` adds a workflow that publishes it. Visits and rounds can be counted with
  GoatCounter (no cookies), only on the site, never in the zips. The kit publishes Number Hunt.
- Guides for Kolibri, Moodle, RACHEL, Sugarizer, Kiwix, GitHub Pages and other learning systems,
  and the plan for LTI 1.3.
