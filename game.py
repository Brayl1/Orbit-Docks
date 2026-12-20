import math
import random
import tkinter as tk
from pathlib import Path

import pixelfont
import sound
from bst import BST, avl_repair, balance, find_imbalance, height
from orbit_logic import (BAYS, DOCK, DOCK_POINTS, MAX_BURNS, NEW_THRUSTER,
                         START_THRUSTERS, STABILIZER_POINTS, OrbitGame,
                         parse_id)

W, H = 1200, 630            # window size, fits a 1366 x 768 laptop
ZOOM = 3                    # sprites are stored small and drawn 3x
TICK_MS = 40                # one frame every 40 ms
ASSETS = Path(__file__).resolve().parent / "assets"

# Colors
WHITE, DIM, INK = "#f6f8ff", "#8f9ccc", "#090c20"
GOLD, GREEN, RED = "#ffd166", "#5ee08a", "#ff5c6c"
BLUE, PURPLE, LINE = "#7fb2ff", "#c39bff", "#3a4a8a"

# Pod frames in pods.png
NORMAL, PATH, FOUND, REVERSED, NEW = range(5)

# The cast (original characters): KAI the chibi hero, KIBI the spirit fox
HERO, MASCOT = "KAI", "KIBI"
MOODS = ("calm", "focus", "shock", "cheer")

# Orbit ring (left side of the game screen)
RING_X, RING_Y, RING_R = 270, 355, 175

# Boxes for the tree drawings: (left, first level y, right, lowest level y)
GAME_TREE_BOX = (560, 92, 1176, 266)
LAB_TREE_BOX = (572, 104, 1176, 560)
LAB_MAX_NODES = 15
CUTIN_FRAMES = 34               # how long an anime cut-in stays (frames)

# The six page 4 steps for the Tree Lab: (button text, action, key)
PAGE4_STEPS = [("INSERT 47", "insert", 47), ("INSERT 47 AGAIN", "insert", 47),
               ("DELETE 25", "delete", 25), ("DELETE 30", "delete", 30),
               ("DELETE 40", "delete", 40), ("RUN INORDER", "inorder", None)]


# ------------------------------------------------------------ helpers
def signed(n):
    return f"{n:+d}"


def ids(keys):
    return " ".join(str(k) for k in keys) or "(EMPTY)"


def wrap(text, width):
    """Split text into lines of at most width characters."""
    lines, line = [], ""
    for word in str(text).split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}" if line else word
    return lines + [line] if line else lines


def wait(frames):
    """Use inside an animation: yield from wait(10) pauses 10 frames."""
    for _ in range(frames):
        yield


def smooth(t):
    """Ease in and out, so moves start and stop gently."""
    return t * t * (3 - 2 * t)


def bay_angle(bay):
    """Bay 0 is at the top. Bays go clockwise, 45 degrees apart."""
    return -90 + 45 * bay


def ring_point(angle, radius=RING_R):
    a = math.radians(angle)
    return RING_X + radius * math.cos(a), RING_Y + radius * math.sin(a)


def layout(tree, box):
    """Screen spot for every node: x from its inorder rank, y from depth.

    This dictionary only holds screen coordinates for drawing. The game
    never uses it to find a thruster; that always goes through tree.search.
    """
    x0, y0, x1, y1 = box
    count = len(tree.inorder())
    gap = min(72, (y1 - y0) / max(tree.height(), 1))
    spots, rank = {}, [0]

    def place(node, depth):            # inorder walk with the child links
        if node is None:
            return
        place(node.left, depth + 1)
        x = x0 + (rank[0] + 0.5) * (x1 - x0) / count
        spots[node.key] = (x, y0 + depth * gap)
        rank[0] += 1
        place(node.right, depth + 1)

    place(tree.root, 0)
    return spots


# ------------------------------------------------------------ sprites
def cut(sheet, col, row, size, zoom=ZOOM):
    """Copy one cell of a sprite sheet and enlarge it."""
    w, h = size
    img = tk.PhotoImage(width=w * zoom, height=h * zoom)
    x, y = col * w, row * h
    img.tk.call(img, "copy", sheet, "-from", x, y, x + w, y + h,
                "-zoom", zoom)
    return img


class Sprites:
    """Loads every PNG in assets/ and cuts the sheets into frames."""

    def __init__(self):
        def sheet(name):
            return tk.PhotoImage(file=str(ASSETS / name))

        self.background = cut(sheet("background.png"), 0, 0, (400, 210))
        self.planet = cut(sheet("planet.png"), 0, 0, (36, 36), 4)
        ship = sheet("ship.png")    # 16 headings x (no flame, flame A, B)
        self.ship = [[cut(ship, h, r, (22, 22)) for h in range(16)]
                     for r in range(3)]
        bays = sheet("bays.png")    # plain bay, dock blink A, dock blink B
        self.bay = [cut(bays, i, 0, (16, 16)) for i in range(3)]
        pods = sheet("pods.png")    # normal, path, found, reversed, new
        self.pod = [cut(pods, i, 0, (18, 18)) for i in range(5)]
        self.small_pod = [cut(pods, i, 0, (18, 18), 2) for i in range(5)]
        boom = sheet("boom.png")
        self.boom = [cut(boom, i, 0, (24, 24)) for i in range(5)]
        # KAI: 4 moods facing left, then facing right; 6 KAIVEN forms down
        hero = sheet("hero.png")
        self.hero_big = [{(m, side): cut(hero, i + 4 * k, f, (48, 48), 4)
                          for i, m in enumerate(MOODS)
                          for k, side in enumerate(("left", "right"))}
                         for f in range(6)]
        rider = sheet("rider.png")  # KAI on the ship: 2 frames right, 2 left
        self.rider = [[cut(rider, i, f, (18, 20)) for i in range(4)]
                      for f in range(6)]
        dragon = sheet("dragon.png")    # 4 wing beats; right, then left
        self.dragon = {z: [[cut(dragon, i, r, (40, 26), z) for i in range(4)]
                           for r in range(2)] for z in (2, 3)}
        fox = sheet("fox.png")      # KIBI: sit, wag, hop; right, left
        self.fox = [[cut(fox, i, r, (20, 18), 2) for i in range(3)]
                    for r in range(2)]


