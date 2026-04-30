# PySnake 2D — Technical Whitepaper

[🇰🇷 한국어](whitepaper_ko.md) | [🇺🇸 English](whitepaper_en.md)

---

## Table of Contents

1. [Abstract](#1-abstract)
2. [System Architecture](#2-system-architecture)
3. [Game Mechanics](#3-game-mechanics)
4. [AI Behavior](#4-ai-behavior)
5. [Rendering & UI System](#5-rendering--ui-system)
6. [Challenges & Solutions](#6-challenges--solutions)
7. [Future Work](#7-future-work)

---

## 1. Abstract

PySnake 2D is an arcade snake game implemented in pure Python using the Ursina Engine. The project demonstrates how classic game systems — snake body tracking, enemy AI steering, particle effects, and animated UI — can be built without external physics libraries or a custom engine, relying instead on precise mathematical primitives and Ursina's entity-component model.

**Core design principles:**

- **Minimal dependencies:** Ursina handles rendering, input, and scene management; everything else is hand-rolled
- **Frame-rate independence:** every movement and interpolation is scaled by `dt` (delta time)
- **Clean separation of concerns:** `Player`, `Enemy`, `Food`, `GameManager`, and `CameraController` are self-contained modules

---

## 2. System Architecture

### Module Overview

```
main.py              — App initialization, window configuration
game_manager.py      — Game state, spawning, collision, UI, effects
player.py            — Player snake (movement, growth, power-ups, rendering)
enemy.py             — Hunter enemy (AI steering, animation, warning aura)
food.py              — Food mice (types, idle animation, procedural build)
camera_controller.py — Camera tracking, zoom, screen shake
```

### Game Loop

```
app.run()
  └─ GameManager.update()
       ├─ CameraController.update()
       ├─ Food collision check → _collect_food()
       ├─ Self-collision check → game_over()
       ├─ Enemy collision check → game_over() or defeat
       ├─ Enemy spawn timer
       └─ HUD update
```

Ursina automatically calls `Entity.update()` every frame, so `Player`, `Enemy`, and `Food` each own their update logic independently. `GameManager` orchestrates cross-entity interactions only.

### Collision Detection

Collision uses squared XY distance comparison — no physics engine required.

```python
def _xy_distance_sq(a, b):
    dx = a.x - b.x
    dy = a.y - b.y
    return dx * dx + dy * dy
```

Omitting the square root saves computation when comparing against fixed thresholds, which are pre-squared at definition time.

---

## 3. Game Mechanics

### 3.1 Snake Movement & Body Tracking

The snake body is driven by a **trail deque**. As the head moves, it records positions at fixed intervals (`trail_resolution = 0.035`). Each body segment is then placed by "walking" the trail to a target arc-length distance from the head (`segment_spacing = 0.82`).

```python
def _walk_trail(self, target_dist):
    accumulated = 0.0
    for point in self.trail:
        length = (point - prev).length()
        if accumulated + length >= target_dist:
            return prev + (point - prev) * ((target_dist - accumulated) / length)
        accumulated += length
        prev = point
```

This approach scales to any number of segments with identical logic and no per-segment state.

### 3.2 Steering & Speed Control

Input is not applied directly. Instead, it passes through an exponential smoothing stage to produce analog-like response.

```python
def _exp_step(rate, dt):
    return 1.0 - math.exp(-rate * dt)
```

The pipeline is: raw key input → `_turn_input` lerp → ease-out cubic mapping → heading update. This produces immediate responsiveness while preserving a sense of inertia.

### 3.3 Food System

| Type | Probability | Score | Effect |
|------|-------------|-------|--------|
| food | 70% | 10 | Growth |
| golden | 10% | 35 | Growth |
| speed | 8% | 15 | 6s speed boost |
| shield | 8% | 20 | 8s shield |
| multiplier | 4% | 15 | 10s score ×2 |

Each type gets a distinct accent glow color (amber, gold, electric blue, violet, lime) so the player can read value at a glance.

### 3.4 Difficulty Scaling

```python
def _difficulty(self):
    return min(18.0, self.elapsed_time / 18.0 + self.score / 120.0)
```

Difficulty is a continuous function of both time and score, capped at 18.0 to prevent runaway escalation. This single value drives enemy spawn interval, maximum enemy count, and base enemy speed simultaneously, ensuring the systems stay coherent.

### 3.5 World Boundary

Instead of hard walls, the world wraps. On warp, the trail deque is re-seeded to prevent segments from drawing a line across the screen.

```python
if wrapped:
    self._seed_trail()
```

---

## 4. AI Behavior

### 4.1 Blended Steering

Each hunter computes a desired direction as a weighted sum of three forces:

```python
desired = chase + wobble * 0.16 + self.random_dir * randomness
```

| Force | Description |
|-------|-------------|
| `chase` | Unit vector toward the player |
| `wobble` | Sinusoidal lateral oscillation — makes the path unpredictable |
| `random_dir` | Periodically re-randomized direction vector |

At close range (< 8 units), randomness weight drops from `0.18` to `0.10` so the hunter becomes more accurate when it matters.

### 4.2 Steering Smoothing

The desired direction is not applied instantly; it is blended into the current heading using exponential smoothing.

```python
t = self._exp_step(self.steer_smoothing, dt)
self.move_dir = (self.move_dir * (1.0 - t) + desired * t).normalized()
```

`steer_smoothing` is randomized per hunter `(4.2–6.4)`, producing subtle behavioral differences within the hunter population.

### 4.3 Speed Ramp

Hunters accelerate from zero rather than teleporting to full speed, creating a brief chase build-up.

```python
self.current_speed = lerp(
    self.current_speed,
    self.max_speed,
    self._exp_step(self.acceleration, dt),
)
```

Both `max_speed` and `acceleration` are randomized per instance, so no two hunters feel identical.

### 4.4 Warning Aura

A red circular halo around each hunter grows and pulses faster as it closes in on the player.

```python
near = max(0.0, 1.0 - min(to_player.length(), 12.0) / 12.0)
pulse = 1.42 + math.sin(time.time() * (5.5 + near * 3.0)) * (0.15 + near * 0.12)
aura.color = color.rgba32(220, 10, 8, int(55 + near * 85))
```

The pulse frequency and opacity are both functions of `near`, so the danger signal intensifies non-linearly as distance decreases.

### 4.5 Spawn Placement

Hunters spawn at a random position 15–30 units from the player. Up to 12 attempts are made to satisfy the minimum distance constraint, after which the best available position is used.

---

## 5. Rendering & UI System

### 5.1 Procedural Character Assembly

Neither the mouse nor the hunter uses a sprite sheet. Each character is assembled from a hierarchy of primitive `Entity` objects (Circle meshes and quad planes) positioned relative to a parent entity.

A shared `_add_part()` helper attaches each part as a child and registers it in a `parts` list, enabling deterministic `cleanup()` with a single loop.

**Mouse parts:** body (Circle) → tail (quad) → ears ×2 → inner ears ×2 → muzzle → eyes ×2 → nose → whiskers ×2 → glow ring  
**Hunter parts:** torso (quad) → head (Circle) → hat brim + crown → arms ×2 → legs ×2 → collar → eyes ×2

### 5.2 Spawn Animation

All entities start at `scale = (0.01, 0.01, 1)` and animate to their target scale over `~0.3s` using a custom overshoot curve.

```python
overshoot = ease * (1.0 + math.sin(t * math.pi) * 0.25 * (1.0 - t))
self.scale = self.base_scale * overshoot
```

The `sin`-based overshoot gives a spring-like pop without requiring a physics simulation.

### 5.3 Camera System

The camera is orthographic and tracks the player with exponential lag. It leads slightly in the direction of movement and expands FOV proportionally to speed.

```python
lead_x = self.target.x + self.target.direction.x * self.lead_amount * speed_ratio
target_fov = self.base_view + speed_ratio * 3.5
```

Screen shake uses high-frequency `sin(time * 71) / cos(time * 67)` — the incommensurable frequencies produce an aperiodic pattern that avoids a robotic oscillation feel.

### 5.4 HUD Architecture

All HUD elements live in `camera.ui` space and are created once at startup. Showing and hiding is done exclusively via `visible` toggles — no re-instantiation per game session. This avoids Ursina's entity creation overhead between rounds.

The score display uses a rolling lerp rather than instant update:

```python
self._display_score += (self.score - self._display_score) * min(1.0, dt * 12.0)
```

Four explicit `z` layers keep rendering order deterministic:

| Layer constant | z value | Content |
|----------------|---------|---------|
| `ui_bg_z` | 0.1 | Full-screen overlays |
| `ui_panel_z` | 0.05 | Panel backgrounds |
| `ui_decor_z` | 0.02 | Accents, dots, bars |
| `ui_text_z` | −0.05 | Text (front-most) |

### 5.5 Particle Effects

`ParticleBurst` emits N particles at randomized angles and speeds. Each particle decelerates via velocity scaling and fades via alpha interpolation — no physics engine involved.

`FloatingText` rises vertically with an intro bounce driven by `sin(intro * π)` and fades out after 1 second.

---

## 6. Challenges & Solutions

### Segment placement accuracy

**Problem:** As segment count grows, the trail queue must be long enough and dense enough to place every segment accurately. An undersized queue causes segments to cluster at the tail end of the available data.

**Solution:** Queue length is computed dynamically each frame:

```python
needed = int((len(self.body_segments) + 2) * self.segment_spacing / self.trail_resolution) + 80
```

The `+80` padding absorbs the leading section of trail consumed by the gap between the head's current position and `_last_trail_pos`.

### Warp visual artifact

**Problem:** When the player wraps across a world boundary, the stale trail creates a straight line of segments crossing the entire screen.

**Solution:** Any warp triggers `_seed_trail()`, which rebuilds the deque from scratch using the current position and direction. This is instantaneous and occurs at most once per boundary crossing.

### Enemy population management

**Problem:** Unrestricted enemy spawning and naive spatial checks could degrade performance at high difficulty.

**Solution:** `max_enemies = min(14, 3 + int(diff))` caps the population. Spawn placement uses at most 12 randomized attempts, keeping spawn cost bounded at O(1) per frame.

### HUD z-ordering in Ursina

**Problem:** Ursina's default z-ordering for UI elements in `camera.ui` is not always predictable when many overlapping entities share the same parent.

**Solution:** All HUD entities are assigned explicit `z` values from four named constants defined at the top of `_build_ui()`. This makes layer intent readable and prevents any element from accidentally rendering on top of text.

---

## 7. Future Work

| Item | Description |
|------|-------------|
| Local multiplayer | Two snakes competing on the same field without split-screen |
| Sound system | Eat, power-up, death, and ambient background audio |
| Map variety | Obstacles, corridors, and theme-based environments |
| Web build | Browser playability via Pygbag |
| Replay system | Session serialization for playback and leaderboard sharing |
| Pathfinding | Replace simple steering with A* or flow-field navigation for smarter hunters |
