

class Node:
    def __init__(self, key, data):
        self.key = key        # thruster ID
        self.data = data      # signed step count
        self.left = None
        self.right = None


class BST:
    def __init__(self, records=()):
        self.root = None
        for key, data in records:
            self.insert(key, data)

    # ---------------------------------------------------------- search
    def search(self, key):
        """Return (node, path). node is None when the key is missing.

        path holds every key that was compared. Cost: O(height).
        """
        path = []
        node = self.root
        while node is not None:
            path.append(node.key)
            if key == node.key:
                return node, path
            node = node.left if key < node.key else node.right
        return None, path

    # ---------------------------------------------------------- insert
    def insert(self, key, data):
        """Add a record as a new leaf. Return False for a duplicate."""
        if self.root is None:
            self.root = Node(key, data)
            return True
        node = self.root
        while True:
            if key == node.key:
                return False              # keep the old record unchanged
            if key < node.key:
                if node.left is None:
                    node.left = Node(key, data)
                    return True
                node = node.left
            else:
                if node.right is None:
                    node.right = Node(key, data)
                    return True
                node = node.right

    # ---------------------------------------------------------- delete
    def delete(self, key):
        """Remove a key. Return which case was used, or None if missing."""
        node, _ = self.search(key)
        if node is None:
            return None
        if node.left is not None and node.right is not None:
            case = "two children"
        elif node.left is not None or node.right is not None:
            case = "one child"
        else:
            case = "leaf"
        self.root = self._delete(self.root, key)
        return case

    def _delete(self, node, key):
        """Delete key below node and return the new top of this subtree."""
        if key < node.key:
            node.left = self._delete(node.left, key)
        elif key > node.key:
            node.right = self._delete(node.right, key)
        else:
            # Leaf or one child: the child (or None) takes this place.
            if node.left is None:
                return node.right
            if node.right is None:
                return node.left
            # Two children: copy the inorder successor here, then remove
            # the successor's old node from the right subtree.
            successor = node.right
            while successor.left is not None:
                successor = successor.left
            node.key, node.data = successor.key, successor.data
            node.right = self._delete(node.right, successor.key)
        return node

    # ------------------------------------------------------ traversals
    def preorder(self):
        return self._pre(self.root, [])

    def _pre(self, node, out):            # root, left, right
        if node is not None:
            out.append(node.key)
            self._pre(node.left, out)
            self._pre(node.right, out)
        return out

    def inorder(self):
        return self._in(self.root, [])

    def _in(self, node, out):             # left, root, right
        if node is not None:
            self._in(node.left, out)
            out.append(node.key)
            self._in(node.right, out)
        return out

    def postorder(self):
        return self._post(self.root, [])

    def _post(self, node, out):           # left, right, root
        if node is not None:
            self._post(node.left, out)
            self._post(node.right, out)
            out.append(node.key)
        return out

    def level_order(self):
        """Breadth-first search with a first-in, first-out queue."""
        out = []
        queue = [self.root] if self.root is not None else []
        while queue:
            node = queue.pop(0)
            out.append(node.key)
            if node.left is not None:
                queue.append(node.left)
            if node.right is not None:
                queue.append(node.right)
        return out

    # ----------------------------------------------------- tree report
    def minimum(self):
        node = self.root
        while node is not None and node.left is not None:
            node = node.left
        return None if node is None else node.key

    def maximum(self):
        node = self.root
        while node is not None and node.right is not None:
            node = node.right
        return None if node is None else node.key

    def height(self):
        return height(self.root)

    def root_balance(self):
        return balance(self.root)

    def copy(self):
        """Return a separate tree with the same shape and data."""
        other = BST()
        other.root = _copy(self.root)
        return other


def _copy(node):
    if node is None:
        return None
    new = Node(node.key, node.data)
    new.left = _copy(node.left)
    new.right = _copy(node.right)
    return new


def height(node):
    """Count edges: a leaf is 0 and an empty tree is -1."""
    if node is None:
        return -1
    return 1 + max(height(node.left), height(node.right))


def balance(node):
    """Left subtree height minus right subtree height."""
    if node is None:
        return 0
    return height(node.left) - height(node.right)


# ---------------------------------------------------------------- AVL
# The game leaves balancing off. The Tree Lab uses these functions.

def rotate_right(node):
    """The left child moves up and node becomes its right child."""
    top = node.left
    node.left = top.right
    top.right = node
    return top


def rotate_left(node):
    """The right child moves up and node becomes its left child."""
    top = node.right
    node.right = top.left
    top.left = node
    return top


def find_imbalance(node):
    """Return the lowest node whose balance factor is outside -1..1."""
    if node is None:
        return None
    return (find_imbalance(node.left) or find_imbalance(node.right)
            or (node if abs(balance(node)) > 1 else None))


def avl_repair(tree):
    """Rotate until every balance factor is -1, 0 or 1.

    Return a list of (message, copy of the tree) with one entry per
    rotation, so the Tree Lab can show each step. Keys and data stay the same.
    """
    steps = []
    bad = find_imbalance(tree.root)
    while bad is not None:
        if balance(bad) > 1:                      # left side is too tall
            if balance(bad.left) < 0:             # LR: turn the child first
                child = bad.left
                bad.left = rotate_left(child)
                steps.append((f"LR case at {bad.key}: rotate left at "
                              f"{child.key}", tree.copy()))
            new_top, name = rotate_right(bad), "right"
        else:                                     # right side is too tall
            if balance(bad.right) > 0:            # RL: turn the child first
                child = bad.right
                bad.right = rotate_right(child)
                steps.append((f"RL case at {bad.key}: rotate right at "
                              f"{child.key}", tree.copy()))
            new_top, name = rotate_left(bad), "left"
        tree.root = _replace(tree.root, bad, new_top)
        steps.append((f"Rotate {name} at {bad.key}: {new_top.key} moves up",
                      tree.copy()))
        bad = find_imbalance(tree.root)
    return steps


def _replace(node, old, new):
    """Point the parent of old at new. Return the root."""
    if node is old:
        return new
    if old.key < node.key:
        node.left = _replace(node.left, old, new)
    else:
        node.right = _replace(node.right, old, new)
    return node
