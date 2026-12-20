FORMS = [
    ("BASE",         0,   0, 1.0, 0.0, "#4a2a7a",
     ("#2a1a4a", "#6a4aa0", "#c8b0ff")),
    ("JADE FLARE",  10,  20, 1.2, 0.2, "#3ee06a",
     ("#0d6a2a", "#2fd060", "#c8ffb8")),
    ("VOLT SURGE",  15,  40, 1.4, 0.3, "#40f0e0",
     ("#0a7a80", "#30e0e0", "#ff7ad8")),
    ("ROSEFIRE",    20,  60, 1.6, 0.4, "#ff3a8a",
     ("#8a0f4a", "#ff2a8a", "#ffb0d8")),
    ("VIOLET NOVA", 25,  80, 1.8, 0.5, "#a050ff",
     ("#4a1a9a", "#9a50ff", "#e8c8ff")),
    ("SOLAR ZENITH", 30, 95, 2.0, 0.6, "#f4efe8",
     ("#c0600a", "#ffb030", "#fff2c0")),
]
NAME, COST, UNLOCK, MULT, ABSORB, HAIR, AURA = range(7)

MAX_KI = 100
KI_PER_NODE = 5                  # each node visited by the search
KI_FOR_CASE = {"leaf": 10, "one child": 15, "two children": 25}
KI_FOR_INSERT = 15               # thruster 47 arriving
REVERSE_DAMAGE = 30              # hull damage from a reversed burn
COOLDOWN_BURNS = 1


class Kaiven:
    def __init__(self):
        self.reset()

    def reset(self):
        self.ki = 0                  # energy you can spend now
        self.earned = 0              # total earned this game (unlocks)
        self.hull = 100
        self.form = 0                # index into FORMS; 0 = BASE
        self.cooldown = 0            # burns left before transforming again
        self.power = 0               # power points so far
        self.best = 0                # highest form used, for the summary
        self.log = []                # one entry per burn

    # --------------------------------------------------------- forms
    def unlocked(self, index):
        return self.earned >= FORMS[index][UNLOCK]

    def can_transform(self, index):
        """Return None if allowed, else a short reason."""
        if index == 0:
            return "BASE IS YOUR NORMAL FORM."
        if not self.unlocked(index):
            return f"LOCKED: EARN {FORMS[index][UNLOCK]} TOTAL KI."
        if self.form != 0:
            return "ALREADY TRANSFORMED FOR THIS BURN."
        if self.cooldown:
            return "COOLING DOWN: WAIT ONE BURN."
        if self.ki < FORMS[index][COST]:
            return f"NOT ENOUGH KI: NEED {FORMS[index][COST]}."
        return None

    def transform(self, index):
        reason = self.can_transform(index)
        if reason is None:
            self.ki -= FORMS[index][COST]
            self.form = index
            self.best = max(self.best, index)
        return reason

    # --------------------------------------------------------- burns
    def after_burn(self, result):
        """Score one burn. result is the dict OrbitGame.fire() returns."""
        form = FORMS[self.form]
        gain = KI_PER_NODE * len(result["path"]) + \
            KI_FOR_CASE[result["case"]] + \
            (KI_FOR_INSERT if result["inserted"] is not None else 0)
        damage = round(REVERSE_DAMAGE * (1 - form[ABSORB])) \
            if result["reversed"] else 0
        points = round(abs(result["steps"]) * 10 * form[MULT])
        self.ki = min(MAX_KI, self.ki + gain)
        self.earned += gain
        self.hull = max(0, self.hull - damage)
        self.power += points
        entry = {"form": self.form, "ki": gain, "damage": damage,
                 "points": points}
        self.log.append(entry)
        # the form lasts one burn, then a cooldown starts
        self.cooldown = COOLDOWN_BURNS if self.form else \
            max(0, self.cooldown - 1)
        self.form = 0
        return entry

    def bonus(self, docked):
        """Power bonus added to the final score, only if the ship docked."""
        return round(self.power * self.hull / 100) if docked else 0
