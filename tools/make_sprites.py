"""make_sprites.py - rebuilds the PNG files in assets/.

Only needed if you want to change the art: pip install pillow
The game itself does not need Pillow.
"""

import math
import random
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets"
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
INK = (9, 12, 32, 255)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def shade(ramp, value, x, y):
    """Pick a ramp color with ordered dithering, the classic pixel look."""
    pos = max(0, min(0.999, value)) * (len(ramp) - 1)
    low = int(pos)
    step = pos - low > (BAYER[y % 4][x % 4] + 0.5) / 16
    return ramp[min(len(ramp) - 1, low + step)]


def outline(img):
    src = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if src.getpixel((x, y))[3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = x + dx, y + dy
                if (0 <= a < img.width and 0 <= b < img.height
                        and src.getpixel((a, b))[3]):
                    img.putpixel((x, y), INK)
                    break
    return img


def background():
    """Anime dragon world at dusk: moon, floating islands, cloud sea."""
    rnd = random.Random(213)
    img = Image.new("RGBA", (400, 210))
    sky = [rgb(c) for c in ("#070520", "#120c3a", "#24145a", "#3e1e72",
                            "#6a2a7e", "#a04480", "#d86a78", "#f8a070")]
    for y in range(210):
        for x in range(400):
            v = (y / 175) ** 1.5 * .95
            v += .04 * math.sin(x / 19 + y / 13) + .03 * math.sin(x / 7)
            img.putpixel((x, y), shade(sky, v, x, y))
    # stars in the high sky
    for _ in range(160):
        x, y = rnd.randrange(400), rnd.randrange(90)
        img.putpixel((x, y), rgb(rnd.choice(("#6a5aa0", "#b0a0ff",
                                             "#ffffff"))))
    # big moon with a soft halo
    mx, my, mr = 352, 34, 18
    for y in range(my - 30, my + 31):
        for x in range(mx - 30, mx + 31):
            dist = math.hypot(x - mx, y - my)
            if dist <= mr:
                v = .9 - .25 * (x - mx + y - my) / mr
                crater = math.sin(x * .9) * math.sin(y * .7) > .75
                img.putpixel((x, y), rgb("#d8c8f0" if crater else
                                         ("#fff6e0" if v > .9 else
                                          "#f0e0f8")))
            elif dist < mr + 6 and (x + y) % (2 if dist < mr + 3 else 3) == 0:
                img.putpixel((x, y), rgb("#c8a0e8"))
    # far mountain range, two layers
    for layer, (base, color, rough) in enumerate(((150, "#3a2266", 26),
                                                  (165, "#2a1650", 18))):
        for x in range(400):
            h = base - rough * abs(math.sin(x / (37 - layer * 9) + layer)) \
                - 6 * math.sin(x / 7 + layer * 3)
            for y in range(int(h), 185):
                img.putpixel((x, y), rgb(color))
            img.putpixel((x, int(h)), rgb("#8a4a8a"))        # rim light
    # floating islands with grass, rock roots and waterfalls
    for cx, cy, w in ((176, 150, 16), (240, 26, 30),
                      (300, 92, 22)):
        for x in range(cx - w, cx + w + 1):
            edge = 1 - ((x - cx) / w) ** 2
            depth = int((w * .9) * edge ** .8 + 2 * math.sin(x))
            for y in range(cy, cy + depth):
                rock = ("#5a3a6a", "#3e2650", "#2a1838")[min(2, (y - cy) * 3
                                                             // max(1, depth))]
                img.putpixel((x, y), rgb(rock))
            top = cy - int(3 * edge ** .5)
            for y in range(top, cy + 1):
                img.putpixel((x, y), rgb("#6fd08a" if y == top else
                                         "#3a9a5a"))
        for tx in (cx - w // 2, cx + w // 3):                 # little trees
            for k in range(5):
                for dx in range(-(4 - k) // 2, (4 - k) // 2 + 1):
                    img.putpixel((tx + dx, cy - 3 - k), rgb("#1e6a4a"))
        fx = cx + w // 4                                      # waterfall
        fall = w + 22
        for y in range(cy - 1, min(209, cy + fall)):
            fade = (y - cy) / fall
            for dx in (-1, 0, 1):
                if fade > .6 and rnd.random() < fade - .3:
                    continue                                  # breaks into mist
                color = "#e8f8ff" if dx == 0 and y % 3 else \
                    ("#8fd0f8" if dx < 0 else "#5aa0d8")
                img.putpixel((fx + dx, y), rgb(color))
    # sea of clouds lit by the sunset
    clouds = [rgb(c) for c in ("#5a2a6e", "#9a4a82", "#e07a8a", "#ffb89a",
                               "#ffe2c8")]
    for y in range(172, 210):
        for x in range(400):
            wave = 4 * math.sin(x / 11) + 3 * math.sin(x / 5 + 2)
            if y > 176 + wave:
                v = .85 - (y - 176 - wave) / 40 + .1 * math.sin(x / 3 + y)
                img.putpixel((x, y), shade(clouds, v, x, y))
    # wisps of cloud across the sky
    for cy, cx, length in ((70, 90, 120), (120, 260, 160), (96, 40, 80)):
        for x in range(cx - length // 2, cx + length // 2):
            if 0 <= x < 400:
                for y in (cy, cy + 1 + (x % 7 == 0)):
                    if rnd.random() < .7:
                        img.putpixel((x, y), rgb("#c06a9a"))
    img.convert("RGB").save(OUT / "background.png")


def planet():
    n, r = 36, 17.5
    img = Image.new("RGBA", (n, n))
    warm = [rgb(c) for c in ("#2a1238", "#5b2350", "#a13d5c", "#e0705c",
                             "#f7a86a", "#ffd99a")]
    for y in range(n):
        for x in range(n):
            dx, dy = (x + .5 - n / 2) / r, (y + .5 - n / 2) / r
            if dx * dx + dy * dy > 1:
                continue
            dz = math.sqrt(1 - dx * dx - dy * dy)
            light = -.55 * dx - .5 * dy + .67 * dz
            band = .13 * math.sin(dy * 11 + dx * 1.6 + math.sin(dx * 4) * .5)
            img.putpixel((x, y), shade(warm, .12 + .72 * light + band, x, y))
    img.save(OUT / "planet.png")


def ship():
    """16 headings across, and no flame / flame A / flame B down."""
    n = 22
    sheet = Image.new("RGBA", (n * 16, n * 3))
    hull, light, dark = rgb("#c9d4f2"), rgb("#f6f8ff"), rgb("#7d8bbd")
    for row in range(3):
        for h in range(16):
            a = h * math.pi / 8
            img = Image.new("RGBA", (n, n))
            d = ImageDraw.Draw(img)

            def pts(points):
                c, s = math.cos(a), math.sin(a)
                return [(n / 2 - .5 + x * c - y * s,
                         n / 2 - .5 + x * s + y * c) for x, y in points]
            if row:
                tip = -10 if row == 1 else -8
                d.polygon(pts([(-5, -2.5), (tip, 0), (-5, 2.5)]),
                          fill=rgb("#ff8a3d"))
                d.polygon(pts([(-5, -1), (tip + 2.5, 0), (-5, 1)]),
                          fill=rgb("#ffe28a"))
            d.polygon(pts([(1, 0), (-5, -7), (-6, -2), (-6, 2), (-5, 7)]),
                      fill=rgb("#e5484d"))
            d.polygon(pts([(9, 0), (4, -3), (-5, -3), (-5, 3), (4, 3)]),
                      fill=hull)
            d.polygon(pts([(8, 0), (4, 3), (-5, 3), (-5, 1)]), fill=dark)
            d.line(pts([(5, -2), (-4, -2)]), fill=light)
            x, y = pts([(3, 0)])[0]
            x, y = round(x), round(y)
            d.rectangle((x - 1, y - 1, x + 1, y + 1), fill=rgb("#9ff0ff"))
            d.point((x - 1, y - 1), fill=rgb("#ffffff"))
            sheet.paste(outline(img), (h * n, row * n))
    sheet.save(OUT / "ship.png")


def bays():
    """Plain bay, then two blink frames of the dock."""
    sheet = Image.new("RGBA", (48, 16))
    for f, (edge, lamp, core) in enumerate((
            ("#56639f", "#8fa0e0", "#1a2250"),
            ("#3fae6a", "#b9ffc9", "#12402f"),
            ("#3fae6a", "#4fd07c", "#12402f"))):
        img = Image.new("RGBA", (16, 16))
        d = ImageDraw.Draw(img)
        d.polygon([(5, 1), (10, 1), (14, 5), (14, 10), (10, 14), (5, 14),
                   (1, 10), (1, 5)], fill=rgb(edge))
        d.polygon([(6, 3), (9, 3), (12, 6), (12, 9), (9, 12), (6, 12),
                   (3, 9), (3, 6)], fill=rgb(core))
        for p in ((5, 2), (10, 2), (5, 13), (10, 13), (2, 5), (2, 10),
                  (13, 5), (13, 10)):
            d.point(p, fill=rgb(lamp))
        sheet.paste(outline(img), (f * 16, 0))
    sheet.save(OUT / "bays.png")


def pods():
    """Tree nodes as energy cores: normal, path, found, reversed, new."""
    sheet = Image.new("RGBA", (18 * 5, 18))
    colors = (("#2b4a94", "#4f7bd6", "#9fc0ff"),
              ("#a86a12", "#f0b429", "#ffe9a3"),
              ("#1f7a4a", "#43c777", "#c2ffd2"),
              ("#8c1f3a", "#ee4b62", "#ffb3bd"),
              ("#5a2a9c", "#a066f0", "#dcc4ff"))
    for f, (dark, mid, light) in enumerate(colors):
        img = Image.new("RGBA", (18, 18))
        for y in range(18):
            for x in range(18):
                dx, dy = x + .5 - 9, y + .5 - 9
                dist = math.hypot(dx, dy)
                if dist > 8.2:
                    continue
                if dist < 6.2:
                    color = "#0d1430"                    # dark face for text
                elif dist < 7.0:
                    color = light if dx + dy < -2 else mid   # inner glow
                else:
                    color = light if dx + dy < -4 else (
                        dark if dx + dy > 3 else mid)
                img.putpixel((x, y), rgb(color))
        for x, y in ((2, 2), (15, 2), (2, 15), (15, 15)):  # sparks
            img.putpixel((x, y), rgb(light))
        sheet.paste(outline(img), (f * 18, 0))
    sheet.save(OUT / "pods.png")


def boom():
    rnd = random.Random(7)
    sheet = Image.new("RGBA", (24 * 5, 24))
    ramp = ("#ffffff", "#ffe28a", "#ff8a3d", "#e5484d", "#5b2350")
    for f in range(5):
        img = Image.new("RGBA", (24, 24))
        for _ in range(150):
            a = rnd.random() * math.tau
            r = (2 + f * 2.3) * (rnd.random() ** (.6 if f < 2 else .2))
            if f > 2 and rnd.random() < .25 * (f - 1):
                continue
            x, y = int(12 + r * math.cos(a)), int(12 + r * math.sin(a))
            c = rgb(ramp[min(4, max(0, f + rnd.choice((-1, 0, 0))))])
            size = 1 if f < 3 else 0
            for i in range(size + 1):
                for j in range(size + 1):
                    if 0 <= x + i < 24 and 0 <= y + j < 24:
                        img.putpixel((x + i, y + j), c)
        sheet.paste(img, (f * 24, 0))
    sheet.save(OUT / "boom.png")


# ---------------------------------------------------------------- cast
# The hero and KIBI the spirit fox are original characters.
HERO_INK = rgb("#120a24")
SKIN, SKIN_D, SKIN_L = rgb("#ffd9b8"), rgb("#e9a47c"), rgb("#fff0e0")
SUIT, SUIT_L, SUIT_D = rgb("#6a2ab8"), rgb("#9a62e6"), rgb("#3c1478")
TEAL, TEAL_D = rgb("#2fe0c8"), rgb("#13907e")
BOOT, BOOT_L = rgb("#1c2236"), rgb("#3a4466")
WHITE = rgb("#ffffff")
# KAIVEN forms: braids, braid light, braid shadow, lens glint.
# BASE, JADE FLARE, VOLT SURGE, ROSEFIRE, VIOLET NOVA, SOLAR ZENITH
FORMS = [("#f0702a", "#ffa860", "#a83a14", "#40e0f0"),
         ("#3ee06a", "#c0ffc8", "#138a3a", "#7dff9a"),
         ("#40e8e0", "#d8fffa", "#109a9a", "#ff7ad8"),
         ("#ff3a8a", "#ffb0d0", "#a01050", "#ff8ac0"),
         ("#a050ff", "#e8c8ff", "#5a1aa0", "#d0a0ff"),
         ("#f4efe8", "#ffffff", "#c8a878", "#ffd040")]
TAN, TAN_D, TAN_L = rgb("#efb07c"), rgb("#c98454"), rgb("#ffd0a4")
JACKET, JACKET_L, JACKET_D = rgb("#1f6e74"), rgb("#2f9a9c"), rgb("#103e46")
CREAM, BLACK, BLACK_L = rgb("#f0e2b8"), rgb("#16141e"), rgb("#2e2a3c")
GOLD, GOLD_D = rgb("#ffcc44"), rgb("#b8801a")
BLUSH = rgb("#ff8a9a")


def bold_outline(img, color=HERO_INK):
    """Bold 1-pixel outline around every shape, card-art style."""
    src = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if src.getpixel((x, y))[3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1),
                           (-1, -1), (1, -1), (-1, 1)):
                a, b = x + dx, y + dy
                if 0 <= a < img.width and 0 <= b < img.height \
                        and src.getpixel((a, b))[3]:
                    img.putpixel((x, y), color)
                    break
    return img


def braid(d, x, y0, y1, light, dark, cuff=True):
    """One box braid hanging from y0 to y1, with a gold cuff near the end."""
    for y in range(y0, y1 + 1):
        d.point((x, y), fill=light if y % 2 else dark)
        d.point((x + 1, y), fill=dark if y % 2 else light)
    if cuff:
        d.rectangle((x, y1 - 3, x + 1, y1 - 2), fill=GOLD)
        d.point((x, y1 - 3), fill=rgb("#fff2a0"))


def chibi(form=0, mood="calm"):
    """KAI in side view facing left, 48 x 48: one hand raised to the
    shades, the other in front of the chest, an energy orb at the front."""
    hair, hair_l, hair_d, glint = (rgb(c) for c in FORMS[form])
    img = Image.new("RGBA", (48, 48))
    d = ImageDraw.Draw(img)
    # braids swinging behind the head and back
    for x, end in ((27, 34), (30, 37), (33, 39), (36, 37), (39, 33)):
        braid(d, x, 12, end, hair, hair_d)
    # back leg, then front leg, sneakers pointing left
    d.rectangle((24, 37, 28, 43), fill=BLACK_L)
    d.polygon([(20, 43), (29, 43), (29, 46), (19, 46)], fill=JACKET_D)
    d.line([(19, 46), (29, 46)], fill=CREAM)
    d.rectangle((16, 37, 21, 43), fill=BLACK)
    d.polygon([(11, 43), (21, 43), (21, 46), (10, 46)], fill=JACKET)
    d.line([(10, 46), (21, 46)], fill=CREAM)
    d.line([(13, 44), (17, 44)], fill=CREAM)
    # jacket seen from the side: zip at the front, stripe down the back
    d.polygon([(15, 27), (29, 27), (31, 38), (14, 38)], fill=JACKET)
    d.line([(17, 28), (16, 37)], fill=GOLD)
    d.polygon([(14, 28), (17, 28), (16, 36), (14, 36)], fill=BLACK)
    d.line([(28, 28), (30, 37)], fill=CREAM)
    d.rectangle((14, 37, 31, 38), fill=JACKET_D)
    # far arm: forearm across the chest, hand forward like a claw
    d.polygon([(23, 28), (27, 30), (20, 33), (17, 32)], fill=JACKET_D)
    d.rectangle((12, 30, 16, 33), fill=TAN)
    for fy in (30, 32):
        d.point((11, fy), fill=TAN_D)
    # energy orb floating at the front, with a ring
    d.ellipse((1, 31, 10, 40), outline=rgb("#5ac8ff"))
    d.ellipse((3, 33, 8, 38), fill=glint)
    d.point((4, 34), fill=WHITE)
    # big round head in profile
    d.ellipse((12, 7, 33, 28), fill=TAN)
    d.polygon([(11, 18), (13, 17), (13, 21)], fill=TAN)      # nose
    d.ellipse((25, 16, 29, 22), fill=TAN_D)                  # ear
    d.point((27, 19), fill=TAN)
    # hair: cornrows running back from the forehead, mass at the back
    d.ellipse((13, 3, 35, 17), fill=hair)
    d.polygon([(24, 8), (36, 9), (37, 22), (30, 26), (29, 14)], fill=hair)
    for k in range(4):
        d.line([(15, 8 + k * 2), (33, 5 + k * 3)], fill=hair_d)
        d.point((20 + k * 3, 6 + k), fill=hair_l)
    d.rectangle((26, 22, 27, 23), fill=GOLD)                 # cuffs
    d.rectangle((31, 24, 32, 25), fill=GOLD)
    # brow above the shades
    if mood == "shock":
        d.line([(13, 12), (17, 11)], fill=rgb("#7a2a1a"))
    else:
        low = 1 if mood == "focus" else 0
        d.line([(13, 13 + low), (17, 14 + low)], fill=rgb("#7a2a1a"))
    # round shades in profile: front lens and the arm to the ear
    slip = 1 if mood == "shock" else 0
    d.ellipse((11, 15 + slip, 17, 20 + slip), fill=BLACK)
    d.line([(14, 16 + slip), (15, 17 + slip)], fill=glint)
    d.line([(17, 17 + slip), (26, 17)], fill=BLACK)
    if mood == "shock":
        d.point((14, 14), fill=WHITE)                        # eye peeks
    # blush and mouth
    d.line([(18, 22), (19, 22)], fill=BLUSH)
    if mood == "cheer":
        d.polygon([(12, 23), (17, 23), (15, 26)], fill=rgb("#7a1f2a"))
        d.line([(12, 23), (16, 23)], fill=WHITE)
    elif mood == "shock":
        d.ellipse((12, 23, 14, 26), fill=rgb("#7a1f2a"))
    elif mood == "focus":
        d.line([(12, 24), (15, 24)], fill=rgb("#5a2a1a"))
    else:
        d.line([(12, 24), (14, 25), (16, 24)], fill=rgb("#5a2a1a"))
    # near arm raised, fingers pushing the shades up
    d.polygon([(19, 27), (23, 28), (17, 34), (13, 32)], fill=JACKET)
    d.line([(14, 32), (19, 28)], fill=CREAM)
    d.polygon([(8, 18), (12, 18), (15, 28), (11, 29), (7, 23)],
              fill=JACKET)                                   # sleeve
    d.rectangle((7, 16, 11, 18), fill=JACKET_D)              # cuff
    d.polygon([(8, 11), (12, 10), (13, 16), (8, 16)], fill=TAN_L,
              outline=rgb("#7a3a1a"))                        # on the frame
    return bold_outline(img)


def rider(form=0, flutter=0):
    """KAI on the ship in side view, 18 x 20, facing right."""
    hair, hair_l, hair_d, glint = (rgb(c) for c in FORMS[form])
    img = Image.new("RGBA", (18, 20))
    d = ImageDraw.Draw(img)
    for x, end in ((1, 12 + flutter), (3, 14), (5, 13 + flutter)):
        braid(d, x, 4, end, hair, hair_d, cuff=False)        # braids blow back
        d.point((x, end - 1), fill=GOLD)
    d.rectangle((6, 15, 8, 17), fill=BLACK_L)                # back leg
    d.rectangle((9, 15, 11, 17), fill=BLACK)                 # front leg
    d.rectangle((5, 18, 9, 19), fill=JACKET_D)
    d.rectangle((9, 18, 13, 19), fill=JACKET)
    d.rectangle((6, 11, 12, 15), fill=JACKET)                # jacket
    d.line([(11, 11), (11, 15)], fill=GOLD)
    d.line([(10, 12), (15, 11)], fill=CREAM)                 # arm forward
    d.rectangle((15, 10, 16, 11), fill=TAN)
    d.ellipse((5, 2, 15, 12), fill=TAN)                      # head
    d.point((16, 7), fill=TAN)                               # nose
    d.ellipse((4, 0, 14, 6), fill=hair)
    d.polygon([(4, 3), (8, 3), (8, 9), (4, 9)], fill=hair)
    d.rectangle((12, 5, 15, 7), fill=BLACK)                  # shades
    d.line([(8, 6), (12, 6)], fill=BLACK)
    d.point((14, 5), fill=glint)
    d.line([(13, 10), (14, 10)], fill=rgb("#5a2a1a"))
    return bold_outline(img)


def dragon(flap):
    """A distant dragon, 40 x 26, flying right. 4 wing-beat frames."""
    img = Image.new("RGBA", (40, 26))
    d = ImageDraw.Draw(img)
    dark, mid, rim = rgb("#1a1236"), rgb("#2e2058"), rgb("#7a5ab0")
    glow = rgb("#ffcf6a")
    tip = (1, 7, 16, 7)[flap]                       # wing tip height
    # far wing (behind the body)
    d.polygon([(17, 13), (13, tip + 2), (22, tip), (23, 13)], fill=dark)
    # long tail curling back, with a spade
    d.line([(14, 15), (8, 16), (4, 14), (1, 15)], fill=mid, width=2)
    d.polygon([(0, 13), (3, 15), (0, 18)], fill=mid)
    # body, neck and horned head
    d.ellipse((12, 11, 26, 17), fill=mid)
    d.line([(14, 17), (25, 16)], fill=rim)          # belly light
    d.polygon([(24, 13), (31, 8), (33, 10), (27, 15)], fill=mid)
    d.polygon([(30, 7), (37, 8), (38, 10), (32, 11)], fill=mid)
    d.polygon([(31, 7), (29, 3), (33, 7)], fill=mid)
    d.point((34, 8), fill=glow)
    d.line([(37, 10), (39, 11)], fill=rgb("#ff8a3d"))  # breath ember
    # legs tucked under
    d.line([(16, 17), (15, 20)], fill=mid)
    d.line([(22, 17), (23, 20)], fill=mid)
    # near wing: membrane with finger bones
    if flap == 2:                                   # wing swept down
        d.polygon([(17, 13), (12, 23), (19, 21), (24, 24), (23, 13)],
                  fill=dark)
        d.line([(19, 13), (12, 23)], fill=rim)
        d.line([(21, 13), (24, 24)], fill=rim)
    else:
        d.polygon([(16, 13), (6, tip), (12, tip + 4), (16, tip + 2),
                   (22, tip + 5), (25, tip + 1), (24, 13)], fill=dark)
        for fx, fy in ((6, tip), (16, tip + 2), (25, tip + 1)):
            d.line([(20, 13), (fx, fy)], fill=rim)
    return img


INKC = HERO_INK

FOX, FOX_D, CREAM = rgb("#ffb347"), rgb("#d9772a"), rgb("#fff4dc")
SPIRIT, SPIRIT_L = rgb("#6fe3ff"), rgb("#e0fbff")


def fox_frame(frame):
    """KIBI facing right. 0 sit, 1 sit wag + blink, 2 hop."""
    img = Image.new("RGBA", (20, 18))
    d = ImageDraw.Draw(img)
    dy = -2 if frame == 2 else 0
    # tail (spirit flame tip)
    if frame == 1:
        d.ellipse((1, 3 + dy, 8, 11 + dy), fill=FOX)
        d.ellipse((1, 3 + dy, 4, 6 + dy), fill=SPIRIT)
        d.point((2, 4 + dy), fill=SPIRIT_L)
    else:
        d.ellipse((1, 6 + dy, 8, 13 + dy), fill=FOX)
        d.ellipse((1, 6 + dy, 4, 9 + dy), fill=SPIRIT)
        d.point((2, 7 + dy), fill=SPIRIT_L)
    # body
    d.ellipse((5, 8 + dy, 13, 15 + dy), fill=FOX)
    d.ellipse((9, 10 + dy, 13, 15 + dy), fill=CREAM)           # chest
    # legs
    if frame == 2:
        d.line([(7, 15 + dy), (5, 16 + dy)], fill=FOX_D)
        d.line([(12, 15 + dy), (14, 16 + dy)], fill=FOX_D)
    else:
        d.rectangle((7, 15, 8, 16), fill=FOX_D)
        d.rectangle((11, 15, 12, 16), fill=FOX_D)
    # head
    d.ellipse((9, 3 + dy, 17, 10 + dy), fill=FOX)
    d.polygon([(15, 7 + dy), (19, 8 + dy), (15, 10 + dy)], fill=CREAM)  # snout
    d.point((19, 8 + dy), fill=INKC)                                 # nose
    for ex in (9, 13):                                               # ears
        d.polygon([(ex, 6 + dy), (ex + 1, 0 + dy), (ex + 4, 5 + dy)],
                  fill=FOX)
        d.line([(ex + 1, 2 + dy), (ex + 2, 4 + dy)], fill=SPIRIT)
    # eye
    if frame == 1:
        d.line([(14, 6 + dy), (15, 6 + dy)], fill=INKC)
    else:
        d.rectangle((14, 5 + dy, 15, 6 + dy), fill=INKC)
        d.point((14, 5 + dy), fill=WHITE)
    d.point((13, 8 + dy), fill=rgb("#ff8a9a"))                   # blush
    return outline(img)




def hero():
    """Chibi hero, 48 x 48. Columns 0-3: calm, focus, shock, cheer facing
    left; columns 4-7: the same moods facing right. Forms down."""
    sheet = Image.new("RGBA", (48 * 8, 48 * len(FORMS)))
    for form in range(len(FORMS)):
        for i, mood in enumerate(("calm", "focus", "shock", "cheer")):
            img = chibi(form, mood)
            sheet.paste(img, (i * 48, form * 48))
            sheet.paste(img.transpose(Image.FLIP_LEFT_RIGHT),
                        ((i + 4) * 48, form * 48))
    sheet.save(OUT / "hero.png")


def riders():
    """Hero on the ship, 18 x 20: two flutter frames right, then left."""
    sheet = Image.new("RGBA", (18 * 4, 20 * len(FORMS)))
    for form in range(len(FORMS)):
        for f in range(2):
            img = rider(form, f)
            sheet.paste(img, (f * 18, form * 20))
            sheet.paste(img.transpose(Image.FLIP_LEFT_RIGHT),
                        ((f + 2) * 18, form * 20))
    sheet.save(OUT / "rider.png")


def dragons():
    """Four wing frames facing right, then the same facing left."""
    sheet = Image.new("RGBA", (40 * 4, 26 * 2))
    for f in range(4):
        img = dragon(f)
        sheet.paste(img, (f * 40, 0))
        sheet.paste(img.transpose(Image.FLIP_LEFT_RIGHT), (f * 40, 26))
    sheet.save(OUT / "dragon.png")


def fox():
    """KIBI, 20 x 18: sit, wag, hop. Row 0 faces right, row 1 left."""
    sheet = Image.new("RGBA", (20 * 3, 18 * 2))
    for i in range(3):
        frame = fox_frame(i)
        sheet.paste(frame, (i * 20, 0))
        sheet.paste(frame.transpose(Image.FLIP_LEFT_RIGHT), (i * 20, 18))
    sheet.save(OUT / "fox.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for make in (background, planet, ship, bays, pods, boom, hero, riders,
                 dragons, fox):
        make()
    print("Sprites saved in", OUT)
