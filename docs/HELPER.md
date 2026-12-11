# The save helper: `edugame.js`

Every game loads `edugame.js`, and uses the same few calls wherever it runs. The helper finds out
where it is and saves the best way there.

## Calls

```js
EduGame.ready().then(function (info) {
  // info.save       what you saved last time, or null
  // info.results    Scored Games: the learner's kept result on each level, {main: {score: 7, time: 41.5, plays: 3}}
  // info.best       the first ranked score of "main" (games without levels), or null
  // info.bestSeconds, info.plays
  // info.settings   the settings (from Edugame Hub, or the defaults in edugame.json)
  // info.language   the language chosen, like "fr"; info.languages: [{code, name, dir}]
  // info.theme      "light", "dark" or "auto"
  // info.platform   "edugame-hub", "scorm", "sugarizer" or "local"
  // info.canExit    true if the platform has a page to go back to (show a "back" button)
  // info.rules, info.challenge   Edugame Hub only: the coach's rules and challenge, or null
});

EduGame.save({ level: 3, stars: [1, 1, 0] });  // a Promise; call it after each step
EduGame.complete();                            // the learner has finished the activity
EduGame.on("leave", function () {              // the page is closing: the last save goes here
  EduGame.save(currentProgress());
});

// Scored Games (see SCORING.md)
EduGame.start();                       // a round begins: the helper starts timing it
EduGame.start({ board: "en-02" });     // ... on a level
EduGame.finish(12).then(function (r) { // the round's score
  // r.score, r.values, r.seconds, r.kept (the learner's result now), r.best, r.newBest
  // r.platform: on the Edugame Hub games page, the plugin's result ({attempt, standing}), else null
});
EduGame.finish({ acc: 97, wpm: 41 });           // several scores
EduGame.finish({ acc: 72, wpm: 9 }, { passed: false });  // played, but not a result

EduGame.abandon();              // the round ends without a result
EduGame.exit();                 // go back, where info.canExit

// Words and languages (see LANGUAGES.md)
EduGame.t("found", { n: 3 });   // the word "found" in the current language, with {n} filled in
EduGame.lines("help");          // a list of paragraphs
EduGame.number(1234.5, 1);      // written the way the language writes numbers
EduGame.translatePage();        // fill in data-t elements again (done for you when the language changes)
EduGame.language();             // "fr"
EduGame.setLanguage("en");      // change it, and remember the learner's choice
EduGame.on("languagechange", function (e) { /* make your own text again */ });

// Options (see LANGUAGES.md): the panel the header's Options button opens
EduGame.addOption({ key: "speed", label: "option_speed", choices: [{ value: "normal", label: "speed_normal" }] });
EduGame.option("speed");
EduGame.addHelpOption();                       // "Help: Until I know it / Always / Never", kept with the learner
EduGame.helpOn(best >= 9);                     // show hints? true until known (with "Until I know it")
EduGame.on("optionchange", function (e) {});   // e.key, e.value
EduGame.theme(); EduGame.setTheme("dark");     // <html data-theme="light|dark">
EduGame.openOptions();

// Content (see LANGUAGES.md)
EduGame.load("words/fr.json");                   // Promise of the data, or null
EduGame.loadLanguage("maps/us/lang");            // the current language's words over the default's
EduGame.loadLanguage("lessons/01", { merge: false });  // the nearest language's edition
EduGame.config.package;                          // {id, title, config} in a package's build

// A site with a menu (see platforms/GITHUB_PAGES.md): null in a zip
EduGame.site();                 // {language, package, home, next, links, languages: [...], packages: [...]}
EduGame.goTo(EduGame.site().next);   // another page of the site (also in its one-page standalone copy)
// <section data-eg="get"></section> on a site's page: the helper fills in "Download {game}"

// Accessibility (see ACCESSIBILITY.md)
EduGame.say("Right.");                           // screen readers read it out ({urgent: true} interrupts)
EduGame.prompt(questionEl, { controls: board, urgent: true });   // a new question: read first, tied to the board
if (EduGame.panelOpen(e)) return;                // a panel (Options, keys, About, a dialog) has this key or click
var help = EduGame.dialog(panel, { close: closeButton });   // help.open(): holds the keyboard; Escape closes
EduGame.arrowNav(levelList, "button");           // arrow keys between buttons; Home, End; {numbers: true}: 1-9, 0 (10)
EduGame.addKeys({ id: "board", title: "keys.on_board", hint: "keys.hint", keys: [
  { keys: [".", ">"], label: "keys.k_skip", does: "keys.t_skip", run: skip }, { help: true }] });
                                                 // a ⌨ button beside Options, the list of keys (? and /)
EduGame.openKeys();                              // open the list of keys from your own button
EduGame.keyConflicts();                          // [{key: "1", parts: ["eg-menu", "levels"]}]: keys in two places

// Only do something on the Edugame Hub games page (safe to call anywhere):
EduGame.move("guess", { value: 42 });   // coaches see every move
EduGame.scoreboard({ board: "en-02" }); // Promise of {rows: [...], board, boards}, or null elsewhere
EduGame.on("timeup", function () {});   // the coach's time limit ran out
```

