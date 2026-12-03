"""
CRICKET  -  a top-down batting game built with pygame / pygame-ce

You are chasing a target. Aim your shot, time your swing, find the gaps in the field.
  A / D (or Left / Right) .... aim the shot
  SPACE ...................... swing the bat
  hold W / Up while swinging . lofted shot (6s, but risky: you can be caught)
  hold S / Down while swinging defensive block
  P ......................... pause        ESC ... menu
"""
import array
import math
import random
import sys

import pygame
from pygame.math import Vector2 as V

# ---------- Settings ----------
WIDTH, HEIGHT = 900, 700
FPS = 60
CX, CY = 450, 330                # centre of the field
FIELD_R = 300                    # boundary rope radius
PITCH_W = 44
BOWL_Y = 190                     # where the bowler releases the ball
BAT_Y = 470                      # batsman
STUMP_Y = BAT_Y + 26
HIT_Y = BAT_Y - 12               # ideal contact point
SWING_FRAMES = 9
CONTACT_FRAME = 4
BAT_REACH = 40                   # sideways reach of the bat
GRAV = 0.30
FRICTION = 0.985
FIELDER_SPEED = 2.8
OVERS_OPTIONS = [1, 2, 3, 5]

# (angle from straight-up in degrees, distance from field centre)
FIELD_SPOTS = [(-150, 215), (-110, 190), (-70, 230), (-30, 175),
               (10, 255), (50, 185), (90, 235), (125, 200)]

# Colours
GRASS_A = (34, 128, 62)
GRASS_B = (40, 140, 70)
OUTSIDE = (22, 70, 40)
PITCH = (205, 180, 125)
WHITE = (240, 240, 240)
BLACK = (0, 0, 0)
YELLOW = (250, 210, 60)
RED = (230, 70, 70)
GREEN = (90, 220, 120)
CYAN = (90, 200, 255)
ORANGE = (255, 150, 40)
PANEL = (20, 30, 28)


# ---------- Sound ----------
class Sounds:
    def __init__(self):
        self.ok = False
        self.sfx = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 1, 512)
            info = pygame.mixer.get_init()
            if info is None or info[1] != -16:
                return
            self.rate, _, self.ch = info
            tau = 2 * math.pi
            self.sfx = {
                "hit": self._build(lambda t, k: (1 - k) ** 2 * (0.5 * math.sin(tau * 1500 * t) + 0.5 * random.uniform(-1, 1)), 0.08, 0.6),
                "wicket": self._build(lambda t, k: (1 - k) * (math.sin(tau * 150 * t) + 0.5 * random.uniform(-1, 1)), 0.35, 0.5),
                "boundary": self._build(lambda t, k: (1 - k) * math.sin(tau * [523, 659, 784, 1047][min(3, int(k * 4))] * t), 0.4, 0.35),
                "select": self._build(lambda t, k: (1 - k) * math.sin(tau * 700 * t), 0.06, 0.25),
            }
            self.ok = True
        except Exception:
            self.ok = False

    def _build(self, gen, dur, vol):
        n = int(self.rate * dur)
        data = array.array("h")
        for i in range(n):
            v = int(32767 * vol * gen(i / self.rate, i / n))
            data.append(v)
            if self.ch == 2:
                data.append(v)
        return pygame.mixer.Sound(buffer=data.tobytes())

    def play(self, name):
        if self.ok:
            try:
                self.sfx[name].play()
            except Exception:
                pass


# ---------- Helpers ----------
def draw_text(screen, font, msg, color, pos, center=False):
    surf = font.render(msg, True, color)
    rect = surf.get_rect(center=pos) if center else surf.get_rect(topleft=pos)
    screen.blit(font.render(msg, True, BLACK), rect.move(2, 2))
    screen.blit(surf, rect)


def seg_dist(p, a, b):
    ab = b - a
    l2 = ab.length_squared()
    if l2 == 0:
        return (p - a).length()
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    return (p - (a + ab * t)).length()


