"""
COLORFUL HOUSE MAP DESIGNER  -  draw a floor plan of your house (tkinter, nothing to install)

New in this colourful version:
  * 4 colour themes: Vibrant (green lawn + trees), Pastel, Blueprint and Night
  * Every room type has its own colour and floor pattern (wood, tiles, checker, carpet)
  * Pick any colour for a room with "Room colour..." and change its floor pattern
  * Furniture with details: pillows on beds, burners on the stove, car windows, compass rose ...
  * Colourful toolbar buttons and colour-coded room list

Keys:  DELETE = remove selected    R = rotate    CTRL+Z / CTRL+Y = undo / redo
       CTRL+S = save    ESC = back to the Select tool
"""
import copy
import json
import math
import os
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, simpledialog, ttk

PLOT_W, PLOT_H = 50, 34          # plot size in feet
SNAP = 0.5                       # snap grid in feet
AUTOSAVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "house_map_autosave.json")

ROOM_TYPES = ["Bedroom", "Living Room", "Kitchen", "Bathroom", "Dining Room", "Study",
              "Hall / Lobby", "Garage", "Store Room", "Balcony", "Lawn / Garden", "Empty Room"]
PATTERNS = ["None", "Wood", "Tiles", "Checker", "Carpet"]
DEFAULT_PATTERN = {"Bedroom": "Carpet", "Living Room": "Wood", "Kitchen": "Checker", "Bathroom": "Tiles",
                   "Dining Room": "Wood", "Study": "Wood", "Hall / Lobby": "Tiles", "Garage": "None",
                   "Store Room": "None", "Balcony": "Tiles", "Lawn / Garden": "Carpet", "Empty Room": "None"}

THEMES = {
    "Vibrant": dict(
        ground="#a5d86a", grid="#98cd5c", major="#86bf4a", num="#4d7a26", wall="#37474f", text="#1b1b1b",
        gap="#fff8e1", door="#a1572a", win_fill="#bfe3ff", win_line="#2f7fc1", sel="#1e66f5", trees=True,
        rooms={"Bedroom": "#7ec8ff", "Living Room": "#ffd166", "Kitchen": "#ff8fa3", "Bathroom": "#6ee7c8",
               "Dining Room": "#c79bff", "Study": "#8da2ff", "Hall / Lobby": "#ffe08a", "Garage": "#b8c0cc",
               "Store Room": "#d9b99b", "Balcony": "#c6ef7a", "Lawn / Garden": "#5fd068", "Empty Room": "#ffffff"}),
    "Pastel": dict(
        ground="#fdf6ec", grid="#f0e6d6", major="#e3d5bf", num="#a39580", wall="#5d6d7e", text="#2c3e50",
        gap="#fffdf7", door="#8d6e63", win_fill="#d6ecff", win_line="#6aa7d8", sel="#e5567a", trees=False,
        rooms={"Bedroom": "#d7ebff", "Living Room": "#fff0c9", "Kitchen": "#ffdfe4", "Bathroom": "#d9f7ee",
               "Dining Room": "#eadcff", "Study": "#dfe5ff", "Hall / Lobby": "#fff7d9", "Garage": "#e6e9ee",
               "Store Room": "#efe3d6", "Balcony": "#e3f5cf", "Lawn / Garden": "#c8efb5", "Empty Room": "#ffffff"}),
    "Blueprint": dict(
        ground="#1b4f9c", grid="#2a63b3", major="#4c80cc", num="#a9c8f5", wall="#ffffff", text="#ffffff",
        gap="#1b4f9c", door="#ffffff", win_fill="#7fb5ff", win_line="#ffffff", sel="#ffd166", trees=False,
        rooms={"Bedroom": "#2f6fc4", "Living Room": "#3a7fd9", "Kitchen": "#2a62b0", "Bathroom": "#3b88e0",
               "Dining Room": "#2c68bb", "Study": "#3475cc", "Hall / Lobby": "#2e6cc0", "Garage": "#27589f",
               "Store Room": "#2a5fa8", "Balcony": "#3c8ae6", "Lawn / Garden": "#2f78d0", "Empty Room": "#245ba5"}),
    "Night": dict(
        ground="#1e2430", grid="#283042", major="#39445c", num="#8a96b0", wall="#e6e6e6", text="#ffffff",
        gap="#1e2430", door="#f0c987", win_fill="#4a7fb5", win_line="#bfe3ff", sel="#ffd166", trees=False,
        rooms={"Bedroom": "#3d5a99", "Living Room": "#8a6d2f", "Kitchen": "#9a4252", "Bathroom": "#2e8c7a",
               "Dining Room": "#6c4d99", "Study": "#4a56a6", "Hall / Lobby": "#8a7a3a", "Garage": "#566070",
               "Store Room": "#7a6050", "Balcony": "#4b8f3a", "Lawn / Garden": "#2f7a3a", "Empty Room": "#3a4252"}),
}
TREES = [(2, 2), (48, 3), (2, 32), (48, 32), (25, 1.5), (1.5, 17), (48.5, 18)]

# kind: (width, height, shape, fill)  in feet
FURNITURE = {
    "Double bed": (5, 6.5, "rect", "#f48fb1"), "Single bed": (3, 6.5, "rect", "#90caf9"),
    "Sofa": (7, 3, "rect", "#9575cd"), "Dining table": (6, 3.5, "rect", "#ffb74d"),
    "Round table": (3.5, 3.5, "oval", "#ffb74d"), "Chair": (1.5, 1.5, "rect", "#a1887f"),
    "Wardrobe": (4, 2, "rect", "#8d6e63"), "Desk": (4, 2, "rect", "#ffcc80"),
    "TV unit": (5, 1.5, "rect", "#546e7a"), "Fridge": (2.5, 2.5, "rect", "#b3e5fc"),
    "Stove": (2.5, 2.5, "rect", "#cfd8dc"), "Sink": (2, 1.5, "oval", "#81d4fa"),
    "Toilet": (1.5, 2.3, "oval", "#ffffff"), "Bathtub": (5, 2.5, "rect", "#80deea"),
    "Car": (6.5, 14, "rect", "#ef5350"),
}
# (key, label, button colour)
TOOLS = [("select", "Select / Move", "#4f8cff"), ("room", "Room", "#2ecc71"), ("wall", "Wall", "#7f8c8d"),
         ("door", "Door", "#c0804a"), ("window", "Window", "#2bb5d8"), ("furn", "Furniture", "#a259ff"),
         ("text", "Text label", "#ff9f1c"), ("erase", "Eraser", "#ef5350")]
