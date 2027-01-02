"""Desktop control windows (Tk, standard library): the light, the palette, the session wall, the inbox, paste back.

    deck light      a small always-on-top light: green = slot free, blue = a session edits, red = andon; the number
                    is what waits on you. Click it for the inbox. Ctrl+K opens the palette.
    deck palette    type a command or plain words; Enter runs it (plain words show their cards first)
    deck wall       one tile per session: task, status, slot; Tell, Give, Hold, Wake, Hand to...
In the Deck window: Ctrl+K (palette) and the Control menu open the same. Python's Tk has no system tray and no
global hotkey, so the light is a window that stays on top; drag it anywhere.
"""
import contextlib
import io
import threading
import tkinter as tk
from tkinter import simpledialog, ttk

from deck.interfaces import control
from deck.base import core

BG, FG, PANEL = "#16181d", "#e4e4e4", "#22252c"
COLORS = {"free": "#3fa66a", "busy": "#2f6fbd", "andon": "#c62828", "down": "#666"}


def _root(master=None):
    if master is not None:
        w = tk.Toplevel(master)
        return w, False
    return tk.Tk(), True


def _run_cli(argv: list) -> str:
    from deck.base import cli
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            cli.main(argv)
        except SystemExit as e:
            print(e)
    return buf.getvalue().strip() or "ok"


def light_color(g: dict) -> str:
    if g.get("andon"):
        return "andon"
    return "free" if g.get("slot") in ("", "free") else "busy"


def light(master=None):
    w, own = _root(master)
    w.title("Deck light")
    w.attributes("-topmost", True)
    w.configure(bg=BG)
    w.geometry("230x46")
    dot = tk.Canvas(w, width=30, height=30, bg=BG, highlightthickness=0)
    dot.pack(side="left", padx=8)
    oval = dot.create_oval(3, 3, 27, 27, fill=COLORS["down"], outline="")
    lab = tk.Label(w, text="Deck", bg=BG, fg=FG, anchor="w", justify="left", font=("TkDefaultFont", 9))
    lab.pack(side="left", fill="both", expand=True)

    def tick():
        try:
            g = control.glance(core.state(max_age=30))
            dot.itemconfigure(oval, fill=COLORS[light_color(g)])
            lab.configure(text=f"{g['needs_you']} for you · slot {g['slot']}\n{g['task']} {g['step']}")
        except Exception as e:  # shown on the light itself; a light never dies
            dot.itemconfigure(oval, fill=COLORS["down"])
            lab.configure(text=f"Deck: {type(e).__name__}")
        w.after(5000, tick)

    for x in (w, dot, lab):
        x.bind("<Button-1>", lambda e: inbox(w))
    w.bind("<Control-k>", lambda e: palette(w))
    tick()
    if own:
        w.mainloop()
    return w


def inbox(master=None):
    w, own = _root(master)
    w.title("Deck: waits on you")
    w.configure(bg=BG)
    w.geometry("620x480")
    box = tk.Frame(w, bg=BG)
    box.pack(fill="both", expand=True, padx=8, pady=8)
    status = tk.Label(w, text="", bg=BG, fg="#9aa", anchor="w")
    status.pack(fill="x", padx=8)

    def press(verb, params):
        if verb == "reply" and params.get("choice") == "":
            ans = simpledialog.askstring("Answer", "Your answer", parent=w)
            if not ans:
                return
            params = {**params, "choice": ans}
        r = control.act(verb, params, surface="desktop")
        status.configure(text=control.act_text(r).replace("\n", "  "))
        draw()

    def draw():
        for c in box.winfo_children():
            c.destroy()
        items = control.needs_you(core.state())
        if not items:
            tk.Label(box, text="Nothing waits on you.", bg=BG, fg=FG).pack(anchor="w")
        for it in items:
            f = tk.Frame(box, bg=PANEL, padx=8, pady=6)
            f.pack(fill="x", pady=3)
            tk.Label(f, text=("! " if it["urgent"] else "") + it["text"], bg=PANEL, fg=FG, wraplength=560,
                     justify="left", anchor="w").pack(fill="x")
            row = tk.Frame(f, bg=PANEL)
            row.pack(anchor="w", pady=(4, 0))
            for a in it["actions"]:
                ttk.Button(row, text=a["label"], command=lambda a=a: press(a["verb"], dict(a["params"]))).pack(side="left", padx=(0, 6))
            if it.get("body"):
                ttk.Button(row, text="Show", command=lambda b=it["body"]: _text_window(w, b)).pack(side="left")
    draw()
    if own:
        w.mainloop()
    return w


