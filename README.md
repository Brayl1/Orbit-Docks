# Orbit Dock

**CS213 Data Structures and Algorithms – Final Lab Exam, Group 3**

A graphical pixel-art game in Python and Tkinter where every move is a
**binary search tree** operation. Your ship rides an orbit of 8 bays and must
dock at bay 6 after exactly 4 thruster burns. The thrusters live in a BST:
you search it to find one, fire it, and the tree deletes it.

![Title screen](screenshots/01_title.png)

---

## Members and roles

| Member | Role |
|---|---|
| _(name)_ | Game producer / team leader |
| _(name)_ | Lead game programmer |
| _(name)_ | Gameplay and logic programmer |
| _(name)_ | Game designer and writer |
| _(name)_ | QA tester and documentation lead |

Who did what, with evidence, is in [contributions.md](contributions.md).

---

## Setup and launch

The game uses only the Python standard library. No installs and no internet are
needed.

1. Install **Python 3** with Tkinter (the normal Windows and macOS installers
   include it). Tested with Python 3.14.
2. Download or clone this repository:
   ```
   git clone https://github.com/Brayl1/Orbit-Docks.git
   cd Orbit-Docks
   ```
3. Start the game:
   ```
   python game.py
   ```
   On Windows you can also use `py game.py`.

On the first run, `sound.py` builds the sound effects into `assets/sounds/`.
That takes under a second.

Run the tests:

```
python -m unittest discover tests
```

Rebuilding the pixel art is optional and is the only step that needs a library
(Pillow): `pip install pillow`, then `python tools/make_sprites.py`.

---

## Goal

- The orbit has 8 bays, numbered **0 to 7**. The ship starts at **bay 0**.
- Each burn fires one thruster. A thruster stores a **signed step count**:
  `+` moves clockwise, `−` moves backward, and the ring wraps around:
  `bay = (bay + steps) % 8`.
- **Win:** be at **bay 6** after **exactly 4 burns**.
- **Lose:** be at any other bay after 4 burns.

## Controls

| Control | What it does |
|---|---|
| Type an ID, or click a pod in the tree | Selects a thruster. The orbit shows where it would take you. |
| **FIRE** or Enter | Searches the tree for the ID, fires it, then deletes it |
| **SCAN** | Shows the search path for the ID without firing. Free. |
| **STABILIZER** | Cancels this turn's reversal. Once per game. |
| **HELP** or F1 | Shows the rules |
| F2 or the SOUND label | Turns sound on or off |
| Esc | Closes help, or leaves the Tree Lab |
| Hover over a pod | Shows whether it is the root, a parent or a leaf, its depth and subtree height |

A blank, non-numeric, missing or already-used ID shows a message and costs
nothing: no burn, no points, no move.

## Scoring

| Result | Points |
|---|---|
| Docked at bay 6 | 100 |
| Stabilizer never used | +50 |
| Not docked after 4 burns | 0 |

The end screen lists every burn (ID, steps, bays, delete case), the score and
the thrusters left. **REPLAY** restores the starting tree and resets everything.

---

## How the tree runs the game

### The tree

Each node is one thruster: **key = thruster ID**, **data = signed steps**,
plus `left` and `right` links (`None` when empty). The game keeps a reference
to the root. The starting thrusters are inserted in this order:

```
40:+2, 30:-1, 50:+3, 25:-3, 35:+1, 45:-2, 60:+4
```

```
            40 (+2)
          /        \
     30 (-1)       50 (+3)
     /    \        /    \
 25 (-3) 35 (+1) 45 (-2) 60 (+4)
```

### Tree operations used during play

| Operation | Where it happens in the game |
|---|---|
| **Search** | Every FIRE and SCAN. The path lights up node by node (for example `40 > 30 > 25`) and stops at a match or an empty link. A missing ID costs nothing. |
| **Insert** | After burn 1, a new thruster **47:+2** joins the tree. Duplicates are rejected without changing the record. |
| **Delete** | A fired thruster is deleted. All 3 cases are handled and named on screen: **leaf**, **one child**, and **two children** (the node is replaced by its inorder successor, the smallest key in the right subtree, and the old copy of the successor is removed). |
| **Traversals** | Preorder, inorder, postorder (recursive) and level order (FIFO queue) are shown live under the tree. |
| **Report** | Minimum (follow left links), maximum (follow right links), height (counted in edges; a leaf is 0 and an empty tree is −1) and the root's balance factor. |

The game never replaces these with a second list, a dictionary keyed by ID or
`sorted()`. Every lookup walks the child links.

### Traversal rule: the reversed thruster

Before every burn the game runs a **postorder** traversal. The **first
thruster in postorder is reversed for that turn only**: `−3` acts as `+3`,
`+1` acts as `−1`. It is marked **REV** in red before you choose, and the
message bar explains it (for example `REVERSED: 25 -3 > +3`). The stored value
in the tree never changes.

Since every delete and insert changes the tree, the postorder changes too.
Each turn you have to read the traversal again to see which thruster is a trap
and which one is a shortcut.

### Example winning route

This route uses every delete case:

