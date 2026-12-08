#!/usr/bin/env python3
"""Make the kit's symbol font: the few symbols the kit and games show (ⓘ ⚙ ⌨ ✓ ✗ ★ arrows ...), cut from Noto fonts,
put inside the helper (edugame/runtime/edugame.js, between "// <symbol-fonts>" and "// </symbol-fonts>").

Old phones may have no font with these symbols (they show an empty box), and newer ones may draw some as coloured
emoji. With the kit's font they look the same everywhere, in the text's colour. It's a few KB, inside the helper,
so it works offline and in Kolibri's sandboxed frame with nothing else to load.

    pip install fonttools brotli
    python3 tools/symbol_font.py NOTO_FOLDER

NOTO_FOLDER has NotoSansSymbols-Regular.ttf, NotoSansSymbols2-Regular.ttf and NotoSansMath-Regular.ttf (SIL Open
Font License 1.1; github.com/notofonts, or the files at
raw.githubusercontent.com/notofonts/notofonts.github.io/main/fonts/<Name>/hinted/ttf/<Name>-Regular.ttf).
Each symbol comes from the first font that has it; each font's part is one @font-face of the family "EduGame
Symbols", with its unicode-range. The fonts keep their copyright and licence in their name table, as the OFL asks,
and the licence is in edugame/runtime/OFL.txt. To add a symbol: add it to SYMBOLS and run this again.
"""
import base64
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HELPER = os.path.join(ROOT, "edugame", "runtime", "edugame.js")

# The symbols, and why each is here.
SYMBOLS = (
    "ⓘ"   # ⓘ About (the header)
    "⚙"   # ⚙ Options (the header)
    "⌨"   # ⌨ the list of keys (the header)
    "✓✔✗✘"   # ✓ ✔ ✗ ✘ right and wrong, done
    "★☆"   # ★ ☆ stars (LIT's reviews)
    "←↑→↓⇄"   # ← ↑ → ↓ ⇄ arrows (keys; LIT's swapped letters)
    "⌂"   # ⌂ home (SINGE's whole-map button)
    "⏎⇧⌫"   # ⏎ ⇧ ⌫ Enter, Shift, Backspace
)
FONTS = ("NotoSansSymbols-Regular.ttf", "NotoSansSymbols2-Regular.ttf", "NotoSansMath-Regular.ttf")
START, END = "// <symbol-fonts>", "// </symbol-fonts>"


def ranges(chars):
    return ",".join("U+%04X" % ord(c) for c in sorted(chars))


def main(folder):
    from fontTools import subset
    from fontTools.ttLib import TTFont
    left, faces = list(SYMBOLS), []
    for name in FONTS:
        font = TTFont(os.path.join(folder, name))
        cmap = font.getBestCmap()
        mine = [c for c in left if ord(c) in cmap]
        if not mine:
            continue
        left = [c for c in left if c not in mine]
        options = subset.Options()
        options.flavor = "woff2"
        options.name_IDs = ["*"]           # keep the copyright and licence (OFL)
        options.name_languages = ["*"]
        options.layout_features = []
        options.hinting = False
        sub = subset.Subsetter(options)
        sub.populate(unicodes=[ord(c) for c in mine])
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        faces.append((ranges(mine), base64.b64encode(buf.getvalue()).decode("ascii"), name, "".join(mine)))
    if left:
        sys.exit("No font has: %s" % " ".join(left))
    lines = [START,
             "  // Made by tools/symbol_font.py (don't edit): Noto fonts (SIL Open Font License 1.1, edugame/runtime/OFL.txt;",
             "  // Copyright 2022 The Noto Project Authors), cut to the symbols the kit uses.",
             "  var SYMBOL_FONTS = ["]
    for i, (rng, data, name, chars) in enumerate(faces):
        lines.append('    // %s: %s' % (name, " ".join(chars)))
        lines.append('    { range: "%s", data: "%s" }%s' % (rng, data, "," if i < len(faces) - 1 else ""))
    lines += ["  ];", "  " + END]
    with open(HELPER, encoding="utf-8") as f:
        text = f.read()
    a, b = text.index(START), text.index(END) + len(END)
    a = text.rindex("\n", 0, a) + 1
    text = text[:a] + "\n".join("  " + l if l.startswith("//") else l for l in lines) + text[b:]
    with open(HELPER, "w", encoding="utf-8") as f:
        f.write(text)
    size = sum(len(d) for _, d, _, _ in faces)
    print("%d symbols in %d fonts, %.1f KB in the helper." % (len(SYMBOLS), len(faces), size / 1024.0))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
