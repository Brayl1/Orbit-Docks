"""orbit_logic.py - the rules of Orbit Dock. There is no drawing code here."""

from bst import BST

START_THRUSTERS = [(40, 2), (30, -1), (50, 3), (25, -3),
                   (35, 1), (45, -2), (60, 4)]
NEW_THRUSTER = (47, 2)      # arrives after the first burn
BAYS = 8
DOCK = 6
MAX_BURNS = 4
DOCK_POINTS = 100
STABILIZER_POINTS = 50      # bonus for docking with the Stabilizer unused


def parse_id(text):
    """Turn typed text into (key, error). One of the two is always None."""
    text = text.strip()
    if not text:
        return None, "Type or click a thruster ID first."
    if not (text.isascii() and text.isdigit()):
        return None, f"'{text}' is not a valid ID. Use numbers."
    return int(text), None


class OrbitGame:
    def __init__(self):
        self.reset()

    def reset(self):
        """Replay: rebuild the starting tree and clear all progress."""
        self.tree = BST(START_THRUSTERS)
        self.bay = 0
        self.burn = 1
        self.history = []            # finished burns, for the summary
        self.stabilizer_ready = True
        self.stabilized = False      # True only during the protected turn

    # ------------------------------------------------- traversal rule
    def reversed_id(self):
        """Run postorder again. Its first thruster is reversed this turn."""
        order = self.tree.postorder()
        if self.stabilized or not order:
            return None
        return order[0]

    def actual_steps(self, key):
        """Steps this thruster gives right now. The node is not changed."""
        node, _ = self.tree.search(key)
        if node is None:
            return None
        return -node.data if key == self.reversed_id() else node.data

    def predict(self, key):
        steps = self.actual_steps(key)
        return None if steps is None else (self.bay + steps) % BAYS

    # ---------------------------------------------------- player moves
    def use_stabilizer(self):
        """Original rule: once per game, cancel this turn's reversal."""
        if self.finished() or not self.stabilizer_ready:
            return False
        self.stabilizer_ready = False
        self.stabilized = True
        return True

    def fire(self, key):
        """Play one burn. A missing ID returns None and costs nothing."""
        node, path = self.tree.search(key)
        if node is None or self.finished():
            return None
        steps = self.actual_steps(key)
        result = {
            "burn": self.burn, "key": key, "stored": node.data,
            "steps": steps, "reversed": key == self.reversed_id(),
            "from": self.bay, "to": (self.bay + steps) % BAYS,
            "path": path,
        }
        self.bay = result["to"]
        result["case"] = self.tree.delete(key)
        result["tree_after_delete"] = self.tree.copy()
        result["inserted"] = None
        if self.burn == 1 and self.tree.insert(*NEW_THRUSTER):
            result["inserted"] = NEW_THRUSTER[0]
        self.history.append(result)
        self.burn += 1
        self.stabilized = False
        return result

    # --------------------------------------------------------- outcome
    def finished(self):
        return self.burn > MAX_BURNS

    def won(self):
        return self.finished() and self.bay == DOCK

    def score(self):
        if not self.won():
            return 0
        bonus = STABILIZER_POINTS if self.stabilizer_ready else 0
        return DOCK_POINTS + bonus