In HTML, `data-t="key"` fills an element's text, and `data-t-attr="aria-label:key"` fills an
attribute. See [LANGUAGES.md](LANGUAGES.md).

`EduGame.scoreboard({board})` answers with **another board's scoreboard when the board asked
for has nobody on it yet** (Edugame Hub shows the first board with results). Check `board` in
the answer before showing its rows:

```js
EduGame.scoreboard({ board: "fr" }).then(function (data) {
  var rows = data && (!data.board || data.board === "fr") ? data.rows : [];
});
```

## Where it saves

The helper checks, in this order:

| Where | How it knows | Saves | Scores |
|---|---|---|---|
| **Edugame Hub games page** | the game is served from the plugin's `play/` address | `EdugameHub.setState` (up to 64 KB), in the learner's account | the plugin's attempts: scoreboards, challenges, every move for coaches |
| **SCORM 1.2**: Kolibri Learn, Moodle, other learning systems | a SCORM `API` object in this page or a parent page (inside a frame, it waits up to 1.5 seconds for it, and keeps looking for 10: if it turns up later, the learner's own play since the page opened moves there, never what other learners left in the browser) | `cmi.suspend_data` (up to 4,096 characters) | kept in `cmi.suspend_data`; outside Kolibri, a 0-100 grade in `cmi.core.score.raw` |
| **Sugarizer** with sugar-web | built with `--sugar-lib` | the Journal entry of this activity | kept with the save |
| **Anywhere else**: RACHEL, Kiwix, a website | nothing above | the browser's `localStorage`, under `edugame:<id>` | kept with the save |

If a platform's connection fails to open, the helper saves in the browser instead, so the game
still works.

## What it saves

Outside Edugame Hub, the helper keeps one JSON object:

```json
{ "_v": 1, "_save": { "level": 3 }, "main": [12, 41.5, 4] }
```

- `_save` is what the game passed to `EduGame.save()`.
- Every other key (Scored Games) is a level, or `main` for a game without levels, holding the
  learner's kept result: one value for each of `scoring.fields`, in that order. For one score
  that's `[score, seconds, times played]`.

Edugame Hub reads these to show **scoreboards for Scored Games in Kolibri channels**, and
skips keys that start with `_`. In SCORM systems, the helper also sets `cmi.core.lesson_status` to
`incomplete` when the game opens and `passed` after `complete()` or a passed round (never
`completed`, which Kolibri ignores), and `cmi.core.exit` to `suspend`, so systems keep the save for
next time (without it, Moodle and others may start a fresh attempt). **It never sends Kolibri a score**: Kolibri reads a SCORM score
as how much of a resource is done. Other learning systems get a grade when `scoring.grade` says
how (see [SCORING.md](SCORING.md)).

## Saving as the page closes

**Save as the learner plays: after every step that matters, or every few seconds while something
changes.** Don't count on a last save as the page closes. In Kolibri Learn it never arrives when the
learner goes back to the channel or to another resource: Kolibri stops listening and sends what it
has before it closes the game's page, so anything saved while the page closes is lost. (Kolibri also
waits about 2 seconds after a save before sending it, and sends it straight away when the learner
leaves, so a save made a moment before leaving is fine.)

The last save still helps elsewhere: when the learner closes the tab, and in other learning systems.
When the learner leaves (closes the page, goes back in Kolibri, follows a link), the browser fires
`pagehide`. The helper then calls the game's `EduGame.on("leave", ...)` handlers, and only after them
ends the learning system's session (SCORM `LMSFinish`, after which systems refuse saves). So:

- **Make the last save in `EduGame.on("leave", ...)`.** Once the helper is ready, `EduGame.save()`
  writes at once, so this save reaches the learning system (but not Kolibri Learn: see above).
- A save in your own `pagehide` listener arrives only if it runs before the helper's, so prefer
  `leave`. A save after that (for example in a `visibilitychange` that follows `pagehide` when a
  visible page closes) is refused, and its Promise says so.
- Phones may close a game in the background without `pagehide`: also save when the page is hidden
  (`visibilitychange`), as long as the page isn't already leaving.

## When a save can't be read

Sometimes what the platform kept can't be read: cut off on its way, damaged, or saved by a newer
version of the game (a device or channel with an older copy). The helper then never writes over
it, so the learner's progress isn't lost:

- `ready()` gives `save: null` and `saveProblem: "unreadable"` or `"newer"`, so the game starts
  afresh, and `EduGame.save()` resolves `false` without saving (nor do the language or options).
- Without anything from the game, the helper shows the learner a message over the game: **Play
  without saving**, or (for a damaged save) **Start over**, which starts saving again from nothing.
  A save from a newer version can't be started over here: the learner plays it where it was made.
- A game that shows its own message adds `EduGame.on("saveproblem", function (p) { ... })` before
  `ready()` finishes (`p.kind` is `"unreadable"` or `"newer"`), and calls `EduGame.startOver()`
  when the learner chooses to start over.
- A copy of what couldn't be read stays in that browser (`edugame:<id>:unreadable`).
- Try it in the test page with **Damage the save**; `edugame kolibri-test` checks it in a real Kolibri.

