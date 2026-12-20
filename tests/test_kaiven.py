"""KAIVEN checks. Run from the project folder: python -m unittest discover tests"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kaiven import FORMS, Kaiven, COST
from orbit_logic import OrbitGame


def burn(game, power, key):
    result = game.fire(key)
    power.after_burn(result)
    return result


class KaivenChecks(unittest.TestCase):
    def test_demo_route_with_two_forms(self):
        g, k = OrbitGame(), Kaiven()
        self.assertIsNotNone(k.transform(1))           # nothing earned yet
        burn(g, k, 25)                                  # reversed: hull hit
        self.assertEqual((k.ki, k.earned, k.hull), (40, 40, 70))
        self.assertIsNone(k.transform(2))               # VOLT SURGE
        self.assertEqual(k.ki, 40 - FORMS[2][COST])
        self.assertIsNotNone(k.transform(1))            # one form per burn
        burn(g, k, 30)
        self.assertEqual(k.form, 0)                     # form lasted one burn
        self.assertIn("COOLING", k.transform(1))
        burn(g, k, 40)
        self.assertEqual(k.earned, 95)
        self.assertIsNone(k.transform(5))               # SOLAR ZENITH
        burn(g, k, 47)
        self.assertTrue(g.won())
        self.assertEqual(g.bay, 6)                      # rules unchanged
        self.assertEqual(k.power, 30 + 14 + 20 + 40)
        self.assertEqual(k.bonus(True), round(104 * 70 / 100))
        self.assertEqual(k.bonus(False), 0)
        self.assertEqual(k.best, 5)

    def test_aura_absorbs_reverse_damage(self):
        g, k = OrbitGame(), Kaiven()
        k.earned, k.ki = 20, 10
        self.assertIsNone(k.transform(1))               # JADE FLARE
        burn(g, k, 25)                                  # 25 is reversed
        self.assertEqual(k.hull, 100 - round(30 * .8))

    def test_ki_is_capped_and_reset(self):
        k = Kaiven()
        k.ki, k.earned = 95, 200
        k.after_burn({"path": [1, 2, 3], "case": "two children",
                      "inserted": 47, "reversed": False, "steps": 1})
        self.assertEqual(k.ki, 100)
        k.reset()
        self.assertEqual((k.ki, k.earned, k.hull, k.power, k.form),
                         (0, 0, 100, 0, 0))

    def test_missing_id_changes_nothing(self):
        g, k = OrbitGame(), Kaiven()
        self.assertIsNone(g.fire(99))                   # no result, no call
        self.assertEqual((k.ki, k.hull, k.power), (0, 100, 0))


if __name__ == "__main__":
    unittest.main()
