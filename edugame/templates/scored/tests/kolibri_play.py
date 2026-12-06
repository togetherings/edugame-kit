"""
Play steps for `edugame kolibri-test` (and `edugame games-page-test`, and the browser test): how a learner
plays this game, so the tests can check their best round is kept. (This file is never put in the game's zip.)

`game` can: click(selector), fill(selector, text), text(selector), press(*keys),
hold(key, ms), js(expression), wait_for(expression), check(condition, what), shot(name).
game.data is kept from the first visit to the second. Set game.expect_complete = True when
the first visit should finish the game, to check Kolibri counts it as done. game.where says
where it plays: "kolibri", "games-page" or "test-page".

When the first visit passes a round, Kolibri puts its own "Resource completed" window over
the game: finish the round last, and read what you need before then.
"""
import re


def first_visit(game):
    # Level 1, one round of ten sums, all right.
    game.click("button.level[data-level=to-10]")
    game.check(game.wait_for("!document.getElementById('play').hidden"), "the round started")
    for _ in range(10):
        a, b = map(int, re.findall(r"\d+", game.text("#question"))[-2:])    # "What is a + b?"
        game.fill("#answer", a + b)
        game.press("Enter")
        game.page.wait_for_timeout(200)
    game.check(game.wait_for("!document.getElementById('done').hidden"), "the round finished")
    result = game.text("#result")
    game.check(result.startswith("You got 10 of 10"), "all right: %s" % result)
    game.expect_complete = True       # a passed round sets the status "passed"


def came_back(game):
    # The learner's best on level 1 was kept, and level 2 is next.
    game.wait_for("document.querySelector('button.level[data-level=to-10] .status') !== null")
    status = game.text("button.level[data-level=to-10] .status")
    game.check(status.startswith("Best: 10 of 10"), "came back with: %s" % status)
    game.check(game.js("document.querySelector('button.level.next').getAttribute('data-level')") == "to-20",
               "level 2 is next")