A game with its own save format should do the same with it: check it when it loads (a checksum
helps), and never save over one it couldn't read without asking the learner.

## Help that steps back

Many games show more help while a level is new: hints, colours, numbers round a clock face, a few words after a
wrong answer. `EduGame.addHelpOption()` adds a **Help** option to the Options panel, kept with the learner, with
three choices in the kit's words (English, French, Spanish and Portuguese): **Until I know it** (the default),
**Always** and **Never**. The game decides what "knowing it" means, and asks:

```js
EduGame.addHelpOption();                         // or {key: "clockHelp", label: "option.clock_help"}
var known = results[level] && results[level].right >= 9;
if (EduGame.helpOn(known)) showHints();          // true while not known, always with Always, never with Never
EduGame.on("optionchange", function (e) { if (e.key === "help") redraw(); });
```

The Scored Game starter shows a hint under each sum until the learner's best on that level has 9 right. WICK
colours the clock's hands and numbers the minutes until then.

## The header: keys, About and Options

The kit's header has the game's title and three buttons, drawn with the kit's symbol font so they look the same on
every device: **⌨** (the list of keys, when the game has keys: `EduGame.addKeys`), **ⓘ About** and **⚙ Options**.
They show only their symbols; each has its name in the learner's language for screen readers and as a tooltip.
Games without the header (`"header": false`) open the panels from their own buttons: `EduGame.openAbout()`,
`EduGame.openKeys()`, and any element with `data-edugame-options`.

### About

The About panel shows, in the learner's language:

- the game's own words: `"about"` in `lang/` (text, or a list of paragraphs). Without it, the `description`.
- `"credits"` in `lang/` (a list): the people, data and pictures the game uses, with their licences. This is where
  attribution goes that a licence asks for (CC BY data, OFL fonts), so it reaches learners in every zip.
- the version, `license` and `authors` from edugame.json, and "Made with Edugame Kit".
- **More games:** togetherings' other games, each with a line about it (the kit's list, `MORE_GAMES` in
  edugame.js, with words in its languages). It's on for games whose id starts with `org.togetherings.`;
  `"about": {"more_games": false}` in edugame.json turns it off, `true` turns it on for any game. On the website
  and in the standalone copy they're links; in a zip the game runs offline in a frame that can't open links, so
  the addresses are written out.

```json
"about": ["Learn to read a clock with hands.", "Each level has its own scoreboard."],
"credits": ["Clock face: drawn for WICK (MIT).", "Symbols: Noto (SIL Open Font License)."]
```

### Text size

Options has **Text size**: Normal, Larger (118.75%) and Largest (137.5%). It sets the page's root font size (and
`<html data-text-size>`), kept on this device for this game like the theme. Everything sized in `rem` or `em`
grows; sizes in `px` don't, so size a game's text in `rem`. `EduGame.textSize()` gives the choice, and the
`textsizechange` event says when it changes (a game that draws on a canvas can redraw).

### Key names

`EduGame.keyName(key)` is the name people use for a key in the learner's language, which is what's printed on it
when the key has words: `"Enter"` is Entrée in French, `"Shift"` is Maj, `"CapsLock"` is Verr. maj and Bloq Mayús
in Spanish, `"PageUp"` is Page préc. and Re Pág, arrows are ↑ ↓ ← →, and a letter is its capital. Many keys show
only a symbol (Backspace's ←, Shift's ⇧): their name is the one manuals and the computer itself use ("Retour
arrière"), since a symbol can't be read aloud. Labels differ between makers and countries. Like the kit's other
words, its names follow France, Latin America (Enter and Shift, as people there say and many keyboards print them)
and Portugal (with Brazil's few differences in `pt-BR`); a game can change any of them in its `_names` (a game for Spain might want Intro and Mayús).

A row of `EduGame.addKeys` with no `label` is named from its keys this way. The names are the Keys group of the
agreed names, and `EduGame.name(term)` gives any agreed name ("English" is anglais in French):
[LANGUAGES.md](LANGUAGES.md#names).

## Things to know

- **Kolibri channels** sync each learner's saved data between Kolibri servers, so a learner can
  carry on from another device that syncs.
- **Moodle** keeps saves per attempt. With "Force new attempt" turned on, every attempt starts
  afresh. See [platforms/MOODLE.md](platforms/MOODLE.md).
- **Forms:** Kolibri runs games in a sandboxed frame where the browser never submits a form, so
  Enter and submit buttons would do nothing. The helper sends a form's `submit` event itself, on
  every platform: handle `submit` and call `preventDefault()`, as usual, and it works everywhere.
  Kolibri's frame also blocks pop-ups and `alert()`; the test page is sandboxed the same way.
  Chromium warns about that sandbox on every page ("An iframe which has both allow-scripts and
  allow-same-origin ... can escape its sandboxing"): a browser test that fails on console warnings
  should skip that one (LIT's `tests/e2e_browser.py` does).
- **The browser** keeps saves on that device only, and private browsing may drop them.
- Scores come from the game in the learner's browser, so they can be changed by someone who
  knows how. These are learning games, not tests.
