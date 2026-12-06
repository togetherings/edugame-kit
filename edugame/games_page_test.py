"""Plays a game on the Kolibri Games games page, as a learner, with the same play steps as
`edugame kolibri-test` (the game's tests/kolibri_play.py):

    edugame games-page-test my-game [--package ID] [--screenshots DIR]

It builds the game's zip (the first package's, for a game with packages), puts it where the plugin's
preview server (kolibri_games.devserver) finds games, and plays it twice as one learner:

1. first_visit(game): the helper must use the plugin (platform "kolibri-games"). For a Scored Game whose
   play steps finish a round (game.expect_complete = True), the learner must then be on a scoreboard.
2. came_back(game): the save came back from the learner's account.

Needs Playwright with Chromium, and the plugin: pip install "kolibri-games @ git+https://github.com/togetherings/kolibri-games".
The games page is a website for many learners, so the game must also work without a SCORM connection
(the helper takes care of that) and without its own title (the page shows it).
"""
import os
import shutil
import sys
import tempfile
import threading
import time

from . import build, project as projects
from .kolibri_test import PLAY_FILE, Game, Report, find_game, load_play

LEARNER = "amina"        # one of the preview server's pretend learners


def helper_platform(frame, timeout=15):
    """The platform the save helper chose, once it's ready."""
    end = time.time() + timeout
    while time.time() < end:
        try:
            return frame.evaluate("() => EduGame.ready().then(function (i) { return i.platform; })")
        except Exception:
            time.sleep(0.5)
    return None


def on_a_board(page, base, key):
    """True when the learner has a row on one of the game's scoreboards."""
    page.goto(base + "?as=%s#/board/%s" % (LEARNER, key))
    rows = ".panel.board tbody tr"
    try:
        page.locator(".panel.board").first.wait_for(timeout=15000)
    except Exception:
        return False
    if page.locator(rows).count():
        return True
    for i in range(page.locator(".board-link").count()):
        page.locator(".board-link").nth(i).click()
        page.wait_for_timeout(500)
        if page.locator(rows).count():
            return True
    return False


def run(folder, play_file=None, package=None, shots="games-page-screenshots"):
    try:
        from kolibri_games import devserver, registry
    except ImportError:
        sys.exit('This needs Kolibri Games: pip install "kolibri-games @ git+https://github.com/togetherings/kolibri-games"')
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("This needs Playwright: pip install playwright && python -m playwright install chromium")
    from http.server import ThreadingHTTPServer

    try:
        game = projects.load(folder)
        pkg = package or (game.packages()[0]["id"] if game.packages() else None)
        variant = game.variant(pkg) if pkg else game
    except projects.ProjectError as e:
        sys.exit("%s can't be built yet:\n  - %s" % (folder, "\n  - ".join(e.problems)))
    play_steps = load_play(play_file or os.path.join(folder, PLAY_FILE))
    print("Playing %s on the Kolibri Games games page%s%s." % (
        game.title, " as package %s" % pkg if pkg else "",
        " with its play steps" if play_steps else " (no play steps)"), flush=True)
    if shots:
        os.makedirs(shots, exist_ok=True)

    work = tempfile.mkdtemp(prefix="edugame-games-page-")
    games = os.path.join(work, "games")
    build.build_folder(variant, os.path.join(games, game.slug))
    os.environ["KOLIBRI_HOME"] = os.path.join(work, "kolibri-home")
    os.environ["KOLIBRI_GAMES_PATH"] = games
    os.environ["KOLIBRI_GAMES_DEV_QUIET"] = "1"
    registry.discover(refresh=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), devserver.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % server.server_address[1]
    key = "g-" + game.id

    report = Report()
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 860})
            page.on("pageerror", lambda e: errors.append(str(e)))
            g = Game(page, report, shots, {})
            g.package = pkg
            g.where = "games-page"
            for visit, step in ((1, "first_visit"), (2, "came_back")):
                g.visit = visit
                page.goto(base + "?as=%s#/play/%s" % (LEARNER, key))
                g.frame = find_game(page, timeout=30)
                if not report.check(g.frame is not None, "visit %d: the game opened on the games page" % visit):
                    break
                platform = helper_platform(g.frame)
                report.check(platform == "kolibri-games",
                             "visit %d: the save helper uses the games page (%s)" % (visit, platform))
                if play_steps and hasattr(play_steps, step):
                    getattr(play_steps, step)(g)
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(1500)        # the last save reaches the plugin
                g.shot("played" if visit == 1 else "came-back")
                if visit == 1 and game.type == "scored" and g.expect_complete:
                    report.check(on_a_board(page, base, key), "the learner is on a scoreboard after a finished round")
                    if shots:
                        page.screenshot(path=os.path.join(shots, "%sscoreboard.png" % (pkg + "-" if pkg else "")))
            report.check(not errors, "no errors on the page: %s" % errors)
            browser.close()
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)
    print()
    if report.failures:
        print("%d check(s) failed on the games page:" % len(report.failures))
        for f in report.failures:
            print("  - " + f)
        return 1
    print("Played on the games page: everything worked.")
    return 0
