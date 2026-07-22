"""Overworld GUI layer.

A thin 2D overlay kept in the screen corners so it never covers the player or the
central view. It shows the project title, the movement controls, a player info
panel (name, mood, HP, live movement state and position), a placeholder
collectible counter, and a bottom banner for interaction prompts and messages.
The look follows the provided GUI reference image.
"""

from panda3d.core import TextNode
from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from direct.gui.OnscreenImage import OnscreenImage

import theme


class OverworldGUI:
    def __init__(self, base, player_name="Ralph"):
        self.base = base
        self.player_name = player_name
        self._message_token = 0

        self._build_title()
        self._build_controls()
        self._build_player_panel()
        self._build_counter()
        self._build_banner()

    # -- construction -------------------------------------------------------
    def _build_title(self):
        self.title = OnscreenText(
            text=theme.APP_TITLE, parent=self.base.a2dTopCenter,
            pos=(0, -0.12), scale=0.07, fg=theme.ACCENT, shadow=(0, 0, 0, 1),
            align=TextNode.ACenter)

    def _build_controls(self):
        text = ("Controls\n"
                "W A S D  -  Move\n"
                "Mouse  -  Look around\n"
                "E  -  Interact\n"
                "Esc  -  Quit")
        self.controls = OnscreenText(
            text=text, parent=self.base.a2dTopLeft, pos=(0.06, -0.12),
            scale=0.05, fg=theme.TEXT_LIGHT, shadow=(0, 0, 0, 1),
            align=TextNode.ALeft)

    def _build_player_panel(self):
        self.panel = DirectFrame(
            parent=self.base.a2dTopRight, frameColor=theme.PANEL_BG,
            frameSize=(-0.62, 0.0, -0.40, 0.0), pos=(-0.04, 0, -0.06))

        # Placeholder portrait (the Ralph texture stands in for a face icon).
        try:
            self.portrait = OnscreenImage(
                image="models/ralph.jpg", parent=self.panel,
                pos=(-0.50, 0, -0.12), scale=0.10)
        except Exception:
            self.portrait = None

        self.name_text = OnscreenText(
            text=self.player_name, parent=self.panel, pos=(-0.36, -0.07),
            scale=0.075, fg=theme.ACCENT, align=TextNode.ALeft)

        self.info_text = OnscreenText(
            text="", parent=self.panel, pos=(-0.36, -0.15), scale=0.045,
            fg=theme.TEXT_DIM, align=TextNode.ALeft)

        self.set_player_info(state="Idle", pos=None, hp=100, hp_max=100)

    def _build_counter(self):
        # A simple HUD readout that ticks up as the player reads signs. It mirrors
        # the collectible-style counter in the GUI reference while staying tied to
        # the existing interaction (not an inventory or pickup system).
        self.counter = OnscreenText(
            text="Signs read  0", parent=self.base.a2dBottomRight,
            pos=(-0.08, 0.10), scale=0.06, fg=theme.TEXT_LIGHT,
            shadow=(0, 0, 0, 1), align=TextNode.ARight)

    def _build_banner(self):
        self.banner_frame = DirectFrame(
            parent=self.base.a2dBottomCenter, frameColor=theme.PROMPT_BG,
            frameSize=(-0.9, 0.9, -0.085, 0.085), pos=(0, 0, 0.26))
        self.banner_text = OnscreenText(
            text="", parent=self.banner_frame, pos=(0, -0.02), scale=0.06,
            fg=theme.TEXT_LIGHT, align=TextNode.ACenter)
        self.banner_frame.hide()

    # -- live updates -------------------------------------------------------
    def set_player_info(self, state, pos, hp=100, hp_max=100):
        lines = ["Mood: Neutral", "HP: {}/{}".format(hp, hp_max),
                 "State: {}".format(state)]
        if pos is not None:
            lines.append("Pos: {:.0f}  {:.0f}  {:.0f}".format(
                pos.getX(), pos.getY(), pos.getZ()))
        self.info_text.setText("\n".join(lines))

    def set_interaction_prompt(self, prompt):
        """Show a faint 'press E' style prompt while no message is on screen."""
        if self._message_token != 0:
            return  # a full message is currently showing; do not override it
        if prompt:
            self.banner_text.setText(prompt)
            self.banner_frame.show()
        else:
            self.banner_frame.hide()

    def show_message(self, message, seconds=5.0):
        """Show a full interaction message for a few seconds."""
        self._message_token += 1
        token = self._message_token
        self.banner_text.setText(message)
        self.banner_frame.show()
        self.base.taskMgr.doMethodLater(
            seconds, self._clear_message, "gui_clear_message_{}".format(token),
            extraArgs=[token])

    def _clear_message(self, token):
        if token == self._message_token:
            self._message_token = 0
            self.banner_frame.hide()
        return 0  # done

    def set_counter(self, value):
        self.counter.setText("Signs read  {}".format(value))
