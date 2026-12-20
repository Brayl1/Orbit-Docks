"""Run from the project folder: python -m unittest discover tests"""

import sys
import unittest
from itertools import permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bst import BST, avl_repair, find_imbalance
from orbit_logic import OrbitGame, START_THRUSTERS, parse_id

KEYS = [40, 30, 50, 25, 35, 45, 60]


def make():
    return BST((k, k * 10) for k in KEYS)


class Page4Checks(unittest.TestCase):
    def test_orders_search_and_report(self):
        t = make()
        self.assertEqual(t.preorder(), [40, 30, 25, 35, 50, 45, 60])
        self.assertEqual(t.inorder(), [25, 30, 35, 40, 45, 50, 60])
        self.assertEqual(t.postorder(), [25, 35, 30, 45, 60, 50, 40])
        self.assertEqual(t.level_order(), KEYS)
        self.assertEqual(t.search(45)[1], [40, 50, 45])
        node, path = t.search(47)
        self.assertIsNone(node)
        self.assertEqual(path, [40, 50, 45])
        self.assertEqual((t.minimum(), t.maximum(), t.height(),
                          t.root_balance()), (25, 60, 2, 0))

    def test_six_steps(self):
        t = make()
        self.assertTrue(t.insert(47, 470))
        self.assertEqual(t.search(45)[0].right.key, 47)
        self.assertEqual(t.height(), 3)
        self.assertFalse(t.insert(47, 999))
        self.assertEqual(len(t.inorder()), 8)
        self.assertEqual(t.delete(25), "leaf")
        self.assertIsNone(t.search(30)[0].left)
        self.assertEqual(t.delete(30), "one child")
        self.assertEqual(t.root.left.key, 35)
        self.assertEqual(t.delete(40), "two children")
        self.assertEqual(t.root.key, 45)
        self.assertEqual(t.root.right.left.key, 47)
        self.assertEqual(t.inorder(), [35, 45, 47, 50, 60])
        for k in t.inorder():
            self.assertEqual(t.search(k)[0].data, k * 10)

    def test_empty_tree(self):
        t = BST()
        self.assertEqual(t.height(), -1)
        self.assertEqual(t.level_order(), [])
        self.assertIsNone(t.delete(1))


class AvlChecks(unittest.TestCase):
    def test_right_left_repair(self):
        t = make()
        t.insert(47, 470)
        t.delete(25)
        t.delete(30)
        before = t.inorder()
        self.assertEqual(t.root_balance(), -2)
        steps = avl_repair(t)
        self.assertEqual(len(steps), 2)
        self.assertIn("RL case at 40", steps[0][0])
        self.assertEqual(t.level_order(), [45, 40, 50, 35, 47, 60])
        self.assertEqual(avl_repair(t), [])
        self.assertEqual(t.inorder(), before)
        self.assertEqual(t.root.key, 45)

    def test_every_insert_order_can_be_repaired(self):
        for order in permutations(range(1, 8)):
            t = BST((k, k) for k in order)
            avl_repair(t)
            self.assertIsNone(find_imbalance(t.root))
            self.assertEqual(t.inorder(), [1, 2, 3, 4, 5, 6, 7])


class GameChecks(unittest.TestCase):
    def play(self, *keys):
        g = OrbitGame()
        for k in keys:
            self.assertIsNotNone(g.fire(k))
        return g

    def test_teacher_example(self):
        g = self.play(25)
        self.assertEqual(g.bay, 3)
        self.assertEqual(g.reversed_id(), 35)
        self.assertEqual(g.predict(35), 2)
        self.assertEqual(g.tree.search(35)[0].data, 1)

    def test_win_loss_and_replay(self):
        g = self.play(25, 30, 40, 47)
        self.assertEqual([h["case"] for h in g.history],
                         ["leaf", "one child", "two children", "leaf"])
        self.assertTrue(g.won())
        self.assertEqual(g.score(), 150)
        self.assertFalse(self.play(40, 30, 50, 60).won())
        g.reset()
        self.assertEqual((g.bay, g.burn, g.history), (0, 1, []))
        self.assertEqual(g.tree.level_order(), KEYS)

    def test_missing_id_is_free(self):
        g = self.play(25)
        self.assertIsNone(g.fire(25))
        self.assertIsNone(g.fire(99))
        self.assertEqual((g.burn, g.bay), (2, 3))

    def test_invalid_text(self):
        for text in ("", "  ", "abc", "-5", "4.5"):
            self.assertIsNone(parse_id(text)[0])
        self.assertEqual(parse_id(" 45 "), (45, None))

    def test_stabilizer_works_once_for_one_turn(self):
        g = OrbitGame()
        self.assertTrue(g.use_stabilizer())
        self.assertEqual(g.actual_steps(25), -3)
        self.assertFalse(g.use_stabilizer())
        g.fire(25)
        self.assertEqual(g.reversed_id(), 35)


if __name__ == "__main__":
    unittest.main()
