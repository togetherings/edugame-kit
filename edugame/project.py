"""
A game folder: its ``edugame.json``, its words in ``lang/``, its content, and its files.

    my-game/
      edugame.json     what the game is (below): no words, only settings
      lang/en.json     EVERY word the game shows in one language, one file per language
      lang/fr.json     (and the kit's words: title, description, score labels, level names)
      words/ maps/ lessons/ ...   content: big things the game plays with, loaded when
                                  needed (see "content" below and docs/LANGUAGES.md)
      index.html       the start page; loads edugame-config.js and edugame.js
      game.js, style.css, icon.svg, ...

A lang file maps keys to words. A value is text, a list of paragraphs, or a
plural set ({"one": "{n} guess", "other": "{n} guesses"}). Keys starting with
"_" aren't words: "_language" ({"name": "Français", "dir": "ltr"}) and
"_notes" (help for translators: {"menu.goal": "shown on a mode button"}).
A regional file, like lang/en-GB.json, only needs the words that differ.

edugame.json::

    {
      "format": 1,
      "type": "scored",                  "saved" or "scored"
      "id": "org.example.number-hunt",   never changes
      "version": "1.0.0",
      "languages": ["en", "fr"],         the first is the default; each needs lang/<code>.json
      "icon": "icon.svg", "color": "#2f6f8f",
      "scoring": {"order": "asc", "tiebreak": "seconds", "min": 1, "max": 1000},   (see scoring.py)
      "settings": [...],                 options coaches can change in Edugame Hub
      "options": {"theme": "auto", "header": true},   the Options button and panel (see edugame.js)
      "content": ["words", "maps"],      folders of content JSON, loaded when needed
      "exclude": ["tools/*", "docs/*"],  files in the folder that aren't part of the game
      "packages": [...], "package_files": [...],      several zips from one folder (see packages())
      "separate_languages": ["en-gallium"],          languages with packages of their own (see below)
      "authors": ["..."], "license": "MIT"
    }

Packages: a game can be built as several zips, each with part of its content
(SINGE: a zip per set of maps; LIT: a zip per lesson)::

    "package_files": ["lessons/*"],      files only in the packages that list them
    "packages": [
      {"id": "lesson-01", "title": "package.lesson_01", "files": ["lessons/01/*"],
       "config": {"lesson": "01"}, "languages": ["en", "fr"]}
    ]

A package without "languages" is in every language of the game except the
separate languages: those are only in the packages that list them, and the
all-languages bundle leaves them out (LIT's Gallium keyboard has lessons of its
own, so its lessons get their own bundle and the other lessons never offer it).

A package's title and description are words in lang/; its config reaches the
game as EduGame.config.package.config. Every package is the same game (the
same id), so Edugame Hub puts their scores together.

Server Games aren't made with the kit: they need the Edugame Hub's server.
"""
import collections
import copy
import fnmatch
import json
import os
import re

from . import FORMAT, scoring as scorer

TYPES = ("saved", "scored")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,99}$")
VERSION_RE = re.compile(r"^\d+(\.\d+){0,3}([.-][0-9A-Za-z.]+)?$")
LANG_RE = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
#: Words every game needs in its default language.
REQUIRED_STRINGS = ("title",)
#: Files the build makes; a game folder mustn't have its own.
GENERATED = ("edugame.js", "edugame-config.js", "edugame-hub.json", "imsmanifest.xml", "rachel-index.php")
#: Left out of builds.
SKIP_NAMES = {".git", ".DS_Store", "Thumbs.db", "__pycache__", "node_modules", "dist", "bundles", "_site", ".github"}
#: A game's play steps for `edugame kolibri-test`; never part of the game.
NOT_SHIPPED = ("tests/kolibri_play.py",)
#: SCORM 1.2 suspend_data is at most 4096 characters; see runtime/edugame.js.
MAX_SAVE = 3900
#: Plural forms a word can have (Unicode CLDR); "other" is always needed.
PLURAL_FORMS = ("zero", "one", "two", "few", "many", "other")
#: Keys with a set meaning in lang/ files (see docs/LANGUAGES.md). "kit." words are the kit's own.
RESERVED_WORDS = ("title", "description", "score_label", "score_unit", "time_label", "plays_label",
                  "level_label", "all_label")
PACKAGE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")


def matches(path, patterns):
    """True if a path matches one of the patterns ("*" also matches across folders)."""
    return any(fnmatch.fnmatchcase(path, p) or fnmatch.fnmatchcase(path, p.rstrip("/") + "/*") for p in patterns)


def plain(value):
    """A lang value as one piece of text: a list's paragraphs joined, a plural set's "other"."""
    if isinstance(value, list):
        return "\n\n".join(value)
    if isinstance(value, dict):
        return value.get("other", "")
    return value


class ProjectError(Exception):
    def __init__(self, problems):
        Exception.__init__(self, "\n".join(problems))
        self.problems = problems


