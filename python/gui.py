import threading
import time
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox
from tkinter import font as tkfont

from prolog_connector import run_diagnosis


# ==========================================
# MediExpert - Premium Medical Diagnosis GUI
# New in this version:
#   1. Animated match rings (count up from 0)
#   2. Loading spinner (UI never freezes)
#   4. Save Report (.txt)
#   5. Cards appear one by one + severity meter
# ==========================================

# ---------- Colors ----------
NAVY = "#10264A"
DEEP_BLUE = "#1B6B8A"
BLUE = "#1C7CA6"
TEAL = "#1FA89B"
TEAL_DARK = "#168378"
TEAL_LIGHT = "#E3F6F3"
BG = "#EAF0F7"
WHITE = "#FFFFFF"
TEXT = "#26364A"
MUTED = "#74849A"
BORDER = "#DDE6EF"
SHADOW = "#CFD9E5"
CHIP_BG = "#F1F5F9"
CHIP_HOVER = "#E1EBF4"
GREEN = "#16865D"
ORANGE = "#E08A1E"
RED = "#D64545"
PURPLE = "#7B6CC4"

SEVERITY_STYLE = {
    "mild": (GREEN, "#E6F6EE", "✔", "Mild", "Symptoms look mild. Rest and monitor how you feel."),
    "moderate": (ORANGE, "#FDF2E2", "!", "Moderate", "Consider consulting a doctor soon."),
    "severe": (RED, "#FCE9E9", "✖", "Severe", "Please seek urgent medical care."),
    "unknown": (MUTED, "#EDF1F5", "?", "Unknown", "Severity could not be assessed."),
}

SYMPTOM_CATEGORIES = {
    "General": [
        "fever", "mild_fever", "fatigue",
        "body_aches", "chills", "headache", "cough",
    ],
    "Nose and Throat": [
        "sneezing", "runny_nose", "sore_throat",
        "nasal_congestion", "itchy_eyes",
        "difficulty_swallowing", "swollen_lymph_nodes",
        "thick_nasal_discharge", "reduced_smell",
    ],
    "Pain and Migraine": [
        "severe_headache", "light_sensitivity",
        "sound_sensitivity", "facial_pain", "severe_pain",
    ],
    "Digestive": [
        "nausea", "vomiting", "diarrhea",
        "stomach_pain", "persistent_vomiting",
        "severe_dehydration",
    ],
    "Urinary": [
        "frequent_urination", "painful_urination",
        "cloudy_urine", "lower_abdominal_pain",
    ],
    "Warning Signs": [
        "breathing_difficulty", "chest_pain",
        "unconsciousness", "high_fever",
    ],
}

# Shared program state
state = {
    "busy": False,        # True while Prolog is working
    "render_token": 0,    # used to cancel old animations
    "spin_token": 0,      # used to stop the old spinner
    "report": None,       # last diagnosis (for Save Report)
}


# ==========================================
# Helper functions
# ==========================================

def pretty(name):
    return name.replace("_", " ").title()


def hex_to_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def blend(c1, c2, t):
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    mixed = [int(a[i] + (b[i] - a[i]) * t) for i in range(3)]
    return "#%02x%02x%02x" % tuple(mixed)


