[🇰🇷 한국어](README.md) | [🇺🇸 English](README.en.md) | [🇯🇵 日本語](README.ja.md)

---

# 🐍 PySnake 2D

A 2D snake game built with Python and the Ursina Engine.  
Eat cute mice, grow your snake, and survive the relentless dark hunters.

---

## 📸 Screenshots

![Gameplay](docs/screenshots/gameplay.png)
![UI](docs/screenshots/ui.png)
![Game Over](docs/screenshots/gameover.png)

---

## ✨ Features

- **Fluid snake movement** — trail-based segment system produces smooth, organic curves
- **5 food types** — normal mouse, golden, speed boost, shield, score multiplier
- **Enemy AI** — hunters that chase the player using blended steering: pursuit, sinusoidal wobble, and randomness
- **Combo system** — consecutive eats chain into bonus score multipliers
- **Power-up HUD** — real-time timer bars and status indicators for active power-ups
- **Camera effects** — speed-reactive zoom and screen shake on impact
- **Character animation** — mice idle-bob and twitch their whiskers; hunters stride and pulse their glowing red eyes

---

## 🎮 Game Concept

You control a green snake navigating an open arena.  
Eat the animated mice scattered around the field to grow longer and faster.  
Difficulty scales continuously — hunters spawn more frequently and move faster over time.  
Touching a hunter ends the game, but an active shield lets you destroy them instead.

---

## 🛠 Tech Stack

| Component | Detail |
|-----------|--------|
| Language | Python 3.10+ |
| Engine | [Ursina Engine](https://www.ursinaengine.org/) (Panda3D backend) |
| Rendering | Orthographic projection, procedural Circle meshes |
| Physics | Custom implementation (exponential smoothing, vector steering) |
| UI | Ursina Entity / Text based HUD |

---

## 🚀 How to Run

```bash
pip install ursina
python main.py
```

**Controls**

| Key | Action |
|-----|--------|
| A / ← | Turn left |
| D / → | Turn right |
| W / ↑ | Speed up |
| S / ↓ | Slow down |
| Space | Start / Restart |
| Escape | Quit |

---

## 🔮 Future Improvements

- Local multiplayer support
- Multiple maps and level selection
- Sound effects and background music
- Replay recording system
- Web build via Pygbag

---

## 📄 Documentation

- [기술 백서 (Korean)](docs/whitepaper_ko.md)
- [Technical Whitepaper (English)](docs/whitepaper_en.md)