class Project(object):
    """A checked game folder."""

    def __init__(self, folder, data, strings, package=None):
        self.folder = folder
        self.data = data
        self.strings = strings  # {language: {key: text}}
        self.package = package  # one of packages(), for a package's build
        self.type = data["type"]
        self.id = data["id"]
        self.version = data["version"]
        self.languages = data["languages"]
        self.language = self.languages[0]
        self.scoring = data.get("scoring")
        self.settings = data.get("settings", [])
        self.entry = data.get("entry", "index.html")
        self.icon = data.get("icon")
        self.color = data.get("color", "#3b6e8f")
        self.authors = data.get("authors", [])
        self.license = data.get("license", "")
        about = data.get("about") if isinstance(data.get("about"), dict) else {}
        self.more_games = bool(about.get("more_games", self.id.startswith("org.togetherings.")))
        self.separate_languages = [c for c in data.get("separate_languages", []) if c in self.languages]

    def text(self, key, language=None, default=""):
        """A word, as text: in ``language`` (or the default), then its base language, then the default."""
        language = language or self.language
        for code in (language, language.split("-")[0], self.language):
            v = self.strings.get(code, {}).get(key)
            if v:
                return plain(v)
        return default

    @property
    def menu(self):
        """pages.menu from edugame.json (the site's menu page), or None."""
        return (self.data.get("pages") or {}).get("menu")

    def menu_files(self):
        """Patterns of the files only the site's menu uses (its page too): left out of every zip."""
        m = self.menu
        return [m["page"]] + list(m.get("files", [])) if m else []

    def packages(self):
        """The game's packages ([] when it's built as one zip)."""
        return self.data.get("packages", [])

    def package_languages(self, pkg):
        """The languages a package is in: its own "languages", or every language of the game but the separate ones."""
        if pkg.get("languages"):
            return [c for c in pkg["languages"] if c in self.languages]
        return [c for c in self.languages if c not in self.separate_languages]

    def variant(self, package=None, languages=None):
        """This game as one package and/or in some of its languages (the first is the default)."""
        data = copy.deepcopy(self.data)
        pkg = None
        if package is not None:
            pkg = next((p for p in self.packages() if p["id"] == package), None)
            if pkg is None:
                raise ProjectError(["There's no package '%s' (packages: %s)." % (
                    package, ", ".join(p["id"] for p in self.packages()) or "none")])
            data["languages"] = self.package_languages(pkg)
        if languages:
            unknown = [c for c in languages if c not in self.languages]
            if unknown:
                raise ProjectError(["This game isn't in %s (it's in %s)." % (", ".join(unknown), ", ".join(self.languages))])
            data["languages"] = list(languages)
        # Regional files need their base language to fill gaps (en-GB needs en).
        keep = list(data["languages"])
        for code in data["languages"]:
            b = code.split("-")[0]
            if b != code and b in self.strings and b not in keep:
                keep.append(b)
        strings = {c: self.strings[c] for c in keep if c in self.strings}
        if not any(c in strings for c in data["languages"]):
            strings[data["languages"][0]] = self.strings[self.language]
        out = Project(self.folder, data, strings, pkg)
        # Content in the languages left out (lessons/01/fr.json in an English build) stays out too.
        out.dropped_languages = set(getattr(self, "dropped_languages", ())) | {c for c in self.languages if c not in keep}
        return out

    @property
    def score_spec(self):
        """The scoring section in full form (scoring.full), or None for Saved Games."""
        return scorer.full(self.scoring) if self.scoring else None

    def words(self, key, default=""):
        """A word from the default language's lang file: ``key`` itself if it isn't a word there."""
        found = self.text(key)
        if found:
            return found
        if key in scorer.DEFAULT_WORDS:
            return scorer.DEFAULT_WORDS[key] or default
        return key or default

    @property
    def title(self):
        if self.package and self.package.get("title"):
            return self.words(self.package["title"])
        return self.text("title")

    @property
    def description(self):
        if self.package and self.package.get("description"):
            return self.words(self.package["description"])
        return self.text("description")

    @property
    def content_dirs(self):
        return [d.strip("/") for d in self.data.get("content", [])]

    def is_content(self, rel):
        """A content file (JSON, or an HTML page): the build makes a script of it (file.json.js, file.html.js)."""
        return rel.endswith((".json", ".html")) and any(rel.startswith(d + "/") for d in self.content_dirs)

    def content_language(self, rel):
        """The language a content file is in, if its name or its folder says: lessons/01/fr.json, or the folder
        just inside the content folder, sites/fr/page.html. Builds without that language leave it out."""
        parts = rel.split("/")
        if rel.endswith(".json"):
            return parts[-1][:-5]
        return parts[1] if len(parts) > 2 else None

    @property
    def slug(self):
        """A short name for folders and files: the last part of the id."""
        return re.sub(r"[^a-z0-9-]+", "-", self.id.split(".")[-1]).strip("-") or "game"

    def files(self):
        """Every file to ship, as paths relative to the folder (generated files excluded), sorted."""
        out = []
        for root, dirs, names in os.walk(self.folder):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_NAMES and not d.startswith("."))
            for name in sorted(names):
                if name in SKIP_NAMES or name.startswith("."):
                    continue
                rel = os.path.relpath(os.path.join(root, name), self.folder).replace(os.sep, "/")
                # lang/ goes into edugame-config.js, so the files themselves aren't needed.
                if rel in GENERATED or rel in NOT_SHIPPED or rel == "edugame.json" or rel.startswith("lang/"):
                    continue
                # Files that belong to packages are only in the packages that list them.
                only = self.data.get("package_files", [])
                if only and matches(rel, only) and not (self.package and matches(rel, self.package.get("files", []))):
                    continue
                if matches(rel, self.data.get("exclude", [])):
                    continue
                if self.menu and matches(rel, self.menu_files()) and not getattr(self, "for_menu", False):
                    continue
                if self.package and matches(rel, self.package.get("exclude", [])):
                    continue
                if self.is_content(rel) and self.content_language(rel) in getattr(self, "dropped_languages", ()):
                    continue
                out.append(rel)
        return out

    def config(self):
        """What edugame.js needs, written to edugame-config.js."""
        cfg = {
            "id": self.id,
            "type": self.type,
            "version": self.version,
            "languages": self.languages,
            "strings": self.strings,
            "color": self.color,
            "options": self.data.get("options", {}),
            # The content files in this build, so the helper only asks for files that are there.
            "content": [rel for rel in self.files() if self.is_content(rel)],
            # The About panel (ⓘ): the licence and authors, and whether to list togetherings' other games (on for
            # their games, by id; "about": {"more_games": false} turns it off, true turns it on for any game).
            "about": {"license": self.license, "authors": self.authors, "more_games": self.more_games},
        }
        if self.package:
            cfg["package"] = {"id": self.package["id"], "title": self.package.get("title") or "title",
                              "config": self.package.get("config", {})}
        if self.scoring:
            cfg["scoring"] = scorer.helper(self.score_spec, self.words)
        if self.settings:
            cfg["settings"] = [{"key": s["key"], "default": s["default"]} for s in self.settings]
        return cfg

    def hub_manifest(self):
        """edugame-hub.json for Edugame Hub (see its docs/GAME_FORMAT.md)."""
        m = {
            "format": 1,
            "type": self.type,
            "id": self.id,
            "version": self.version,
            "title": self.title[:100],
            "description": self.description,
            "entry": self.entry,
            "language": self.language,
            "languages": self.languages,
            "requires_platform": ">=0.3",
            "color": self.color,
            "authors": self.authors,
            "license": self.license,
        }
        if self.icon:
            m["icon"] = self.icon
        if self.scoring:
            m["scoring"] = scorer.kolibri(self.score_spec, self.words)
        if self.settings:
            m["settings"] = self.settings
        return m


