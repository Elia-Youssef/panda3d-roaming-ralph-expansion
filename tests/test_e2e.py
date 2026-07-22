"""End-to-end gameplay test for the Roaming Ralph overworld framework.

Developer artifact - NOT shipped. Unlike test_game.py (which unit-checks systems
by poking them directly), this drives the game the way a player would: it sends
real key events through the messenger (exercising the actual accept() bindings),
runs the real task manager + collision traversal frame by frame, exercises the
mouse-look pointer path, and asserts a battery of invariants every frame across a
long scripted session plus edge cases. Run from the project folder:

    python ../tests/test_e2e.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(os.path.dirname(HERE), "project")
sys.path.insert(0, PROJECT)
os.chdir(PROJECT)

from panda3d.core import loadPrcFileData, Filename
loadPrcFileData("", "window-type offscreen\n")
loadPrcFileData("", "audio-library-name null\n")
loadPrcFileData("", "model-path {}\n".format(Filename.fromOsSpecific(PROJECT).getFullpath()))

from panda3d.core import ClockObject
import theme

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  PASS  " + name)
    else:
        FAIL += 1
        print("  FAIL  " + name + ("  :: " + detail if detail else ""))


def finite(v):
    return v == v and abs(v) < 1e6


class FakeWin:
    """Stand-in graphics window so the real mouse-look path can be driven."""
    def __init__(self, w, h):
        self._w, self._h = w, h
        self.px, self.py = w // 2, h // 2

    def getXSize(self):
        return self._w

    def getYSize(self):
        return self._h

    def getPointer(self, _):
        px, py = self.px, self.py

        class _P:
            def getX(self):
                return px

            def getY(self):
                return py
        return _P()

    def movePointer(self, _, x, y):
        return True


class Shim:
    def __init__(self, app, win):
        self.win = win
        self.render = app.render
        self.camera = app.camera


def main():
    import main as game
    app = game.RoamingRalphApp()
    clock = ClockObject.getGlobalClock()
    clock.setMode(ClockObject.MNonRealTime)
    clock.setDt(1.0 / 60.0)

    msg = app.messenger

    def press(k):
        msg.send(k)

    def release(k):
        msg.send(k + "-up")

    def release_all():
        for k in ("w", "a", "s", "d"):
            msg.send(k + "-up")

    violations = {"n": 0, "first": ""}

    def invariants(tag):
        p = app.player.position
        c = app.camera.getPos(app.render)
        ok = True
        why = ""
        if not (finite(p.getX()) and finite(p.getY()) and finite(p.getZ())):
            ok, why = False, "player pos not finite"
        elif abs(p.getZ()) > 500:
            ok, why = False, "player Z out of range {:.1f}".format(p.getZ())
        elif not (finite(c.getX()) and finite(c.getY()) and finite(c.getZ())):
            ok, why = False, "camera pos not finite"
        elif c.getZ() < p.getZ() - 1.0:
            ok, why = False, "camera below player"
        elif not (theme.CAM_PITCH_MIN - 0.5 <= app.cam_rig.pitch <= theme.CAM_PITCH_MAX + 0.5):
            ok, why = False, "pitch out of clamp {:.1f}".format(app.cam_rig.pitch)
        else:
            tasks = [t for t in app.taskMgr.getAllTasks()
                     if t.getName() == "overworld-update"]
            if len(tasks) != 1:
                ok, why = False, "update task count {}".format(len(tasks))
        if not ok:
            violations["n"] += 1
            if not violations["first"]:
                violations["first"] = "{}: {}".format(tag, why)
        return ok

    def run_frames(n, tag):
        for _ in range(n):
            app.taskMgr.step()
            invariants(tag)

    # settle
    run_frames(15, "settle")

    # --- E2E-1: real key bindings via messenger move Ralph in each direction ---
    base_axis = {}
    for key, axis, sign in [("w", "y", +1), ("s", "y", -1), ("d", "x", +1), ("a", "x", -1)]:
        app.cam_rig.heading = 0.0
        release_all()
        run_frames(2, "pre-" + key)
        p0 = app.player.position
        press(key)
        check("messenger '{}' sets key".format(key),
              app.key_map[{"w": "forward", "s": "backward", "d": "right", "a": "left"}[key]] == 1)
        run_frames(20, "hold-" + key)
        p1 = app.player.position
        delta = (p1.getX() - p0.getX()) if axis == "x" else (p1.getY() - p0.getY())
        check("hold '{}' moves player {}{}".format(key, sign > 0 and "+" or "-", axis),
              (delta * sign) > 0.5, "delta={:.2f}".format(delta))
        check("'{}' makes state Running".format(key), app.player.state == "Running")
        release(key)
        run_frames(3, "rel-" + key)
        check("release '{}' -> Idle".format(key), app.player.state == "Idle")
    base_axis = None

    # --- E2E-2: long scripted exploration soak through the real loop ---
    import itertools
    script = itertools.cycle([
        ("w", 40), ("d", 25), ("w", 40), ("a", 25), ("s", 30), ("w", 50),
    ])
    exc = None
    try:
        for _ in range(18):  # ~18 * avg35 frames ~ 600+ frames of "play"
            key, dur = next(script)
            # turn the camera while moving, as a player would with the mouse
            app.cam_rig.heading += 17.0
            press(key)
            run_frames(dur, "explore")
            release(key)
            run_frames(3, "explore-rel")
    except Exception as e:  # pragma: no cover
        exc = e
    check("exploration soak ran without exception", exc is None, str(exc))
    check("no invariant violations during soak", violations["n"] == 0, violations["first"])

    # --- E2E-3: opposing + all keys held do not crash or break invariants ---
    release_all()
    press("w"); press("s")  # opposing
    run_frames(20, "opposing")
    release_all()
    press("w"); press("a"); press("s"); press("d")  # all four
    run_frames(20, "all-keys")
    release_all()
    run_frames(5, "post-allkeys")
    check("opposing/all keys handled", violations["n"] == 0, violations["first"])

    # --- E2E-4: interaction via the real 'e' binding, once-per-sign counter ---
    sign = app.interactions.items[0]
    sp = sign.node.getPos(app.render)
    app.player.actor.setPos(sp.getX(), sp.getY(), app.player.position.getZ())
    run_frames(2, "near-sign")
    active = app.interactions.update(app.player.position)
    check("player is in range of the sign", active is sign)
    check("approach prompt is shown", not app.gui.banner_frame.isHidden())
    press("e")
    check("'e' shows the sign message",
          not app.gui.banner_frame.isHidden() and app.gui._message_token > 0)
    txt_after_first = app.gui.counter.getText()
    check("counter ticks to 1 on first read", txt_after_first.strip().endswith("1"))
    press("e")  # read same sign again
    check("counter stays 1 (once per sign)", app.gui.counter.getText().strip().endswith("1"))

    # --- E2E-5: message banner auto-clears after its timeout ---
    app.gui.show_message("timed message")
    check("banner visible right after message", not app.gui.banner_frame.isHidden())
    run_frames(int(60 * 6), "message-timeout")  # > 5s of stepped time
    # move out of range so no proximity prompt re-shows the banner
    app.player.actor.setPos(sp.getX() + 300, sp.getY() + 300, app.player.position.getZ())
    app.gui.set_interaction_prompt(None)
    leftover = [t for t in app.taskMgr.getAllTasks()
                if t.getName().startswith("gui_clear_message")]
    check("message auto-cleared (banner hidden)", app.gui.banner_frame.isHidden())
    check("no leftover message-clear tasks", len(leftover) == 0,
          "{} left".format(len(leftover)))

    # 'e' with nothing in range does nothing bad
    before = app.gui.counter.getText()
    press("e")
    check("'e' out of range is a no-op", app.gui.counter.getText() == before)

    # --- E2E-6: mouse-look pointer path (faked hardware), heading + pitch clamp ---
    real_base = app.cam_rig.base
    fake = FakeWin(1280, 720)
    app.cam_rig.base = Shim(app, fake)
    app.cam_rig.mouse_enabled = True
    try:
        h0 = app.cam_rig.heading
        fake.px = fake._w // 2 + 100  # pointer pushed right -> heading delta
        app.cam_rig.update(1 / 60.0)
        check("mouse delta changes heading", app.cam_rig.heading != h0)
        check("camera still finite after mouse move",
              finite(app.camera.getPos(app.render).getZ()))
        # Mouse up looks up: pitch is the camera's orbital elevation, so dragging
        # the pointer up (y decreases) drives pitch DOWN to its min clamp; dragging
        # down drives it up to the max clamp. These also guard against the axis
        # being re-inverted.
        fake.px = fake._w // 2
        fake.py = fake._h // 2 - 400  # pointer up -> look up -> pitch toward min
        for _ in range(120):
            app.cam_rig.update(1 / 60.0)
        check("mouse up looks up (pitch hits min clamp)",
              abs(app.cam_rig.pitch - theme.CAM_PITCH_MIN) < 1e-6,
              "pitch={:.2f}".format(app.cam_rig.pitch))
        fake.py = fake._h // 2 + 400  # pointer down -> look down -> pitch toward max
        for _ in range(120):
            app.cam_rig.update(1 / 60.0)
        check("mouse down looks down (pitch hits max clamp)",
              abs(app.cam_rig.pitch - theme.CAM_PITCH_MAX) < 1e-6,
              "pitch={:.2f}".format(app.cam_rig.pitch))
    finally:
        app.cam_rig.base = real_base
        app.cam_rig.mouse_enabled = False

    # --- E2E-7: teleport to map extremes does not crash the ground/camera ---
    exc2 = None
    try:
        for x, y in [(2000, 2000), (-2000, -2000), (0, 0)]:
            app.player.actor.setPos(x, y, 50)
            run_frames(5, "extreme")
    except Exception as e:  # pragma: no cover
        exc2 = e
    check("extreme teleports handled", exc2 is None, str(exc2))

    # --- E2E-8: node/leak stability across the whole session ---
    render_children = app.render.getNumChildren()
    aspect_children = app.aspect2d.getNumChildren()
    release_all()
    for i in range(8):
        press(["w", "a", "s", "d"][i % 4])
        run_frames(20, "leakcheck")
        release_all()
        app.gui.show_message("ping {}".format(i))
    run_frames(int(60 * 6), "leak-drain")
    check("render child count stable", app.render.getNumChildren() == render_children,
          "{}->{}".format(render_children, app.render.getNumChildren()))
    check("aspect2d child count stable", app.aspect2d.getNumChildren() == aspect_children,
          "{}->{}".format(aspect_children, app.aspect2d.getNumChildren()))
    clear_tasks = [t for t in app.taskMgr.getAllTasks()
                   if t.getName().startswith("gui_clear_message")]
    check("message-clear tasks drained (no leak)", len(clear_tasks) == 0,
          "{} left".format(len(clear_tasks)))
    upd = [t for t in app.taskMgr.getAllTasks() if t.getName() == "overworld-update"]
    check("exactly one update task after full session", len(upd) == 1)

    check("zero invariant violations overall", violations["n"] == 0, violations["first"])

    # --- E2E-9: Esc routes to a clean exit (do this last) ---
    exited = {"ok": False}
    try:
        press("escape")
    except SystemExit:
        exited["ok"] = True
    check("Esc triggers clean SystemExit", exited["ok"])

    print("\n{} / {} checks passed".format(PASS, PASS + FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
