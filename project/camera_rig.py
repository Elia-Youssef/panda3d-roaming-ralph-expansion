"""Third-person mouse-orbit camera.

Adapts the relative mouse-look recipe from the provided bump-mapping sample
(read the pointer, recenter it, accumulate heading / pitch) into an orbit camera
that follows a target node a fixed distance away. Moving the mouse turns the view
while the player character stays framed; a down ray keeps the camera from sinking
into hills. The camera heading is published so player movement can be made
camera-relative.
"""

import math

from panda3d.core import (
    WindowProperties, LVector3,
    CollisionNode, CollisionRay, CollisionHandlerQueue, CollideMask,
    CollisionTraverser,
)

import theme


class ThirdPersonCamera:
    """Mouse-controlled orbit camera around a target NodePath."""

    def __init__(self, base, target):
        self.base = base
        self.target = target
        self.heading = theme.CAM_START_HEADING
        self.pitch = theme.CAM_START_PITCH
        self.distance = theme.CAM_DISTANCE
        self.mouse_enabled = True

        base.disableMouse()  # turn off Panda's default trackball camera

        # Hide the cursor for relative mouse-look (only meaningful on a real
        # window; offscreen buffers have no pointer to capture).
        if hasattr(base.win, "requestProperties"):
            props = WindowProperties()
            props.setCursorHidden(True)
            base.win.requestProperties(props)
            self._recenter_pointer()
        else:
            self.mouse_enabled = False

        # Down ray to keep the camera above the terrain. Parented to render (not the
        # camera) and repositioned high above the camera's x,y each frame, then run on
        # its OWN traverser inside _clamp_above_ground. Two reasons it is high-origin
        # and self-traversed rather than a camera-parented ray on base.cTrav:
        #  (1) base.cTrav's collision loop runs AFTER this update, so its queue would
        #      be a frame stale (the camera's previous position); and
        #  (2) a ray cast from the camera straight down misses a hillside whose surface
        #      rises ABOVE the camera, which would let the camera sink into the slope.
        # A high-origin ray at the camera's x,y always finds the true surface there.
        ground = CollisionNode("cam_ground_ray")
        ground.addSolid(CollisionRay(0, 0, 0, 0, 0, -1))
        ground.setFromCollideMask(CollideMask.bit(0))
        ground.setIntoCollideMask(CollideMask.allOff())
        self.ground_np = base.render.attachNewNode(ground)
        self.ground_handler = CollisionHandlerQueue()
        self.ground_trav = CollisionTraverser("cam_ground_trav")
        self.ground_trav.addCollider(self.ground_np, self.ground_handler)

    # -- helpers ------------------------------------------------------------
    def _window_center(self):
        return self.base.win.getXSize() // 2, self.base.win.getYSize() // 2

    def _recenter_pointer(self):
        cx, cy = self._window_center()
        self.base.win.movePointer(0, cx, cy)

    # -- per-frame update ---------------------------------------------------
    def update(self, dt):
        self._read_mouse()
        self._place_camera()

    def _read_mouse(self):
        if not self.mouse_enabled:
            return
        win = self.base.win
        pointer = win.getPointer(0)
        x, y = pointer.getX(), pointer.getY()
        cx, cy = self._window_center()
        # movePointer returns True only when the window actually owns the pointer.
        if win.movePointer(0, cx, cy):
            self.heading -= (x - cx) * theme.CAM_MOUSE_SENSITIVITY
            # Window Y grows downward, and here pitch is the camera's orbital
            # elevation (higher pitch lifts the camera, which looks down). So
            # moving the mouse up (y decreases) must LOWER pitch to look up: add
            # the delta here rather than subtract it. (The bump-mapping sample
            # this recipe came from subtracts, but there pitch was the camera's
            # own nose angle, where higher pitch already looks up.)
            self.pitch += (y - cy) * theme.CAM_MOUSE_SENSITIVITY
        self.pitch = max(theme.CAM_PITCH_MIN, min(theme.CAM_PITCH_MAX, self.pitch))
        self.heading %= 360.0   # keep heading bounded; sin/cos are unaffected

    def _place_camera(self):
        base = self.base
        target_pos = self.target.getPos(base.render)

        rh = math.radians(self.heading)
        rp = math.radians(self.pitch)
        horiz = math.cos(rp) * self.distance
        offset = LVector3(math.sin(rh) * horiz,
                          -math.cos(rh) * horiz,
                          math.sin(rp) * self.distance)
        base.camera.setPos(target_pos + offset)

        self._clamp_above_ground(target_pos)
        base.camera.lookAt(self.target)

    def _clamp_above_ground(self, target_pos):
        base = self.base
        cam = base.camera
        # Sample the terrain directly under the camera's CURRENT x,y from high above,
        # so a slope whose surface sits above the camera is still detected (a ray from
        # the camera downward would miss it). Reposition the probe and traverse now.
        self.ground_np.setPos(cam.getX(base.render), cam.getY(base.render), 1000.0)
        self.ground_trav.traverse(base.render)
        floor = None
        for entry in self.ground_handler.entries:
            if entry.getIntoNode().getName() == "terrain":
                z = entry.getSurfacePoint(base.render).getZ()
                if floor is None or z > floor:
                    floor = z
        min_z = target_pos.getZ() + theme.CAM_MIN_HEIGHT_ABOVE_GROUND
        if floor is not None:
            min_z = max(min_z, floor + theme.CAM_MIN_HEIGHT_ABOVE_GROUND)
        if cam.getZ() < min_z:
            cam.setZ(min_z)