def _check_settings(settings, problems):
    if not isinstance(settings, list):
        problems.append("settings must be a list.")
        return
    seen = set()
    for i, s in enumerate(settings):
        where = "settings[%d]" % i
        if not isinstance(s, dict) or not re.match(r"^[a-z][a-z0-9_]{0,39}$", str(s.get("key", ""))):
            problems.append("%s needs a key made of lower-case letters, digits or _." % where)
            continue
        if s["key"] in seen:
            problems.append("%s: the key '%s' is used twice." % (where, s["key"]))
        seen.add(s["key"])
        if s.get("type") not in ("integer", "number", "boolean", "choice", "text"):
            problems.append("%s.type must be integer, number, boolean, choice or text." % where)
        if "default" not in s or not s.get("label"):
            problems.append("%s needs a label and a default." % where)


def load(folder):
    """Read and check a game folder. Raises ProjectError with every problem found."""
    folder = os.path.abspath(folder)
    path = os.path.join(folder, "edugame.json")
    if not os.path.isfile(path):
        raise ProjectError(["There's no edugame.json in %s. Start a game with: edugame new <folder>" % folder])
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except ValueError as e:
        raise ProjectError(["edugame.json isn't valid JSON: %s" % e])
    problems = []
    if not isinstance(data, dict):
        raise ProjectError(["edugame.json must hold an object."])
    if data.get("format") != FORMAT:
        problems.append("format must be %d." % FORMAT)
    if data.get("type") not in TYPES:
        problems.append("type must be 'saved' or 'scored'. (Server Games are made for Edugame Hub, not with the kit.)")
    if not isinstance(data.get("id"), str) or not ID_RE.match(data["id"]):
        problems.append("id must be 3-100 lower-case letters, digits, '.', '_' or '-' (e.g. org.example.my-game).")
    if not isinstance(data.get("version"), str) or not VERSION_RE.match(data["version"]):
        problems.append("version must look like 1.0.0.")
    languages = data.get("languages", ["en"])
    data["languages"] = languages
    if not isinstance(languages, list) or not languages or not all(isinstance(c, str) and LANG_RE.match(c) for c in languages):
        problems.append("languages must list language codes like 'en' or 'pt-BR', the default first.")
        languages = []
    separate = data.get("separate_languages", [])
    if not isinstance(separate, list) or not all(isinstance(c, str) and c in (languages or []) for c in separate):
        problems.append("separate_languages must list some of the game's languages, like [\"en-gallium\"].")
    elif languages and languages[0] in separate:
        problems.append("separate_languages can't hold the default language (%s): every package is in it." % languages[0])
    elif separate and not any(set(p.get("languages") or []) & set(separate)
                              for p in data.get("packages", []) if isinstance(p, dict)):
        problems.append("separate_languages: no package lists %s in its \"languages\"." % ", ".join(separate))
    if data.get("type") == "scored":
        if "scoring" not in data:
            problems.append("Scored Games need a scoring section (is a lower or higher score better?).")
        else:
            scorer.check(data["scoring"], problems)
    elif "scoring" in data:
        problems.append("Saved Games don't keep scores, so they can't have scoring. Use type 'scored'.")
    if "settings" in data:
        _check_settings(data["settings"], problems)
    if "color" in data and not (isinstance(data["color"], str) and COLOR_RE.match(data["color"])):
        problems.append("color must look like #3b6e8f.")
    for key in ("entry", "icon"):
        value = data.get(key)
        if value is not None and (not isinstance(value, str) or value.startswith("/") or ".." in value.split("/")):
            problems.append("%s must be a path inside the game folder." % key)
        elif value is not None and not os.path.isfile(os.path.join(folder, value)):
            problems.append("%s: %s isn't in the game folder." % (key, value))
    entry = data.get("entry", "index.html")
    if not os.path.isfile(os.path.join(folder, entry)):
        problems.append("The start page %s isn't in the game folder." % entry)
    else:
        with open(os.path.join(folder, entry), encoding="utf-8", errors="replace") as f:
            page = f.read()
        for script in ("edugame-config.js", "edugame.js"):
            if script not in page:
                problems.append('%s must load %s: <script src="%s"></script>' % (entry, script, script))
    _check_more(data, folder, problems, languages)
    _check_pages(data, folder, problems)
    for name in GENERATED:
        if os.path.exists(os.path.join(folder, name)):
            problems.append("Remove %s from the game folder: the build makes it." % name)

    strings = {}
    for code in languages:
        lang_path = os.path.join(folder, "lang", code + ".json")
        if not os.path.isfile(lang_path):
            problems.append("lang/%s.json is missing (every language in 'languages' needs one)." % code)
            continue
        try:
            with open(lang_path, encoding="utf-8") as f:
                words = json.load(f)
        except ValueError as e:
            problems.append("lang/%s.json isn't valid JSON: %s" % (code, e))
            continue
        bad = _check_words(words, code)
        if bad:
            problems.extend(bad)
            continue
        strings[code] = words
    if languages and languages[0] in strings:
        default = strings[languages[0]]
        for key in REQUIRED_STRINGS:
            if not default.get(key):
                problems.append("lang/%s.json needs a %s." % (languages[0], key))
        for key in menu_title_words(data):
            if key not in default:
                problems.append("lang/%s.json needs the word %s: the title of a menu card (pages.menu.groups, or a "
                                "package's menu group)." % (languages[0], key))
        for key, what in menu_words(data):
            if key not in default:
                problems.append("lang/%s.json needs the word %s: %s." % (languages[0], key, what))
    if problems:
        raise ProjectError(problems)
    return Project(folder, data, strings)


