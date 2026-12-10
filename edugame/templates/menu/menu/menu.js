/*
  menu.js - the menu's packages (menu.html). EduGame.site() lists the packages in this page's language, in
  edugame.json's order, each with its title, description, address, config and done (its page called
  EduGame.complete()). Each is one button; done ones get a tick. "Next" is the first one not done after the last one
  done (a review too; not a package with "count": false, a mark or a picture), or else the first one not done. Every
  one stays open.

  Cards: the packages are in the first card ("kit.menu_heading"), unless a package names a group: any name, and each
  group is a card of its own, titled by the word "menu.<group>_heading" in lang/ ("menu.physical_heading"), in the
  order the packages come. pages.menu.groups in edugame.json can set their order, another title word, or "count": false
  for a card without "x of y done":  "groups": [{"id": "physical", "title": "menu.physical", "count": false}]
  Numbers run on through every card; "numbers": "card" in pages.menu starts each card at 1 (each card a unit of
  lessons). The number keys 1-9 open the package with that number: with "numbers": "card", in the card you're in (the
  one with the keyboard's focus, or else the one with "Next"). "number_keys": false in pages.menu turns them off.

  A package's config can change how it shows here:
    "menu": { "wide": true, "count": false, "mark": "★", "group": "physical", "heading": "menu.europe",
              "picture": "maps/france/flag.svg", "review": true }
    review   a review of the lessons before it: the whole row (starting a row of its own, below the last lesson),
             a ★ in its circle (or its own "mark"), no number, and not counted in "3 of 8 done" (it can be "Next")
    wide     take a whole row (like a review after the lessons it covers)
    count    false: not counted in "3 of 8 done"
    mark     what shows in its circle instead of its number (a letter, a symbol): no number and no number key
    group    the card it's in (any name: see Cards above)
    heading  a heading in its card it's listed under (a word in lang/); keep packages with the same heading together
             in edugame.json. A heading with one package gives it the whole row.
    picture  a picture (a file of the package, like a flag) instead of the numbered circle: no number
  "Coming soon": pages.menu.soon lists lines for what's planned, greyed out, not buttons:
    "soon": [{"title": "menu.soon_oceania", "about": "menu.soon", "after": "africa"}]
    (after: the package it follows, or "group" for the end of a card; "heading" to list it under one)
*/
(function () {
  var t = EduGame.t, site = EduGame.site();
  function el(id) { return document.getElementById(id); }
  function make(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) { e.className = cls; }
    if (text != null) { e.textContent = text; }
    return e;
  }

  // One card: a heading, "x of y done", and its list (or lists, under headings).
  function card(title, counted) {
    var box = make("section", "eg-menu-card"), top = make("div", "eg-menu-top");
    top.appendChild(make("h2", null, title));
    var done = make("span", "eg-menu-done");
    if (counted) { top.appendChild(done); }
    box.appendChild(top);
    return { box: box, done: done, counted: counted, blocks: [], n: [0, 0], number: 0 };
  }
  function block(c, heading) {
    var last = c.blocks[c.blocks.length - 1];
    if (last && last.heading === heading) { return last; }
    if (heading) { c.box.appendChild(make("h3", "eg-menu-heading", t(heading))); }
    var ul = make("ul", "eg-menu-list");
    c.box.appendChild(ul);
    var b = { heading: heading, ul: ul, items: 0 };
    c.blocks.push(b);
    return b;
  }

  function soonLine(s) {
    var li = make("li", "eg-menu-soon-line"), box = make("div", "eg-menu-soon");
    var mark = make("span", "eg-menu-mark", "…"), text = make("span", "eg-menu-text");
    mark.setAttribute("aria-hidden", "true");
    text.appendChild(make("span", "eg-menu-name", t(s.title)));
    if (s.about) { text.appendChild(make("span", "eg-menu-about", t(s.about))); }
    box.appendChild(mark);
    box.appendChild(text);
    li.appendChild(box);
    return li;
  }

  function render() {
    site = EduGame.site();                     // again, now the save is read: each package's "done"
    var menu = site.menu || {}, groups = menu.groups || [], soon = menu.soon || [];
    var holder = el("egMenuCards"), cards = {}, order = [];
    while (holder.firstChild) { holder.removeChild(holder.firstChild); }
    cards[""] = card(t("kit.menu_heading"), true);
    order.push("");
    function addCard(id, g) {
      if (cards.hasOwnProperty(id)) { return; }
      cards[id] = card(t((g && g.title) || "menu." + id + "_heading"), !g || g.count !== false);
      order.push(id);
    }
    groups.forEach(function (g) { addCard(g.id, g); });
    site.packages.forEach(function (pkg) {
      var g = pkg.config && pkg.config.menu && pkg.config.menu.group;
      if (g) { addCard(g, null); }
    });
    var n = 0;
    function addSoon(where) {
      soon.forEach(function (s) {
        if (where(s)) {
          var c = cards[s.group || ""] || cards[""];
          block(c, s.heading || (c.blocks.length ? c.blocks[c.blocks.length - 1].heading : null)).ul.appendChild(soonLine(s));
        }
      });
    }
    var perCard = menu.numbers === "card";
    // "Next": the first package not done after the last one done (or else the first not done) that can be next: a
    // review, or a numbered package that's counted
    function canBeNext(pkg) {
      var o = (pkg.config && pkg.config.menu) || {};
      return !pkg.done && (o.review === true || (!o.mark && !o.picture && o.count !== false));
    }
    var lastDone = -1, next = null;
    site.packages.forEach(function (pkg, i) { if (pkg.done) { lastDone = i; } });
    site.packages.forEach(function (pkg, i) { if (next === null && i > lastDone && canBeNext(pkg)) { next = pkg; } });
    site.packages.forEach(function (pkg) { if (next === null && canBeNext(pkg)) { next = pkg; } });
    site.packages.forEach(function (pkg) {
      var opts = (pkg.config && pkg.config.menu) || {}, c = cards[opts.group || ""] || cards[""];
      if (opts.review) {                       // a review: the whole row, a star, not counted
        var r = { mark: "★" };
        for (var k in opts) { if (opts.hasOwnProperty(k)) { r[k] = opts[k]; } }
        r.wide = true;
        r.count = false;
        opts = r;
      }
      var numbered = !opts.mark && !opts.picture;
      if (numbered) { n++; c.number++; }
      if (opts.count !== false && c.counted) { c.n[1]++; if (pkg.done) { c.n[0]++; } }
      var b = make("button", "eg-menu-item" + (pkg.done ? " done" : "") + (opts.wide ? " wide" : ""));
      b.type = "button";
      if (numbered) { b.setAttribute("data-number", String(perCard ? c.number : n)); }   // (its number key: 1-9)
      var mark;
      if (opts.picture) {                      // a picture (a flag ...) instead of the circle
        mark = make("span", "eg-menu-picture");
        var img = make("img");
        img.alt = "";
        img.src = pkg.url + opts.picture;
        mark.appendChild(img);
      } else {
        mark = make("span", "eg-menu-mark", pkg.done ? "✓" : (opts.mark || String(perCard ? c.number : n)));
        mark.className += " eg-symbol-ok";
      }
      mark.setAttribute("aria-hidden", "true");
      var text = make("span", "eg-menu-text");
      var name = make("span", "eg-menu-name", pkg.title);
      text.appendChild(name);
      if (pkg.description) { text.appendChild(make("span", "eg-menu-about", pkg.description)); }
      if (pkg === next) {
        b.className += " next";
        name.appendChild(document.createTextNode(" "));
        name.appendChild(make("span", "eg-menu-tag", t("kit.menu_next")));
      }
      b.appendChild(mark);
      b.appendChild(text);
      b.addEventListener("click", function () { EduGame.goTo(pkg.url); });
      var li = make("li", opts.wide ? "wide" : null);
      if (opts.review) { li.setAttribute("data-review", ""); }
      li.appendChild(b);
      var bl = block(c, opts.heading || null);
      bl.ul.appendChild(li);
      bl.items++;
      addSoon(function (s) { return s.after === pkg.id; });
    });
    addSoon(function (s) { return !s.after; });
    order.forEach(function (id) {
      var c = cards[id];
      if (!c.blocks.length) { return; }        // an empty card (no packages in this language)
      c.blocks.forEach(function (b) {          // a heading with one package: the whole row
        if (b.heading && b.ul.children.length === 1) { b.ul.firstChild.className = "wide"; }
      });
      c.done.textContent = t("kit.menu_done", { n: c.n[0], total: c.n[1] });
      if (id === "") { c.done.id = "egMenuDone"; }
      holder.appendChild(c.box);
    });
    // Other languages with more (a separate language, separate_languages in edugame.json, has packages of its own:
    // never suggested for these, or the other way round)
    var mine = site.languages.filter(function (l) { return l.code === site.language; })[0] || {};
    var more = site.languages.filter(function (l) {
      return l.packages > site.packages.length && !l.separate && !mine.separate;
    });
    el("egMenuMore").hidden = !more.length;
    el("egMenuMore").textContent = t("kit.menu_more", { names: more.map(function (l) { return l.name; }).join(", ") });
  }

  // Keys: Tab and Enter as usual; the arrow keys go to the nearest package in that direction (from nowhere: to "Next"),
  // Home and End to the first and last, and 1-9 open the package with that number (in the card you're in, with
  // numbers per card); "number_keys": false turns 1-9 off.
  var keysMenu = (site && site.menu) || {}, numberKeys = keysMenu.number_keys !== false;
  var cardKeys = numberKeys && keysMenu.numbers === "card";
  EduGame.arrowNav(el("egMenuCards"), ".eg-menu-item", { numbers: numberKeys && !cardKeys, start: ".next" });
  if (cardKeys) {
    document.addEventListener("keydown", function (e) {
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) { return; }
      var digit = /^(Digit|Numpad)([1-9])$/.exec(e.code || "") || (/^[1-9]$/.test(e.key) ? [0, 0, e.key] : null);
      if (!digit) { return; }
      for (var n = e.target; n && n.getAttribute; n = n.parentNode) {   // a form field, a dialog, Options: theirs
        if (/^(INPUT|SELECT|TEXTAREA)$/.test(n.tagName) || n.getAttribute("aria-modal") === "true" ||
            String(n.className || "").indexOf("eg-overlay") >= 0) { return; }
      }
      var holder = el("egMenuCards");
      if (!holder || holder.getClientRects().length === 0) { return; }
      var focused = document.activeElement, box = null;
      for (n = focused; n && n !== holder; n = n.parentNode) {
        if (n.className && String(n.className).indexOf("eg-menu-card") >= 0) { box = n; }
      }
      if (!n) { box = null; }                    // the focus isn't in the menu
      var nextItem = holder.querySelector(".next");
      if (!box && nextItem) {
        for (n = nextItem; n && n !== holder; n = n.parentNode) {
          if (n.className && String(n.className).indexOf("eg-menu-card") >= 0) { box = n; }
        }
      }
      box = box || holder.querySelector(".eg-menu-card");
      var item = box && box.querySelector('.eg-menu-item[data-number="' + digit[2] + '"]');
      if (item) { e.preventDefault(); item.click(); }
    });
  }

  if (!site) { return; }                     // only on the website and in the standalone copy
  EduGame.ready().then(render);
})();
