// The Cockpit page: one screen for a session that knows nothing about a repo. It shows what `ghm cockpit` says: the one
// move, where work lies, what to watch out for and the repo as a star map; the rest is folded. It reads; it changes nothing.
// It registers itself as GHM.pages.cockpit.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;
  const WS_KEY = "ghm.cockpit.ws";

  function remembered() {
    try { return localStorage.getItem(WS_KEY) || ""; } catch (err) { return ""; }
  }

  /** A button that copies text and says so. */
  function copier(label, text, kind) {
    const button = el("button", { className: "btn " + (kind || ""), text: label, attrs: { type: "button" } });
    button.addEventListener("click", async function () {
      try {
        await navigator.clipboard.writeText(text);
        button.textContent = "Copied";
      } catch (err) {
        button.textContent = "Could not copy";
      }
      setTimeout(function () { button.textContent = label; }, 1500);
    });
    return button;
  }

  /** What this repo is, and the one thing to do next. */
  function hero(doc) {
    const here = doc.dials.find(function (d) { return d.name === "You are here"; });
    return el("section", { className: "panel cockpit-move", attrs: { "aria-label": "Next" } }, [
      doc.about ? el("p", { text: doc.about + "." }) : null,
      el("p", { className: "hint", text: here.value }),
      el("h2", { text: "Next" }),
      el("p", { className: "move", text: doc.move.do }),
      el("p", { className: "hint", text: doc.move.why }),
      el("div", { className: "actions" }, [copier("Copy", doc.move.do, "primary"), copier("Copy the briefing for a Claude", doc.text)]),
    ]);
  }

  /** Plain words in, waypoints out: where the repo's maps say that work lies. */
  function flightPlan(doc, choose) {
    const field = el("input", { className: "input", attrs: { id: "cockpit-wish", placeholder: "the work, in plain words" } });
    const out = el("div", { attrs: { "aria-live": "polite" } });
    const form = el("form", { className: "ask-row" }, [field, el("button", { className: "btn primary", text: "Plan the flight", attrs: { type: "submit" } })]);
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const wish = field.value.trim();
      if (!wish) return;
      out.replaceChildren(el("p", { className: "status", text: "Reading the maps (the first time in a repo takes some seconds)..." }));
      let plan;
      try {
        plan = await GHM.adapter.api("cockpit", [doc.path, "--fly", wish]);
      } catch (err) {
        out.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
        return;
      }
      if (!plan.stops.length) { out.replaceChildren(GHM.dom.notice("info", plan.text)); return; }
      const row = function (name, text) { return text ? el("p", { className: "hint", text: name + ": " + text }) : null; };
      out.replaceChildren(
        el("p", { text: plan.sure ? "The maps are sure of these." : "The maps are not sure. The likeliest, to look at before you believe it:" }),
        el("ol", { className: "waypoints" }, plan.stops.map(function (s) {
          const ask = el("button", { className: "btn", text: s.file, attrs: { type: "button" } });
          ask.addEventListener("click", function () { choose(s.file); });
          return el("li", {}, [ask, el("p", { text: s.does }), row("Moves with", s.with.join(", ")),
            row("Can break", s.breaks.slice(0, 4).join(", ") + (s.breaks.length > 4 ? " and " + (s.breaks.length - 4) + " more" : "")), row("Prove it", s.prove)]);
        })),
        copier("Copy the plan for a Claude", plan.text)
      );
    });
    return el("section", { className: "panel", attrs: { "aria-label": "Flight plan" } }, [el("h2", {}, [el("label", { text: "Where do you want to go?", attrs: { for: "cockpit-wish" } })]), form, out]);
  }

  /** One line an instrument: its name, what it says, and why that matters on a second, quieter line. */
  function rows(dials) {
    return el("dl", { className: "dials" }, dials.map(function (d) {
      return el("div", { className: "dial" }, [el("dt", { text: d.name }), el("dd", {}, [
        el("span", { className: /^[▁-█·░▒▓]+$/.test(d.value) ? "bars" : "", text: d.value }), el("span", { className: "hint", text: d.why }),
      ])]);
    }));
  }

  function watchOut(doc) {
    const mine = doc.dials.filter(function (d) { return d.group === "Watch out"; });
    const live = mine.filter(function (d) { return d.live; }), quiet = mine.filter(function (d) { return !d.live; });
    return el("section", { className: "panel", attrs: { "aria-label": "Watch out" } }, [
      el("h2", { text: "Watch out" }),
      live.length ? rows(live) : el("p", { text: "Nothing to watch out for." }),
      live.length && quiet.length ? el("p", { className: "hint", text: "All clear: " + quiet.map(function (d) { return d.name; }).join(", ") + "." }) : null,
    ]);
  }

  /** The other instruments, folded: what is quiet is only named. */
  function folded(doc, group, extra) {
    const mine = doc.dials.filter(function (d) { return d.group === group && ["The one move", "You are here", "Lens"].indexOf(d.name) === -1; });
    const quiet = mine.filter(function (d) { return !d.live; });
    return el("details", { className: "panel" }, [el("summary", { text: group }), rows(mine.filter(function (d) { return d.live; })),
      quiet.length ? el("p", { className: "hint", text: "Nothing to say: " + quiet.map(function (d) { return d.name; }).join(", ") + "." }) : null, extra]);
  }

  /** One question to hold while working, picked by the repo's state; the other eleven are one click away. */
  function lensCard(doc) {
    let now = doc.lenses.findIndex(function (l) { return l.name === doc.lens.name; });
    const name = el("dt"), ask = el("span", { className: "lens-ask" }), how = el("span", { className: "hint" });
    const next = el("button", { className: "btn", text: "Another question", attrs: { type: "button" } });
    function show() {
      const lens = doc.lenses[now];
      name.textContent = lens.name;
      ask.textContent = lens.ask;
      how.textContent = lens.how;
    }
    next.addEventListener("click", function () { now = (now + 1) % doc.lenses.length; show(); });
    show();
    return el("div", { className: "cockpit-lens", attrs: { "aria-live": "polite" } }, [el("dl", { className: "dials" }, [el("div", { className: "dial" }, [name, el("dd", {}, [ask, how])])]), next]);
  }

  function table(doc, choose) {
    const sky = doc.sky, friends = sky.stars.map(function () { return []; });
    sky.bonds.forEach(function (b) { friends[b[0]].push(b[1]); friends[b[1]].push(b[0]); });
    return el("details", {}, [el("summary", { text: "The same as a table" }), el("div", { className: "table-wrap" }, [el("table", { className: "data" }, [
      el("thead", {}, [el("tr", {}, ["File", "Commits", "Mended", "Changes with"].map(function (h) { return el("th", { text: h, attrs: { scope: "col" } }); }))]),
      el("tbody", {}, sky.stars.map(function (s, i) {
        const ask = el("button", { className: "btn", text: s.file, attrs: { type: "button" } });
        ask.addEventListener("click", function () { choose(s.file); });
        return el("tr", {}, [el("td", {}, [ask]), el("td", { text: s.n }), el("td", { text: s.mends }),
          el("td", { text: friends[i].slice(0, 4).map(function (f) { return sky.stars[f].file; }).join(", ") })]);
      })),
    ])])]);
  }

  async function render(root) {
    const places = ((await GHM.adapter.api("status")).workspaces || []).filter(function (w) { return w.exists; });
    const pick = el("select", { className: "input", attrs: { id: "cockpit-ws", "aria-label": "Workspace" } }, places.map(function (w) { return el("option", { text: w.name, attrs: { value: w.path } }); }));
    if (places.some(function (w) { return w.path === remembered(); })) pick.value = remembered();
    const stage = el("div");

    async function load() {
      stage.replaceChildren(el("p", { className: "status", text: "Reading its history...", attrs: { role: "status" } }));
      const where = pick.value;
      let doc;
      try {
        doc = await GHM.adapter.api("cockpit", where ? [where] : []);
      } catch (err) {
        if (where === pick.value) stage.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
        return;
      }
      if (where !== pick.value) return;                 // another workspace was chosen meanwhile
      const answer = el("pre", { className: "output", attrs: { tabindex: "0", "aria-live": "polite", hidden: true } });
      let asked = 0;
      async function choose(file) {
        const mine = ++asked;
        answer.hidden = false;
        answer.textContent = "Reading " + file + "...";
        let text;
        try {
          text = (await GHM.adapter.api("cockpit", [doc.path, file])).text;
        } catch (err) {
          text = GHM.adapter.messageOf(err);
        }
        if (mine !== asked) return;
        answer.textContent = text;
        answer.scrollIntoView({ block: "nearest" });
      }
      stage.replaceChildren(
        hero(doc),
        flightPlan(doc, choose),
        watchOut(doc),
        el("section", { className: "panel", attrs: { "aria-label": "Map" } }, [
          el("h2", { text: "Map" }),
          el("p", { className: "hint", text: "A star is a file; bigger means changed more often. Click one to ask about it." }),
          doc.sky.stars.length ? GHM.starMap.drawSky(doc, choose) : el("p", { text: "No history to draw yet." }), answer, table(doc, choose),
        ]),
        folded(doc, "This repo"),
        folded(doc, "For the curious", lensCard(doc))
      );
    }
    pick.addEventListener("change", function () {
      try { localStorage.setItem(WS_KEY, pick.value); } catch (err) { /* it is only not remembered */ }
      load();
    });
    const again = el("button", { className: "btn", text: "Look again", attrs: { type: "button" } });
    again.addEventListener("click", load);
    root.append(el("div", { className: "toolbar" }, [el("h1", { text: "Cockpit" }),
      el("div", { className: "ask-row fixed" }, [places.length ? pick : null, again])]), stage);
    await load();
  }

  GHM.pages = GHM.pages || {};
  GHM.pages.cockpit = { id: "cockpit", title: "Cockpit", render: render };
})();
