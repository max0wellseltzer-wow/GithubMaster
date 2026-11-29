// The one module that talks to the CLI. Inside the desktop app it calls GithubMaster's Rust commands through Tauri's
// invoke(). In a browser it calls `ghm serve` over HTTP with the token from the link. Pages never call fetch or invoke
// themselves; they call GHM.adapter. It adds GHM.adapter to the global GHM object.
(function () {
  "use strict";
  const GHM = (window.GHM = window.GHM || {});
  const TOKEN_KEY = "ghm.token";

  /** The Tauri core API, present only inside the desktop app (withGlobalTauri is on). */
  function tauriCore() {
    return window.__TAURI__ && window.__TAURI__.core ? window.__TAURI__.core : null;
  }

  function isDesktop() {
    return tauriCore() !== null;
  }

  /** Reads ?token= once, keeps it in localStorage, and removes it from the address bar. */
  function takeTokenFromUrl() {
    const url = new URL(window.location.href);
    const fromUrl = url.searchParams.get("token");
    if (fromUrl) {
      localStorage.setItem(TOKEN_KEY, fromUrl);
      url.searchParams.delete("token");
      const search = url.searchParams.toString();
      window.history.replaceState(null, "", url.pathname + (search ? "?" + search : "") + url.hash);
    }
  }

  function storedToken() {
    try {
      return localStorage.getItem(TOKEN_KEY) || "";
    } catch (err) {
      return "";
    }
  }

  /** Makes an Error that says what went wrong in plain words. */
  function failure(message, code) {
    const err = new Error(message);
    err.code = code || "failed";
    return err;
  }

  /** Turns a rejected invoke() or an Error into a message a person can read. */
  function messageOf(err) {
    if (typeof err === "string") return err;
    if (err && err.message) return err.message;
    return "Something went wrong.";
  }

  async function readBody(res) {
    const text = await res.text();
    let body = null;
    try {
      body = text ? JSON.parse(text) : null;
    } catch (err) {
      body = null;
    }
    if (res.status === 401 || res.status === 403) {
      throw failure("The token is missing or wrong. Open the link that ghm serve printed.", "auth");
    }
    if (!res.ok) {
      throw failure((body && body.error) || "The server answered with status " + res.status + ".");
    }
    if (body === null) {
      throw failure("The server did not send JSON.");
    }
    return body;
  }

  async function httpCall(url, init) {
    const headers = Object.assign({ "X-GHM-Token": storedToken() }, (init && init.headers) || {});
    let res;
    try {
      res = await fetch(url, Object.assign({}, init, { headers: headers, cache: "no-store" }));
    } catch (err) {
      throw failure("Cannot reach ghm serve. Is it still running?", "offline");
    }
    return readBody(res);
  }

  /** Runs `ghm api <name> <args>` and returns its JSON. */
  async function api(name, args) {
    const list = args || [];
    if (isDesktop()) {
      try {
        return await tauriCore().invoke("ghm_api", { name: name, args: list });
      } catch (err) {
        throw failure(messageOf(err));
      }
    }
    const qs = new URLSearchParams();
    list.forEach(function (a) {
      qs.append("arg", a);
    });
    const query = qs.toString();
    return httpCall("api/" + encodeURIComponent(name) + (query ? "?" + query : ""), { method: "GET" });
  }

  /** Runs an action such as ["doctor", "/abs/ws"] and returns {code, output}. */
  /** Actions that change a workspace. After one of these the desktop app re-checks its workspaces at once. */
  const CHANGING = ["track", "untrack", "new", "apply", "uninstall"];

  async function run(args) {
    if (isDesktop()) {
      let result;
      try {
        result = await tauriCore().invoke("ghm_run", { args: args });
      } catch (err) {
        throw failure(messageOf(err));
      }
      if (CHANGING.indexOf(args[0]) !== -1) {
        tauriCore().invoke("monitor_refresh").catch(function () {});
      }
      return result;
    }
    return httpCall("api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ args: args }),
    });
  }

  /** Calls a desktop-only command such as settings_get or secret_get. Browser mode refuses, with a plain reason. */
  async function desktopCall(command, payload) {
    if (!isDesktop()) {
      throw failure("This works only in the desktop app.", "browser");
    }
    try {
      return await tauriCore().invoke(command, payload || {});
    } catch (err) {
      throw failure(messageOf(err));
    }
  }

  takeTokenFromUrl();

  GHM.adapter = {
    api: api,
    run: run,
    desktopCall: desktopCall,
    isDesktop: isDesktop,
    messageOf: messageOf,
    mode: function () {
      return isDesktop() ? "desktop" : "browser";
    },
  };
})();