def _text_window(master, text: str):
    t = tk.Toplevel(master)
    t.geometry("700x500")
    x = tk.Text(t, bg="#0d0e11", fg=FG, wrap="word")
    x.pack(fill="both", expand=True)
    x.insert("end", text)


def palette_entries() -> list:
    from deck.interfaces import controlcli
    from deck.base import extras, jobs
    out = []
    for key, title, cmds, _, words in jobs.JOBS:
        for c, what in cmds:
            out.append((f"{c}", f"{title}: {what}"))
        out += [(wd, title) for wd in words.split() if wd not in {c.split()[0] for c, _ in cmds}]
    from deck.base import plugins
    out += [(k, "control") for k in controlcli.COMMANDS] + [(k, "more") for k in extras.COMMANDS]
    out += [(k, "more") for k in plugins.names()]
    seen, uniq = set(), []
    for c, d in out:
        if c.split()[0] not in seen:
            seen.add(c.split()[0])
            uniq.append((c, d))
    return uniq


def fuzzy(q: str, entries: list, n: int = 12) -> list:
    q = q.lower().strip()
    if not q:
        return entries[:n]
    first = q.split()[0]

    def score(e):
        c, d = e[0].lower(), e[1].lower()
        if c.split()[0] == first:
            return 0
        if c.startswith(first):
            return 1
        if first in c:
            return 2
        it = iter(c)
        if all(ch in it for ch in first):
            return 3
        return 4 if first in d else 9
    return [e for e in sorted(entries, key=score) if score(e) < 9][:n]


def palette(master=None):
    w, own = _root(master)
    w.title("Deck: palette")
    w.configure(bg=BG)
    w.geometry("640x420")
    w.attributes("-topmost", True)
    entries = palette_entries()
    v = tk.StringVar()
    e = tk.Entry(w, textvariable=v, bg=PANEL, fg=FG, insertbackground=FG, font=("TkDefaultFont", 13), relief="flat")
    e.pack(fill="x", padx=8, pady=8)
    lb = tk.Listbox(w, bg=PANEL, fg=FG, height=8, activestyle="none", selectbackground="#2f5d8a")
    lb.pack(fill="x", padx=8)
    out = tk.Text(w, bg="#0d0e11", fg=FG, height=10, wrap="word")
    out.pack(fill="both", expand=True, padx=8, pady=8)

    def refill(*_):
        lb.delete(0, "end")
        for c, d in fuzzy(v.get(), entries):
            lb.insert("end", f"deck {c:<22} {d}")
        if lb.size():
            lb.selection_set(0)

    def show(text):
        out.delete("1.0", "end")
        out.insert("end", text)

    def cards(q, go):
        try:
            return control.run_words(q, surface="desktop", go=go)
        except ValueError as ex:  # an order that can be read two ways: said, not done
            return str(ex)

    def run(_=None):
        q = v.get().strip()
        known = {c.split()[0] for c, _ in entries}
        if not q and lb.curselection():
            v.set(lb.get(lb.curselection()[0]).split()[1] + " ")
            e.icursor("end")
            return
        words = q.split()
        if words and words[0] in known:
            show(f"$ deck {q}\n…")
            threading.Thread(target=lambda: w.after(0, show, f"$ deck {q}\n" + _run_cli(words)), daemon=True).start()
        else:  # plain words: cards first, then Run all
            show(cards(q, False))
            go_btn.configure(command=lambda: show(cards(q, True)))

    def pick(_):
        if lb.curselection():
            v.set(lb.get(lb.curselection()[0]).split()[1] + " ")
            e.icursor("end")
            e.focus_set()

    go_btn = ttk.Button(w, text="Run these cards")
    go_btn.pack(anchor="e", padx=8, pady=(0, 8))
    v.trace_add("write", refill)
    e.bind("<Return>", run)
    e.bind("<Down>", lambda _: (lb.focus_set(), lb.selection_set(0)))
    lb.bind("<Return>", pick)
    lb.bind("<Double-Button-1>", pick)
    w.bind("<Escape>", lambda _: w.destroy())
    refill()
    e.focus_set()
    if own:
        w.mainloop()
    return w


