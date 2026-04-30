import math
import random

from ursina import *
from ursina.models.procedural.circle import Circle


class Enemy(Entity):
    def __init__(self, target, difficulty=0.0, **kwargs):
        pos = Enemy._random_spawn_position(target.position)
        self.difficulty = difficulty
        self.dark = color.rgb32(20, 12, 8)
        self.coat = color.rgb32(36, 18, 12)
        self.hat_color = color.rgb32(8, 5, 4)
        super().__init__(
            model='quad',
            color=self.coat,
            scale=(0.01, 0.01, 1),
            position=(pos.x, pos.y, -0.25),
            collider=None,
            double_sided=True,
            **kwargs,
        )

        self.target = target
        self.max_speed = random.uniform(6.05, 6.75) + min(difficulty * 0.11, 1.45)
        self.current_speed = 0.0
        self.acceleration = random.uniform(2.4, 3.8)
        self.steer_smoothing = random.uniform(4.2, 6.4)
        self.heading = random.uniform(0, 360)
        self.move_dir = Vec2(math.cos(math.radians(self.heading)), math.sin(math.radians(self.heading)))
        self.phase = random.uniform(0, math.pi * 2)
        self.random_dir = Vec2(random.uniform(-1, 1), random.uniform(-1, 1)).normalized()
        self.random_timer = random.uniform(0.25, 0.75)
        self._spawn_t = 0.0
        self._step = 0.0

        self.parts = []
        self._build_hunter()

        self.warning = Entity(
            model=Circle(40),
            color=color.rgba32(220, 10, 8, 70),
            scale=(0.01, 0.01, 1),
            position=(self.x, self.y, -0.05),
            double_sided=True,
        )

    @staticmethod
    def _random_spawn_position(player_pos, min_dist=15, max_dist=30):
        x = player_pos.x
        y = player_pos.y
        for _ in range(12):
            angle = random.uniform(0, math.pi * 2)
            dist = random.uniform(min_dist, max_dist)
            x = max(-38, min(38, player_pos.x + math.cos(angle) * dist))
            y = max(-38, min(38, player_pos.y + math.sin(angle) * dist))
            dx = x - player_pos.x
            dy = y - player_pos.y
            if dx * dx + dy * dy >= min_dist * min_dist:
                break
        return Vec3(x, y, -0.25)

    @staticmethod
    def _exp_step(rate, dt):
        return 1.0 - math.exp(-rate * dt)

    def _add_part(self, **kwargs):
        part = Entity(parent=self, double_sided=True, **kwargs)
        self.parts.append(part)
        return part

    def _build_hunter(self):
        self.body = self._add_part(
            model='quad',
            color=self.coat,
            scale=(0.48, 0.72, 1),
            position=(0, -0.10, -0.02),
        )
        self.head = self._add_part(
            model=Circle(28),
            color=self.dark,
            scale=(0.34, 0.34, 1),
            position=(0, 0.42, -0.05),
        )
        self.hat_brim = self._add_part(
            model='quad',
            color=self.hat_color,
            scale=(0.56, 0.08, 1),
            position=(0, 0.57, -0.07),
        )
        self.hat_top = self._add_part(
            model='quad',
            color=self.hat_color,
            scale=(0.34, 0.18, 1),
            position=(0, 0.67, -0.07),
        )
        self.left_arm = self._add_part(
            model='quad',
            color=self.dark,
            scale=(0.14, 0.54, 1),
            position=(-0.37, -0.08, -0.04),
            rotation_z=-18,
        )
        self.right_arm = self._add_part(
            model='quad',
            color=self.dark,
            scale=(0.14, 0.54, 1),
            position=(0.37, -0.08, -0.04),
            rotation_z=18,
        )
        self.left_leg = self._add_part(
            model='quad',
            color=color.rgb32(14, 8, 6),
            scale=(0.15, 0.42, 1),
            position=(-0.16, -0.63, -0.03),
        )
        self.right_leg = self._add_part(
            model='quad',
            color=color.rgb32(14, 8, 6),
            scale=(0.15, 0.42, 1),
            position=(0.16, -0.63, -0.03),
        )
        self.collar = self._add_part(
            model='quad',
            color=color.rgb32(172, 14, 10),
            scale=(0.42, 0.07, 1),
            position=(0, 0.22, -0.055),
        )
        self.left_eye = self._add_part(
            model=Circle(14),
            color=color.rgb32(255, 28, 18),
            scale=(0.055, 0.065, 1),
            position=(-0.07, 0.42, -0.075),
        )
        self.right_eye = self._add_part(
            model=Circle(14),
            color=color.rgb32(255, 28, 18),
            scale=(0.055, 0.065, 1),
            position=(0.07, 0.42, -0.075),
        )

    def _desired_direction(self, dt):
        to_player = Vec2(self.target.x - self.x, self.target.y - self.y)
        if to_player.length_squared() <= 0.0001:
            return self.move_dir

        self.random_timer -= dt
        if self.random_timer <= 0:
            self.random_timer = random.uniform(0.22, 0.7)
            self.random_dir = Vec2(random.uniform(-1, 1), random.uniform(-1, 1))
            if self.random_dir.length_squared() > 0.0001:
                self.random_dir = self.random_dir.normalized()
            else:
                self.random_dir = Vec2(1, 0)

        chase = to_player.normalized()
        distance = max(1.0, to_player.length())
        wobble = Vec2(-chase.y, chase.x) * math.sin(time.time() * 2.6 + self.phase)
        randomness = 0.18 if distance > 8 else 0.10
        desired = chase + wobble * 0.16 + self.random_dir * randomness
        if desired.length_squared() <= 0.0001:
            return chase
        return desired.normalized()

    def update(self):
        if not self.target or not self.target.alive:
            return

        dt = time.dt

        if self._spawn_t < 1.0:
            self._spawn_t = min(1.0, self._spawn_t + dt * 3.3)
            t = self._spawn_t
            ease = 1.0 - (1.0 - t) * (1.0 - t) * (1.0 - t)
            overshoot = ease * (1.0 + math.sin(t * math.pi) * 0.15 * (1.0 - t))
            self.scale = Vec3(overshoot, overshoot, 1)
            if self.warning:
                self.warning.scale = Vec3(overshoot * 1.8, overshoot * 1.8, 1)
                self.warning.position = Vec3(self.x, self.y, -0.05)
            if self._spawn_t < 0.4:
                return

        desired = self._desired_direction(dt)
        t = self._exp_step(self.steer_smoothing, dt)
        self.move_dir = (self.move_dir * (1.0 - t) + desired * t).normalized()

        self.current_speed = lerp(
            self.current_speed,
            self.max_speed,
            self._exp_step(self.acceleration, dt),
        )
        self.x += self.move_dir.x * self.current_speed * dt
        self.y += self.move_dir.y * self.current_speed * dt

        self.heading = math.degrees(math.atan2(self.move_dir.y, self.move_dir.x))
        self.rotation_z = self.heading - 90
        self._update_hunter_motion(dt)

        if self.warning:
            to_player = Vec2(self.target.x - self.x, self.target.y - self.y)
            near = max(0.0, 1.0 - min(to_player.length(), 12.0) / 12.0)
            pulse = 1.42 + math.sin(time.time() * (5.5 + near * 3.0) + self.phase) * (0.15 + near * 0.12)
            self.warning.position = Vec3(self.x, self.y, -0.04)
            self.warning.scale = Vec3(pulse + near * 0.35, pulse + near * 0.35, 1)
            self.warning.color = color.rgba32(220, 10, 8, int(55 + near * 85))

    def _update_hunter_motion(self, dt):
        self._step += dt * self.current_speed
        gait = math.sin(self._step * 7.5)
        sway = math.sin(self._step * 3.8 + self.phase) * 0.035
        self.body.x = sway
        self.head.x = sway * 0.5
        self.hat_brim.x = self.head.x
        self.hat_top.x = self.head.x
        self.left_arm.rotation_z = -18 + gait * 16
        self.right_arm.rotation_z = 18 - gait * 16
        self.left_leg.rotation_z = gait * 10
        self.right_leg.rotation_z = -gait * 10
        eye_pulse = int(200 + math.sin(time.time() * 4.8 + self.phase) * 55)
        eye_color = color.rgba32(255, 28, 18, eye_pulse)
        self.left_eye.color = eye_color
        self.right_eye.color = eye_color

    def cleanup(self):
        if self.warning:
            destroy(self.warning)
        for part in self.parts:
            destroy(part)
        self.parts.clear()
        destroy(self)
