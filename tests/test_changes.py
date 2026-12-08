"""What a pull request changed (edugame/changes.py): documents only, which packages, parts of the packages;
and the starter files and checks that go with it."""
import json
import os
import re

import pytest

from edugame import changes, cli, kolibri_test, project as projects
from tests.helpers import ROOT, copy_game
from tests.test_languages import packaged


def test_documents_only():
    assert changes.docs_only(["README.md", "docs/HELPER.md", "CHANGELOG.md", "LICENSE"])
    assert changes.docs_only(["game/README.md"])                   # *.md anywhere
    assert not changes.docs_only(["README.md", "game.js"])
    assert not changes.docs_only([])                               # nothing changed: run everything
    assert not changes.docs_only(["notes.md"], patterns=[])        # skip-for "" never skips


def test_the_changes_command_prints_a_github_output(tmp_path, capsys):
    files = tmp_path / "changed.txt"
    files.write_text("README.md\ndocs/a.md\n")
    cli.main(["changes", "--files", str(files)])
    assert capsys.readouterr().out.strip() == "game=false"
    files.write_text("README.md\ngame.js\n")
    cli.main(["changes", "--files", str(files)])
    assert capsys.readouterr().out.strip() == "game=true"
    files.write_text("README.md\n")
    cli.main(["changes", "--files", str(files), "--skip-for", ""])
    assert capsys.readouterr().out.strip() == "game=true"


def test_which_packages_a_change_touches(tmp_path, monkeypatch):
    folder = packaged(tmp_path)
    monkeypatch.chdir(folder)                     # paths are from the top of the repository: here, the game
    p = projects.load(folder)
    assert changes.changed_packages(p, ["lessons/02/fr.json"]) == ["lesson-02"]
    assert changes.changed_packages(p, ["lessons/01/en.json", "lessons/02/fr.json"]) == ["lesson-01", "lesson-02"]
    assert changes.changed_packages(p, ["lessons/01/en.json", "README.md", "tests/e2e_browser.py"]) == ["lesson-01"]
    assert changes.changed_packages(p, ["README.md"]) == []
    for shared in ("game.js", "lang/en.json", "edugame.json", "tests/kolibri_play.py", ".github/workflows/build.yml"):
        assert changes.changed_packages(p, ["lessons/01/en.json", shared]) is None, shared
    # A deleted file still counts by its path.
    assert changes.changed_packages(p, ["lessons/02/gone.json"]) == ["lesson-02"]


def test_a_game_in_a_folder_of_its_repository(tmp_path, monkeypatch):
    folder = packaged(tmp_path)                   # tmp_path/my-game... as "game/" in a repository at tmp_path
    monkeypatch.chdir(str(tmp_path))
    p = projects.load(folder)
    rel = os.path.relpath(folder, str(tmp_path)).replace(os.sep, "/")
    assert changes.changed_packages(p, [rel + "/lessons/01/en.json", "tools/make_maps.py"]) == ["lesson-01"]
    assert changes.changed_packages(p, [rel + "/game.js"]) is None


def test_choosing_packages_to_play(tmp_path, monkeypatch):
    folder = packaged(tmp_path)
    monkeypatch.chdir(folder)
    p = projects.load(folder)
    ids = lambda chosen: [i for _, i in chosen[0]]
    assert ids(kolibri_test.choose_packages(p)) == ["lesson-01", "lesson-02"]
    assert ids(kolibri_test.choose_packages(p, changed=["lessons/02/fr.json"])) == ["lesson-02"]
    assert ids(kolibri_test.choose_packages(p, "1", changed=["game.js"])) == ["lesson-01"]      # shared: as usual
    assert ids(kolibri_test.choose_packages(p, changed=["README.md"])) == ["lesson-01"]        # nothing: the first
    assert ids(kolibri_test.choose_packages(p, part="2/2")) == ["lesson-02"]
    assert ids(kolibri_test.choose_packages(p, part="3/3")) == []
    with pytest.raises(ValueError):
        kolibri_test.choose_packages(p, part="3/2")


def test_parts():
    assert changes.shard(range(7), "1/3") == [0, 3, 6]
    assert changes.shard(range(7), "3/3") == [2, 5]
    assert changes.shard([1, 2], "") == [1, 2]