# ================================================================ app
class App:
    def __init__(self, root):
        self.root = root
        root.title("Orbit Dock - CS213 Group 3")
        root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=W, height=H, bg=INK,
                                highlightthickness=0)
        self.canvas.pack()
        self.art = Sprites()
        self.sfx = sound.Player()      # retro sound effects (M mutes)

        self.game = OrbitGame()        # rules and the game's BST
        self.lab_tree = BST(START_THRUSTERS)
        self.screen = "title"          # title, game, end or lab
        self.name = ""                 # pilot name typed on the title
        self.entry = ""                # text in the ID box
        self.notice = ""               # warning on the title screen
        self.log = []                  # message log: (text, color)
        self.help_open = False
        self.anim = None               # running animation (a generator)
        self.frame = 0
        self.mouse = (0, 0)
        self.hits = []                 # clickable rectangles this frame
        self.cursor = ""
        self.lab_step = 0
        self.avl_report = []
        self.tooltip = None            # (x, y, lines) drawn on top
        # dragons crossing the sky: [x, y, speed, size, wing phase]
        self.dragons = [[100, 150, .6, 2, 0], [900, 60, -.9, 2, 2],
                        [500, 250, 1.3, 3, 1]]
        rnd = random.Random(3)         # twinkling stars over the backdrop
        self.stars = [(rnd.randrange(W), rnd.randrange(H), rnd.random() * 6.3,
                       rnd.choice((2, 2, 3))) for _ in range(70)]
        self.clear_view()

        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_motion)
        root.bind("<Key>", self.on_key)
        self.tick()

    def clear_view(self):
        """Reset everything that only exists on screen."""
        self.view_tree = None          # a tree copy shown during animation
        self.spots = {}                # where each pod is drawn right now
        self.spawn = {}                # where a new pod starts its slide
        self.marks = {}                # key -> pod frame (path, found, ...)
        self.booms = []                # explosions: [x, y, age]
        self.ship_angle = bay_angle(0)
        self.ship_dir = 1              # 1 = clockwise, -1 = backward
        self.flame = False
        self.particles = []            # [x, y, vx, vy, age, life, colors]
        self.popups = []               # floating text: [x, y, text, color, age]
        self.shake = 0                 # frames of screen shake left
        self.flash = None              # [color, frames left]
        self.score_shown = 0           # end screen score counts up
        self.hud = None                # (burn, bay) shown during a burn
        self.mood, self.mood_time = "calm", 0   # KAI's face
        self.form = 0                  # KAIVEN form shown (0 = BASE)
        self.cutin = None              # anime cut-in panel, see draw_cutin
        self.fox_xy = None             # where KIBI is drawn
        self.fox_key = None            # the node KIBI hops to
        self.fox_face = 0              # 0 faces right, 1 faces left

    # ------------------------------------------------------ main loop
    def tick(self):
        self.frame += 1
        if self.anim is not None:
            try:
                next(self.anim)
            except StopIteration:
                self.anim = None
        self.draw()
        self.root.after(TICK_MS, self.tick)

    def draw(self):
        self.canvas.delete("all")
        self.hits = []
        self.tooltip = None
        self.canvas.create_image(0, 0, image=self.art.background, anchor="nw")
        self.draw_stars()
        self.draw_dragons()
        getattr(self, "draw_" + self.screen)()
        self.draw_effects()
        self.draw_cutin()
        if self.help_open:
            self.draw_help()
        elif self.tooltip:
            self.draw_tooltip(*self.tooltip)
        if self.shake > 0:                     # jolt everything a little
            self.shake -= 1
            power = min(8, self.shake)
            self.canvas.move("all", random.randint(-power, power),
                             random.randint(-power, power))
        hover = any(self.inside(h, *self.mouse) for h in self.hits)
        if ("hand2" if hover else "") != self.cursor:
            self.cursor = "hand2" if hover else ""
            self.canvas.config(cursor=self.cursor)

    # ------------------------------------------------------ input
    @staticmethod
    def inside(hit, x, y):
        return hit[0] <= x < hit[2] and hit[1] <= y < hit[3]

    def on_motion(self, event):
        self.mouse = (event.x, event.y)

    def on_click(self, event):
        for hit in reversed(self.hits):        # topmost first
            if self.inside(hit, event.x, event.y):
                self.sfx.play("click")
                hit[4]()
                return

    def on_key(self, event):
        if self.help_open:
            if event.keysym in ("Escape", "Return", "F1"):
                self.help_open = False
            return
        if event.keysym == "F2":
            self.toggle_sound()
        elif event.keysym == "F1" and self.screen == "game":
            self.help_open = True
        elif event.keysym == "Escape" and self.screen == "lab":
            self.go_title()
        elif event.keysym == "BackSpace":
            if self.screen == "title":
                self.name = self.name[:-1]
            else:
                self.entry = self.entry[:-1]
        elif event.keysym in ("Return", "KP_Enter"):
            {"title": self.start_game, "game": self.fire,
             "end": self.start_game, "lab": self.lab_search}[self.screen]()
        elif len(event.char) == 1 and event.char.isprintable():
            if self.screen == "title":
                if len(self.name) < 12 and (event.char.isalnum()
                                            or event.char in " -'"):
                    self.name += event.char
                    self.sfx.play("type")
                    self.notice = ""
            elif self.screen in ("game", "lab") and len(self.entry) < 8:
                self.entry += event.char
                self.sfx.play("type")

    def toggle_sound(self):
        muted = self.sfx.toggle()
        self.sfx.play("click")
        self.say("SOUND OFF." if muted else "SOUND ON.", DIM)

    def draw_sound_toggle(self, x, y):
        """Small clickable label: SOUND ON/OFF (F2)."""
        label = f"SOUND {'OFF' if self.sfx.muted else 'ON'} (F2)"
        width = pixelfont.width(label, 2)
        hover = x <= self.mouse[0] < x + width and \
            y - 4 <= self.mouse[1] < y + 18
        self.text(x, y, label, WHITE if hover else DIM)
        self.hits.append((x, y - 4, x + width, y + 18, self.toggle_sound))

    def say(self, text, color=WHITE):
        """Add a message to the log. Screens wrap it to their width."""
        self.log = (self.log + [(text.upper(), color)])[-30:]

    # ------------------------------------------------------ painting
    def text(self, x, y, s, color=WHITE, scale=2, anchor="nw"):
        img = pixelfont.text_image(s, color, scale)
        self.canvas.create_image(round(x), round(y), image=img,
                                 anchor=anchor)
        return pixelfont.width(str(s), scale)

    def texts(self, x, y, parts, scale=2):
        """Draw (text, color) pieces side by side on one line."""
        for s, color in parts:
            x += self.text(x, y, s, color, scale) + 6 * scale

    def panel(self, x0, y0, x1, y1):
        c = self.canvas
        c.create_rectangle(x0, y0, x1, y1, fill="#050817",
                           stipple="gray75", outline="")
        c.create_rectangle(x0, y0, x1, y1, outline=LINE, width=3)

    def button(self, x, y, w, label, action, on=True, color="#2f56b0",
               h=34, tip=None):
        hover = on and x <= self.mouse[0] < x + w and \
            y <= self.mouse[1] < y + h
        face = "#2a3058" if not on else ("#5b84e6" if hover else color)
        c = self.canvas
        c.create_rectangle(x, y + 3, x + w, y + h + 3, fill=INK, outline="")
        c.create_rectangle(x, y, x + w, y + h, fill=face, outline=INK,
                           width=2)
        c.create_line(x + 3, y + 3, x + w - 3, y + 3, fill="#ffffff"
                      if on else "#3a4270", width=2)
        self.text(x + w / 2, y + h / 2 + 1, label, WHITE if on else DIM,
                  2, "center")
        if on:
            self.hits.append((x, y, x + w, y + h, action))
        if hover and tip:
            self.tooltip = (self.mouse[0], self.mouse[1],
                            [(line, WHITE) for line in tip])

    def field(self, x, y, w, value, label=""):
        c = self.canvas
        c.create_rectangle(x, y, x + w, y + 34, fill=INK, outline=GOLD,
                           width=2)
        caret = "_" if self.frame // 8 % 2 else ""
        self.text(x + 10, y + 10, value + caret, WHITE)
        if label:
            self.text(x, y - 20, label, GOLD)

    def brackets(self, x, y, half, color):
        """Four pixel corners around a point, to mark a selection."""
        c, t, n = self.canvas, 4, 12
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = x + sx * half, y + sy * half
                c.create_rectangle(cx, cy, cx - sx * n, cy - sy * t,
                                   fill=color, outline="")
                c.create_rectangle(cx, cy, cx - sx * t, cy - sy * n,
                                   fill=color, outline="")

    # ------------------------------------------------------ orbit ring
    def draw_orbit(self, target=None, route=None, labels=True):
        c = self.canvas
        if self.flame and self.screen == "game":          # anime speed lines
            for _ in range(16):
                a = random.random() * math.tau
                r0 = random.randint(230, 300)
                x0, y0 = ring_point(math.degrees(a), r0)
                x1, y1 = ring_point(math.degrees(a), r0 + random.randint(60, 220))
                c.create_line(x0, y0, x1, y1, width=random.choice((1, 2, 3)),
                              fill=random.choice((WHITE, "#ffd2f0", "#9a6ad0")))
        for i in range(0, 360, 6):                       # dotted ring
            x, y = ring_point(i)
            c.create_rectangle(x - 1, y - 1, x + 2, y + 2, fill="#2c3a78",
                               outline="")
        c.create_image(RING_X, RING_Y, image=self.art.planet)
        for bay in range(BAYS):
            x, y = ring_point(bay_angle(bay))
            frame = 1 + self.frame // 8 % 2 if bay == DOCK else 0
            c.create_image(x, y, image=self.art.bay[frame])
            lx, ly = ring_point(bay_angle(bay), RING_R + 44)
            if labels:
                self.text(lx, ly, bay, GREEN if bay == DOCK else DIM, 3,
                          "center")
            if bay == DOCK and labels:
                self.text(lx, ly + 22, "DOCK", GREEN, 2, "center")
        dx, dy = ring_point(bay_angle(DOCK))            # dock beacon pulse
        r = 26 + self.frame % 30
        c.create_oval(dx - r, dy - r, dx + r, dy + r, outline=GREEN,
                      width=2 if r < 44 else 1, dash=(4, 4))
        if route:
            self.draw_route(route)
        if target is not None and self.frame // 6 % 2:
            x, y = ring_point(bay_angle(target))
            self.brackets(x, y, 34, GOLD)
        # The ship sits on the ring and faces along its direction of travel.
        bob = 0 if self.flame else 3 * math.sin(self.frame * .12)
        x, y = ring_point(self.ship_angle, RING_R + bob)
        heading = round((self.ship_angle + 90 * self.ship_dir) / 22.5) % 16
        row = 1 + self.frame // 3 % 2 if self.flame else 0
        if self.flame:                                   # exhaust trail
            a = math.radians(heading * 22.5)
            for _ in range(2):
                self.particles.append([
                    x - 26 * math.cos(a), y - 26 * math.sin(a),
                    -2.5 * math.cos(a) + random.uniform(-.8, .8),
                    -2.5 * math.sin(a) + random.uniform(-.8, .8),
                    0, random.randint(10, 18),
                    ("#ffffff", "#ffe28a", "#ff8a3d", "#e5484d", "#5b2350")])
        c.create_image(x, y, image=self.art.ship[row][heading])
        facing = 0 if math.cos(math.radians(heading * 22.5)) >= 0 else 2
        flutter = self.frame // 4 % 2 if self.flame else self.frame // 12 % 2
        c.create_image(x, y - 34, image=self.art.rider[self.form]
                       [facing + flutter])              # KAI rides on top

    # ------------------------------------------------------ tree drawing
    def draw_tree(self, tree, box, reversed_key=None, selected=None,
                  game_screen=False):
        """Draw edges, pods and explosions. Pods glide to new places."""
        targets = layout(tree, box)
        for key in list(self.spots):
            if key not in targets:
                del self.spots[key]
        for key, (tx, ty) in targets.items():
            if key not in self.spots:            # new pod: start somewhere
                self.spots[key] = self.spawn.pop(key, None) or (tx, ty)
            x, y = self.spots[key]               # slide 25% of the way
            self.spots[key] = (x + (tx - x) * .25, y + (ty - y) * .25)

        small = len(targets) > 9
        c = self.canvas

        def edges(node):
            for child in (node.left, node.right) if node else ():
                if child is not None:
                    (x0, y0), (x1, y1) = self.spots[node.key], \
                        self.spots[child.key]
                    hot = node.key in self.marks and child.key in self.marks
                    c.create_line(x0, y0, x1, y1, width=6 if hot else 4,
                                  fill=GOLD if hot else LINE)
                    edges(child)

        def pods(node):
            if node is None:
                return
            x, y = self.spots[node.key]
            frame = self.marks.get(node.key,
                                   REVERSED if node.key == reversed_key
                                   else NORMAL)
            sheet = self.art.small_pod if small else self.art.pod
            c.create_image(round(x), round(y), image=sheet[frame])
            if small:
                self.text(x, y, node.key, WHITE, 2 if node.key < 100 else 1,
                          "center")
            else:
                self.text(x, y - 8, node.key, WHITE, 2, "center")
                self.text(x, y + 9, signed(node.data),
                          GREEN if node.data > 0 else RED, 2, "center")
            if node.key == reversed_key:
                self.text(x, y + 36, "REV", RED, 2, "center")
            if node.key == selected and self.frame // 6 % 2:
                self.brackets(x, y, 32, GOLD)
            half = 20 if small else 28
            mx, my = self.mouse
            if abs(mx - x) < half and abs(my - y) < half:
                self.tooltip = (mx, my, self.node_tip(tree, node.key,
                                                      game_screen))
            self.hits.append((x - half, y - half, x + half, y + half,
                              lambda k=node.key: self.pick(k)))
            pods(node.left)
            pods(node.right)

        edges(tree.root)
        pods(tree.root)
        self.draw_fox(tree, small)
        for boom in self.booms:
            c.create_image(boom[0], boom[1], image=self.art.boom[boom[2] // 4])
            boom[2] += 1
        self.booms = [b for b in self.booms if b[2] < 20]
        if tree.root is None:
            self.text((box[0] + box[2]) / 2, box[1], "THE TREE IS EMPTY",
                      DIM, 2, "center")

    def pick(self, key):
        """Clicking a pod puts its ID in the box."""
        if not self.help_open:
            self.entry = str(key)

    def draw_orders(self, tree, x, y, width, first_red=False):
        """The four traversals and the tree report. Returns the next y."""
        rows = [("PREORDER", tree.preorder()), ("INORDER", tree.inorder()),
                ("POSTORDER", tree.postorder()),
                ("LEVEL ORDER", tree.level_order())]
        for label, keys in rows:
            lines = wrap(ids(keys), width - 13)
            for i, line in enumerate(lines):
                parts = [((label + ":").ljust(13) if i == 0 else " " * 13,
                          GOLD)]
                if first_red and label == "POSTORDER" and i == 0 and keys:
                    head, _, rest = line.partition(" ")
                    parts += [(head, RED), (rest, WHITE)]
                else:
                    parts.append((line, WHITE))
                self.texts(x, y, parts)
                y += 20
        self.texts(x, y, [
            ("MIN", GOLD), (str(tree.minimum()), WHITE),
            ("MAX", GOLD), (str(tree.maximum()), WHITE),
            ("HEIGHT", GOLD), (str(tree.height()), WHITE),
            ("ROOT BF", GOLD), (str(tree.root_balance()), WHITE)])
        return y + 24

    def draw_log(self, x, y, count, width=50):
        lines = [(part, color) for s, color in self.log
                 for part in wrap(s, width)]
        for i, (s, color) in enumerate(lines[-count:] if count > 0 else []):
            self.text(x, y + i * 20, s, color)

    # ====================================================== effects
    # Pure decoration: none of this touches the tree or the rules.
    def draw_dragons(self):
        """Dragons glide across the sky, beating their wings."""
        for dragon in self.dragons:
            dragon[0] += dragon[2]
            if dragon[0] > W + 80:
                dragon[0] = -80
            elif dragon[0] < -80:
                dragon[0] = W + 80
            flap = (self.frame // 5 + dragon[4]) % 4
            row = 0 if dragon[2] > 0 else 1
            y = dragon[1] + 10 * math.sin(self.frame * .03 + dragon[4])
            self.canvas.create_image(round(dragon[0]), round(y),
                                     image=self.art.dragon[dragon[3]][row][flap])

    def draw_stars(self):
        """Small stars that twinkle and drift slowly to the left."""
        for x, y, phase, size in self.stars:
            glow = math.sin(self.frame * .08 + phase)
            if glow > .2:
                sx = (x - self.frame * .15 * size) % W
                color = "#ffffff" if glow > .8 else "#9fb0ff"
                self.canvas.create_rectangle(sx, y, sx + size, y + size,
                                             fill=color, outline="")

    def burst(self, x, y, colors, count=24, speed=4.0, life=26):
        """Throw pixel particles out from a point."""
        for _ in range(count):
            a = random.random() * math.tau
            v = speed * (.3 + random.random())
            self.particles.append([x, y, v * math.cos(a), v * math.sin(a),
                                   0, life + random.randint(-6, 6), colors])

    def popup(self, x, y, text, color):
        """Text that floats up and fades, like damage numbers."""
        self.popups.append([x, y, text, color, 0])

    def draw_effects(self):
        c = self.canvas
        alive = []
        for p in self.particles:
            p[0] += p[2]
            p[1] += p[3]
            drag = p[7] if len(p) > 7 else .93   # confetti keeps falling
            p[2] *= drag
            p[3] *= drag
            p[4] += 1
            if p[4] < p[5]:
                colors = p[6]
                color = colors[min(len(colors) - 1,
                                   p[4] * len(colors) // p[5])]
                size = 5 if p[4] < p[5] * .5 else 3
                c.create_rectangle(p[0], p[1], p[0] + size, p[1] + size,
                                   fill=color, outline="")
                alive.append(p)
        self.particles = alive
        for pop in self.popups:
            pop[4] += 1
            if pop[4] < 40 or pop[4] // 3 % 2:     # blink before vanishing
                self.text(pop[0], pop[1] - pop[4] * 1.2, pop[2], pop[3], 3,
                          "center")
        self.popups = [p for p in self.popups if p[4] < 55]
        if self.flash:
            c.create_rectangle(0, 0, W, H, fill=self.flash[0],
                               stipple="gray25" if self.flash[1] > 3
                               else "gray12", outline="")
            self.flash[1] -= 1
            if self.flash[1] <= 0:
                self.flash = None

    def draw_tooltip(self, x, y, lines):
        width = max(pixelfont.width(s, 2) for s, _ in lines) + 20
        height = len(lines) * 20 + 14
        x = min(x + 18, W - width - 6)
        y = min(y + 18, H - height - 6)
        c = self.canvas
        c.create_rectangle(x + 4, y + 4, x + width + 4, y + height + 4,
                           fill="#000000", outline="")
        c.create_rectangle(x, y, x + width, y + height, fill=INK,
                           outline=GOLD, width=2)
        for i, (s, color) in enumerate(lines):
            self.text(x + 10, y + 9 + i * 20, s, color)

    def node_tip(self, tree, key, game_screen):
        """Explain one node: record, parent, children, role and height."""
        node, path = tree.search(key)
        if node is None:
            return None
        kids = [k.key for k in (node.left, node.right) if k is not None]
        role = ("ROOT" if len(path) == 1 else
                "LEAF" if not kids else "INTERNAL NODE")
        lines = [(f"THRUSTER {key}", GOLD),
                 (f"KEY {key}  DATA {signed(node.data)} STEPS", WHITE),
                 (role, BLUE),
                 (f"PARENT {path[-2]}" if len(path) > 1 else "NO PARENT",
                  WHITE),
                 ("LEFT " + (str(node.left.key) if node.left else "NONE") +
                  "  RIGHT " + (str(node.right.key) if node.right else "NONE"),
                  WHITE),
                 (f"DEPTH {len(path) - 1}  SUBTREE HEIGHT {height(node)}",
                  DIM)]
        g = self.game
        if game_screen and self.view_tree is None and not g.finished():
            steps = g.actual_steps(key)
            lines.append((f"FIRE NOW: {signed(steps)} > BAY {g.predict(key)}",
                          RED if steps != node.data else GREEN))
        return lines

    def draw_route(self, steps):
        """Marching dots along the ring from the ship to the target bay."""
        start = bay_angle(self.game.bay)
        total = 45 * steps
        n = max(2, abs(steps) * 6)
        for i in range(1, n + 1):
            if (i + self.frame // 2) % 3 == 0:
                continue
            x, y = ring_point(start + total * i / n)
            self.canvas.create_rectangle(x - 3, y - 3, x + 3, y + 3,
                                         fill=GOLD, outline=INK)

    # ====================================================== the cast
    def feel(self, mood, frames=30):
        """Show a face on KAI for a while (calm, focus, shock, cheer)."""
        self.mood, self.mood_time = mood, frames

    def face(self):
        if self.mood_time > 0:
            return self.mood
        return "focus" if self.flame else "calm"

    def draw_fox(self, tree, small):
        """KIBI stands on the root and hops along every search path."""
        if tree.root is None:
            self.fox_xy = None
            return
        key = self.fox_key if self.marks and self.fox_key in self.spots \
            else tree.root.key
        tx, ty = self.spots[key]
        ty -= 32 if small else 42
        if self.fox_xy is None:
            self.fox_xy = (tx, ty)
        x, y = self.fox_xy
        dist = math.hypot(tx - x, ty - y)
        if dist > 2:
            self.fox_face = 0 if tx >= x else 1
            x, y = x + (tx - x) * .3, y + (ty - y) * .3
        self.fox_xy = (x, y)
        hop = min(14, dist * .4)                 # jump arc while moving
        frame = 2 if dist > 2 else (1 if self.frame % 60 < 8 else 0)
        self.canvas.create_image(round(x), round(y - hop),
                                 image=self.art.fox[self.fox_face][frame])

    def shout(self, text, color, mood, sub=""):
        """Start an anime cut-in: a slanted panel with KAI and a shout."""
        self.cutin = [text, color, mood, sub, 0]
        self.feel(mood, 60)

    def draw_cutin(self):
        if self.cutin is None:
            return
        text, color, mood, sub, age = self.cutin
        self.cutin[4] += 1
        if age >= CUTIN_FRAMES:
            self.cutin = None
            return
        if age < 6:                                 # slide in from right
            off = W * (1 - smooth(age / 6))
        elif age > CUTIN_FRAMES - 6:                # slide out to the left
            off = -W * smooth((age - CUTIN_FRAMES + 6) / 6)
        else:
            off = 0
        c = self.canvas
        top, bottom, skew = 205, 425, 50
        c.create_polygon(off - 60, top + skew, off + W + 60, top,
                         off + W + 60, bottom - skew, off - 60, bottom,
                         fill=INK, outline="")
        for _ in range(22):                         # flickering speed lines
            y = random.randint(top + 20, bottom - 20)
            x = off + random.randint(-50, W)
            c.create_line(x, y, x + random.randint(80, 420), y,
                          fill=random.choice((color, "#2a1d5a", "#3a2a70")),
                          width=random.choice((1, 2, 3)))
        c.create_line(off - 60, top + skew, off + W + 60, top, fill=color,
                      width=8)
        c.create_line(off - 60, bottom, off + W + 60, bottom - skew,
                      fill=color, width=8)
        c.create_image(off + 150, 315, image=self.art.hero_big[self.form][mood, "right"])
        shake = random.randint(-2, 2) if age < 16 else 0
        self.text(off + 290 + shake, 262, text, "#000000", 9, "nw")
        self.text(off + 284 + shake, 256, text, color, 9, "nw")
        if sub:
            self.text(off + 290, 340, sub, WHITE, 3, "nw")
        self.text(off + 290, 378, f"- {HERO}", DIM, 2, "nw")

    # ================================================== title screen
    def draw_title(self):
        self.ship_angle = self.frame * 2.0      # the ship circles for show
        self.ship_dir, self.flame = 1, True
        self.draw_orbit(labels=False)
        fx = 60 + 6 * math.sin(self.frame * .05)            # KIBI waits
        hop = abs(math.sin(self.frame * .15)) * 8 if self.frame % 120 < 25 \
            else 0
        self.canvas.create_image(fx, 574 - hop,
                                 image=self.art.fox[1][2 if hop else 0])
        self.text(84, 600, MASCOT, GOLD, 2)
        title = "ORBIT DOCK"                   # each letter bobs on a wave
        x = W / 2 - pixelfont.width(title, 7) / 2
        for i, ch in enumerate(title):
            y = 10 + 5 * math.sin(self.frame * .1 - i * .6)
            self.text(x + 4, y + 4, ch, "#5b2350", 7)       # drop shadow
            self.text(x, y, ch, GOLD, 7)
            x += 42
        self.text(W / 2 + 4, 80, "CS213 GROUP 3 - A BINARY SEARCH TREE GAME",
                  BLUE, 2, "center")
        self.panel(590, 100, 1180, 610)
        x, y = 610, 112
        self.text(x, y, "GOAL", GOLD, 3)
        y += 6
        for line in ("START AT BAY 0 OF A RING OF 8 BAYS.",
                     "DOCK AT BAY 6 AFTER EXACTLY 4 BURNS.",
                     "EACH BURN FIRES ONE THRUSTER FROM THE TREE",
                     "AND DELETES IT. + MOVES CLOCKWISE.",
                     "POSTORDER RUNS BEFORE EVERY BURN: ITS FIRST",
                     "THRUSTER IS REVERSED FOR THAT BURN ONLY.",
                     "AFTER BURN 1, THRUSTER 47 (+2) JOINS."):
            y += 22
            self.text(x, y, line)
        y += 34
        self.text(x, y, "CONTROLS", GOLD, 3)
        y += 6
        for line in ("TYPE OR CLICK A THRUSTER ID, THEN FIRE/ENTER.",
                     "SCAN: TRACE A SEARCH. IT COSTS NOTHING.",
                     "STABILIZER: CANCEL ONE REVERSAL, ONCE.",
                     "UNUSED STABILIZER AT DOCKING: +50 POINTS.",
                     "HELP OR F1: THE RULES. F2: SOUND ON/OFF."):
            y += 22
            self.text(x, y, line)
        self.field(x, 498, 300, self.name, "PILOT NAME")
        if self.notice:
            self.text(x, 540, self.notice, RED)
        if not self.notice and self.name.strip() and self.frame // 10 % 2:
            self.text(x + 320, 508, "PRESS ENTER", GREEN)
        self.button(x, 562, 170, "START", self.start_game, color="#2f8a52")
        self.button(x + 190, 562, 200, "TREE LAB", self.open_lab)
        self.draw_sound_toggle(24, 96)

    def go_title(self):
        if self.anim is None:
            self.screen, self.entry, self.help_open = "title", "", False
            self.clear_view()

    def start_game(self):
        """Start (or replay): rebuild the starting tree, reset progress."""
        if self.anim is not None:
            return
        if not self.name.strip():
            self.notice = "ENTER A PILOT NAME FIRST."
            self.sfx.play("error")
            return
        self.game.reset()
        self.clear_view()
        self.screen, self.entry, self.log = "game", "", []
        self.sfx.play("start")
        self.shout("LET'S GO!", GOLD, "cheer", "DOCK AT BAY 6 IN 4 BURNS")
        self.say(f"WELCOME, PILOT {self.name.strip()}. DOCK AT BAY 6.", GOLD)
        self.say_reversed()

    # =================================================== game screen
    def draw_game(self):
        g = self.game
        tree = self.view_tree or g.tree
        key, _ = parse_id(self.entry)
        node = g.tree.search(key)[0] if key is not None else None
        busy = self.anim is not None

        # Left: status and the orbit ring
        x = 20
        self.texts(x, 14, [("PILOT", GOLD), (self.name.strip(), WHITE)])
        burn, bay = self.hud or (min(g.burn, MAX_BURNS), g.bay)
        self.texts(x, 36, [("BURN", GOLD), (f"{burn} OF {MAX_BURNS}", WHITE),
                           ("BAY", GOLD), (str(bay), WHITE),
                           ("DOCK", GOLD), (str(DOCK), GREEN)])
        stab = ("ACTIVE" if g.stabilized else
                "READY" if g.stabilizer_ready else "USED")
        self.texts(x, 58, [("STABILIZER", GOLD),
                           (stab, GREEN if stab != "USED" else DIM)])
        bonus = STABILIZER_POINTS if g.stabilizer_ready else 0
        self.texts(x, 80, [("SCORE IF YOU DOCK", GOLD),
                           (str(DOCK_POINTS + bonus), WHITE)])
        self.draw_sound_toggle(x, 102)
        need = (DOCK - bay) % BAYS
        if need:
            self.text(x, 604, f"DOCK IS {need} BAY{'S' * (need > 1)} "
                      f"CLOCKWISE ({need - BAYS} BACKWARD)", DIM)
        else:
            self.text(x, 604, "YOU ARE AT THE DOCK BAY", GREEN)
        target = g.predict(key) if node is not None and not busy else None
        route = g.actual_steps(key) if target is not None else None
        self.draw_orbit(target, route)

        # Right: the live tree
        self.panel(540, 8, 1190, 620)
        self.text(556, 18, "THRUSTER TREE (BST)", GOLD, 2)
        self.text(1176, 18, "CLICK A POD TO SELECT", DIM, 2, "ne")
        rev = None if busy else g.reversed_id()
        self.draw_tree(tree, GAME_TREE_BOX, rev, node and key, True)

        # Reversed flag and preview of the selected thruster
        y = 314
        if busy:
            self.text(556, y, "BURN IN PROGRESS...", GOLD)
        elif g.stabilized:
            self.text(556, y, "STABILIZER ON: NOTHING IS REVERSED NOW",
                      GREEN)
        elif rev is not None:
            data = g.tree.search(rev)[0].data
            self.texts(556, y, [("REVERSED:", RED), (str(rev), WHITE),
                                (f"{signed(data)} > {signed(-data)}", RED),
                                ("(FIRST IN POSTORDER)", DIM)])
        if busy:
            pass
        elif node is not None:
            steps = g.actual_steps(key)
            parts = [("SELECTED", GOLD), (str(key), WHITE)]
            if steps != node.data:
                parts.append((f"{signed(node.data)} REVERSED", RED))
            parts += [(f"{signed(steps)} > BAY {g.predict(key)}", WHITE)]
            if g.predict(key) == DOCK and g.burn == MAX_BURNS:
                parts.append(("DOCK!", GREEN))
            self.texts(556, y + 22, parts)
        elif key is not None:
            self.text(556, y + 22, f"ID {key} IS NOT IN THE TREE", DIM)
        else:
            self.text(556, y + 22, "TYPE OR CLICK A THRUSTER ID", DIM)

        # Controls
        y = 362
        self.field(556, y, 104, self.entry)
        on = not busy
        self.button(672, y, 96, "FIRE", self.fire, on, "#b0402f",
                    tip=["SEARCH, BURN, THEN DELETE", "THE THRUSTER. ENTER KEY."])
        self.button(778, y, 96, "SCAN", self.scan, on,
                    tip=["TRACE THE SEARCH PATH.", "FREE: NO BURN USED."])
        self.button(884, y, 172, "STABILIZER", self.stabilize,
                    on and g.stabilizer_ready, "#2f8a52",
                    tip=["ONCE PER GAME: NO REVERSAL", "THIS BURN. COSTS THE",
                         "+50 BONUS."])
        self.button(1066, y, 110, "HELP", self.open_help, on,
                    tip=["THE RULES. F1 ALSO WORKS."])

        # Traversals, tree report and messages
        y = self.draw_orders(tree, 556, 412, 52, first_red=not busy
                             and rev is not None)
        self.canvas.create_line(548, y, 1182, y, fill=LINE, width=2)
        self.draw_log(556, y + 8, (612 - y) // 20)

    def say_reversed(self):
        g = self.game
        rev = g.reversed_id()
        if rev is not None:
            data = g.tree.search(rev)[0].data
            self.say(f"BURN {g.burn}: POSTORDER STARTS WITH {rev}, SO {rev} "
                     f"IS REVERSED ({signed(data)} > {signed(-data)}).", RED)

    def fire(self):
        if self.anim is not None or self.game.finished():
            return
        key, error = parse_id(self.entry)
        if error:                                   # free: nothing changes
            self.say(error + " No burn used.", RED)
            self.sfx.play("error")
            self.feel("shock", 20)
            return
        if self.game.tree.search(key)[0] is None:
            self.anim = self.missing_script(key)
        else:
            self.entry = ""
            self.anim = self.burn_script(key)

    def scan(self):
        """Trace a search without firing. Always free."""
        if self.anim is not None:
            return
        key, error = parse_id(self.entry)
        if error:
            self.say(error, RED)
            self.sfx.play("error")
        elif self.game.tree.search(key)[0] is None:
            self.anim = self.missing_script(key)
        else:
            self.anim = self.scan_script(key)

    def stabilize(self):
        if self.anim is None and self.game.use_stabilizer():
            x, y = ring_point(self.ship_angle)
            self.burst(x, y, (WHITE, GREEN, "#2f8a52"), 30, 5)
            self.flash = [GREEN, 6]
            self.popup(x, y - 40, "SHIELD UP", GREEN)
            self.feel("cheer", 40)
            self.sfx.play("shield")
            self.say("STABILIZER ON: NO THRUSTER IS REVERSED THIS BURN. "
                     "THE +50 BONUS IS GONE.", GREEN)

    def open_help(self):
        self.help_open = True

    # ---- animations for the game (generators, one yield = one frame)
    def show_path(self, path):
        for key in path:
            self.marks[key] = PATH
            self.fox_key = key
            self.sfx.play("step")
            yield from wait(6)

    def scan_script(self, key):
        g = self.game
        path = g.tree.search(key)[1]
        yield from self.show_path(path)
        self.marks[key] = FOUND
        self.sfx.play("found")
        self.say(f"SCAN {key}: {' > '.join(map(str, path))}. FOUND: "
                 f"{signed(g.actual_steps(key))} > BAY {g.predict(key)}.",
                 BLUE)
        yield from wait(25)
        self.marks.clear()

    def missing_script(self, key):
        path = self.game.tree.search(key)[1]
        yield from self.show_path(path)
        used = any(h["key"] == key for h in self.game.history)
        why = "IT WAS USED AND DELETED" if used else "IT IS NOT IN THE TREE"
        if path:
            x, y = self.spots.get(path[-1], (0, 0))
            self.popup(x, y - 30, "MISS", RED)
        self.shake = 4
        self.feel("shock", 30)
        self.sfx.play("miss")
        self.say(f"SEARCH {key}: {' > '.join(map(str, path))} > EMPTY LINK. "
                 f"{why}. NO BURN USED.", RED)
        yield from wait(20)
        self.marks.clear()

    def burn_script(self, key):
        g = self.game
        self.view_tree = g.tree.copy()       # show the tree before the burn
        r = g.fire(key)                      # the rules run all at once
        self.hud = (r["burn"], r["from"])
        self.say(f"BURN {r['burn']}: SEARCH {key}: "
                 f"{' > '.join(map(str, r['path']))}. FOUND.", GOLD)

        # 1. Search path, node by node
        yield from self.show_path(r["path"])
        self.marks[key] = FOUND
        x, y = self.spots.get(key, (0, 0))
        self.burst(x, y, (WHITE, GREEN, "#1f7a4a"), 14, 3, 16)
        self.sfx.play("found")
        yield from wait(8)

        # 2. Ship flies bay by bay
        sx, sy = ring_point(self.ship_angle)
        if r["reversed"]:
            self.say(f"{key} STORES {signed(r['stored'])} BUT IS REVERSED: "
                     f"{signed(r['steps'])}.", RED)
            self.flash = [RED, 6]
            self.shake = 6
            self.shout("REVERSED!", RED, "shock",
                       f"{key}: {signed(r['stored'])} BECOMES "
                       f"{signed(r['steps'])}")
            self.sfx.play("reverse")
            yield from wait(CUTIN_FRAMES)
        self.popup(sx, sy - 40, signed(r["steps"]), GOLD)
        self.ship_dir = 1 if r["steps"] > 0 else -1
        self.flame = True
        start, frames = self.ship_angle, 14 * abs(r["steps"])
        self.sfx.play(f"thrust{abs(r['steps'])}")
        for i in range(1, frames + 1):
            self.ship_angle = start + 45 * r["steps"] * smooth(i / frames)
            yield
        self.flame = False
        self.hud = (r["burn"], r["to"])
        sx, sy = ring_point(self.ship_angle)
        self.burst(sx, sy, (WHITE, BLUE, "#2b4a94"), 16, 3, 18)
        self.sfx.play("arrive")
        self.say(f"BAY {r['from']} > BAY {r['to']}.", WHITE)

        # 3. The used thruster explodes and the tree is repaired
        x, y = self.spots.pop(key, (0, 0))
        self.booms.append([x, y, 0])
        self.burst(x, y, ("#ffffff", "#ffe28a", "#ff8a3d", "#e5484d"), 36, 6)
        self.popup(x, y - 34, r["case"].upper(), BLUE)
        self.shake = 10
        self.sfx.play("boom")
        self.view_tree = r["tree_after_delete"]
        self.marks.clear()
        note = ""
        if r["case"] == "two children":
            note = f" ITS SUCCESSOR {r['tree_after_delete'].root.key} " \
                if r["path"] == [key] else " ITS INORDER SUCCESSOR "
            note += "MOVES INTO ITS PLACE."
        self.say(f"DELETED {key} ({r['case'].upper()}).{note}", BLUE)
        yield from wait(28)

        # 4. Thruster 47 arrives after the first burn
        if r["inserted"] is not None:
            new, data = NEW_THRUSTER
            path = r["tree_after_delete"].search(new)[1]
            yield from self.show_path(path)
            parent = path[-1]
            side = "LEFT" if new < parent else "RIGHT"
            self.spawn[new] = self.spots.get(parent)
            self.view_tree = None
            self.marks = {new: NEW}
            px, py = self.spots.get(parent, (0, 0))
            self.burst(px, py, (WHITE, PURPLE, "#5a2a9c"), 24, 4)
            self.popup(px, py + 60, "NEW 47", PURPLE)
            self.feel("cheer", 35)
            self.sfx.play("insert")
            self.say(f"NEW THRUSTER {new} ({signed(data)}) INSERTED AS THE "
                     f"{side} CHILD OF {parent}.", PURPLE)
            yield from wait(30)
            self.marks.clear()
        self.view_tree = None
        self.hud = None

        if g.finished():
            sx, sy = ring_point(self.ship_angle)
            if g.won():                       # docking celebration
                self.flash = [GREEN, 8]
                self.sfx.play("win")
                for i in range(4):
                    self.burst(sx, sy, (WHITE, GOLD, GREEN, BLUE), 30, 6, 34)
                    yield from wait(6)
                self.shout("DOCKED!", GREEN, "cheer",
                           f"BAY {DOCK} REACHED. SCORE {g.score()}")
            else:
                self.flash = [RED, 8]
                self.shake = 16
                self.sfx.play("lose")
                self.shout("NO DOCK...", RED, "shock",
                           f"THE 4TH BURN ENDED AT BAY {g.bay}")
            yield from wait(CUTIN_FRAMES + 4)
            self.score_shown = 0
            self.screen = "end"
            self.clear_view()
            self.ship_angle = bay_angle(g.bay)
        else:
            self.say_reversed()

    # ===================================================== end screen
    def draw_end(self):
        g = self.game
        self.draw_orbit()
        if g.won() and self.frame % 3 == 0:            # confetti rain
            self.particles.append([random.randrange(W), -6,
                                   random.uniform(-1, 1), 3, 0, 220,
                                   (random.choice((GOLD, GREEN, BLUE, PURPLE,
                                                   RED)),), 1.0])
        if self.score_shown < g.score():
            self.score_shown += 3
        self.panel(540, 8, 1190, 620)
        x = 560
        if g.won():
            wobble = 3 * math.sin(self.frame * .15)
            self.text(869, 28 + wobble, "DOCKED!", "#1f7a4a", 6, "n")
            self.text(865, 24 + wobble, "DOCKED!", GREEN, 6, "n")
        else:
            self.text(865, 24, "MISSED THE DOCK", RED, 5, "n")
        self.texts(x, 86, [("PILOT", GOLD), (self.name.strip(), WHITE),
                           ("FINAL BAY", GOLD), (str(g.bay), WHITE),
                           ("DOCK", GOLD), (str(DOCK), GREEN)])
        y = 124
        for col, head in ((0, "BURN"), (70, "ID"), (130, "STEPS"),
                          (290, "BAYS"), (400, "DELETE CASE")):
            self.text(x + col, y, head, GOLD)
        for r in g.history:
            y += 24
            steps = signed(r["steps"])
            if r["reversed"]:
                steps = f"{signed(r['stored'])}>{steps} REV"
            self.text(x, y, r["burn"])
            self.text(x + 70, y, r["key"])
            self.text(x + 130, y, steps, RED if r["reversed"] else WHITE)
            self.text(x + 290, y, f"{r['from']} > {r['to']}")
            self.text(x + 400, y, r["case"].upper(), BLUE)
        y += 34
        self.text(x, y, f"THRUSTER {NEW_THRUSTER[0]} "
                  f"({signed(NEW_THRUSTER[1])}) JOINED AFTER BURN 1.", PURPLE)
        y += 40
        if g.won():
            bonus = STABILIZER_POINTS if g.stabilizer_ready else 0
            self.texts(x, y, [("DOCKING", GOLD), (str(DOCK_POINTS), WHITE)])
            self.texts(x, y + 22, [("STABILIZER BONUS", GOLD),
                                   (str(bonus) + ("" if bonus else
                                                  " (USED)"), WHITE)])
        else:
            self.text(x, y, f"THE 4TH BURN ENDED AT BAY {g.bay}, NOT BAY "
                      f"{DOCK}.", RED)
            self.text(x, y + 22, "NO DOCK, NO POINTS.", DIM)
        self.texts(x, y + 56, [("SCORE", GOLD)])
        self.text(x + 90, y + 50, min(self.score_shown, g.score()),
                  GOLD if g.won() else WHITE, 4)
        if g.won():
            stars = 3 if g.stabilizer_ready else 2
            for i in range(3):
                self.text(x + 230 + i * 44, y + 50, "*",
                          GOLD if i < stars else "#2a3058", 5)
        self.text(x, y + 110, "THRUSTERS LEFT: " + ids(g.tree.inorder()),
                  DIM)
        self.button(x, 560, 180, "REPLAY", self.start_game, color="#2f8a52")
        self.button(x + 200, 560, 180, "TITLE", self.go_title)
        self.draw_sound_toggle(20, 604)

    # ====================================================== help overlay
    def draw_help(self):
        self.hits = [(0, 0, W, H, self.close_help)]   # any click closes
        self.panel(150, 60, 1050, 570)
        self.canvas.create_rectangle(150, 60, 1050, 570, fill=INK,
                                     outline=GOLD, width=3)
        self.text(600, 80, "HOW TO PLAY", GOLD, 4, "n")
        lines = [
            (f"{HERO} RIDES THE SHIP FROM BAY 0. BAYS ARE 0 TO 7.", WHITE),
            ("FIRE 4 THRUSTERS. BAY = (BAY + STEPS) MOD 8.", WHITE),
            ("YOU WIN IF THE 4TH BURN ENDS AT BAY 6.", GREEN),
            ("", WHITE),
            ("EVERY THRUSTER IS A NODE: KEY = ID, DATA = STEPS.", BLUE),
            (f"{MASCOT} THE FOX HOPS ALONG EACH SEARCH PATH.", BLUE),
            ("FIRING SEARCHES THE TREE, THEN DELETES THE NODE.", BLUE),
            ("AFTER BURN 1, THRUSTER 47 (+2) IS INSERTED.", PURPLE),
            ("", WHITE),
            ("BEFORE EACH BURN THE GAME RUNS POSTORDER. THE FIRST", RED),
            ("ID IN IT IS REVERSED FOR THIS BURN ONLY (RED POD).", RED),
            ("THE STORED STEPS NEVER CHANGE.", RED),
            ("", WHITE),
            ("STABILIZER: ONCE PER GAME, NO REVERSAL THIS BURN.", GREEN),
            ("DOCKING = 100 POINTS, +50 IF THE STABILIZER IS UNUSED.", GREEN),
            ("BLANK, INVALID, MISSING OR USED IDS COST NOTHING.", WHITE),
            ("F2 TURNS THE SOUND ON OR OFF.", DIM),
        ]
        for i, (s, color) in enumerate(lines):
            self.text(190, 140 + i * 24, s, color)
        self.text(600, 540, "CLICK OR PRESS ESC TO CLOSE", DIM, 2, "n")

    def close_help(self):
        self.help_open = False

    # ========================================================= tree lab
    def open_lab(self):
        self.lab_reset()
        self.screen, self.entry = "lab", ""
        self.log = []
        self.say("TREE LAB: TRY INSERT, DELETE AND SEARCH, THE PAGE 4 "
                 "STEPS AND AN AVL REPAIR.", GOLD)

    def lab_reset(self):
        if self.anim is not None:
            return
        self.lab_tree = BST(START_THRUSTERS)
        self.lab_view = None
        self.lab_step = 0
        self.avl_report = []
        self.clear_view()
        if self.screen == "lab":
            self.say("RESET: 40 30 50 25 35 45 60 INSERTED IN THAT ORDER.",
                     GOLD)

    def draw_lab(self):
        tree = self.lab_view or self.lab_tree
        busy = self.anim is not None
        key, _ = parse_id(self.entry.partition(":")[0])

        self.panel(10, 8, 546, 620)
        self.text(26, 20, "TREE LAB", GOLD, 4)
        self.text(26, 56, "BALANCING IS ON ONLY HERE, NOT IN THE GAME.", DIM)
        self.field(26, 96, 140, self.entry, "ID OR ID:STEPS")
        on = not busy
        self.button(178, 96, 112, "INSERT", self.lab_insert, on, "#7a4fc4")
        self.button(300, 96, 112, "DELETE", self.lab_delete, on, "#b0402f")
        self.button(422, 96, 112, "SEARCH", self.lab_search, on)
        label = (f"PAGE 4: {PAGE4_STEPS[self.lab_step][0]}"
                 if self.lab_step < len(PAGE4_STEPS) else "PAGE 4: DONE")
        self.button(26, 144, 316, label, self.lab_next,
                    on and self.lab_step < len(PAGE4_STEPS), "#a86a12")
        self.button(352, 144, 182, "AVL REPAIR", self.lab_avl, on,
                    "#2f8a52")
        self.button(26, 190, 150, "RESET", self.lab_reset, on)
        self.button(186, 190, 150, "BACK", self.go_title, on)
        self.text(350, 202, f"STEP {self.lab_step} OF 6", DIM)
        self.draw_sound_toggle(350, 26)

        y = self.draw_orders(tree, 26, 244, 42)
        bad = find_imbalance(tree.root)
        if bad is None:
            self.text(26, y, "BALANCED: EVERY BF IS -1, 0 OR 1", GREEN)
        else:
            self.text(26, y, f"UNBALANCED AT {bad.key}: BF {balance(bad)}",
                      RED)
        y += 24
        for s, color in self.avl_report:
            self.text(26, y, s, color)
            y += 20
        self.canvas.create_line(18, y + 4, 538, y + 4, fill=LINE, width=2)
        y += 12
        self.draw_log(26, y, (612 - y) // 20, 42)

        self.panel(556, 8, 1190, 620)
        self.text(572, 20, "LIVE TREE", GOLD, 2)
        self.text(1176, 20, "CLICK A POD TO SELECT", DIM, 2, "ne")
        self.draw_tree(tree, LAB_TREE_BOX,
                       selected=key if key is not None else None)

    def lab_record(self):
        """Read 'ID' or 'ID:STEPS' from the box. Returns (key, data)."""
        head, _, tail = self.entry.partition(":")
        key, error = parse_id(head)
        if error is None and key > 999:
            error = "Use IDs from 0 to 999."
        data = 1
        if error is None and tail.strip():
            try:
                data = int(tail.strip())
            except ValueError:
                error = "Steps must be a whole number, like 47:+2."
        if error:
            self.say(error, RED)
            self.sfx.play("error")
            return None, None
        return key, data

    def lab_insert(self):
        key, data = self.lab_record()
        if key is not None and self.anim is None:
            if len(self.lab_tree.inorder()) >= LAB_MAX_NODES:
                self.say(f"THE LAB HOLDS AT MOST {LAB_MAX_NODES} NODES.", RED)
            else:
                self.anim = self.lab_insert_script(key, data)

    def lab_delete(self):
        key, _ = self.lab_record()
        if key is not None and self.anim is None:
            self.anim = self.lab_delete_script(key)

    def lab_search(self):
        key, _ = self.lab_record()
        if key is not None and self.anim is None:
            self.anim = self.lab_search_script(key)

    def lab_next(self):
        """Run the next of the six page 4 steps."""
        if self.anim is not None or self.lab_step >= len(PAGE4_STEPS):
            return
        label, action, key = PAGE4_STEPS[self.lab_step]
        self.lab_step += 1
        self.say(f"STEP {self.lab_step}: {label}", GOLD)
        if action == "insert":
            self.anim = self.lab_insert_script(key, NEW_THRUSTER[1])
        elif action == "delete":
            self.anim = self.lab_delete_script(key)
        else:
            self.anim = self.lab_inorder_script()

    def lab_avl(self):
        if self.anim is None:
            self.anim = self.lab_avl_script()

    # ---- lab animations
    def lab_search_script(self, key):
        node, path = self.lab_tree.search(key)
        yield from self.show_path(path)
        trail = " > ".join(map(str, path)) or "EMPTY TREE"
        if node is None:
            self.say(f"SEARCH {key}: {trail} > EMPTY LINK. NOT FOUND.", RED)
            self.sfx.play("miss")
        else:
            self.marks[key] = FOUND
            self.sfx.play("found")
            self.say(f"SEARCH {key}: {trail}. FOUND, STEPS "
                     f"{signed(node.data)}. {len(path)} COMPARISONS.", GREEN)
        yield from wait(25)
        self.marks.clear()

    def lab_insert_script(self, key, data):
        tree = self.lab_tree
        self.avl_report = []          # old before/after no longer applies
        node, path = tree.search(key)
        yield from self.show_path(path)
        if node is not None:
            self.marks[key] = REVERSED
            self.sfx.play("error")
            self.say(f"{key} IS ALREADY IN THE TREE. DUPLICATE REJECTED, "
                     f"RECORD UNCHANGED. {len(tree.inorder())} NODES.", RED)
        else:
            tree.insert(key, data)
            if path:
                parent = path[-1]
                self.spawn[key] = self.spots.get(parent)
                side = "LEFT" if key < parent else "RIGHT"
                where = f"THE {side} CHILD OF {parent}"
            else:
                where = "THE ROOT"
            self.marks = {key: NEW}
            self.sfx.play("insert")
            self.say(f"INSERTED {key} ({signed(data)}) AS {where}. "
                     f"HEIGHT {tree.height()}.", PURPLE)
        yield from wait(25)
        self.marks.clear()

    def lab_delete_script(self, key):
        tree = self.lab_tree
        self.avl_report = []          # old before/after no longer applies
        node, path = tree.search(key)
        yield from self.show_path(path)
        if node is None:
            self.say(f"{key} IS NOT IN THE TREE. NOTHING DELETED.", RED)
            self.sfx.play("miss")
            yield from wait(15)
            self.marks.clear()
            return
        successor = None
        if node.left is not None and node.right is not None:
            successor = node.right              # smallest key on the right
            while successor.left is not None:
                successor = successor.left
            successor = successor.key
        x, y = self.spots.pop(key, (0, 0))
        case = tree.delete(key)
        self.booms.append([x, y, 0])
        self.sfx.play("boom")
        self.marks.clear()
        msg = f"DELETED {key} ({case.upper()})."
        if successor is not None:
            msg += f" SUCCESSOR {successor} TAKES ITS PLACE."
        self.say(msg + f" ROOT IS NOW {tree.root.key if tree.root else '-'}.",
                 BLUE)
        yield from wait(25)

    def lab_inorder_script(self):
        keys = self.lab_tree.inorder()
        for key in keys:
            self.marks[key] = FOUND
            self.sfx.play("step")
            yield from wait(5)
        self.say("INORDER: " + ids(keys), GREEN)
        yield from wait(20)
        self.marks.clear()

    def lab_avl_script(self):
        tree = self.lab_tree
        bad = find_imbalance(tree.root)
        if bad is None:
            self.say("ALREADY BALANCED. NO ROTATION NEEDED.", GREEN)
            self.sfx.play("found")
            return
        before = tree.inorder()
        self.say(f"IMBALANCE AT {bad.key}: BF {balance(bad)}.", RED)
        self.marks = {bad.key: REVERSED}
        self.sfx.play("reverse")
        yield from wait(30)
        self.marks.clear()
        self.lab_view = tree.copy()             # keep showing the old shape
        steps = avl_repair(tree)                # rotations happen here
        for message, snapshot in steps:         # then show them one by one
            self.lab_view = snapshot
            self.say(message, GOLD)
            self.sfx.play("shield")
            yield from wait(40)
        self.lab_view = None
        after = tree.inorder()
        same = "SAME" if after == before else "CHANGED!"
        self.avl_report = [("INORDER BEFORE: " + ids(before), DIM),
                           ("INORDER AFTER:  " + ids(after), WHITE),
                           (f"INORDER IS THE {same}. "
                            f"HEIGHT NOW {tree.height()}.", GREEN)]
        self.sfx.play("win")
        self.say(f"REPAIRED IN {len(steps)} STEP(S). INORDER IS THE {same}.",
                 GREEN)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