def _check_words(words, code):
    """Problems with one lang file."""
    where = "lang/%s.json" % code
    if not isinstance(words, dict):
        return ["%s must hold an object of words." % where]
    out = []
    for key, v in words.items():
        if key == "_language":
            if not isinstance(v, dict) or not isinstance(v.get("name", ""), str) or v.get("dir", "ltr") not in ("ltr", "rtl"):
                out.append('%s: _language must be {"name": "the language in itself", "dir": "ltr" or "rtl"}.' % where)
        elif key == "_notes":
            if not isinstance(v, dict) or not all(isinstance(x, str) for x in v.values()):
                out.append("%s: _notes must map keys to notes for translators." % where)
        elif key == "_names":
            ok = isinstance(v, list) and all(isinstance(x, str) for x in v) or isinstance(v, dict) and (
                all(isinstance(x, list) and all(isinstance(y, str) for y in x) for x in v.values())
                or all(isinstance(x, str) for x in v.values()))
            if not ok:
                out.append('%s: _names must be groups of names ({"Places": ["Sierra Leone"]}) in the default language, '
                           'or each name in this language ({"Sierra Leone": "Sierra Leona"}).' % where)
        elif key.startswith("_"):
            continue  # anything else starting with _ is the game's own, never shown
        elif isinstance(v, str):
            continue
        elif isinstance(v, list):
            if not all(isinstance(x, str) for x in v):
                out.append("%s: %s must be a list of text." % (where, key))
        elif isinstance(v, dict):
            if "other" not in v or not all(k in PLURAL_FORMS and isinstance(x, str) for k, x in v.items()):
                out.append('%s: %s must be text, a list, or plural forms like {"one": ..., "other": ...}.' % (where, key))
        else:
            out.append("%s: %s must be text, a list of text, or plural forms." % (where, key))
    return out


