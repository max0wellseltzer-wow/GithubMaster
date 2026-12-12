// The Stacks page: the stack builder. Pick a workspace and a stack, switch pieces of the stack off or add pieces to it,
// look at the plan the CLI would make, and then apply it. Switched-off pieces become --without, added ones --with.
// It registers itself as GHM.pages.stacks.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;

  /** A piece is named by its last part, such as rtk.base. The CLI accepts that name. */
  function lastPart(path) {
    const parts = String(path).split("/");
    return parts[parts.length - 1];
  }

  /** The --without and --with arguments for the choices the page holds. */
  function pieceArgs(choices) {
    const args = [];
    choices.without.forEach(function (name) { args.push("--without", name); });
    choices.withAdded.forEach(function (name) { args.push("--with", name); });
    return args;
  }

  function pieceRow(name, says, checked, onChange) {
    const box = el("input", {
      attrs: { type: "checkbox", id: "piece-" + name, checked: checked },
      on: { change: onChange },
    });
    return el("li", { className: "piece" }, [
      box,
      el("label", { attrs: { for: "piece-" + name } }, [
        el("strong", { text: name }),
        says ? el("span", { className: "hint", text: " " + says }) : null,
      ]),
    ]);
  }

  async function render(root) {
    const [status, stacks, pieces] = await Promise.all([
      GHM.adapter.api("status"),
      GHM.adapter.api("stacks"),
      GHM.adapter.api("pieces"),
    ]);
    const repos = status.workspaces || [];
    if (repos.length === 0) {
      root.replaceChildren(
        el("h1", { text: "Stacks" }),
        GHM.dom.notice("info", "Track a workspace first on the Add workspace page. A stack is applied to a workspace.")
      );
      return;
    }
    const sayOf = new Map(pieces.map(function (p) { return [p.name, p.says]; }));
    const output = el("div", { className: "out", attrs: { "aria-live": "polite" } });
    const choices = { without: [], withAdded: [] };

    const repoSelect = el("select", { className: "input", attrs: { id: "stack-repo" } },
      repos.map(function (ws) { return el("option", { text: ws.name + " (" + ws.path + ")", attrs: { value: ws.path } }); }));
    const stackSelect = el("select", { className: "input", attrs: { id: "stack-name" } },
      stacks.map(function (s) { return el("option", { text: s.name + ": " + s.for, attrs: { value: s.name } }); }));
    const stackPieces = el("ul", { className: "pieces", attrs: { "aria-label": "Pieces in this stack" } });
    const extraPieces = el("ul", { className: "pieces", attrs: { "aria-label": "Pieces not in this stack" } });

    function currentStack() {
      return stacks.find(function (s) { return s.name === stackSelect.value; }) || stacks[0];
    }

    function drawPieces() {
      const stack = currentStack();
      const inStack = new Set(stack.pieces.map(lastPart));
      choices.without = [];
      choices.withAdded = [];
      stackPieces.replaceChildren(...stack.pieces.map(function (path) {
        const name = lastPart(path);
        return pieceRow(name, sayOf.get(name), true, function (event) {
          const others = choices.without.filter(function (n) { return n !== name; });
          choices.without = event.target.checked ? others : others.concat([name]);
        });
      }));
      const others = pieces.filter(function (p) { return !inStack.has(p.name); });
      extraPieces.replaceChildren(...others.map(function (p) {
        return pieceRow(p.name, p.says, false, function (event) {
          const rest = choices.withAdded.filter(function (n) { return n !== p.name; });
          choices.withAdded = event.target.checked ? rest.concat([p.name]) : rest;
        });
      }));
    }

    async function showPlan() {
      output.replaceChildren(GHM.dom.notice("info", "Working out the plan."));
      try {
        const plan = await GHM.adapter.api("plan", [repoSelect.value, stackSelect.value].concat(pieceArgs(choices)));
        output.replaceChildren(
          el("h2", { text: "The plan" }),
          el("ul", { className: "plan" }, (plan.lines || []).map(function (line) { return el("li", { text: line }); }))
        );
      } catch (err) {
        output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
      }
    }

    const applyButton = el("button", { className: "btn primary", attrs: { type: "button" } });
    GHM.dom.twoStep(applyButton, "Apply this stack", async function () {
      output.replaceChildren(GHM.dom.notice("info", "Applying. This can take a minute."));
      try {
        const args = ["apply", repoSelect.value, stackSelect.value].concat(pieceArgs(choices));
        GHM.dom.showResult(output, await GHM.adapter.run(args));
      } catch (err) {
        output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
      }
    });

    stackSelect.addEventListener("change", function () {
      drawPieces();
      output.replaceChildren();
    });
    repoSelect.addEventListener("change", function () { output.replaceChildren(); });

    const planButton = el("button", {
      className: "btn",
      text: "Show the plan",
      attrs: { type: "button" },
      on: { click: showPlan },
    });

    root.replaceChildren(
      el("h1", { text: "Stacks" }),
      el("p", { className: "lead", text: "A stack is a starting set of pieces. Switch off what you do not want, add what you do, then look at the plan before you apply it." }),
      el("section", { className: "panel" }, [
        el("div", { className: "field" }, [el("label", { text: "Workspace", attrs: { for: "stack-repo" } }), repoSelect]),
        el("div", { className: "field" }, [el("label", { text: "Stack", attrs: { for: "stack-name" } }), stackSelect]),
      ]),
      el("section", { className: "panel" }, [
        el("h2", { text: "Pieces in this stack" }),
        el("p", { className: "hint", text: "Untick a piece to leave it out of the plan." }),
        stackPieces,
      ]),
      el("details", { className: "panel" }, [
        el("summary", { text: "Add pieces that are not in this stack" }),
        el("p", { className: "hint", text: "Tick a piece to add it to the plan." }),
        extraPieces,
      ]),
      el("div", { className: "actions" }, [planButton, applyButton]),
      output
    );
    drawPieces();
  }

  GHM.pages = GHM.pages || {};
  GHM.pages.stacks = { id: "stacks", title: "Stacks", desktopOnly: false, render: render };
})();
