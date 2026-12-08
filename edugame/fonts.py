"""Small fonts for the scripts a game shows: each holds only the characters the game's text uses.

    pip install fonttools brotli
    edugame fonts my-game --font NotoSansJP-Regular.otf --languages ja
    edugame fonts my-game --font NotoSansArabic-Regular.ttf --languages ar,ur --name arabic
    edugame fonts my-game --font NotoSansJP-Regular.otf --text "maps/*/settings.js"     (text outside lang/ too)
    edugame fonts my-game --check                                                     (for the Build workflow)

Phones and computers without a script's font show its words as empty boxes. A whole font is megabytes (a Japanese
one is 5 MB); cut to the characters the game uses it's a few KB. This writes `fonts/<name>.woff2` and
`fonts/fonts.css` (an @font-face for each, with its unicode-range: link it from index.html, and put its family
before the usual ones, like `font-family: "Game Japanese", system-ui, sans-serif`). The fonts list is kept in
`fonts/fonts.json`, so `--check` can tell when the text has characters a font doesn't have yet. Run it again after
changing the words. The font's licence (Noto fonts: SIL Open Font License) goes in the folder too: put its OFL.txt
in fonts/.

SINGE did this first for its maps' names in Japanese, Korean and Chinese (tools/cjk_fonts.py): one font per
language, since the same character is drawn differently in Japan, Korea, Taiwan and China.
"""
import glob
import io
import json
import os
import re

SKIP_BELOW = 0x0250       # Latin, and Latin-1's accents: every device has these


def characters(project, languages=None, extra=()):
    """The characters a game's text uses: its lang/ files (and content translations) in these languages, and the
    files matched by `extra` (patterns in the game's folder)."""
    from .review import sources
    codes = languages or project.languages
    chars = set()

    def take(value):
        if isinstance(value, dict):
            for k, v in value.items():
                if not str(k).startswith("_"):
                    take(v)
        elif isinstance(value, list):
            for v in value:
                take(v)
        elif isinstance(value, str):
            chars.update(value)

    for folder, _english in sources(project):
        for code in codes:
            path = os.path.join(project.folder, folder, code + ".json")
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    take(json.load(f))
    for pattern in extra:
        for path in glob.glob(os.path.join(project.folder, pattern), recursive=True):
            with open(path, encoding="utf-8", errors="replace") as f:
                chars.update(f.read())
    return {c for c in chars if ord(c) >= SKIP_BELOW and not c.isspace()}


def ranges(codepoints):
    """unicode-range text: U+4E00-4E0A,U+4E2D ..."""
    cps = sorted(codepoints)
    out, start = [], None
    for i, cp in enumerate(cps):
        if start is None:
            start = cp
        if i == len(cps) - 1 or cps[i + 1] != cp + 1:
            out.append("U+%04X" % start if start == cp else "U+%04X-%04X" % (start, cp))
            start = None
    return ",".join(out)


def family_of(name):
    return "Game " + " ".join(w.capitalize() for w in re.split(r"[-_ ]+", name) if w)


def make(project, font_path, name=None, languages=None, extra=(), out="fonts"):
    """Cuts one font to the game's characters. Returns (file written, characters in it, characters it lacks)."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    name = name or (languages[0] if languages and len(languages) == 1 else
                    re.sub(r"-?(Regular|Bold)?\.(otf|ttf|woff2?)$", "", os.path.basename(font_path)).lower())
    font = TTFont(font_path)
    cmap = font.getBestCmap()
    wanted = characters(project, languages, extra)
    have = sorted(ord(c) for c in wanted if ord(c) in cmap)
    lacks = sorted(c for c in wanted if ord(c) not in cmap)
    if not have:
        return None, [], lacks
    options = subset.Options()
    options.flavor = "woff2"
    options.name_IDs = ["*"]             # keeps the copyright and licence (the OFL asks for it)
    options.name_languages = ["*"]
    sub = subset.Subsetter(options)
    sub.populate(unicodes=have)
    sub.subset(font)
    folder = os.path.join(project.folder, out)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".woff2")
    font.flavor = "woff2"
    font.save(path)
    _remember(folder, name, {"source": os.path.basename(font_path), "languages": languages or [],
                             "text": list(extra), "codepoints": have,
                             "seen": sorted(ord(c) for c in wanted)})   # every character the text had then
    return path, [chr(c) for c in have], lacks


def _remember(folder, name, entry):
    listing = os.path.join(folder, "fonts.json")
    data = {}
    if os.path.exists(listing):
        with open(listing, encoding="utf-8") as f:
            data = json.load(f)
    data[name] = entry
    with open(listing, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    css = io.StringIO()
    css.write("/* Made by edugame fonts (don't edit): fonts cut to the characters the game uses. */\n")
    for n in sorted(data):
        css.write('@font-face { font-family: "%s"; src: url("%s.woff2") format("woff2"); unicode-range: %s; '
                  'font-display: swap; }\n' % (family_of(n), n, ranges(data[n]["codepoints"])))
    with open(os.path.join(folder, "fonts.css"), "w", encoding="utf-8") as f:
        f.write(css.getvalue())


def check(project, out="fonts"):
    """[(font, new characters)] for the fonts in fonts/fonts.json: characters the text uses now that weren't there
    when the font was made (run edugame fonts again with the font)."""
    listing = os.path.join(project.folder, out, "fonts.json")
    if not os.path.exists(listing):
        return []
    with open(listing, encoding="utf-8") as f:
        data = json.load(f)
    problems = []
    for name, entry in sorted(data.items()):
        wanted = characters(project, entry.get("languages") or None, entry.get("text") or ())
        seen = set(entry.get("seen") or entry["codepoints"])
        missing = sorted(c for c in wanted if ord(c) not in seen)
        if missing:
            problems.append((name, missing))
    return problems
