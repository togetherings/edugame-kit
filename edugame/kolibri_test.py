"""
edugame kolibri-test: play a game in a real Kolibri, the way learners get it.

    pip install kolibri playwright && python -m playwright install chromium
    edugame kolibri-test my-game

What it does (in a throwaway Kolibri, in a temporary folder, so it never touches a Kolibri you use):

1. Builds the game's zip, sets up Kolibri with a learner, and adds the zip to a channel as an
   HTML5 app, as importing a channel from Kolibri Studio would. A game with packages (one zip
   per lesson, map or level pack) gets a channel for each package's zip, and steps 2-6 run for
   each in turn: every package (--packages all, the default), the first few (--packages 1, 3 ...),
   or one (--package ID).
2. Starts Kolibri, signs in as the learner and opens the game in Learn.
3. First visit: the save helper must reach Kolibri's SCORM connection. Then the game's own play
   steps run, if it has them (tests/kolibri_play.py, below).
4. The learner leaves. What Kolibri recorded is checked: the save fits SCORM 1.2, the status
   is "incomplete" or "passed" (never a score), and the resource is done if the play steps
   said it should be.
5. Second visit: the game must get back exactly the save Kolibri kept. Then the play steps'
   came_back() runs, to check the game carries on where the learner left off.
6. Third visit, after cutting the save in half (as a damaged save would be): the helper must
   say it can't read it, and nothing may write over it.

Play steps. Without them the test still checks the game opens, connects and reports nothing
wrong; with them it checks saving and coming back. tests/kolibri_play.py in the game folder
(never put in the zip) can define:

    def first_visit(game):      # play a little, so the game saves (and maybe completes)
        game.click("#start")
        game.expect_complete = True        # check Kolibri counts the resource as done
    def came_back(game):        # check the game carried on
        game.check("Level 2" in game.text("#level"), "back on level 2")

`game` has: page and frame (Playwright), visit (1 or 2), package (the package's id, or None for a
game without packages), data (a dict kept between visits, one for each package),
js(expression), wait_for(expression), click(selector), fill(selector, text), text(selector),
press(*keys), hold(key, ms), check(condition, what), shot(name), expect_complete, and where: "kolibri" here,
"games-page" when `edugame games-page-test` plays the same steps on the Kolibri Games games page (which
counts some games' attempts its own way), "test-page" in a game's own tests on the kit's test page.

Standard library only, apart from Playwright (imported when this runs). Kolibri runs as its own
command; setup_channel.py in edugame/kolibri/ runs inside it (kolibri manage shell) before Kolibri starts.
While Kolibri is running, what it recorded is read and damaged straight in its database (sqlite3): a
second Kolibri process (kolibri manage shell) culls the process cache Kolibri shares with it as it starts,
and after a dozen of those the running Kolibri found its cache "malformed" and answered with errors (500).
"""
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

from . import build, changes, project as projects

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "kolibri")
PLAY_FILE = "tests/kolibri_play.py"      # project.files() never puts it in the zip
LEARNER, PASSWORD = "learner", "learner123"


class Failed(Exception):
    pass


class Report:
    def __init__(self):
        self.failures = []
        self.package = None        # the package being played, for games with packages

    def check(self, cond, what):
        print(("ok   " if cond else "FAIL ") + what, flush=True)
        if not cond:
            self.failures.append("%s: %s" % (self.package, what) if self.package else what)
        return bool(cond)

    def note(self, what):
        print("       " + what, flush=True)


# ------------------------------------------------------------------ Kolibri