| Burn | Reversed this turn | Fire | Steps | Bays | Delete case |
|---|---|---|---|---|---|
| 1 | 25 | 25 | −3 → **+3** | 0 → 3 | leaf |
| – | | | | | 47:+2 is inserted |
| 2 | 35 | 30 | −1 | 3 → 2 | one child |
| 3 | 35 | 40 | +2 | 2 → 4 | two children (45 becomes root) |
| 4 | 35 | 47 | +2 | 4 → 6 | leaf. **Docked!** |

After burn 2, the root's balance factor is −2. The Tree Lab uses that tree to
show a right-left AVL repair.

---

## Three gameplay changes

1. **New record: thruster 47:+2.** It is inserted into the same tree after
   burn 1 and can be fired like any other thruster.
2. **Traversal rule: the reversed thruster.** The first thruster in postorder
   is reversed each turn, recomputed before every burn.
3. **Original idea: the Stabilizer.** Once per game, it cancels this turn's
   reversal. Keeping it unused until you dock earns **+50 points**. It is a
   risk-or-reward choice: save it for points, or spend it to fix a bad turn.

---

## Tree Lab

A separate screen for testing the BST on its own (reached from the title
screen):

- Insert (`ID` or `ID:STEPS`), delete and search any ID, with the same
  animations as the game.
- Runs the **six checks from page 4** of the exam one step at a time.
- **AVL repair:** finds the lowest unbalanced node, names a double-rotation
  case (LR or RL) when there is one, and shows each rotation one at a time, with the inorder before and after
  to prove the order did not change.

Balancing is **off** in the main game on purpose: rotations would change the
postorder, and postorder decides which thruster is reversed.

---

## Screenshots

| | |
|---|---|
| Game start: the starting tree, with 25 reversed | After burn 3: 40 deleted (two children), 45 is the new root |
| ![Start](screenshots/03_game_start.png) | ![After burn 3](screenshots/06_after_burn3.png) |
| Mid-flight, with 47 inserted | Pod tooltip: root, parent, leaf, depth |
| ![Mid-flight](screenshots/04_midflight.png) | ![Tooltip](screenshots/05_tooltip.png) |
| Win | Loss |
| ![Win](screenshots/07_end_win.png) | ![Loss](screenshots/12_end_loss.png) |
| Tree Lab: AVL repair | Help screen |
| ![AVL](screenshots/11_lab_avl.png) | ![Help](screenshots/09_help.png) |

---

## How it was made

- **Language and window:** Python 3 with **Tkinter**. The whole game is one
  1200 × 630 Canvas redrawn about 25 times a second from the game state.
  Buttons and tree pods are painted on the canvas, with click areas checked
  by position.
- **Separation of logic and drawing:**
  - `bst.py` – the tree: `Node`, `BST` (search with path, insert, delete with 3
    cases, 4 traversals, min, max, height, balance factor, copy) and AVL repair.
  - `orbit_logic.py` – the game rules (`OrbitGame`), with no drawing code. It
    asks the tree which thruster is reversed, fires, deletes, inserts 47 and
    scores.
  - `game.py` – the window: title, game, end screen, help and Tree Lab. It only
    draws the state and animates it.
- **Animations** are Python generators: each `yield` is one frame. A burn plays
  the search path node by node, the ship moving bay by bay, the deleted pod
  exploding, nodes sliding to their new places and 47 being inserted.
- **Pixel art** is drawn by code, pixel by pixel, in `tools/make_sprites.py`
  (Pillow) and saved as PNG sprite sheets in `assets/`: the ship (16 headings),
  bays, tree pods, explosions, the pilot character in 6 hair colours, the fox
  mascot, dragons and the dragon-world background. The game cuts and scales the
  sheets with Tkinter, so Pillow is not needed to play.
- **Text** is drawn as pixel sprites from `pixelfont.py`.
- **Sound effects** are synthesized with the standard library (`wave`,
  `struct`, `math`) in `sound.py`: retro beeps, thrusts, explosions and win/lose
  jingles. They play through `winsound` on Windows.
- **Effects:** particles, screen shake, flashes, score pop-ups, anime-style
  cut-ins for reversed thrusters, a route preview, confetti and a score
  count-up.

## Project files

```
game.py            the game window (run this)
bst.py             binary search tree and AVL repair
orbit_logic.py     game rules, no drawing
pixelfont.py       pixel text
sound.py           sound effect generator and player
kaiven.py          transformation-form rules (tested, not used in the game yet)
assets/            sprite sheets and sounds/
tools/make_sprites.py   draws every sprite sheet
tests/             unit tests
screenshots/       game and repository screenshots
```

## Testing

`python -m unittest discover tests` covers:

- the four traversals, search paths, min, max, height and root BF for the page 4 tree
- the six steps from page 4 (insert 47, delete 25, 30 and 40, final inorder)
- the empty tree (height −1)
- AVL repair: the right-left case, and every insert order of 7 keys ends balanced with the same inorder
- the teacher's example: fire 25 → bay 3, next reversed is 35, and 35 leads to bay 2
- win, loss and replay
- missing IDs and invalid text cost nothing
- the Stabilizer works once, for one turn

The game was also played through in the real window. These were checked: blank
name rejected, invalid, missing and used IDs free, the winning route (150
points), a loss (0 points), replay reset, the page 4 steps and the AVL repair.
