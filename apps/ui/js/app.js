// The app shell. It builds the navigation, draws the page for the address hash (for example #workspaces), keeps the
// header's mode label and cloud button right, registers the service worker in a browser, and in a browser checks the
// workspaces while the page is open and notifies on a new fault. It runs last, after every page has registered.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;
  const ORDER = ["cockpit", "workspaces", "buttons", "add", "stacks", "usage", "programs", "settings", "keys"];
  const FAULT_CHECK_MS = 5 * 60 * 1000;
  let renderSeq = 0;

  function visiblePages() {
    const desktop = GHM.adapter.isDesktop();
    return ORDER.map(function (id) { return GHM.pages[id]; }).filter(function (p) {
      return p && (!p.desktopOnly || desktop);
    });
  }

  function currentPage() {
    const id = window.location.hash.replace(/^#/, "");
    const pages = visiblePages();
    return pages.find(function (p) { return p.id === id; }) || pages[0];
  }

  /** Builds the navigation links. Each link is a plain hash link, so the keyboard and screen readers work as usual. */
  function buildNav() {
    const list = document.getElementById("nav");
    list.replaceChildren(...visiblePages().map(function (p) {
      return el("li", {}, [el("a", { text: p.title, attrs: { href: "#" + p.id, id: "nav-" + p.id } }, [])]);
    }));
  }

  /** Marks the current page in the navigation. */
  function markCurrent() {
    const page = currentPage();
    visiblePages().forEach(function (p) {
      const link = document.getElementById("nav-" + p.id);
      if (!link) return;
      if (p.id === page.id) {
        link.setAttribute("aria-current", "page");
      } else {
        link.removeAttribute("aria-current");
      }
    });
  }

  /** Shows the number of workspaces with faults beside Workspaces, so a glance at any page shows trouble. */
  async function refreshNav() {
    const link = document.getElementById("nav-workspaces");
    if (!link) return;
    try {
      const status = await GHM.adapter.api("status");
      const broken = (status.workspaces || []).filter(function (ws) { return !ws.alive || (ws.faults || []).length > 0; }).length;
      const old = link.querySelector(".count");
      if (old) old.remove();
      if (broken > 0) {
        link.append(el("span", { className: "count", text: String(broken), attrs: { "aria-label": broken + " with faults" } }));
      }
    } catch (err) {
      /* The page itself shows the error. The navigation stays plain. */
    }
  }

  /** Draws the current page into <main>. A newer request wins, so a quick second click never shows a stale page. */
  async function show() {
    const main = document.getElementById("main");
    const mine = ++renderSeq;
    const page = currentPage();
    markCurrent();
    document.title = page.title + " - GithubMaster";
    main.replaceChildren(el("p", { className: "status", text: "Loading...", attrs: { role: "status" } }));
    const stage = el("div", { className: "page" });
    try {
      await page.render(stage);
      if (mine === renderSeq) main.replaceChildren(stage);
    } catch (err) {
      if (mine !== renderSeq) return;
      if (err && err.code === "auth") {
        main.replaceChildren(
          GHM.dom.notice("bad", GHM.adapter.messageOf(err)),
          el("p", { text: "The link that ghm serve prints ends in ?token=. Open that link once; this page keeps the token." })
        );
      } else {
        main.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
      }
    }
    if (mine === renderSeq) {
      main.focus({ preventScroll: false });
      refreshNav();
    }
  }

  /** In a browser: while the page is open, check the workspaces and notify when a healthy one shows a fault. */
  function watchFaults() {
    if (GHM.adapter.isDesktop()) return;
    let healthyBefore = null;
    async function check() {
      if (document.hidden || !("Notification" in window) || Notification.permission !== "granted") return;
      let list = [];
      try {
        list = (await GHM.adapter.api("status")).workspaces || [];
      } catch (err) {
        return;
      }
      const now = {};
      list.forEach(function (ws) {
        const faults = ws.faults || [];
        const healthy = Boolean(ws.alive) && faults.length === 0;
        now[ws.path] = healthy;
        if (healthyBefore && healthyBefore[ws.path] === true && !healthy) {
          new Notification("Workspace has a fault", {
            body: ws.name + ": " + (faults[0] || "not alive"),
            tag: ws.path,
          });
        }
      });
      healthyBefore = now;
    }
    setInterval(check, FAULT_CHECK_MS);
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden) check();
    });
    check();
  }

  function registerWorker() {
    if (GHM.adapter.isDesktop() || !("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("sw.js").catch(function () {
      /* Without the worker the app still works; it only loads slower offline. */
    });
  }

  function start() {
    const desktop = GHM.adapter.isDesktop();
    document.getElementById("mode").textContent = desktop ? "Desktop app" : "Browser";
    const cloud = document.getElementById("cloud");
    if (cloud) cloud.hidden = desktop;
    buildNav();
    if (!window.location.hash) {
      window.history.replaceState(null, "", "#" + visiblePages()[0].id);
    }
    window.addEventListener("hashchange", show);
    GHM.app = { reload: show, refreshNav: refreshNav };
    registerWorker();
    watchFaults();
    show();
  }

  start();
})();
