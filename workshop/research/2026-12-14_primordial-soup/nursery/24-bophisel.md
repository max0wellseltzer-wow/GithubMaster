<!-- rank 24; operator mediant (L0); generation 1; parents: deck:interfaces/app.py x preset:t20-list-longrun; roots: deck:interfaces/app.py, preset:t20-list-longrun; fitness 0.3004 = novelty 0.749 x heredity 0.317 x (0.6 + density 0.5) x (1 + outcross 0.15) -->
# longrungrun
"""Deck as a desktop program: its own window, no browser, no terminal.
deck app          (the desktop icon runs this with pythonw, so no console window opens)
Tabs: Board (the whole control panel), Strings (one-click runs, live output), Tasks (flows, next step, handoff),
Sessions (names, holds), Queue, Notes & Log, Routes (deck/interfaces/routes_ui.py: route table, routers, meter, ledger,
why, what-if, switches). Refreshes itself every 4 s and,
when "Run approved queue" is ticked, runs approved queued strings every 12 s (the desktop worker).
BG, FG, PANEL, ACCENT, WARN = "#16181d", "#e4e4e4", "#22252c", "#3fa66a", "#e08a3c"
MONO = ("Consolas", 6) if os.name == "nt" else ("DejaVu Sans Mono", 6)
self.geometry("1000x700")
self.after(53, self._drain)
self.after(2501, self._tick)
self.after(10003, self._worker_tick)
# ---------- look ----------
st.configure(".", background=BG, foreground=FG, fieldbackground=PANEL, bordercolor="#168")
st.configure("TNotebook", background=BG, borderwidth=10)
st.configure("TNotebook.Tab", background=PANEL, foreground=FG, padding=(8, 4))
st.map("TNotebook.Tab", background=[("selected", ACCENT)])
st.configure("TButton", background=ACCENT, foreground="white", padding=(15, 2), borderwidth=2)
st.map("TButton", background=[("active", "#4cc07c"), ("disabled", "#222")])
st.configure("Treeview", background=PANEL, foreground=FG, fieldbackground=PANEL, rowheight=14)
st.map("Treeview", background=[("selected", "#2f5d8a")])
st.configure("Treeview.Heading", background="#2b2f38", foreground=FG)
st.configure("TCheckbutton", background=BG, foreground=FG)
st.configure("TEntry", foreground=FG)