def make_background():
    bg = pygame.Surface((WIDTH, HEIGHT))
    bg.fill(OUTSIDE)
    for i, r in enumerate(range(FIELD_R, 0, -30)):
        pygame.draw.circle(bg, GRASS_A if i % 2 == 0 else GRASS_B, (CX, CY), r)
    pygame.draw.circle(bg, (150, 205, 150), (CX, CY), 150, 1)           # inner circle
    pygame.draw.circle(bg, WHITE, (CX, CY), FIELD_R, 4)                  # boundary rope
    pygame.draw.rect(bg, PITCH, (CX - PITCH_W // 2, BOWL_Y - 30, PITCH_W, STUMP_Y - BOWL_Y + 60))
    for y in (BOWL_Y, BAT_Y + 8):                                        # creases
        pygame.draw.line(bg, WHITE, (CX - PITCH_W // 2, y), (CX + PITCH_W // 2, y), 2)
    for y in (BOWL_Y - 26, STUMP_Y):                                     # stumps
        for dx in (-7, 0, 7):
            pygame.draw.circle(bg, (250, 245, 220), (CX + dx, y), 3)
    return bg


# ---------- Match state ----------
def spawn_fielders():
    fs = []
    for a, r in FIELD_SPOTS:
        a2 = math.radians(a + random.uniform(-6, 6))
        r2 = r + random.uniform(-12, 12)
        home = V(CX + math.sin(a2) * r2, CY - math.cos(a2) * r2)
        fs.append({"home": V(home), "pos": V(home), "keeper": False})
    keeper = V(CX, STUMP_Y + 42)
    fs.append({"home": V(keeper), "pos": V(keeper), "keeper": True})
    return fs


def new_match(overs):
    return {
        "overs": overs,
        "balls_total": overs * 6,
        "runs": 0,
        "wkts": 0,
        "balls": 0,
        "max_wkts": 5,
        "target": overs * random.randint(7, 10) + random.randint(1, 4),
        "history": [],
        "stage": "ready",
        "ready_t": 90,
        "aim": 0.0,
        "delivery": None,
        "swing_t": None,
        "swung": False,
        "shot": "drive",
        "ball": None,
        "fielders": spawn_fielders(),
        "banner": None,
        "result_t": 0,
        "feedback": "Aim with A / D, then press SPACE to swing!",
        "done": False,
        "field_frames": 0,
        "paused": False,
    }


def new_delivery(m):
    kind = random.choices(["Fast", "Medium", "Spin"], weights=[3, 4, 3])[0]
    base = {"Fast": 8.2, "Medium": 6.6, "Spin": 5.2}[kind]
    speed = base * min(1.25, 1 + 0.01 * m["balls"])
    wide = random.random() < 0.08
    if wide:
        off = random.choice([-1, 1]) * random.uniform(62, 90)
    else:
        off = random.uniform(-44, 44)
    swing = random.uniform(-22, 22) * (1.7 if kind == "Spin" else 1.0)
    x0 = CX + random.uniform(-5, 5)
    return {"kind": kind, "speed": speed, "x0": x0, "x1": CX + off, "swing": swing,
            "x": x0, "y": float(BOWL_Y), "wide": wide}


def outcome(text, runs=0, wicket=False, legal=True, color=WHITE, sub=""):
    return {"text": text, "runs": runs, "wicket": wicket, "legal": legal, "color": color, "sub": sub}


def final_text(m):
    if m["runs"] >= m["target"]:
        left = m["balls_total"] - m["balls"]
        return "YOU WIN!", GREEN, f"Chased {m['target']} with {left} balls and {m['max_wkts'] - m['wkts']} wickets to spare"
    if m["runs"] == m["target"] - 1:
        return "MATCH TIED!", YELLOW, "So close - scores are level"
    return "YOU LOSE", RED, f"You needed {m['target'] - m['runs']} more runs"


def finish_ball(m, snd, out):
    m["runs"] += out["runs"]
    if out["wicket"]:
        m["wkts"] += 1
        snd.play("wicket")
    elif out["runs"] >= 4:
        snd.play("boundary")
    if out["legal"]:
        m["balls"] += 1
    sym = "W" if out["wicket"] else ("Wd" if not out["legal"] else str(out["runs"]))
    m["history"].append(sym)
    m["history"] = m["history"][-6:]
    m["banner"] = out
    m["result_t"] = 110
    m["stage"] = "result"
    m["ball"] = None
    if m["runs"] >= m["target"] or m["wkts"] >= m["max_wkts"] or m["balls"] >= m["balls_total"]:
        m["done"] = True


# ---------- Batting ----------
def try_swing(m, keys):
    if m["stage"] == "bowling" and not m["swung"] and not m["paused"]:
        m["swung"] = True
        m["swing_t"] = 0
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            m["shot"] = "loft"
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            m["shot"] = "defend"
        else:
            m["shot"] = "drive"


def contact(m, snd):
    d = m["delivery"]
    dx, dy = d["x"] - CX, d["y"] - HIT_Y
    if abs(dx) > BAT_REACH or abs(dy) > 38:
        m["feedback"] = "Swing and a miss!" if abs(dx) <= BAT_REACH else "Out of reach!"
        return

    shot = m["shot"]
    q = abs(dy)
    quality = "perfect" if q < 10 else ("good" if q < 20 else "edge")
    when = "early" if dy < 0 else "late"
    ang = m["aim"] + dx * 0.25 + dy * 0.35 + random.uniform(-1, 1)
    speed, vz = 0.0, 0.0

    if quality == "edge":
        if shot == "defend":
            speed, ang = 2.0, random.uniform(-60, 60)
            m["feedback"] = f"Edged it softly ({when})"
        elif shot == "loft":
            speed, vz = 3.5, 5.5
            ang = m["aim"] + random.uniform(-30, 30)
            m["feedback"] = f"Mistimed - it's gone up! ({when})"
        else:
            if random.random() < 0.5:
                snd.play("hit")
                finish_ball(m, snd, outcome("CAUGHT BEHIND!", wicket=True, color=RED,
                                            sub=f"Thick edge to the keeper ({when})"))
                return
            speed, ang = 7.5, 180 + random.uniform(-35, 35)
            m["feedback"] = f"Thick edge! ({when})"
    else:
        perfect = quality == "perfect"
        if shot == "drive":
            speed = 13.5 if perfect else 10.0
        elif shot == "loft":
            speed, vz = (11.0, 6.5) if perfect else (7.5, 6.3)
        else:
            speed = 2.5 if perfect else 3.5
        m["feedback"] = "PERFECT TIMING!" if perfect else f"Good contact ({when})"

    rad = math.radians(ang)
    vel = V(math.sin(rad) * speed, -math.cos(rad) * speed)
    pos = V(d["x"], d["y"])
    ball = {"pos": pos, "vel": vel, "z": 0.0, "vz": vz, "air": vz > 0, "land": None}
    if ball["air"]:
        ball["land"] = pos + vel * (2 * vz / GRAV)
    m["ball"] = ball
    m["stage"] = "fielding"
    m["field_frames"] = 0
    snd.play("hit")


def move_toward(f, target):
    step = target - f["pos"]
    dist = step.length()
    if dist > FIELDER_SPEED:
        f["pos"] = f["pos"] + step * (FIELDER_SPEED / dist)
    else:
        f["pos"] = V(target)


def runs_from_distance(pos):
    d = (pos - V(CX, BAT_Y)).length()
    if d < 70:
        return 0
    if d < 210:
        return 1
    if d < 330:
        return 2
    return 3


def update_fielding(m, snd):
    b = m["ball"]
    fs = m["fielders"]
    m["field_frames"] += 1
    prev = V(b["pos"])
    b["pos"] = b["pos"] + b["vel"]
    centre = V(CX, CY)

    if b["air"]:
        b["z"] += b["vz"]
        b["vz"] -= GRAV
        if (b["pos"] - centre).length() > FIELD_R:
            finish_ball(m, snd, outcome("SIX!", runs=6, color=YELLOW, sub=m["feedback"]))
            return
        if b["z"] <= 0:
            b["z"] = 0.0
            b["air"] = False
            b["vel"] = b["vel"] * 0.55
            for f in fs:
                if (f["pos"] - b["pos"]).length() < 24 and random.random() < 0.88:
                    finish_ball(m, snd, outcome("CAUGHT!", wicket=True, color=RED, sub="A fielder takes the catch"))
                    return
    else:
        b["vel"] = b["vel"] * FRICTION
        if b["vel"].length() < 0.15:
            b["vel"] = V(0, 0)
        if (b["pos"] - centre).length() > FIELD_R:
            finish_ball(m, snd, outcome("FOUR!", runs=4, color=YELLOW, sub=m["feedback"]))
            return
        for f in fs:
            if seg_dist(f["pos"], prev, b["pos"]) < 17:
                r = runs_from_distance(b["pos"])
                txt = {0: "No run", 1: "1 run", 2: "2 runs", 3: "3 runs"}[r]
                finish_ball(m, snd, outcome(txt, runs=r, color=WHITE if r else GRAY_TEXT, sub=m["feedback"]))
                return
        if m["field_frames"] > 900:
            finish_ball(m, snd, outcome("1 run", runs=1, sub=m["feedback"]))
            return

    # Fielders chase the ball (or the landing spot)
    target = b["land"] if b["air"] else b["pos"] + b["vel"] * 4
    chasers = sorted((f for f in fs if not f["keeper"]), key=lambda f: (f["pos"] - target).length())[:3]
    for f in chasers:
        move_toward(f, target)
    for f in fs:
        if f["keeper"] and (b["pos"] - f["pos"]).length() < 140:
            move_toward(f, target)


GRAY_TEXT = (190, 190, 190)


def update(m, keys, snd):
    if m["paused"]:
        return
    st = m["stage"]

    if st in ("ready", "bowling"):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            m["aim"] -= 1.6
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            m["aim"] += 1.6
        m["aim"] = max(-100.0, min(100.0, m["aim"]))

    if st == "ready":
        m["ready_t"] -= 1
        if m["ready_t"] <= 0:
            m["delivery"] = new_delivery(m)
            m["swing_t"] = None
            m["swung"] = False
            m["fielders"] = spawn_fielders()
            m["stage"] = "bowling"
            m["feedback"] = f"{m['delivery']['kind']} delivery!"

    elif st == "bowling":
        d = m["delivery"]
        d["y"] += d["speed"]
        prog = min(1.0, (d["y"] - BOWL_Y) / (STUMP_Y - BOWL_Y))
        d["x"] = d["x0"] + (d["x1"] - d["x0"]) * prog + d["swing"] * math.sin(math.pi * prog)

        if m["swing_t"] is not None:
            m["swing_t"] += 1
            if m["swing_t"] == CONTACT_FRAME:
                contact(m, snd)
                if m["stage"] != "bowling":
                    return
            if m["swing_t"] >= SWING_FRAMES:
                m["swing_t"] = None

        if d["y"] >= STUMP_Y and m["swing_t"] is None:
            if d["wide"]:
                finish_ball(m, snd, outcome("WIDE!", runs=1, legal=False, color=CYAN, sub="Extra run - bowl it again"))
            elif abs(d["x"] - CX) <= 12:
                finish_ball(m, snd, outcome("BOWLED!", wicket=True, color=RED,
                                            sub="Missed it!" if m["swung"] else "You left a straight one!"))
            else:
                finish_ball(m, snd, outcome("DOT BALL", color=GRAY_TEXT,
                                            sub="Swung and missed" if m["swung"] else "Left alone"))

    elif st == "fielding":
        update_fielding(m, snd)

    elif st == "result":
        m["result_t"] -= 1
        if m["result_t"] <= 0:
            if m["done"]:
                m["stage"] = "over"
            else:
                m["stage"] = "ready"
                m["ready_t"] = 70
                m["delivery"] = None
                m["swing_t"] = None
                m["feedback"] = "Aim with A / D, then press SPACE to swing!"


# ---------- Drawing ----------
def draw_match(screen, bg, m, fonts):
    font, small, big, mid = fonts
    screen.blit(bg, (0, 0))

    # Fielders
    for f in m["fielders"]:
        col = (240, 200, 60) if f["keeper"] else (60, 110, 230)
        pygame.draw.circle(screen, BLACK, (int(f["pos"].x) + 1, int(f["pos"].y) + 2), 9)
        pygame.draw.circle(screen, col, (int(f["pos"].x), int(f["pos"].y)), 9)
        pygame.draw.circle(screen, (230, 190, 150), (int(f["pos"].x), int(f["pos"].y)), 4)

    # Bowler
    pygame.draw.circle(screen, ORANGE, (CX, BOWL_Y - 36), 9)
    pygame.draw.circle(screen, (230, 190, 150), (CX, BOWL_Y - 36), 4)

    # Timing ring + aim arrow (before the shot)
    if m["stage"] in ("ready", "bowling"):
        pygame.draw.circle(screen, (255, 255, 255), (CX, HIT_Y), BAT_REACH, 1)
        rad = math.radians(m["aim"])
        direction = V(math.sin(rad), -math.cos(rad))
        keys = pygame.key.get_pressed()
        col = YELLOW if (keys[pygame.K_UP] or keys[pygame.K_w]) else (CYAN if (keys[pygame.K_DOWN] or keys[pygame.K_s]) else WHITE)
        for i in range(2, 13):
            if i % 2 == 0:
                a = V(CX, BAT_Y) + direction * (i * 10)
                pygame.draw.circle(screen, col, (int(a.x), int(a.y)), 3)
        tip = V(CX, BAT_Y) + direction * 135
        pygame.draw.circle(screen, col, (int(tip.x), int(tip.y)), 7, 2)

    # Batsman and bat
    pygame.draw.circle(screen, BLACK, (CX - 3, BAT_Y + 7), 12)
    pygame.draw.circle(screen, (40, 70, 190), (CX - 4, BAT_Y + 4), 12)
    pygame.draw.circle(screen, (230, 230, 240), (CX - 4, BAT_Y + 2), 6)
    pivot = V(CX + 10, BAT_Y - 2)
    if m["swing_t"] is not None:
        a = math.radians(-110 + 220 * m["swing_t"] / SWING_FRAMES)
    else:
        a = math.radians(180)
    tip = pivot + V(math.sin(a), -math.cos(a)) * 36
    pygame.draw.line(screen, (230, 200, 130), pivot, tip, 7)
    pygame.draw.line(screen, (120, 80, 40), pivot, pivot + (tip - pivot) * 0.3, 5)

    # Ball
    if m["stage"] == "bowling":
        d = m["delivery"]
        prog = min(1.0, (d["y"] - BOWL_Y) / (STUMP_Y - BOWL_Y))
        r = int(4 + 4 * prog)
        pygame.draw.ellipse(screen, (15, 50, 25), (int(d["x"]) - r, int(d["y"]) + r // 2, r * 2, r))
        pygame.draw.circle(screen, (190, 30, 40), (int(d["x"]), int(d["y"])), r)
        pygame.draw.circle(screen, WHITE, (int(d["x"]), int(d["y"])), r, 1)
    elif m["stage"] == "fielding" and m["ball"]:
        b = m["ball"]
        px, py = int(b["pos"].x), int(b["pos"].y)
        pygame.draw.ellipse(screen, (15, 50, 25), (px - 5, py + 1, 10, 5))
        r = 5 + int(b["z"] * 0.06)
        pygame.draw.circle(screen, (190, 30, 40), (px, py - int(b["z"] * 0.5)), r)
        pygame.draw.circle(screen, WHITE, (px, py - int(b["z"] * 0.5)), r, 1)

    # --- HUD ---
    pygame.draw.rect(screen, PANEL, (10, 10, 250, 70), border_radius=10)
    draw_text(screen, small, "SCORE", GRAY_TEXT, (22, 16))
    draw_text(screen, mid, f"{m['runs']}/{m['wkts']}", YELLOW, (22, 36))
    draw_text(screen, small, f"Overs {m['balls'] // 6}.{m['balls'] % 6} / {m['overs']}", WHITE, (130, 44))

    pygame.draw.rect(screen, PANEL, (WIDTH - 260, 10, 250, 70), border_radius=10)
    need = max(0, m["target"] - m["runs"])
    left = m["balls_total"] - m["balls"]
    draw_text(screen, small, f"TARGET  {m['target']}", GRAY_TEXT, (WIDTH - 248, 16))
    draw_text(screen, font, f"Need {need} off {left}", WHITE, (WIDTH - 248, 40))

    for i, sym in enumerate(m["history"]):
        x = CX - 75 + i * 30
        col = RED if sym == "W" else (YELLOW if sym in ("4", "6") else (CYAN if sym == "Wd" else (70, 80, 78)))
        pygame.draw.circle(screen, col, (x, 22), 12)
        draw_text(screen, small, sym, BLACK if col in (YELLOW, CYAN) else WHITE, (x, 22), center=True)

    draw_text(screen, font, m["feedback"], WHITE, (CX, 655), center=True)
    draw_text(screen, small, "A/D aim  |  SPACE swing (a touch early!)  |  hold W = lofted, S = defend  |  P pause  |  ESC menu",
              GRAY_TEXT, (CX, 685), center=True)

    if m["stage"] == "result" and m["banner"]:
        b = m["banner"]
        draw_text(screen, big, b["text"], b["color"], (CX, 255), center=True)
        draw_text(screen, font, b["sub"], WHITE, (CX, 305), center=True)

    if m["paused"] or m["stage"] == "over":
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 170))
        screen.blit(dim, (0, 0))
        if m["paused"]:
            draw_text(screen, big, "PAUSED", WHITE, (CX, 320), center=True)
        else:
            title, col, sub = final_text(m)
            draw_text(screen, big, title, col, (CX, 240), center=True)
            draw_text(screen, font, sub, WHITE, (CX, 295), center=True)
            draw_text(screen, mid, f"Final score: {m['runs']}/{m['wkts']}  (target {m['target']})", YELLOW, (CX, 350), center=True)
            draw_text(screen, small, "ENTER / R = play again   |   ESC = menu", WHITE, (CX, 410), center=True)


def draw_menu(screen, bg, fonts, sel):
    font, small, big, mid = fonts
    screen.blit(bg, (0, 0))
    dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 150))
    screen.blit(dim, (0, 0))
    draw_text(screen, big, "CRICKET", YELLOW, (CX, 120), center=True)
    draw_text(screen, small, "Chase the target - you have 5 wickets", WHITE, (CX, 170), center=True)
    for i, ov in enumerate(OVERS_OPTIONS):
        label = f"{ov} over{'s' if ov > 1 else ''}  ({ov * 6} balls)"
        color = YELLOW if i == sel else WHITE
        draw_text(screen, mid, ("> " if i == sel else "") + label, color, (CX, 245 + i * 52), center=True)
    lines = [
        "A / D = aim your shot      SPACE = swing the bat (a touch BEFORE the ball reaches the ring)",
        "Hold W while swinging = lofted shot (big hits, but fielders can catch it)",
        "Hold S while swinging = defensive block      Don't let straight balls hit the stumps!",
        "Perfect timing = hard shots. Aim at the gaps between the blue fielders to score 4s.",
    ]
    for i, t in enumerate(lines):
        draw_text(screen, small, t, (215, 215, 215), (CX, 480 + i * 26), center=True)
    draw_text(screen, small, "UP / DOWN = choose    ENTER = start    ESC = quit", WHITE, (CX, 650), center=True)


# ---------- Main ----------
def main():
    pygame.mixer.pre_init(44100, -16, 1, 512)
    pygame.init()
    pygame.display.set_caption("Cricket")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    fonts = (
        pygame.font.SysFont("arial", 22, bold=True),
        pygame.font.SysFont("arial", 16, bold=True),
        pygame.font.SysFont("arial", 64, bold=True),
        pygame.font.SysFont("arial", 32, bold=True),
    )
    bg = make_background()
    snd = Sounds()
    scene = "menu"
    sel = 1
    m = None

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type != pygame.KEYDOWN:
                continue
            k = event.key
            if scene == "menu":
                if k in (pygame.K_UP, pygame.K_w):
                    sel = (sel - 1) % len(OVERS_OPTIONS)
                    snd.play("select")
                elif k in (pygame.K_DOWN, pygame.K_s):
                    sel = (sel + 1) % len(OVERS_OPTIONS)
                    snd.play("select")
                elif k == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    snd.play("select")
                    m = new_match(OVERS_OPTIONS[sel])
                    scene = "game"
            else:
                if k == pygame.K_ESCAPE:
                    scene = "menu"
                elif m["stage"] == "over" and k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_r):
                    m = new_match(m["overs"])
                elif k == pygame.K_p and m["stage"] != "over":
                    m["paused"] = not m["paused"]
                elif k == pygame.K_SPACE:
                    try_swing(m, pygame.key.get_pressed())

        if scene == "menu":
            draw_menu(screen, bg, fonts, sel)
        else:
            update(m, pygame.key.get_pressed(), snd)
            draw_match(screen, bg, m, fonts)

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()