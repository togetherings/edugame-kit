"""How well a game's colours stand out, in the light and the dark theme (edugame check's notes).

What counts (WCAG 2.2, as docs/ACCESSIBILITY.md explains):

* **Text** against what's behind it: at least 4.5:1.
* **Things to press** (buttons, inputs, choices) against the page: at least 3:1 for their edge or their fill, so
  they can be found. The same for the kit's header buttons, drawn in the game's `color`.

It reads the game's CSS files: the custom properties set on :root (light) and on [data-theme=dark] (dark), and each
rule that sets `color`, a background or a border. A rule's text is checked against its own background, or the page's
(body's) when it has none. It can't see colours set from JavaScript or drawn in SVG (a map's countries, a clock's
hands): check those by hand, in both themes. Standard library only.
"""
import os
import re

TEXT = 4.5
EDGE = 3.0

NAMED = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "green": "#008000", "blue": "#0000ff",
         "gray": "#808080", "grey": "#808080", "silver": "#c0c0c0", "yellow": "#ffff00", "orange": "#ffa500"}

# The kit's own colours (edugame.js), which games use with var().
KIT = {
    "light": {"--eg-good": "#009E73", "--eg-retry": "#F0E442", "--eg-bad": "#D55E00",
              "--eg-good-text": "#007A58", "--eg-bad-text": "#B34E00", "--eg-point": "#fff", "--eg-point-edge": "#000"},
    "dark": {"--eg-good-text": "#3CCF9F", "--eg-bad-text": "#FF8A4C", "--eg-point": "#000", "--eg-point-edge": "#fff"},
}


def _channel(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    r, g, b = rgb[:3]
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def ratio(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def parse_colour(text):
    """(r, g, b, a) from a CSS colour, or None for anything else (gradients, currentColor, inherit, var())."""
    if not text:
        return None
    t = text.strip().lower()
    t = NAMED.get(t, t)
    if t == "transparent":
        return (0, 0, 0, 0.0)
    m = re.fullmatch(r"#([0-9a-f]{3,8})", t)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8):
            return None
        a = int(h[6:8], 16) / 255.0 if len(h) == 8 else 1.0
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)
    m = re.fullmatch(r"rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)", t)
    if m:
        a = m.group(4)
        alpha = 1.0 if a is None else (float(a[:-1]) / 100 if a.endswith("%") else float(a))
        return (float(m.group(1)), float(m.group(2)), float(m.group(3)), alpha)
    return None


def blend(top, under):
    """A see-through colour over a solid one."""
    a = top[3]
    return tuple(top[i] * a + under[i] * (1 - a) for i in range(3)) + (1.0,)


def hexed(c):
    return "#%02x%02x%02x" % tuple(int(round(x)) for x in c[:3])


def _strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def rules(css):
    """(selector, {property: value}) for each rule, @media rules' insides included."""
    css = _strip_comments(css)
    out = []
    for m in re.finditer(r"([^{}@;]+)\{([^{}]*)\}", css):
        sel = m.group(1).strip()
        props = {}
        for decl in m.group(2).split(";"):
            if ":" in decl:
                k, v = decl.split(":", 1)
                props[k.strip().lower()] = v.strip()
        out.append((sel, props))
    return out


def _undark(sel):
    """The selector without its dark-theme part: ':root[data-theme=dark] .card' -> '.card'."""
    sel = sel.replace('"', "").replace("'", "")
    sel = re.sub(r"(:root|html)?\[data-theme=dark\]\s*", "", sel).strip()
    return sel or ":root"


def _is_dark(sel):
    return "data-theme=dark" in sel.replace('"', "").replace("'", "") or "prefers-color-scheme" in sel


class Theme(object):
    def __init__(self, name, variables):
        self.name = name
        self.vars = variables

    def resolve(self, value, depth=0):
        if value is None or depth > 10:
            return None
        value = value.replace("!important", "").strip()
        m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*(?:,\s*(.+))?\)", value)
        if m:
            got = self.vars.get(m.group(1))
            return self.resolve(got if got is not None else m.group(2), depth + 1)
        return parse_colour(value)


def themes(all_rules):
    light = dict(KIT["light"])
    for sel, props in all_rules:
        if ":root" in sel and not _is_dark(sel) or sel.strip() in ("html", "body"):
            light.update({k: v for k, v in props.items() if k.startswith("--")})
    dark = dict(light)
    dark.update(KIT["dark"])
    for sel, props in all_rules:
        if _is_dark(sel) and (":root" in sel or sel.strip().startswith("[data-theme") or "html" in sel):
            dark.update({k: v for k, v in props.items() if k.startswith("--")})
    return [Theme("light", light), Theme("dark", dark)]


def _background(props):
    for key in ("background-color", "background"):
        v = props.get(key)
        if v and not re.search(r"gradient|url\(", v):
            return v.split()[0] if key == "background" and not v.startswith(("rgb", "var")) else v
    return None


def _border_colour(props):
    for key in ("border-color", "border", "outline"):
        v = props.get(key)
        if not v:
            continue
        if key == "border-color":
            return v.split()[0]
        m = re.search(r"(var\([^)]*\)|#[0-9a-fA-F]{3,8}|rgba?\([^)]*\)|\b[a-z]+\b)\s*$", v)
        if m and m.group(1) not in ("none", "solid", "dashed", "dotted"):
            return m.group(1)
    return None


