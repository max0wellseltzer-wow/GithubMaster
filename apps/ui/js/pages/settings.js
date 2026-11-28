// The Settings page. In both modes it shows what this copy of GithubMaster is and how to install it. In the desktop app
// it also sets the CLI command, the background checks, start at login, the file-manager button and updates. In the
// browser it shows the notification switch. It registers itself as GHM.pages.settings.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;

  function labelled(id, text, control, hint) {
    return el("div", { className: "field" }, [
      el("label", { text: text, attrs: { for: id } }),
      control,
      hint ? el("p", { className: "hint", text: hint }) : null,
    ]);
  }

  /** Where the CLI is and how it was found. Shows the reason when it is missing. */
  async function cliBlock(output) {
    const box = el("div", { className: "panel" });
    async function show() {
      try {
        const plan = await GHM.adapter.desktopCall("ghm_cli_info");
        box.replaceChildren(
          el("p", {}, ["The CLI runs as ", el("code", { text: [plan.program].concat(plan.prefix).join(" ") }), "."]),
          el("p", { className: "hint", text: "Found by: " + plan.source + "." })
        );
      } catch (err) {
        box.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
      }
    }
    await show();
    const input = el("input", { className: "input", attrs: { id: "cli-override", type: "text", placeholder: "Leave empty to find it automatically", autocomplete: "off" } });
    try {
      input.value = (await GHM.adapter.desktopCall("settings_get")).ghm_override || "";
    } catch (err) {
      input.value = "";
    }
    const save = el("button", {
      className: "btn",
      text: "Save command",
      attrs: { type: "button" },
      on: {
        click: async function () {
          try {
            const current = await GHM.adapter.desktopCall("settings_get");
            await GHM.adapter.desktopCall("settings_save", { settings: Object.assign({}, current, { ghm_override: input.value.trim() }) });
            output.replaceChildren(GHM.dom.notice("good", "Saved. The CLI is looked up again from now on."));
            await show();
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          }
        },
      },
    });
    return el("section", { className: "panel" }, [
      el("h2", { text: "The CLI" }),
      el("p", { className: "hint", text: "The desktop app runs the Python CLI (ghmGHM.py). It looks for ghm on PATH, then GHM_HOME, then the default install folder. Type a command here to override that." }),
      box,
      labelled("cli-override", "Command to start the CLI", input, "For example: python3 /home/me/GithubMaster/loadout/ghmGHM.py"),
      save,
    ]);
  }

  /** Background checks: how often the workspaces are checked, the scheduled doctor, the nightly bench and the token limit. */
  async function checksBlock(output) {
    const current = await GHM.adapter.desktopCall("settings_get");
    const poll = el("input", { className: "input", attrs: { id: "poll", type: "number", min: "1", max: "1440", step: "1" } });
    poll.value = current.poll_minutes;
    const doctorHours = el("input", { className: "input", attrs: { id: "doctor-hours", type: "number", min: "0", max: "720", step: "1" } });
    doctorHours.value = current.doctor_every_hours;
    const bench = el("input", { attrs: { id: "bench", type: "checkbox" } });
    bench.checked = !!current.bench_nightly;
    const limit = el("input", { className: "input", attrs: { id: "token-limit", type: "number", min: "1", step: "1000" } });
    limit.value = current.token_alert;
    const save = el("button", {
      className: "btn primary",
      text: "Save checks",
      attrs: { type: "button" },
      on: {
        click: async function () {
          try {
            const next = {
              ghm_override: current.ghm_override,
              poll_minutes: Number(poll.value),
              doctor_every_hours: Number(doctorHours.value),
              bench_nightly: bench.checked,
              token_alert: Number(limit.value),
            };
            const saved = await GHM.adapter.desktopCall("settings_save", { settings: next });
            output.replaceChildren(GHM.dom.notice("good", "Saved. Checks use these settings from now on. The poll is "
              + saved.poll_minutes + " minutes; the doctor runs " + (saved.doctor_every_hours ? "every " + saved.doctor_every_hours + " hours" : "only when asked") + "."));
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          }
        },
      },
    });
    return el("section", { className: "panel" }, [
      el("h2", { text: "Background checks" }),
      el("p", { className: "hint", text: "The app checks every workspace in the background, even when the window is closed. A workspace that goes from healthy to faulty sends a notification." }),
      labelled("poll", "Check every (minutes)", poll, "1 to 1440. The default is 10."),
      labelled("doctor-hours", "Run the doctor on all workspaces every (hours)", doctorHours, "0 turns the scheduled doctor off."),
      el("div", { className: "field check" }, [bench, el("label", { text: "Run the bench every night at 02:00", attrs: { for: "bench" } })]),
      labelled("token-limit", "Notify when a session uses more than (tokens)", limit, "The default is 2,000,000."),
      save,
    ]);
  }

  async function autostartBlock(output) {
    const box = el("input", { attrs: { id: "autostart", type: "checkbox" } });
    try {
      box.checked = await GHM.adapter.desktopCall("autostart_get");
    } catch (err) {
      box.disabled = true;
    }
    box.addEventListener("change", async function () {
      try {
        box.checked = await GHM.adapter.desktopCall("autostart_set", { enabled: box.checked });
        output.replaceChildren(GHM.dom.notice("good", box.checked ? "GithubMaster starts when you log in, in the tray." : "GithubMaster no longer starts at login."));
      } catch (err) {
        box.checked = !box.checked;
        output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
      }
    });
    return el("section", { className: "panel" }, [
      el("h2", { text: "Start at login" }),
      el("div", { className: "field check" }, [box, el("label", { text: "Start GithubMaster when I log in", attrs: { for: "autostart" } })]),
    ]);
  }

  function shellBlock(output) {
    async function act(verb) {
      output.replaceChildren(GHM.dom.notice("info", "Working on the file manager button."));
      try {
        GHM.dom.showResult(output, await GHM.adapter.run(["shell-integration", verb]));
      } catch (err) {
        output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
      }
    }
    return el("section", { className: "panel" }, [
      el("h2", { text: "Make GHM workspace in the file manager" }),
      el("p", { className: "hint", text: "Adds a right-click item to folders in the file manager. The CLI does the work." }),
      el("div", { className: "actions" }, [
        el("button", { className: "btn", text: "Add the item", attrs: { type: "button" }, on: { click: function () { act("install"); } } }),
        el("button", { className: "btn quiet", text: "Remove the item", attrs: { type: "button" }, on: { click: function () { act("remove"); } } }),
      ]),
    ]);
  }

  function updateBlock(output) {
    const install = el("button", { className: "btn", text: "Install the update", attrs: { type: "button", hidden: true } });
    install.addEventListener("click", async function () {
      output.replaceChildren(GHM.dom.notice("info", "Downloading the update. The app restarts when it is installed."));
      try {
        output.replaceChildren(GHM.dom.notice("good", await GHM.adapter.desktopCall("update_install")));
      } catch (err) {
        output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
      }
    });
    const check = el("button", {
      className: "btn",
      text: "Check for updates",
      attrs: { type: "button" },
      on: {
        click: async function () {
          output.replaceChildren(GHM.dom.notice("info", "Checking for an update."));
          try {
            const status = await GHM.adapter.desktopCall("update_check");
            install.hidden = !status.available;
            output.replaceChildren(GHM.dom.notice(status.available ? "good" : "info", status.message));
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("info", GHM.adapter.messageOf(err)));
          }
        },
      },
    });
    return el("section", { className: "panel" }, [
      el("h2", { text: "Updates" }),
      el("div", { className: "actions" }, [check, install]),
    ]);
  }

  function browserBlock(output) {
    const enable = el("button", { className: "btn", text: "Allow notifications", attrs: { type: "button" } });
    enable.addEventListener("click", async function () {
      if (!("Notification" in window)) {
        output.replaceChildren(GHM.dom.notice("bad", "This browser has no notifications."));
        return;
      }
      const answer = await Notification.requestPermission();
      output.replaceChildren(GHM.dom.notice(answer === "granted" ? "good" : "info",
        answer === "granted" ? "Notifications are on while this page is open." : "Notifications are off. You can allow them in the browser settings."));
    });
    return el("section", { className: "panel" }, [
      el("h2", { text: "In this browser" }),
      el("p", { className: "hint", text: "While this page is open, a workspace that gets a fault sends a notification. Notifications when the page is closed need a push server, which GithubMaster does not run. The desktop app does not have this limit." }),
      enable,
      el("h3", { text: "Add to the home screen" }),
      el("p", { className: "hint", text: "On a phone, open the browser menu and choose Add to Home Screen (or Install app). On a computer, use the install icon in the address bar." }),
    ]);
  }

  async function render(root) {
    const output = el("div", { className: "out", attrs: { "aria-live": "polite" } });
    const desktop = GHM.adapter.isDesktop();
    let info = {};
    try {
      info = await GHM.adapter.api("status");
    } catch (err) {
      info = {};
    }
    const about = el("section", { className: "panel" }, [
      el("h2", { text: "About" }),
      el("ul", { className: "facts" }, [
        el("li", { text: "Mode: " + (desktop ? "desktop app" : "browser") }),
        el("li", { text: "Version: " + (info.version || "unknown") }),
        el("li", { text: "Owner: " + (info.owner || "unknown") }),
        el("li", { text: "Home folder: " + (info.home || "unknown") }),
        el("li", { text: "Platform: " + (info.platform || "unknown") }),
      ]),
    ]);

    const parts = [el("h1", { text: "Settings" }), about];
    if (desktop) {
      parts.push(await cliBlock(output));
      parts.push(await checksBlock(output));
      parts.push(await autostartBlock(output));
      parts.push(shellBlock(output));
      parts.push(updateBlock(output));
      parts.push(el("p", {}, [el("a", { text: "Open Keys to store API keys in the keychain", attrs: { href: "#keys" } })]));
    } else {
      parts.push(browserBlock(output));
    }
    parts.push(output);
    root.replaceChildren(...parts);
  }

  GHM.pages = GHM.pages || {};
  GHM.pages.settings = { id: "settings", title: "Settings", desktopOnly: false, render: render };
})();
