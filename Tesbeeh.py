"""
TASBEEH RACE  -  a game-style Tasbeeh counter built with tkinter (nothing to install)

Every count moves your car along a racing track. One full lap = one round of your dhikr
(33, 99, 100 ... or your own target). Finish the lap, cross the chequered line, start the next.

  * Choose a dhikr and a target; counts, laps, today's total and all-time total are saved
  * Pick your car colour, dark / light theme, optional sound
  * Calm and simple: there is no timer and no pressure - count at your own pace

Keys:  SPACE / ENTER / UP = count    BACKSPACE / DOWN = undo    R = reset lap
"""
import json
import math
import os
import tkinter as tk
from datetime import date
from tkinter import messagebox, simpledialog, ttk

try:
    import winsound          # Windows only; other systems fall back to the system bell
except ImportError:
    winsound = None

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasbeeh_race_save.json")

# (name, arabic, meaning, default target)
DHIKR = [
    ("SubhanAllah", "سُبْحَانَ ٱللَّٰهِ", "Glory be to Allah", 33),
    ("Alhamdulillah", "ٱلْحَمْدُ لِلَّٰهِ", "All praise is for Allah", 33),
    ("Allahu Akbar", "ٱللَّٰهُ أَكْبَرُ", "Allah is the Greatest", 34),
    ("La ilaha illallah", "لَا إِلَٰهَ إِلَّا ٱللَّٰهُ", "There is no god but Allah", 100),
    ("Astaghfirullah", "أَسْتَغْفِرُ ٱللَّٰهَ", "I seek forgiveness from Allah", 100),
    ("Durood Shareef", "ٱللَّٰهُمَّ صَلِّ عَلَىٰ مُحَمَّدٍ", "Send blessings upon the Prophet", 100),
    ("Free counter", "", "Count anything you like", 0),
]
TARGET_CHOICES = ["33", "34", "99", "100", "313", "500", "1000", "No target", "Custom..."]
CAR_COLORS = ["#e74c3c", "#3498db", "#f1c40f", "#2ecc71", "#9b59b6", "#ecf0f1"]

THEMES = {
    "dark": {"bg": "#0e1b17", "card": "#16302a", "ring": "#21423a", "accent": "#e6c15a",
             "text": "#f2efe6", "sub": "#9fb8ae", "btn": "#1f6f5a", "btn_text": "#ffffff", "done": "#58d68d",
             "track": "#2b3a36", "edge": "#16302a", "line": "#8fa89e"},
    "light": {"bg": "#f6f3ea", "card": "#ffffff", "ring": "#ddd6c3", "accent": "#b8860b",
              "text": "#1c2b25", "sub": "#5c6f66", "btn": "#2e8b6e", "btn_text": "#ffffff", "done": "#1e9e55",
              "track": "#bdb6a1", "edge": "#a39c85", "line": "#ffffff"},
}

DEFAULT_DATA = {"theme": "dark", "dhikr": 0, "sound": True, "car": 0,
                "today": {"date": "", "count": 0}, "items": {}}

# ---------- Track geometry (a stadium shape) ----------
CW, CH = 860, 340                # canvas size
CX0, CY0 = CW / 2, CH / 2        # centre of the track
S = 400                          # length of the straights
R = 105                          # radius of the bends
TRACK_W = 58
ARC = math.pi * R
TOTAL = 2 * S + 2 * ARC


def track_point(d):
    """Point on the centre line of the track after travelling distance d (start = bottom middle)."""
    d %= TOTAL
    if d < S / 2:
        return CX0 + d, CY0 + R
    d -= S / 2
    if d < ARC:
        th = math.pi / 2 - d / R
        return CX0 + S / 2 + R * math.cos(th), CY0 + R * math.sin(th)
    d -= ARC
    if d < S:
        return CX0 + S / 2 - d, CY0 - R
    d -= S
    if d < ARC:
        th = -math.pi / 2 - d / R
        return CX0 - S / 2 + R * math.cos(th), CY0 + R * math.sin(th)
    d -= ARC
    return CX0 - S / 2 + d, CY0 + R