HINTS = {
    "select": "Click to select, drag to move. Drag the blue square to resize a room. Double-click to rename.",
    "room": "Drag on the map to draw a room (choose the room type on the left).",
    "wall": "Drag to draw a straight wall.",
    "door": "Click to place a door. Press R to rotate it.",
    "window": "Click to place a window. Press R to rotate it.",
    "furn": "Click to place the chosen furniture. Press R to rotate it.",
    "text": "Click to add a text label.",
    "erase": "Click any item to delete it.",
}


# ---------- colour helpers ----------
def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(r, g, b):
    return "#%02x%02x%02x" % (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))


def mix(a, b, t):
    ra, rb = hex_rgb(a), hex_rgb(b)
    return rgb_hex(*(ra[i] + (rb[i] - ra[i]) * t for i in range(3)))


def lum(h):
    r, g, b = hex_rgb(h)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


def text_on(h):
    return "#1b1b1b" if lum(h) > 0.55 else "#ffffff"


def pat_color(h):
    return mix(h, "#000000", 0.14) if lum(h) > 0.5 else mix(h, "#ffffff", 0.16)


# ---------- geometry helpers ----------
def snap(v):
    return round(v / SNAP) * SNAP


def rot_pt(px, py, rot):
    for _ in range(rot % 4):
        px, py = -py, px
    return px, py


def door_geom(it):
    """Points (in feet) of a door: the gap in the wall, the door leaf and the swing arc."""
    w, rot, x, y = it["w"], it["rot"], it["x"], it["y"]

    def T(lx, ly):
        rx, ry = rot_pt(lx, ly, rot)
        return x + rx, y + ry

    gap = [T(-w / 2, 0), T(w / 2, 0)]
    leaf = [T(-w / 2, 0), T(-w / 2, -w)]
    arc = [T(-w / 2 + w * math.cos(math.radians(-90 + a)), w * math.sin(math.radians(-90 + a)))
           for a in range(0, 91, 10)]
    return gap, leaf, arc


def window_geom(it):
    w, rot, x, y = it["w"], it["rot"], it["x"], it["y"]

    def T(lx, ly):
        rx, ry = rot_pt(lx, ly, rot)
        return x + rx, y + ry

    gap = [T(-w / 2, 0), T(w / 2, 0)]
    box = [T(-w / 2, -0.25), T(w / 2, -0.25), T(w / 2, 0.25), T(-w / 2, 0.25)]
    return gap, box


def furn_fill(it):
    return it.get("custom") or FURNITURE.get(it.get("kind"), (0, 0, "rect", it.get("color", "#cccccc")))[3]


def furn_details(it):
    """Extra shapes drawn on furniture: (shape, x1, y1, x2, y2, colour) in feet."""
    kind, w, h, rot, x, y = it["kind"], it["w"], it["h"], it["rot"], it["x"], it["y"]
    fill = furn_fill(it)
    out = []

    def R(cx, cy, sw, sh, shape, colour):
        rx, ry = rot_pt(cx, cy, rot)
        if rot % 2:
            sw, sh = sh, sw
        out.append((shape, x + rx - sw / 2, y + ry - sh / 2, x + rx + sw / 2, y + ry + sh / 2, colour))

    if kind in ("Double bed", "Single bed"):
        R(0, 1.0, w - 0.5, h - 2.4, "rect", mix(fill, "#ffffff", 0.4))
        if kind == "Double bed":
            R(-w * 0.25, -h / 2 + 0.9, w * 0.38, 1.0, "rect", "#ffffff")
            R(w * 0.25, -h / 2 + 0.9, w * 0.38, 1.0, "rect", "#ffffff")
        else:
            R(0, -h / 2 + 0.9, w * 0.6, 1.0, "rect", "#ffffff")
    elif kind == "Sofa":
        R(0, -h / 2 + 0.35, w - 0.2, 0.7, "rect", mix(fill, "#000000", 0.25))
        for i in (-1, 0, 1):
            R(i * (w / 3), 0.35, w / 3 - 0.25, h - 1.3, "rect", mix(fill, "#ffffff", 0.3))
    elif kind == "Stove":
        for sx in (-0.55, 0.55):
            for sy in (-0.55, 0.55):
                R(sx, sy, 0.7, 0.7, "oval", "#37474f")
    elif kind == "Sink":
        R(0, 0.1, w * 0.6, h * 0.5, "oval", "#e1f5fe")
        R(0, -h / 2 + 0.2, 0.25, 0.25, "oval", "#546e7a")
    elif kind == "Toilet":
        R(0, -h / 2 + 0.35, w * 0.8, 0.7, "rect", "#cfd8dc")
    elif kind == "Bathtub":
        R(0, 0, w - 0.5, h - 0.5, "oval", "#e0f7fa")
    elif kind == "Car":
        R(0, -h * 0.2, w * 0.7, 2.2, "rect", "#b3e5fc")
        R(0, h * 0.28, w * 0.7, 1.5, "rect", "#b3e5fc")
        for sx in (-w / 2, w / 2):
            for sy in (-h * 0.3, h * 0.3):
                R(sx, sy, 0.35, 1.7, "rect", "#212121")
    elif kind == "Fridge":
        R(0, -h * 0.12, w - 0.2, 0.08, "rect", "#78909c")
    elif kind == "Round table":
        R(0, 0, w * 0.6, h * 0.6, "oval", mix(fill, "#ffffff", 0.35))
    elif kind == "Chair":
        R(0, -h / 2 + 0.2, w, 0.4, "rect", mix(fill, "#000000", 0.3))
    elif kind == "Wardrobe":
        R(0, 0, 0.08, h, "rect", "#4e342e")
    elif kind == "TV unit":
        R(0, 0, w * 0.7, 0.3, "rect", "#111111")
    return out


def seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def bbox(it):
    t = it["t"]
    if t == "room":
        return it["x"], it["y"], it["x"] + it["w"], it["y"] + it["h"]
    if t == "wall":
        return min(it["x1"], it["x2"]), min(it["y1"], it["y2"]), max(it["x1"], it["x2"]), max(it["y1"], it["y2"])
    if t == "furn":
        w, h = (it["h"], it["w"]) if it["rot"] % 2 else (it["w"], it["h"])
        return it["x"] - w / 2, it["y"] - h / 2, it["x"] + w / 2, it["y"] + h / 2
    if t in ("door", "window"):
        r = it["w"] / 2
        return it["x"] - r, it["y"] - r, it["x"] + r, it["y"] + r
    w = max(1.5, len(it["text"]) * 0.28)
    return it["x"] - w, it["y"] - 0.6, it["x"] + w, it["y"] + 0.6


def hit(it, x, y):
    if it["t"] == "wall":
        return seg_dist(x, y, it["x1"], it["y1"], it["x2"], it["y2"]) < 0.45
    x1, y1, x2, y2 = bbox(it)
    return x1 <= x <= x2 and y1 <= y <= y2


class HouseMap:
    def __init__(self, root):
        self.root = root
        root.title("Colorful House Map Designer")
        self.scale = 16
        self.units = "ft"
        self.theme = "Vibrant"
        self.items = []
        self.sel = None
        self.tool = tk.StringVar(value="select")
        self.rot = 0
        self.drag = None
        self.preview = None
        self.history, self.hi = [], -1
        self.room_idx = []

        self.build_ui()
        self.load_autosave()
        self.theme_box.set(self.theme)
        self.reset_history()
        self.draw_grid()
        self.redraw()

        root.bind("<Delete>", lambda e: self.delete_selected() if self.key_ok() else None)
        root.bind("<KeyPress-r>", lambda e: self.rotate() if self.key_ok() else None)
        root.bind("<Control-z>", lambda e: self.undo())
        root.bind("<Control-y>", lambda e: self.redo())
        root.bind("<Control-s>", lambda e: self.save_file())
        root.bind("<Escape>", lambda e: (self.tool.set("select"), self.on_tool()))
        root.protocol("WM_DELETE_WINDOW", self.on_close)

    @property
    def th(self):
        return THEMES[self.theme]

    # ---------- UI ----------
    def build_ui(self):
        root = self.root
        left = tk.Frame(root, padx=8, pady=8)
        left.grid(row=0, column=0, sticky="ns")
        tk.Label(left, text="TOOLS", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        for key, text, color in TOOLS:
            tk.Radiobutton(left, text=text, value=key, variable=self.tool, indicatoron=0, width=16, pady=5,
                           font=("Segoe UI", 10, "bold"), bg=color, fg="white", activebackground=color,
                           activeforeground="white", selectcolor=mix(color, "#000000", 0.35),
                           command=self.on_tool).pack(pady=1)
        tk.Label(left, text="Room type:", font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 0))
        self.room_type = ttk.Combobox(left, values=ROOM_TYPES, state="readonly", width=17)
        self.room_type.set("Bedroom")
        self.room_type.pack()
        tk.Label(left, text="Furniture:", font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 0))
        self.furn_kind = ttk.Combobox(left, values=list(FURNITURE), state="readonly", width=17)
        self.furn_kind.set("Double bed")
        self.furn_kind.pack()
        tk.Label(left, text="Colour theme:", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8, 0))
        self.theme_box = ttk.Combobox(left, values=list(THEMES), state="readonly", width=17)
        self.theme_box.set(self.theme)
        self.theme_box.pack()
        self.theme_box.bind("<<ComboboxSelected>>", self.on_theme)
        tk.Label(left, text="Zoom (px per ft):", font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 0))
        self.zoom = ttk.Combobox(left, values=["12", "14", "16", "18", "20"], state="readonly", width=6)
        self.zoom.set(str(self.scale))
        self.zoom.pack(anchor="w")
        self.zoom.bind("<<ComboboxSelected>>", self.on_zoom)
        self.unit_btn = tk.Button(left, text="Units: feet", width=16, command=self.toggle_units,
                                  bg="#ffe082", relief="flat")
        self.unit_btn.pack(pady=(8, 4))
        grid = tk.Frame(left)
        grid.pack()
        actions = (("Undo", self.undo, "#ffd54f"), ("Redo", self.redo, "#ffd54f"),
                   ("Save", self.save_file, "#81c784"), ("Open", self.open_file, "#81c784"),
                   ("Export SVG", self.export_svg, "#64b5f6"), ("New", self.new_map, "#e57373"))
        for i, (text, cmd, color) in enumerate(actions):
            tk.Button(grid, text=text, width=8, command=cmd, bg=color, relief="flat").grid(row=i // 2, column=i % 2, padx=1, pady=1)

        center = tk.Frame(root)
        center.grid(row=0, column=1, padx=4, pady=8)
        self.canvas = tk.Canvas(center, bg="#a5d86a", highlightthickness=1, highlightbackground="#888")
        self.canvas.pack()
        self.status = tk.Label(center, text="", anchor="w", font=("Segoe UI", 9))
        self.status.pack(fill="x", pady=(4, 0))
        self.apply_zoom()
        c = self.canvas
        c.bind("<Button-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_drag)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<Motion>", self.on_move)
        c.bind("<Double-Button-1>", self.on_double)

        right = tk.Frame(root, padx=8, pady=8)
        right.grid(row=0, column=2, sticky="ns")
        tk.Label(right, text="ROOMS", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.listbox = tk.Listbox(right, width=34, height=10, font=("Consolas", 9), exportselection=False)
        self.listbox.pack()
        self.listbox.bind("<<ListboxSelect>>", self.on_list_select)
        self.totals = tk.Label(right, text="", justify="left", font=("Segoe UI", 9), anchor="w")
        self.totals.pack(fill="x", pady=6)

        box = tk.LabelFrame(right, text="Selected item", padx=6, pady=6)
        box.pack(fill="x", pady=6)
        self.kind_lbl = tk.Label(box, text="Nothing selected", font=("Segoe UI", 9, "bold"))
        self.kind_lbl.grid(row=0, column=0, columnspan=2, sticky="w")
        self.name_var, self.w_var, self.h_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        for r, (lbl, var) in enumerate((("Name", self.name_var), ("Width (ft)", self.w_var), ("Height (ft)", self.h_var)), 1):
            tk.Label(box, text=lbl, font=("Segoe UI", 9)).grid(row=r, column=0, sticky="w")
            tk.Entry(box, textvariable=var, width=18).grid(row=r, column=1, pady=1)
        tk.Label(box, text="Floor", font=("Segoe UI", 9)).grid(row=4, column=0, sticky="w")
        self.pat_box = ttk.Combobox(box, values=PATTERNS, state="readonly", width=15)
        self.pat_box.set("None")
        self.pat_box.grid(row=4, column=1, pady=1)
        tk.Button(box, text="Apply", command=self.apply_props, bg="#81c784", relief="flat").grid(row=5, column=0, pady=4, sticky="we")
        tk.Button(box, text="Rotate (R)", command=self.rotate, bg="#ffd54f", relief="flat").grid(row=5, column=1, pady=4, sticky="we")
        tk.Button(box, text="Colour...", command=self.pick_color, bg="#ba68c8", fg="white", relief="flat").grid(row=6, column=0, sticky="we")
        tk.Button(box, text="Reset colour", command=self.reset_color, bg="#90a4ae", relief="flat").grid(row=6, column=1, sticky="we")
        tk.Button(box, text="Delete (Del)", command=self.delete_selected, bg="#e57373", relief="flat").grid(row=7, column=0, columnspan=2, pady=(4, 0), sticky="we")
        self.on_tool()

    def key_ok(self):
        try:
            return self.root.focus_get().winfo_class() not in ("Entry", "TEntry", "TCombobox", "Spinbox")
        except Exception:
            return True

    def apply_zoom(self):
        self.canvas.config(width=int(PLOT_W * self.scale), height=int(PLOT_H * self.scale))

    def on_zoom(self, event=None):
        self.scale = int(self.zoom.get())
        self.apply_zoom()
        self.draw_grid()
        self.redraw()
        self.root.focus_set()

    def on_theme(self, event=None):
        self.theme = self.theme_box.get()
        self.draw_grid()
        self.redraw()
        self.autosave()
        self.root.focus_set()

    def on_tool(self):
        self.preview = None
        self.status.configure(text=HINTS[self.tool.get()])
        self.redraw()

    def toggle_units(self):
        self.units = "m" if self.units == "ft" else "ft"
        self.unit_btn.configure(text="Units: metres" if self.units == "m" else "Units: feet")
        self.redraw()

    # ---------- unit helpers ----------
    def dim(self, v):
        return f"{v:g} ft" if self.units == "ft" else f"{v * 0.3048:.1f} m"

    def area(self, a):
        return f"{a:g} sq ft" if self.units == "ft" else f"{a * 0.092903:.1f} sq m"

    def room_color(self, it):
        if it.get("custom"):
            return it["custom"]
        pal = self.th["rooms"]
        if it.get("type") in pal:
            return pal[it["type"]]
        return it.get("color", "#ffffff")

    # ---------- history / files ----------
    def reset_history(self):
        self.history = [json.dumps(self.items)]
        self.hi = 0

    def push(self):
        self.history = self.history[: self.hi + 1]
        self.history.append(json.dumps(self.items))
        self.history = self.history[-100:]
        self.hi = len(self.history) - 1
        self.autosave()

    def undo(self):
        if self.hi > 0:
            self.hi -= 1
            self.items = json.loads(self.history[self.hi])
            self.sel = None
            self.redraw()
            self.autosave()

    def redo(self):
        if self.hi < len(self.history) - 1:
            self.hi += 1
            self.items = json.loads(self.history[self.hi])
            self.sel = None
            self.redraw()
            self.autosave()

    def payload(self):
        return {"app": "house-map", "units": self.units, "theme": self.theme, "items": self.items}

    def autosave(self):
        try:
            with open(AUTOSAVE, "w", encoding="utf-8") as f:
                json.dump(self.payload(), f)
        except Exception:
            pass

    def load_autosave(self):
        try:
            with open(AUTOSAVE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data.get("items"), list):
                self.items = data["items"]
                self.units = data.get("units", "ft")
                if data.get("theme") in THEMES:
                    self.theme = data["theme"]
                self.unit_btn.configure(text="Units: metres" if self.units == "m" else "Units: feet")
        except Exception:
            pass

    def save_file(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("House map", "*.json")],
                                            initialfile="my_house.json")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(self.payload(), f, indent=1)
                self.status.configure(text=f"Saved: {path}")
            except Exception as e:
                messagebox.showerror("Save failed", str(e))

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("House map", "*.json")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            items = data["items"]
            assert isinstance(items, list)
        except Exception:
            messagebox.showerror("Open failed", "That file is not a valid house map.")
            return
        self.items = items
        if data.get("theme") in THEMES:
            self.theme = data["theme"]
            self.theme_box.set(self.theme)
            self.draw_grid()
        self.sel = None
        self.push()
        self.redraw()

    def new_map(self):
        if self.items and not messagebox.askyesno("New map", "Clear everything and start a new map?"):
            return
        self.items = []
        self.sel = None
        self.push()
        self.redraw()

    def export_svg(self):
        path = filedialog.asksaveasfilename(defaultextension=".svg", filetypes=[("SVG image", "*.svg")],
                                            initialfile="my_house.svg")
        if not path:
            return
        k, th = 20, self.th
        pt = lambda p: f"{p[0] * k:.1f},{p[1] * k:.1f}"
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{PLOT_W * k}" height="{PLOT_H * k}" '
               f'viewBox="0 0 {PLOT_W * k} {PLOT_H * k}" font-family="Arial">',
               f'<rect width="{PLOT_W * k}" height="{PLOT_H * k}" fill="{th["ground"]}" stroke="#888"/>']
        if th["trees"]:
            for tx, ty in TREES:
                out.append(f'<circle cx="{tx * k}" cy="{ty * k}" r="{1.3 * k}" fill="#4caf50"/>'
                           f'<circle cx="{tx * k - 4}" cy="{ty * k - 4}" r="{0.8 * k}" fill="#81c784"/>')
        for it in self.items:
            t = it["t"]
            if t == "room":
                fill = self.room_color(it)
                out.append(f'<rect x="{it["x"] * k}" y="{it["y"] * k}" width="{it["w"] * k}" height="{it["h"] * k}" '
                           f'fill="{fill}" stroke="{th["wall"]}" stroke-width="3"/>')
                cx, cy = (it["x"] + it["w"] / 2) * k, (it["y"] + it["h"] / 2) * k
                out.append(f'<text x="{cx}" y="{cy - 6}" font-size="14" font-weight="bold" text-anchor="middle" '
                           f'fill="{text_on(fill)}">{it["name"]}</text>')
                out.append(f'<text x="{cx}" y="{cy + 12}" font-size="11" text-anchor="middle" fill="{text_on(fill)}">'
                           f'{self.dim(it["w"])} x {self.dim(it["h"])}</text>')
            elif t == "wall":
                out.append(f'<line x1="{it["x1"] * k}" y1="{it["y1"] * k}" x2="{it["x2"] * k}" y2="{it["y2"] * k}" '
                           f'stroke="{th["wall"]}" stroke-width="7" stroke-linecap="square"/>')
            elif t == "furn":
                x1, y1, x2, y2 = (v * k for v in bbox(it))
                fill = furn_fill(it)
                if FURNITURE.get(it["kind"], (0, 0, "rect"))[2] == "oval":
                    out.append(f'<ellipse cx="{(x1 + x2) / 2}" cy="{(y1 + y2) / 2}" rx="{(x2 - x1) / 2}" ry="{(y2 - y1) / 2}" '
                               f'fill="{fill}" stroke="#444"/>')
                else:
                    out.append(f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" fill="{fill}" stroke="#444"/>')
                for shape, a, b, c2, d, col in furn_details(it):
                    if shape == "oval":
                        out.append(f'<ellipse cx="{(a + c2) / 2 * k}" cy="{(b + d) / 2 * k}" rx="{(c2 - a) / 2 * k}" '
                                   f'ry="{(d - b) / 2 * k}" fill="{col}"/>')
                    else:
                        out.append(f'<rect x="{a * k}" y="{b * k}" width="{(c2 - a) * k}" height="{(d - b) * k}" fill="{col}"/>')
                out.append(f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 + 3}" font-size="9" text-anchor="middle" '
                           f'fill="{text_on(fill)}">{it["name"]}</text>')
            elif t == "door":
                gap, leaf, arc = door_geom(it)
                a, b = pt(gap[0]).split(","), pt(gap[1]).split(",")
                out.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{th["gap"]}" stroke-width="9"/>')
                out.append(f'<polyline points="{" ".join(pt(p) for p in leaf)}" fill="none" stroke="{th["door"]}" stroke-width="3"/>')
                out.append(f'<polyline points="{" ".join(pt(p) for p in arc)}" fill="none" stroke="{th["door"]}" stroke-width="1"/>')
            elif t == "window":
                gap, box = window_geom(it)
                a, b = pt(gap[0]).split(","), pt(gap[1]).split(",")
                out.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{th["gap"]}" stroke-width="9"/>')
                out.append(f'<polygon points="{" ".join(pt(p) for p in box)}" fill="{th["win_fill"]}" stroke="{th["win_line"]}" stroke-width="2"/>')
            else:
                out.append(f'<text x="{it["x"] * k}" y="{it["y"] * k}" font-size="14" font-weight="bold" '
                           f'text-anchor="middle" fill="{th["text"]}">{it["text"]}</text>')
        out.append("</svg>")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(out))
            self.status.configure(text=f"Exported: {path}  (open it in your browser)")
        except Exception as e:
            messagebox.showerror("Export failed", str(e))

    def on_close(self):
        self.autosave()
        self.root.destroy()

    # ---------- drawing ----------
    def draw_grid(self):
        c, s, th = self.canvas, self.scale, self.th
        c.delete("grid")
        c.configure(bg=th["ground"])
        W, H = PLOT_W * s, PLOT_H * s
        for i in range(PLOT_W + 1):
            major = i % 5 == 0
            if major or s >= 14:
                c.create_line(i * s, 0, i * s, H, fill=th["major"] if major else th["grid"], tags="grid")
            if major:
                c.create_text(i * s + 2, 8, text=f"{i}", anchor="w", font=("Segoe UI", 7), fill=th["num"], tags="grid")
        for j in range(PLOT_H + 1):
            major = j % 5 == 0
            if major or s >= 14:
                c.create_line(0, j * s, W, j * s, fill=th["major"] if major else th["grid"], tags="grid")
            if major and j:
                c.create_text(2, j * s - 6, text=f"{j}", anchor="w", font=("Segoe UI", 7), fill=th["num"], tags="grid")
        if th["trees"]:
            for tx, ty in TREES:
                x, y = tx * s, ty * s
                c.create_oval(x - 1.3 * s, y - 1.3 * s, x + 1.3 * s, y + 1.3 * s, fill="#4caf50", outline="#2e7d32", width=2, tags="grid")
                c.create_oval(x - 0.9 * s, y - 0.9 * s, x + 0.2 * s, y + 0.2 * s, fill="#81c784", outline="", tags="grid")
        cx, cy, r = (PLOT_W - 3) * s, 3.2 * s, 1.5 * s            # compass rose
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=th["ground"], outline=th["major"], width=2, tags="grid")
        c.create_polygon(cx, cy - r * 0.85, cx - r * 0.3, cy, cx + r * 0.3, cy, fill="#e53935", outline="", tags="grid")
        c.create_polygon(cx, cy + r * 0.85, cx - r * 0.3, cy, cx + r * 0.3, cy, fill="#cfd8dc", outline="", tags="grid")
        c.create_text(cx, cy - r - 8, text="N", font=("Segoe UI", 9, "bold"), fill=th["text"], tags="grid")
        c.tag_lower("grid")

    def flat(self, pts):
        return [v * self.scale for p in pts for v in p]

    def draw_pattern(self, it, fill, x1, y1, x2, y2, tg):
        pat = it.get("pattern") or DEFAULT_PATTERN.get(it.get("type"), "None")
        if pat == "None":
            return
        c, s = self.canvas, self.scale
        pc = pat_color(fill)
        w, h = it["w"], it["h"]
        if pat == "Wood":
            row = 0.9
            for r in range(int(h / row) + 1):
                ya = y1 + r * row * s
                yb = min(y2 - 2, ya + row * s)
                if r:
                    c.create_line(x1 + 2, ya, x2 - 2, ya, fill=pc, tags=tg)
                x = x1 + (1 + (r % 2) * 2) * s
                while x < x2 - 2:
                    c.create_line(x, ya + 1, x, yb, fill=pc, tags=tg)
                    x += 4 * s
        elif pat in ("Tiles", "Checker"):
            step = max(1.5, math.sqrt(w * h / 250)) * s
            if pat == "Tiles":
                x = x1 + step
                while x < x2 - 1:
                    c.create_line(x, y1 + 2, x, y2 - 2, fill=pc, tags=tg)
                    x += step
                y = y1 + step
                while y < y2 - 1:
                    c.create_line(x1 + 2, y, x2 - 2, y, fill=pc, tags=tg)
                    y += step
            else:
                i = 0
                x = x1
                while x < x2 - 1:
                    j = 0
                    y = y1
                    while y < y2 - 1:
                        if (i + j) % 2 == 0:
                            c.create_rectangle(x, y, min(x + step, x2 - 1), min(y + step, y2 - 1), fill=pc, outline="", tags=tg)
                        y += step
                        j += 1
                    x += step
                    i += 1
        else:                                                   # Carpet dots
            step = max(1.0, math.sqrt(w * h / 300)) * s
            y = y1 + step / 2
            while y < y2 - 2:
                x = x1 + step / 2
                while x < x2 - 2:
                    c.create_oval(x - 1.4, y - 1.4, x + 1.4, y + 1.4, fill=pc, outline="", tags=tg)
                    x += step
                y += step

    def draw_item(self, it, tg="dyn"):
        c, s, th = self.canvas, self.scale, self.th
        t = it["t"]
        if t == "room":
            x1, y1, x2, y2 = (v * s for v in bbox(it))
            fill = self.room_color(it)
            c.create_rectangle(x1, y1, x2, y2, fill=fill, outline=th["wall"], width=3, tags=tg)
            self.draw_pattern(it, fill, x1, y1, x2, y2, tg)
            small = it["w"] * s < 70 or it["h"] * s < 50
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            col = text_on(fill)
            c.create_text(cx, cy - (8 if not small else 5), text=it["name"], font=("Segoe UI", 8 if small else 11, "bold"),
                          fill=col, tags=tg)
            c.create_text(cx, cy + (9 if not small else 6),
                          text=f"{self.dim(it['w'])} x {self.dim(it['h'])}" + ("" if small else f"\n{self.area(it['w'] * it['h'])}"),
                          font=("Segoe UI", 7 if small else 9), fill=col, justify="center", tags=tg)
        elif t == "wall":
            c.create_line(it["x1"] * s, it["y1"] * s, it["x2"] * s, it["y2"] * s, width=7, fill=th["wall"],
                          capstyle="projecting", tags=tg)
        elif t == "furn":
            x1, y1, x2, y2 = (v * s for v in bbox(it))
            fill = furn_fill(it)
            shape = FURNITURE.get(it["kind"], (0, 0, "rect"))[2]
            if shape == "oval":
                c.create_oval(x1, y1, x2, y2, fill=fill, outline="#37474f", width=1, tags=tg)
            else:
                c.create_rectangle(x1, y1, x2, y2, fill=fill, outline="#37474f", width=1, tags=tg)
            for shp, a, b, c2, d, col in furn_details(it):
                if shp == "oval":
                    c.create_oval(a * s, b * s, c2 * s, d * s, fill=col, outline="", tags=tg)
                else:
                    c.create_rectangle(a * s, b * s, c2 * s, d * s, fill=col, outline="", tags=tg)
            if (x2 - x1) > 46 and (y2 - y1) > 22:
                c.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=it["name"], font=("Segoe UI", 7, "bold"),
                              fill=text_on(fill), tags=tg)
        elif t == "door":
            gap, leaf, arc = door_geom(it)
            c.create_line(*self.flat(gap), width=9, fill=th["gap"], tags=tg)
            c.create_line(*self.flat(leaf), width=3, fill=th["door"], tags=tg)
            c.create_line(*self.flat(arc), width=1, fill=th["door"], tags=tg)
        elif t == "window":
            gap, box = window_geom(it)
            c.create_line(*self.flat(gap), width=9, fill=th["gap"], tags=tg)
            c.create_polygon(*self.flat(box), fill=th["win_fill"], outline=th["win_line"], width=2, tags=tg)
        else:
            c.create_text(it["x"] * s, it["y"] * s, text=it["text"], font=("Segoe UI", 11, "bold"), fill=th["text"], tags=tg)

    def draw_ghost(self):
        c, s, sel = self.canvas, self.scale, self.th["sel"]
        c.delete("ghost")
        if not self.preview:
            return
        kind = self.preview[0]
        if kind == "room":
            _, x0, y0, x1, y1 = self.preview
            c.create_rectangle(x0 * s, y0 * s, x1 * s, y1 * s, outline=sel, dash=(5, 3), width=2, tags="ghost")
            c.create_text((x0 + x1) / 2 * s, (y0 + y1) / 2 * s, text=f"{self.dim(abs(x1 - x0))} x {self.dim(abs(y1 - y0))}",
                          fill=sel, font=("Segoe UI", 10, "bold"), tags="ghost")
        elif kind == "wall":
            _, x0, y0, x1, y1 = self.preview
            c.create_line(x0 * s, y0 * s, x1 * s, y1 * s, fill=sel, width=7, tags="ghost")
        else:
            self.draw_item(self.preview[1], "ghost")

    def redraw(self):
        c, s = self.canvas, self.scale
        c.delete("dyn")
        order = [i for i, it in enumerate(self.items) if it["t"] == "room"] + \
                [i for i, it in enumerate(self.items) if it["t"] != "room"]
        for i in order:
            self.draw_item(self.items[i])
        if self.sel is not None and self.sel < len(self.items):
            it = self.items[self.sel]
            x1, y1, x2, y2 = (v * s for v in bbox(it))
            c.create_rectangle(x1 - 3, y1 - 3, x2 + 3, y2 + 3, outline=self.th["sel"], dash=(4, 3), width=2, tags="dyn")
            if it["t"] == "room":
                c.create_rectangle(x2 - 6, y2 - 6, x2 + 6, y2 + 6, fill=self.th["sel"], outline="white", tags="dyn")
        self.draw_ghost()
        self.refresh_side()

    def refresh_side(self):
        self.listbox.delete(0, "end")
        self.room_idx = []
        total = 0.0
        for i, it in enumerate(self.items):
            if it["t"] == "room":
                a = it["w"] * it["h"]
                total += a
                self.room_idx.append(i)
                self.listbox.insert("end", f"{it['name'][:14]:<14} {it['w']:g}x{it['h']:g}  {self.area(a)}")
                col = self.room_color(it)
                self.listbox.itemconfig("end", background=col, foreground=text_on(col))
                if i == self.sel:
                    self.listbox.selection_set("end")
        plot = PLOT_W * PLOT_H
        self.totals.configure(text=f"Plot: {self.dim(PLOT_W)} x {self.dim(PLOT_H)} = {self.area(plot)}\n"
                                   f"Rooms total: {self.area(total)}\nFree space: {self.area(max(0, plot - total))}")
        it = self.cur()
        if it is None:
            self.kind_lbl.configure(text="Nothing selected")
            self.name_var.set("")
            self.w_var.set("")
            self.h_var.set("")
            self.pat_box.set("None")
        else:
            names = {"room": "Room", "wall": "Wall", "furn": "Furniture", "door": "Door", "window": "Window", "text": "Text"}
            self.kind_lbl.configure(text=names[it["t"]])
            self.name_var.set(it.get("name", it.get("text", "")))
            self.w_var.set(f"{it['w']:g}" if "w" in it else "")
            self.h_var.set(f"{it['h']:g}" if "h" in it else "")
            if it["t"] == "room":
                self.pat_box.set(it.get("pattern") or DEFAULT_PATTERN.get(it.get("type"), "None"))
            else:
                self.pat_box.set("None")

    # ---------- mouse ----------
    def pos(self, e):
        x = max(0, min(PLOT_W, snap(e.x / self.scale)))
        y = max(0, min(PLOT_H, snap(e.y / self.scale)))
        return x, y

    def pick(self, x, y):
        for i in range(len(self.items) - 1, -1, -1):
            if self.items[i]["t"] != "room" and hit(self.items[i], x, y):
                return i
        for i in range(len(self.items) - 1, -1, -1):
            if self.items[i]["t"] == "room" and hit(self.items[i], x, y):
                return i
        return None

    def new_item(self, tool, x, y):
        if tool == "door":
            return {"t": "door", "x": x, "y": y, "rot": self.rot, "w": 3}
        if tool == "window":
            return {"t": "window", "x": x, "y": y, "rot": self.rot, "w": 4}
        kind = self.furn_kind.get()
        w, h, _, color = FURNITURE[kind]
        return {"t": "furn", "kind": kind, "name": kind, "x": x, "y": y, "w": w, "h": h, "rot": self.rot}

    def on_press(self, e):
        x, y = self.pos(e)
        tool = self.tool.get()
        self.drag = None
        if tool == "select":
            if self.sel is not None and self.items[self.sel]["t"] == "room":
                r = self.items[self.sel]
                if abs(x - (r["x"] + r["w"])) <= 0.8 and abs(y - (r["y"] + r["h"])) <= 0.8:
                    self.drag = {"mode": "resize"}
                    return
            self.sel = self.pick(x, y)
            if self.sel is not None:
                self.drag = {"mode": "move", "start": (x, y), "orig": copy.deepcopy(self.items[self.sel]), "moved": False}
            self.redraw()
        elif tool in ("room", "wall"):
            self.drag = {"mode": tool, "start": (x, y)}
        elif tool in ("door", "window", "furn"):
            self.items.append(self.new_item(tool, x, y))
            self.sel = len(self.items) - 1
            self.preview = None
            self.push()
            self.redraw()
        elif tool == "text":
            text = simpledialog.askstring("Text label", "Label text:", parent=self.root)
            if text:
                self.items.append({"t": "text", "x": x, "y": y, "text": text})
                self.sel = len(self.items) - 1
                self.push()
                self.redraw()
        elif tool == "erase":
            i = self.pick(x, y)
            if i is not None:
                del self.items[i]
                self.sel = None
                self.push()
                self.redraw()

    def on_drag(self, e):
        if not self.drag:
            return
        x, y = self.pos(e)
        mode = self.drag["mode"]
        if mode == "room":
            x0, y0 = self.drag["start"]
            self.preview = ("room", x0, y0, x, y)
            self.draw_ghost()
        elif mode == "wall":
            x0, y0 = self.drag["start"]
            if abs(x - x0) >= abs(y - y0):
                y = y0
            else:
                x = x0
            self.preview = ("wall", x0, y0, x, y)
            self.draw_ghost()
        elif mode == "resize":
            r = self.items[self.sel]
            r["w"] = max(2, x - r["x"])
            r["h"] = max(2, y - r["y"])
            self.redraw()
        elif mode == "move" and self.sel is not None:
            sx, sy = self.drag["start"]
            dx, dy = x - sx, y - sy
            o = self.drag["orig"]
            it = self.items[self.sel]
            if it["t"] == "wall":
                it.update(x1=o["x1"] + dx, y1=o["y1"] + dy, x2=o["x2"] + dx, y2=o["y2"] + dy)
            else:
                it["x"], it["y"] = o["x"] + dx, o["y"] + dy
            if dx or dy:
                self.drag["moved"] = True
            self.redraw()

    def on_release(self, e):
        if not self.drag:
            return
        x, y = self.pos(e)
        mode = self.drag["mode"]
        changed = False
        if mode == "room":
            x0, y0 = self.drag["start"]
            w, h = abs(x - x0), abs(y - y0)
            if w >= 2 and h >= 2:
                name = self.room_type.get()
                self.items.append({"t": "room", "x": min(x, x0), "y": min(y, y0), "w": w, "h": h,
                                   "name": name, "type": name})
                self.sel = len(self.items) - 1
                changed = True
        elif mode == "wall":
            x0, y0 = self.drag["start"]
            if abs(x - x0) >= abs(y - y0):
                y = y0
            else:
                x = x0
            if math.hypot(x - x0, y - y0) >= 1:
                self.items.append({"t": "wall", "x1": x0, "y1": y0, "x2": x, "y2": y})
                self.sel = len(self.items) - 1
                changed = True
        elif mode == "resize":
            changed = True
        elif mode == "move":
            changed = self.drag.get("moved", False)
        self.drag = None
        self.preview = None
        if changed:
            self.push()
        self.redraw()

    def on_move(self, e):
        x, y = self.pos(e)
        tool = self.tool.get()
        self.status.configure(text=f"x: {self.dim(x)}   y: {self.dim(y)}      {HINTS[tool]}")
        if tool in ("door", "window", "furn") and not self.drag:
            self.preview = ("item", self.new_item(tool, x, y))
            self.draw_ghost()

    def on_double(self, e):
        if self.tool.get() != "select":
            return
        x, y = self.pos(e)
        i = self.pick(x, y)
        if i is None:
            return
        it = self.items[i]
        key = "text" if it["t"] == "text" else "name"
        if key in it:
            new = simpledialog.askstring("Rename", "New name:", initialvalue=it[key], parent=self.root)
            if new:
                it[key] = new
                self.sel = i
                self.push()
                self.redraw()

    def on_list_select(self, event=None):
        s = self.listbox.curselection()
        if s and s[0] < len(self.room_idx):
            self.sel = self.room_idx[s[0]]
            self.tool.set("select")
            self.redraw()

    # ---------- editing ----------
    def cur(self):
        return self.items[self.sel] if self.sel is not None and self.sel < len(self.items) else None

    def apply_props(self):
        it = self.cur()
        if not it:
            return
        try:
            if "w" in it and self.w_var.get():
                it["w"] = max(0.5, float(self.w_var.get()))
            if "h" in it and self.h_var.get():
                it["h"] = max(0.5, float(self.h_var.get()))
        except ValueError:
            messagebox.showerror("Invalid number", "Width and height must be numbers (in feet).")
            return
        if "name" in it and self.name_var.get().strip():
            it["name"] = self.name_var.get().strip()
        if it["t"] == "text" and self.name_var.get().strip():
            it["text"] = self.name_var.get().strip()
        if it["t"] == "room":
            it["pattern"] = self.pat_box.get()
        self.push()
        self.redraw()

    def pick_color(self):
        it = self.cur()
        if not it or it["t"] not in ("room", "furn"):
            messagebox.showinfo("Colour", "Select a room or a piece of furniture first.")
            return
        initial = self.room_color(it) if it["t"] == "room" else furn_fill(it)
        chosen = colorchooser.askcolor(color=initial, parent=self.root)[1]
        if chosen:
            it["custom"] = chosen
            self.push()
            self.redraw()

    def reset_color(self):
        it = self.cur()
        if it and it.get("custom"):
            del it["custom"]
            self.push()
            self.redraw()

    def rotate(self):
        it = self.cur()
        if it is None:
            self.rot = (self.rot + 1) % 4
            self.status.configure(text=f"Placement rotation: {self.rot * 90} degrees")
            return
        if it["t"] in ("door", "window", "furn"):
            it["rot"] = (it["rot"] + 1) % 4
        elif it["t"] == "room":
            it["w"], it["h"] = it["h"], it["w"]
        else:
            return
        self.push()
        self.redraw()

    def delete_selected(self):
        if self.cur() is not None:
            del self.items[self.sel]
            self.sel = None
            self.push()
            self.redraw()


def main():
    root = tk.Tk()
    HouseMap(root)
    root.mainloop()


if __name__ == "__main__":
    main()