class Kolibri:
    """A throwaway Kolibri, run with the `kolibri` command."""

    def __init__(self, home, port):
        self.home = home
        self.port = port
        self.base = "http://127.0.0.1:%d/" % port
        self.env = dict(os.environ, KOLIBRI_HOME=home, KOLIBRI_RUN_MODE=os.environ.get("KOLIBRI_RUN_MODE", "edugame-test"))
        self.started = False

    def run(self, *args, **kw):
        out = subprocess.run(["kolibri"] + list(args), env=self.env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, universal_newlines=True, **kw)
        if out.returncode != 0:
            print(out.stdout[-3000:])
            raise Failed("kolibri %s failed (exit %d)" % (" ".join(args[:2]), out.returncode))
        return out.stdout

    def shell(self, script, **env):
        """Run one of edugame/kolibri/*.py inside Kolibri; returns its EDUGAME_RESULT line as data."""
        saved = self.env
        self.env = dict(self.env, **env)
        try:
            out = self.run("manage", "shell", "-c", "exec(open(%r).read())" % os.path.join(SCRIPTS, script))
        finally:
            self.env = saved
        for line in out.splitlines():
            if line.startswith("EDUGAME_RESULT "):
                return json.loads(line[len("EDUGAME_RESULT "):])
        print(out[-3000:])
        raise Failed("%s gave no result" % script)

    def set_up(self):
        print("Setting up Kolibri in %s ..." % self.home, flush=True)
        self.run("manage", "migrate")
        self.run("manage", "provisiondevice", "--facility", "Test School", "--preset", "formal",
                 "--superusername", "admin", "--superuserpassword", "admin123", "--language_id", "en", "--noinput")

    def add(self, zip_path, title):
        """The zip in a channel of its own (and the learner, the first time)."""
        return self.shell("setup_channel.py", EDUGAME_ZIP=os.path.abspath(zip_path), EDUGAME_TITLE=title,
                          EDUGAME_LEARNER=LEARNER, EDUGAME_PASSWORD=PASSWORD)

    def start(self):
        self.run("start", "--port", str(self.port))
        self.started = True
        for _ in range(90):
            try:
                urllib.request.urlopen(self.base, timeout=5)
                return
            except Exception:
                time.sleep(2)
        raise Failed("Kolibri didn't start on %s" % self.base)

    def stop(self):
        if self.started:
            subprocess.run(["kolibri", "stop"], env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.started = False

    def record(self, channel):
        return read_record(os.path.join(self.home, "db.sqlite3"), LEARNER, channel["content_id"])

    def damage(self, channel):
        return damage_record(os.path.join(self.home, "db.sqlite3"), LEARNER, channel["content_id"])


# ----------------------------------------------------------- what Kolibri recorded, in its database
# Kolibri's HTML5 viewer keeps what a game sends through SCORM in the learner's ContentSummaryLog
# (extra_fields.contentState.SCORM.cmi). These read and change it with sqlite3, without starting Kolibri.

def _summary_log(db, username, content_id):
    return db.execute(
        "SELECT l.id, l.progress, l.time_spent, l.extra_fields FROM logger_contentsummarylog l"
        " JOIN kolibriauth_facilityuser u ON u.id = l.user_id WHERE u.username = ? AND l.content_id = ?",
        (username, content_id.replace("-", ""))).fetchone()


def _cmi(extra):
    return (((extra or {}).get("contentState") or {}).get("SCORM") or {}).get("cmi") or {}


def read_record(db_path, username, content_id):
    """What Kolibri recorded about a learner and a resource: found, progress, time_spent, status, exit,
    score_raw and suspend_data."""
    db = sqlite3.connect(db_path, timeout=30)
    try:
        row = _summary_log(db, username, content_id)
    finally:
        db.close()
    out = {"found": row is not None}
    if row is not None:
        cmi = _cmi(json.loads(row[3] or "{}"))
        core = cmi.get("core") or {}
        out.update({"progress": row[1], "time_spent": row[2], "status": core.get("lesson_status"),
                    "exit": core.get("exit"), "score_raw": (core.get("score") or {}).get("raw"),
                    "suspend_data": cmi.get("suspend_data") or ""})
    return out


def damage_record(db_path, username, content_id):
    """Cuts the learner's SCORM suspend_data in half, as a save cut off on its way would be. Returns what
    it is now."""
    db = sqlite3.connect(db_path, timeout=30)
    try:
        row = _summary_log(db, username, content_id)
        if row is None:
            raise Failed("no record of the learner to damage")
        extra = json.loads(row[3] or "{}") or {}
        cmi = extra.setdefault("contentState", {}).setdefault("SCORM", {}).setdefault("cmi", {})
        text = cmi.get("suspend_data") or ""
        cmi["suspend_data"] = text[: max(1, len(text) // 2)]
        db.execute("UPDATE logger_contentsummarylog SET extra_fields = ?, _morango_dirty_bit = 1 WHERE id = ?",
                   (json.dumps(extra), row[0]))
        db.commit()
    finally:
        db.close()
    return cmi["suspend_data"]


# ----------------------------------------------------------- the game in Learn

class Game:
    """What a game's play steps get (see the top of this file)."""

    def __init__(self, page, report, shots, data):
        self.page = page
        self.frame = None
        self.visit = 0
        self.data = data
        self.package = None        # the package's id, for a game with packages
        self.where = "kolibri"     # "kolibri" (Learn), "games-page" (edugame games-page-test) or "test-page"
        self.expect_complete = False
        self._report = report
        self._shots = shots

    def js(self, expression):
        return self.frame.evaluate(expression)

    def wait_for(self, expression, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.frame.evaluate(expression):
                    return True
            except Exception:
                pass
            time.sleep(0.3)
        return False

    def click(self, selector="canvas, body"):
        self.frame.locator(selector).first.click()

    def fill(self, selector, text):
        self.frame.locator(selector).first.fill(str(text))

    def text(self, selector):
        return self.frame.locator(selector).first.inner_text()

    def press(self, *keys):
        for k in keys:
            self.page.keyboard.press(k)
            self.page.wait_for_timeout(150)

    def hold(self, key, ms):
        self.page.keyboard.down(key)
        self.page.wait_for_timeout(ms)
        self.page.keyboard.up(key)

    def check(self, cond, what):
        return self._report.check(cond, what)

    def shot(self, name):
        if self._shots:
            prefix = self.package + "-" if self.package else ""
            self.page.screenshot(path=os.path.join(self._shots, "%s%d-%s.png" % (prefix, self.visit, name)))


def load_play(path):
    if not path or not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location("edugame_kolibri_play", path)
    module = importlib.util.module_from_spec(spec)
    was, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # no __pycache__ in the game's folder
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = was
    return module


def same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def sign_in(page, base, facility):
    """Through Kolibri's sign-in API (what its sign-in page calls), which changes less than the page."""
    page.goto(base + "en/")
    page.wait_for_load_state("networkidle")
    csrf = next((c["value"] for c in page.context.cookies() if c["name"] in ("kolibri_csrftoken", "csrftoken")), "")
    r = page.request.post(base + "api/auth/session/", headers={"X-CSRFToken": csrf, "Referer": base},
                          data={"username": LEARNER, "password": PASSWORD, "facility": facility})
    return r.ok


def find_game(page, timeout=90):
    """The frame the game runs in (inside Kolibri's sandbox frame, on another port)."""
    end = time.time() + timeout
    while time.time() < end:
        for f in page.frames:
            try:
                if f.evaluate("typeof EduGame !== 'undefined' && typeof EduGame.ready === 'function'"):
                    return f
            except Exception:
                pass
        time.sleep(1)
    return None


def describe_frames(page, report):
    for f in page.frames:
        try:
            d = f.evaluate("""() => ({title: document.title, EduGame: typeof EduGame, API: typeof window.API,
                frames: document.querySelectorAll('iframe').length, body: (document.body ? document.body.innerText : '').slice(0, 200)})""")
        except Exception as e:
            d = "can't read it: %s" % str(e).splitlines()[0]
        report.note("frame %s: %s" % (f.url, d))


def helper_state(frame, timeout=15):
    """What the save helper says: {platform, save}. Waits while it's still looking for SCORM."""
    end = time.time() + timeout
    state = None
    while time.time() < end:
        state = frame.evaluate("() => EduGame.ready().then(function (i) { return {platform: i.platform, save: i.save, problem: i.saveProblem || null}; })")
        if state["platform"] == "scorm":
            break
        time.sleep(1)
    return state


def open_game(page, base, channel, report, visit):
    page.goto(base + "en/learn/#/topics/c/" + channel["node_id"])
    frame = find_game(page)
    if not report.check(frame is not None, "visit %d: the game opened in Learn" % visit):
        describe_frames(page, report)
        return None, None
    state = helper_state(frame)
    report.check(state["platform"] == "scorm",
                 "visit %d: the save helper uses Kolibri's SCORM connection (%s)" % (visit, state["platform"]))
    return frame, state


def play(kolibri, channel, play_steps, report, shots, package=None):
    from playwright.sync_api import sync_playwright  # only needed here

    errors = []
    data = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: r.status >= 400 and "/content/" in r.url and report.note("HTTP %s %s" % (r.status, r.url)))
        game = Game(page, report, shots, data)
        game.package = package
        try:
            if not report.check(sign_in(page, kolibri.base, channel["facility"]), "signed in as a learner"):
                return

            # ---- First visit
            game.visit = 1
            game.frame, state = open_game(page, kolibri.base, channel, report, 1)
            if not game.frame:
                return
            report.check(state["save"] is None, "a new learner starts with no save")
            game.shot("opened")
            if play_steps and hasattr(play_steps, "first_visit"):
                play_steps.first_visit(game)
            page.wait_for_timeout(1500)
            game.shot("played")

            # ---- Leave; what did Kolibri keep?
            page.goto(kolibri.base + "en/learn/#/home")
            page.wait_for_timeout(5000)        # Learn sends the last of the learner's progress
            rec = kolibri.record(channel)
            kept = check_record(rec, game.expect_complete, report)

            # ---- Second visit
            game.visit = 2
            game.frame, state = open_game(page, kolibri.base, channel, report, 2)
            if not game.frame:
                return
            if kept is not None:
                report.check(same(state["save"], kept), "visit 2: the game got back the save Kolibri kept")
            page.wait_for_timeout(1000)
            game.shot("came-back")
            if play_steps and hasattr(play_steps, "came_back"):
                play_steps.came_back(game)
            if not rec.get("suspend_data"):
                return

            # ---- Third visit, with the save damaged: it must be kept, not written over
            page.goto(kolibri.base + "en/learn/#/home")
            page.wait_for_timeout(5000)
            damaged = kolibri.damage(channel)
            game.visit = 3
            game.frame, state = open_game(page, kolibri.base, channel, report, 3)
            if not game.frame:
                return
            report.check(state.get("problem") == "unreadable", "visit 3: the helper says the damaged save can't be read (%s)" % state.get("problem"))
            page.wait_for_timeout(6000)                # time for anything that saves every few seconds
            game.shot("damaged")
            page.goto(kolibri.base + "en/learn/#/home")
            page.wait_for_timeout(5000)
            after = kolibri.record(channel)
            report.check(after.get("suspend_data") == damaged, "the damaged save wasn't written over")
        finally:
            report.check(not errors, "no errors on the page: %s" % errors)
            browser.close()


def check_record(rec, expect_complete, report):
    """Checks what Kolibri recorded after the first visit; returns the game's save it kept, or None."""
    if not report.check(rec.get("found"), "Kolibri recorded the learner's visit"):
        return None
    data = rec.get("suspend_data") or ""
    report.note("progress %s, status %r, suspend_data %d characters" % (rec.get("progress"), rec.get("status"), len(data)))
    report.check(len(data) <= 4096, "the save fits SCORM 1.2 (%d of 4096 characters)" % len(data))
    report.check(rec.get("status") in ("incomplete", "passed"), "the status is incomplete or passed, never a score")
    report.check(not rec.get("score_raw"), "no score is sent to Kolibri (it reads a score as how much is done)")
    report.check(rec.get("exit") == "suspend", "the session ends as suspended, so the save is kept (exit %r)" % rec.get("exit"))
    if expect_complete:
        report.check((rec.get("progress") or 0) >= 1, "the resource counts as done (progress %s)" % rec.get("progress"))
    if not data:
        report.note("the game didn't save during the first visit; add play steps (%s) to test saving" % PLAY_FILE)
        return None
    try:
        record = json.loads(data)
    except ValueError:
        report.check(False, "suspend_data is the helper's record (JSON)")
        return None
    report.check(record.get("_v") == 1, "suspend_data is the helper's record")
    report.note("record keys: %s" % sorted(record))
    return record.get("_save")


# --------------------------------------------------------------------- run

def packages_to_play(project, packages="all", package=None):
    """The zips to play, as (project, package id) pairs: the game as learners get it.

    A game with packages (one zip per lesson, map or level pack) is played as each of its packages
    in turn: `packages` is how many, from the first ("all", or a number like 1 or 3); `package`
    picks one by id. Built without a package, a zip would leave out every package's own files
    (package_files), and the test would play a game no learner ever gets. A game without packages
    is played as it is."""
    if package:
        return [(project.variant(package), package)]        # says if there's no such package
    if not project.packages():
        return [(project, None)]
    ids = [p["id"] for p in project.packages()]
    if str(packages).strip().lower() != "all":
        try:
            count = int(packages)
        except (TypeError, ValueError):
            count = 0
        if count < 1:
            raise projects.ProjectError(['How many packages to play must be "all" or a number from 1 (not %r).' % (packages,)])
        ids = ids[:count]
    return [(project.variant(i), i) for i in ids]


def choose_packages(project, packages="all", package=None, changed=None, part=None):
    """packages_to_play, then (for a pull request) only the packages its changes touch, then one part of
    them for one of several parallel jobs. `changed` is the list of changed files (from the top of the
    repository), or None to play as usual; `part` is like "2/3". Returns (to_play, why) where why says in
    words what was chosen and why, or "" when it's the usual choice."""
    to_play = packages_to_play(project, packages, package)
    why = ""
    if changed is not None and not package and project.packages():
        ids = changes.changed_packages(project, changed)
        if ids is None:
            why = "the change is shared by every package, so playing them as usual"
        elif ids:
            to_play = [(project.variant(i), i) for i in ids]
            why = "only these packages' own files changed"
        else:
            to_play = to_play[:1]
            why = "nothing a package ships changed, so playing the first only"
    if part:
        to_play = changes.shard(to_play, part)
        why = (why + "; " if why else "") + "part %s of the packages" % part
    return to_play, why


def run(folder, play_file=None, port=8080, shots="kolibri-screenshots", keep=False, package=None, packages="all",
        only_changed=None, part=None):
    if not shutil.which("kolibri"):
        sys.exit("This needs Kolibri: pip install kolibri playwright && python -m playwright install chromium")
    try:
        import playwright  # noqa: F401
    except ImportError:
        sys.exit("This needs Playwright: pip install playwright && python -m playwright install chromium")

    try:
        game = projects.load(folder)
        changed = changes.read_list(only_changed) if only_changed else None
        to_play, why = choose_packages(game, packages, package, changed, part)
    except (projects.ProjectError, ValueError) as e:
        problems = e.problems if isinstance(e, projects.ProjectError) else [str(e)]
        sys.exit("%s can't be built yet:\n  - %s" % (folder, "\n  - ".join(problems)))
    if not to_play:
        print("Nothing to play in this part (%s): every package is played by another part." % part)
        return 0
    play_file = play_file or os.path.join(folder, PLAY_FILE)
    play_steps = load_play(play_file)
    ids = [i for _, i in to_play if i]
    print("Playing %s in a real Kolibri%s%s." % (
        game.title,
        " as %d of its %d packages (%s)" % (len(ids), len(game.packages()), ", ".join(ids)) if ids else "",
        " with %s" % play_file if play_steps else " (no play steps)"), flush=True)
    if why:
        print("Chose the packages: %s." % why, flush=True)
    if shots:
        os.makedirs(shots, exist_ok=True)

    work = tempfile.mkdtemp(prefix="edugame-kolibri-")
    home = os.path.join(work, "kolibri-home")
    kolibri = Kolibri(home, port)
    report = Report()
    try:
        kolibri.set_up()
        channels = []
        for variant, pkg in to_play:
            zip_path = build.build_zip(variant, os.path.join(work, "dist"))
            channels.append((kolibri.add(zip_path, variant.title), pkg))
            print("Added %s to a channel." % os.path.basename(zip_path), flush=True)
        kolibri.start()
        for channel, pkg in channels:
            if pkg:
                print("\n== Package %s" % pkg, flush=True)
            report.package = pkg
            play(kolibri, channel, play_steps, report, shots, pkg)
    except Failed as e:
        report.check(False, str(e))
    finally:
        kolibri.stop()
        if keep:
            print("Kept the test Kolibri's files in %s" % work)
        else:
            shutil.rmtree(work, ignore_errors=True)
    print()
    if report.failures:
        print("%d check(s) failed in Kolibri:" % len(report.failures))
        for f in report.failures:
            print("  - " + f)
        return 1
    print("Played in Kolibri: everything worked%s." % (" in %d packages" % len(ids) if len(ids) > 1 else ""))
    return 0
