"""Helpers for a game's browser test (Playwright, sync API): the test page, the save, the keyboard and the panels.

    from edugame import testing
    server, base = testing.serve("my-game")                     # the test page, as edugame preview shows it
    errors = testing.watch(context)                             # page errors and console errors/warnings
    frame = testing.open_game(page, base, lang="fr")            # a fresh game, as Kolibri (no score), in French
    cmi, record = testing.saved(page, "org.example.my-game")    # what the pretend learning system keeps
    testing.play_steps(page, base, "my-game")                   # tests/kolibri_play.py, here on the test page
    assert testing.fits(frame)                                  # nothing wider than the page (try 390 px)
    rows = testing.check_keys_list(page, where=frame)           # ? and /: the list of keys (and no key in two places)
    assert not testing.key_conflicts(frame)                     # no key in two parts of EduGame.addKeys at once
    testing.check_panel(page, lambda: frame.click("#helpButton"), "#helpBack", where=frame)

`page` is the Playwright page (it has the keyboard); `where` is the frame the game is in, if it's in one (the kit's
test page and Kolibri run games in a frame), otherwise the page. Each check raises AssertionError with what went
wrong. See docs/ACCESSIBILITY.md. `edugame new` makes a starter tests/e2e_browser.py that uses these.
"""
import json
import os
import threading

# The kit's test page sandboxes the game's frame as Kolibri does ("allow-scripts allow-same-origin"), and
# Chromium warns about that pairing on every page. It's the page, not the game: watch() ignores only that warning.
SANDBOX_WARNING = "can escape its sandboxing"


def serve(folder, package=None, languages=None):
    """The test page with the game (what edugame preview shows), on a free port: (server, base URL).
    Call server.shutdown() when done."""
    from . import cli
    server = cli.make_preview_server(folder, 0, package, languages)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:%d/" % server.server_address[1]


def problem(message):
    """True for a console message a browser test should fail on: errors, and warnings but the sandbox one."""
    return message.type == "error" or (message.type == "warning" and SANDBOX_WARNING not in message.text)


def watch(target, errors=None):
    """Collects page errors and console problems from a page, or from every page of a context, into a list."""
    errors = [] if errors is None else errors

    def on_page(page):
        page.on("pageerror", lambda e: errors.append("page error: %s" % e))
        page.on("console", lambda m: problem(m) and errors.append("console %s: %s" % (m.type, m.text)))
    if hasattr(target, "new_page") and hasattr(target, "pages"):       # a browser context
        target.on("page", on_page)
        for page in target.pages:
            on_page(page)
    else:
        on_page(target)
    return errors


def open_game(page, base, mode="scorm", lang=None, kolibri=True, fresh=True, timeout=30000):
    """Opens the test page and the game in it, and returns the game's frame once the game this page opened last
    has loaded and its save helper is ready. mode: "scorm" (a learning system) or "local" (a website);
    kolibri: as Kolibri, which gets no score; fresh: delete the save first.

    Each control on the test page reopens the game, some only after the game has closed, so clicking before the
    last one has loaded can land in a page on its way out: this waits for <body data-game="open">."""
    page.goto(base)
    page.locator("#game").wait_for()
    page.select_option("#mode", mode)
    page.locator("#as-kolibri").set_checked(bool(kolibri))
    if lang:
        page.select_option("#lang", lang)
    if fresh:
        page.locator("#reset").click()
    page.locator("body[data-game=open]").wait_for(state="attached", timeout=timeout)
    frame = page.locator("#game").element_handle().content_frame()
    frame.wait_for_function("() => window.EduGame && EduGame.ready", timeout=timeout)
    frame.evaluate("() => EduGame.ready().then(function () { return true; })")
    return frame


def saved(page, game_id):
    """What the test page's pretend learning system keeps: (cmi, record), where cmi is every SCORM value set
    ({"cmi.core.lesson_status": ...}) and record is the helper's save ({"_v": 1, ...}), {} if none."""
    cmi = page.evaluate("id => JSON.parse(localStorage.getItem('edugame-test-scorm:' + id) || '{}')", game_id)
    try:
        record = json.loads(cmi.get("cmi.suspend_data") or "{}")
    except ValueError:
        record = None
    return cmi, record


def fits(where):
    """True when nothing in the game is wider than its page (no sideways scrolling)."""
    return where.evaluate("() => document.body.scrollWidth <= document.documentElement.clientWidth + 1")


