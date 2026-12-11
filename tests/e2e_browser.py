"""
Plays the example games in Chromium, the way each platform runs them:

* in the test page as a learning system (SCORM 1.2, like Kolibri Learn and Moodle)
* in the test page as a website (RACHEL, Kiwix: saves in the browser)
* in French, with ?lang=fr, and with the kit's Options panel
* on the Edugame Hub games page (when edugame-hub is installed)
* as a site of pages with a menu (edugame pages with pages.menu), and its standalone copy from a folder

    python -m tests.e2e_browser [--screenshots DIR]

Needs Playwright (pip install playwright; playwright install chromium).
"""
import argparse
import json
import os
import re
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from edugame import build, cli, kolibri_test, project as projects
from tests.helpers import EXAMPLES, TEMPLATES

NUMBER_HUNT = os.path.join(EXAMPLES, "number-hunt")
MEMORY = os.path.join(EXAMPLES, "memory-match")
SAVED = os.path.join(TEMPLATES, "saved")
LESSONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "lessons")


def serve(folder):
    server = cli.make_preview_server(folder, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:%d/" % server.server_address[1]


def binary_search(frame):
    """Plays Number Hunt perfectly; returns the number of guesses."""
    low, high = 1, int(frame.locator("#end-high").inner_text())
    for n in range(1, 20):
        guess = (low + high) // 2
        frame.locator("#guess").fill(str(guess))
        frame.locator("#btn-guess").click()
        frame.locator("#history li").nth(n - 1).wait_for(state="attached")
        hint = frame.locator("#history li").nth(n - 1).get_attribute("class")
        if hint == "correct":
            return n
        if hint == "higher":
            low = guess + 1
        else:
            high = guess - 1
    raise AssertionError("Number Hunt didn't end")


def test_page(page, base, mode, lang=None):
    page.goto(base)
    page.locator("#game").wait_for()
    page.select_option("#mode", mode)
    if lang:
        page.select_option("#lang", lang)
    page.locator("body[data-game=open]").wait_for(state="attached")     # the game the page opened last
    return page.frame_locator("#game")


def cmi(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('edugame-test-scorm:org.togetherings.number-hunt') || '{}')")


def check_scorm(page, base, shots):
    frame = test_page(page, base, "scorm")
    frame.locator("#btn-start").click()
    guesses = binary_search(frame)
    frame.locator("#done:not([hidden])").wait_for()
    assert "That's your best yet." in frame.locator("#done-standing").inner_text()
    assert frame.locator("#btn-exit").is_hidden(), "no way back in a learning system"
    saved = cmi(page)
    record = json.loads(saved["cmi.suspend_data"])
    assert record["_v"] == 1 and record["main"][0] == guesses and record["main"][2] == 1, record
    assert saved["cmi.core.lesson_status"] == "passed", saved  # "passed": Kolibri ignores "completed"
    assert saved["cmi.core.score.raw"] == str(round((20 - guesses) / 19 * 100)), saved  # grade: 1 guess = 100%, 20 = 0%
    assert saved["cmi.core.exit"] == "suspend", saved  # or some systems start afresh next time
    if shots:
        page.screenshot(path=os.path.join(shots, "1-scorm.png"), full_page=True)
    # A save made as the page closes ("leave") reaches the system before LMSFinish ends the session.
    page.evaluate("""() => document.getElementById('game').contentWindow.EduGame.on('leave', function () {
        document.getElementById('game').contentWindow.EduGame.save({ left: 'just now' }); })""")
    # The learning system keeps the save, so the best shows next time.
    page.locator("#reload").click()
    page.frame_locator("#game").locator("#intro-rule:has-text('Your best: %d guesses.')" % guesses).wait_for()
    assert json.loads(cmi(page)["cmi.suspend_data"])["_save"] == {"left": "just now"}, "the leave save arrived" 
    page.locator("#reset").click()
    page.frame_locator("#game").locator("#intro-rule").wait_for()
    assert "Your best" not in page.frame_locator("#game").locator("#intro-rule").inner_text()


def check_french(page, base):
    frame = test_page(page, base, "local", lang="fr")
    frame.locator(".eg-title:has-text('Chasse au nombre')").wait_for()
    assert frame.locator("#btn-start").inner_text() == "Commencer"
    assert frame.locator("html").get_attribute("lang") == "fr"
    assert "Je pense à un nombre de 1 à 100." in frame.locator("#intro-text").inner_text()


def check_local_save(page, base, shots):
    frame = test_page(page, base, "local")
    frame.locator("#question:has-text('What is')").wait_for()
    assert "this browser" in frame.locator("#where").inner_text()
    for level in (2, 3):
        q = frame.locator("#question").inner_text()  # What is a + b?
        a, b = [int(x) for x in q.replace("What is ", "").rstrip("?").split(" + ")]
        frame.locator("#answers button", has_text=str(a + b)).first.click()
        frame.locator("#level:has-text('Level %d of 5')" % level).wait_for()
    if shots:
        page.screenshot(path=os.path.join(shots, "2-local.png"), full_page=True)
    page.locator("#reload").click()
    page.frame_locator("#game").locator("#level:has-text('Level 3 of 5')").wait_for()
    # Translations: the same game in French.
    page.select_option("#lang", "fr")
    page.frame_locator("#game").locator("#level:has-text('Niveau 3 sur 5')").wait_for()


# A learning system's SCORM connection, put on the test page by hand after the game opened (some systems are slow).
LATE_API = """() => { const store = {}; window.lateStore = store;
  window.API = { LMSInitialize: () => 'true', LMSFinish: () => 'true', LMSCommit: () => 'true',
    LMSGetValue: n => store[n] || '', LMSSetValue: (n, v) => { store[n] = String(v); return 'true'; },
    LMSGetLastError: () => '0', LMSGetErrorString: () => '', LMSGetDiagnostic: () => '' }; }"""


def check_late_scorm(page, base):
    """A shared computer: what another learner left in this browser never reaches a learner whose learning
    system's connection turned up late. Only what this learner played while it was late goes across."""
    key = "edugame:org.example.my-game"
    frame = test_page(page, base, "local")
    frame.locator("#question:has-text('What is')").wait_for()
    page.evaluate("k => localStorage.removeItem(k)", key)
    page.locator("#reload").click()
    frame = page.frame_locator("#game")
    frame.locator("#level:has-text('Level 1 of 5')").wait_for()
    answer_sum(frame)                                   # the learner before
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()
    before = page.evaluate("k => localStorage.getItem(k)", key)
    assert before and "_save" in before, before
    # The next learner: the game opens on what this browser kept, then the connection turns up.
    page.locator("#reload").click()
    frame = page.frame_locator("#game")
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()
    page.evaluate(LATE_API)
    page.wait_for_function("() => window.lateStore['cmi.core.lesson_status'] === 'incomplete'", timeout=15000)
    page.wait_for_timeout(500)
    assert "cmi.suspend_data" not in page.evaluate("() => window.lateStore"), "another learner's save was copied"
    # Again, but this learner plays before the connection turns up: their play goes across.
    page.locator("#reload").click()
    frame = page.frame_locator("#game")
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()
    answer_sum(frame)
    frame.locator("#level:has-text('Level 3 of 5')").wait_for()
    page.wait_for_function("([k, b]) => localStorage.getItem(k) !== b", arg=[key, before])
    mine = json.loads(page.evaluate("k => localStorage.getItem(k)", key))
    page.evaluate(LATE_API)
    page.wait_for_function("() => !!window.lateStore['cmi.suspend_data']", timeout=15000)
    sent = json.loads(page.evaluate("() => window.lateStore['cmi.suspend_data']"))
    assert sent["_save"] == mine["_save"], (sent, mine)
    page.evaluate("() => { delete window.API; }")
    page.evaluate("k => localStorage.removeItem(k)", key)


def answer_sum(frame):
    q = frame.locator("#question").inner_text()  # What is a + b?
    a, b = [int(x) for x in q.replace("What is ", "").rstrip("?").split(" + ")]
    frame.locator("#answers button", has_text=str(a + b)).first.click()


def saved_cmi(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('edugame-test-scorm:org.example.my-game') || '{}')")


def check_save_problem(page, base, shots):
    """A save the helper can't read is never written over: the learner chooses."""
    frame = test_page(page, base, "scorm")
    page.locator("#reset").click()
    frame = page.frame_locator("#game")
    frame.locator("#question:has-text('What is')").wait_for()
    answer_sum(frame)
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()

    # Damaged: the helper asks, the game starts afresh, and nothing is saved over it.
    page.locator("#damage").click()
    damaged = saved_cmi(page)["cmi.suspend_data"]
    frame.locator(".eg-problem:has-text('Start over')").wait_for()
    if shots:
        page.screenshot(path=os.path.join(shots, "3-save-problem.png"), full_page=True)
    frame.locator(".eg-problem button:has-text('Play without saving')").click()
    assert frame.locator(".eg-problem").count() == 0
    frame.locator("#level:has-text('Level 1 of 5')").wait_for()
    answer_sum(frame)
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()
    page.wait_for_timeout(300)
    assert saved_cmi(page)["cmi.suspend_data"] == damaged, "a damaged save was written over"
    problem = page.frame_locator("#game").locator("html").evaluate(
        "() => EduGame.ready().then(function (i) { return i.saveProblem; })")
    assert problem == "unreadable", problem

    # Start over: saving begins again.
    page.locator("#reload").click()
    frame.locator(".eg-problem button:has-text('Start over')").click()
    frame.locator("#question:has-text('What is')").wait_for()
    answer_sum(frame)
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()
    page.wait_for_timeout(300)
    assert json.loads(saved_cmi(page)["cmi.suspend_data"])["_save"] == {"level": 2}

    # From a newer version of the game: kept, with no way to start over.
    newer = json.dumps({"_v": 99, "_save": {"level": 4}})
    page.evaluate("(t) => API.LMSSetValue('cmi.suspend_data', t)", newer)
    page.locator("#reload").click()
    frame.locator(".eg-problem:has-text('newer version')").wait_for()
    assert frame.locator(".eg-problem button:has-text('Start over')").count() == 0
    frame.locator(".eg-problem button").click()
    answer_sum(frame)
    page.wait_for_timeout(300)
    assert saved_cmi(page)["cmi.suspend_data"] == newer, "a save from a newer version was written over"
    page.locator("#reset").click()


def check_options(browser, base, shots):
    """The kit's Options panel: the theme shows at once, Back puts it back, the language changes on Apply."""
    page = browser.new_page(viewport={"width": 1000, "height": 760}, color_scheme="light")
    frame = test_page(page, base, "scorm")
    html = frame.locator("html")
    frame.locator(".eg-header .eg-title:has-text('Memory Match')").wait_for()
    assert html.get_attribute("data-theme") == "light"
    frame.locator(".eg-options-button").click()
    card = frame.locator(".eg-card")
    card.wait_for()
    assert card.locator("label[lang=fr]").inner_text().strip() == "Français"
    assert card.locator("legend", has_text="Wrong cards stay face up").count() == 1  # the game's own option
    card.locator("input[name=eg-theme][value=dark]").check()
    assert html.get_attribute("data-theme") == "dark"                     # shown straight away
    card.locator("input[name=eg-text-size][value=largest]").check()
    assert html.evaluate("h => h.style.fontSize") == "137.5%"              # text size: shown straight away too
    page.keyboard.press("Escape")
    assert html.get_attribute("data-theme") == "light" and card.count() == 0  # Back puts it back
    assert html.evaluate("h => h.style.fontSize") == ""
    # About (ⓘ): the game, its version and licence, and togetherings' other games, written out (no links in a zip)
    about = frame.locator(".eg-about-button")
    assert about.get_attribute("aria-label") == "About"
    about.click()
    panel = frame.locator(".eg-about .eg-card")
    panel.wait_for()
    assert panel.locator("h2").inner_text() == "About Memory Match"
    assert "Version " in panel.inner_text() and "License: MIT" in panel.inner_text()
    assert panel.locator(".eg-games li").count() >= 5 and panel.locator(".eg-games a").count() == 0
    assert "togetherings.github.io/lit/" in panel.locator(".eg-games").inner_text()
    assert "Memory Match" not in panel.locator(".eg-games").inner_text()
    if shots:
        page.screenshot(path=os.path.join(shots, "6-about.png"))
    page.keyboard.press("Escape")
    assert panel.is_hidden() and frame.locator(":focus").get_attribute("class") == "eg-about-button"
    assert frame.locator(".eg-about").count() == 0, "a closed About leaves the page"
    assert frame.locator("body").evaluate("() => EduGame.keyName('Enter') + '|' + EduGame.keyName('PageUp')") == "Enter|Page Up"
    frame.locator(".eg-options-button").click()
    card.locator("input[name=eg-theme][value=dark]").check()
    card.locator("label[lang=fr]").click()
    assert frame.locator(".eg-title").inner_text() == "Memory Match"      # the language waits for Apply
    if shots:
        page.screenshot(path=os.path.join(shots, "6-options.png"))
    page.keyboard.press("Enter")                                          # Enter on a choice (Français, clicked) applies
    frame.locator(".eg-title:has-text('Paires de cartes')").wait_for()
    frame.locator(".eg-options-button[aria-label='Options']").wait_for()     # (the same word in French)
    assert frame.locator(".eg-options-button").inner_text().strip() == "\u2699"   # a symbol only
    frame.locator("[data-t=again]:has-text('Rejouer')").wait_for(state="attached")
    assert html.get_attribute("lang") == "fr" and html.get_attribute("data-theme") == "dark"
    assert frame.locator("body").evaluate("() => EduGame.keyName('Enter') + '|' + EduGame.keyName(' ')") == "Entrée|Espace"
    assert frame.locator("body").evaluate("() => EduGame.name('English') + '|' + EduGame.name('Kolibri')") == "anglais|Kolibri"
    assert frame.locator(".eg-options-button").get_attribute("title") == "Options"
    assert frame.locator(".eg-about-button").get_attribute("aria-label") == "À propos"
    # The language is kept with the learner's save (here, the learning system's), the theme on this device.
    record = json.loads(page.evaluate(
        "() => JSON.parse(localStorage.getItem('edugame-test-scorm:org.togetherings.memory-match'))['cmi.suspend_data']"))
    assert record["_lang"] == "fr", record
    page.locator("#reload").click()
    page.frame_locator("#game").locator("html[lang=fr][data-theme=dark]").wait_for()
    # On a phone the header still fits.
    page.set_viewport_size({"width": 390, "height": 800})
    assert page.frame_locator("#game").locator("body").evaluate("b => b.scrollWidth <= b.clientWidth + 1")
    page.locator("#reset").click()
    page.frame_locator("#game").locator("html[lang=en][data-theme=light]").wait_for()
    page.close()


def lessons_cmi(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('edugame-test-scorm:org.example.lessons-test') || '{}')")


def finish_lesson(frame, board, acc, wpm, passed=True):
    frame.locator("#board").select_option(board)
    frame.locator("#acc").fill(str(acc))
    frame.locator("#wpm").fill(str(wpm))
    before = frame.locator("#out").inner_text()
    frame.locator("#passed" if passed else "#failed").click()
    frame.locator("#out").filter(has_not_text=before).wait_for()  # the result changed
    return json.loads(frame.locator("#out").inner_text())


def check_lessons(page, base):
    """Two scores (both higher is better), a board for each lesson, only passed rounds kept; Kolibri gets no score."""
    frame = test_page(page, base, "scorm")
    frame.locator("#out:has-text('ready')").wait_for()
    assert finish_lesson(frame, "l1", 90, 20)["kept"] == {"acc": 90, "wpm": 20, "plays": 1}
    assert finish_lesson(frame, "l1", 95, 15)["newBest"] is True           # higher accuracy wins, even slower
    assert finish_lesson(frame, "l1", 95, 10)["kept"] == {"acc": 95, "wpm": 15, "plays": 3}  # same accuracy: faster stays
    assert finish_lesson(frame, "l2", 99, 50, passed=False)["kept"] is None  # not passed: not a result
    saved = lessons_cmi(page)
    record = json.loads(saved["cmi.suspend_data"])
    assert record["l1"] == [95, 15, 3] and "l2" not in record, record
    assert saved["cmi.core.lesson_status"] == "passed", saved   # never "completed" (Kolibri ignores it)
    assert saved["cmi.core.score.raw"] == "90", saved            # (95 - 50) / (100 - 50): a learning system's grade
    # In Kolibri, no score is sent: Kolibri would read it as how much is done.
    page.locator("#as-kolibri").check()
    page.locator("#reset").click()            # a new learner, in Kolibri (deleting the save starts the game again)
    # Kolibri answers "" for a status not set yet: opening the game must still mark it "incomplete".
    page.wait_for_function("() => (JSON.parse(localStorage.getItem('edugame-test-scorm:org.example.lessons-test') || '{}')"
                           "['cmi.core.lesson_status']) === 'incomplete'", timeout=5000)
    frame = page.frame_locator("#game")
    frame.locator("#out:has-text('ready')").wait_for()
    finish_lesson(frame, "l1", 80, 30)
    saved = lessons_cmi(page)
    assert "cmi.core.score.raw" not in saved and saved["cmi.core.lesson_status"] == "passed", saved
    assert json.loads(saved["cmi.suspend_data"])["l1"] == [80, 30, 1]
    page.locator("#as-kolibri").uncheck()


def check_pages_counting(browser, shots):
    """The GitHub Pages site counts page views and rounds with GoatCounter (stubbed here: no network)."""
    import functools
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    from edugame import pages

    site = tempfile.mkdtemp(prefix="edugame-site-")
    pages.build_pages(projects.load(NUMBER_HUNT), site, goatcounter="example", repo="togetherings/edugame-kit")
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    handler = functools.partial(Quiet, directory=site)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % server.server_address[1]
    try:
        page = browser.new_page(viewport={"width": 1000, "height": 760})
        # Instead of GoatCounter's script, a stand-in that remembers what it was asked to count.
        page.route("**/gc.zgo.at/count.js", lambda route: route.fulfill(
            content_type="text/javascript",
            body="window.counted = []; window.goatcounter = { count: function (v) { window.counted.push(v); } };"))
        page.goto(base)
        page.locator("a.play").wait_for()
        if shots:
            page.screenshot(path=os.path.join(shots, "5-github-pages.png"), full_page=True)
        page.locator("a.play").click()
        page.locator("#btn-start").click()
        binary_search(page)
        page.locator("#done:not([hidden])").wait_for()
        page.wait_for_function("window.counted && window.counted.length >= 2")
        paths = page.evaluate("window.counted.map(function (c) { return c.path + (c.event ? ' (event)' : ''); })")
        assert paths == ["/play/round-started (event)", "/play/round-finished (event)"], paths
        page.close()
    finally:
        server.shutdown()


def check_site(browser, shots):
    """A game with packages and a menu: each page at its own address, Options going to the other language's page,
    the header's link back to the menu, and the standalone copy opened from a folder (file://)."""
    import functools
    import shutil
    import zipfile
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    from edugame import pages
    from tests.test_site import with_menu

    work = tempfile.mkdtemp(prefix="edugame-site-")
    p = projects.load(with_menu(__import__("pathlib").Path(work)))
    pages.build_pages(p, os.path.join(work, "root", "game"))

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(work, "root")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/game/" % server.server_address[1]
    errors = []
    try:
        context = browser.new_context(locale="fr-FR", viewport={"width": 900, "height": 700})
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base)                                         # the visitor's language: French
        page.wait_for_url("**/game/fr/")
        page.locator("a.pkg").first.wait_for()
        assert page.locator("a.pkg").all_inner_texts() == ["Leçon un", "Leçon deux"]
        assert page.locator(".eg-menu-link").count() == 0      # no link to the menu on the menu
        page.locator("a.pkg").nth(1).click()
        page.wait_for_url("**/game/fr/lesson-02/")
        assert page.title() == "Leçon deux"
        # About is about the whole game, not the package: "À propos de <the game>"
        page.locator(".eg-about-button").click()
        title = page.locator(".eg-about .eg-card h2").inner_text()
        assert title == "À propos de " + page.evaluate("EduGame.t('title')") and "Leçon deux" not in title, title
        page.keyboard.press("Escape")
        page.locator(".eg-options-button").click()             # English has no lesson 2: its menu
        page.locator("input[name=eg-language][value=en]").check()
        page.locator(".eg-actions .eg-primary").click()
        page.wait_for_url("**/game/en/")
        page.locator("a.pkg").first.click()
        page.wait_for_url("**/game/en/lesson-01/")
        if shots:
            page.screenshot(path=os.path.join(shots, "6-site-page.png"))
        page.locator(".eg-options-button").click()             # French has lesson 1: the same lesson
        page.locator("input[name=eg-language][value=fr]").check()
        page.locator(".eg-actions .eg-primary").click()
        page.wait_for_url("**/game/fr/lesson-01/")
        page.locator(".eg-menu-link").click()
        page.wait_for_url("**/game/fr/")
        page.goto(base + "play/lesson-01/?lang=en")            # an old address, with an old link's language
        page.wait_for_url("**/game/en/lesson-01/")
        page.goto(base)                                        # the last choice in Options comes first
        page.wait_for_url("**/game/fr/")
        context.close()

        # The standalone copy, from a folder: one page, every page at a #address.
        folder = os.path.join(work, "standalone")
        zipfile.ZipFile(pages.standalone_zip(p, work)).extractall(folder)
        context = browser.new_context(locale="en-US")
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("file://" + os.path.join(folder, "index.html"))
        page.locator("a.pkg").first.wait_for()
        assert page.url.endswith("#en"), page.url
        page.locator("a.pkg").first.click()
        expect(page).to_have_url(re.compile("#en/lesson-01$"))
        expect(page).to_have_title("Lesson one")
        page.locator(".eg-menu-link").wait_for()
        page.locator(".eg-options-button").click()
        page.locator("input[name=eg-language][value=fr]").check()
        page.locator(".eg-actions .eg-primary").click()
        expect(page).to_have_url(re.compile("#fr/lesson-01$"))     # the page loads again, in French
        expect(page).to_have_title("Leçon un")
        page.locator("html[lang=fr] .eg-menu-link").wait_for()
        page.locator(".eg-menu-link").click()
        page.locator("a.pkg >> nth=1").wait_for()
        context.close()
        assert not errors, errors
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)


