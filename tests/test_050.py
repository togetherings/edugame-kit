"""0.5.0: the review spreadsheets, colour contrast, script fonts, the symbol font, the About panel's settings,
the menu's groups, and the kit's words."""
import csv
import json
import os
import re

import pytest

from edugame import cli, contrast, fonts, review, project as projects
from tests.helpers import ROOT, copy_game

HELPER = os.path.join(ROOT, "edugame", "runtime", "edugame.js")


def helper_text():
    with open(HELPER, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------- review spreadsheets

def game_with_draft(tmp_path):
    folder = copy_game("scored", tmp_path)
    path = os.path.join(folder, "lang", "fr.json")
    words = json.load(open(path, encoding="utf-8"))
    words["_draft"] = "Made without a native speaker."
    del words["again"]                                   # a word not translated yet
    json.dump(words, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return folder


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def write_csv(path, table):
    with open(path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(table)


def test_review_spreadsheets(tmp_path, capsys):
    folder = game_with_draft(tmp_path)
    p = projects.load(folder)
    assert review.drafts(p) == [("fr", "Made without a native speaker.")]
    out = str(tmp_path / "translations")
    assert review.make(p, out) == [os.path.join(out, "fr.csv")]
    table = read_csv(os.path.join(out, "fr.csv"))
    assert table[0] == review.COLUMNS
    rows = {r[1]: r for r in table[1:]}
    assert rows["title"][2:4] == ["My game", "Mon jeu"]
    assert rows["again"][3] == ""                          # missing: empty Translation, for the reviewer to fill
    assert "Sentence case" not in rows["title"][5]
    assert not any(k.startswith("kit.") for k in rows)     # French has the kit's words already
    assert review.make(p, out, check=True) == []           # up to date
    cli.main(["check", folder])
    assert "lang/fr.json is a draft" in capsys.readouterr().out


def test_kit_words_for_a_language_the_kit_doesnt_have(tmp_path):
    folder = copy_game("saved", tmp_path)
    data = json.load(open(os.path.join(folder, "edugame.json")))
    data["languages"] = ["en", "sw"]
    json.dump(data, open(os.path.join(folder, "edugame.json"), "w"), indent=2)
    json.dump({"_language": {"name": "Kiswahili"}, "title": "Mchezo wangu"},
              open(os.path.join(folder, "lang", "sw.json"), "w"))
    rows = {r[1]: r for r in review.rows(projects.load(folder), "sw")}
    assert rows["kit.options"][2] == "Options" and rows["kit.about"][2] == "About"
    words, langs = review.kit_words()
    assert {"en", "fr", "es", "pt"} <= set(langs) and words["kit.get_title"] == "Download {game}"


def test_applying_a_returned_spreadsheet(tmp_path):
    folder = game_with_draft(tmp_path)
    p = projects.load(folder)
    out = str(tmp_path / "t")
    review.make(p, out)
    table = read_csv(os.path.join(out, "fr.csv"))
    for r in table[1:]:
        if r[1] == "again":
            r[4] = "Rejouer"                               # a suggestion for a missing word
        if r[1] == "best":
            r[4] = "Meilleur : {right} sur {total}"         # {time} dropped: refused
        if r[1] == "title":
            r[3] = "Mon super jeu"                         # the reviewer changed the Translation itself
    back = str(tmp_path / "back.csv")
    with open(back, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(table)
    done, problems = review.apply(p, back)
    assert sorted(k for _, k, _, _ in done) == ["again", "title"]
    assert len(problems) == 1 and "{time}" in problems[0]
    words = json.load(open(os.path.join(folder, "lang", "fr.json"), encoding="utf-8"))
    assert words["again"] == "Rejouer" and words["title"] == "Mon super jeu" and "{time}" in words["best"]
    assert review.apply(projects.load(folder), back)[0] == []      # the same spreadsheet again: nothing more


def test_nested_words_go_back_where_they_were():
    english = {"plural": {"one": "{n} sum", "other": "{n} sums"}, "steps": ["a", "b"]}
    words = {}
    review.put(words, "plural [other]", "{n} additions", english)
    review.put(words, "steps [1]", "deux", english)
    assert words == {"plural": {"other": "{n} additions"}, "steps": ["", "deux"]}
    assert dict(review.flatten(english["plural"], "plural")) == {"plural [one]": "{n} sum", "plural [other]": "{n} sums"}


# ---------------------------------------------------------------- contrast

def test_contrast_notes():
    css = """
    :root { --bg: #ffffff; --text: #222; --faint: #bbbbbb; --line: #eeeeee; }
    :root[data-theme=dark] { --bg: #111111; --text: #eee; --faint: #444; }
    body { background: var(--bg); color: var(--text); }
    .hint { color: var(--faint); }
    button.choice { border: 2px solid var(--line); background: var(--bg); }
    .ok { color: var(--eg-good-text); }
    """
    notes = contrast.check_css(css)
    found = {(n[0], n[1]) for n in notes}
    assert ("light", ".hint") in found and ("dark", ".hint") in found
    assert ("light", "button.choice") in found
    assert ("light", ".ok") not in found and ("light", "body") not in found
    assert round(contrast.ratio((0, 0, 0), (255, 255, 255)), 1) == 21.0


def test_a_dark_rule_for_a_picture_isnt_the_page():
    # LIT: ":root[data-theme=dark] .side-image { background: #fff }" made the dark page white
    css = """
    :root { --bg: #ffffff; --muted: #555555; }
    :root[data-theme=dark] { --bg: #0d1626; --muted: #a3b3ca; }
    body { background: var(--bg); }
    .about { color: var(--muted); }
    :root[data-theme=dark] .side-image { background: #fff; }
    """
    assert not [n for n in contrast.check_css(css) if n[1] == ".about"]


def test_the_starters_and_examples_have_enough_contrast():
    for folder in ("edugame/templates/saved", "edugame/templates/scored", "examples/number-hunt", "examples/memory-match"):
        assert contrast.check_project(projects.load(os.path.join(ROOT, folder))) == [], folder
    menu = open(os.path.join(ROOT, "edugame", "templates", "menu", "menu", "menu.css"), encoding="utf-8").read()
    assert contrast.check_css(menu) == []


# ---------------------------------------------------------------- fonts

def test_script_fonts(tmp_path):
    pytest.importorskip("fontTools")
    noto = os.environ.get("NOTO_FOLDER", "/tmp/noto")
    font = os.path.join(noto, "NotoSansSymbols2-Regular.ttf")
    if not os.path.exists(font):
        pytest.skip("no Noto font to cut (NOTO_FOLDER)")
    folder = copy_game("saved", tmp_path)
    path = os.path.join(folder, "lang", "fr.json")
    words = json.load(open(path, encoding="utf-8"))
    words["title"] = "Mon jeu ★"
    json.dump(words, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    p = projects.load(folder)
    written, chars, lacks = fonts.make(p, font, name="symbols")
    assert chars == ["★"] and written.endswith("symbols.woff2")
    css = open(os.path.join(folder, "fonts", "fonts.css")).read()
    assert '"Game Symbols"' in css and "U+2605" in css
    assert fonts.check(p) == []
    words["title"] += " ☆"
    json.dump(words, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    assert fonts.check(projects.load(folder)) == [("symbols", ["☆"])]
    assert fonts.ranges([0x41, 0x42, 0x43, 0x45]) == "U+0041-0043,U+0045"


def test_the_symbol_font_is_in_the_helper():
    text = helper_text()
    block = text[text.index("// <symbol-fonts>"):text.index("// </symbol-fonts>")]
    ranges = ",".join(re.findall(r'range: "([^"]+)"', block))
    for symbol in "ⓘ⚙⌨✓✗★":
        assert "U+%04X" % ord(symbol) in ranges, symbol
    assert os.path.exists(os.path.join(ROOT, "edugame", "runtime", "OFL.txt"))


# ---------------------------------------------------------------- the About panel, the kit's words

def test_about_settings_reach_the_helper(tmp_path):
    folder = copy_game("scored", tmp_path)
    p = projects.load(folder)
    assert p.config()["about"] == {"license": "MIT", "authors": ["Your name"], "more_games": False}
    data = json.load(open(os.path.join(folder, "edugame.json")))
    data["id"] = "org.togetherings.new-game"
    json.dump(data, open(os.path.join(folder, "edugame.json"), "w"))
    assert projects.load(folder).config()["about"]["more_games"] is True
    data["about"] = {"more_games": False}
    json.dump(data, open(os.path.join(folder, "edugame.json"), "w"))
    assert projects.load(folder).config()["about"]["more_games"] is False


def test_every_kit_word_is_in_every_kit_language():
    text = helper_text()
    block = text[text.index("var KIT_WORDS = {"):text.index("\n  };", text.index("var KIT_WORDS = {"))]
    parts = re.split(r"\n    \"?([\w-]+)\"?: \{", block)[1:]
    keys = {parts[i]: set(re.findall(r'"(kit\.[^"]+)":', parts[i + 1])) for i in range(0, len(parts), 2)}
    # Spanish never had the save-problem panel's words (they fall back to English)
    later = {k for k in keys["en"] if k.startswith("kit.save")}
    for code in ("fr", "es", "pt"):
        assert keys["en"] - keys[code] - (later if code == "es" else set()) == set(), code
    # pt-BR has only the words Brazil says differently: the rest come from pt
    assert keys["pt-BR"] and keys["pt-BR"] <= keys["pt"]
    assert "school" not in block.lower() and "teacher" not in block.lower()


def test_menu_groups_are_checked(tmp_path):
    folder = copy_game("scored", tmp_path)
    data = json.load(open(os.path.join(folder, "edugame.json")))
    data["packages"] = [{"id": "one", "title": "title", "files": ["*"], "config": {"menu": {"group": "nope"}}}]
    data["pages"] = {"menu": {"page": "index.html", "groups": [{"id": "extra", "title": "title"}],
                              "soon": [{"title": "title", "after": "two"}]}}
    json.dump(data, open(os.path.join(folder, "edugame.json"), "w"))
    with pytest.raises(projects.ProjectError) as e:
        projects.load(folder)
    text = " ".join(e.value.problems)
    assert "needs the word menu.nope_heading" in text and '"after": "two" isn\'t a package' in text


# ---------------------------------------------------------------- agreed names

def game_with_names(tmp_path):
    folder = copy_game("scored", tmp_path)
    en_path, fr_path = (os.path.join(folder, "lang", c + ".json") for c in ("en", "fr"))
    en = json.load(open(en_path, encoding="utf-8"))
    en["_names"] = {"Places": ["Sierra Leone", "Ivory Coast", "British Isles"]}
    en["map"] = "Map of Sierra Leone"
    en["map2"] = "Ivory Coast: Choose A Region"
    json.dump(en, open(en_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    fr = json.load(open(fr_path, encoding="utf-8"))
    fr["_names"] = {"Ivory Coast": "Côte d'Ivoire"}
    fr["map"] = "Carte de la Sierra Leone"
    fr["map2"] = "Côte Ivoirienne : Choisir Une Région"
    json.dump(fr, open(fr_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return folder


def test_the_kit_names_keys_and_languages_in_one_list():
    names = projects.kit_names()
    assert "Page Up" in names["en"]["Keys"] and "English" in names["en"]["Languages"]
    assert names["fr"]["Enter"] == "Entrée" and names["es"]["English"] == "inglés"
    # every name another language gives is one of the English terms
    terms = {t for group in names["en"].values() for t in group}
    for code, given in names.items():
        if code != "en":
            assert set(given) <= terms, code


def test_agreed_names_come_from_the_kit_and_the_game(tmp_path):
    p = projects.load(game_with_names(tmp_path))
    fr = projects.agreed_names(p, "fr")
    assert fr["Ivory Coast"] == "Côte d'Ivoire" and fr["Sierra Leone"] == "Sierra Leone"
    assert fr["English"] == "anglais" and fr["Page Up"] == "Page préc."
    assert projects.agreed_names(p, "en")["Ivory Coast"] == "Ivory Coast"


def test_agreed_names_keep_their_capitals_in_each_language(tmp_path):
    p = projects.load(game_with_names(tmp_path))
    found = projects.title_case_words(p)
    assert found.get("en") == ["map2"] and found.get("fr") == ["map2"]   # "Choose A Region", "Choisir Une Région"
    assert not projects.looks_title_case("Carte de la Sierra Leone", ["Sierra Leone"], "fr")
    assert projects.looks_title_case("Choisir Une Carte", [], "fr")
    assert not projects.looks_title_case("Choisir une carte", [], "fr")


def test_a_translation_that_words_a_name_its_own_way_is_noted(tmp_path):
    p = projects.load(game_with_names(tmp_path))
    assert projects.unagreed_names(p) == {"fr": [("map2", "Ivory Coast", "Côte d'Ivoire")]}
    # a name that starts a label takes a capital there: not Title Case
    p.strings["fr"]["_names"]["British Isles"] = "îles Britanniques"
    p.strings["fr"]["isles"] = "Îles Britanniques : régions"
    assert "isles" not in projects.title_case_words(p).get("fr", [])
    # a regional file has only the words that differ: its base language's names count too
    p.strings["fr"]["about_map"] = "La carte du Burkina Faso."
    p.strings["fr-CA"] = {"_language": {"name": "Français (Canada)"}, "board": "Burkina Faso : régions"}
    p.languages = p.languages + ["fr-CA"]
    assert "board" not in projects.title_case_words(p).get("fr-CA", [])
    p.strings["en"]["press"], p.strings["fr"]["press"] = "Press [Backspace] once", "Appuyez une fois sur [Backspace]"
    p.strings["en"]["fix"], p.strings["fr"]["fix"] = "Press Backspace to fix it", "Appuyez sur Backspace"
    assert [f[0] for f in projects.unagreed_names(p)["fr"]] == ["map2", "fix"]


def test_names_in_the_review_spreadsheet_and_back(tmp_path):
    folder = game_with_names(tmp_path)
    p = projects.load(folder)
    rows = {r[1]: r for r in review.rows(p, "fr")}
    assert rows["_names [Ivory Coast]"][2:4] == ["Ivory Coast", "Côte d'Ivoire"]
    assert "Places" in rows["_names [Sierra Leone]"][5]
    assert "_names [Enter]" not in rows                  # the kit has French key names
    out = str(tmp_path / "t")
    review.make(p, out)
    table = read_csv(os.path.join(out, "fr.csv"))
    for r in table[1:]:
        if r[1] == "_names [Sierra Leone]":
            r[4] = "Sierra Léone"
    write_csv(os.path.join(out, "fr.csv"), table)
    done, problems = review.apply(p, os.path.join(out, "fr.csv"))
    assert not problems and [d[1] for d in done] == ["_names [Sierra Leone]"]
    fr = json.load(open(os.path.join(folder, "lang", "fr.json"), encoding="utf-8"))
    assert fr["_names"]["Sierra Leone"] == "Sierra Léone"


def test_names_must_be_groups_or_a_name_for_each(tmp_path):
    assert projects._check_words({"_names": {"Places": ["A"]}}, "en") == []
    assert projects._check_words({"_names": {"A": "B"}}, "fr") == []
    assert projects._check_words({"_names": ["A"]}, "en") == []
    assert projects._check_words({"_names": {"Places": "A", "B": ["C"]}}, "en")


def test_a_menu_group_can_have_any_name():
    # SINGE: packages say "group": "countries", titled by menu.countries_heading
    data = {"packages": [{"id": "france", "config": {"menu": {"group": "countries"}}},
                         {"id": "globe", "config": {"menu": {"group": "physical"}}}],
            "pages": {"menu": {"page": "menu.html", "groups": [{"id": "physical", "title": "menu.globes"}, {"id": "seas"}]}}}
    assert projects.menu_title_words(data) == ["menu.globes", "menu.seas_heading", "menu.countries_heading"]
    problems = []
    projects._check_pages(data, ".", problems)
    assert not [x for x in problems if "group" in x]


def test_libraries_arent_the_games_words(tmp_path):
    # FLAME's vendor/abcjs/abcjs-basic-min.js has t("continue") in it
    folder = copy_game("scored", tmp_path)
    os.makedirs(os.path.join(folder, "vendor", "lib"))
    for rel in ("vendor/lib/thing.js", "music.min.js"):
        with open(os.path.join(folder, rel), "w") as f:
            f.write('var x = t("continue");')
    assert "continue" not in projects.used_keys(projects.load(folder))
    assert projects.is_library("vendor/abcjs/abcjs-basic-min.js") and not projects.is_library("js/game.js")


def test_menu_headings_and_names_are_checked(tmp_path):
    # 0.6.2: pages.menu.headings (the headings' order) and a package's menu "name" (its short name on the menu)
    folder = copy_game("scored", tmp_path)
    data = json.load(open(os.path.join(folder, "edugame.json")))
    data["packages"] = [{"id": "one", "title": "title", "files": ["*"],
                         "config": {"menu": {"heading": "menu.nope", "name": "menu.short", "picture": 3}}}]
    data["pages"] = {"menu": {"page": "index.html", "headings": ["menu.first", "menu.first"]}}
    json.dump(data, open(os.path.join(folder, "edugame.json"), "w"))
    with pytest.raises(projects.ProjectError) as e:
        projects.load(folder)
    text = " ".join(e.value.problems)
    assert "pages.menu.headings must list" in text                      # (menu.first twice)
    assert "one: config.menu.picture must be" in text
    for word in ("menu.first", "menu.nope", "menu.short"):
        assert "needs the word %s" % word in text, text
