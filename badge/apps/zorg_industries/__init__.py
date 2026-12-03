"""Zorg Industries employee ID badge for the Universe 2026 badge."""

import os
import sys

APP_DIR = "/system/apps/zorg_industries"
os.chdir(APP_DIR)
sys.path.insert(0, APP_DIR)

import math
import random

import machine
from badgeware import State

try:
    import secrets
except ImportError:
    secrets = None

badge.mode(HIRES | VSYNC)
screen.antialias = image.X2

# --- Look and feel -----------------------------------------------------------

BLACK = color.rgb(8, 10, 14)
PANEL = color.rgb(24, 28, 36)
STEEL = color.rgb(120, 132, 150)
WHITE = color.rgb(236, 240, 246)
DIM = color.rgb(236, 240, 246, 110)
ORANGE = color.rgb(255, 122, 24)
ORANGE_DIM = color.rgb(255, 122, 24, 70)
GREEN = color.rgb(40, 230, 110)
RED = color.rgb(255, 54, 64)

sans = font.load("/system/assets/fonts/MonaSans-Medium.af")
pixel = font.nope

COMPANY = "ZORG INDUSTRIES"
MOTTO = "Building tomorrow, one widget at a time."

ROLES = [
    "Junior Widget Inspector",
    "Senior Lever Puller",
    "Chief of Shiny Things",
    "Head of Small Gadgets",
    "VP of Large Gadgets",
    "Director of Pockets",
    "Cafeteria Strategist",
]

CLEARANCES = ["C", "B", "A", "AA", "OMEGA"]

MEMOS = [
    "MEMO: The 4th floor vending machine is not a weapon. Stop asking.",
    "REMINDER: Badges must be visible at all times. Yes, all times.",
    "SAFETY: Do not press the red button. There is no red button.",
    "HR: Smiling is now mandatory between 09:00 and 17:00.",
    "FACILITIES: The lift to level 99 is for executives only.",
    "R&D: Prototype 7 has escaped. If found, do not feed it.",
    "FINANCE: Paperclips are a privilege, not a right.",
    "IT: Have you tried turning the planet off and on again?",
]

SCREEN_ID = 0
SCREEN_SCAN = 1
SCREEN_MEMO = 2
SCREEN_COUNT = 3

SCAN_IDLE = 0
SCAN_RUNNING = 1
SCAN_RESULT = 2
SCAN_MS = 2600
RESULT_MS = 3000

MEMO_SPEED = 48  # pixels per second


# --- Settings and saved state -------------------------------------------------

def setting(key):
    return str(getattr(secrets, key, "") or "").strip()


state = {"role": 0, "clearance": 2, "scans": 0}
State.load("zorg_industries", state)


def clamp_index(value, size, default):
    if not isinstance(value, int) or value < 0 or value >= size:
        return default
    return value


state["role"] = clamp_index(state.get("role"), len(ROLES), 0)
state["clearance"] = clamp_index(state.get("clearance"), len(CLEARANCES), 2)
if not isinstance(state.get("scans"), int) or state["scans"] < 0:
    state["scans"] = 0


def save():
    try:
        State.save("zorg_industries", state)
    except OSError as e:
        print("zorg_industries: save failed", e)


name = setting("CONTACT_NAME") or setting("GITHUB_USERNAME") or "NEW HIRE"

uid = bytes(machine.unique_id())
uid_value = 0
for b in uid:
    uid_value = (uid_value * 31 + b) & 0xFFFFFF
employee_no = "ZI-{:02d}-{:06d}".format(uid_value % 97, uid_value % 1000000)


# --- Static artwork built once ------------------------------------------------

def build_barcode(seed):
    bars = []
    x = 0
    value = seed or 1
    while x < 120:
        value = (value * 1103515245 + 12345) & 0x7FFFFFFF
        w = 1 + (value >> 8) % 3
        gap = 1 + (value >> 12) % 3
        bars.append((x, w))
        x += w + gap
    return bars


def build_portrait(seed):
    # Symmetric 5x5 pattern, like an identicon, derived from the badge ID.
    cells = []
    value = seed or 1
    for row in range(5):
        for col in range(3):
            value = (value * 1103515245 + 12345) & 0x7FFFFFFF
            if (value >> 16) & 1:
                cells.append((col, row))
                if col != 2:
                    cells.append((4 - col, row))
    return cells


barcode = build_barcode(uid_value)
portrait = build_portrait(uid_value)

hexagon = shape.regular_polygon(0, 0, 1, 6)
hexagon_ring = shape.regular_polygon(0, 0, 1, 6).stroke(0.18)
panel_shape = shape.rounded_rectangle(0, 0, 1, 1, 0.08)


# --- Drawing helpers ----------------------------------------------------------

def text_width(text, size):
    w, _ = screen.measure_text(text, font_size=size)
    return w


def text_at(text, x, y, size, pen):
    screen.font = sans
    screen.pen = pen
    screen.text(text, x, y, size)