def check_menu_order(browser):
    """The starter menu's headings in pages.menu.headings' order (not edugame.json's), a package's short name
    ("name"), and a picture that can't load left out (0.6.2)."""
    import functools
    import shutil
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    from edugame import cli, pages
    from tests.test_languages import packaged

    work = tempfile.mkdtemp(prefix="edugame-order-")
    folder = packaged(__import__("pathlib").Path(work))
    with open(os.path.join(folder, "edugame.json"), encoding="utf-8") as f:
        data = json.load(f)
    data["packages"][0]["config"]["menu"] = {"heading": "menu.later"}
    data["packages"][1].setdefault("config", {})["menu"] = {"heading": "menu.sooner", "name": "menu.short",
                                                             "picture": "missing.svg"}
    data.setdefault("pages", {})["menu"] = {"page": "menu.html", "files": ["menu/*"],
                                            "headings": ["menu.sooner", "menu.later"]}
    with open(os.path.join(folder, "edugame.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    for code, words in (("en", {"menu.sooner": "Sooner", "menu.later": "Later", "menu.short": "Two"}),
                        ("fr", {"menu.sooner": "Avant", "menu.later": "Après", "menu.short": "Deux"})):
        path = os.path.join(folder, "lang", code + ".json")
        with open(path, encoding="utf-8") as f:
            all_words = json.load(f)
        all_words.update(words)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(all_words, f, ensure_ascii=False, indent=2)
    cli.main(["menu", folder])
    pages.build_pages(projects.load(folder), os.path.join(work, "root", "game"))

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(work, "root")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        context = browser.new_context(locale="fr-FR")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("http://127.0.0.1:%d/game/fr/" % server.server_address[1])
        page.locator(".eg-menu-item").first.wait_for()
        heads = page.eval_on_selector_all(".eg-menu-heading", "hs => hs.map(h => h.textContent)")
        assert heads == ["Avant", "Après"], heads                       # pages.menu.headings' order
        names = page.eval_on_selector_all(".eg-menu-name", "ns => ns.map(n => n.firstChild.textContent.trim())")
        assert names == ["Deux", "Leçon un"], names                     # the short name; then lesson 1
        page.wait_for_function("document.querySelector('.eg-menu-picture img').style.display === 'none'")
        assert page.eval_on_selector_all(".eg-menu-item", "bs => bs.map(b => b.getAttribute('data-number'))") == [None, "1"]
        assert "next" in page.locator(".eg-menu-item").nth(1).get_attribute("class")
        assert not errors, errors
        context.close()
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)


