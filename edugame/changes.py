"""What a pull request changed, so a game's checks only do the work that change needs.

    edugame changes FOLDER --files changed.txt      prints game=true or game=false (for GITHUB_OUTPUT)

* **Documents only** (README, CHANGELOG, docs/, LICENSE ...): nothing a learner gets has changed, so the
  game's workflow skips its slow jobs (Browser, Real Kolibri, Games page). Build still runs.
* **Some packages only** (a map, a lesson): `edugame kolibri-test --only-changed changed.txt` plays just
  those packages. Anything shared (the game's code, its words, edugame.json, the play steps, the
  workflows, which name the kit's version) means every package it would usually play.

Paths are as `git diff --name-only` gives them: from the top of the repository.
"""
import fnmatch
import os

# Files that never reach learners. A game can name its own list (game.yml's "skip-for" input).
DOCS = ("*.md", "docs/*", "LICENSE", "LICENSE.*", "NOTICE", "NOTICE.*", ".github/dependabot.yml")

PLAY_FILE = "tests/kolibri_play.py"


def matches(path, patterns):
    return any(fnmatch.fnmatchcase(path, p) for p in patterns)


def read_list(path):
    """The changed files listed in a file, one per line ("-" for none)."""
    if not path or path == "-":
        return []
    with open(path, encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def docs_only(paths, patterns=DOCS):
    """True when every changed file is a document (and something changed)."""
    return bool(paths) and all(matches(p, patterns) for p in paths)


def in_folder(path, folder, root=None):
    """`path` (from the top of the repository) as a path inside the game's folder, or None if it's outside."""
    root = os.path.abspath(root or os.getcwd())
    rel_folder = os.path.relpath(os.path.abspath(folder), root).replace(os.sep, "/")
    if rel_folder in (".", ""):
        return path
    if path.startswith(rel_folder + "/"):
        return path[len(rel_folder) + 1:]
    return None


def changed_packages(project, paths, root=None, play_file=PLAY_FILE):
    """Which of a game's packages a change touches.

    Returns None when the change is shared (code, words, settings, play steps, workflows): every package
    may play differently, so play the ones you usually would. Otherwise returns the ids of the packages whose
    own files changed (a list, maybe empty when nothing a package ships changed)."""
    data = project.data
    package_files = data.get("package_files", [])
    excluded = data.get("exclude", [])
    touched = []
    for path in paths:
        if path.startswith(".github/"):
            return None                   # the workflows name the kit's version: everything can change
        rel = in_folder(path, project.folder, root)
        if rel is None:
            continue                      # outside the game's folder
        if rel == play_file:
            return None
        if matches(rel, excluded) or matches(rel, DOCS) or rel.startswith("tests/"):
            continue                      # never in a zip
        if package_files and matches(rel, package_files):
            for pkg in project.packages():
                if matches(rel, pkg.get("files", [])) and pkg["id"] not in touched:
                    touched.append(pkg["id"])
            continue
        return None                       # shared by every package
    return touched


def shard(items, which):
    """Part of a list for one of several parallel jobs: which = "2/3" gives the second of three parts
    (every third item, from the second). "" or None gives the whole list."""
    if not which:
        return list(items)
    try:
        i, n = [int(x) for x in str(which).split("/")]
    except ValueError:
        raise ValueError('A shard is like "2/3" (the second of three parts), not %r.' % (which,))
    if not 1 <= i <= n:
        raise ValueError('A shard is like "2/3" (the second of three parts), not %r.' % (which,))
    return list(items)[i - 1::n]
