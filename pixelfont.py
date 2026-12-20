"""pixelfont.py - draws text as sprites with a small 5 x 7 pixel font.

Using our own letters keeps the window identical on every computer.
Each letter is five columns. The lowest bit is the top pixel.
"""

import tkinter as tk
import unicodedata

_FONT = """
0 3E5149453E 1 00427F4000 2 4261514946 3 2141454B31 4 1814127F10
5 2745454539 6 3C4A494930 7 0171090503 8 3649494936 9 064949291E
A 7E1111117E B 7F49494936 C 3E41414122 D 7F4141221C E 7F49494941
F 7F09090901 G 3E4149497A H 7F0808087F I 00417F4100 J 2040413F01
K 7F08142241 L 7F40404040 M 7F020C027F N 7F0408107F O 3E4141413E
P 7F09090906 Q 3E4151215E R 7F09192946 S 4649494931 T 01017F0101
U 3F4040403F V 1F2040201F W 3F4038403F X 6314081463 Y 0708700807
Z 6151494543 ! 00005F0000 ? 0201510906 + 08083E0808 - 0808080808
. 0060600000 , 0050300000 : 0036360000 / 2010080402 > 0041221408
< 0814224100 = 1414141414 ( 001C224100 ) 0041221C00 ' 0005030000
_ 4040404040 * 14083E0814 # 147F147F14 % 2313086462 & 3649552250
""".split()
GLYPHS = {_FONT[i]: bytes.fromhex(_FONT[i + 1])
          for i in range(0, len(_FONT), 2)}
_cache = {}


def width(text, scale=2):
    return max(0, len(text) * 6 * scale - scale)


def text_image(text, color, scale=2):
    """Return a cached PhotoImage of the text (capital letters only)."""
    text = unicodedata.normalize("NFKD", str(text).upper())
    text = "".join(c for c in text if not unicodedata.combining(c))
    name = (text, color, scale)
    if name not in _cache:
        image = tk.PhotoImage(width=max(1, width(text, scale)),
                              height=7 * scale)
        for i, char in enumerate(text):
            if char == " ":
                continue
            for col, bits in enumerate(GLYPHS.get(char, GLYPHS["?"])):
                x = (i * 6 + col) * scale
                for row in range(7):
                    if bits >> row & 1:
                        y = row * scale
                        image.put(color, to=(x, y, x + scale, y + scale))
        _cache[name] = image
    return _cache[name]
