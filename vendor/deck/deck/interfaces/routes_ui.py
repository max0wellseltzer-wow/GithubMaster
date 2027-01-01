"""The Deck window's Routes tab: every routing control, no typing.

Sub-tabs:
  Route table   one row per task kind, one column per dial. Double-click a cell to pin a value (frozen against
                learning and exploring); Unpin; "Hand row to model" lets a cheap model pick the row (its cost shows).
  Routers       per kind and dial: champion, status (learning / too close / settled), P(best), the three biggest
                router shares, retired routers, hybrids, overfit check (PBO), edge half-life, live test. Revive.
  Meter         the real 5-hour and weekly meter, the fill expected at reset, the chance of hitting 100% first,
                the price pressure on every router, model routing spent today and calls per day.
  Ledger        the last tasks: route, verdict, cost, preventable replies and what they were charged to.
                👍 / 👎 override the verdict; "Not a correction" / "Was a correction" teach the detector.
  Why           the selected row or cell: every dial's value, the router that set it, the odds it had.
  What-if       replay the ledger under any router for a kind and dial: its value against the champion's.
  Switches      model picks route, fixed rule only, exploration budget (0-10%), a kill switch per dial,
                import GithubMaster's bench rows as a head start, re-score now.
"""
import json
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from deck.sessions import dials, ledger, live, meta, replies, teacher
from deck.handoff import route

BG, FG = "#16181d", "#e4e4e4"