def _check_more(data, folder, problems, languages):
    """The options, content and packages sections."""
    options = data.get("options", {})
    if not isinstance(options, dict) or options.get("theme", "auto") not in ("auto", "light", "dark") \
            or not isinstance(options.get("header", True), bool):
        problems.append('options must be like {"theme": "auto" (or "light", "dark"), "header": true}.')
    content = data.get("content", [])
    if not isinstance(content, list) or not all(isinstance(d, str) and d and ".." not in d.split("/") for d in content):
        problems.append('content must list folders inside the game, like ["words", "maps"].')
    else:
        for d in content:
            if not os.path.isdir(os.path.join(folder, d)):
                problems.append("content: the folder %s isn't in the game." % d)
    exclude = data.get("exclude", [])
    if not isinstance(exclude, list) or not all(isinstance(x, str) for x in exclude):
        problems.append('exclude must list file patterns to leave out of the game, like ["tools/*", "docs/*"].')
    only = data.get("package_files", [])
    if not isinstance(only, list) or not all(isinstance(x, str) for x in only):
        problems.append('package_files must list file patterns, like ["maps/*"].')
    packages = data.get("packages", [])
    if not isinstance(packages, list):
        problems.append("packages must be a list.")
        return
    seen = set()
    for i, p in enumerate(packages):
        where = "packages[%d]" % i
        if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not PACKAGE_ID_RE.match(p["id"]):
            problems.append("%s needs an id: lower-case letters, digits and -." % where)
            continue
        if p["id"] in seen:
            problems.append("%s: the id '%s' is used twice." % (where, p["id"]))
        seen.add(p["id"])
        for key in ("files", "exclude", "languages"):
            if key in p and not (isinstance(p[key], list) and all(isinstance(x, str) for x in p[key])):
                problems.append("%s.%s must be a list." % (where, key))
        if [c for c in p.get("languages", []) if c not in languages]:
            problems.append("%s.languages must be some of the game's languages." % where)
        if "config" in p and not isinstance(p["config"], dict):
            problems.append("%s.config must be an object." % where)




def menu_title_words(data):
    """The words the menu's cards are titled by: each listed group's title, and "menu.<group>_heading" for a group a
    package names that isn't listed."""
    menu = (data.get("pages") or {}).get("menu") if isinstance(data.get("pages"), dict) else None
    if not isinstance(menu, dict):
        return []
    groups = [g for g in menu.get("groups", []) if isinstance(g, dict) and isinstance(g.get("id"), str)] \
        if isinstance(menu.get("groups", []), list) else []
    out = [g["title"] if isinstance(g.get("title"), str) else "menu.%s_heading" % g["id"] for g in groups]
    ids = {g["id"] for g in groups}
    for pkg in data.get("packages", []) or []:
        g = ((pkg.get("config") or {}).get("menu") or {}).get("group") if isinstance(pkg, dict) else None
        if isinstance(g, str) and g and g not in ids:
            ids.add(g)
            out.append("menu.%s_heading" % g)
    return out


def menu_words(data):
    """The other words the menu shows: [(word, what it is)] for each package's menu "heading" and "name", and the
    words in pages.menu.headings."""
    out, seen = [], set()
    menu = (data.get("pages") or {}).get("menu") if isinstance(data.get("pages"), dict) else None
    heads = menu.get("headings", []) if isinstance(menu, dict) else []
    for h in heads if isinstance(heads, list) else []:
        if isinstance(h, str) and h not in seen:
            seen.add(h)
            out.append((h, "a heading in the menu (pages.menu.headings)"))
    for pkg in data.get("packages", []) or []:
        opts = ((pkg.get("config") or {}).get("menu") or {}) if isinstance(pkg, dict) else {}
        for key, what in (("heading", "a heading in the menu (a package's menu heading)"),
                          ("name", "a package's name in the menu (its menu name)")):
            w = opts.get(key) if isinstance(opts, dict) else None
            if isinstance(w, str) and w and w not in seen:
                seen.add(w)
                out.append((w, what))
    return out


def mark_key(mark):
    """The key a package's mark is with "mark_keys": one letter or sign that can be typed, in lower case (as the
    menu's menu.js): "A" is "a"; ★, ✓, ?, / and longer marks are no key."""
    if not isinstance(mark, str) or len(mark) != 1 or mark in "?/":
        return None
    return mark.lower() if mark.lower() != mark.upper() or "!" <= mark <= "~" else None


def _check_menu_keys(data, menu, problems):
    """Keys the starter menu would give two packages: two marks with the same key in one card (or in the whole menu
    when numbers run on), or a mark that is a digit the number keys already use there."""
    if menu.get("mark_keys") is not True:
        return
    per_card = menu.get("numbers") == "card"
    numbers, marks = {}, {}
    for pkg in data.get("packages", []):
        if not isinstance(pkg, dict):
            continue
        opts = (pkg.get("config") or {}).get("menu") or {}
        scope = (opts.get("group") or "") if per_card else ""
        mark = opts.get("mark", "★" if opts.get("review") is True else None)
        if not mark and not opts.get("picture"):
            numbers[scope] = numbers.get(scope, 0) + 1
            continue
        key = mark_key(mark)
        if key:
            marks.setdefault(scope, {}).setdefault(key, []).append(pkg.get("id"))
    where = lambda scope: ' in the card "%s"' % scope if scope else (" in the first card" if per_card else "")
    for scope, keys in marks.items():
        for key, ids in sorted(keys.items()):
            if len(ids) > 1:
                problems.append('pages.menu.mark_keys: %s have the same mark "%s"%s, so its key opens only the first. '
                                'Give each its own mark.' % (" and ".join(ids), key, where(scope)))
            elif key.isdigit() and menu.get("number_keys", True) is not False \
                    and 1 <= (10 if key == "0" else int(key)) <= numbers.get(scope, 0):
                problems.append('pages.menu.mark_keys: %s\'s mark "%s" is also the number key of the package numbered %s%s. '
                                'Give it another mark.' % (ids[0], key, 10 if key == "0" else key, where(scope)))


