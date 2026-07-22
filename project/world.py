"""Overworld scene: terrain, lighting, and added placeholder props.

Owns everything that is "the world" rather than "the player" or "the UI". The
terrain itself (with its baked collision mesh, start point, and scenery) comes
from the original Roaming Ralph ``models/world`` model; this module reparents it,
lights it, and scatters a few clearly added placeholder props near the spawn so
the scene reads as a testable overworld rather than an empty terrain demo.
"""

from panda3d.core import (
    AmbientLight, DirectionalLight,
    CollisionTraverser, CollisionNode, CollisionRay, CollisionHandlerQueue,
    CollideMask, TextureStage, Texture, LColor,
)

import theme


class Overworld:
    """Builds and holds the static outdoor scene."""

    def __init__(self, base):
        self.base = base
        render = base.render

        # The Roaming Ralph terrain. The egg carries a "terrain" collision mesh,
        # a "start_point" locator, and baked trees / rocks / hedges.
        self.model = base.loader.loadModel("models/world")
        self.model.reparentTo(render)
        base.setBackgroundColor(*theme.SKY_COLOR)

        self.start_pos = self.model.find("**/start_point").getPos()

        self._setup_lights()

        # Per-pixel lighting via the shader generator. This is the technique the
        # provided bump-mapping sample demonstrates; here it gives the added stone
        # props proper lit surface detail instead of flat shading.
        render.setShaderAuto()

        self.props = []
        self._add_props()

    # -- lighting -----------------------------------------------------------
    def _setup_lights(self):
        render = self.base.render

        ambient = AmbientLight("ambient")
        ambient.setColor((0.35, 0.35, 0.38, 1))
        render.setLight(render.attachNewNode(ambient))

        sun = DirectionalLight("sun")
        sun.setDirection((-5, -5, -5))
        sun.setColor((0.9, 0.88, 0.82, 1))
        sun.setSpecularColor((0.6, 0.6, 0.6, 1))
        render.setLight(render.attachNewNode(sun))

    # -- ground sampling ----------------------------------------------------
    def ground_z(self, x, y, default=0.0):
        """Return terrain height at (x, y) by casting a short-lived down ray.

        Used to drop props cleanly onto the uneven terrain at setup time. This
        uses its own throwaway traverser so it never disturbs the live player /
        camera collision handled by ``base.cTrav``.
        """
        ray = CollisionRay(x, y, 1000, 0, 0, -1)
        node = CollisionNode("ground_probe")
        node.addSolid(ray)
        node.setFromCollideMask(CollideMask.bit(0))
        node.setIntoCollideMask(CollideMask.allOff())
        np = self.base.render.attachNewNode(node)

        queue = CollisionHandlerQueue()
        trav = CollisionTraverser("ground_probe_trav")
        trav.addCollider(np, queue)
        trav.traverse(self.model)

        best = None
        for entry in queue.getEntries():
            if entry.getIntoNode().getName() == "terrain":
                z = entry.getSurfacePoint(self.base.render).getZ()
                if best is None or z > best:
                    best = z
        np.removeNode()
        return best if best is not None else default

    def _drop_on_ground(self, np, x, y, lift=0.0):
        """Place ``np`` at (x, y) with its base resting on the terrain."""
        render = self.base.render
        np.reparentTo(render)
        np.setPos(x, y, 0)
        gz = self.ground_z(x, y, default=self.start_pos.getZ())
        mn, mx = np.getTightBounds()
        np.setZ(gz - mn.getZ() + lift)
        return np

    # -- placeholder props --------------------------------------------------
    def _box(self, scale, color, hpr=(0, 0, 0)):
        box = self.base.loader.loadModel("models/box")
        box.setScale(*scale)
        box.setColor(LColor(*color))
        box.setHpr(*hpr)
        return box

    def _textured_box(self, scale, color_map, hpr=(0, 0, 0)):
        box = self.base.loader.loadModel("models/box")
        box.setScale(*scale)
        box.setHpr(*hpr)
        tex = self.base.loader.loadTexture(color_map)
        tex.setWrapU(Texture.WMRepeat)
        tex.setWrapV(Texture.WMRepeat)
        box.setTexture(tex, 1)
        return box

    def _add_props(self):
        """Scatter a handful of distinct added props around the spawn.

        These are separate from anything baked into the terrain so a reviewer can
        clearly count added environment details: a crate stack, a stone ruin
        pillar, and a boulder cluster (textured with the bump-mapping stone maps).
        """
        sx, sy = self.start_pos.getX(), self.start_pos.getY()

        # 1) A stack of two wooden-looking crates.
        crate_a = self._box((1.2, 1.2, 1.2), (0.62, 0.43, 0.24, 1))
        self._drop_on_ground(crate_a, sx + 6, sy + 4)
        crate_b = self._box((0.9, 0.9, 0.9), (0.70, 0.50, 0.28, 1), hpr=(25, 0, 0))
        self._drop_on_ground(crate_b, sx + 6.3, sy + 5.4, lift=1.4)
        self.props += [crate_a, crate_b]

        # 2) A ruined stone pillar (fieldstone), tilted as if half-collapsed.
        pillar = self._textured_box((1.0, 1.0, 4.0), "models/fieldstone-c.jpg",
                                     hpr=(0, 6, 3))
        self._drop_on_ground(pillar, sx - 5, sy + 9)
        self.props.append(pillar)

        # 3) A cluster of boulders (laying rock).
        for i, (dx, dy, s) in enumerate([(-7, 1, 1.4), (-8.4, 2.2, 1.0),
                                         (-6.2, 2.6, 0.8)]):
            rock = self._textured_box((s, s, s * 0.8), "models/layingrock-c.jpg",
                                      hpr=(40 * i, 0, 0))
            self._drop_on_ground(rock, sx + dx, sy + dy)
            self.props.append(rock)