def play_steps(page, base, folder, lang=None, shots=None):
    """Plays the game's tests/kolibri_play.py on the test page, as a learning system, before a real Kolibri
    does (edugame kolibri-test): first_visit, then the game reopened, then came_back. game.where is
    "test-page". Raises AssertionError with the checks that failed."""
    from . import kolibri_test
    steps = kolibri_test.load_play(os.path.join(folder, kolibri_test.PLAY_FILE))
    if not steps:
        return
    report = kolibri_test.Report()
    game = kolibri_test.Game(page, report, shots, {})
    game.where = "test-page"
    game.frame = open_game(page, base, lang=lang)
    for visit, step in ((1, "first_visit"), (2, "came_back")):
        game.visit = visit
        if visit == 2:
            page.locator("#reload").click()
            page.locator("body[data-game=open]").wait_for(state="attached")
            game.frame = page.locator("#game").element_handle().content_frame()
            game.frame.wait_for_function("() => window.EduGame && EduGame.ready")
        if hasattr(steps, step):
            getattr(steps, step)(game)
    assert not report.failures, "the play steps failed on the test page: %s" % report.failures


_ACTIVE = """() => { const a = document.activeElement; if (!a || a === document.body) return '';
    return a.id ? '#' + a.id : a.tagName.toLowerCase() + (a.className && typeof a.className === 'string' ? '.' + a.className.trim().split(/\\s+/).join('.') : ''); }"""


def focused(where):
    """What has the keyboard, as '#id' or 'tag.class' ('' for nothing)."""
    return where.evaluate(_ACTIVE)


def _inside(where, selector):
    return where.evaluate("s => { const p = document.querySelector(s); return !!p && p.contains(document.activeElement); }", selector)


def _shown(where, selector):
    return where.evaluate("""s => { const p = document.querySelector(s);
        return !!p && !p.hidden && !p.classList.contains('hidden') && p.getClientRects().length > 0; }""", selector)


def check_panel(page, open_it, panel, where=None, opener=None, tabs=4, close_key="Escape"):
    """open_it() opens a panel (selector `panel`): it must show, have the keyboard, keep it while Tab and Shift+Tab
    are pressed, close with Escape, and give the keyboard back to what had it before (or to `opener`, a selector,
    when open_it clicks a button: the click gives that button the keyboard)."""
    where = where or page
    before = focused(where)
    open_it()
    page.wait_for_timeout(100)
    assert _shown(where, panel), "%s didn't open" % panel
    assert _inside(where, panel), "%s opened without the keyboard (it's on %r)" % (panel, focused(where))
    for _ in range(tabs):
        page.keyboard.press("Tab")
        assert _inside(where, panel), "Tab left %s (the keyboard went to %r)" % (panel, focused(where))
    for _ in range(tabs):
        page.keyboard.press("Shift+Tab")
        assert _inside(where, panel), "Shift+Tab left %s (the keyboard went to %r)" % (panel, focused(where))
    page.keyboard.press(close_key)
    page.wait_for_timeout(100)
    assert not _shown(where, panel), "%s didn't close with %s" % (panel, close_key)
    after = focused(where)
    if opener:
        back = where.evaluate("s => document.querySelector(s) === document.activeElement", opener)
        assert back, "the keyboard didn't go back to %s after %s: it's on %r" % (opener, panel, after)
    else:
        assert after == before, "the keyboard didn't go back after %s: it was on %r, now %r" % (panel, before, after)


def check_keys_list(page, where=None, keys=("?", "/")):
    """The kit's list of keys (EduGame.addKeys): each of `keys` opens it as a panel (check_panel). Returns its rows
    as [(key, what it does)], headings as (heading, None)."""
    where = where or page
    for k in keys:
        check_panel(page, lambda: page.keyboard.press(k), ".eg-keys", where=where)
    where.evaluate("EduGame.openKeys()")
    rows = where.evaluate("""() => [...document.querySelectorAll('.eg-keys dl > *')].reduce((out, el) => {
        if (el.classList.contains('eg-keys-part')) out.push([el.textContent, null]);
        else if (el.tagName === 'DT') out.push([el.textContent, '']);
        else out[out.length - 1][1] = el.textContent;
        return out; }, [])""")
    where.evaluate("EduGame.closeKeys()")
    assert rows, "the list of keys is empty"
    clashes = key_conflicts(where)
    assert not clashes, "keys in more than one place, so only the first runs: %r" % clashes
    return [tuple(r) for r in rows]


def key_conflicts(where):
    """The keys EduGame.addKeys found in two parts in use at once (or two rows of one, or a part and the kit's ? /), so far:
    [{"key": "1", "parts": ["eg-menu", "levels"]}]. Each is also a console warning, which watch() collects, so a
    browser test that watches the page fails on one wherever it happens; this is for checking a page on purpose."""
    return where.evaluate("window.EduGame && EduGame.keyConflicts ? EduGame.keyConflicts() : []")
