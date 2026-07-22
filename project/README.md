# Roaming Ralph - Overworld Framework

An organized third-person overworld starter built on the Panda3D Roaming Ralph
demo. Walk a visible character around an outdoor terrain with WASD and a
mouse-driven third-person camera, read a signpost, and watch a live player HUD.
It is a clean proof-of-concept framework to extend, not a finished game.

## Run

Requires Panda3D (developed on 1.10.16) and Python 3 (developed on 3.13):

pip install panda3d
    python main.py

Run from this folder so the local modules and `models/` assets are found.

## Controls

- W A S D - move (relative to where the camera looks)
- Mouse - look around / orbit the third-person camera
- E - interact with a nearby element (the signpost)
- Esc - quit

## Structure

main.py          runner: wires the modules and owns the per-frame update
    world.py         Overworld - terrain, lighting, added placeholder props
    player.py        Player - Ralph actor, WASD movement, animation, ground follow
    camera_rig.py    ThirdPersonCamera - mouse orbit camera
    interactions.py  InteractionManager + the signpost interactive element
    gui.py           OverworldGUI - title, controls, player panel, banner
    theme.py         shared tuning constants
    models/          terrain, Ralph + animations, textures, and prop textures

## Extending

- New characters: instantiate another `Player`-style class on the same terrain.
- New interactables: add an `Interactable` (a NodePath, radius, prompt, message)
  to the `InteractionManager` in `main.py`.
- New props: add them in `Overworld._add_props` (use `_drop_on_ground` to sit
  them on the terrain).
- Tuning: movement, camera, and UI values all live in `theme.py`.

## License

The original source code and documentation are available under the [MIT License](../LICENSE). Third-party assets, where present, retain the terms recorded in `THIRD_PARTY_NOTICES.md`.
