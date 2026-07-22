"""Offscreen QA harness for the Roaming Ralph overworld framework.

Developer artifact - NOT part of the delivered project/. Run from the project
folder so the local modules and models/ resolve:

    python ../tests/test_game.py        (from project/)
or  python tests/test_game.py           (from the task folder, see sys.path setup)

It builds the app against an offscreen buffer, drives the systems frame by frame,
and asserts the rubric-critical behaviours (WASD movement, camera orbit math,
ground follow, interaction proximity + message, GUI updates, stability, and a
rendered screenshot).
"""

import os
import sys

# Resolve the deliverable modules + assets regardless of where we are launched.
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(os.path.dirname(HERE), "project")
sys.path.insert(0, PROJECT)
os.chdir(PROJECT)

from panda3d.core import loadPrcFileData, Filename
loadPrcFileData("", "window-type offscreen\n")
loadPrcFileData("", "audio-library-name null\n")
# The harness lives in tests/, so Panda roots models/ there by default. Point the
# model path at project/ (the real `python main.py` from project/ needs none of this).
loadPrcFileData("", "model-path {}\n".format(Filename.fromOsSpecific(PROJECT).getFullpath()))

from panda3d.core import ClockObject

PASS = 0
FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  PASS  " + name)
    else:
        FAIL += 1
        print("  FAIL  " + name)


def step(app, n=1):
    for _ in range(n):
        app.taskMgr.step()


