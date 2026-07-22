# Roaming Ralph: Overworld Framework

[![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Panda3D 1.10.16](https://img.shields.io/badge/Panda3D-1.10.16-E34F26)](https://www.panda3d.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> Runtime source lives in `project/`. Commands that use `main.py` or `requirements.txt`
> should be run from that directory unless the command explicitly starts at the repository root.

![Ralph exploring the overworld near an interactive signpost](project/docs/images/overworld-signpost.png)

An organized third-person overworld starter built on the Panda3D Roaming Ralph
demo. Walk a visible character around an outdoor terrain with WASD and a
mouse-driven third-person camera, read a signpost, and watch a live player HUD.
It is a clean proof-of-concept framework to extend, not a finished game.

## Run

Requires Panda3D 1.10.16 and Python 3:

```bash
pip install -r requirements.txt
python main.py
```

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

## Assets and provenance

Bundled third-party runtime assets retain their original license terms. See [THIRD_PARTY_NOTICES.md](project/THIRD_PARTY_NOTICES.md) for exact files, sources, and attribution. Gameplay screenshots are documentation only and are not loaded at runtime.

## Verification

Run the modular gameplay checks and end-to-end lifecycle checks from the repository root:

```bash
python -B tests/test_game.py
python -B tests/test_e2e.py
```

## License

The original source code and documentation are available under the [MIT License](LICENSE).
Third-party assets, where present, retain the terms recorded in the asset notice.
