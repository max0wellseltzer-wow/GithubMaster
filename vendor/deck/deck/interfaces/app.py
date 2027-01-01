"""Deck as a desktop program: its own window, no browser, no terminal.

    deck app          (the desktop icon runs this with pythonw, so no console window opens)
Tabs: Board (the whole control panel), Strings (one-click runs, live output), Tasks (flows, next step, handoff),
Sessions (names, holds), Queue, Notes & Log, Routes (deck/interfaces/routes_ui.py: route table, routers, meter, ledger,
why, what-if, switches). Refreshes itself every 5 s and,
when "Run approved queue" is ticked, runs approved queued strings every 20 s (the desktop worker).
"""
import os
import queue
import subprocess
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import messagebox, simpledialog, ttk

from deck.base import cli, core, errlog, store
from deck.work import flows
from deck.sessions import live
from deck.run import runner

BG, FG, PANEL, ACCENT, WARN = "#16181d", "#e4e4e4", "#22252c", "#3fa66a", "#e08a3c"
MONO = ("Consolas", 10) if os.name == "nt" else ("DejaVu Sans Mono", 10)


class DeckApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Deck")
        self.geometry("1000x700")
        self.minsize(760, 520)
        self.configure(bg=BG)
        self.out = queue.Queue()
        self.busy = set()
        self._style()
        self._build()
        self._control_menu()
        self.refresh()
        self.after(100, self._drain)
        self.after(5000, self._tick)
        self.after(20000, self._worker_tick)

    # ---------- look ----------
    def _style(self):
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure(".", background=BG, foreground=FG, fieldbackground=PANEL, bordercolor="#333")
        st.configure("TNotebook", background=BG, borderwidth=0)
        st.configure("TNotebook.Tab", background=PANEL, foreground=FG, padding=(14, 6))
        st.map("TNotebook.Tab", background=[("selected", ACCENT)])
        st.configure("TButton", background=ACCENT, foreground="white", padding=(10, 4), borderwidth=0)
        st.map("TButton", background=[("active", "#4cc07c"), ("disabled", "#444")])
        st.configure("Treeview", background=PANEL, foreground=FG, fieldbackground=PANEL, rowheight=24)
        st.map("Treeview", background=[("selected", "#2f5d8a")])
        st.configure("Treeview.Heading", background="#2b2f38", foreground=FG)
        st.configure("TCheckbutton", background=BG, foreground=FG)
        st.configure("TEntry", foreground=FG)

    def _text(self, parent, height):
        t = tk.Text(parent, height=height, bg="#0d0e11", fg=FG, insertbackground=FG, font=MONO, wrap="word",
                    relief="flat", padx=8, pady=6)
        t.configure(state="disabled")
        return t

    def _set(self, t, text):
        t.configure(state="normal")
        t.delete("1.0", "end")
        t.insert("end", text)
        t.configure(state="disabled")

    def _tree(self, parent, cols, widths):
        tr = ttk.Treeview(parent, columns=cols, show="headings", selectmode="browse")
        for c, w in zip(cols, widths):
            tr.heading(c, text=c)
            tr.column(c, width=w, stretch=(w > 200))
        return tr

    def _buttons(self, parent, spec):
        row = tk.Frame(parent, bg=BG)
        for label, fn in spec:
            ttk.Button(row, text=label, command=fn).pack(side="left", padx=(0, 6))
        return row

    # ---------- layout ----------
    def _build(self):
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=10, pady=(10, 4))
        self.brief = self._text(top, 6)
        self.brief.pack(side="left", fill="x", expand=True)
        side = tk.Frame(top, bg=BG)
        side.pack(side="left", padx=(8, 0), anchor="n")
        ttk.Button(side, text="Refresh", command=self.refresh).pack(fill="x", pady=2)
        ttk.Button(side, text="Sync", command=lambda: self._do(core.sync)).pack(fill="x", pady=2)
        self.auto = tk.BooleanVar(value=True)
        ttk.Checkbutton(side, text="Run approved queue", variable=self.auto).pack(fill="x", pady=2)
        self.autorun = tk.BooleanVar(value=bool(store.config().get("autorun")))
        ttk.Checkbutton(side, text="Autorun: sessions run safe strings\nwith no permission prompt",
                        variable=self.autorun, command=self._autorun).pack(fill="x", pady=2)
        self.status = tk.Label(self, text="", bg=BG, fg="#9aa", anchor="w")
        self.status.pack(fill="x", padx=12)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self._board_tab(nb)
        self._strings_tab(nb)
        self._tasks_tab(nb)
        self._sessions_tab(nb)
        self._queue_tab(nb)
        self._notes_tab(nb)
        self._memory_tab(nb)
        from deck.interfaces.routes_ui import RoutesTab
        self.routes, self.nb, self._routes_at = RoutesTab(self, nb), nb, 0.0
        nb.bind("<<NotebookTabChanged>>", lambda e: self._routes_refresh(force=True))

    def _control_menu(self):
        """Control (deck/interfaces/controlapp.py): inbox, light, palette (Ctrl+K), session wall, paste back, task from files,
        and the phone sync (deck/interfaces/phone.py) every 30 s while ticked."""
        from deck.interfaces import controlapp
        bar = tk.Menu(self)
        m = tk.Menu(bar, tearoff=0)
        m.add_command(label="Waits on you (inbox)", command=lambda: controlapp.inbox(self))
        m.add_command(label="Palette", accelerator="Ctrl+K", command=lambda: controlapp.palette(self))
        m.add_command(label="Session wall", command=lambda: controlapp.wall(self))
        m.add_command(label="Light (always on top)", command=lambda: controlapp.light(self))
        m.add_command(label="Paste back", command=lambda: controlapp.pasteback(self))
        m.add_command(label="New task from files...", command=self._task_from_files)
        m.add_separator()
        self.phone_sync = tk.BooleanVar(value=bool(store.config().get("phone_sync")))
        m.add_checkbutton(label="Phone sync over GitHub (every 30 s)", variable=self.phone_sync)
        bar.add_cascade(label="Control", menu=m)
        self.config(menu=bar)
        self.bind_all("<Control-k>", lambda e: controlapp.palette(self))
        self.after(30000, self._phone_tick)

    def _task_from_files(self):
        from tkinter import filedialog

        from deck.interfaces import controlapp
        paths = list(filedialog.askopenfilenames(parent=self, title="Files the task may edit"))
        if not paths:
            d = filedialog.askdirectory(parent=self, title="Or a folder the task may edit")
            paths = [d] if d else []
        if paths:
            title = simpledialog.askstring("Task", "Title (blank: from the paths)", parent=self) or ""
            self._do(controlapp._run_cli, ["taskfrom", *paths] + (["--title", title] if title else []))

    def _phone_tick(self):
        if self.phone_sync.get() and store.remote():
            from deck.interfaces import phone
            threading.Thread(target=lambda: self.out.put("phone: " + phone.sync_once() + "\n"), daemon=True).start()
        else:  # if-then plans and timers still fire while the window is open (deck/work/autopilot.py)
            from deck.work import autopilot
            threading.Thread(target=autopilot.tick, daemon=True).start()
        self.after(30000, self._phone_tick)

    def _board_tab(self, nb):
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="Board")
        self._buttons(f, [("▶ Next step", self._next), ("Handoff…", self._handoff),
                          ("Copy for a Claude session", self._copy_brief)]).pack(fill="x", pady=(8, 4))
        self.board = self._text(f, 24)
        self.board.pack(fill="both", expand=True)

    def _strings_tab(self, nb):
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="Strings")
        self.strings = self._tree(f, ("string", "where", "steps", "about"), (150, 70, 50, 500))
        self.strings.pack(fill="x", pady=(8, 4))
        self.strings.bind("<Double-1>", lambda e: self.run_string())
        row = tk.Frame(f, bg=BG)
        row.pack(fill="x")
        ttk.Button(row, text="▶ Run", command=self.run_string).pack(side="left")
        tk.Label(row, text="  args (name=value ...):", bg=BG, fg=FG).pack(side="left")
        self.args = ttk.Entry(row, width=40)
        self.args.pack(side="left", padx=6)
        ttk.Button(row, text="Open string folder", command=lambda: self._open(os.path.join(runner.PKG, "strings"))
                   ).pack(side="right")
        self.output = self._text(f, 14)
        self.output.pack(fill="both", expand=True, pady=(6, 0))

    def _tasks_tab(self, nb):
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="Tasks")
        self.tasks = self._tree(f, ("id", "status", "progress", "task", "only these paths"), (50, 70, 70, 420, 260))
        self.tasks.pack(fill="both", expand=True, pady=(8, 4))
        self.tasks.bind("<<TreeviewSelect>>", lambda e: self._show_steps())
        self._buttons(f, [("Start", lambda: self._task("task_start")), ("Done", self._done),
                          ("Park", lambda: self._task("task_park")), ("Step done", self._step_done),
                          ("▶ Next step", self._next), ("Handoff…", self._handoff)]).pack(fill="x")
        self.steps = self._text(f, 5)
        self.steps.pack(fill="x", pady=4)
        add = tk.Frame(f, bg=BG)
        add.pack(fill="x")
        tk.Label(add, text="New task:", bg=BG, fg=FG).pack(side="left")
        self.new_title = ttk.Entry(add, width=40)
        self.new_title.pack(side="left", padx=4)
        tk.Label(add, text="paths:", bg=BG, fg=FG).pack(side="left")
        self.new_paths = ttk.Entry(add, width=24)
        self.new_paths.pack(side="left", padx=4)
        tk.Label(add, text="flow:", bg=BG, fg=FG).pack(side="left")
        self.new_flow = ttk.Combobox(add, width=14, values=[""] + list(flows.all_flows()), state="readonly")
        self.new_flow.pack(side="left", padx=4)
        ttk.Button(add, text="Add", command=self._add_task).pack(side="left")

    def _sessions_tab(self, nb):
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="Sessions")
        self.sessions = self._tree(f, ("session", "label", "kind", "status", "task", "why"), (90, 110, 70, 70, 60, 420))
        self.sessions.pack(fill="both", expand=True, pady=(8, 4))
        self._buttons(f, [("Wake", lambda: self._sess("session_wake")), ("Hold", lambda: self._sess("session_hold")),
                          ("Forget", lambda: self._sess("session_end")), ("Name…", self._name),
                          ("Resume / open", self._resume)]).pack(fill="x")

    def _queue_tab(self, nb):
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="Queue")
        self.queue = self._tree(f, ("id", "string", "by", "where", "status", "result"), (50, 260, 120, 70, 70, 280))
        self.queue.pack(fill="both", expand=True, pady=(8, 4))
        line = tk.Label(f, bg=BG, fg=FG, anchor="w", justify="left", wraplength=900)  # the whole line, arguments and
        line.pack(fill="x")                                                           # all: its column cuts a long one
        self.queue.bind("<<TreeviewSelect>>", lambda e: line.configure(text=" ".join(
            q["string"] for q in self.s["queue"] if q["id"] in self.queue.selection())))
        self._buttons(f, [("Run now", self._run_queued), ("Approve", lambda: self._q("approved")),
                          ("Drop", lambda: self._q("dropped"))]).pack(fill="x")

    def _notes_tab(self, nb):
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="Notes & Log")
        row = tk.Frame(f, bg=BG)
        row.pack(fill="x", pady=(8, 4))
        tk.Label(row, text="Log:", bg=BG, fg=FG).pack(side="left")
        self.log_entry = ttk.Entry(row, width=60)
        self.log_entry.pack(side="left", padx=4)
        ttk.Button(row, text="Add to log", command=self._add_log).pack(side="left")
        row2 = tk.Frame(f, bg=BG)
        row2.pack(fill="x", pady=4)
        tk.Label(row2, text="Note key:", bg=BG, fg=FG).pack(side="left")
        self.note_key = ttk.Entry(row2, width=16)
        self.note_key.pack(side="left", padx=4)
        self.note_text = ttk.Entry(row2, width=50)
        self.note_text.pack(side="left", padx=4)
        ttk.Button(row2, text="Save note", command=self._save_note).pack(side="left")
        self.notes = self._text(f, 20)
        self.notes.pack(fill="both", expand=True, pady=4)

    def _memory_tab(self, nb):
        """Memory health (roadmap step 5): flagged notes first; archive, restore, distil lessons in one click."""
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text="Memory")
        self.mem_sum = self._text(f, 5)
        self.mem_sum.pack(fill="x", pady=(8, 4))
        self.memory = self._tree(f, ("key", "kind", "used", "flags", "note"), (160, 70, 70, 120, 520))
        self.memory.pack(fill="both", expand=True, pady=4)
        self._buttons(f, [("Archive", lambda: self._mem(True)), ("Restore", lambda: self._mem(False)),
                          ("Distil lessons", self._distil), ("History", self._mem_history)]).pack(fill="x")

    def _mem(self, archive: bool):
        from deck.remember import memory
        k = self._sel(self.memory, "note")
        if k:
            self._do(core.change, "note_tag", key=k, add=[memory.ARCHIVED] if archive else [],
                     remove=[] if archive else [memory.ARCHIVED])

    def _distil(self):
        from deck.remember import memory
        self._do(lambda: "; ".join(memory.distil(core.state(), core.change)) or "no group of 3+ similar episodes yet")

    def _mem_history(self):
        k = self._sel(self.memory, "note")
        n = self.s["notes"].get(k) if k else None
        if n:
            was = "\n".join(f"was ({h.get('t', '')[:10]}): {h['text']}" + (f"  because {h['why']}" if h.get("why") else "")
                            for h in reversed(n.get("history") or []))
            messagebox.showinfo(k, n["text"] + ("\n\n" + was if was else ""))

    def _memory_refresh(self, s):
        from deck.remember import memory
        self._set(self.mem_sum, memory.report_text(memory.report(s)) + "\n" + memory.eval_text(memory.evaluate()))
        self._fill(self.memory, [(r["key"], (r["key"], r["kind"], f"{r['used']}/{r['shown']}", ", ".join(r["flags"]),
                                             r["text"])) for r in memory.health(s, 200)])

    # ---------- data ----------
    def _routes_refresh(self, force: bool = False):
        """The Routes tab reads the ledger: only while it is shown, at most every 20 s unless asked."""
        try:
            shown = self.nb.tab(self.nb.select(), "text") == "Routes"
        except (tk.TclError, AttributeError):
            return
        if shown and (force or time.time() - self._routes_at > 20):
            self._routes_at = time.time()
            try:
                self.routes.refresh()
            except Exception as e:  # noqa: BLE001
                self.status.configure(text=f"routes: {e}", fg=WARN)

    def refresh(self):
        if hasattr(self, "routes"):
            self._routes_refresh()
        try:
            s = core.state()
        except Exception as e:
            self.status.configure(text=f"could not read state: {e}", fg=WARN)
            return
        self.s = s
        self._set(self.brief, core.brief(s))
        self._fill(self.strings, [(n, (n, sp.get("where", "any"), len(sp.get("steps", [])),
                                       ("[confirm] " if sp.get("confirm") else "") + sp.get("about", "")))
                                  for n, sp in runner.all_strings().items()])
        tasks = [t for t in s["tasks"] if t["status"] != "done" or t["project"] == s["focus"]]
        self._fill(self.tasks, [(t["id"], (t["id"], t["status"], f"{sum(x['done'] for x in t['steps'])}/{len(t['steps'])}",
                                           t["title"], " ".join(t["paths"]))) for t in tasks])
        self._set(self.board, core.board_text(core.board(s)))
        self._fill(self.sessions, [(k, (k[:8], v.get("label", ""), v.get("kind", ""), v["status"], v.get("task") or "-", v.get("reason", "")))
                                   for k, v in s["sessions"].items()])
        self._fill(self.queue, [(q["id"], (q["id"], q["string"], q["by"], q["where"], q["status"],
                                           (q.get("result") or "").replace("\n", " | ")[-120:])) for q in s["queue"]])
        notes = "\n".join(f"{k}: {v['text']}" for k, v in sorted(s["notes"].items()))
        log = "\n".join(f"{x['t']} {x['who']}: {x['text']}" for x in reversed(s["log"][-40:]))
        self._set(self.notes, f"NOTES\n{notes or '(none)'}\n\nLOG (newest first)\n{log}")
        try:
            self._memory_refresh(s)
        except Exception as e:  # noqa: BLE001 the memory tab never breaks the window
            self.status.configure(text=f"memory: {e}", fg=WARN)
        self.status.configure(text=f"rev {s['rev']} · {time.strftime('%H:%M:%S')}" +
                              (f" · running: {', '.join(sorted(self.busy))}" if self.busy else ""), fg="#9aa")

    def _fill(self, tree, rows):
        sel = tree.selection()
        tree.delete(*tree.get_children())
        for iid, vals in rows:
            tree.insert("", "end", iid=iid, values=vals)
        for x in sel:
            if tree.exists(x):
                tree.selection_set(x)

    def _sel(self, tree, what):
        s = tree.selection()
        if not s:
            self.status.configure(text=f"pick a {what} first", fg=WARN)
            return None
        return s[0]

    def _do(self, fn, *a, **k):
        try:
            msg = fn(*a, **k)
            self.status.configure(text=str(msg), fg="#9c9")
        except Exception as e:
            self.status.configure(text=f"{e}", fg=WARN)
        self.refresh()

    # ---------- actions ----------
    def run_string(self):
        name = self._sel(self.strings, "string")
        if not name or name in self.busy:
            return
        spec = runner.all_strings()[name]
        if spec.get("confirm") and not messagebox.askyesno("Deck", f"Run {name}? It is marked confirm:\n\n" +
                                                            "\n".join(str(x) for x in spec.get("steps", []))):
            return
        args = dict(x.split("=", 1) for x in self.args.get().split() if "=" in x)
        self._run_bg(name, args, by="max (app)")

    def _run_bg(self, name, args=None, by="max (app)", q=None, then=None):
        self.busy.add(name)
        self.out.put(f"\n▶ {name}\n")

        def go():
            say = lambda x: self.out.put(x + "\n")  # noqa: E731
            code = runner.run_queued(q, by, say) if q else runner.run(name, args or {}, yes=True, by=by, echo=say)
            if then:
                then(code)
            self.busy.discard(name)
            self.out.put(None)
        threading.Thread(target=go, daemon=True).start()

    def _drain(self):
        changed = False
        while not self.out.empty():
            x = self.out.get()
            if x is None:
                changed = True
                continue
            self.output.configure(state="normal")
            self.output.insert("end", x)
            self.output.see("end")
            self.output.configure(state="disabled")
        if changed:
            self.refresh()
        self.after(150, self._drain)

    def _task(self, opname):
        tid = self._sel(self.tasks, "task")
        if tid:
            self._do(core.change, opname, tid=tid)

    def _done(self):
        tid = self._sel(self.tasks, "task")
        t = tid and core._task(self.s, tid)
        name = tid and t.get("gate")
        if not name:
            return tid and self._task("task_done")
        if name in self.busy:
            return
        self.busy.add(name)
        self.status.configure(text=f"{tid}: its gate {name} runs first (output: Strings tab)", fg="#9c9")

        def go():
            from deck.commands import done
            try:
                self.out.put((done.gate(self.s, tid, lambda x: self.out.put(x + "\n"), yes=True)[1] or core.change(
                    "task_done", tid=core.still(t)[0])) + "\n")
            except Exception as e:  # noqa: BLE001 said in the output, never a dead thread with no word
                self.out.put(f"{tid} not done: {e}\n")
            self.busy.discard(name)
            self.out.put(None)
        threading.Thread(target=go, daemon=True).start()

    def _show_steps(self):
        tid = self.tasks.selection()
        t = next((x for x in self.s["tasks"] if tid and x["id"] == tid[0]), None)
        self._set(self.steps, "\n".join(f"{i}. [{'x' if x['done'] else ' '}] {x['text']}" for i, x in
                                        enumerate(t["steps"], 1)) if t and t["steps"] else "(no steps)")

    def _step_done(self):
        tid = self._sel(self.tasks, "task")
        t = next((x for x in self.s["tasks"] if x["id"] == tid), None)
        if t:
            n = next((i for i, x in enumerate(t["steps"], 1) if not x["done"]), None)
            if n:
                self._do(core.tick, tid, n)
                self._show_steps()

    def _next(self):
        t = core.active(self.s)
        nxt = core.next_step(t)
        if not t or not nxt:
            self.status.configure(text="no active task" if not t else f"{t['id']}: all steps done", fg=WARN)
            return
        n, st = nxt
        if st.get("run"):
            def then(code):
                try:
                    code == 0 and core.tick(*core.still(t, n))
                except (ValueError, KeyError) as e:  # it ran, but the file the step expects is not there, or the task is gone
                    self.out.put(f"{e}\n")
            self._run_bg(st["run"], by="max (app)", then=then)
        else:
            self._do(core.tick, t["id"], n)

    def _handoff(self):
        t = core.active(self.s)
        if not t:
            return
        text = simpledialog.askstring("Handoff", f"Where {t['id']} stands, for the next session:", parent=self)
        if text:
            self._do(core.change, "handoff", tid=t["id"], who="max", text=text)

    def _name(self):
        sid = self._sel(self.sessions, "session")
        label = sid and simpledialog.askstring("Name", f"Label for {sid[:8]}:", parent=self)
        if label:
            self._do(core.change, "session_name", sid=sid, label=label)

    def _copy_brief(self):
        self.clipboard_clear()
        self.clipboard_append(core.brief(self.s) + "\n\n" + cli.GUIDE)
        self.status.configure(text="brief + guide copied: paste into any Claude session", fg="#9c9")

    def _add_task(self):
        title = self.new_title.get().strip()
        if title:
            paths, steps, fname = self.new_paths.get().replace(",", " ").split(), [], self.new_flow.get()
            if fname:
                f = flows.get(fname)
                steps, paths = list(f.get("steps", [])), paths or list(f.get("paths", []))
            self._do(core.change, "task_add", title=title, paths=paths, steps=steps, flow=fname)
            self.new_title.delete(0, "end")
            self.new_paths.delete(0, "end")

    def _sess(self, opname):
        sid = self._sel(self.sessions, "session")
        if sid:
            self._do(core.change, opname, sid=sid)

    def _resume(self):
        sid = self._sel(self.sessions, "session")
        if not sid:
            return
        se = self.s["sessions"][sid]
        if se.get("link"):
            webbrowser.open(se["link"])
            return
        cwd = se.get("cwd") or os.path.expanduser("~")
        if os.name == "nt":
            subprocess.Popen(["cmd", "/c", "start", "Claude", "cmd", "/k", f"cd /d \"{cwd}\" && claude --resume {sid}"])
        else:
            self.clipboard_clear()
            self.clipboard_append(f"cd \"{cwd}\" && claude --resume {sid}")
            self.status.configure(text="resume command copied", fg="#9c9")

    def _q(self, status):
        qid = self._sel(self.queue, "queued item")
        if qid:
            self._do(core.change, "queue_set", qid=qid, status=status)

    def _run_queued(self):
        qid = self._sel(self.queue, "queued item")
        q = next((x for x in self.s["queue"] if x["id"] == qid), None)
        if q and q["status"] in ("waiting", "approved"):
            why = runner.claim(q, pressed=True)
            if why:  # dropped or taken by another worker since the list was drawn
                self.status.configure(text=why, fg=WARN)
                return self.refresh()
            self._run_bg(core.queued(q)[0], by=f"max (queue {qid})", q=q)

    def _add_log(self):
        text = self.log_entry.get().strip()
        if text:
            self._do(core.change, "log_add", who="max", text=text)
            self.log_entry.delete(0, "end")

    def _save_note(self):
        k, text = self.note_key.get().strip(), self.note_text.get().strip()
        if k and text:
            self._do(core.change, "note_set", key=k, text=text)
            self.note_key.delete(0, "end")
            self.note_text.delete(0, "end")

    def _open(self, path):
        if os.name == "nt":
            os.startfile(path)  # noqa: S606 - opens Explorer on Max's own folder
        else:
            webbrowser.open("file://" + path)

    # ---------- timers ----------
    def _tick(self):
        if not self.busy:
            try:
                core.state(max_age=60)  # pulls the shared copy at most once a minute
            except Exception as e:  # noqa: BLE001 the window shows the local copy
                errlog.note("window pull", e, quiet=True)
            self.refresh()
        self.after(5000, self._tick)

    def _autorun(self):
        cfg = store.config()
        cfg["autorun"] = bool(self.autorun.get())
        try:
            store.save_config(cfg)
        except ValueError as e:  # config.json is broken: the switch did not move
            self.autorun.set(bool(store.config().get("autorun")))
            self.status.configure(text=str(e), fg=WARN)
            return
        self.status.configure(text=f"autorun {'ON' if cfg['autorun'] else 'off'}", fg=FG)

    def _worker_tick(self):
        runner.end_cut_off()
        if self.auto.get():
            strings = runner.all_strings()
            for q in self.s.get("queue", []):
                name = core.queued(q)[0]
                spec = strings.get(name)
                if (q["status"] == "approved" and spec and name not in self.busy
                        and spec.get("where", "any") in ("any", runner.here())):
                    why = runner.claim(q)
                    if why:  # dropped or taken since the list was drawn: the next look shows it
                        self.status.configure(text=why, fg=WARN)
                        continue
                    self._run_bg(name, by=f"max (queue {q['id']})", q=q)
        self.after(20000, self._worker_tick)


def main() -> int:
    if runner.is_agent():
        raise SystemExit("deck app is the user's: double-click the Deck icon (a Claude session may not start it).")
    live.start_background()            # the live link: the slot, mid-response instructions, context sizes
    DeckApp().mainloop()
    return 0