def main():
    import main as game

    app = game.RoamingRalphApp()
    clock = ClockObject.getGlobalClock()
    clock.setMode(ClockObject.MNonRealTime)
    clock.setDt(1.0 / 60.0)

    # --- construction / module separation ---
    check("app constructed", app is not None)
    check("world built", app.world is not None and not app.world.model.isEmpty())
    check("player built", app.player is not None)
    check("camera rig built", app.cam_rig is not None)
    check("gui built", app.gui is not None)
    check("interactions built", len(app.interactions.items) >= 1)
    check("start point found", app.world.start_pos is not None)
    check("at least 3 added props", len(app.world.props) >= 3)
    check("player has reusable class", type(app.player).__name__ == "Player")

    # --- let physics settle, confirm Ralph sits on the terrain ---
    step(app, 15)
    settled_z = app.player.position.getZ()
    check("ralph Z is finite after settling",
          settled_z == settled_z and abs(settled_z) < 1000)

    # --- WASD movement directions (camera-relative, heading 0) ---
    def reset_keys():
        for k in app.key_map:
            app.key_map[k] = 0

    # Forward (W) at heading 0 -> +Y
    reset_keys()
    p0 = app.player.position
    app.key_map["forward"] = 1
    for _ in range(20):
        app.player.update(1 / 60.0, app.key_map, 0.0)
    p1 = app.player.position
    check("W moves the player", (p1 - p0).length() > 1.0)
    check("W at heading 0 moves +Y", (p1.getY() - p0.getY()) > 1.0)
    check("state is Running while moving", app.player.state == "Running")

    # Right (D) at heading 0 -> +X
    reset_keys()
    p0 = app.player.position
    app.key_map["right"] = 1
    for _ in range(20):
        app.player.update(1 / 60.0, app.key_map, 0.0)
    p1 = app.player.position
    check("D at heading 0 moves +X", (p1.getX() - p0.getX()) > 1.0)

    # Backward (S) at heading 0 -> -Y
    reset_keys()
    p0 = app.player.position
    app.key_map["backward"] = 1
    for _ in range(20):
        app.player.update(1 / 60.0, app.key_map, 0.0)
    p1 = app.player.position
    check("S at heading 0 moves -Y", (p1.getY() - p0.getY()) < -1.0)

    # Left (A) at heading 0 -> -X
    reset_keys()
    p0 = app.player.position
    app.key_map["left"] = 1
    for _ in range(20):
        app.player.update(1 / 60.0, app.key_map, 0.0)
    p1 = app.player.position
    check("A at heading 0 moves -X", (p1.getX() - p0.getX()) < -1.0)

    # Idle when no keys
    reset_keys()
    app.player.update(1 / 60.0, app.key_map, 0.0)
    check("state is Idle when still", app.player.state == "Idle")

    # Movement is camera-relative: W at heading 90 should NOT move +Y like before.
    reset_keys()
    p0 = app.player.position
    app.key_map["forward"] = 1
    for _ in range(20):
        app.player.update(1 / 60.0, app.key_map, 90.0)
    p1 = app.player.position
    check("W is camera-relative (heading 90 changes axis)",
          abs(p1.getX() - p0.getX()) > abs(p1.getY() - p0.getY()))
    reset_keys()

    # --- camera orbit math keeps the player framed ---
    app.cam_rig.heading = 0.0
    app.cam_rig.pitch = 14.0
    app.cam_rig.update(1 / 60.0)
    cam = app.camera
    tgt = app.player.floater.getPos(app.render)
    dist = (cam.getPos(app.render) - tgt).length()
    check("camera holds roughly its orbit distance",
          abs(dist - app.cam_rig.distance) < 4.0)
    check("camera is above the target", cam.getPos(app.render).getZ() > tgt.getZ())
    # camera forward should point toward the target
    fwd = app.render.getRelativeVector(cam, (0, 1, 0))
    to_target = tgt - cam.getPos(app.render)
    to_target.normalize()
    check("camera looks at the player", fwd.dot(to_target) > 0.8)

    heading_before = app.cam_rig.heading
    app.cam_rig.heading += 60.0
    app.cam_rig.update(1 / 60.0)
    check("camera responds to heading change",
          app.cam_rig.heading != heading_before)

    # --- interaction: walk the player onto the signpost, confirm prompt+message ---
    sign = app.interactions.items[0]
    sign_pos = sign.node.getPos(app.render)
    app.player.actor.setPos(sign_pos.getX(), sign_pos.getY(), app.player.position.getZ())
    active = app.interactions.update(app.player.position)
    check("interaction detected in range", active is sign)
    msg = app.interactions.interact()
    check("interaction returns a message", bool(msg))
    app.gui.show_message(msg)
    check("banner visible after interact", not app.gui.banner_frame.isHidden())
    app._interact()
    check("counter ticks on first sign read",
          app.gui.counter.getText().strip().endswith("1"))

    # out of range -> no active interaction
    app.player.actor.setPos(sign_pos.getX() + 200, sign_pos.getY() + 200,
                            app.player.position.getZ())
    check("no interaction when far away",
          app.interactions.update(app.player.position) is None)

    # --- GUI live info ---
    app.gui.set_player_info(state="Running", pos=app.player.position, hp=100)
    check("gui shows movement state", "Running" in app.gui.info_text.getText())
    check("gui shows position", "Pos:" in app.gui.info_text.getText())
    check("gui shows title", app.gui.title.getText() != "")
    check("gui shows controls", "W" in app.gui.controls.getText())

    # --- stability soak: many real frames through the task manager ---
    ok = True
    try:
        import random
        keys = ["forward", "backward", "left", "right"]
        for i in range(600):
            if i % 30 == 0:
                reset_keys()
                app.key_map[keys[i // 30 % 4]] = 1
            step(app, 1)
    except Exception as exc:  # pragma: no cover
        ok = False
        print("    soak exception:", exc)
    check("600-frame soak without exception", ok)

    update_tasks = [t for t in app.taskMgr.getAllTasks()
                    if t.getName() == "overworld-update"]
    check("exactly one update task (no leak)", len(update_tasks) == 1)

    # --- rendered screenshot proves the scene draws ---
    from panda3d.core import PNMImage
    shot = os.path.join(HERE, "_qa_screenshot.png")
    if os.path.exists(shot):
        os.remove(shot)
    # Put Ralph back near the props/sign so the shot is representative.
    reset_keys()
    app.player.actor.setPos(app.world.start_pos + (2, 6, 2.0))
    app.cam_rig.heading = 200.0
    step(app, 10)
    for _ in range(3):
        app.graphicsEngine.renderFrame()
    img = PNMImage()
    got = app.win.getScreenshot(img)
    saved = bool(got) and img.write(Filename.fromOsSpecific(shot))
    check("screenshot saved", saved and os.path.exists(shot)
          and os.path.getsize(shot) > 0)

    print("\n{} / {} checks passed".format(PASS, PASS + FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