def test_title_case_is_noticed_and_names_are_not():
    look = projects.looks_title_case
    assert look("Play Again") and look("Choose Your Level") and look("Play: Sierra Leone")
    assert not look("Play again") and not look("Next level") and not look("You got {n} right.")
    assert not look("1 to 4: Choose · Tab: Move") and not look("Lesson 3: E and I") and not look("OK")
    assert not look("Play: Sierra Leone", ["Sierra Leone"])


def test_key_names_are_names():
    # SINGE's list of keys: "Tab or Arrows", "Enter or Space", "Home, End", "+ Page Up"
    words = {"title": "Game", "k1": "Tab or Arrows", "k2": "Enter or Space", "k3": "Home, End", "k4": "+ Page Up",
             "k5": "Tab, Shift+Tab", "k6": "Play Again"}

    class P:
        languages = ["en"]
        strings = {"en": words}
    assert projects.title_case_words(P) == {"en": ["k6"]}


def test_check_mentions_title_case(tmp_path, capsys):
    folder = copy_game("scored", tmp_path)
    path = os.path.join(folder, "lang", "en.json")
    words = json.load(open(path, encoding="utf-8"))
    words["again"] = "Play Again"
    words["level.to_10"] = "Sums in English"                       # a language's name is a name
    json.dump(words, open(path, "w", encoding="utf-8"))
    assert projects.title_case_words(projects.load(folder)) == {"en": ["again"]}
    cli.main(["check", folder])
    assert "Title Case" in capsys.readouterr().out


def test_the_starters_words_are_in_sentence_case():
    for kind in ("saved", "scored"):
        assert projects.title_case_words(projects.load(os.path.join(ROOT, "edugame", "templates", kind))) == {}


def test_new_games_get_the_repository_files(tmp_path):
    folder = str(tmp_path / "clock-game")
    cli.main(["new", folder, "--type", "scored", "--github", "--repo", "someone/clock-game"])
    for name in ("README.md", "CHANGELOG.md", "CLAUDE.md", ".gitignore", "LICENSE", "tests/e2e_browser.py"):
        assert os.path.isfile(os.path.join(folder, name)), name
    readme = open(os.path.join(folder, "README.md"), encoding="utf-8").read()
    assert "[Play it](https://someone.github.io/clock-game/)" in readme.split("\n")[2]
    assert "releases/latest" in readme and "protect-main.json" in readme and "{{" not in readme
    assert open(os.path.join(folder, "CHANGELOG.md")).read().startswith("# Changelog\n\n## 0.1.0\n")
    # The licence: MIT in edugame.json and in LICENSE, with the year and the authors.
    assert projects.load(folder).license == "MIT"
    licence = open(os.path.join(folder, "LICENSE"), encoding="utf-8").read()
    assert licence.startswith("MIT License\n\nCopyright (c) 20") and "Your name" in licence and "{{" not in licence
    # None of them is in the zip.
    files = projects.load(folder).files()
    assert files and not [f for f in files if f.endswith(".md") or f.startswith("tests/")]
    assert "LICENSE" in files                     # MIT's notice goes with every copy


def test_the_starter_workflow_runs_once_per_change():
    build = open(os.path.join(ROOT, "edugame", "templates", "github", "build.yml"), encoding="utf-8").read()
    assert re.search(r"^  push:\n    branches: \[main\]", build, re.M)     # not on every branch as well
    assert "cancel-in-progress" in build and "games-page: true" in build and "browser-tests:" in build


def test_the_game_workflow_skips_slow_jobs_for_documents():
    game = open(os.path.join(ROOT, ".github", "workflows", "game.yml"), encoding="utf-8").read()
    assert "edugame changes" in game and "--only-changed" in game and "--part" in game
    for job in ("browser", "kolibri", "games-page"):
        block = game.split("\n  %s:\n" % job)[1].split("\n\n  ")[0]
        assert "needs: changes" in block and "needs.changes.outputs.game == 'true'" in block, job
        assert "timeout-minutes:" in block, job
    assert "edugame games-page-test" in game


def test_the_test_page_says_when_the_game_is_open():
    page = open(os.path.join(ROOT, "edugame", "runtime", "test.html"), encoding="utf-8").read()
    assert 'state("open")' in page and 'state("closing")' in page
