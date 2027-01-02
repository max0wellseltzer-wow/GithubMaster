// The Workspaces page: one card per tracked workspace. Each card shows its health, what is wrong, the programs it is
// missing with the command that installs them, and the buttons for the doctor, the Morning check (a chain: pages/buttons.js), installing tools and untracking.
// It registers itself as GHM.pages.workspaces.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;

  /** The health words for a card: a label and a kind ("good" or "bad") that the CSS colours. */
  function verdictOf(ws) {
    if (ws.exists === false) return { label: "Folder missing", kind: "bad" };
    const faults = ws.faults || [];
    if (faults.length > 0) return { label: "Has " + faults.length + (faults.length === 1 ? " fault" : " faults"), kind: "bad" };
    if (!ws.alive) return { label: "Not alive", kind: "bad" };
    return { label: "Healthy", kind: "good" };
  }

  /** Install commands by program name, from `ghm api programs`. A failure gives an empty map, not an error page. */
  async function programsByName() {
    try {
      const list = await GHM.adapter.api("programs");
      return new Map(list.map(function (p) { return [p.name, p]; }));
    } catch (err) {
      return new Map();
    }
  }

  /** The block that lists programs the workspace is missing, with the command for each and an Install tools button. */
  function missingBlock(ws, programs, output) {
    const names = Object.keys(ws.missing || {});
    if (names.length === 0) return null;
    const rows = names.map(function (name) {
      const info = programs.get(name);
      const needed = (ws.missing[name] || []).join(", ");
      return el("li", {}, [
        el("strong", { text: name }),
        " is needed by " + (needed || "a piece") + ". ",
        info && info.command
          ? el("span", {}, ["Install it with ", el("code", { text: info.command })])
          : el("span", { text: "No install command is listed for it." }),
      ]);
    });
    const installButton = el("button", {
      className: "btn",
      text: "Install tools",
      attrs: { type: "button" },
      on: {
        click: async function () {
          output.replaceChildren(GHM.dom.notice("info", "Installing the tools. This can take a few minutes."));
          try {
            GHM.dom.showResult(output, await GHM.adapter.run(["ready", ws.path, "--install-tools"]));
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          }
        },
      },
    });
    return el("section", { className: "missing" }, [
      el("h3", { text: "Programs not installed" }),
      el("ul", {}, rows),
      installButton,
    ]);
  }

  /** What the quick clinicians found (`clinic_findings` of `ghm api status`), and a button that prints it. */
  function clinicBlock(ws, output) {
    const found = ws.clinic_findings || 0;
    if (!found) return null;
    const show = el("button", {
      className: "btn quiet",
      text: "Show them",
      attrs: { type: "button" },
      on: {
        click: async function () {
          output.replaceChildren(GHM.dom.notice("info", "Asking the clinic. Please wait."));
          try {
            GHM.dom.showResult(output, await GHM.adapter.run(["clinic", ws.path, "--only", "acupuncturist,coroner,somnologist"]));
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          }
        },
      },
    });
    return el("p", { className: "clinic" }, ["The clinic found " + found + (found === 1 ? " thing" : " things") + " to look at. ", show]);
  }

  function workspaceCard(ws, index, programs) {
    const verdict = verdictOf(ws);
    const titleId = "ws-title-" + index;
    const output = el("div", { className: "out", attrs: { "aria-live": "polite" } });
    const stacks = (ws.stacks || []).length ? ws.stacks.join(", ") : "none yet";
    const faults = ws.faults || [];
    const doctorButton = el("button", {
      className: "btn",
      text: "Run the doctor",
      attrs: { type: "button" },
      on: {
        click: async function () {
          output.replaceChildren(GHM.dom.notice("info", "Checking the pieces. Please wait."));
          try {
            GHM.dom.showResult(output, await GHM.adapter.run(["doctor", ws.path]));
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          }
        },
      },
    });
    const morningButton = el("button", {
      className: "btn",
      text: "Morning check",
      attrs: { type: "button", title: "The doctor, every clinician and this week's spend, in one go" },
      on: {
        click: async function () {
          output.replaceChildren(GHM.dom.notice("info", "Running the Morning check. This can take a minute."));
          try {
            const result = await GHM.adapter.run(["chain", "run", "morning", ws.path, "--json"]);
            const report = GHM.buttons.reportOf(result);
            output.replaceChildren(report ? GHM.buttons.reportBlock(report) : GHM.dom.resultBlock(result));
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          }
        },
      },
    });
    const untrackButton = el("button", { className: "btn quiet", attrs: { type: "button" } });
    GHM.dom.twoStep(untrackButton, "Untrack", async function () {
      try {
        const result = await GHM.adapter.run(["untrack", ws.path]);
        if (result.code === 0) {
          GHM.app.reload();
        } else {
          GHM.dom.showResult(output, result);
        }
      } catch (err) {
        output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
      }
    });

    return el("article", { className: "card", attrs: { "aria-labelledby": titleId } }, [
      el("header", { className: "card-head" }, [
        el("h2", { text: ws.name || ws.path, attrs: { id: titleId } }),
        el("span", { className: "badge " + verdict.kind, text: verdict.label }),
      ]),
      el("p", { className: "path" }, [el("code", { text: ws.path })]),
      el("p", { className: "meta", text: "Stacks: " + stacks + (ws.preset ? ". Preset: " + ws.preset : "") }),
      faults.length
        ? el("section", {}, [
            el("h3", { text: "What is wrong" }),
            el("ul", { className: "faults" }, faults.map(function (line) { return el("li", { text: line }); })),
          ])
        : null,
      missingBlock(ws, programs, output),
      clinicBlock(ws, output),
      el("div", { className: "actions" }, [doctorButton, morningButton, el("a", { className: "btn quiet", text: "More buttons", attrs: { href: "#buttons" } }), untrackButton]),
      output,
    ]);
  }

  async function render(root) {
    const status = await GHM.adapter.api("status");
    const programs = await programsByName();
    const list = status.workspaces || [];
    const broken = list.filter(function (ws) { return verdictOf(ws).kind === "bad"; }).length;

    const refresh = el("button", {
      className: "btn",
      text: "Check again",
      attrs: { type: "button" },
      on: { click: function () { GHM.app.reload(); } },
    });

    const summary = list.length === 0
      ? "No workspaces are tracked yet. Use Add workspace to track a folder."
      : list.length + (list.length === 1 ? " workspace" : " workspaces") + " tracked. " +
        (broken === 0 ? "All are healthy." : broken + " need attention.");

    root.replaceChildren(
      el("h1", { text: "Workspaces" }),
      el("p", { className: "lead", text: "A workspace is a folder that Claude sessions work in. Each card shows whether its pieces work." }),
      el("div", { className: "toolbar" }, [el("p", { className: "summary", text: summary }), refresh]),
      el("div", { className: "cards" }, list.map(function (ws, i) { return workspaceCard(ws, i, programs); }))
    );
  }

  GHM.pages = GHM.pages || {};
  GHM.pages.workspaces = { id: "workspaces", title: "Workspaces", desktopOnly: false, render: render };
})();
