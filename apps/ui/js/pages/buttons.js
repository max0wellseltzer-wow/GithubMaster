// The Buttons page: the one place to run, make and change buttons. A button is a chain: a named list of steps run one
// after another on a workspace (`ghm chain`, loadout/chainGHM.py). Simple view: big buttons, and a maker that picks
// steps from plain phrases. Advanced view (a switch, remembered): the command behind every step, a step typed as a
// command, a button written as one sentence (`ghm compile`), run at every session start (`ghm chain on`), and a
// command box (it runs only what `ghm serve` would, and asks twice before a command that changes things). The page
// only asks; the fence on what a step may be is chainGHM.check(), on the computer.
// It registers itself as GHM.pages.buttons.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;
  const WS_KEY = "ghm.buttons.workspace";
  const ADVANCED_KEY = "ghm.buttons.advanced";
  const STATES = {
    ok: { kind: "good", text: "All good." },
    findings: { kind: "amber", text: "It ran, and found things to look at." },
    stopped: { kind: "bad", text: "It stopped before the end." },
  };
  const EVERY = "*";          // the workspace list's last choice: every tracked workspace (ghm chain run <name> --all)
  const NO_WORKSPACE = "Choose a workspace first. If the list is empty, add one on the Add workspace page.";

  /** Whether a typed command only looks. Anything else is treated as changing things and asks for a second click. */
  function onlyLooks(words) {
    if (["doctor", "clinic", "usage", "plan"].indexOf(words[0]) !== -1) return true;
    if (words[0] === "ready") return words.indexOf("--install-tools") === -1;
    if (words[0] === "compile") return words.indexOf("--save") === -1;
    return words[0] === "chain" && words[1] === "list";
  }

  function remembered(key) {
    try { return localStorage.getItem(key) || ""; } catch (err) { return ""; }
  }

  function remember(key, value) {
    try { localStorage.setItem(key, value); } catch (err) { /* private mode: the choice lasts for this visit */ }
  }

  function commandOf(words) {
    return "ghm " + words.map(function (w) { return /[\s"']/.test(w) ? JSON.stringify(w) : w; }).join(" ");
  }

  /** A name the CLI accepts, made from a label: a-z, 0-9 and -, at most 40. */
  function nameFrom(label) {
    return label.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40);
  }

  /** Splits a typed command into words: spaces separate, double or single quotes keep a part together. */
  function wordsOf(text) {
    const found = text.match(/"[^"]*"|'[^']*'|\S+/g) || [];
    const words = found.map(function (w) { return /^(".*"|'.*')$/.test(w) ? w.slice(1, -1) : w; });
    return words[0] === "ghm" ? words.slice(1) : words;
  }

  /** What a chain run printed with --json, or null when it printed something else (a refusal, for example). */
  function reportOf(result) {
    try {
      const report = JSON.parse(result.output);
      return report && Array.isArray(report.steps) ? report : null;
    } catch (err) {
      return null;
    }
  }

  /** One run, drawn: the verdict in plain words, then each step with what it printed folded under it. */
  function reportBlock(report) {
    const state = STATES[report.state] || STATES.stopped;
    const notRun = report.of - report.steps.length;
    return el("div", { className: "result " + state.kind }, [
      el("p", { className: "result-title", text: state.text + (notRun > 0 ? " " + notRun + " step(s) after it did not run." : "") }),
      el("ol", { className: "steps" }, report.steps.map(function (step) {
        const mark = step.state === "ok" ? "ok" : step.state === "findings" ? "look" : "stopped";
        return el("li", {}, [
          el("details", { attrs: { open: step.state !== "ok" } }, [
            el("summary", {}, [el("span", { className: "badge state-" + step.state, text: mark }), " ", step.phrase]),
            el("pre", { className: "output", attrs: { tabindex: "0" }, text: step.output || "(no output)" }),
          ]),
        ]);
      })),
    ]);
  }

  /** A run on every tracked workspace, drawn: one block per workspace, its folder above it. */
  function allBlocks(result) {
    try {
      const report = JSON.parse(result.output);
      if (!report || !Array.isArray(report.workspaces)) return null;
      return report.workspaces.map(function (row) {
        return el("div", { className: "per-workspace" }, [el("p", { className: "path", text: row.workspace }), reportBlock(row)]);
      });
    } catch (err) {
      return null;
    }
  }

  async function runInto(out, args, waiting) {
    out.replaceChildren(GHM.dom.notice("info", waiting));
    try {
      const result = await GHM.adapter.run(args);
      const chainRun = args[0] === "chain" && args[1] === "run";
      const blocks = chainRun ? allBlocks(result) : null;
      const report = chainRun && !blocks ? reportOf(result) : null;
      out.replaceChildren(...(blocks || [report ? reportBlock(report) : GHM.dom.resultBlock(result)]));
      return result;
    } catch (err) {
      out.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
      return null;
    }
  }

  /** One button as a card: its label, its steps, Run, and (your own) Delete. Advanced adds commands and the trigger. */
  function card(chain, view) {
    const out = el("div", { className: "out", attrs: { "aria-live": "polite" } });
    const go = el("button", { className: "btn primary big", attrs: { type: "button" } });
    const needsPlace = chain.steps.some(function (step) { return step.words.indexOf("{ws}") !== -1; });
    const start = function () {
      if (view.everywhere && needsPlace) {
        runInto(out, ["chain", "run", chain.name, "--all", "--json"], "Running " + chain.label + " on every workspace. This can take a while.")
          .then(function (done) { if (done) view.noteRun(); });
        return;
      }
      if (needsPlace && !view.workspace()) {
        out.replaceChildren(GHM.dom.notice("bad", NO_WORKSPACE));
        return;
      }
      runInto(out, ["chain", "run", chain.name, view.workspace() || ".", "--json"], "Running " + chain.label + ". This can take a minute.")
        .then(function (done) { if (done) view.noteRun(); });
    };
    const last = chain.last && chain.last[view.workspace()];
    const lastLine = last ? el("p", { className: "hint last-run" }, [
      "Last run here: ", el("span", { className: "badge state-" + last.state, text: last.state === "ok" ? "ok" : last.state === "findings" ? "look" : "stopped" }),
      " " + GHM.dom.fmtDate(last.at),
    ]) : null;
    const asSentence = el("button", {
      className: "btn quiet", text: "Copy as a sentence", attrs: { type: "button" },
      on: {
        click: async function () {
          try {
            await navigator.clipboard.writeText(chain.sentence);
            out.replaceChildren(GHM.dom.notice("good", "Copied. Paste it into Write a button as one sentence, on this or another computer."));
          } catch (err) {
            out.replaceChildren(GHM.dom.notice("info", chain.sentence));
          }
        },
      },
    });
    if (chain.changes) {
      GHM.dom.twoStep(go, chain.label, start);
    } else {
      go.textContent = chain.label;
      go.addEventListener("click", start);
    }
    const remove = el("button", { className: "btn quiet", attrs: { type: "button" } });
    GHM.dom.twoStep(remove, "Delete", async function () {
      if (await runInto(out, ["chain", "delete", chain.name], "Deleting.")) view.redraw();
    });
    const copy = el("button", {
      className: "btn quiet", text: "Copy and change", attrs: { type: "button" },
      on: { click: function () { view.edit(chain); } },
    });
    const atStart = chain.starts.indexOf(view.workspace()) !== -1;
    const trigger = el("button", {
      className: "btn quiet", attrs: { type: "button" },
      text: atStart ? "Stop running it at session start" : "Run it at every session start here",
      on: {
        click: async function () {
          const done = await runInto(out, ["chain", atStart ? "off" : "on", chain.name, view.workspace()], "Changing the workspace's start.");
          if (done && done.code === 0) view.redraw();
        },
      },
    });
    return el("section", { className: "card button-card", attrs: { "aria-label": chain.label } }, [
      go,
      el("p", { className: "hint", text: chain.changes ? "Changes things: click twice." : "Only looks: changes nothing." }),
      lastLine,
      el("ol", { className: "steps" }, chain.steps.map(function (step) {
        return el("li", {}, [step.phrase, view.advanced ? el("code", { className: "cmd", text: commandOf(step.words) }) : null]);
      })),
      el("div", { className: "actions" }, [
        copy,
        chain.starter ? null : remove,
        view.advanced ? asSentence : null,
        view.advanced && !chain.changes && view.workspace() ? trigger : null,
      ]),
      view.advanced && chain.starts.length ? el("p", { className: "hint", text: "Runs at session start in: " + chain.starts.join(", ") }) : null,
      out,
    ]);
  }

  /** The maker: a label and a list of steps picked from the phrases; in advanced a step can be typed as a command. */
  function maker(doc, view) {
    const out = el("div", { className: "out", attrs: { "aria-live": "polite" } });
    const label = el("input", {
      className: "input",
      attrs: { id: "button-label", type: "text", required: true, maxlength: 60, autocomplete: "off", placeholder: "For example: Friday check" },
    });
    const rows = el("ol", { className: "steps maker-steps" });

    function addRow(words) {
      const known = doc.phrases.find(function (p) { return words && p.words.join("\u0000") === words.join("\u0000"); });
      const pick = el("select", { className: "input", attrs: { "aria-label": "Step" } },
        doc.phrases.map(function (p) {
          return el("option", { text: p.phrase + (p.changes ? " (changes things)" : ""), attrs: { value: p.phrase, title: p.what } });
        }).concat(view.advanced ? [el("option", { text: "A command I type...", attrs: { value: "" } })] : []));
      const typed = el("input", {
        className: "input mono", attrs: { type: "text", "aria-label": "The step as a ghm command", placeholder: "usage {ws} --last 40" },
      });
      pick.value = known ? known.phrase : words ? "" : doc.phrases[0].phrase;
      typed.value = words && !known ? words.join(" ") : "";
      typed.hidden = pick.value !== "";
      let last = pick.value;
      pick.addEventListener("change", function () {
        const was = doc.phrases.find(function (p) { return p.phrase === last; });
        if (pick.value === "" && was && !typed.value) typed.value = was.words.join(" ");   // its options, ready to edit
        typed.hidden = pick.value !== "";
        last = pick.value;
      });
      const row = el("li", {}, [
        pick, typed,
        el("button", { className: "btn quiet", text: "Remove", attrs: { type: "button" }, on: { click: function () { row.remove(); } } }),
      ]);
      row.stepText = function () { return pick.value || typed.value.trim(); };
      rows.append(row);
    }

    const form = el("form", {
      className: "panel", attrs: { "aria-labelledby": "maker-title", id: "maker" },
      on: {
        submit: async function (event) {
          event.preventDefault();
          const steps = Array.from(rows.children).map(function (row) { return row.stepText(); }).filter(Boolean);
          const name = nameFrom(label.value);
          if (!name || !steps.length) {
            out.replaceChildren(GHM.dom.notice("bad", "Give the button a name with a letter or a number in it, and at least one step."));
            return;
          }
          const args = ["chain", "save", name, "--label", label.value.trim()];
          steps.forEach(function (step) { args.push("--step", step); });
          const done = await runInto(out, args, "Saving the button.");
          if (done && done.code === 0) view.redraw();
        },
      },
    }, [
      el("h2", { text: "Make a button", attrs: { id: "maker-title" } }),
      el("p", { className: "hint", text: "Name it, pick what it does in order, and save. It then appears above, for every workspace. Saving under a name you already used replaces that button." }),
      el("div", { className: "field" }, [el("label", { text: "Name on the button", attrs: { for: "button-label" } }), label]),
      el("p", { className: "hint", text: "Steps, first to last:" }),
      rows,
      el("div", { className: "actions" }, [
        el("button", { className: "btn", text: "Add a step", attrs: { type: "button" }, on: { click: function () { addRow(null); } } }),
        el("button", { className: "btn primary", text: "Save button", attrs: { type: "submit" } }),
      ]),
      out,
    ]);
    form.load = function (chain) {
      label.value = chain.starter ? chain.label + " (mine)" : chain.label;
      rows.replaceChildren();
      chain.steps.forEach(function (step) { addRow(step.words); });
      form.scrollIntoView({ block: "start" });
      label.focus();
    };
    addRow(null);
    return form;
  }

  /** Advanced: a button written as one sentence. Shown first; saved only with the second button. */
  function sentenceForm(view) {
    const out = el("div", { className: "out", attrs: { "aria-live": "polite" } });
    const text = el("input", {
      className: "input", attrs: { id: "sentence", type: "text", autocomplete: "off", placeholder: "Friday check: check health, then what did I spend" },
    });
    const ask = function (keep) {
      return async function () {
        if (!text.value.trim()) return;
        const done = await runInto(out, ["compile", text.value.trim()].concat(keep ? ["--save"] : []), keep ? "Saving." : "Reading the sentence.");
        if (keep && done && done.code === 0) view.redraw();
      };
    };
    return el("section", { className: "panel", attrs: { "aria-labelledby": "sentence-title" } }, [
      el("h2", { text: "Write a button as one sentence", attrs: { id: "sentence-title" } }),
      el("div", { className: "field" }, [
        el("label", { text: "Name, a colon, then the steps", attrs: { for: "sentence" } }), text,
        el("p", { className: "hint", text: "Separate steps with a comma or the word then. A step is a phrase from the list, or a ghm command." }),
      ]),
      el("div", { className: "actions" }, [
        el("button", { className: "btn", text: "Show what it would be", attrs: { type: "button" }, on: { click: ask(false) } }),
        el("button", { className: "btn primary", text: "Save it", attrs: { type: "button" }, on: { click: ask(true) } }),
      ]),
      out,
    ]);
  }

  /** Advanced: one ghm command, typed. The computer still refuses what a dashboard may not run. */
  function commandBox(view) {
    const out = el("div", { className: "out", attrs: { "aria-live": "polite" } });
    const text = el("input", {
      className: "input mono", attrs: { id: "command", type: "text", autocomplete: "off", spellcheck: "false", placeholder: "clinic {ws} --only pharmacist,coroner" },
    });
    const go = el("button", { className: "btn primary", text: "Run", attrs: { type: "submit" } });
    let armed = "";
    let timer = null;
    function disarm() {
      armed = "";
      go.textContent = "Run";
      go.classList.remove("armed");
    }
    text.addEventListener("input", disarm);
    return el("form", {
      className: "panel", attrs: { "aria-labelledby": "command-title" },
      on: {
        submit: function (event) {
          event.preventDefault();
          const typedWords = wordsOf(text.value);
          if (!typedWords.length) return;
          if (view.served.indexOf(typedWords[0]) === -1) {
            out.replaceChildren(GHM.dom.notice("bad", "This box runs only: " + view.served.join(", ") + ". For everything else, run ghm console in a terminal."));
            return;
          }
          if (typedWords.indexOf("{ws}") !== -1 && !view.workspace()) {
            out.replaceChildren(GHM.dom.notice("bad", view.everywhere ? "Choose one workspace above: {ws} stands for one folder." : NO_WORKSPACE));
            return;
          }
          const words = typedWords.map(function (w) { return w === "{ws}" ? view.workspace() : w; });
          if (!onlyLooks(words) && armed !== text.value) {
            armed = text.value;
            go.textContent = "This changes things. Click again to confirm";
            go.classList.add("armed");
            clearTimeout(timer);
            timer = setTimeout(disarm, 5000);
            return;
          }
          clearTimeout(timer);
          disarm();
          runInto(out, words, "Running " + commandOf(words) + ".");
        },
      },
    }, [
      el("h2", { text: "Command box", attrs: { id: "command-title" } }),
      el("div", { className: "field" }, [
        el("label", { text: "One ghm command", attrs: { for: "command" } }), text,
        el("p", { className: "hint", text: "{ws} stands for the workspace chosen above. For everything else, run ghm console in a terminal." }),
      ]),
      go,
      out,
    ]);
  }

  /** One GHM process (ghm press): code walks it on this computer, or git holds the press until a cloud session takes it. */
  function processCard(one, view) {
    const out = el("div", { className: "out", attrs: { "aria-live": "polite" } });
    const go = el("button", { className: "btn primary big", attrs: { type: "button" } });
    const away = el("button", { className: "btn quiet", attrs: { type: "button" } });
    const start = function (more, waiting) {
      if (!view.workspace()) {
        out.replaceChildren(GHM.dom.notice("bad", view.everywhere ? "Choose one workspace above: a process works on one." : NO_WORKSPACE));
        return;
      }
      runInto(out, ["press", one.name, "--ws", view.workspace()].concat(more), waiting).then(function (done) {
        if (done && /^YOURS /m.test(done.output)) {
          out.append(GHM.dom.notice("info", "The next step needs Claude. Open a session in this workspace and type: /press " + one.name));
        }
      });
    };
    GHM.dom.twoStep(go, one.name, function () { start([], "Running " + one.name + ". This can take several minutes."); });
    GHM.dom.twoStep(away, "Do it in the cloud", function () { start(["--on", "cloud"], "Leaving the press for the cloud."); });
    return el("section", { className: "card process-card", attrs: { "aria-label": one.name } }, [
      go,
      el("p", { text: one.label }),
      el("p", { className: "hint", text: "Steps: " + one.steps + ". Click twice." }),
      el("div", { className: "actions" }, [away]),
      out,
    ]);
  }

  async function render(root) {
    const answers = await Promise.all([GHM.adapter.api("chains"), GHM.adapter.api("status")]);
    const doc = answers[0];
    const places = (answers[1].workspaces || []).filter(function (w) { return w.exists; });
    const choose = el("select", { className: "input", attrs: { id: "button-ws" } },
      places.map(function (w) { return el("option", { text: w.name + "  (" + w.path + ")", attrs: { value: w.path } }); })
        .concat(places.length > 1 ? [el("option", { text: "Every workspace (" + places.length + ")", attrs: { value: EVERY } })] : []));
    if (remembered(WS_KEY) === EVERY ? places.length > 1 : places.some(function (w) { return w.path === remembered(WS_KEY); })) choose.value = remembered(WS_KEY);
    const advancedBox = el("input", { attrs: { id: "advanced", type: "checkbox" } });
    advancedBox.checked = remembered(ADVANCED_KEY) === "1";
    const form = { current: null };
    const view = {
      advanced: advancedBox.checked,
      served: doc.served || [],
      everywhere: choose.value === EVERY,
      workspace: function () { return choose.value === EVERY ? "" : choose.value || ""; },
      noteRun: function () {            // the cards' "last run" lines are read again; an open result stays where it is
        GHM.adapter.api("chains").then(function (fresh) { doc.chains.forEach(function (c, i) { if (fresh.chains[i]) c.last = fresh.chains[i].last; }); }).catch(function () {});
      },
      redraw: function () { render(root); },
      edit: function (chain) { form.current.load(chain); },
    };
    choose.addEventListener("change", function () { remember(WS_KEY, choose.value); render(root); });
    advancedBox.addEventListener("change", function () { remember(ADVANCED_KEY, advancedBox.checked ? "1" : ""); render(root); });
    form.current = maker(doc, view);

    const parts = [
      el("h1", { text: "Buttons" }),
      el("p", { className: "lead", text: "Press a button and GithubMaster does the steps for you, in order. No commands to learn." }),
      el("div", { className: "toolbar" }, [
        el("div", { className: "field" }, [el("label", { text: "Workspace the buttons work on", attrs: { for: "button-ws" } }), choose]),
        el("div", { className: "field check" }, [advancedBox, el("label", { text: "Advanced: show commands and more", attrs: { for: "advanced" } })]),
      ]),
      places.length ? null : el("p", { className: "notice info", attrs: { role: "status" } }, [
        "No workspace is tracked yet, so most buttons have nothing to work on. ",
        el("a", { text: "Add a workspace", attrs: { href: "#add" } }), ".",
      ]),
      el("div", { className: "cards" }, doc.chains.map(function (chain) { return card(chain, view); })),
      doc.processes ? el("h2", { text: "Whole processes" }) : null,
      doc.processes ? el("div", { className: "cards" }, doc.processes.filter(function (one) { return !one.free; })
        .map(function (one) { return processCard(one, view); })) : null,
      form.current,
      view.advanced ? sentenceForm(view) : null,
      view.advanced ? commandBox(view) : null,
      view.advanced ? el("details", { className: "panel" }, [
        el("summary", { text: "Every step you can use" }),
        el("div", { className: "table-wrap" }, [el("table", { className: "data" }, [
          el("thead", {}, [el("tr", {}, ["Say", "It does", "The command"].map(function (h) { return el("th", { text: h, attrs: { scope: "col" } }); }))]),
          el("tbody", {}, doc.phrases.map(function (p) {
            return el("tr", {}, [el("th", { text: p.phrase, attrs: { scope: "row" } }), el("td", { text: p.what }), el("td", {}, [el("code", { text: commandOf(p.words) })])]);
          })),
        ])]),
        el("p", { className: "hint", text: "A step may start only with: " + doc.chainable.join(", ") + ". Your buttons are kept in chains.txt in GithubMaster's folder on this computer." }),
      ]) : null,
    ];
    root.replaceChildren(...parts.filter(Boolean));
  }

  GHM.buttons = { reportOf: reportOf, reportBlock: reportBlock };     // the Workspaces page draws a button's run with these
  GHM.pages = GHM.pages || {};
  GHM.pages.buttons = { id: "buttons", title: "Buttons", desktopOnly: false, render: render };
})();
