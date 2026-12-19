// The Programs page: the outside programs the pieces run (rtk, graphify, uv and others), whether each is installed,
// the command that installs it, and which pieces need it. It registers itself as GHM.pages.programs.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;

  /** Copies text to the clipboard. Where the clipboard is refused, it says so instead of failing quietly. */
  async function copyText(text, note) {
    try {
      await navigator.clipboard.writeText(text);
      note.textContent = "Copied.";
    } catch (err) {
      note.textContent = "Copy did not work here. Select the command and copy it by hand.";
    }
  }

  function programRow(p) {
    const note = el("span", { className: "hint", attrs: { role: "status" } });
    const copy = el("button", {
      className: "btn quiet",
      text: "Copy command",
      attrs: { type: "button" },
      on: { click: function () { copyText(p.command, note); } },
    });
    return el("tr", {}, [
      el("th", { text: p.name, attrs: { scope: "row" } }),
      el("td", { text: p.what || "" }),
      el("td", { text: p.there ? "Yes" : "No", className: p.there ? "good-text" : "bad-text" }),
      el("td", {}, [p.command ? el("code", { text: p.command }) : el("span", { text: "none listed" }), " ", copy, " ", note]),
      el("td", { text: (p.needed_by || []).join(", ") || "none" }),
    ]);
  }

  async function render(root) {
    const list = await GHM.adapter.api("programs");
    const missing = list.filter(function (p) { return !p.there; }).length;
    root.replaceChildren(
      el("h1", { text: "Programs" }),
      el("p", { className: "lead", text: "The pieces run these programs. Install the ones marked No, then the pieces work." }),
      el("p", { className: "summary", text: missing === 0 ? "All programs are installed." : missing + " not installed yet." }),
      list.length === 0
        ? GHM.dom.notice("info", "No programs are listed.")
        : el("div", { className: "table-wrap" }, [
            el("table", { className: "data" }, [
              el("thead", {}, [el("tr", {}, ["Program", "What it does", "Installed", "Install command", "Needed by"].map(function (h) {
                return el("th", { text: h, attrs: { scope: "col" } });
              }))]),
              el("tbody", {}, list.map(programRow)),
            ]),
          ])
    );
  }

  GHM.pages = GHM.pages || {};
  GHM.pages.programs = { id: "programs", title: "Programs", desktopOnly: false, render: render };
})();
