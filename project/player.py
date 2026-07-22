"""The player character: a reusable wrapper around the Ralph actor.

Keeps all character concerns in one class so future gameplay can add more
characters or behaviours without touching the runner. Responsible for:
  - loading the Ralph ``Actor`` and its walk / run animations,
  - camera-relative WASD movement and turning to face travel,
  - sticking to the uneven terrain via a downward collision ray,
  - pushing out of obstacles (trees, rocks, hedges, walls) via a pusher,
  - exposing a readable name / movement-state / position for the GUI.
"""

import math

from panda3d.core import (
    PandaNode, NodePath, LVector3,
    CollisionNode, CollisionSphere, CollisionRay, CollisionHandlerQueue,
    CollisionHandlerPusher, CollideMask,
)
from direct.actor.Actor import Actor

import theme


class Player:
    """A controllable third-person character on the overworld terrain."""

    def __init__(self, base, start_pos):
        self.base = base
        self.name = theme.PLAYER_NAME
        self.state = "Idle"
        self.hp = 100
        self.hp_max = 100

        # The visible character.
        self.actor = Actor("models/ralph",
                            {"run": "models/ralph-run",
                             "walk": "models/ralph-walk"})
        self.actor.reparentTo(base.render)
        self.actor.setScale(theme.PLAYER_SCALE)
        self.actor.setPos(start_pos + (0, 0, theme.PLAYER_SPAWN_LIFT))
        self.actor.pose("walk", 5)

        # A target node a couple of units above Ralph for the camera to look at.
        self.floater = NodePath(PandaNode("cam_target"))
        self.floater.reparentTo(self.actor)
        self.floater.setZ(2.0)

        self._setup_collision()

    # -- collision ----------------------------------------------------------
    def _setup_collision(self):
        base = self.base

        # The Roaming Ralph world.egg gives its terrain / walls / hedges an INTO
        # collide mask that spans bit 0, so the body pusher and ground ray below
        # use CollideMask.bit(0) as their FROM mask to match it. If world.egg is
        # ever re-exported with a different INTO mask, set the terrain INTO mask
        # back to bit(0) (or update these FROM masks) to keep ground-follow and
        # push-out working.

        # Body spheres: Ralph is a "from" object pushed out of obstacles.
        body = CollisionNode("ralph_body")
        body.addSolid(CollisionSphere(0, 0, 2, 1.5))
        body.addSolid(CollisionSphere(0, -0.25, 4, 1.5))
        body.setFromCollideMask(CollideMask.bit(0))
        body.setIntoCollideMask(CollideMask.allOff())
        self.body_np = self.actor.attachNewNode(body)

        self.pusher = CollisionHandlerPusher()
        self.pusher.horizontal = True
        self.pusher.addCollider(self.body_np, self.actor)
        base.cTrav.addCollider(self.body_np, self.pusher)

        # Down ray used to read the terrain height under Ralph.
        ground = CollisionNode("ralph_ground_ray")
        ground.addSolid(CollisionRay(0, 0, 9, 0, 0, -1))
        ground.setFromCollideMask(CollideMask.bit(0))
        ground.setIntoCollideMask(CollideMask.allOff())
        self.ground_np = self.actor.attachNewNode(ground)
        self.ground_handler = CollisionHandlerQueue()
        base.cTrav.addCollider(self.ground_np, self.ground_handler)

    # -- per-frame update ---------------------------------------------------
    def update(self, dt, key_map, cam_heading):
        moving = self._apply_movement(dt, key_map, cam_heading)
        self._update_animation(moving)
        self._stick_to_ground()

    def _apply_movement(self, dt, key_map, cam_heading):
        move_x = key_map["right"] - key_map["left"]      # D - A
        move_y = key_map["forward"] - key_map["backward"]  # W - S
        if move_x == 0 and move_y == 0:
            self.state = "Idle"
            return False

        # Build a world-space move direction relative to where the camera looks.
        h = math.radians(cam_heading)
        forward = LVector3(-math.sin(h), math.cos(h), 0)
        right = LVector3(math.cos(h), math.sin(h), 0)
        direction = forward * move_y + right * move_x
        direction.normalize()

        self.actor.setPos(self.actor.getPos() + direction * (theme.MOVE_SPEED * dt))

        # The Ralph model is authored facing its own -Y (in the original sample,
        # "forward" is self.ralph.setY(self.ralph, -dt)), so aim Ralph's -Y down
        # the travel direction. atan2(x, -y) does that; atan2(-x, y) would aim his
        # +Y there and leave him walking backwards.
        target_h = math.degrees(math.atan2(direction.getX(), -direction.getY()))
        self._turn_toward(target_h, dt)

        self.state = "Running"
        return True

    def _turn_toward(self, target_h, dt):
        current = self.actor.getH()
        diff = (target_h - current + 180) % 360 - 180
        max_step = theme.TURN_RATE_DEG * dt
        if abs(diff) > max_step:
            diff = max_step if diff > 0 else -max_step
        self.actor.setH(current + diff)

    def _update_animation(self, moving):
        current = self.actor.getCurrentAnim()
        if moving:
            if current != "run":
                self.actor.loop("run")
        else:
            if current is not None:
                self.actor.stop()
                self.actor.pose("walk", 5)

    def _stick_to_ground(self):
        # Snap Ralph to the highest terrain hit under him (single pass, no sort).
        best_z = None
        for entry in self.ground_handler.entries:
            if entry.getIntoNode().getName() == "terrain":
                z = entry.getSurfacePoint(self.base.render).getZ()
                if best_z is None or z > best_z:
                    best_z = z
        if best_z is not None:
            self.actor.setZ(best_z)

    # -- read-only info for the GUI ----------------------------------------
    @property
    def position(self):
        return self.actor.getPos()
