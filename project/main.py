#!/usr/bin/env python
"""Roaming Ralph - Overworld Framework.

Entry point. Run with:  python main.py

This is an organized, extensible third-person overworld built on the Panda3D
Roaming Ralph demo. The runner here only wires the pieces together and owns the
per-frame update order; each responsibility lives in its own module:

    world.py        the overworld scene (terrain, lighting, props)
    player.py       the controllable Ralph character (WASD, animation, ground)
    camera_rig.py   the mouse-driven third-person orbit camera
    interactions.py interactive world elements (the signpost)
    gui.py          the 2D overlay (title, controls, player info, banner)
    theme.py        shared tuning constants
"""

from panda3d.core import loadPrcFileData

import theme

loadPrcFileData("", "window-title {}\n".format(theme.APP_TITLE))
loadPrcFileData("", "win-size {} {}\n".format(*theme.WINDOW_SIZE))

from panda3d.core import CollisionTraverser, ClockObject, WindowProperties
from direct.showbase.ShowBase import ShowBase

from world import Overworld
from player import Player
from camera_rig import ThirdPersonCamera
from gui import OverworldGUI
from interactions import InteractionManager, Interactable, make_signpost


class RoamingRalphApp(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)

        if hasattr(self.win, "requestProperties"):
            props = WindowProperties()
            props.setTitle(theme.APP_TITLE)
            self.win.requestProperties(props)
        self.camLens.setFov(55)
        # A nearer near-plane widens the margin before terrain on a steep rise can
        # clip into the camera (the default 1.0 pops more readily on hills).
        self.camLens.setNear(0.3)
        self.clock = ClockObject.getGlobalClock()

        # Collision traverser shared by the player and camera ground rays.
        self.cTrav = CollisionTraverser("main")

        # Build the world, then the character, camera, GUI, and interactions.
        self.world = Overworld(self)
        self.player = Player(self, self.world.start_pos)
        self.cam_rig = ThirdPersonCamera(self, self.player.floater)
        self.gui = OverworldGUI(self, player_name=self.player.name)
        self.interactions = self._build_interactions()

        self.key_map = {"forward": 0, "backward": 0, "left": 0, "right": 0}
        self._read_signs = set()
        self._bind_input()

        self.taskMgr.add(self.update, "overworld-update")

    # -- setup --------------------------------------------------------------
    def _build_interactions(self):
        manager = InteractionManager(self)
        sx, sy = self.world.start_pos.getX(), self.world.start_pos.getY()
        sign_x, sign_y = sx + 1.5, sy + 7.0
        gz = self.world.ground_z(sign_x, sign_y, default=self.world.start_pos.getZ())
        sign = make_signpost(self, sign_x, sign_y, gz, heading=200)
        manager.add(Interactable(
            name="signpost", node=sign, radius=6.0,
            prompt="Signpost nearby  -  press E to read",
            message="Signpost: Welcome to the overworld. Your adventure starts here."))
        return manager

    def _bind_input(self):
        bindings = {
            "w": ("forward", 1), "w-up": ("forward", 0),
            "s": ("backward", 1), "s-up": ("backward", 0),
            "a": ("left", 1), "a-up": ("left", 0),
            "d": ("right", 1), "d-up": ("right", 0),
        }
        for event, (key, value) in bindings.items():
            self.accept(event, self._set_key, [key, value])
        self.accept("e", self._interact)
        self.accept("escape", self.userExit)

    def _set_key(self, key, value):
        self.key_map[key] = value

    def _interact(self):
        active = self.interactions.active
        message = self.interactions.interact()
        if message:
            self.gui.show_message(message)
            if active and active.name not in self._read_signs:
                self._read_signs.add(active.name)
                self.gui.set_counter(len(self._read_signs))

    # -- per-frame loop -----------------------------------------------------
    def update(self, task):
        dt = self.clock.getDt()
        self.player.update(dt, self.key_map, self.cam_rig.heading)
        self.cam_rig.update(dt)
        active = self.interactions.update(self.player.position)
        self.gui.set_interaction_prompt(active.prompt if active else None)
        self.gui.set_player_info(state=self.player.state, pos=self.player.position,
                                 hp=self.player.hp, hp_max=self.player.hp_max)
        return task.cont


if __name__ == "__main__":
    RoamingRalphApp().run()
