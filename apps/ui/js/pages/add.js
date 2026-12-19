// The Add workspace page: track a folder that already exists, or make a new one (prototype, seed or project) and
// optionally apply a stack to it straight after. It shows what the CLI printed for each step.
// It registers itself as GHM.pages.add.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;

  const KINDS = [
    { value: "prototype", label: "Prototype: a throwaway try, one folder and one file, no rules" },
    { value: "seed", label: "Seed: a small workspace that needs nothing afterwards" },
    { value: "project", label: "Project: docs, tests and data folders laid out" },
  ];

  function field(labelText, control, hint) {
    const id = control.id;
    return el("div", { className: "field" }, [
      el("label", { text: labelText, attrs: { for: id } }),
      control,
      hint ? el("p", { className: "hint", text: hint, attrs: { id: id + "-hint" } }) : null,
    ]);
  }

  function textInput(id, placeholder, required) {
    return el("input", {
      className: "input",
      attrs: { id: id, type: "text", placeholder: placeholder, required: required, autocomplete: "off", "aria-describedby": id + "-hint" },
    });
  }

  function trackForm(output) {
    const path = textInput("track-path", "A folder, for example /home/me/project or C:\\Work\\project", true);
    return el("form", {
      className: "panel",
      attrs: { "aria-labelledby": "track-title" },
      on: {
        submit: async function (event) {
          event.preventDefault();
          output.replaceChildren(GHM.dom.notice("info", "Tracking the folder."));
          try {
            GHM.dom.showResult(output, await GHM.adapter.run(["track", path.value.trim()]));
            GHM.app.refreshNav();
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          }
        },
      },
    }, [
      el("h2", { text: "Track a folder that already exists", attrs: { id: "track-title" } }),
      el("p", { className: "hint", text: "The folder is added to the list. Nothing in it is changed." }),
      field("Folder", path, "Use the full path to the folder."),
      el("button", { className: "btn primary", text: "Track folder", attrs: { type: "submit" } }),
    ]);
  }

  function newForm(output, stacks) {
    const kind = el("select", { className: "input", attrs: { id: "new-kind" } },
      KINDS.map(function (k) { return el("option", { text: k.label, attrs: { value: k.value } }); }));
    const folder = textInput("new-folder", "An empty or new folder", true);
    const purpose = textInput("new-purpose", "One sentence about what this is for", true);
    const applyBox = el("input", { attrs: { id: "new-apply", type: "checkbox" } });
    const stackSelect = el("select", { className: "input", attrs: { id: "new-stack", "aria-label": "Stack to apply" } },
      stacks.map(function (s) { return el("option", { text: s.name + ": " + s.for, attrs: { value: s.name } }); }));
    stackSelect.disabled = true;
    applyBox.addEventListener("change", function () { stackSelect.disabled = !applyBox.checked; });

    return el("form", {
      className: "panel",
      attrs: { "aria-labelledby": "new-title" },
      on: {
        submit: async function (event) {
          event.preventDefault();
          output.replaceChildren(GHM.dom.notice("info", "Making the new folder."));
          try {
            const made = await GHM.adapter.run(["new", kind.value, folder.value.trim(), "--purpose", purpose.value.trim()]);
            const blocks = [GHM.dom.resultBlock(made)];
            if (made.code === 0 && applyBox.checked) {
              output.replaceChildren(...blocks, GHM.dom.notice("info", "Applying the stack."));
              const applied = await GHM.adapter.run(["apply", folder.value.trim(), stackSelect.value]);
              blocks.push(GHM.dom.resultBlock(applied));
            }
            output.replaceChildren(...blocks);
            GHM.app.refreshNav();
          } catch (err) {
            output.replaceChildren(GHM.dom.notice("bad", GHM.adapter.messageOf(err)));
          }
        },
      },
    }, [
      el("h2", { text: "Make a new workspace", attrs: { id: "new-title" } }),
      field("Kind", kind),
      field("Folder", folder, "The folder is created. It must be new or empty."),
      field("Purpose", purpose, "Say in one sentence what the workspace is for."),
      el("div", { className: "field check" }, [applyBox, el("label", { text: "Then apply a stack", attrs: { for: "new-apply" } }), stackSelect]),
      el("button", { className: "btn primary", text: "Make workspace", attrs: { type: "submit" } }),
    ]);
  }

  async function render(root) {
    const stacks = await GHM.adapter.api("stacks");
    const output = el("div", { className: "out", attrs: { "aria-live": "polite" } });
    root.replaceChildren(
      el("h1", { text: "Add workspace" }),
      el("p", { className: "lead", text: "Track a folder you already have, or make a new one with the rules and tools in place." }),
      trackForm(output),
      newForm(output, stacks),
      output
    );
  }

  GHM.pages = GHM.pages || {};
  GHM.pages.add = { id: "add", title: "Add workspace", desktopOnly: false, render: render };
})();