def round_rect(canvas, x1, y1, x2, y2, r, **kwargs):
    points = [
        x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1,
        x2, y1 + r, x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2,
        x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2,
        x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


# ==========================================
# Custom widgets
# ==========================================

class SlimScrollbar(tk.Canvas):
    """A thin, rounded, modern scrollbar."""

    TRACK = "#EDF2F7"
    THUMB = "#B7C6D8"

    def __init__(self, parent, command, bg=WHITE):
        super().__init__(parent, width=12, bg=bg, highlightthickness=0, bd=0)
        self.command = command
        self.first = 0.0
        self.last = 1.0
        self.hover = False
        self.dragging = False
        self.offset = 0

        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", self._release)

    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self.redraw()

    def _thumb_bounds(self):
        h = self.winfo_height()
        y0, y1 = self.first * h, self.last * h
        if y1 - y0 < 36:
            mid = (y0 + y1) / 2
            y0, y1 = mid - 18, mid + 18
        if y0 < 0:
            y1 -= y0
            y0 = 0
        if y1 > h:
            y0 -= (y1 - h)
            y1 = h
        return y0, y1

    def redraw(self):
        self.delete("all")
        h = self.winfo_height()
        if h < 20:
            return
        self.create_line(6, 6, 6, h - 6, width=6, fill=self.TRACK,
                         capstyle="round")
        if self.last - self.first >= 0.999:
            return
        y0, y1 = self._thumb_bounds()
        color = TEAL if (self.hover or self.dragging) else self.THUMB
        self.create_line(6, y0 + 3, 6, y1 - 3, width=6, fill=color,
                         capstyle="round")

    def _enter(self, event):
        self.hover = True
        self.redraw()

    def _leave(self, event):
        self.hover = False
        self.redraw()

    def _move(self, y):
        h = self.winfo_height()
        if h > 0:
            self.command("moveto", (y - self.offset) / h)

    def _press(self, event):
        y0, y1 = self._thumb_bounds()
        if y0 <= event.y <= y1:
            self.offset = event.y - y0
        else:
            self.offset = (y1 - y0) / 2
            self._move(event.y)
        self.dragging = True
        self.redraw()

    def _drag(self, event):
        if self.dragging:
            self._move(event.y)

    def _release(self, event):
        self.dragging = False
        self.redraw()


class RoundButton(tk.Canvas):
    """A rounded button with hover and press effects."""

    def __init__(self, parent, text, command, bg_color, hover_color,
                 fg=WHITE, font=("Segoe UI", 12, "bold"), height=48,
                 width=1, parent_bg=WHITE, radius=14):
        super().__init__(parent, height=height, width=width, bg=parent_bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.text = text
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.fg = fg
        self.btn_font = font
        self.radius = radius
        self.current = bg_color

        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Enter>", lambda e: self._set(self.hover_color))
        self.bind("<Leave>", lambda e: self._set(self.bg_color))
        self.bind("<ButtonPress-1>", lambda e: self._set(
            blend(self.hover_color, "#000000", 0.15)))
        self.bind("<ButtonRelease-1>", self._click)

    def set_text(self, text):
        self.text = text
        self.draw()

    def _set(self, color):
        self.current = color
        self.draw()

    def _click(self, event):
        self._set(self.hover_color)
        if 0 <= event.x <= self.winfo_width() and \
                0 <= event.y <= self.winfo_height():
            self.command()

    def draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        round_rect(self, 1, 1, w - 1, h - 1, self.radius,
                   fill=self.current, outline="")
        self.create_text(w / 2, h / 2, text=self.text, fill=self.fg,
                         font=self.btn_font)


# ==========================================
# Main Window
# ==========================================

root = tk.Tk()
root.title("MediExpert | Medical Diagnosis System")
root.configure(bg=BG)

screen_w, screen_h = root.winfo_screenwidth(), root.winfo_screenheight()
win_w = min(1240, screen_w - 60)
win_h = min(830, screen_h - 90)
pos_x = max((screen_w - win_w) // 2, 0)
pos_y = max((screen_h - win_h) // 2 - 20, 0)
root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
root.minsize(1000, 620)

pill_font = tkfont.Font(family="Segoe UI", size=9, weight="bold")
tag_font = tkfont.Font(family="Segoe UI", size=9)


# ---------- Header (gradient) ----------
HEADER_H = 104
header = tk.Canvas(root, height=HEADER_H, highlightthickness=0, bg=NAVY)
header.pack(fill="x")


def draw_header(event=None):
    w = max(header.winfo_width(), 1)
    header.delete("all")

    step = 4
    for x in range(0, w, step):
        header.create_rectangle(
            x, 0, x + step, HEADER_H,
            fill=blend(NAVY, DEEP_BLUE, x / w), outline="")

    header.create_oval(w - 300, -150, w - 20, 130, outline="#3B88A8", width=2)
    header.create_oval(w - 220, -120, w + 40, 150, outline="#2F7899", width=1)

    round_rect(header, 36, 26, 90, 80, 16, fill=TEAL, outline="")
    header.create_text(63, 53, text="✚", font=("Segoe UI", 22, "bold"),
                       fill=WHITE)
    header.create_text(106, 42, text="MediExpert", anchor="w",
                       font=("Segoe UI", 25, "bold"), fill=WHITE)
    header.create_text(108, 76, text="Medical Diagnosis Expert System",
                       anchor="w", font=("Segoe UI", 10), fill="#BFE3EA")

    x = w - 36
    for label in reversed(["SWI-Prolog Engine", "8 Conditions", "Rule-Based"]):
        pill_w = pill_font.measure(label) + 30
        round_rect(header, x - pill_w, 36, x, 68, 16,
                   fill="#1D5E7C", outline="#4A9AB8")
        header.create_text(x - pill_w / 2, 52, text=label, font=pill_font,
                           fill=WHITE)
        x -= pill_w + 10


header.bind("<Configure>", draw_header)
tk.Frame(root, bg=TEAL, height=4).pack(fill="x")


# ---------- Footer (packed before body so it always stays visible) ----------
tk.Label(
    root,
    text="Educational prototype  |  Not a substitute for professional medical care",
    font=("Segoe UI", 8), bg=BG, fg=MUTED
).pack(side="bottom", pady=(0, 8))


# ---------- Body ----------
body = tk.Frame(root, bg=BG)
body.pack(fill="both", expand=True, padx=24, pady=(16, 8))
body.grid_columnconfigure(0, weight=6, uniform="cols")
body.grid_columnconfigure(1, weight=5, uniform="cols")
body.grid_rowconfigure(0, weight=1)


def make_card(parent, column, padx, accent):
    """A card with a soft shadow and a colored top strip. Returns content frame."""
    outer = tk.Frame(parent, bg=SHADOW)
    outer.grid(row=0, column=column, sticky="nsew", padx=padx)
    card = tk.Frame(outer, bg=WHITE)
    card.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 3))
    tk.Frame(card, bg=accent, height=4).pack(fill="x")
    content = tk.Frame(card, bg=WHITE)
    content.pack(fill="both", expand=True)
    return content


scroll_canvases = []


def make_scroll_area(parent):
    """Returns (container, canvas, inner_frame) with a slim custom scrollbar."""
    container = tk.Frame(parent, bg=WHITE)
    canvas = tk.Canvas(container, bg=WHITE, highlightthickness=0,
                       yscrollincrement=24)
    scrollbar = SlimScrollbar(container, command=canvas.yview)
    inner = tk.Frame(canvas, bg=WHITE)
    window_id = canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    inner.bind("<Configure>",
               lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>",
                lambda e: canvas.itemconfigure(window_id, width=e.width))

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y", padx=(6, 2))
    scroll_canvases.append(canvas)
    return container, canvas, inner


def on_mousewheel(event):
    try:
        widget = root.winfo_containing(event.x_root, event.y_root)
    except (KeyError, tk.TclError):
        return
    while widget is not None:
        if widget in scroll_canvases:
            if widget.yview() != (0.0, 1.0):
                widget.yview_scroll(-2 if event.delta > 0 else 2, "units")
            return
        widget = widget.master


root.bind_all("<MouseWheel>", on_mousewheel)


def step_header(parent, number, title, subtitle):
    frame = tk.Frame(parent, bg=WHITE)
    tk.Label(frame, text=str(number), font=("Segoe UI", 11, "bold"),
             bg=TEAL, fg=WHITE, width=3, pady=3).pack(side="left")
    box = tk.Frame(frame, bg=WHITE)
    box.pack(side="left", padx=12)
    tk.Label(box, text=title, font=("Segoe UI", 14, "bold"),
             bg=WHITE, fg=NAVY).pack(anchor="w")
    tk.Label(box, text=subtitle, font=("Segoe UI", 9),
             bg=WHITE, fg=MUTED).pack(anchor="w")
    return frame


# ==========================================
# LEFT CARD: Patient info + symptoms + buttons
# ==========================================

left = make_card(body, 0, (0, 10), TEAL)
left.grid_columnconfigure(0, weight=1)
left.grid_rowconfigure(5, weight=1)      # the symptom area grows
# Rows 6 and 7 (buttons) are outside the growing row, so they are never hidden.

step_header(left, 1, "Patient Information",
            "All fields are optional").grid(
    row=0, column=0, sticky="w", padx=22, pady=(18, 10))

info_row = tk.Frame(left, bg=WHITE)
info_row.grid(row=1, column=0, sticky="ew", padx=22)
info_row.grid_columnconfigure(0, weight=3)
info_row.grid_columnconfigure(1, weight=1)
info_row.grid_columnconfigure(2, weight=3)


def make_entry(parent, justify="left"):
    return tk.Entry(
        parent, font=("Segoe UI", 11), relief="flat", bg="#F5F8FC",
        fg=TEXT, insertbackground=TEXT, justify=justify,
        highlightthickness=2, highlightbackground=BORDER,
        highlightcolor=TEAL)


def field_box(column, label, padx):
    box = tk.Frame(info_row, bg=WHITE)
    box.grid(row=0, column=column, sticky="ew", padx=padx)
    tk.Label(box, text=label, font=("Segoe UI", 9, "bold"),
             bg=WHITE, fg=MUTED).pack(anchor="w")
    return box


name_box = field_box(0, "NAME", (0, 12))
name_entry = make_entry(name_box)
name_entry.pack(fill="x", ipady=5, pady=(4, 0))

age_box = field_box(1, "AGE", (0, 12))
age_entry = make_entry(age_box, justify="center")
age_entry.pack(fill="x", ipady=5, pady=(4, 0))

gender_box = field_box(2, "GENDER", (0, 0))
gender_row = tk.Frame(gender_box, bg=WHITE)
gender_row.pack(fill="x", pady=(4, 0))

gender_var = tk.StringVar(value="")
gender_chips = {}


def refresh_gender():
    for value, chip in gender_chips.items():
        if gender_var.get() == value:
            chip.config(bg=TEAL, fg=WHITE, highlightbackground=TEAL)
        else:
            chip.config(bg=CHIP_BG, fg=TEXT, highlightbackground=BORDER)


def select_gender(value):
    gender_var.set("" if gender_var.get() == value else value)
    refresh_gender()


for value in ("Female", "Male", "Other"):
    chip = tk.Label(gender_row, text=value, font=("Segoe UI", 9),
                    bg=CHIP_BG, fg=TEXT, padx=6, pady=9, cursor="hand2",
                    highlightthickness=1, highlightbackground=BORDER)
    chip.pack(side="left", fill="x", expand=True, padx=(0, 4))
    chip.bind("<Button-1>", lambda e, v=value: select_gender(v))
    gender_chips[value] = chip

tk.Frame(left, bg=BORDER, height=1).grid(
    row=2, column=0, sticky="ew", padx=22, pady=(16, 14))

sym_head = step_header(left, 2, "Select Symptoms",
                       "Tap all the symptoms that apply")
sym_head.grid(row=3, column=0, sticky="ew", padx=22, pady=(0, 8))
selected_count = tk.Label(sym_head, text="0 selected",
                          font=("Segoe UI", 9, "bold"),
                          bg=TEAL_LIGHT, fg=TEAL_DARK, padx=14, pady=5)
selected_count.pack(side="right")


sym_container, sym_canvas, sym_frame = make_scroll_area(left)
sym_container.grid(row=5, column=0, sticky="nsew", padx=(18, 14), pady=(0, 6))


# ---------- Symptom chips ----------
symptom_vars = {}
chip_widgets = {}
chip_color = {}
cat_frames = {}


def update_selected_count():
    count = sum(1 for v in symptom_vars.values() if v.get())
    selected_count.config(text=f"{count} selected")


def refresh_chip(symptom, hover=False):
    chip = chip_widgets[symptom]
    base = chip_color[symptom]
    if symptom_vars[symptom].get():
        chip.config(text="✓  " + pretty(symptom), fg=WHITE,
                    bg=blend(base, "#000000", 0.1) if hover else base,
                    highlightbackground=base)
    else:
        chip.config(text=pretty(symptom), fg=TEXT,
                    bg=CHIP_HOVER if hover else CHIP_BG,
                    highlightbackground=BORDER)


def toggle_symptom(symptom):
    var = symptom_vars[symptom]
    var.set(not var.get())
    refresh_chip(symptom, hover=True)
    update_selected_count()


COLUMNS = 3

for category, items in SYMPTOM_CATEGORIES.items():
    accent = RED if category == "Warning Signs" else TEAL

    # Each category lives inside its own frame so search can hide it.
    cat = tk.Frame(sym_frame, bg=WHITE)
    cat.pack(fill="x")
    cat_frames[category] = cat

    head = tk.Frame(cat, bg=WHITE)
    head.pack(fill="x", padx=4, pady=(12, 5))
    tk.Frame(head, bg=accent, width=4, height=14).pack(side="left")
    tk.Label(head, text=category.upper(), font=("Segoe UI", 9, "bold"),
             bg=WHITE, fg=accent if accent == RED else BLUE).pack(
        side="left", padx=8)

    grid = tk.Frame(cat, bg=WHITE)
    grid.pack(fill="x", padx=2)
    for c in range(COLUMNS):
        grid.grid_columnconfigure(c, weight=1, uniform=category)

    for i, symptom in enumerate(items):
        symptom_vars[symptom] = tk.BooleanVar(value=False)
        chip_color[symptom] = accent
        chip = tk.Label(
            grid, text=pretty(symptom), font=("Segoe UI", 9),
            bg=CHIP_BG, fg=TEXT, padx=6, pady=8, cursor="hand2",
            highlightthickness=1, highlightbackground=BORDER)
        chip.grid(row=i // COLUMNS, column=i % COLUMNS,
                  sticky="ew", padx=3, pady=3)
        chip.bind("<Button-1>", lambda e, s=symptom: toggle_symptom(s))
        chip.bind("<Enter>", lambda e, s=symptom: refresh_chip(s, True))
        chip.bind("<Leave>", lambda e, s=symptom: refresh_chip(s, False))
        chip_widgets[symptom] = chip

tk.Frame(sym_frame, bg=WHITE, height=12).pack()


# ---------- Button bar ----------
tk.Frame(left, bg=BORDER, height=1).grid(
    row=6, column=0, sticky="ew", padx=22, pady=(4, 0))

button_bar = tk.Frame(left, bg=WHITE)
button_bar.grid(row=7, column=0, sticky="ew", padx=22, pady=(12, 16))


# ==========================================
# RIGHT CARD: Results
# ==========================================

right = make_card(body, 1, (10, 0), BLUE)
right.grid_columnconfigure(0, weight=1)
right.grid_rowconfigure(1, weight=1)

step_header(right, "✚", "Diagnosis Results",
            "Possible conditions based on your symptoms").grid(
    row=0, column=0, sticky="w", padx=22, pady=(18, 8))

res_container, res_canvas, res_frame = make_scroll_area(right)
res_container.grid(row=1, column=0, sticky="nsew", padx=(18, 14),
                   pady=(0, 14))

wrap_labels = []   # list of (label, offset)


def apply_wraps(width):
    for lbl, offset in list(wrap_labels):
        try:
            lbl.config(wraplength=max(width - offset, 140))
        except tk.TclError:
            pass


res_canvas.bind("<Configure>", lambda e: apply_wraps(e.width), add="+")


def wrapped_label(parent, text, offset, justify="left", **kwargs):
    width = res_canvas.winfo_width()
    lbl = tk.Label(parent, text=text, justify=justify, anchor="w",
                   wraplength=max(width - offset, 200), **kwargs)
    wrap_labels.append((lbl, offset))
    return lbl


def clear_results():
    # Stop any running animation or spinner from the old screen.
    state["render_token"] += 1
    state["spin_token"] += 1
    for child in res_frame.winfo_children():
        child.destroy()
    wrap_labels.clear()


def show_message(title, message, icon="🩺"):
    clear_results()
    box = tk.Frame(res_frame, bg=WHITE)
    box.pack(fill="x", pady=50)
    tk.Label(box, text=icon, font=("Segoe UI Emoji", 38), bg=WHITE).pack()
    tk.Label(box, text=title, font=("Segoe UI", 14, "bold"),
             bg=WHITE, fg=NAVY).pack(pady=(8, 4))
    wrapped_label(box, message, 90, justify="center",
                  font=("Segoe UI", 10), bg=WHITE, fg=MUTED).pack(padx=10)


# ---------- NEW: Loading spinner ----------
def show_loading():
    clear_results()
    token = state["spin_token"]

    box = tk.Frame(res_frame, bg=WHITE)
    box.pack(fill="x", pady=60)

    spinner = tk.Canvas(box, width=76, height=76, bg=WHITE,
                        highlightthickness=0)
    spinner.create_oval(9, 9, 67, 67, outline="#E6ECF3", width=7)
    arc = spinner.create_arc(9, 9, 67, 67, start=90, extent=110,
                             style="arc", outline=TEAL, width=7)
    spinner.pack()

    tk.Label(box, text="Analyzing symptoms...", font=("Segoe UI", 14, "bold"),
             bg=WHITE, fg=NAVY).pack(pady=(14, 4))
    tk.Label(box, text="The Prolog engine is checking its rules.",
             font=("Segoe UI", 10), bg=WHITE, fg=MUTED).pack()

    def spin(angle=90):
        if token != state["spin_token"]:
            return
        try:
            spinner.itemconfigure(arc, start=angle)
            spinner.after(25, spin, (angle - 12) % 360)
        except tk.TclError:
            pass

    spin()


def ring_color(percentage):
    if percentage >= 75:
        return TEAL
    if percentage >= 50:
        return BLUE
    return PURPLE


# ---------- NEW: Animated ring ----------
def draw_ring(parent, percentage, color):
    size = 86
    ring = tk.Canvas(parent, width=size, height=size, bg=WHITE,
                     highlightthickness=0)
    ring.create_oval(9, 9, size - 9, size - 9, outline="#E6ECF3", width=9)
    arc = ring.create_arc(9, 9, size - 9, size - 9, start=90, extent=0,
                          style="arc", outline=color, width=9)
    label = ring.create_text(size / 2, size / 2 - 3, text="0%",
                             font=("Segoe UI", 15, "bold"), fill=NAVY)
    ring.create_text(size / 2, size / 2 + 15, text="match",
                     font=("Segoe UI", 7), fill=MUTED)

    target = min(percentage, 99.9)
    frames = 32

    def animate(i=0):
        t = i / frames
        eased = 1 - (1 - t) ** 3          # starts fast, ends slow
        try:
            ring.itemconfigure(arc, extent=-(target * eased) / 100 * 360)
            ring.itemconfigure(label, text=f"{percentage * eased:.0f}%")
            if i < frames:
                ring.after(16, animate, i + 1)
        except tk.TclError:
            pass                           # ring was destroyed

    animate()
    return ring


def tag_flow(parent, items, max_width):
    row, used = None, 0
    for text in items:
        tag_w = tag_font.measure(text) + 26
        if row is None or used + tag_w > max_width:
            row = tk.Frame(parent, bg=WHITE)
            row.pack(anchor="w", pady=2)
            used = 0
        tk.Label(row, text=text, font=tag_font, bg=TEAL_LIGHT, fg=TEAL_DARK,
                 padx=9, pady=3).pack(side="left", padx=(0, 5))
        used += tag_w + 5


def shadowed(parent, pady=(0, 10)):
    """A white box with a soft shadow. Returns the inner frame."""
    outer = tk.Frame(parent, bg=SHADOW)
    outer.pack(fill="x", pady=pady, padx=(2, 4))
    inner = tk.Frame(outer, bg=WHITE)
    inner.pack(fill="x", padx=(0, 2), pady=(0, 3))
    return inner


def add_summary(symptom_count, condition_count, name, age, gender):
    parts = []
    if name:
        parts.append(name[:30])
    if age:
        parts.append(f"{age} years")
    if gender:
        parts.append(gender)
    if parts:
        tk.Label(res_frame, text="Patient:  " + "  •  ".join(parts),
                 font=("Segoe UI", 11, "bold"), bg=WHITE, fg=NAVY).pack(
            anchor="w", padx=4, pady=(0, 3))

    text = (f"{symptom_count} symptom(s) selected   •   "
            f"{condition_count} possible condition(s)")
    tk.Label(res_frame, text=text, font=("Segoe UI", 9, "bold"),
             bg=WHITE, fg=MUTED).pack(anchor="w", padx=4, pady=(0, 10))


def add_severity_banner(severity, warning):
    color, light, icon, name, message = SEVERITY_STYLE.get(
        severity, SEVERITY_STYLE["unknown"])

    card = shadowed(res_frame)
    tk.Frame(card, bg=color, width=6).pack(side="left", fill="y")

    inner = tk.Frame(card, bg=light)
    inner.pack(side="left", fill="both", expand=True)

    badge = tk.Canvas(inner, width=58, height=58, bg=light,
                      highlightthickness=0)
    badge.create_oval(4, 4, 54, 54, fill=color, outline="")
    badge.create_text(29, 29, text=icon, fill=WHITE,
                      font=("Segoe UI", 18, "bold"))
    badge.pack(side="left", padx=(14, 10), pady=14)

    text_box = tk.Frame(inner, bg=light)
    text_box.pack(side="left", fill="x", expand=True, pady=12, padx=(0, 12))
    tk.Label(text_box, text="SEVERITY LEVEL", font=("Segoe UI", 8, "bold"),
             bg=light, fg=color).pack(anchor="w")
    tk.Label(text_box, text=name.upper(), font=("Segoe UI", 16, "bold"),
             bg=light, fg=color).pack(anchor="w")
    wrapped_label(text_box, message, 150, font=("Segoe UI", 9),
                  bg=light, fg=TEXT).pack(anchor="w")

    # NEW: 3-step severity meter (mild - moderate - severe)
    levels = ["mild", "moderate", "severe"]
    level_index = levels.index(severity) if severity in levels else -1
    meter = tk.Frame(text_box, bg=light)
    meter.pack(anchor="w", pady=(8, 0))
    for i in range(3):
        tk.Frame(meter, width=52, height=7,
                 bg=color if i <= level_index else "#D5DEE8").pack(
            side="left", padx=(0, 5))

    if warning:
        warn = shadowed(res_frame)
        tk.Frame(warn, bg=RED, width=6).pack(side="left", fill="y")
        warn_inner = tk.Frame(warn, bg="#FFF1F1")
        warn_inner.pack(side="left", fill="both", expand=True)
        tk.Label(warn_inner, text="⚠", font=("Segoe UI Emoji", 20),
                 bg="#FFF1F1", fg=RED).pack(side="left", padx=(14, 8),
                                            pady=12)
        warn_box = tk.Frame(warn_inner, bg="#FFF1F1")
        warn_box.pack(side="left", fill="x", expand=True, pady=10,
                      padx=(0, 12))
        tk.Label(warn_box, text="URGENT WARNING", font=("Segoe UI", 8, "bold"),
                 bg="#FFF1F1", fg=RED).pack(anchor="w")
        wrapped_label(warn_box, warning, 150, font=("Segoe UI", 10, "bold"),
                      bg="#FFF1F1", fg=RED).pack(anchor="w")


def add_age_note(note):
    box = shadowed(res_frame)
    tk.Frame(box, bg=ORANGE, width=6).pack(side="left", fill="y")
    inner = tk.Frame(box, bg="#FFF6E5")
    inner.pack(side="left", fill="both", expand=True)
    text_box = tk.Frame(inner, bg="#FFF6E5")
    text_box.pack(fill="x", padx=16, pady=12)
    tk.Label(text_box, text="AGE NOTE", font=("Segoe UI", 8, "bold"),
             bg="#FFF6E5", fg=ORANGE).pack(anchor="w")
    wrapped_label(text_box, note, 120, font=("Segoe UI", 10, "bold"),
                  bg="#FFF6E5", fg="#8A5A12").pack(anchor="w", pady=(2, 0))


def add_condition_card(item, rank):
    percentage = float(item["percentage"])
    color = ring_color(percentage)

    card = shadowed(res_frame)
    tk.Frame(card, bg=color, width=6).pack(side="left", fill="y")

    content = tk.Frame(card, bg=WHITE)
    content.pack(side="left", fill="both", expand=True, padx=14, pady=14)
    content.grid_columnconfigure(1, weight=1)

    draw_ring(content, percentage, color).grid(
        row=0, column=0, sticky="n", padx=(0, 14))

    details = tk.Frame(content, bg=WHITE)
    details.grid(row=0, column=1, sticky="new")

    title_row = tk.Frame(details, bg=WHITE)
    title_row.pack(fill="x")
    tk.Label(title_row, text=pretty(item["disease"]),
             font=("Segoe UI", 14, "bold"), bg=WHITE, fg=NAVY).pack(
        side="left")
    if rank == 0:
        tk.Label(title_row, text="TOP MATCH", font=("Segoe UI", 7, "bold"),
                 bg=color, fg=WHITE, padx=7, pady=2).pack(
            side="left", padx=8)

    tk.Label(details, text="MATCHING SYMPTOMS", font=("Segoe UI", 8, "bold"),
             bg=WHITE, fg=MUTED).pack(anchor="w", pady=(8, 2))
    tag_flow(details, [pretty(s) for s in item["symptoms"]],
             max(res_canvas.winfo_width() - 190, 200))

    tk.Label(details, text="WHAT YOU CAN DO", font=("Segoe UI", 8, "bold"),
             bg=WHITE, fg=MUTED).pack(anchor="w", pady=(8, 2))
    wrapped_label(details, item["advice"], 185, font=("Segoe UI", 10),
                  bg=WHITE, fg=TEXT).pack(anchor="w")


def add_disclaimer():
    box = shadowed(res_frame, pady=(2, 6))
    inner = tk.Frame(box, bg="#FFF9E8")
    inner.pack(fill="x")
    tk.Label(inner, text="ℹ", font=("Segoe UI", 14, "bold"), bg="#FFF9E8",
             fg=ORANGE).pack(side="left", padx=(12, 8), pady=10)
    wrapped_label(
        inner,
        "Educational prototype. Match percentages show symptom overlap "
        "only, not medical probability. Always consult a qualified "
        "healthcare professional.",
        110, font=("Segoe UI", 8), bg="#FFF9E8", fg="#8A6D1D").pack(
        side="left", fill="x", expand=True, padx=(0, 12), pady=8)


# ==========================================
# NEW: Save Report
# ==========================================

def build_report_text(report):
    data = report["data"]
    line = "=" * 56
    out = [line, "  MediExpert - Medical Diagnosis Report", line,
           f"Date     : {report['time']}"]

    if report["name"]:
        out.append(f"Name     : {report['name']}")
    if report["age"]:
        out.append(f"Age      : {report['age']}")
    if report["gender"]:
        out.append(f"Gender   : {report['gender']}")

    out.append("")
    out.append("SELECTED SYMPTOMS")
    out.append("-" * 56)
    for s in report["symptoms"]:
        out.append(f"  - {pretty(s)}")

    out.append("")
    out.append("SEVERITY")
    out.append("-" * 56)
    out.append(f"  {str(data.get('severity', 'unknown')).upper()}")
    if data.get("warning"):
        out.append(f"  {data['warning']}")
    if data.get("age_note"):
        out.append(f"  {data['age_note']}")

    out.append("")
    out.append("POSSIBLE CONDITIONS")
    out.append("-" * 56)
    if report["results"]:
        for n, item in enumerate(report["results"], 1):
            out.append(f"{n}. {pretty(item['disease'])} "
                       f"- {float(item['percentage']):.0f}% match")
            out.append("   Matching symptoms: " +
                       ", ".join(pretty(s) for s in item["symptoms"]))
            out.append(f"   Advice: {item['advice']}")
            out.append("")
    else:
        out.append("  No condition matched (below the 40% threshold).")
        out.append("")

    out.append(line)
    out.append("Educational prototype. Match percentages show symptom")
    out.append("overlap only, not medical probability. Please consult a")
    out.append("qualified healthcare professional.")
    out.append(line)
    return "\n".join(out)


def save_report():
    report = state["report"]
    if not report:
        messagebox.showinfo("No Report Yet",
                            "Please run a diagnosis first, then save the report.")
        return

    default_name = "MediExpert_Report_" + \
        datetime.now().strftime("%Y%m%d_%H%M") + ".txt"
    path = filedialog.asksaveasfilename(
        title="Save Diagnosis Report",
        defaultextension=".txt",
        initialfile=default_name,
        filetypes=[("Text file", "*.txt")])
    if not path:
        return

    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(build_report_text(report))
    except OSError as error:
        messagebox.showerror("Save Error", str(error))
        return
    messagebox.showinfo("Report Saved", f"Report saved to:\n{path}")


# ==========================================
# Actions
# ==========================================

def render_results(data, selected, name, age, gender):
    """Show results. Condition cards appear one by one."""
    results = sorted(data["results"], key=lambda r: r["percentage"],
                     reverse=True)

    state["report"] = {
        "time": datetime.now().strftime("%d %B %Y, %I:%M %p"),
        "name": name, "age": age, "gender": gender,
        "symptoms": selected, "data": data, "results": results,
    }

    clear_results()
    token = state["render_token"]

    add_summary(len(selected), len(results), name, age, gender)
    add_severity_banner(data.get("severity", "unknown"),
                        data.get("warning", ""))
    if data.get("age_note"):
        add_age_note(data["age_note"])
    res_canvas.yview_moveto(0)

    def finish():
        add_disclaimer()
        root.update_idletasks()
        apply_wraps(res_canvas.winfo_width())

    if not results:
        box = shadowed(res_frame)
        wrapped_label(
            box,
            "No condition matched the selected symptoms (below the 40% "
            "threshold). Please consult a healthcare professional.",
            80, font=("Segoe UI", 10), bg=WHITE, fg=TEXT).pack(
            anchor="w", padx=16, pady=16)
        finish()
        return

    def build(i=0):
        if token != state["render_token"]:
            return                          # user pressed Reset / Diagnose again
        if i < len(results):
            add_condition_card(results[i], i)
            root.update_idletasks()
            apply_wraps(res_canvas.winfo_width())
            root.after(160, build, i + 1)
        else:
            finish()

    build()


def diagnose():
    if state["busy"]:
        return

    age = age_entry.get().strip()
    if age and (not age.isdigit() or not 1 <= int(age) <= 120):
        messagebox.showerror("Invalid Age",
                             "Please enter a valid age between 1 and 120.")
        return

    selected = [s for s, v in symptom_vars.items() if v.get()]
    if not selected:
        messagebox.showwarning("No Symptoms Selected",
                               "Please select at least one symptom.")
        return

    age_value = int(age) if age else None
    patient_name = name_entry.get().strip()
    patient_gender = gender_var.get()

    state["busy"] = True
    diagnose_button.set_text("Analyzing...")
    show_loading()

    # Prolog runs in a background thread so the window never freezes.
    holder = {}

    def worker():
        try:
            holder["data"] = run_diagnosis(selected, age_value)
        except Exception as error:
            holder["error"] = error

    started = time.time()
    threading.Thread(target=worker, daemon=True).start()

    def poll():
        finished = "data" in holder or "error" in holder
        # keep the spinner visible for at least 0.8 seconds
        if not (finished and time.time() - started >= 0.8):
            root.after(50, poll)
            return

        state["busy"] = False
        diagnose_button.set_text("✚   Diagnose Now")

        if "error" in holder:
            show_message("Something went wrong", str(holder["error"]), "⚠")
            messagebox.showerror("Diagnosis Error", str(holder["error"]))
            return

        render_results(holder["data"], selected, patient_name, age,
                       patient_gender)

    poll()


def reset_form():
    if state["busy"]:
        return
    state["report"] = None
    name_entry.delete(0, "end")
    age_entry.delete(0, "end")
    gender_var.set("")
    refresh_gender()
    for symptom, var in symptom_vars.items():
        var.set(False)
        refresh_chip(symptom)
    update_selected_count()
    sym_canvas.yview_moveto(0)
    show_message("Ready", "Select your symptoms and press Diagnose Now.")


diagnose_button = RoundButton(
    button_bar, "✚   Diagnose Now", diagnose, TEAL, TEAL_DARK)
diagnose_button.pack(side="left", fill="x", expand=True, padx=(0, 10))

save_button = RoundButton(
    button_bar, "💾  Save Report", save_report, "#DCEFF6", "#C6E3EE",
    fg=DEEP_BLUE, font=("Segoe UI", 10, "bold"), width=140)
save_button.pack(side="left", padx=(0, 10))

reset_button = RoundButton(
    button_bar, "Reset", reset_form, "#E8EEF5", "#D6E0EB", fg=NAVY,
    font=("Segoe UI", 11, "bold"), width=90)
reset_button.pack(side="right")

show_message("Ready", "Select your symptoms and press Diagnose Now.")


# ==========================================
# Run
# ==========================================

if __name__ == "__main__":
    root.mainloop()