def fit_text(text, x, y, size, max_width, pen):
    screen.font = sans
    w = text_width(text, size)
    if w > max_width:
        size = size * max_width / w
    screen.pen = pen
    screen.text(text, x, y, size)


def center(text, y, size, pen):
    screen.font = sans
    w = text_width(text, size)
    if w > screen.width - 16:
        size = size * (screen.width - 16) / w
        w = screen.width - 16
    screen.pen = pen
    screen.text(text, (screen.width - w) / 2, y, size)


def draw_logo(cx, cy, r, t):
    # Original mark: a hexagon with a stylised "Z" and a slow rotating ring.
    screen.pen = ORANGE
    hexagon_ring.transform = mat3().translate(cx, cy).rotate(t / 40).scale(r)
    screen.shape(hexagon_ring)
    screen.pen = PANEL
    hexagon.transform = mat3().translate(cx, cy).scale(r * 0.78)
    screen.shape(hexagon)
    s = r * 0.42
    w = max(2, r * 0.16)
    screen.pen = WHITE
    screen.shape(shape.line(cx - s, cy - s, cx + s, cy - s, w))
    screen.shape(shape.line(cx + s, cy - s, cx - s, cy + s, w))
    screen.shape(shape.line(cx - s, cy + s, cx + s, cy + s, w))


def draw_header(t):
    screen.pen = PANEL
    screen.rectangle(0, 0, screen.width, 40)
    screen.pen = ORANGE
    screen.rectangle(0, 40, screen.width, 3)
    draw_logo(22, 20, 15, t)
    text_at(COMPANY, 44, 7, 22, WHITE)


def draw_dots(active):
    total_w = SCREEN_COUNT * 12
    x0 = (screen.width - total_w) / 2 + 6
    for i in range(SCREEN_COUNT):
        screen.pen = ORANGE if i == active else STEEL
        screen.shape(shape.circle(x0 + i * 12, 232, 3 if i == active else 2))


def draw_panel(x, y, w, h, pen):
    screen.pen = pen
    panel_shape.transform = mat3().translate(x, y).scale(w, h)
    screen.shape(panel_shape)


# --- Screens ------------------------------------------------------------------

def draw_id(t):
    draw_header(t)

    # Portrait frame
    px, py, cell = 14, 54, 18
    draw_panel(px - 6, py - 6, cell * 5 + 12, cell * 5 + 12, PANEL)
    screen.pen = ORANGE
    for col, row in portrait:
        screen.rectangle(px + col * cell, py + row * cell, cell - 2, cell - 2)

    # Scan line over the portrait
    sweep = (t % 2400) / 2400
    sy = py + sweep * (cell * 5)
    screen.pen = color.rgb(255, 255, 255, 60)
    screen.rectangle(px - 4, int(sy), cell * 5 + 8, 2)

    # Details
    x = 122
    max_w = screen.width - x - 10
    text_at("EMPLOYEE", x, 50, 11, STEEL)
    fit_text(name, x, 62, 26, max_w, WHITE)
    text_at("ROLE", x, 96, 11, STEEL)
    fit_text(ROLES[state["role"]], x, 108, 15, max_w, ORANGE)
    text_at("NO.", x, 132, 11, STEEL)
    text_at(employee_no, x, 144, 15, WHITE)

    # Clearance chip
    level = CLEARANCES[state["clearance"]]
    text_at("CLEARANCE", x, 166, 11, STEEL)
    chip_w = text_width(level, 16) + 16
    draw_panel(x, 178, chip_w, 22, ORANGE)
    text_at(level, x + 8, 180, 16, BLACK)

    # Barcode
    bx, by = 14, 168
    screen.pen = WHITE
    for bar_x, bar_w in barcode:
        if bar_x + bar_w > 96:
            break
        screen.rectangle(bx + bar_x, by, bar_w, 30)
    text_at(employee_no, bx, by + 32, 10, DIM)

    draw_dots(SCREEN_ID)