class RoutesTab:
    def __init__(self, app, nb):
        self.app = app
        self.view = {}
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="Routes")
        sub = ttk.Notebook(f)
        sub.pack(fill="both", expand=True, pady=(6, 0))
        self._table(sub)
        self._routers(sub)
        self._meter(sub)
        self._ledger(sub)
        self._why(sub)
        self._whatif(sub)
        self._switches(sub)

    # ---------- helpers ----------
    def _frame(self, sub, title):
        f = tk.Frame(sub, bg=BG)
        sub.add(f, text=title)
        return f

    def _scrolled_tree(self, parent, cols, widths, height=14):
        box = tk.Frame(parent, bg=BG)
        tr = ttk.Treeview(box, columns=cols, show="headings", height=height, selectmode="browse")
        for c, w in zip(cols, widths):
            tr.heading(c, text=c)
            tr.column(c, width=w, stretch=False)
        xs = ttk.Scrollbar(box, orient="horizontal", command=tr.xview)
        ys = ttk.Scrollbar(box, orient="vertical", command=tr.yview)
        tr.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        tr.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        box.grid_rowconfigure(0, weight=1)
        box.grid_columnconfigure(0, weight=1)
        return box, tr

    def _bg(self, fn, done=None):
        def go():
            try:
                out = fn()
            except Exception as e:  # noqa: BLE001 the window never crashes on a routing error
                out = f"error: {e}"
            if done:
                self.app.after(0, lambda: done(out))
        threading.Thread(target=go, daemon=True).start()

    # ---------- Route table ----------
    def _table(self, sub):
        f = self._frame(sub, "Route table")
        tk.Label(f, text="Each cell: value · rows · router (📌 pinned, ? too close, ✓ settled). Double-click a cell to pin it.",
                 bg=BG, fg="#9aa", anchor="w").pack(fill="x")
        cols = ["kind"] + dials.ORDER
        box, self.tbl = self._scrolled_tree(f, cols, [80] + [118] * len(dials.ORDER), 9)
        box.pack(fill="both", expand=True, pady=4)
        self.tbl.bind("<Double-1>", self._edit_cell)
        row = tk.Frame(f, bg=BG)
        row.pack(fill="x")
        ttk.Button(row, text="Unpin cell…", command=self._unpin).pack(side="left", padx=(0, 6))
        ttk.Button(row, text="Hand row to model", command=self._hand).pack(side="left", padx=(0, 6))
        ttk.Button(row, text="Why this row", command=lambda: self._show_why_kind()).pack(side="left")

    def _cell_at(self, event):
        item, col = self.tbl.identify_row(event.y), self.tbl.identify_column(event.x)
        if not item or not col:
            return None, None
        i = int(col[1:]) - 1
        return self.tbl.item(item, "values")[0], (dials.ORDER[i - 1] if i >= 1 else None)

    def _edit_cell(self, event):
        kind, dial = self._cell_at(event)
        if not kind or not dial:
            return
        win = tk.Toplevel(self.app)
        win.title(f"Pin {kind} · {dial}")
        win.configure(bg=BG)
        tk.Label(win, text=f"{dials.D[dial]['what']}\n(read by {dials.D[dial]['where']})", bg=BG, fg=FG,
                 justify="left").pack(padx=10, pady=6)
        pick = ttk.Combobox(win, values=[str(o) for o in dials.options(dial)], state="readonly")
        pick.pack(padx=10)
        pick.current(0)

        def ok():
            self._admin("pin", [kind, dial, pick.get()])
            win.destroy()
        ttk.Button(win, text="Pin", command=ok).pack(pady=8)

    def _selected_kind(self):
        sel = self.tbl.selection()
        return self.tbl.item(sel[0], "values")[0] if sel else None

    def _unpin(self):
        kind = self._selected_kind()
        if not kind:
            return
        win = tk.Toplevel(self.app)
        win.title(f"Unpin {kind}")
        pick = ttk.Combobox(win, values=dials.ORDER, state="readonly")
        pick.pack(padx=10, pady=6)
        pick.current(0)
        ttk.Button(win, text="Unpin", command=lambda: (self._admin("unpin", [kind, pick.get()]), win.destroy())).pack(pady=6)

    def _hand(self):
        kind = self._selected_kind()
        if not kind:
            return
        if not messagebox.askyesno("Hand to model", f"Ask {teacher.CALL_USD:.3f}$-ish haiku call to pick the {kind} row?\n"
                                   f"Today so far: ${teacher.spent_today():.3f}. Its picks become pins."):
            return
        last = next((r.get("text", "") for r in reversed(self.view.get("ledger", [])) if r.get("kind") == kind), "")
        teacher.hand_over(kind, last)
        self.app.status.configure(text=f"{kind}: handed to the model; its picks appear as pins when it answers")

    def _admin(self, sub, args):
        out = self.app_admin(sub, args)
        self.app.status.configure(text=out)
        self.refresh()

    @staticmethod
    def app_admin(sub, args):
        from deck.commands.route import route_admin
        return route_admin(sub, args)

    # ---------- Routers ----------
    def _routers(self, sub):
        f = self._frame(sub, "Routers")
        cols = ("kind", "dial", "champion", "status", "rows", "P(best)", "shares", "retired", "hybrids", "PBO",
                "half-life", "test")
        box, self.eco = self._scrolled_tree(f, cols, (80, 110, 120, 80, 50, 70, 340, 160, 160, 50, 70, 200), 16)
        box.pack(fill="both", expand=True, pady=4)
        row = tk.Frame(f, bg=BG)
        row.pack(fill="x")
        ttk.Button(row, text="Revive a retired router…", command=self._revive).pack(side="left")
        self.lineage = tk.Text(f, height=6, bg="#0d0f12", fg=FG, font=self.app_font())
        self.lineage.pack(fill="x", pady=4)

    def app_font(self):
        from deck.interfaces.app import MONO
        return MONO

    def _revive(self):
        sel = self.eco.selection()
        if not sel:
            return
        v = self.eco.item(sel[0], "values")
        gone = [x for x in str(v[7]).split(", ") if x]
        if not gone:
            return
        win = tk.Toplevel(self.app)
        pick = ttk.Combobox(win, values=gone, state="readonly")
        pick.pack(padx=10, pady=6)
        pick.current(0)
        ttk.Button(win, text="Revive", command=lambda: (self._admin("revive", [v[0], v[1], pick.get()]), win.destroy())).pack()

    # ---------- Meter ----------
    def _meter(self, sub):
        f = self._frame(sub, "Meter")
        self.meter_txt = tk.Text(f, height=22, bg="#0d0f12", fg=FG, font=self.app_font())
        self.meter_txt.pack(fill="both", expand=True, pady=4)

    # ---------- Ledger ----------
    def _ledger(self, sub):
        f = self._frame(sub, "Ledger")
        cols = ("ts", "when", "kind", "route", "verdict", "thumbs", "cost $", "preventable", "replies", "blame", "explored")
        box, self.led = self._scrolled_tree(f, cols, (0, 120, 80, 130, 70, 50, 70, 80, 200, 220, 120), 16)
        self.led.column("ts", width=0, stretch=False)
        box.pack(fill="both", expand=True, pady=4)
        self.led.bind("<<TreeviewSelect>>", lambda e: self._show_why_row())
        self.app._buttons(f, [("👍 right", lambda: self._thumb(True)), ("👎 wrong", lambda: self._thumb(False)),
                              ("Not a correction", lambda: self._lab(False)),
                              ("Was a correction", lambda: self._lab(True))]).pack(fill="x")

    def _row(self):
        sel = self.led.selection()
        if not sel:
            return None
        ts = float(self.led.item(sel[0], "values")[0])
        return next((r for r in self.view.get("ledger", []) if abs(float(r.get("ts") or 0) - ts) < 0.05), None)

    def _thumb(self, up):
        r = self._row()
        if r:
            self._admin("thumbs", [str(r["ts"]), "up" if up else "down"])

    def _lab(self, true):
        r = self._row()
        if not r:
            return
        for f in r.get("found") or []:
            replies.label(f.get("key", ""), f.get("kind", ""), true)
        self.app.status.configure(text=f"detector taught: {len(r.get('found') or [])} replies marked "
                                       f"{'real' if true else 'not corrections'}")
        self.refresh()

    # ---------- Why ----------
    def _why(self, sub):
        f = self._frame(sub, "Why")
        self.why_txt = tk.Text(f, height=24, bg="#0d0f12", fg=FG, font=self.app_font())
        self.why_txt.pack(fill="both", expand=True, pady=4)

    def _put(self, t, text):
        t.configure(state="normal")
        t.delete("1.0", "end")
        t.insert("end", text)
        t.configure(state="disabled")

    def _show_why_row(self):
        r = self._row()
        if not r:
            return
        lines = [f"{r.get('t')}  {r.get('kind')}/{r.get('risk')}  {r.get('verdict')}  ${r.get('cost_list_usd', 0):.4f}",
                 f"task: {r.get('text', '')}", f"forecast: {r.get('forecast')}  error: {r.get('forecast_err')}", ""]
        for d, v in (r.get("route") or {}).items():
            lines.append(f"  {d:15} {str(v):13} by {(r.get('router') or {}).get(d, ''):16} odds {(r.get('odds') or {}).get(d, '')}")
        if r.get("found"):
            lines += ["", "preventable replies found:"] + [f"  {x['kind']:8} {x['text'][:100]}" for x in r["found"]]
        self._put(self.why_txt, "\n".join(lines))

    def _show_why_kind(self):
        kind = self._selected_kind()
        if not kind:
            return
        self._bg(lambda: route.decide(f"a typical {kind} task") if kind == "general" else
                 route.decide(next((r.get("text", "") for r in reversed(self.view.get("ledger", []))
                                    if r.get("kind") == kind), kind)),
                 lambda got: self._put(self.why_txt, got if isinstance(got, str) else "\n".join(
                     [f"{got['kind']}/{got['risk']}  forecast {got['forecast']}  model teacher: {got['teacher']['why']}", ""]
                     + [f"  {d:15} {str(v):13} {got['why'][d]}" for d, v in got["route"].items()])))

    # ---------- What-if ----------
    def _whatif(self, sub):
        f = self._frame(sub, "What-if")
        row = tk.Frame(f, bg=BG)
        row.pack(fill="x", pady=6)
        self.wi_kind = ttk.Combobox(row, width=12, values=sorted(route.KINDS) + ["general"], state="readonly")
        self.wi_dial = ttk.Combobox(row, width=16, values=dials.ORDER, state="readonly")
        from deck.sessions import learn
        self.wi_router = ttk.Combobox(row, width=18, values=list(learn.ROUTERS), state="readonly")
        for w in (self.wi_kind, self.wi_dial, self.wi_router):
            w.pack(side="left", padx=4)
            w.current(0)
        ttk.Button(row, text="Replay", command=self._replay).pack(side="left")
        self.wi_txt = tk.Text(f, height=10, bg="#0d0f12", fg=FG, font=self.app_font())
        self.wi_txt.pack(fill="both", expand=True)

    def _replay(self):
        k, d, r = self.wi_kind.get(), self.wi_dial.get(), self.wi_router.get()
        self._put(self.wi_txt, "replaying…")
        self._bg(lambda: route.whatif(k, d, r), lambda got: self._put(self.wi_txt, json.dumps(got, indent=1)))

    # ---------- Switches ----------
    def _switches(self, sub):
        f = self._frame(sub, "Switches")
        sw = meta.state()["switches"]
        self.v_model = tk.BooleanVar(value=bool(sw.get("model_picks")))
        self.v_fixed = tk.BooleanVar(value=bool(sw.get("fixed_only")))
        ttk.Checkbutton(f, text="Model picks route (a cheap model, only when code is under 60% sure)",
                        variable=self.v_model, command=lambda: self._admin(
                            "switch", ["model_picks", "on" if self.v_model.get() else "off"])).pack(anchor="w", pady=2)
        ttk.Checkbutton(f, text="Fixed rule only (no learning acts; the safety net for everything)",
                        variable=self.v_fixed, command=lambda: self._admin(
                            "switch", ["fixed_only", "on" if self.v_fixed.get() else "off"])).pack(anchor="w", pady=2)
        row = tk.Frame(f, bg=BG)
        row.pack(fill="x", pady=4)
        tk.Label(row, text="Exploration budget (share of tasks):", bg=BG, fg=FG).pack(side="left")
        self.v_explore = tk.DoubleVar(value=float(sw.get("explore", 0.10)))
        tk.Scale(row, from_=0, to=0.10, resolution=0.01, orient="horizontal", variable=self.v_explore, bg=BG, fg=FG,
                 length=200, command=lambda _v: self._admin("switch", ["explore", str(self.v_explore.get())])).pack(side="left")
        tk.Label(f, text="Kill switch per dial (checked = fixed rule only for that dial):", bg=BG, fg=FG).pack(anchor="w")
        grid = tk.Frame(f, bg=BG)
        grid.pack(fill="x")
        self.kills = {}
        for i, d in enumerate(dials.ORDER):
            v = tk.BooleanVar(value=d in sw.get("kill", []))
            self.kills[d] = v
            ttk.Checkbutton(grid, text=d, variable=v, command=lambda d=d: self._admin("switch", ["kill", d])).grid(
                row=i // 6, column=i % 6, sticky="w", padx=4)
        self.app._buttons(f, [("Import GithubMaster bench rows…", self._import), ("Re-score routers now", self._rescore)]
                          ).pack(fill="x", pady=8)
        self.sw_txt = tk.Label(f, text="", bg=BG, fg="#9aa", justify="left", anchor="w")
        self.sw_txt.pack(fill="x")

    def _import(self):
        p = filedialog.askopenfilename(title="GithubMaster workshop/bench/usage.txt")
        if p:
            self._admin("import", [p])

    def _rescore(self):
        self.app.status.configure(text="re-scoring routers…")
        kinds = sorted({r.get("kind") for r in self.view.get("ledger", []) if r.get("kind")})
        self._bg(lambda: [route.refresh_kind(k) for k in kinds] and "re-scored",
                 lambda out: (self.app.status.configure(text=str(out) or "re-scored"), self.refresh()))

    # ---------- refresh ----------
    def refresh(self):
        try:
            m = live.call("meter", wait_ms=500).get("meter") or {}
        except (OSError, ValueError):
            m = {}
        v = route.view(ram={"meter": m} if m else None)
        self.view = v
        self.tbl.delete(*self.tbl.get_children())
        for row in v["table"]:
            vals = [row["kind"]]
            for d in dials.ORDER:
                c = row["cells"][d]
                mark = "📌" if c["pinned"] else "?" if c["status"] == "too close" else "✓" if c["status"] == "settled" else ""
                vals.append(f"{mark}{c['value']} · {c['rows']} · {c['router']}")
            self.tbl.insert("", "end", values=vals)
        self.eco.delete(*self.eco.get_children())
        for c in v["ecology"]:
            pb = c["p_best"].get(c["champion"])
            self.eco.insert("", "end", values=(
                c["kind"], c["dial"], c["champion"] + (" (safety net)" if c["fallback"] else ""), c["status"], c["rows"],
                f"{pb:.0%}" if pb is not None else "-", ", ".join(f"{n} {s:.0%}" for n, s in c["shares"]),
                ", ".join(c["retired"]), ", ".join(c["hybrids"]), c["pbo"] if c["pbo"] is not None else "-",
                c["half_life"] or "-", (f"{c['test']['challenger']} vs {c['test']['champion']}" if c["test"] else "")))
        self._put(self.lineage, "\n".join(
            time.strftime("%m-%d %H:%M ", time.localtime(x.get("t", 0))) + " ".join(
                f"{k}={x[k]}" for k in x if k != "t") for x in reversed(v["lineage"][-12:])) or "no promotions yet")
        mt = v["meter"]
        lines = []
        for w in ("five_hour", "seven_day"):
            fc = mt.get(w) or {}
            if fc.get("pct") is not None:
                lines.append(f"{w:9}  {fc['pct']:5.1f}% now   {fc['per_hour']:.2f}%/h   at reset ~{fc['at_reset']}%   "
                             f"P(100% first) {fc['p_full']:.0%}   resets in {fc['hours_left'] or 0:.1f} h")
        if not lines:
            lines.append("no meter reading yet (it arrives with the next status line of a Pro/the user session)")
        lines += [f"1 preventable reply ≈ ${v['reply_usd']:.3f} of meter (measured from the ledger)",
                  f"model routing today: ${v['teacher']['today']:.3f} of $0.50; calls in all: {v['teacher']['calls']}",
                  "calls per day: " + "  ".join(f"{d[5:]}:{'▇' * n}{n}" for d, n in v["teacher"]["by_day"]),
                  f"exploration in the last 50 tasks: {v['explored']:.0%} (budget {v['switches'].get('explore', 0.1):.0%})",
                  f"forecasts graded: {v['forecast']['n']}, Brier {v['forecast']['brier']}",
                  "detector precision: " + ", ".join(f"{k} {p:.0%}" for k, p in v["precision"].items()),
                  "apprentice: " + ", ".join(f"{d} {s['labels']} lessons/{s['audits']} audits"
                                             + (" DEMOTED" if s["demoted"] else "") for d, s in v["teacher"]["apprentice"].items())]
        self._put(self.meter_txt, "\n".join(lines))
        self.led.delete(*self.led.get_children())
        for r in reversed(v["ledger"]):
            rt = r.get("route") or {}
            self.led.insert("", "end", values=(
                r.get("ts", 0), str(r.get("t", ""))[5:16], r.get("kind"), f"{rt.get('model', '')}:{rt.get('effort', '')}",
                r.get("verdict"), {"up": "👍", "down": "👎"}.get(r.get("thumbs"), ""), f"{r.get('cost_list_usd', 0):.4f}",
                r.get("preventable", ""), ", ".join(f"{k} {n}" for k, n in (r.get("replies") or {}).items()),
                ", ".join(f"{k} {n:.1f}" for k, n in (r.get("blame") or {}).items()), ", ".join(r.get("explored") or [])))
        self.sw_txt.configure(text=f"pins: {len(meta.state()['pins'])}   ledger rows: {len(ledger.rows())}")