def check_starter_menu(browser, shots):
    """edugame menu's starter menu on a site: the packages as buttons, "Download {game}" with the release link,
    a package marked done once its page calls EduGame.complete(), and a review (the whole row, ★, not counted) with
    each card numbered from 1."""
    import functools
    import shutil
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    from edugame import cli, pages, testing
    from tests.test_languages import packaged

    work = tempfile.mkdtemp(prefix="edugame-starter-")
    folder = packaged(__import__("pathlib").Path(work))
    # The second package in a card of its own: a group with any name, titled by menu.<group>_heading
    with open(os.path.join(folder, "edugame.json"), encoding="utf-8") as f:
        data = json.load(f)
    data["packages"][1].setdefault("config", {})["menu"] = {"group": "more"}
    # A review after the first lesson, in the first card; each card numbered from 1
    data["packages"].append({"id": "review", "title": "package.review", "files": ["lessons/01/*"],
                             "config": {"lesson": "01", "menu": {"review": True}}})
    data.setdefault("pages", {})["menu"] = {"page": "menu.html", "files": ["menu/*"], "numbers": "card"}
    with open(os.path.join(folder, "edugame.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    for code, title in (("en", "More lessons"), ("fr", "D'autres leçons")):
        path = os.path.join(folder, "lang", code + ".json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                words = json.load(f)
            words["menu.more_heading"] = title
            words["package.review"] = "Review" if code == "en" else "Révision"
            with open(path, "w", encoding="utf-8") as f:
                json.dump(words, f, ensure_ascii=False, indent=2)
    cli.main(["menu", folder])
    pages.build_pages(projects.load(folder), os.path.join(work, "root", "game"), repo="owner/game")

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def end_headers(self):                  # the site is built again below: never the old files from the cache
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(work, "root")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/game/" % server.server_address[1]
    errors = []
    try:
        context = browser.new_context(locale="fr-FR", viewport={"width": 900, "height": 900})
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        warnings = []
        page.on("console", lambda m: m.type in ("warning", "error") and warnings.append(m.text))
        page.goto(base)
        page.wait_for_url("**/game/fr/")
        items = page.locator(".eg-menu-item")
        items.first.wait_for()
        assert items.count() == 3 and "next" in items.first.get_attribute("class")
        assert page.locator("#egMenuDone").inner_text() == "0 sur 1 terminées"         # the review isn't counted
        marks = page.eval_on_selector_all(".eg-menu-mark", "ms => ms.map(m => m.textContent)")
        assert marks == ["1", "★", "1"], marks                     # lesson 1, the review; the second card's lesson 1
        review = page.locator("li[data-review]")
        assert review.get_attribute("class") == "wide"
        first, rev = items.first.bounding_box(), review.bounding_box()
        assert rev["y"] > first["y"] + first["height"] - 1, "a row of its own, below the lesson, even beside a gap"
        assert rev["width"] > first["width"] * 1.8, "the whole row"
        assert page.locator(".eg-menu-card h2").nth(1).inner_text() == "D'autres leçons"
        # The text starts at the top of its button; the circle sits in the middle
        box = items.first.bounding_box()
        mark = items.first.locator(".eg-menu-mark").bounding_box()
        text = items.first.locator(".eg-menu-text").bounding_box()
        assert abs((mark["y"] + mark["height"] / 2) - (box["y"] + box["height"] / 2)) < 2
        assert text["y"] - box["y"] < 14
        get = page.locator("[data-eg=get]")
        assert get.locator("h2").inner_text().startswith("Télécharger ")
        assert get.locator("a").first.get_attribute("href") == "https://github.com/owner/game/releases/latest"
        assert "my-game-standalone-0.1.0.zip" in get.inner_text() and "sans Kolibri" in get.inner_text()
        items.first.click()
        page.wait_for_url("**/game/fr/lesson-01/")
        page.wait_for_function("window.EduGame && EduGame.site()")
        page.evaluate("EduGame.complete()")
        page.wait_for_timeout(300)
        page.goto(base + "fr/")
        page.locator(".eg-menu-item.done").wait_for()
        assert page.locator("#egMenuDone").inner_text() == "1 sur 1 terminées"
        assert "next" not in items.nth(1).get_attribute("class")    # the review comes after lesson 2 in edugame.json
        assert "next" in items.nth(2).get_attribute("class")
        numbers = page.eval_on_selector_all(".eg-menu-item", "bs => bs.map(b => b.getAttribute('data-number'))")
        assert numbers == ["1", None, "1"], numbers                     # each card's own number keys
        if shots:
            page.screenshot(path=os.path.join(shots, "7-starter-menu.png"), full_page=True)
        # Keys (EduGame.arrowNav): from nowhere an arrow goes to "Next"; Home and End; 1 in the card you're in
        focused = lambda: page.evaluate("document.activeElement.className")
        page.keyboard.press("ArrowDown")
        assert "next" in focused(), focused()
        page.keyboard.press("Home")
        assert "done" in focused(), focused()
        page.keyboard.press("End")
        assert "next" in focused(), focused()
        # EduGame.say and EduGame.dialog
        page.evaluate("EduGame.say('Bonjour')")
        page.wait_for_function("document.querySelector('.eg-say[aria-live=polite]').textContent === 'Bonjour'")
        # EduGame.prompt: the line waiting goes first, in one breath; urgent drops polite lines and interrupts; the
        # prompt describes the control the keys go to
        page.evaluate("""() => {
            window.q = document.createElement('p'); q.textContent = 'Trouve le  Ghana'; document.body.appendChild(q);
            window.box = document.createElement('input'); box.setAttribute('aria-describedby', 'other'); document.body.appendChild(box);
            EduGame.say('Juste.');
            EduGame.prompt(q, { controls: box, urgent: true });
        }""")
        page.wait_for_function("document.querySelector('.eg-say[aria-live=assertive]').textContent === 'Juste. Trouve le Ghana'")
        page.wait_for_timeout(100)
        assert page.evaluate("document.querySelector('.eg-say[aria-live=polite]').textContent") == ""
        assert page.evaluate("box.getAttribute('aria-describedby')") == "other " + page.evaluate("q.id")
        page.evaluate("EduGame.say('Faux.'); EduGame.prompt(null, { text: 'Encore' })")
        page.wait_for_function("document.querySelector('.eg-say[aria-live=polite]').textContent === 'Faux. Encore'")
        page.evaluate("q.remove(); box.remove()")
        # EduGame.arrowNav: 0 presses the button numbered 10
        page.evaluate("""() => {
            const box = document.createElement('div'); box.id = 'ten'; document.body.appendChild(box);
            box.innerHTML = '<button data-number="9">9</button><button data-number="10">10</button>';
            box.lastChild.onclick = () => { window.ten = true; };
            EduGame.arrowNav(box, 'button', { numbers: true });
        }""")
        page.keyboard.press("Numpad0")
        assert page.evaluate("window.ten") is True
        page.evaluate("document.getElementById('ten').remove()")
        page.evaluate("""() => {
            const back = document.createElement('div'); back.id = 'dlg'; back.hidden = true;
            back.innerHTML = '<div id="dlgCard"><button id="a">A</button><button id="b">B</button></div>';
            document.body.appendChild(back);
            window.dlg = EduGame.dialog(back, { card: document.getElementById('dlgCard'), close: document.getElementById('b') });
        }""")
        page.evaluate("dlg.open()")
        assert page.evaluate("document.activeElement.id") == "a"
        assert page.get_attribute("#dlgCard", "role") == "dialog"
        page.keyboard.press("Tab")
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.id") == "a"                 # Tab stays inside
        page.keyboard.press("ArrowRight")                                       # arrowNav leaves a dialog alone
        assert page.evaluate("document.activeElement.id") == "a"
        page.keyboard.press("Escape")
        assert page.evaluate("dlg.isOpen()") is False and page.evaluate("document.getElementById('dlg').hidden")
        assert "next" in focused(), focused()                                   # the keyboard goes back
        # EduGame.addKeys: a ⌨ button beside Options, the list of keys (? and /), keys the kit runs, the hint
        page.evaluate("""() => {
            window.ran = 0;
            EduGame.addKeys({ id: 'menu', title: 'kit.menu', hint: 'kit.menu_next', keys: [
                { keys: ['Tab'], label: 'kit.menu', does: 'kit.menu_heading' },
                { keys: ['x', 'X'], label: 'kit.apply', does: 'kit.back', run: () => { window.ran++; } },
                { keys: ['0'], label: 'kit.language', does: 'kit.appearance', run: () => { window.ran += 10; } },
                { help: true },
                { keys: ['q'], label: 'kit.theme_dark', does: 'kit.theme_light', when: () => false } ] });
            EduGame.addKeys({ id: 'other', title: 'kit.options', when: () => window.otherOn, keys: [
                { keys: ['k'], label: 'kit.theme_auto', does: 'kit.theme_auto_hint' } ] });
        }""")
        assert page.locator(".eg-header .eg-buttons .eg-keys-button + .eg-about-button + .eg-options-button").count() == 1
        assert page.get_attribute(".eg-keys-button", "aria-label") == "Touches du clavier"
        rows = testing.check_keys_list(page)
        assert rows == [("Menu", None), ("← / → / ↑ / ↓", "Aller à la leçon la plus proche dans ce sens"),     # the menu's
                        ("Début / Fin", "La première ou la dernière leçon"),                                 # own keys
                        ("1", "Ouvrir la leçon qui porte ce numéro, dans ce groupe"),
                        ("Menu", None), ("Menu", "Leçons"), ("Appliquer", "Retour"), ("Langue", "Apparence"),
                        ("? /", "Cette liste")], rows
        page.evaluate("window.otherOn = true")
        rows = testing.check_keys_list(page, keys=("?",))
        assert rows[0] == ("Menu", None) and rows[-2:] == [("Options", None), ("Auto", "(suit le réglage clair ou sombre de cet appareil)")], rows
        page.keyboard.press("X")
        page.keyboard.press("Digit0")                                           # the 0 key by its place (AZERTY: à)
        assert page.evaluate("window.ran") == 11
        assert page.locator(".eg-key-hint").inner_text() == "Suivante"         # the first key showed the hint
        testing.check_panel(page, lambda: page.click(".eg-keys-button"), ".eg-keys", opener=".eg-keys-button")
        # Closed panels leave the page, and EduGame.panelOpen says whether one shows (or an event came from one)
        page.evaluate("EduGame.openKeys()")
        assert page.evaluate("EduGame.panelOpen()") is True
        page.evaluate("EduGame.closeKeys()")
        assert page.evaluate("document.querySelectorAll('.eg-overlay').length") == 0          # (the test's own dialog stays, hidden)
        assert page.evaluate("EduGame.panelOpen()") is False
        assert page.evaluate("""() => {
            const d = document.createElement('div'); d.setAttribute('role', 'dialog');
            const b = document.createElement('button'); d.appendChild(b); document.body.appendChild(d);
            let inside = null, outside = null;
            const look = e => { if (e.target === b) inside = EduGame.panelOpen(e); else outside = EduGame.panelOpen(e); };
            document.addEventListener('click', look);
            b.click(); document.body.click();
            document.removeEventListener('click', look); d.remove();
            return [inside, outside];
        }""") == [True, False]
        # A key in two parts at once: a warning (which testing.watch fails on), and EduGame.keyConflicts lists it
        assert not testing.key_conflicts(page) and not warnings, warnings
        page.evaluate("EduGame.addKeys({ id: 'clash', keys: [{ keys: ['1'], label: 'kit.menu', does: 'kit.back', run: () => {} },"
                      " { keys: ['/'], label: 'kit.menu', does: 'kit.back' }, { keys: ['Home'], label: 'kit.menu' }] })")
        clashes = testing.key_conflicts(page)
        assert {"key": "1", "parts": ["eg-menu", "clash"]} in clashes and {"key": "/", "parts": ["kit", "clash"]} in clashes, clashes
        assert not [c for c in clashes if c["key"] == "Home"], clashes        # neither runs it: the game routes it
        assert any('"1" is in "eg-menu" and "clash"' in w for w in warnings), warnings
        warnings.clear()
        page.keyboard.press("Digit1")             # numbers per card: the focus isn't in the menu, so the card with Next
        page.wait_for_url("**/game/fr/lesson-02/")
        page.wait_for_function("window.EduGame && EduGame.site()")
        page.evaluate("EduGame.complete()")
        page.wait_for_timeout(300)
        page.goto(base + "fr/")
        page.locator(".eg-menu-item.done >> nth=1").wait_for()
        assert "next" in items.nth(1).get_attribute("class")    # the review: the first not done after the last done
        items.nth(2).focus()                                    # in the second card, 1 is its lesson, not the first card's
        page.keyboard.press("Digit1")
        page.wait_for_url("**/game/fr/lesson-02/")
        # "number_keys": false: no number keys
        with open(os.path.join(folder, "edugame.json"), encoding="utf-8") as f:
            data = json.load(f)
        # and "mark_keys": true: the review's own mark R is its key, in either case
        data["pages"]["menu"].update(number_keys=False, mark_keys=True)
        data["packages"][2]["config"]["menu"]["mark"] = "R"
        with open(os.path.join(folder, "edugame.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        pages.build_pages(projects.load(folder), os.path.join(work, "root", "game"), repo="owner/game")
        page.goto(base + "fr/")
        items.first.wait_for()
        page.keyboard.press("Digit1")
        page.wait_for_timeout(500)
        assert page.url.endswith("/game/fr/"), page.url
        marks = page.eval_on_selector_all(".eg-menu-mark", "ms => ms.map(m => m.textContent)")
        assert marks == ["✓", "R", "✓"], marks
        rows = testing.check_keys_list(page)
        assert ("R", "Ouvrir la leçon qui porte cette lettre ou ce signe") in rows and not [r for r in rows if r[0] == "1"], rows
        page.keyboard.press("r")
        page.wait_for_url("**/game/fr/review/")
        context.close()
        assert not errors, errors
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)


def check_edugame_hub(browser, shots):
    """The same games on the Edugame Hub games page, through the plugin's SDK."""
    try:
        from edugame_hub import devserver, registry
    except ImportError:
        print("skip Edugame Hub games page (edugame-hub isn't installed)")
        return
    from http.server import ThreadingHTTPServer

    games = tempfile.mkdtemp(prefix="edugame-kg-")
    for folder in (NUMBER_HUNT, SAVED, LESSONS):
        p = projects.load(folder)
        build.build_folder(p, os.path.join(games, p.slug))
    os.environ["KOLIBRI_HOME"] = tempfile.mkdtemp(prefix="edugame-kolibri-")
    os.environ["EDUGAME_HUB_PATH"] = games
    os.environ["EDUGAME_HUB_DEV_QUIET"] = "1"
    registry.discover(refresh=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), devserver.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % server.server_address[1]
    try:
        page = browser.new_page(viewport={"width": 1100, "height": 860})
        page.goto(base + "?as=amina#/play/g-org.togetherings.number-hunt")
        frame = page.frame_locator("iframe.game-frame")
        frame.locator("#intro-rule:has-text('Your first attempt is the one that counts')").wait_for()
        # The games page shows the title already: the kit's header has only the Options button.
        frame.locator(".eg-header.eg-no-title .eg-options-button").wait_for()
        assert frame.locator(".eg-title").is_hidden()
        frame.locator("#btn-start").click()
        guesses = binary_search(frame)
        frame.locator("#done-standing:has-text('number 1 of 1')").wait_for()
        assert frame.locator("#board tbody tr").count() == 1
        assert frame.locator("#btn-exit").is_visible()
        if shots:
            page.screenshot(path=os.path.join(shots, "3-edugame-hub.png"), full_page=True)
        page.goto(base + "?as=amina#/board/g-org.togetherings.number-hunt")
        page.locator(".scores, table").first.wait_for()
        assert str(guesses) in page.locator("body").inner_text()
        # A Saved Game keeps its save in the learner's account.
        page.goto(base + "?as=amina#/play/g-org.example.my-game")
        frame = page.frame_locator("iframe.game-frame")
        frame.locator("#where:has-text('your account')").wait_for()
        q = frame.locator("#question").inner_text()
        a, b = [int(x) for x in q.replace("What is ", "").rstrip("?").split(" + ")]
        # Wait until the plugin has the save before leaving the page (on a slow machine it can still be on its way).
        with page.expect_response(lambda r: r.url.endswith("/state") and r.request.method == "POST"):
            frame.locator("#answers button", has_text=str(a + b)).first.click()
        frame.locator("#level:has-text('Level 2 of 5')").wait_for()
        page.goto(base + "?as=ben#/")
        page.goto(base + "?as=amina#/play/g-org.example.my-game")
        page.frame_locator("iframe.game-frame").locator("#level:has-text('Level 2 of 5')").wait_for()
        # Two scores and lessons: the plugin ranks them and has a board for each lesson, and a total.
        page.goto(base + "?as=amina#/play/g-org.example.lessons-test")
        frame = page.frame_locator("iframe.game-frame")
        frame.locator("#out:has-text('edugame-hub')").wait_for()
        finish_lesson(frame, "l1", 90, 20)
        finish_lesson(frame, "l2", 95, 30)
        finish_lesson(frame, "l2", 99, 50, passed=False)  # not passed: no result
        page.goto(base + "?as=amina#/board/g-org.example.lessons-test/b/l2")
        page.locator(".panel.board tbody tr").first.wait_for()
        row = page.locator(".panel.board tbody tr").first.inner_text()
        assert "95%" in row and "30 wpm" in row, row
        assert page.locator(".board-link").all_inner_texts() == ["All lessons", "Lesson 1", "Lesson 2"]
        page.locator(".board-link", has_text="All lessons").click()
        page.locator(".panel.board h2:has-text('All lessons')").wait_for()
        total = page.locator(".panel.board tbody tr").first.inner_text()
        assert "92.5%" in total and "Amina" in total, total  # (90 + 95) / 2
        if shots:
            page.screenshot(path=os.path.join(shots, "4-edugame-hub-lessons.png"), full_page=True)
        page.close()
    finally:
        server.shutdown()


def check_play_steps(browser, folder, shots):
    """The play steps edugame kolibri-test uses (tests/kolibri_play.py) work, here in the
    test page as a learning system, so they're right before a real Kolibri runs them."""
    steps = kolibri_test.load_play(os.path.join(folder, kolibri_test.PLAY_FILE))
    server, base = serve(folder)
    page = browser.new_page(viewport={"width": 1200, "height": 860})
    report = kolibri_test.Report()
    game = kolibri_test.Game(page, report, shots, {})
    game.where = "test-page"
    try:
        test_page(page, base, "scorm")
        for visit, step in ((1, steps.first_visit), (2, steps.came_back)):
            if visit == 2:
                page.locator("#reload").click()
                page.wait_for_timeout(500)
            game.visit = visit
            game.frame = kolibri_test.find_game(page, timeout=20)
            assert game.frame is not None and game.frame != page.main_frame
            assert kolibri_test.helper_state(game.frame)["platform"] == "scorm"
            step(game)
        assert not report.failures, "%s: %s" % (folder, report.failures)
        assert game.expect_complete
    finally:
        page.close()
        server.shutdown()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots")
    args = parser.parse_args()
    shots = args.screenshots
    if shots:
        os.makedirs(shots, exist_ok=True)
    hunt, hunt_url = serve(NUMBER_HUNT)
    saved, saved_url = serve(SAVED)
    lessons, lessons_url = serve(LESSONS)
    memory, memory_url = serve(MEMORY)
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1200, "height": 860})
            page.on("pageerror", lambda e: errors.append("page: %s" % e))
            page.on("console", lambda m: m.type == "error" and errors.append("console: %s" % m.text))
            check_scorm(page, hunt_url, shots)
            check_french(page, hunt_url)
            check_local_save(page, saved_url, shots)
            check_late_scorm(page, saved_url)
            check_save_problem(page, saved_url, shots)
            check_lessons(page, lessons_url)
            check_options(browser, memory_url, shots)
            # Phone width: the test page and the games fit.
            phone = browser.new_page(viewport={"width": 390, "height": 800}, is_mobile=True)
            test_page(phone, hunt_url, "scorm").locator("#btn-start").wait_for()
            assert phone.evaluate("document.documentElement.scrollWidth") <= 390
            phone.close()
            for folder in (SAVED, os.path.join(TEMPLATES, "scored"), NUMBER_HUNT):
                check_play_steps(browser, folder, None)
            check_pages_counting(browser, shots)
            check_site(browser, shots)
            check_starter_menu(browser, shots)
            check_menu_order(browser)
            check_edugame_hub(browser, shots)
            browser.close()
    finally:
        hunt.shutdown()
        saved.shutdown()
        lessons.shutdown()
        memory.shutdown()
    if errors:
        print("\n".join(errors))
        sys.exit("Browser errors (see above).")
    print("Edugame browser test passed.")


if __name__ == "__main__":
    main()
