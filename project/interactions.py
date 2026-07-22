"""Interactive world elements.

A small, extensible interaction layer so the overworld can demonstrate that it
supports future gameplay systems. Right now it provides one signpost the player
can walk up to: when Ralph is in range the GUI shows a short prompt, and pressing
the interact key shows the sign's full message. New interactables (NPCs, markers,
pickups) just need a NodePath, a radius, a prompt, and a message.
"""

from panda3d.core import LColor


class Interactable:
    """A point of interest with a proximity radius, a prompt, and a message."""

    def __init__(self, name, node, radius, prompt, message):
        self.name = name
        self.node = node
        self.radius = radius
        self.prompt = prompt
        self.message = message

    def distance_to(self, pos, render):
        here = self.node.getPos(render)
        dx = here.getX() - pos.getX()
        dy = here.getY() - pos.getY()
        return (dx * dx + dy * dy) ** 0.5


class InteractionManager:
    """Tracks which interactable (if any) the player is currently near."""

    def __init__(self, base):
        self.base = base
        self.items = []
        self.active = None

    def add(self, item):
        self.items.append(item)
        return item

    def update(self, player_pos):
        """Return the nearest in-range interactable, or None."""
        self.active = None
        best = None
        for item in self.items:
            d = item.distance_to(player_pos, self.base.render)
            if d <= item.radius and (best is None or d < best):
                best = d
                self.active = item
        return self.active

    def interact(self):
        """Return the active item's message, or None if nothing is in range."""
        return self.active.message if self.active else None


def make_signpost(base, x, y, ground_z, heading=0.0):
    """Build a simple signpost (post + board + painted face) at (x, y).

    Returns the signpost NodePath. The visible message itself is delivered through
    the GUI on approach / interact, so the board only needs to read as a sign.
    """
    sign = base.render.attachNewNode("signpost")

    post = base.loader.loadModel("models/box")
    post.setScale(0.18, 0.18, 2.2)
    post.setColor(LColor(0.45, 0.30, 0.16, 1))
    post.reparentTo(sign)

    board = base.loader.loadModel("models/box")
    board.setScale(1.6, 0.16, 0.9)
    board.setColor(LColor(0.78, 0.62, 0.34, 1))
    board.setPos(-0.7, 0, 1.6)
    board.reparentTo(sign)

    # A darker trim along the bottom of the board so the prop reads as a sign.
    trim = base.loader.loadModel("models/box")
    trim.setScale(1.6, 0.18, 0.12)
    trim.setColor(LColor(0.45, 0.30, 0.16, 1))
    trim.setPos(-0.7, -0.01, 1.6)
    trim.reparentTo(sign)

    sign.setPos(x, y, ground_z)
    sign.setH(heading)
    return sign