def wall(master=None):
    w, own = _root(master)
    w.title("Deck: session wall")
    w.configure(bg=BG)
    w.geometry("900x560")
    grid = tk.Frame(w, bg=BG)
    grid.pack(fill="both", expand=True, padx=8, pady=8)
    status = tk.Label(w, text="", bg=BG, fg="#9aa", anchor="w")
    status.pack(fill="x", padx=8)

    def press(verb, params):
        if verb == "tell":
            txt = simpledialog.askstring("Tell", "What should it do?", parent=w)
            if not txt:
                return
            params = {**params, "text": txt}
        r = control.act(verb, params, surface="desktop")
        status.configure(text=control.act_text(r).replace("\n", "  "))
        draw()

    def hand_to(sid, others):
        to = simpledialog.askstring("Hand to", "Hand this session's task to (label or id):\n" + ", ".join(others), parent=w)
        if not to:
            return
        s = core.state()
        t = core.session_task(s, sid)
        r = control.act("mail", {"to": to, "text": f"take over {t['id'] if t else 'the work'} from "
                                 f"{s['sessions'][sid].get('label') or sid[:8]}; read its handoff in deck brief"},
                        surface="desktop")
        if r["ok"]:
            r = control.act("hold", {"id": sid, "reason": f"handed to {to}"}, surface="desktop")
        status.configure(text=control.act_text(r).replace("\n", "  "))
        draw()

    def draw():
        for c in grid.winfo_children():
            c.destroy()
        s = core.state()
        g = control.glance(s)
        live = [(k, v) for k, v in s["sessions"].items() if v.get("status") != "archived"]
        names = [v.get("label") or k[:8] for k, v in live]
        for i, (sid, se) in enumerate(live):
            name = se.get("label") or sid[:8]
            holder = g["slot"] == name
            f = tk.Frame(grid, bg="#1f3a5c" if holder else PANEL, padx=8, pady=6, width=280, height=150)
            f.grid(row=i // 3, column=i % 3, padx=4, pady=4, sticky="nsew")
            mail = len(control.mail_for(s, sid))
            tk.Label(f, text=f"{name}  {'● SLOT' if holder else ''}", bg=f["bg"], fg=FG,
                     font=("TkDefaultFont", 11, "bold")).pack(anchor="w")
            tk.Label(f, text=f"{se.get('kind', '?')} · {se['status']} · {se.get('task') or '-'}"
                     + (f" · {mail} mail" if mail else "") + f"\n{se.get('reason', '')}"[:120] + f"\nseen {se.get('seen', '')[11:16]}",
                     bg=f["bg"], fg="#bbb", justify="left", wraplength=260).pack(anchor="w")
            row = tk.Frame(f, bg=f["bg"])
            row.pack(anchor="w", pady=(4, 0))
            for label, verb in (("Tell", "tell"), ("Give", "give"), ("Hold" if se["status"] != "held" else "Wake",
                                                                     "hold" if se["status"] != "held" else "wake")):
                ttk.Button(row, text=label, width=5, command=lambda v=verb, s_=sid: press(v, {"id": s_})).pack(side="left", padx=1)
            ttk.Button(row, text="Hand to…", command=lambda s_=sid, me=name: hand_to(s_, [n for n in names if n != me])).pack(side="left", padx=1)
        if not live:
            tk.Label(grid, text="No sessions yet.", bg=BG, fg=FG).grid()
        w.after(5000, draw)
    draw()
    if own:
        w.mainloop()
    return w


def pasteback(master=None):
    w, own = _root(master)
    w.title("Deck: paste back")
    w.configure(bg=BG)
    w.geometry("640x440")
    tk.Label(w, text="Paste part of a session's reply. Deck files it as steps, a decision, a handoff or a note.",
             bg=BG, fg=FG).pack(anchor="w", padx=8, pady=(8, 0))
    box = tk.Text(w, bg=PANEL, fg=FG, insertbackground=FG, height=12, wrap="word")
    box.pack(fill="both", expand=True, padx=8, pady=8)
    out = tk.Label(w, text="", bg=BG, fg="#9aa", justify="left", anchor="w", wraplength=600)
    out.pack(fill="x", padx=8)

    def preview():
        got = control.classify_paste(box.get("1.0", "end"))
        out.configure(text="\n".join(f"{k}: {str(v)[:110]}" for k, v in got) or "nothing to file")

    def go():
        out.configure(text=_run_cli(["pasteback", "--go", "--text", box.get("1.0", "end")]))
    row = tk.Frame(w, bg=BG)
    row.pack(anchor="e", padx=8, pady=8)
    ttk.Button(row, text="Preview", command=preview).pack(side="left", padx=4)
    ttk.Button(row, text="File it", command=go).pack(side="left")
    if own:
        w.mainloop()
    return w