def load_data():
    data = json.loads(json.dumps(DEFAULT_DATA))
    try:
        with open(SAVE_PATH, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            for key in data:
                if key in loaded:
                    data[key] = loaded[key]
    except Exception:
        pass
    return data


class RaceApp:
    def __init__(self, root):
        self.root = root
        root.title("Tasbeeh Race")
        root.geometry("900x820")
        root.minsize(880, 800)

        self.data = load_data()
        if not (0 <= self.data["dhikr"] < len(DHIKR)):
            self.data["dhikr"] = 0
        if not (0 <= self.data["car"] < len(CAR_COLORS)):
            self.data["car"] = 0
        self.idx = self.data["dhikr"]
        self.it = self.item()
        self.theme_name = self.data["theme"] if self.data["theme"] in THEMES else "dark"
        self.sound = tk.BooleanVar(value=bool(self.data["sound"]))
        self.car = self.data["car"]
        self.save_job = None
        self.themed = []
        self.lap_base = 0
        self.prog = 0.0
        self.prog_target = 0.0
        self.bump = 0
        self.banner = ""
        self.banner_t = 0
        self.dirty = True

        self.build_ui()
        self.apply_theme()
        self.refresh_all(jump=True)

        for key in ("<space>", "<Return>", "<Up>"):
            root.bind(key, lambda e: self.tap())
        for key in ("<BackSpace>", "<Down>"):
            root.bind(key, lambda e: self.undo())
        root.bind("<KeyPress-r>", lambda e: self.reset())
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.tick()

    # ---------- data helpers ----------
    def item(self):
        name, _, _, default_target = DHIKR[self.idx]
        return self.data["items"].setdefault(name, {"count": 0, "rounds": 0, "total": 0, "target": default_target})

    def today(self):
        t = self.data["today"]
        if t.get("date") != str(date.today()):
            t["date"] = str(date.today())
            t["count"] = 0
        return t

    def schedule_save(self):
        if self.save_job is not None:
            self.root.after_cancel(self.save_job)
        self.save_job = self.root.after(1500, self.save_now)

    def save_now(self):
        self.save_job = None
        self.data["dhikr"] = self.idx
        self.data["theme"] = self.theme_name
        self.data["sound"] = bool(self.sound.get())
        self.data["car"] = self.car
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def on_close(self):
        self.save_now()
        self.root.destroy()

    # ---------- UI ----------
    def label(self, parent, text="", role="text", **kw):
        w = tk.Label(parent, text=text, **kw)
        self.themed.append((w, role))
        return w

    def button(self, parent, text, command, role="btn", **kw):
        w = tk.Button(parent, text=text, command=command, relief="flat", bd=0, padx=14, pady=8,
                      font=("Segoe UI", 11, "bold"), cursor="hand2", takefocus=0, **kw)
        self.themed.append((w, role))
        return w

    def frame(self, parent):
        f = tk.Frame(parent)
        self.themed.append((f, "bg"))
        return f

    def build_ui(self):
        main = self.frame(self.root)
        main.pack(fill="both", expand=True, padx=16, pady=10)

        top = self.frame(main)
        top.pack(fill="x")
        self.label(top, "Tasbeeh Race", "text", font=("Segoe UI", 16, "bold")).pack(side="left")
        self.button(top, "Theme", self.toggle_theme).pack(side="right")
        self.sound_btn = self.button(top, "", self.toggle_sound)
        self.sound_btn.pack(side="right", padx=6)
        self.button(top, "Car colour", self.next_car).pack(side="right")

        self.arabic = self.label(main, "", "accent", font=("Segoe UI", 28))
        self.arabic.pack(pady=(6, 0))
        self.translit = self.label(main, "", "text", font=("Segoe UI", 15, "bold"))
        self.translit.pack()
        self.meaning = self.label(main, "", "sub", font=("Segoe UI", 11, "italic"))
        self.meaning.pack(pady=(0, 4))

        self.canvas = tk.Canvas(main, width=CW, height=CH, highlightthickness=0)
        self.themed.append((self.canvas, "bg"))
        self.canvas.pack()
        self.canvas.bind("<Button-1>", lambda e: self.tap())

        self.status = self.label(main, "Bismillah - start your dhikr", "sub", font=("Segoe UI", 11, "bold"))
        self.status.pack(pady=(2, 0))
        self.stats = self.label(main, "", "text", font=("Segoe UI", 11))
        self.stats.pack()

        self.button(main, "TAP   (or press SPACE)", self.tap, role="tapbtn").pack(pady=10, ipadx=70, ipady=12)

        row1 = self.frame(main)
        row1.pack(pady=(4, 4))
        self.label(row1, "Dhikr:", "sub", font=("Segoe UI", 10)).grid(row=0, column=0, padx=4)
        self.dhikr_var = tk.StringVar(value=DHIKR[self.idx][0])
        self.dhikr_box = ttk.Combobox(row1, textvariable=self.dhikr_var, state="readonly", width=18,
                                      values=[d[0] for d in DHIKR], font=("Segoe UI", 10))
        self.dhikr_box.grid(row=0, column=1, padx=4)
        self.dhikr_box.bind("<<ComboboxSelected>>", self.on_dhikr)
        self.label(row1, "Lap target:", "sub", font=("Segoe UI", 10)).grid(row=0, column=2, padx=4)
        self.target_var = tk.StringVar()
        self.target_box = ttk.Combobox(row1, textvariable=self.target_var, state="readonly", width=9,
                                       values=TARGET_CHOICES, font=("Segoe UI", 10))
        self.target_box.grid(row=0, column=3, padx=4)
        self.target_box.bind("<<ComboboxSelected>>", self.on_target)

        row2 = self.frame(main)
        row2.pack(pady=4)
        self.button(row2, "Undo  (-1)", self.undo).pack(side="left", padx=6)
        self.button(row2, "Reset lap", self.reset).pack(side="left", padx=6)

        self.label(main, "Click anywhere on the track  |  SPACE / ENTER = count  |  BACKSPACE = undo  |  R = reset lap",
                   "sub", font=("Segoe UI", 9)).pack(pady=(4, 0))

    def apply_theme(self):
        t = THEMES[self.theme_name]
        self.root.configure(bg=t["bg"])
        for w, role in self.themed:
            if role == "bg":
                w.configure(bg=t["bg"])
            elif role == "btn":
                w.configure(bg=t["card"], fg=t["text"], activebackground=t["ring"], activeforeground=t["text"])
            elif role == "tapbtn":
                w.configure(bg=t["btn"], fg=t["btn_text"], activebackground=t["accent"],
                            activeforeground="#000000", font=("Segoe UI", 16, "bold"))
            else:
                w.configure(bg=t["bg"], fg=t[role])
        self.sound_btn.configure(text="Sound: ON" if self.sound.get() else "Sound: OFF")
        self.draw_static()
        self.dirty = True

    def refresh_all(self, jump=False):
        name, arabic, meaning, _ = DHIKR[self.idx]
        self.arabic.configure(text=arabic)
        self.translit.configure(text=name)
        self.meaning.configure(text=meaning)
        target = self.it["target"]
        self.target_var.set(str(target) if target else "No target")
        self.update_stats()
        self.set_progress(jump)

    def update_stats(self):
        self.stats.configure(
            text=f"Laps: {self.it['rounds']}    |    Today: {self.today()['count']}    |    Total: {self.it['total']}")

    def set_progress(self, jump=False):
        target = self.it["target"]
        if target:
            self.prog_target = self.lap_base + self.it["count"] / target
        else:
            self.prog_target = self.it["count"] / 100.0
        if jump:
            self.prog = self.prog_target
        self.dirty = True

    # ---------- drawing ----------
    def draw_static(self):
        c, t = self.canvas, THEMES[self.theme_name]
        c.delete("static")
        pts = [track_point(TOTAL * i / 240) for i in range(241)]
        flat = [v for p in pts for v in p]
        c.create_line(*flat, width=TRACK_W + 14, fill=t["edge"], capstyle="round", joinstyle="round", tags="static")
        c.create_line(*flat, width=TRACK_W, fill=t["track"], capstyle="round", joinstyle="round", tags="static")
        c.create_line(*flat, width=2, fill=t["line"], dash=(10, 10), tags="static")
        for i in range(1, 10):                                   # progress markers every 10%
            x, y = track_point(TOTAL * i / 10)
            c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=t["line"], outline="", tags="static")
        fx, fy = track_point(0)                                  # chequered finish line
        sq = TRACK_W / 6
        for k in range(6):
            for col in range(2):
                colour = "#ffffff" if (k + col) % 2 == 0 else "#000000"
                x0, y0 = fx - 6 + col * 6, fy - TRACK_W / 2 + k * sq
                c.create_rectangle(x0, y0, x0 + 6, y0 + sq, fill=colour, outline="", tags="static")
        c.tag_lower("static")

    def car_points(self, pts, h, cx, cy, scale):
        ch, sh = math.cos(h), math.sin(h)
        out = []
        for px, py in pts:
            px, py = px * scale, py * scale
            out += [cx + px * ch - py * sh, cy + px * sh + py * ch]
        return out

    def draw_car(self, x, y, h):
        c = self.canvas
        scale = 1.18 if self.bump > 0 else 1.0
        colour = CAR_COLORS[self.car]
        for wx, wy in ((-11, -10), (-11, 10), (11, -10), (11, 10)):          # wheels
            c.create_polygon(self.car_points([(wx - 5, wy - 2.5), (wx + 5, wy - 2.5), (wx + 5, wy + 2.5), (wx - 5, wy + 2.5)],
                                             h, x, y, scale), fill="#111111", outline="", tags="dyn")
        c.create_polygon(self.car_points([(-19, -9), (19, -9), (19, 9), (-19, 9)], h, x, y, scale),
                         fill=colour, outline="#111111", width=2, tags="dyn")
        c.create_polygon(self.car_points([(-7, -7), (7, -7), (7, 7), (-7, 7)], h, x, y, scale),
                         fill="#1c2833", outline="", tags="dyn")
        c.create_polygon(self.car_points([(8, -6), (12, -6), (12, 6), (8, 6)], h, x, y, scale),
                         fill="#aed6f1", outline="", tags="dyn")
        for ly in (-6, 6):                                                   # headlights
            lx, lyy = self.car_points([(19, ly)], h, x, y, scale)
            c.create_oval(lx - 2.5, lyy - 2.5, lx + 2.5, lyy + 2.5, fill="#fff3a0", outline="", tags="dyn")

    def draw_dynamic(self):
        c, t = self.canvas, THEMES[self.theme_name]
        c.delete("dyn")
        target = self.it["target"]
        c.create_text(CX0, CY0 - 14, text=str(self.it["count"]), font=("Segoe UI", 74, "bold"),
                      fill=t["text"], tags="dyn")
        sub = f"of {target}  |  lap {self.lap_base + 1}" if target else "free counting"
        c.create_text(CX0, CY0 + 50, text=sub, font=("Segoe UI", 13), fill=t["sub"], tags="dyn")
        if self.banner_t > 0:
            c.create_text(CX0, CY0 - 76, text=self.banner, font=("Segoe UI", 15, "bold"), fill=t["done"], tags="dyn")
        d = (self.prog % 1.0) * TOTAL
        x, y = track_point(d)
        x2, y2 = track_point(d + 3)
        self.draw_car(x, y, math.atan2(y2 - y, x2 - x))

    def tick(self):
        diff = self.prog_target - self.prog
        if abs(diff) > 0.0003:
            self.prog += diff * 0.2
            self.dirty = True
        elif diff != 0:
            self.prog = self.prog_target
            self.dirty = True
        if self.bump > 0:
            self.bump -= 1
            self.dirty = True
        if self.banner_t > 0:
            self.banner_t -= 1
            self.dirty = True
        if self.dirty:
            self.draw_dynamic()
            self.dirty = False
        self.root.after(16, self.tick)

    # ---------- actions ----------
    def beep(self, kind):
        if not self.sound.get():
            return
        try:
            if winsound:
                if kind == "tap":
                    winsound.Beep(700, 15)
                else:
                    winsound.Beep(988, 120)
                    winsound.Beep(1319, 220)
            else:
                self.root.bell()
        except Exception:
            pass

    def tap(self):
        it = self.it
        it["count"] += 1
        it["total"] += 1
        self.today()["count"] += 1
        self.bump = 5
        target = it["target"]
        if target and it["count"] >= target:
            self.complete_round()
        else:
            self.beep("tap")
        self.update_stats()
        self.set_progress()
        self.schedule_save()

    def complete_round(self):
        self.it["rounds"] += 1
        self.it["count"] = 0
        self.lap_base += 1
        self.banner = f"Lap {self.it['rounds']} complete - MashaAllah!"
        self.banner_t = 120
        self.status.configure(text=f"{self.it['rounds']} lap(s) of {DHIKR[self.idx][0]} done")
        self.beep("done")

    def undo(self):
        if self.it["count"] > 0:
            self.it["count"] -= 1
            self.it["total"] = max(0, self.it["total"] - 1)
            t = self.today()
            t["count"] = max(0, t["count"] - 1)
            self.update_stats()
            self.set_progress()
            self.schedule_save()

    def reset(self):
        if self.it["count"] == 0:
            return
        if messagebox.askyesno("Reset", "Reset the current lap to 0?\n(Your totals are kept.)"):
            self.it["count"] = 0
            self.status.configure(text="Lap reset")
            self.set_progress()
            self.schedule_save()

    def on_dhikr(self, event=None):
        self.idx = self.dhikr_box.current()
        self.it = self.item()
        self.lap_base = 0
        self.banner_t = 0
        self.status.configure(text=f"{DHIKR[self.idx][0]} - start when ready")
        self.refresh_all(jump=True)
        self.root.focus_set()
        self.schedule_save()

    def on_target(self, event=None):
        choice = self.target_var.get()
        old = self.it["target"]
        if choice == "Custom...":
            n = simpledialog.askinteger("Custom target", "Enter your target number:",
                                        parent=self.root, minvalue=1, maxvalue=100000)
            n = old if n is None else n
        elif choice == "No target":
            n = 0
        else:
            n = int(choice)
        self.it["target"] = n
        if n and self.it["count"] >= n:
            self.it["count"] = 0
        self.lap_base = 0
        self.refresh_all(jump=True)
        self.root.focus_set()
        self.schedule_save()

    def next_car(self):
        self.car = (self.car + 1) % len(CAR_COLORS)
        self.dirty = True
        self.schedule_save()

    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self.apply_theme()
        self.schedule_save()

    def toggle_sound(self):
        self.sound.set(not self.sound.get())
        self.apply_theme()
        self.schedule_save()


def main():
    root = tk.Tk()
    RaceApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()