def _check_pages(data, folder, problems):
    """The pages section: {"goatcounter": "code", "menu": {"page": "menu.html", "files": [...]}}. (pages.menu.offline,
    which named the standalone copy before 0.3.12, is still allowed: the copy is always <game>-standalone-<version>.zip.)"""
    cfg = data.get("pages", {})
    if not isinstance(cfg, dict) or not isinstance(cfg.get("goatcounter", ""), str) \
            or [k for k in cfg if k not in ("goatcounter", "menu")]:
        problems.append('pages must be like {"goatcounter": "your-code", "menu": {"page": "menu.html"}} (for the site only).')
        return
    menu = cfg.get("menu")
    if menu is None:
        return
    if not isinstance(menu, dict) or [k for k in menu if k not in ("page", "files", "offline", "groups", "soon", "numbers", "number_keys", "mark_keys", "headings")]:
        problems.append('pages.menu must be like {"page": "menu.html", "files": ["js/menu.js"], "groups": [...], '
                        '"soon": [...], "headings": [...], "numbers": "card", "number_keys": false}.')
        return
    if menu.get("numbers", "game") not in ("game", "card"):
        problems.append('pages.menu.numbers must be "card" (each card numbered from 1) or "game" (the default: one '
                        'count through every card).')
    if not isinstance(menu.get("number_keys", True), bool):
        problems.append('pages.menu.number_keys must be true (the default: 1-9 open the packages with those numbers) '
                        'or false (no number keys).')
    if not isinstance(menu.get("mark_keys", False), bool):
        problems.append('pages.menu.mark_keys must be true (a mark of one letter or sign is a key too: "A" opens the '
                        'package marked A) or false (the default).')
    _check_menu_keys(data, menu, problems)
    heads = menu.get("headings", [])
    if not isinstance(heads, list) or not all(isinstance(h, str) and h for h in heads) or len(set(heads)) != len(heads):
        problems.append('pages.menu.headings must list the headings\' words in the order they show, once each, like '
                        '["menu.europe", "menu.asia"] (a package\'s menu "heading").')
    for pkg in data.get("packages", []):
        opts = ((pkg.get("config") or {}).get("menu") or {}) if isinstance(pkg, dict) else {}
        for key in ("heading", "name", "picture"):
            if key in opts and (not isinstance(opts[key], str) or not opts[key]):
                problems.append('%s: config.menu.%s must be %s.' % (pkg.get("id"), key, {
                    "heading": 'a word in lang/, like "menu.europe"', "name": 'a word in lang/, like "menu.france"',
                    "picture": 'a file of the package, like "maps/france/flag.svg"'}[key]))
    groups = menu.get("groups", [])
    if not isinstance(groups, list) or not all(isinstance(g, dict) and isinstance(g.get("id"), str)
                                               and isinstance(g.get("title", ""), str) for g in groups):
        problems.append('pages.menu.groups must be like [{"id": "physical", "title": "menu.physical"}] (title: a word '
                        'in lang/, menu.<id>_heading without one; "count": false for no "x of y done").')
        groups = []
    ids = {g["id"] for g in groups if isinstance(g, dict)}
    # Any group name makes a card; one not in pages.menu.groups is titled by the word "menu.<group>_heading".
    for pkg in data.get("packages", []):
        g = ((pkg.get("config") or {}).get("menu") or {}).get("group") if isinstance(pkg, dict) else None
        if g and g not in ids:
            ids.add(g)
    soon = menu.get("soon", [])
    pkg_ids = {p.get("id") for p in data.get("packages", []) if isinstance(p, dict)}
    if not isinstance(soon, list) or not all(isinstance(x, dict) and isinstance(x.get("title"), str) for x in soon):
        problems.append('pages.menu.soon must be like [{"title": "menu.soon_oceania", "about": "menu.soon", '
                        '"after": "africa"}] (words in lang/).')
    else:
        for x in soon:
            if x.get("after") and x["after"] not in pkg_ids:
                problems.append('pages.menu.soon: "after": "%s" isn\'t a package.' % x["after"])
            if x.get("group") and x["group"] not in ids:
                problems.append('pages.menu.soon: its group "%s" isn\'t in pages.menu.groups.' % x["group"])
    if not data.get("packages"):
        problems.append("pages.menu is for games with packages: the menu lists them.")
    page = menu.get("page")
    if not isinstance(page, str) or "/" in page or not page.endswith(".html"):
        problems.append("pages.menu.page must be an .html file at the top of the game folder, like menu.html.")
    elif not os.path.isfile(os.path.join(folder, page)):
        problems.append("pages.menu.page: %s isn't in the game folder." % page)
    else:
        with open(os.path.join(folder, page), encoding="utf-8", errors="replace") as f:
            text = f.read()
        for script in ("edugame-config.js", "edugame.js"):
            if script not in text:
                problems.append('%s must load %s: <script src="%s"></script>' % (page, script, script))
    files = menu.get("files", [])
    if not isinstance(files, list) or not all(isinstance(x, str) for x in files):
        problems.append('pages.menu.files must list file patterns only the menu uses, like ["js/menu.js"].')


