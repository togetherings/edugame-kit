# Languages, options and content

A game has three kinds of material, and each lives in its own place:

| Kind | Where | What it is |
|---|---|---|
| **Words** | `lang/<code>.json`, one file per language | every word the game shows: buttons, messages, help, the title, the names of levels |
| **Content** | folders listed under `content` in `edugame.json` | the big things the game plays with: maps, lessons, word lists, keyboards. Each folder keeps its data and its languages side by side |
| **Settings** | `edugame.json` (and any `config.js` of the game's own) | what the game is and how it scores. No words |

## Words: `lang/<code>.json`

```json
{
  "_language": { "name": "Français", "dir": "ltr" },
  "_notes": { "menu.goal": "On a mode button, under its name. Keep it short." },
  "title": "Chasse au nombre",
  "description": "Trouve le nombre secret en le moins de coups possible.",
  "too_low": "{n} est trop petit. Mon nombre est plus grand.",
  "guesses": { "one": "{n} coup", "other": "{n} coups" },
  "help.intro": ["Je pense à un nombre.", "À chaque essai, je te dis s'il est plus grand ou plus petit."]
}
```

- **A value** is text, a list of paragraphs, or a plural set. Plural sets use the forms of the
  [Unicode plural rules](https://www.unicode.org/cldr/charts/latest/supplemental/language_plural_rules.html)
  (`zero`, `one`, `two`, `few`, `many`, `other`); `other` is always needed. The helper picks the
  form for `{n}` (or `{count}`).
- **`_language`** names the language in itself (`Français`, `Español`, `العربية`), for the
  language list in Options, and says which way it's written (`ltr` or `rtl`).
- **`_notes`** helps translators: where a word is shown, how long it can be. Put it in the default
  language's file. JSON has no comments, so notes go here.
- **`_names`** lists the game's agreed names: see [Names](#names) below.
- Other keys starting with `_` are the game's own and are never shown.
- **Keys with a set meaning:** `title` and `description` name the game on every platform;
  `score_label`, `score_unit` and the other scoring labels name scores on scoreboards
  ([SCORING.md](SCORING.md)). Words starting with `kit.` are the kit's own (the Options panel): the
  helper has them in English, French, Spanish and Portuguese, and a game's file can
  change them or add another language's. Spanish is Latin American. Portuguese (`pt`) is written as in Portugal and
  the African countries (the 1990 spelling agreement), with `pt-BR` for the words Brazil says differently.
- Group keys with dots, like `menu.goal` and `help.intro`.
- Keep whole sentences in one value, with `{names}` for values, so translators can change the word
  order.

### Names

Some words have one agreed name in each language, which a translator shouldn't word their own way: keyboard keys
(Enter is Entrée in French; a key that shows only a symbol, like Backspace's ←, has the name manuals use, Retour
arrière), languages (English is anglais), places (Ivory Coast is Côte d'Ivoire), and the names of
games and apps. They also keep their capitals, so `edugame check`'s Title Case note leaves them alone.

The kit has its own: **Keys**, **Languages**, **Keyboards** (Gallium) and **Games and apps** (Kolibri, LIT, Singe Maps
...), with their names in French, Spanish and Portuguese (`KIT_NAMES` in `edugame.js`). A game adds its own in
`_names`. In the default language, `_names` lists the English names in groups (the group is only for the people
working on the game: the review spreadsheet tells translators which kind of name each is):

```json
"_names": {
  "Places": ["Sierra Leone", "Ivory Coast"],
  "In the game": ["Journal"]
}
```

In each other language, `_names` gives that language's name for each English one, and leaves out the ones that are
the same (`"Sierra Leone"` in French). It can also change one of the kit's:

```json
"_names": { "Ivory Coast": "Côte d'Ivoire", "Page Up": "Pg préc." }
```

- **In code:** `EduGame.name("Ivory Coast")` is the name in the learner's language, and `EduGame.keyName("PageUp")`
  a key's (the Keys group). A name with nothing given for a language is its English name.
- **`edugame check`** notes words that look like Title Case in English, French, Spanish and Portuguese, leaving
  agreed names alone, and words whose English uses an agreed name that the translation doesn't ("English" in a
  sentence whose French has no "anglais"). It's a note: rewording around a name is sometimes right. Short words in
square brackets, like LIT's `[Backspace]` (which LIT draws as the key itself), aren't read as words.
- **The review spreadsheet** has a row for each of the game's names, `_names [Ivory Coast]`, and the kit's keys and
  languages when the kit doesn't have that language. `--apply` puts them back in `_names`.
- An older plain list, `"_names": ["Sierra Leone"]`, still works: it's one group.

### Language codes

Use codes like `en`, `fr`, `pt-BR`, `es-la` (Latin American Spanish) or `zh-Hans`, in file
names and in `languages` in `edugame.json`. The first language in `languages` is the default.
(`es-la` isn't a standard code, but many programs use it and people recognise it. A learner whose
browser or Kolibri asks for another Spanish, like `es-419` or `es-MX`, still gets it: the helper
falls back to the same base language.)

A **regional language** only needs the words that differ. With `"languages": ["en", "en-GB"]`,
`lang/en-GB.json` might hold just `{"_language": {"name": "English (UK)"}, "color": "colour"}`; the
rest comes from `lang/en.json`. A word missing in any language comes from the default language.

**Portuguese** works this way too: `pt` for Portugal and the African countries, which follow its spelling, and
`pt-BR` with only the words Brazil writes differently (place names like Quênia for Quénia, tela for ecrã, você for
tu). Devices set to Angolan or Mozambican Portuguese (`pt-AO`, `pt-MZ`) get `pt` on their own; Brazilian devices get
`pt-BR`. The kit's own words follow the same split.

### Adding a language

```bash
edugame translate my-game es
```

This adds `es` to `languages` and makes `lang/es.json` with the default language's words to
translate. Write the language's own name in `_language`. Run it again later to add words the
language is missing. `edugame check` lists missing words, and also words the game's code or pages
use (`EduGame.t("key")`, `data-t="key"`) that the default language doesn't have.

### In HTML and code

```html
<button data-t="start">Start</button>
<ol data-t-attr="aria-label:your_guesses"></ol>
```

```js
el.textContent = EduGame.t("summary", { guesses: 7, time: "0:41" });
EduGame.t("guesses", { n: 7 });     // "7 guesses" (the plural set's "other")
EduGame.lines("help.intro");         // ["...", "..."]: one paragraph each
EduGame.number(1234.5, 1);           // "1,234.5" or "1 234,5", as the language writes it
```

`data-t` elements are filled again whenever the language changes. Text your code makes needs
making again: listen for the change.

```js
EduGame.on("languagechange", function (e) { showIntro(); });   // e.language: "fr"
```

### Reviewing a language

A language expert can review a language without knowing how the game is built:

```bash
edugame review my-game                    # docs/translations/<code>.csv for each language but the default
edugame review my-game --drafts           # only the drafts
edugame review my-game --apply es.csv     # put a returned spreadsheet's changes in
edugame review my-game --check            # in the Build workflow's tests: fails when they're out of date
```

Each spreadsheet has a row per piece of text: **File**, **Key**, **English**, the **Translation** now, an empty
**Suggestion**, and the **Note for translators** (from `_notes`). It covers the game's words, its content's
translations (`<folder>/lang/`) and, when the kit doesn't have the language, the kit's own words, and the agreed names ([Names](#names)). The reviewer opens
it in LibreOffice Calc, Excel or Google Sheets and writes a better wording in Suggestion where the translation is
wrong, missing or not how people say it (or changes the Translation itself), keeping every `{name}` and the `**`
round bold words. `--apply` puts each change in its file, checks it keeps the `{name}`s and `**` pairs, and lists any
row it left as it was. A spreadsheet that comes back twice is safe: the second time changes nothing. Make the
spreadsheets again afterwards. A guide for reviewers to copy into a game's docs is SINGE's docs/LANGUAGES.md,
"Reviewing a draft".

**Drafts.** A language made without a native speaker is a draft: put `"_draft"` in its file, with a note saying why.
`edugame check` lists drafts, and `edugame review --drafts` makes their spreadsheets; learners see nothing (the
language's name stays its own name). Take `"_draft"` out once a native speaker has checked the whole language.

### Fonts for other scripts

Devices without a script's font show its words as empty boxes. `edugame fonts` cuts a font to the characters the
game's text uses, so it's a few KB instead of megabytes (`pip install fonttools brotli`):

```bash
edugame fonts my-game --font NotoSansJP-Regular.otf --languages ja
edugame fonts my-game --font NotoSansArabic-Regular.ttf --languages ar,ur --name arabic
edugame fonts my-game --check             # in the tests: fails when the text has characters made since
```

It writes `fonts/<name>.woff2` and `fonts/fonts.css` (an `@font-face` for each, with its `unicode-range`): link the
CSS from `index.html` and name the family first, like `font-family: "Game Ja", system-ui, sans-serif`. Put the
font's licence beside it (`fonts/OFL.txt` for Noto) and in the About panel's `credits`. Japanese, Korean and the two
Chinese scripts draw the same characters differently, so make one font for each language (SINGE does).

## Which language a learner sees

The helper picks the first of these that the game has:

1. **The learner's own choice**, made in Options. It's kept in the learner's save, so it follows
   them where the platform keeps saves with the learner (Kolibri, learning systems, the Kolibri
   Games games page).
2. `?lang=fr` in the game's address.
3. **The platform's language:** Kolibri's language on the Edugame Hub games page, Sugarizer's,
   or `cmi.student_preference.language` from a learning system.
4. The browser's languages.
5. The game's default language.

`fr-CA` matches `fr-CA`, then `fr`, then any other `fr-` language. For Arabic, Persian, Pashto,
Hebrew, Urdu and other right-to-left languages, the page gets `dir="rtl"`. Use CSS that works both
ways (`margin-inline-start` rather than `margin-left`).

## Options

The helper puts a header at the top of the page: the game's title, and an **Options** button beside
it. On the Edugame Hub games page, which shows the title already, the header has only the button.
Don't put the title in your page as well.

The button opens a panel over the game, with:

- **Appearance:** Light, Dark, or Auto (follow the device). The page gets `data-theme="light"` or
  `"dark"` on `<html>`, so style both with CSS variables:
  ```css
  :root { --bg: #fff; --text: #111; }
  :root[data-theme=dark] { --bg: #111; --text: #eee; }
  ```
  The theme is kept on this device, not with the learner.
- **Language:** each of the game's languages, in its own name. It changes when the learner chooses
  **Apply**.
- **The game's own options**, added with `EduGame.addOption()`:
  ```js
  EduGame.addOption({
    key: "skin", label: "option.skin", "default": "medium",
    choices: [{ value: "light", label: "skin.light", color: "#f3d2b9" }, { value: "medium", label: "skin.medium" }],
    keep: "learner"          // in the learner's save; "device" (the default): on this device
  });
  // (a choice's color, if it has one, shows as a dot beside its name)
  EduGame.option("skin");                                   // the chosen value
  EduGame.on("optionchange", function (e) { /* e.key, e.value */ });
  ```

Appearance and the game's options show straight away while the panel is open, so the learner can
see them. **Back** (or Escape) puts back what was there before.

In `edugame.json`:

```json
"options": { "theme": "auto", "header": true }
```

`theme` is the starting theme. With `"header": false` the kit adds no header: put
`data-edugame-options` on your own button, or call `EduGame.openOptions()`.

## Content

Content is too big to load all at once, or there's a lot of it: maps, lessons, word lists. List its
folders in `edugame.json`:

```json
"content": ["lessons", "keyboards"]
```

The build turns each `.json` file in them into a small script (`file.json.js`), so the game can load
it when it's needed, even when it's opened straight from a folder (where browsers block reading
JSON files):

```js
EduGame.load("keyboards/azerty.json").then(function (keyboard) { ... });   // null if it isn't there
```

A content folder can hold HTML pages too (a pretend website, say): the build makes `page.html.js` of each, and
`EduGame.load("sites/en/news/index.html")` gives the page's HTML as text, for the game to show as it likes. Pages
in a folder named for a language, just inside the content folder (`sites/fr/...`), are left out of the builds
without that language, like `lessons/01/fr.json`.

A content folder keeps its data and its languages side by side. There are two ways to translate
content:

- **A translation** changes the words and keeps the rest. Put the words in a `lang/` folder next to
  the data, and load it with `loadLanguage`: the current language's file is laid over the default
  language's, so a translation only needs the words.
  ```
  maps/us/shapes.js         the data
  maps/us/lang/en.json      {"name": "United States", "regions": {"CA": "California", ...}}
  maps/us/lang/fr.json      {"name": "États-Unis", "regions": {"CA": "Californie", ...}}
  ```
  ```js
  EduGame.loadLanguage("maps/us/lang").then(function (words) { ... });
  ```
- **An edition** is complete in itself, made for one language: a typing lesson in French uses
  French words and a French keyboard, not a translation of the English lesson. Load the nearest
  language's file with `merge: false` (`fr-CA`, then `fr`, then the default):
  ```
  lessons/01/en.json        the English lesson
  lessons/01/fr.json        the French lesson
  ```
  ```js
  EduGame.loadLanguage("lessons/01", { merge: false }).then(function (lesson) { ... });
  ```

## Packages: several zips from one folder

A game with a lot of content can be built as several zips, each with part of it (a zip per lesson,
or per set of maps), so schools can choose what to put on their devices:

```json
"package_files": ["lessons/*"],
"packages": [
  { "id": "lesson-01", "title": "package.lesson_01", "description": "package.lesson_01_about",
    "files": ["lessons/01/*"], "config": { "lesson": "01" } },
  { "id": "french", "title": "package.french", "files": ["lessons/*/fr.json"], "languages": ["fr"] }
]
```

- `package_files`: files that are only in the packages that list them. Every other file is in
  every package.
- `files`: the package's own files. `exclude`: files to leave out of it.
- `title` and `description` are words in `lang/`, so they're translated; they name the package's
  zip on every platform.
- `languages`: the package's languages (the first is its default). Without it, all of the game's
  but the separate ones (below).
- `config` reaches the game as `EduGame.config.package.config`. `EduGame.config.package.id` says
  which package is playing.

Every package is the same game, with the same `id`, so Edugame Hub puts their scores
together.

**Separate languages.** A language that has packages of its own, never offered for the others (LIT's
Gallium keyboard, `en-gallium`, with its own lessons), goes in `separate_languages`:

```json
"languages": ["en", "en-GB", "fr", "en-gallium"],
"separate_languages": ["en-gallium"]
```

A package without `languages` is then in every language but `en-gallium`, and only the packages that
list `en-gallium` are in it. The all-languages bundle leaves it out, so it has only its own bundle
(`<game>-en-gallium-<version>.zip`), and the starter menu never suggests it for the other packages.

```bash
edugame build my-game                        # dist/my-game-lesson-01-1.0.0.zip, dist/my-game-french-1.0.0.zip
edugame build my-game --package lesson-01
edugame build my-game --lang fr              # only French
edugame build my-game --each-language        # one zip per language: my-game-lesson-01-fr-1.0.0.zip ...
edugame bundle my-game                       # bundles/my-game-all-languages-1.0.0.zip, bundles/my-game-fr-1.0.0.zip ...
edugame preview my-game --package lesson-01 --lang fr
```

`edugame check` lists each package with its files and languages. `edugame pages` puts each package
on the site, with its own Play button. `edugame kolibri-test` plays each package's zip in a real
Kolibri (or the first few: `--packages`, and `kolibri-packages` in the Build workflow; see
[platforms/KOLIBRI.md](platforms/KOLIBRI.md)). In the Build workflow, `each-language: true` also
builds one zip per package and language.

**Bundles for releases.** With many packages in several languages, a release would have a file for
every package and language (15 lessons in 4 languages: 75). `edugame bundle` makes zips of zips
instead: one with every package's zip in every language (`<game>-all-languages-<version>.zip`), and
one for each language with the packages that have it (`<game>-fr-<version>.zip`). The all-languages
bundle leaves out the separate languages. With a menu page, there is also the standalone copy of the
site (`<game>-standalone-<version>.zip`: [platforms/GITHUB_PAGES.md](platforms/GITHUB_PAGES.md)). Each holds the
package zips as they are, since a learning system still needs each one on its own, and a README.txt
listing them. In the Build workflow, `release-bundles: true` attaches the bundles to a release
instead of the separate zips (which stay in each run's Artifacts, game-zips).