class Scanner:
    def __init__(self):
        self.mode = SCAN_IDLE
        self.started = 0
        self.granted = True

    def start(self):
        self.mode = SCAN_RUNNING
        self.started = badge.ticks
        # Higher clearance makes access more likely. OMEGA never fails.
        chance = 0.55 + state["clearance"] * 0.12
        self.granted = random.random() < chance
        state["scans"] += 1
        save()

    def update(self):
        now = badge.ticks
        if self.mode == SCAN_RUNNING:
            progress = (now - self.started) / SCAN_MS
            badge.caselights(0.25 + 0.2 * math.sin(now / 60))
            if progress >= 1:
                self.mode = SCAN_RESULT
                self.started = now
        elif self.mode == SCAN_RESULT:
            if (now - self.started) // 250 % 2 == 0:
                badge.caselights(0.4)
            else:
                badge.caselights(0)
            if now - self.started > RESULT_MS:
                self.mode = SCAN_IDLE
                badge.caselights(0)

    def stop(self):
        self.mode = SCAN_IDLE
        badge.caselights(0)

    def draw(self, t):
        draw_header(t)
        cx, cy = screen.width / 2, 120
        now = badge.ticks

        if self.mode == SCAN_IDLE:
            draw_logo(cx, cy, 48, t)
            center("SECURITY CHECKPOINT", 178, 16, WHITE)
            center("Press SELECT to verify clearance", 200, 12, DIM)
        elif self.mode == SCAN_RUNNING:
            progress = min(1, (now - self.started) / SCAN_MS)
            screen.pen = ORANGE_DIM
            for i in range(3):
                r = 30 + ((now / 12 + i * 20) % 60)
                screen.shape(shape.circle(cx, cy, r).stroke(2))
            draw_logo(cx, cy, 30, t * 4)
            center("SCANNING " + employee_no, 178, 14, WHITE)
            bar_w = screen.width - 80
            draw_panel(40, 202, bar_w, 10, PANEL)
            draw_panel(40, 202, max(10, bar_w * progress), 10, ORANGE)
        else:
            pen = GREEN if self.granted else RED
            screen.pen = pen
            screen.shape(shape.circle(cx, cy, 44).stroke(5))
            if self.granted:
                screen.shape(shape.line(cx - 20, cy, cx - 5, cy + 16, 7))
                screen.shape(shape.line(cx - 5, cy + 16, cx + 22, cy - 16, 7))
                center("ACCESS GRANTED", 178, 22, GREEN)
            else:
                screen.shape(shape.line(cx - 18, cy - 18, cx + 18, cy + 18, 7))
                screen.shape(shape.line(cx + 18, cy - 18, cx - 18, cy + 18, 7))
                center("ACCESS DENIED", 178, 22, RED)
            center("Total scans: {}".format(state["scans"]), 206, 11, DIM)

        draw_dots(SCREEN_SCAN)


class Memo:
    def __init__(self):
        self.index = 0
        self.offset = 0.0

    def reset(self):
        self.offset = 0.0

    def update(self):
        self.offset += MEMO_SPEED * (badge.ticks_delta / 1000)
        screen.font = sans
        w = text_width(MEMOS[self.index], 20)
        if self.offset > w + screen.width:
            self.next(1)

    def next(self, step):
        self.index = (self.index + step) % len(MEMOS)
        self.offset = 0.0

    def draw(self, t):
        draw_header(t)
        center("INTERNAL MEMO {}/{}".format(self.index + 1, len(MEMOS)), 56, 14, STEEL)

        draw_panel(10, 86, screen.width - 20, 62, PANEL)
        x = screen.width - self.offset
        text_at(MEMOS[self.index], x, 104, 20, WHITE)
        # Mask the ticker edges so text slides in and out of the panel.
        screen.pen = BLACK
        screen.rectangle(0, 86, 10, 62)
        screen.rectangle(screen.width - 10, 86, 10, 62)

        center(MOTTO, 170, 13, ORANGE)
        center("UP / DOWN: next memo", 200, 11, DIM)
        draw_dots(SCREEN_MEMO)


scanner = Scanner()
memo = Memo()
current = SCREEN_ID


# --- Frame loop ---------------------------------------------------------------

def change_screen(step):
    global current
    if current == SCREEN_SCAN:
        scanner.stop()
    current = (current + step) % SCREEN_COUNT
    if current == SCREEN_MEMO:
        memo.reset()


def handle_input():
    if badge.pressed(BUTTON_RIGHT):
        change_screen(1)
        return
    if badge.pressed(BUTTON_LEFT):
        change_screen(-1)
        return

    if current == SCREEN_ID:
        if badge.pressed(BUTTON_UP):
            state["role"] = (state["role"] + 1) % len(ROLES)
            save()
        elif badge.pressed(BUTTON_DOWN):
            state["role"] = (state["role"] - 1) % len(ROLES)
            save()
        elif badge.pressed(BUTTON_SELECT):
            state["clearance"] = (state["clearance"] + 1) % len(CLEARANCES)
            save()
    elif current == SCREEN_SCAN:
        if badge.pressed(BUTTON_SELECT) and scanner.mode != SCAN_RUNNING:
            scanner.start()
        elif badge.pressed(BUTTON_BACK):
            scanner.stop()
            change_screen(-1)
    elif current == SCREEN_MEMO:
        if badge.pressed(BUTTON_UP):
            memo.next(-1)
        elif badge.pressed(BUTTON_DOWN):
            memo.next(1)
        elif badge.pressed(BUTTON_BACK):
            change_screen(1)


def update():
    handle_input()
    t = badge.ticks

    screen.pen = BLACK
    screen.clear()

    if current == SCREEN_ID:
        draw_id(t)
    elif current == SCREEN_SCAN:
        scanner.update()
        scanner.draw(t)
    else:
        memo.update()
        memo.draw(t)


def on_exit():
    badge.caselights(0)
    save()


run(update)