def missing_strings(project):
    """{language: [keys]} for words that the default language has and another doesn't.

    A regional language (en-GB) whose base language (en) is in the game only
    needs the words that differ, so it's never missing anything.
    """
    default = project.strings[project.language]
    out = {}
    for code in project.languages[1:]:
        if "-" in code and code.split("-")[0] in project.strings:
            continue
        missing = sorted(k for k in default if not k.startswith("_") and k not in project.strings.get(code, {}))
        if missing:
            out[code] = missing
    return out


# Short words a Title Case label leaves small ("Choose a Level"), so they don't count either way.
SMALL_WORDS = {
    "en": {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into", "of", "on", "or", "the", "to",
           "with", "vs"},
    "fr": {"à", "au", "aux", "avec", "d", "dans", "de", "des", "du", "en", "et", "l", "la", "le", "les", "ou", "par",
           "pour", "sur", "un", "une"},
    "es": {"a", "al", "con", "de", "del", "el", "en", "la", "las", "los", "o", "para", "por", "un", "una", "y"},
    "pt": {"a", "as", "com", "da", "das", "de", "do", "dos", "e", "em", "na", "no", "o", "os", "ou", "para", "por",
           "um", "uma"},
}
WORD = r"[^\W\d_][^\W\d_'\u2019-]*(?:['\u2019-][^\W\d_]+)*"


def looks_title_case(text, names=(), language="en"):
    """True for words that look like Title Case ("Play Again", "Choisir Une Carte") rather than sentence case
    ("Play again"). Sentences, single words, ALL-CAPS acronyms and the names given are left alone."""
    small = SMALL_WORDS.get(language.split("-")[0], SMALL_WORDS["en"])
    t = re.sub(r"\{[^}]*\}", " ", text)
    for name in names:
        t = t.replace(name, " ")
    if re.search(r"[.!?](\s|$)", t.strip()):
        return False                       # a sentence: its capitals are its own business
    # Each part between ":", "·", "|", "/", dashes and brackets is a label of its own ("1 to 4: Choose · Tab: Move")
    for part in re.split(r"[:\u00b7|/()\[\]\u2013\u2014]", t):
        words = re.findall(WORD, part)
        rest = [w for w in words[1:] if w.lower() not in small and len(w) > 1 and not w.isupper()]
        if rest and all(w[0].isupper() for w in rest):
            return True
    return False


# ---------------------------------------------------------------- agreed names

RUNTIME_JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime", "edugame.js")
_kit_names = None


def kit_names():
    """The kit's agreed names (KIT_NAMES in edugame.js): {"en": {group: [terms]}, "fr": {term: name}, ...}."""
    global _kit_names
    if _kit_names is None:
        with open(RUNTIME_JS, encoding="utf-8") as f:
            text = f.read()
        start = text.index("/* <names> */") + len("/* <names> */")
        _kit_names = json.loads(text[start:text.index("/* </names> */")], object_pairs_hook=collections.OrderedDict)
    return _kit_names


def name_groups(names):
    """A default language's "_names" as {group: [terms]}: a plain list is the group "Names"."""
    if isinstance(names, list):
        return collections.OrderedDict([("Names", [n for n in names if isinstance(n, str)])])
    if isinstance(names, dict):
        return collections.OrderedDict((g, [n for n in v if isinstance(n, str)]) for g, v in names.items()
                                       if isinstance(v, list))
    return collections.OrderedDict()


def name_map(names):
    """Another language's "_names" as {term: name}: a plain list names things that are the same in English."""
    if isinstance(names, list):
        return collections.OrderedDict((n, n) for n in names if isinstance(n, str))
    if isinstance(names, dict):
        return collections.OrderedDict((k, v) for k, v in names.items() if isinstance(v, str))
    return collections.OrderedDict()


def agreed_names(project, code):
    """{term: its name in this language} for every agreed name the game uses: the kit's, then the game's."""
    default = getattr(project, "language", None) or project.languages[0]
    terms = []
    for groups in (kit_names()["en"], name_groups(project.strings.get(default, {}).get("_names"))):
        for group in name_groups(groups).values():
            terms += [t for t in group if t not in terms]
    kit = kit_names()
    out = collections.OrderedDict((t, t) for t in terms)
    for c in (code.split("-")[0], code):
        out.update((t, n) for t, n in kit.get(c, {}).items() if t in out and isinstance(n, str))
    for c in (code.split("-")[0], code):
        if c != default:
            out.update(name_map(project.strings.get(c, {}).get("_names")))
    return out


