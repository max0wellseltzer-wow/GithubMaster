// The Keys page (desktop app only). Stores API keys such as ANTHROPIC_API_KEY in the operating system's keychain through
// the secret_* commands. Only the names are remembered here, in the browser's storage; the values never are.
// It registers itself as GHM.pages.keys.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;
  const NAMES_KEY = "ghm.keyNames";
  const SUGGESTED = ["ANTHROPIC_API_KEY"];

  function savedNames() {
    try {
      const list = JSON.parse(localStorage.getItem(NAMES_KEY) || "[]");
      return Array.isArray(list) ? list : [];
    } catch (err) {
      return [];
    }
  }

  function rememberName(name) {
    const names = Array.from(new Set(savedNames().concat([name])));
    localStorage.setItem(NAMES_KEY, JSON.stringify(names));
  }

  function forgetName(name) {
    localStorage.setItem(NAMES_KEY, JSON.stringify(savedNames().filter(function (n) { return n !== name; })));
  }

  function keyRow(name, output, redraw) {
    const state = el("span", { className: "badge", text: "Checking" });
    const shown = el("input", { className: "input mono", attrs: { type: "text", readonly: true, "aria-label": "Value of " + name, hidden: true } });
    let hideTimer = null;

    GHM.adapter.desktopCall("secret_get", { name: name }).then(function (value) {
      state.textContent = value === null ? "Not stored" : "Stored";
      state.className = "badge " + (value === null ? "bad" : "good");
    }).catch(function (err) {
      state.textContent = GHM.adapter.messageOf(err);
      state.className = "badge bad";
    });

    const show = el("button", {
      className: "btn quiet",
      text: "Show",
      attrs: { type: "button" },
      on: {
        click: async function () {
          try {
            const value = await GHM.adapter.desktopCall("secret_get", { name: name });
            shown.value = value === null ? "" : value;
            shown.hidden = false;
            clearTimeout(hideTimer);
            hideTimer = setTimeout(function () { shown.value = ""; shown.hidden = true; }, 20000);
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          }
        },
      },
    });
    const remove = el("button", { className: "btn quiet", attrs: { type: "button" } });
    GHM.dom.twoStep(remove, "Delete", async function () {
      try {
        await GHM.adapter.desktopCall("secret_delete", { name: name });
        forgetName(name);
        output.replaceChildren(GHM.dom.notice("good", name + " was deleted from the keychain."));
        redraw();
      } catch (err) {
        output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
      }
    });
    return el("li", { className: "key-row" }, [
      el("div", { className: "key-head" }, [el("code", { text: name }), state, show, remove]),
      shown,
    ]);
  }

  function addForm(output, redraw) {
    const name = el("input", { className: "input mono", attrs: { id: "key-name", type: "text", value: "ANTHROPIC_API_KEY", autocomplete: "off", required: true, "aria-describedby": "key-name-hint" } });
    const value = el("input", { className: "input mono", attrs: { id: "key-value", type: "password", autocomplete: "new-password", required: true, "aria-describedby": "key-value-hint" } });
    return el("form", {
      className: "panel",
      on: {
        submit: async function (event) {
          event.preventDefault();
          try {
            await GHM.adapter.desktopCall("secret_set", { name: name.value.trim(), value: value.value });
            rememberName(name.value.trim());
            value.value = "";
            output.replaceChildren(GHM.dom.notice("good", "Saved in the keychain."));
            redraw();
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          }
        },
      },
    }, [
      el("h2", { text: "Store a key" }),
      el("div", { className: "field" }, [el("label", { text: "Name", attrs: { for: "key-name" } }), name,
        el("p", { className: "hint", text: "Letters, digits, dots, dashes and underscores.", attrs: { id: "key-name-hint" } })]),
      el("div", { className: "field" }, [el("label", { text: "Value", attrs: { for: "key-value" } }), value,
        el("p", { className: "hint", text: "The value goes straight to the keychain. It is not written to any file.", attrs: { id: "key-value-hint" } })]),
      el("button", { className: "btn primary", text: "Save in keychain", attrs: { type: "submit" } }),
    ]);
  }

  async function render(root) {
    if (!GHM.adapter.isDesktop()) {
      root.replaceChildren(el("h1", { text: "Keys" }), GHM.dom.notice("info", "Keys are kept in the desktop app's keychain. Open the desktop app to use this page."));
      return;
    }
    const output = el("div", { className: "out", attrs: { "aria-live": "polite" } });
    const listBox = el("ul", { className: "keys" });
    function redraw() {
      const names = Array.from(new Set(SUGGESTED.concat(savedNames())));
      listBox.replaceChildren(...names.map(function (n) { return keyRow(n, output, redraw); }));
    }
    root.replaceChildren(
      el("h1", { text: "Keys" }),
      el("p", { className: "lead", text: "API keys are kept in your system's keychain: Keychain on macOS, Credential Manager on Windows, Secret Service on Linux. They are not written to any file." }),
      listBox,
      addForm(output, redraw),
      output
    );
    redraw();
  }

  GHM.pages = GHM.pages || {};
  GHM.pages.keys = { id: "keys", title: "Keys", desktopOnly: true, render: render };
})();
