// The Usage page: for a chosen workspace, the tokens used per week as a bar chart and per session as a table.
// Sessions over the token limit are marked in words as well as colour. It registers itself as GHM.pages.usage.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;
  const DEFAULT_LIMIT = 2000000;

  /** Reads the token limit from the desktop settings; the browser uses the default. */
  async function tokenLimit() {
    if (!GHM.adapter.isDesktop()) return DEFAULT_LIMIT;
    try {
      const settings = await GHM.adapter.desktopCall("settings_get");
      return settings.token_alert || DEFAULT_LIMIT;
    } catch (err) {
      return DEFAULT_LIMIT;
    }
  }

  /** Keys that are not one of the usual columns, shown as "key: value" text so nothing the CLI prints is lost. */
  function extraText(session) {
    const known = new Set(["session", "start", "tokens", "input", "output", "cache_read", "cache_write"]);
    return Object.keys(session)
      .filter(function (k) { return !known.has(k); })
      .map(function (k) { return k + ": " + (typeof session[k] === "object" ? JSON.stringify(session[k]) : session[k]); })
      .join("; ");
  }

  function sessionTable(sessions, limit) {
    const rows = sessions.slice().sort(function (a, b) { return (b.tokens || 0) - (a.tokens || 0); }).slice(0, 50);
    const head = ["Session", "Started", "Tokens", "Input", "Output", "Cache read", "Cache write", "Other", "Limit"];
    return el("div", { className: "table-wrap" }, [el("table", { className: "data" }, [
      el("thead", {}, [el("tr", {}, head.map(function (h) { return el("th", { text: h, attrs: { scope: "col" } }); }))]),
      el("tbody", {}, rows.map(function (s) {
        const over = (s.tokens || 0) > limit;
        return el("tr", { className: over ? "over" : "" }, [
          el("td", { text: s.session || "" }),
          el("td", { text: s.start ? GHM.dom.fmtDate(s.start) : "" }),
          el("td", { text: GHM.dom.fmtNumber(s.tokens) }),
          el("td", { text: GHM.dom.fmtNumber(s.input) }),
          el("td", { text: GHM.dom.fmtNumber(s.output) }),
          el("td", { text: GHM.dom.fmtNumber(s.cache_read) }),
          el("td", { text: GHM.dom.fmtNumber(s.cache_write) }),
          el("td", { text: extraText(s) }),
          el("td", { text: over ? "Over the limit" : "" }),
        ]);
      })),
    ])]);
  }

  function weekTable(weeks) {
    return el("div", { className: "table-wrap" }, [el("table", { className: "data" }, [
      el("thead", {}, [el("tr", {}, ["Week", "Tokens", "Sessions"].map(function (h) { return el("th", { text: h, attrs: { scope: "col" } }); }))]),
      el("tbody", {}, weeks.map(function (w) {
        return el("tr", {}, [
          el("td", { text: w.week }),
          el("td", { text: GHM.dom.fmtNumber(w.tokens) }),
          el("td", { text: GHM.dom.fmtNumber(w.sessions) }),
        ]);
      })),
    ])]);
  }

  async function drawUsage(container, repo, limit) {
    container.replaceChildren(GHM.dom.notice("info", "Reading the usage. This can take a moment."));
    const usage = await GHM.adapter.api("usage", [repo]);
    const sessions = usage.sessions || [];
    const weeks = usage.weeks || [];
    const scoreboard = usage.scoreboard || [];
    const total = sessions.reduce(function (sum, s) { return sum + (s.tokens || 0); }, 0);

    const canvas = el("canvas", {
      attrs: {
        role: "img",
        "aria-label": "Bar chart of tokens per week: " + (weeks.length
          ? weeks.map(function (w) { return w.week + " " + GHM.dom.fmtNumber(w.tokens); }).join(", ")
          : "no weeks yet"),
      },
    });
    const chartBox = el("div", { className: "chart" }, [canvas]);

    const parts = [
      el("p", { className: "summary", text: sessions.length + " sessions, " + GHM.dom.fmtNumber(total) + " tokens in all." }),
      scoreboard.length ? el("ul", { className: "scoreboard" }, scoreboard.map(function (line) { return el("li", { text: line }); })) : null,
      el("h2", { text: "Tokens per week" }),
      weeks.length ? chartBox : GHM.dom.notice("info", "No weeks to show yet."),
      weeks.length ? weekTable(weeks) : null,
      el("h2", { text: "Sessions, largest first" }),
      sessions.length ? sessionTable(sessions, limit) : GHM.dom.notice("info", "No sessions found for this workspace."),
      sessions.length > 50 ? el("p", { className: "hint", text: "Only the 50 largest sessions are listed." }) : null,
    ];
    container.replaceChildren(...parts.filter(function (part) { return part !== null; }));
    if (weeks.length) {
      GHM.charts.barChart(canvas, {
        labels: weeks.map(function (w) { return w.week; }),
        values: weeks.map(function (w) { return w.tokens || 0; }),
      });
    }
  }

  async function render(root) {
    const status = await GHM.adapter.api("status");
    const repos = status.workspaces || [];
    if (repos.length === 0) {
      root.replaceChildren(
        el("h1", { text: "Usage" }),
        GHM.dom.notice("info", "Track a workspace first on the Add workspace page. Usage is read for a workspace.")
      );
      return;
    }
    const limit = await tokenLimit();
    const results = el("div", { className: "usage", attrs: { "aria-live": "polite" } });
    const picker = el("select", {
      className: "input",
      attrs: { id: "usage-repo" },
      on: {
        change: function () {
          drawUsage(results, picker.value, limit).catch(function (err) {
            results.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          });
        },
      },
    }, repos.map(function (ws) { return el("option", { text: ws.name + " (" + ws.path + ")", attrs: { value: ws.path } }); }));

    root.replaceChildren(
      el("h1", { text: "Usage" }),
      el("p", { className: "lead", text: "How many tokens the Claude sessions of a workspace used. Sessions over the limit are marked." }),
      el("div", { className: "field" }, [el("label", { text: "Workspace", attrs: { for: "usage-repo" } }), picker]),
      results
    );
    await drawUsage(results, picker.value, limit);
  }

  GHM.pages = GHM.pages || {};
  GHM.pages.usage = { id: "usage", title: "Usage", desktopOnly: false, render: render };
})();
