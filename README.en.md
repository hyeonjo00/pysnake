[한국어](README.md) | [English](README.en.md) | [日本語](README.ja.md)

---

# PySnake 2D

A 2D snake survival game built with Python and the Ursina Engine. Trail-based body tracking, blended enemy AI steering, and a multi-tier power-up system, all implemented without an external physics library.

---

## Screenshots

![Gameplay](docs/screenshots/gameplay.png)
![UI](docs/screenshots/ui.png)
![Game Over](docs/screenshots/gameover.png)

---

## Features

- **Snake movement** — trail deque system drives smooth, frame-rate-independent body segment positioning
- **Food types** — five variants: normal, golden, speed boost, shield, and score multiplier
- **Enemy AI** — blended steering combining direct pursuit, sinusoidal wobble, and periodic randomization
- **Combo system** — consecutive eats accumulate a multiplier for bonus score
- **Power-up HUD** — live timer bars and per-slot status indicators for each active power-up
- **Camera system** — speed-proportional FOV expansion and aperiodic screen shake on impact
- **Character animation** — procedurally assembled mouse and hunter characters with idle and movement animations

---

## Game Concept

You control a green snake in an open arena. Eating the mice scattered across the field makes your snake longer and incrementally faster. Difficulty scales continuously with elapsed time and score — hunters spawn more frequently and at higher base speeds. Contact with a hunter ends the run; an active shield inverts this, letting you eliminate hunters on collision.

---

## Tech Stack

| Component | Detail |
|-----------|--------|
| Language | Python 3.10+ |
| Engine | [Ursina Engine](https://www.ursinaengine.org/) (Panda3D backend) |
| Rendering | Orthographic projection, procedural Circle meshes |
| Physics | Custom — exponential smoothing, vector steering |
| UI | Ursina Entity / Text-based HUD |

---

## Getting Started

**Requirements:** Python 3.10 or later

```bash
pip install ursina
python main.py
```

**Controls**

| Key | Action |
|-----|--------|
| A / Left arrow | Turn left |
| D / Right arrow | Turn right |
| W / Up arrow | Speed up |
| S / Down arrow | Slow down |
| Space | Start / Restart |
| Escape | Quit |

---

## Roadmap

- Local multiplayer on a shared field
- Multiple maps and level selection
- Sound effects and background music
- Replay recording and playback
- Web build via Pygbag

---

## Documentation

- [기술 백서 (Korean)](docs/whitepaper_ko.md)
- [Technical Whitepaper (English)](docs/whitepaper_en.md)
