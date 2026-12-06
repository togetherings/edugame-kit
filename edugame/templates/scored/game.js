/* A Scored Game with levels: sums to 10, to 20 and to 100. Each level is a scoreboard of its own
   (its id is the board), and a total board counts the levels passed. A round is ten sums; EduGame
   times it between start() and finish(), keeps the learner's best on that level (most right, then
   fastest), and reports it to the platform (Kolibri Games scoreboards, a learning system's gradebook).

   Three screens most Scored Games need: the levels (best result, a tick once passed, "Next" on the first
   not passed yet), a round, and the result (Next level after a pass, Play again, Levels).
   Help that steps back: a hint under each sum until the learner knows the level (a best of 9 right), or
   as they choose in Options (EduGame.addHelpOption). */
(function () {
  "use strict";
  // A level's id is its scoreboard: never change one once learners have played.
  var LEVELS = [
    { id: "to-10", name: "level.to_10", most: 10 },
    { id: "to-20", name: "level.to_20", most: 20 },
    { id: "to-100", name: "level.to_100", most: 100 }
  ];
  var SUMS = 10, PASS = 8, KNOWN = 9;
  var t = EduGame.t;
  var $ = function (id) { return document.getElementById(id); };

  var results = {};          // board -> the learner's kept result: {right, time, plays}
  var level = null, n = 0, right = 0, sum = null, last = null;

  EduGame.addHelpOption();   // Options: Help - Until I know it / Always / Never

  function screen(name) {
    ["levels", "play", "done"].forEach(function (id) { $(id).hidden = id !== name; });
  }
  function passed(id) { return !!(results[id] && results[id].right >= PASS); }
  function following(lv) { return LEVELS[LEVELS.indexOf(lv) + 1] || null; }
  function clock(seconds) {
    var s = Math.round(seconds || 0);
    return Math.floor(s / 60) + ":" + (s % 60 < 10 ? "0" : "") + (s % 60);
  }

  // ---- The levels
  function showLevels(focusId) {
    var list = $("level-list"), next = null;
    LEVELS.forEach(function (lv) { if (!next && !passed(lv.id)) next = lv.id; });
    list.textContent = "";
    LEVELS.forEach(function (lv, i) {
      var r = results[lv.id], b = document.createElement("button");
      b.type = "button";
      b.className = "level" + (passed(lv.id) ? " passed" : "") + (lv.id === next ? " next" : "");
      b.setAttribute("data-level", lv.id);
      b.setAttribute("data-number", String(i + 1));
      [["num", String(i + 1)], ["name", t(lv.name)],
       ["status", r ? t("best", { right: r.right, total: SUMS, time: clock(r.time) }) : t("not_played")],
       passed(lv.id) ? ["badge done", t("passed_badge")] : lv.id === next ? ["badge", t("next_badge")] : null
      ].forEach(function (part) {
        if (!part) return;
        var s = document.createElement("span");
        s.className = part[0];
        s.textContent = part[1];
        b.appendChild(s);
      });
      b.addEventListener("click", function () { startLevel(lv); });
      var li = document.createElement("li");
      li.appendChild(b);
      list.appendChild(li);
    });
    screen("levels");
    var f = focusId && list.querySelector('[data-level="' + focusId + '"]');
    if (f) f.focus();
  }
  EduGame.arrowNav($("level-list"), "button.level", { numbers: true });

  // ---- A round
  function startLevel(lv) {
    level = lv; n = 0; right = 0;
    EduGame.start({ board: lv.id }).then(function () { screen("play"); next(); });
  }

  function next() {
    n += 1;
    var a = 1 + Math.floor(Math.random() * (level.most / 2)), b = 1 + Math.floor(Math.random() * (level.most - a));
    sum = { a: a, b: b, answer: a + b };
    $("progress").textContent = t("progress", { n: n, total: SUMS });
    $("question").textContent = t("question", { a: a, b: b });
    $("hint").textContent = EduGame.helpOn(results[level.id] && results[level.id].right >= KNOWN)
      ? t("hint", { big: Math.max(a, b), small: Math.min(a, b) }) : "";
    $("answer").value = "";
    $("answer").focus();
  }

  $("form").addEventListener("submit", function (e) {
    e.preventDefault();
    var ok = Number($("answer").value) === sum.answer;
    if (ok) right += 1;
    $("feedback").textContent = ok ? t("right") : t("wrong", { answer: sum.answer });
    $("feedback").className = "feedback " + (ok ? "good" : "bad");
    if (n < SUMS) return next();
    var id = level.id, hadOne = !!results[id], pass = right >= PASS;
    // passed: false keeps a round below the pass mark off the scoreboard, and the platform's status as it was.
    EduGame.finish({ right: right }, { passed: pass }).then(function (r) {
      if (r && r.kept) results[id] = r.kept;
      last = { right: right, seconds: r ? r.seconds : 0, passed: pass, newBest: hadOne && !!(r && r.newBest) };
      showDone();
      screen("done");
      $(pass && following(level) ? "next-level" : "again").focus();
      $("feedback").textContent = "";
    });
  });

  // ---- The result
  function showDone() {
    if (!last) return;
    $("result").textContent = t("result", { right: last.right, total: SUMS, time: clock(last.seconds) });
    $("pass-text").textContent = last.passed ? t("passed") : t("not_passed", { pass: PASS });
    $("new-best").hidden = !last.newBest;           // only when it beat an earlier result
    $("next-level").hidden = !(last.passed && following(level));
  }

  $("next-level").addEventListener("click", function () { startLevel(following(level)); });
  $("again").addEventListener("click", function () { startLevel(level); });
  $("to-levels").addEventListener("click", function () { showLevels(level.id); });
  $("quit").addEventListener("click", function () { EduGame.abandon(); showLevels(level.id); });

  EduGame.ready().then(function (info) {
    results = info.results || {};
    showLevels();
  });
  // The learner chose another language in Options: redo the words made here.
  EduGame.on("languagechange", function () {
    if (!$("levels").hidden) showLevels();
    else if (!$("done").hidden) showDone();
    else {
      $("progress").textContent = t("progress", { n: n, total: SUMS });
      $("question").textContent = t("question", { a: sum.a, b: sum.b });
    }
  });
})();