def _texts(words):
    for key, value in words.items():
        if key.startswith("_"):
            continue
        for x in (value if isinstance(value, list) else list(value.values()) if isinstance(value, dict) else [value]):
            if isinstance(x, str):
                yield x


def _capitalised_in_sentences(words):
    """Words a lang file capitalises in the middle of its sentences: names ("English", "Africa", "Kolibri")."""
    out = set()
    for text in _texts(words):
        if not re.search(r"[.!?]$", text.strip()):
            continue
        for sentence in re.split(r"[.!?:]\s+", text):
            for w in re.findall(WORD, sentence)[1:]:
                if w[0].isupper() and not w.isupper():
                    out.add(w)
    return out


def title_case_words(project):
    """{language: [keys]}: words that look like Title Case. The kit's style is sentence case for everything players
    see (docs/MAKING_GAMES.md); agreed names ("_names", and the kit's) keep their capitals, and so does the title."""
    out = {}
    for code in project.languages:
        if code.split("-")[0] not in SMALL_WORDS:
            continue                      # the check knows English, French, Spanish and Portuguese
        words = project.strings.get(code, {})
        own = agreed_names(project, code)
        names = set(own) | set(own.values()) | _capitalised_in_sentences(words)
        base = code.split("-")[0]
        if base != code:                  # a regional file (pt-BR) has only some words: its base's names count too
            names |= _capitalised_in_sentences(project.strings.get(base, {}))
        names |= {n[:1].upper() + n[1:] for n in names}   # a name starting a label: "Îles Britanniques : régions"
        names = sorted(names, key=len, reverse=True)
        found = []
        for key, value in words.items():
            if key.startswith("_") or key == "title":
                continue
            texts = value if isinstance(value, list) else list(value.values()) if isinstance(value, dict) else [value]
            if any(isinstance(x, str) and looks_title_case(x, names, code) for x in texts):
                found.append(key)
        if found:
            out[code] = sorted(found)
    return out


# "[Backspace]", "[ShiftL]": a game's own mark for a key it draws (LIT), not a word in the sentence.
BRACKETED = re.compile(r"\[[^\[\]\s][^\[\]]{0,11}\]")


def unagreed_names(project):
    """{language: [(key, term, agreed name)]}: words whose English uses an agreed name the language words another
    way. Only names the language gives differently from English are checked, and only in lang/."""
    out = {}
    english = project.strings.get(project.language, {})
    for code in project.languages:
        if code == project.language or code.split("-")[0] == project.language.split("-")[0]:
            continue
        words = project.strings.get(code, {})
        names = [(t, n) for t, n in agreed_names(project, code).items() if n != t]
        found = []
        for key, value in english.items():
            if key.startswith("_") or key not in words:
                continue
            en = BRACKETED.sub(" ", " ".join(_texts({key: value})))
            mine = " ".join(_texts({key: words[key]})).lower()
            for term, name in names:
                if re.search(r"(?<![^\W\d_])%s(?![^\W\d_])" % re.escape(term), en) and name.lower() not in mine:
                    found.append((key, term, name))
        if found:
            out[code] = found
    return out


KEY_PATTERNS = [
    re.compile(r"""(?:EduGame\.t|EduGame\.lines|\bt)\(\s*["']([A-Za-z0-9_.-]+)["']"""),
    re.compile(r"""data-t=["']([A-Za-z0-9_.-]+)["']"""),
    re.compile(r"""data-t-attr=["']([^"']+)["']"""),
]


def is_library(rel):
    """Someone else's code the game includes (a vendor/ or lib/ folder, a .min.js): never the game's own words.
    FLAME's abcjs has t("continue") in it."""
    parts = rel.replace(os.sep, "/").split("/")
    return any(p in ("vendor", "vendors", "lib", "third_party", "node_modules") for p in parts[:-1]) \
        or rel.endswith((".min.js", "-min.js"))


def used_keys(project):
    """Words the game's code and pages use by name ({key: [files]}). Keys built in code
    (like "mode." + name) can't be found this way."""
    found = {}
    for rel in project.files():
        if not rel.endswith((".js", ".html")) or rel in GENERATED or is_library(rel):
            continue
        with open(os.path.join(project.folder, rel), encoding="utf-8", errors="replace") as f:
            text = f.read()
        for i, pat in enumerate(KEY_PATTERNS):
            for m in pat.finditer(text):
                keys = [pair.split(":")[-1].strip() for pair in m.group(1).split(",")] if i == 2 else [m.group(1)]
                for k in keys:
                    # Not a placeholder like <key> in a comment, nor the start of a key made in code ("finger." + id)
                    if re.match(r"^[A-Za-z0-9_.-]*[A-Za-z0-9]$", k):
                        found.setdefault(k, []).append(rel)
    return found


def unknown_keys(project):
    """{key: [files]}: words the code uses that no lang file has (in the default language)."""
    have = set(project.strings[project.language])
    return {k: sorted(set(v)) for k, v in used_keys(project).items()
            if k not in have and not k.startswith("kit.") and k not in RESERVED_WORDS}
