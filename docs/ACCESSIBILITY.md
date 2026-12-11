# Accessibility

A game made with the kit should be playable with a keyboard alone, with a screen reader, with colour blindness,
with motion turned down, on a phone, and in the learner's language and keyboard layout. This page says what the
kit does for you, what each game still has to do, and how to check it. SINGE (togetherings/singe) does all of it
and is the example to copy from.

## What the kit does

- **Light, dark and automatic themes** (Options, `<html data-theme>`), the language choice, and **text size**
  (Normal, Larger, Largest: the page's root font size, so size text in `rem`; HELPER.md).
- **High contrast where it matters, by default:** the kit's panels and header, the starters and the starter menu
  reach 4.5:1 for text and 3:1 for the edges of things to press, in both themes. **`edugame check` notes** a
  game's colours that may not (below).
- **The header's symbols** (⌨ ⓘ ⚙) and other common ones (✓ ✗ ★ arrows) come from the kit's own small font,
  inside the helper: old phones show them, newer ones don't turn them into coloured emoji, and they take the
  text's colour. `class="eg-symbol"` uses it in a game.
- **The Options panel** holds the keyboard while it's open: Tab stays inside it, Escape cancels, Enter on a choice
  applies, and the keyboard goes back to the Options button when it closes.
- **The starter menu** (`edugame menu`): Tab and Enter, the arrow keys to the nearest package in that direction
  (from nowhere, to "Next"), Home and End to the first and last, 1-9 for the package with that number and 0 for
  10 (in the card you're in, with `"numbers": "card"`), and a mark's key with `"mark_keys": true`. They're in the
  list of keys like a game's own (platforms/GITHUB_PAGES.md).
- **Your list of keys** (`EduGame.addKeys`, below): a ⌨ button beside Options in the header, the list of keys
  (also `?` and `/`), keys the kit runs for you, digits matched by their place on the keyboard, and a line of help
  the first time a key is pressed. It warns about a key used in two places at once (below).
- **Colour starting points**: Okabe-Ito answer colours, a pointing outline that shows on any colour, text only
  screen readers read, and a flash that stops when the device asks for less motion (below). Hover and the keyboard
  look the same on the kit's own buttons.
- **Checks for your browser test**: `edugame.testing` (below).
- **Three more helpers** (docs/HELPER.md has the full list of calls):
  - `EduGame.say(text)`: screen readers read the text out. Use it for right and wrong answers and for anything
    else that changes on the screen without the keyboard moving. `{urgent: true}` interrupts. Things said at the
    same moment (a wrong answer, then the place's name) are read together.
  - `EduGame.prompt(el, {controls, urgent, text})`: a new question or thing to do (below, "Screen readers").
  - `EduGame.dialog(el, {close, focus})` → `{open(), close(), isOpen()}`: a panel (help, information, a big
    picture) that holds the keyboard while it's open. Tab stays inside, Escape and a click on its backdrop close
    it, and the keyboard goes back to whatever had it. It marks the panel as a dialog for screen readers.
  - `EduGame.arrowNav(container, selector, {numbers, start})`: the arrow keys move between buttons laid out in a
    grid (any grid, however it wraps on a small screen), Home and End go to the first and last, and with
    `numbers: true` the keys 1-9 press the button with that `data-number`, and 0 the one numbered 10.

```js
var help = EduGame.dialog(document.getElementById("helpBack"), { close: document.getElementById("helpClose") });
document.getElementById("helpButton").onclick = help.open;
EduGame.arrowNav(document.getElementById("levels"), "button.level");
EduGame.say(EduGame.t("find", { name: "Ghana" }));
```

### Your list of keys: `EduGame.addKeys`
A game describes its keys in parts (a menu, a board), once, as the page starts. The kit then shows a ⌨ button
beside Options, and opens the list of keys with it and with `?` and `/` (as an `EduGame.dialog`). A part is shown
while its `when()` is true; headings show only when more than one part is in use, and each part's rows line up in
the same two columns. Words are word keys from `lang/`, like any other words.

```js
EduGame.addKeys({ id: "board", title: "keys.on_board", when: function () { return playing; },
  hint: "keys.hint",                       // "Tab or Arrows: Move · Enter: Choose · ?: List of keys", once
  keys: [
    { keys: ["Tab"], label: "keys.k_tab", does: "keys.t_tab" },              // listed; the game handles it
    { keys: [".", ">", ";"], label: "keys.k_skip", does: "keys.t_skip", run: skip },   // the kit runs it
    { keys: ["0", "Home"], label: "keys.k_full", does: "keys.t_full", run: showAll },  // 0 by its place too
    { keys: ["f", "d"], label: "keys.k_flag", does: "keys.t_flag", run: bigFlag,
      when: function () { return mode === "flags"; } },                      // listed and run only in Flags mode
    { help: true },                                                          // "? /  This list" goes here
    { keys: ["Escape"], label: "keys.k_menu", does: "keys.t_menu", run: leave, hint: false }
  ] });
```

- A key is the `e.key` value; a letter matches in either case, and a digit also matches its key's place (`Digit0`,
  `Numpad0`), so it works without Shift on a French keyboard. The kit runs a row with `run` (and stops the browser
  using that key); a row without `run` is only listed and the game handles the key itself.
- The kit leaves keys alone in form fields, in the Options panel and in any open dialog, and Escape closes an open
  dialog before anything else, so a game's own Escape (back to the menu) only runs when nothing is open.
- `hint`: the line shows for 8 seconds the first time one of the part's keys is pressed on the page (not for rows
  with `hint: false`). It can be a function giving the word key, or nothing when no hint is wanted at that moment. `EduGame.showKeyHint(word)` shows a line whenever you like.
- **While a panel is open** (Options, the list of keys, About, a dialog of your own), its keys aren't the game's.
  The kit's keys leave them alone already; for your own key or click handlers, ask `EduGame.panelOpen(e)` rather
  than looking for the kit's elements (`.eg-overlay` and the like can change, and closed panels may come and go).
- `EduGame.openKeys()` opens the list from your own button (when `options.header` is false there's no header).
- `label` can also be a function giving the text itself, for a label made from what's on the page ("1–7").
- **A key in two places at once**, where the kit runs one of them (a row with `run`, or the kit's own `?` and `/`):
  only the first runs, and a row your code handles itself, listed earlier, stops the kit running a later one. The
  kit checks when a part is added and at every key press, and writes a warning in the browser's console, once for
  each clash: `Edugame keys: "1" is in "eg-menu" and "levels": only the first runs.` `testing.watch` fails a
  browser test on it (and `check_keys_list` too), so a clash shows in the pull request's checks.
  `EduGame.keyConflicts()` lists them.
  - Rows without `run` on both sides aren't a clash to the kit: your code decides, often by where the keyboard is
    (SINGE's menu list and its map both use the arrows).
  - It only sees keys described with `addKeys`, so describe every key there. Parts with a `when` that is never true
    at the same moment don't clash.
  - The starter menu's number and mark keys are rows with `run` (part `eg-menu`), so a game key on top of them is
    caught.

### Colour starting points
The kit's styles give every page these, to use or to change:

| | |
|---|---|
| `--eg-good`, `--eg-retry`, `--eg-bad` | Okabe-Ito bluish green `#009E73`, yellow `#F0E442` and vermillion `#D55E00`: right first time, right later, wrong (fills, edges and marks) |
| `--eg-good-text`, `--eg-bad-text` | the same for text: `#007A58` and `#B34E00` in the light theme, `#3CCF9F` and `#FF8A4C` in the dark, 4.5:1 on light and dark pages |
| `--eg-accent-dark` | set it for the dark theme's header buttons; without it they're edged in the text's colour (a dark accent can't be seen on a dark page) |
| `--eg-point`, `--eg-point-edge` | the pointing outline: white edged with black (dark theme: black edged with white) |
| `.eg-point` | puts the pointing outline round an HTML element (a card, a tile) |
| `.eg-point-edge`, `.eg-point-band` | the same for an SVG shape: draw two copies of its outline on top of everything, the edge (6 px) then the band (3 px) |
| `.eg-flash` | a gentle flash, which stops under "reduce motion" |
| `.eg-sr-only` | text that only screen readers read |

### Checks for your browser test
`edugame.testing` has checks for Playwright tests (`pip install playwright`), and the parts of a browser test
(the test page, the save, errors in the browser: see "Browser tests" in [MAKING_GAMES.md](MAKING_GAMES.md)).
The starter's `tests/e2e_browser.py` uses them.

```python
from edugame import testing
rows = testing.check_keys_list(page, where=frame)    # ? and / open the list, Tab stays in it, Escape closes it
testing.check_panel(page, lambda: frame.click("#info"), "#infoPanel", where=frame, opener="#info")
```

`check_panel` opens a panel and checks that it has the keyboard, keeps it while Tab and Shift+Tab are pressed,
closes with Escape and gives the keyboard back. `check_keys_list` does that for each of `?` and `/`, and returns the
list's rows so a test can check them.

## What a game does

### Keyboard
- **Everything the mouse can do, a key can do.** A board or a map should have the keyboard while it's on screen
  (`tabindex="-1"`, focus it when the round starts, and give it `role="application"` so screen readers pass the
  keys through). Tab and Shift+Tab, or the arrow keys, move a highlight; Enter or Space chooses.
- **Escape closes what's open first** (a panel, then the round), so it never throws the learner out by surprise.
- **Keep the keys you use from the browser:** call `preventDefault()` for every key you handle. Firefox opens
  Quick Find on `/` and `'` when a page doesn't, and Space and the arrows scroll the page.
- **A second key for each action**, chosen for other keyboard layouts. On a French (AZERTY) keyboard `.` and `/`
  need Shift, `;` is unshifted next to `,`, and the number keys type `à é è` without Shift. So:
  - accept both the shifted and unshifted character (`.` and `>`; `?` and `/`), and `;` beside `.`;
  - match digits by the key's place (`e.code === "Digit0"` or `"Numpad0"`), not only `e.key === "0"`;
  - in each language's list of keys, show the keys that are easiest on that language's usual keyboard.
- **Avoid keys the browser keeps for itself** (Ctrl+W, Ctrl+T, F5, F11, F12) and F1, which opens Chrome's help.
- **A list of keys**: describe your keys with `EduGame.addKeys`, in parts, with a row only where it applies. Write
  the keys and what they do in `lang/` like any other words.
- **Where the keyboard goes**: back to the button that opened a panel; back to the level's button when a round
  is left; to "Play again" on the results.
- **A hint the first time**: give the part a `hint` ("Tab or Arrows: Move · Enter: Choose · ?: List of keys").

### Screen readers
Screen readers on computers (NVDA, JAWS, Narrator, Orca) read a web page in **browse mode**: they take keys for
themselves before the page sees them. Single letters jump around the page (H headings, B buttons, F form fields,
E text fields, K links, and more), 1-6 jump to headings of that level, and the arrow keys, Home and End move their
reading cursor. The page never gets those keys, so it can't tell, and a game can't override it. In **focus mode**
every key reaches the page: they switch to it by themselves in a text field and in anything with
`role="application"`, and the learner can switch with NVDA+Space (Insert+Z in JAWS). VoiceOver on a Mac leaves keys
alone unless Quick Nav is on.

- **Typing**: take it in a real text field (LIT has an invisible `<input>` with a label, focused while practising).
  Screen readers switch to focus mode in it, and every letter arrives. Don't give it `role="application"`.
- **Keys on letters and digits outside a text field** (a piano, a board, a map): give the area that takes them
  `role="application"` and a label (`aria-label`), and keep the keyboard on it while it's in use. It's one of the
  few places that role is right: in it, keys reach the game.
- **Elsewhere, avoid single-letter keys** (menus, results): Tab, Enter, Space, Escape and the arrows are what
  screen reader users reach for there. The starter menu's number keys work in focus mode only, and in browse mode
  1-6 jump to headings: the menu's cards have level-2 headings, so 2 moves between the cards, which is what a
  screen reader user expects anyway. Mark keys (`"mark_keys"`) are off by default for the same reason.
- **The prompt: `EduGame.prompt(el, {controls, urgent})`** for every new question or thing to do:

  ```js
  EduGame.say(right ? t("right") : t("wrong"));                   // the answer to the last one
  showQuestion(next);
  EduGame.prompt(document.getElementById("question"), { controls: board, urgent: timed });
  ```

  - It reads the prompt's text out (or `text`, for a question only screen readers need, like SINGE's flags), right
    after a line `EduGame.say` is still about to read, in one breath ("Right. Find Ghana"): two lines said one after
    another can be read out of order or cut each other short.
  - `urgent: true`, for a timed game: it's read at once, cutting off whatever is being read, and polite lines still
    waiting are dropped, so the question never waits behind them. Without it, the prompt waits for the reader to
    finish.
  - `controls`: the element (or elements) the keys go to (the text field, the board, the piano). The prompt becomes
    their description (`aria-describedby`), so a screen reader's "where am I" key (NVDA+Tab, Insert+Tab in JAWS)
    reads it again whenever the learner wants. Learners who use screen readers know that key, so a game needs no
    "read again" key of its own.
  - Don't move the keyboard to the prompt to have it read: the keys would stop going to the text field or the board.
- Say every right or wrong answer with `EduGame.say`, once: not also with `role="status"` or `aria-live` on the
  element that shows it, or it's read twice.
- Say what the keyboard highlight is on, but **never give the answer away**: a place not found yet is "a place you
  haven't found yet", not its name.
- A question shown only as a picture (a flag) needs the same question in text for screen readers.
- Every button showing only a symbol (⌨ ⌂ + − ×) needs a name: `aria-label`, in `lang/` (`data-t-attr`).

### Colour
- **Contrast where it matters**: text 4.5:1 against its background; borders, answers and the highlight 3:1 against
  what's next to them (WCAG 2.2, 1.4.3 and 1.4.11). Backgrounds and things that aren't in play can be calm and low
  in contrast.
- **Don't let colour carry meaning alone.** Pair it with an outline, a mark, a word or a pattern. In SINGE the
  highlight is a thick two-colour outline drawn above every border, so it shows on any colour.
- **Colours that stay apart with colour blindness**, from the palettes below, that also differ in lightness. Use at
  most about 8 colours for things that must be told apart.
- **Check them**: simulate deuteranopia, protanopia and tritanopia (the Machado, Oliveira and Fernandes 2009
  matrices) and make sure every pair that must be told apart is still far apart (a CIELAB ΔE of about 20 or more).
- Give the dark theme its own colours rather than inverting the light ones, and check both.
- **`edugame check` notes colours that may be hard to see**, in each theme: text under 4.5:1 against its own
  background (or the page's), things to press (buttons, inputs, choices) whose edge and fill are both under 3:1
  against the page, and the game's `color` as the header buttons' edge (3:1) and under their white text (4.5:1).
  It reads the game's CSS files (and the menu's), resolving `var()` in each theme. Colours drawn in SVG or set by
  script (a map's countries, a clock's hands) it can't see: check those by hand. In SINGE, the countries to choose
  are the important part: their fill against the sea and their borders against each other.
- Make hover and keyboard focus look the same, so keyboard players see what a mouse player sees.

### Motion
- Anything that flashes or pulses must still make sense without it, and stop under
  `@media (prefers-reduced-motion: reduce)`.

### Touch and small screens
- Labels and tips must stay on the screen: open them on the other side of the finger near an edge.
- Make small targets bigger than they look (a ring at least 26 pixels across around a small place).

## Colour-blind-friendly palettes

These are the palettes compared in Joachim Goedhart's
[Data visualization with flying colors](https://thenode.biologists.com/data-visualization-with-flying-colors/research/)
(The Node, 2019), with the colours of each. His advice: Okabe-Ito is a good first choice, but no palette suits
everything, so test yours in the real game. The colours come from
[Okabe and Ito's Color Universal Design](https://jfly.uni-koeln.de/color/) and
[Paul Tol's colour schemes](https://personal.sron.nl/~pault/); Tol says his bright, vibrant and muted schemes are
colour-blind safe, and the light one is for filling labelled areas.

**Okabe-Ito** (8 colours)

| Black | Orange | Sky blue | Bluish green | Yellow | Blue | Vermillion | Reddish purple |
|---|---|---|---|---|---|---|---|
| `#000000` | `#E69F00` | `#56B4E9` | `#009E73` | `#F0E442` | `#0072B2` | `#D55E00` | `#CC79A7` |

**Paul Tol: bright** (7)

| Blue | Cyan | Green | Yellow | Red | Purple | Grey |
|---|---|---|---|---|---|---|
| `#4477AA` | `#66CCEE` | `#228833` | `#CCBB44` | `#EE6677` | `#AA3377` | `#BBBBBB` |

**Paul Tol: vibrant** (7)

| Blue | Cyan | Teal | Orange | Red | Magenta | Grey |
|---|---|---|---|---|---|---|
| `#0077BB` | `#33BBEE` | `#009988` | `#EE7733` | `#CC3311` | `#EE3377` | `#BBBBBB` |

**Paul Tol: muted** (9, and pale grey for missing data)

| Indigo | Cyan | Teal | Green | Olive | Sand | Rose | Wine | Purple | Pale grey |
|---|---|---|---|---|---|---|---|---|---|
| `#332288` | `#88CCEE` | `#44AA99` | `#117733` | `#999933` | `#DDCC77` | `#CC6677` | `#882255` | `#AA4499` | `#DDDDDD` |

**Paul Tol: light** (9; for backgrounds of labelled areas)

| Light blue | Light cyan | Mint | Pear | Olive | Light yellow | Orange | Pink | Pale grey |
|---|---|---|---|---|---|---|---|---|
| `#77AADD` | `#99DDFF` | `#44BB99` | `#BBCC33` | `#AAAA00` | `#EEDD88` | `#EE8866` | `#FFAABB` | `#DDDDDD` |

**Paul Tol: high contrast** (3, with white and black): blue `#004488`, yellow `#DDAA33`, red `#BB5566`. For
when a few colours must also work printed in black and white.

### What SINGE uses
Answers are Okabe-Ito **bluish green `#009E73`** (first try), **yellow `#F0E442`** (a later try) and
**vermillion `#D55E00`** (needed the hint), in both themes. They differ in lightness as well as hue, and the
closest pair is still about ΔE 34 apart in all three simulations. A real yellow can't reach 3:1 against light
land, so in the light theme yellow is the one answer that relies on its outline. Before choosing these SINGE tried
Tol's bright green `#228833` with vermillion for a darker dark theme, which came out too close (ΔE about 10) in a
simulation, and blue and orange (the pairing Wordle's high contrast mode uses), which left no clear third colour.

The rest of SINGE's colours, for reference:

| | Light | Dark |
|---|---|---|
| Page and sea | `#d6e9f5` | `#0b1d2e` |
| Text and borders | `#000000` | `#ffffff` |
| Cards and buttons | `#ffffff` | `#17314a` |
| Land not answered | `#f5f3ec` | `#2a2a2a` |
| Land not in the game | `#e4e4e4`, edge `#a8a8a8` | `#34404c`, edge `#4b5a69` |
| Button hover (white text) | teal `#1f6f8b` | teal `#2f7f9f` |

## Checking

- Play a whole round with the keyboard only, then with a screen reader (NVDA or VoiceOver).
- Turn on "reduce motion" in the system settings and play again.
- Look at every screen in light and dark, and through a colour-blindness simulator.
- In Firefox, check that no key you use opens Quick Find.
- In a browser test, `edugame.testing` checks the list of keys and every panel; press the game's keys with
  Playwright's `page.keyboard.press` and check where the keyboard is (`testing.focused`). SINGE's
  `check_keyboard` in tests/e2e_browser.py is an example.
