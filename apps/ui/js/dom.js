// Small helpers the pages share: build elements, show notices, format numbers and dates, render a command's result,
// and a button that asks for a second click before it acts. It adds GHM.dom to the global GHM object.
(function () {
  "use strict";
  const GHM = (window.GHM = window.GHM || {});

  /** Builds an element. options: className, text, attrs (null/false attributes are left out), on (event listeners). */
  function el(tag, options, children) {
    const node = document.createElement(tag);
    const opts = options || {};
    if (opts.className) node.className = opts.className;
    if (opts.text !== undefined && opts.text !== null) node.textContent = String(opts.text);
    if (opts.attrs) {
      Object.keys(opts.attrs).forEach(function (key) {
        const value = opts.attrs[key];
        if (value === null || value === undefined || value === false) return;
        node.setAttribute(key, value === true ? "" : String(value));
      });
    }
    if (opts.on) {
      Object.keys(opts.on).forEach(function (evt) {
        node.addEventListener(evt, opts.on[evt]);
      });
    }
    [].concat(children || []).flat().forEach(function (child) {
      if (child === null || child === undefined || child === false) return;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    });
    return node;
  }

  /** A short message for people: kind is "good", "bad" or "info". An empty text hides the notice. */
  function notice(kind, text) {
    const node = el("p", { className: "notice " + (kind || "info"), attrs: { role: kind === "bad" ? "alert" : "status" } });
    node.textContent = text;
    return node;
  }

  function fmtNumber(n) {
    if (typeof n !== "number" || !isFinite(n)) return "0";
    return new Intl.NumberFormat().format(Math.round(n));
  }

  function fmtDate(iso) {
    const d = new Date(iso);
    return isNaN(d.getTime()) ? String(iso || "") : d.toLocaleString();
  }

  /** The output of an action: a title that says whether it worked, and the text it printed. */
  function resultBlock(result) {
    const code = typeof result.code === "number" ? result.code : -1;
    const ok = code === 0;
    const text = (result.output || "").trim();
    return el("div", { className: "result " + (ok ? "good" : "bad") }, [
      el("p", {
        className: "result-title",
        text: ok ? "Done." : "Stopped with exit code " + code + ". Read the text below for what to fix.",
      }),
      el("pre", { className: "output", attrs: { tabindex: "0" }, text: text || "(no output)" }),
    ]);
  }

  /** Makes a button that runs `action` only after a second click within five seconds. */
  function twoStep(button, label, action) {
    let armed = false;
    let timer = null;
    function reset() {
      armed = false;
      button.textContent = label;
      button.classList.remove("armed");
    }
    button.textContent = label;
    button.addEventListener("click", function () {
      if (!armed) {
        armed = true;
        button.textContent = "Click again to confirm";
        button.classList.add("armed");
        timer = setTimeout(reset, 5000);
        return;
      }
      clearTimeout(timer);
      reset();
      action();
    });
  }

  /** Puts a result block into a container, replacing what was there. */
  function showResult(container, result) {
    container.replaceChildren(resultBlock(result));
  }

  GHM.dom = {
    el: el,
    notice: notice,
    fmtNumber: fmtNumber,
    fmtDate: fmtDate,
    resultBlock: resultBlock,
    showResult: showResult,
    twoStep: twoStep,
  };
})();