PRESSABLE = re.compile(r"\bbutton\b|\binput\b|\bselect\b|\btextarea\b|\[role=button\]|\.choice|\.level\b|\.eg-menu-item")


PAGE = ("body", "html", ":root", "html, body", "body, html")


def check_css(css, accent=None, default_page=("#ffffff", "#1d232b")):
    """Notes on a stylesheet's colours: [(theme, selector, what, ratio, needed)]."""
    all_rules = rules(css)
    notes = []
    for i, theme in enumerate(themes(all_rules)):
        dark = theme.name == "dark"
        page = None
        for sel, props in all_rules:
            page_rule = sel.strip() in PAGE or (dark and _is_dark(sel) and _undark(sel) in PAGE)
            if page_rule:
                bg = theme.resolve(_background(props)) if _background(props) else None
                if bg and bg[3] > 0:
                    page = bg
        page = page or parse_colour(default_page[i])
        page = blend(page, (255, 255, 255, 1.0)) if page[3] < 1 else page
        # The rules as the theme sees them: in the dark theme a "[data-theme=dark] X" rule adds to (and changes) X's.
        seen = []
        merged = {}
        # (dark rules last: "[data-theme=dark] X" is more specific than X, wherever it is in the file)
        for sel, props in sorted(all_rules, key=lambda r: _is_dark(r[0])):
            base_sel = _undark(sel) if _is_dark(sel) else sel
            if _is_dark(sel) and not dark:
                continue
            if base_sel not in merged:
                merged[base_sel] = {}
                seen.append(base_sel)
            merged[base_sel].update(props)
            # "[data-theme=dark] main button" changes the buttons too: count it for "button" as well
            last = base_sel.split()[-1] if _is_dark(sel) and " " in base_sel else None
            if last and last in merged and last != base_sel:
                merged[last].update(props)
        for sel in seen:
            props = dict(merged[sel])
            # a compound selector ("button.level.next", ".item:hover") gets what it doesn't set from its base rule
            m = re.match(r"^(.*?[\w\]-])((?:\.[\w-]+|:[\w-]+)+)$", sel)
            if m and "," not in sel:
                base = merged.get(m.group(1)) or merged.get(re.sub(r"(\.[\w-]+|:[\w-]+)$", "", sel))
                if base:
                    props = dict(base, **props)
            if " " in sel and "," not in sel and sel.split()[-1] in merged and sel.split()[-1] != sel:
                props = dict(merged[sel.split()[-1]], **props)   # "main button" is a button too
            pressed = re.search(r":(hover|focus|focus-visible|active)", sel)
            if pressed and not _background(merged[sel]):
                continue          # its background comes from a rule this check can't pair it with
            own_bg = theme.resolve(_background(props)) if _background(props) else None
            behind = blend(own_bg, page) if own_bg and own_bg[3] > 0 else page
            if "color" in props:
                fg = theme.resolve(props["color"])
                if fg and fg[3] > 0:
                    fg = blend(fg, behind) if fg[3] < 1 else fg
                    r = ratio(fg, behind)
                    if r < TEXT:
                        notes.append((theme.name, sel, "text %s on %s" % (hexed(fg), hexed(behind)), r, TEXT))
            if PRESSABLE.search(sel) and not re.search(r":(hover|focus|active|disabled)|\[disabled\]", sel):
                edge = theme.resolve(_border_colour(props)) if _border_colour(props) else None
                parts = [ratio(blend(edge, page) if edge[3] < 1 else edge, page)] if edge and edge[3] > 0 else []
                if own_bg and own_bg[3] > 0:
                    parts.append(ratio(behind, page))
                if parts and max(parts) < EDGE:
                    notes.append((theme.name, sel, "edge or fill against the page %s" % hexed(page), max(parts), EDGE))
        if accent:
            a = parse_colour(accent)
            if a:
                r = ratio(a, page)
                if r < EDGE and not dark:          # (the dark theme edges them in the text's colour)
                    notes.append((theme.name, "edugame.json color", "the header buttons' edge %s on the page %s"
                                  % (hexed(a), hexed(page)), r, EDGE))
                if i == 0:
                    w = ratio(a, (255, 255, 255, 1.0))
                    if w < TEXT:
                        notes.append(("both", "edugame.json color", "white text on %s (pressed and hovered buttons)"
                                      % hexed(a), w, TEXT))
    return notes


def check_project(project):
    """Notes for a game: its CSS files (those in the zip), with edugame.json's colour."""
    css = []
    import fnmatch
    patterns = project.menu_files()
    menu_files = []
    if patterns:
        for root, _dirs, names in os.walk(project.folder):
            for name in names:
                rel = os.path.relpath(os.path.join(root, name), project.folder).replace(os.sep, "/")
                if any(fnmatch.fnmatchcase(rel, pat) for pat in patterns):
                    menu_files.append(rel)
    for rel in sorted(set(project.files()) | set(menu_files)):
        if rel.endswith(".css"):
            with open(os.path.join(project.folder, rel), encoding="utf-8", errors="replace") as f:
                css.append(f.read())
    if not css:
        return []
    return check_css("\n".join(css), accent=project.color)
