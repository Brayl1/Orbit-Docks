"""sound.py - retro sound effects made with plain Python, no installs.

Each sound is a short list of notes. A note is a tone (square, triangle
or noise) that slides from one pitch to another and fades out. The first
time the game runs, make_all() writes them as WAV files in assets/sounds.

play(name) starts a sound and returns at once, so the game never waits.
Windows uses the built-in winsound module. macOS uses afplay and Linux
uses aplay. If none of these works the game simply stays silent.
"""

import math
import random
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

RATE = 22050                       # samples per second
FOLDER = Path(__file__).resolve().parent / "assets" / "sounds"


# ------------------------------------------------------------ synthesis
def tone(seconds, start_hz, end_hz=None, wave_type="square", volume=.5,
         attack=.005):
    """One note as a list of samples from -1 to 1."""
    end_hz = start_hz if end_hz is None else end_hz
    count = int(seconds * RATE)
    noise = random.Random(int(start_hz))
    out, phase, held = [], 0.0, 0.0
    for i in range(count):
        t = i / count
        hz = start_hz * (end_hz / start_hz) ** t        # smooth pitch slide
        phase = (phase + hz / RATE) % 1.0
        if wave_type == "square":
            value = 1.0 if phase < .5 else -1.0
        elif wave_type == "triangle":
            value = 4 * abs(phase - .5) - 1
        else:                                           # noise, pitched by
            if phase < hz / RATE:                       # how often it changes
                held = noise.uniform(-1, 1)
            value = held
        fade_in = min(1.0, i / max(1, attack * RATE))
        out.append(value * volume * fade_in * (1 - t) ** 1.5)
    return out


def rest(seconds):
    return [0.0] * int(seconds * RATE)


def mix(*parts):
    """Play several sample lists at the same time."""
    out = [0.0] * max(len(p) for p in parts)
    for part in parts:
        for i, value in enumerate(part):
            out[i] += value
    return out


def thrust(steps):
    """Engine roar that lasts as long as the ship's flight."""
    seconds = .56 * steps + .1
    roar = tone(seconds, 900, 300, "noise", .35, .05)
    hum = tone(seconds, 70, 55, "triangle", .35, .05)
    return mix(roar, hum)


SOUNDS = {
    "click":   lambda: tone(.04, 900, 700, "square", .25),
    "type":    lambda: tone(.025, 1400, 1300, "square", .15),
    "step":    lambda: tone(.06, 660, 700, "square", .3),
    "found":   lambda: tone(.07, 880) + tone(.12, 1320, volume=.4),
    "miss":    lambda: tone(.12, 220, 160) + tone(.18, 150, 90),
    "error":   lambda: tone(.15, 140, 120, "square", .35),
    "reverse": lambda: (tone(.1, 1200, 600) + tone(.1, 1200, 600)
                        + tone(.1, 1200, 600)),
    "arrive":  lambda: tone(.06, 520, volume=.35) + tone(.1, 780, volume=.35),
    "boom":    lambda: mix(tone(.5, 2500, 150, "noise", .55, .001),
                           tone(.4, 120, 40, "triangle", .4)),
    "insert":  lambda: (tone(.06, 660, volume=.3) + tone(.06, 880, volume=.3)
                        + tone(.06, 1100, volume=.3)
                        + tone(.15, 1320, volume=.3)),
    "shield":  lambda: mix(tone(.45, 300, 1200, "triangle", .5, .02),
                           tone(.45, 302, 1210, "square", .15, .02)),
    "start":   lambda: (tone(.08, 523) + tone(.08, 659) + tone(.08, 784)
                        + tone(.2, 1047)),
    "win":     lambda: (tone(.12, 523) + tone(.12, 659) + tone(.12, 784)
                        + tone(.12, 1047) + rest(.05) + tone(.1, 784)
                        + tone(.45, 1047, volume=.45)),
    "lose":    lambda: (tone(.22, 392, 370) + tone(.22, 330, 311)
                        + tone(.6, 262, 180)),
}
for _n in range(1, 8):                    # a burn moves 1 to 7 bays
    SOUNDS[f"thrust{_n}"] = lambda n=_n: thrust(n)


def save(name, samples):
    with wave.open(str(FOLDER / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)                  # 16-bit samples
        f.setframerate(RATE)
        f.writeframes(b"".join(
            struct.pack("<h", int(max(-1, min(1, s)) * 32000))
            for s in samples))


def make_all():
    """Write any sound file that is missing. Fast after the first run."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, make in SOUNDS.items():
        if not (FOLDER / f"{name}.wav").exists():
            save(name, make())


# ------------------------------------------------------------ playback
class Player:
    def __init__(self):
        self.muted = False
        self.ready = False
        try:
            make_all()
            self.ready = True
        except OSError:                    # read-only folder: stay silent
            pass
        if sys.platform == "win32":
            import winsound
            self.winsound = winsound
        else:
            self.winsound = None
            self.command = shutil.which("afplay") or shutil.which("aplay")

    def play(self, name):
        if self.muted or not self.ready:
            return
        path = str(FOLDER / f"{name}.wav")
        try:
            if self.winsound:              # one sound at a time; a new
                self.winsound.PlaySound(   # sound replaces the old one
                    path, self.winsound.SND_FILENAME
                    | self.winsound.SND_ASYNC | self.winsound.SND_NODEFAULT)
            elif self.command:
                subprocess.Popen([self.command, path],
                                 stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
        except (OSError, RuntimeError):
            pass                           # sound is never worth a crash

    def toggle(self):
        self.muted = not self.muted
        if self.muted and self.winsound:
            self.winsound.PlaySound(None, 0)   # stop what is playing
        return self.muted


if __name__ == "__main__":                 # python sound.py rebuilds all
    for old in FOLDER.glob("*.wav"):
        old.unlink()
    make_all()
    print("Sounds saved in", FOLDER)
