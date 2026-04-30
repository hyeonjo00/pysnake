import math
import random

from ursina import *
from ursina.models.procedural.circle import Circle


class Food(Entity):
    TYPES = {
        'food': {
            'colors': [color.rgb32(255, 178, 90)],
            'scale': 0.72,
            'score': 10,
        },
        'golden': {'colors': [color.rgb32(255, 215, 45)], 'scale': 0.78, 'score': 35},
        'speed': {'colors': [color.rgb32(55, 200, 255)], 'scale': 0.74, 'score': 15},
        'shield': {'colors': [color.rgb32(175, 85, 255)], 'scale': 0.76, 'score': 20},
        'multiplier': {'colors': [color.rgb32(90, 240, 65)], 'scale': 0.74, 'score': 15},
    }

    def __init__(self, kind=None, position=None, **kwargs):
        self.kind = kind or self._random_kind()
        spec = self.TYPES[self.kind]
        pos = position or Food._random_position()
        self.accent_color = random.choice(spec['colors'])
        self.body_color = color.rgb32(246, 220, 198)
        self.ear_color = color.rgb32(248, 188, 182)
        self.inner_ear_color = color.rgb32(234, 124, 138)
        self.eye_color = color.rgb32(28, 18, 20)
        self.tail_color = color.rgb32(236, 174, 164)

        super().__init__(
            model=Circle(36),
            color=self.body_color,
            scale=(0.01, 0.01, 1),
            position=(pos.x, pos.y, -0.30),
            collider=None,
            double_sided=True,
            **kwargs,
        )

        self.score_value = spec['score']
        self.base_scale = Vec3(spec['scale'] * 1.18, spec['scale'] * 0.92, 1)
        self.home = Vec2(pos.x, pos.y)
        self.bob_offset = random.uniform(0, math.pi * 2)
        self.wiggle_offset = Vec2(0, 0)
        self.wiggle_target = Vec2(0, 0)
        self.wiggle_timer = random.uniform(0.25, 0.9)
        self._spawn_t = 0.0
        self._turn = random.choice((-1, 1))

        self.parts = []
        self._build_mouse()

    @staticmethod
    def _random_kind():
        roll = random.random()
        if roll < 0.70:
            return 'food'
        if roll < 0.80:
            return 'golden'
        if roll < 0.88:
            return 'speed'
        if roll < 0.96:
            return 'shield'
        return 'multiplier'

    def _marker_text(self):
        return {
            'golden': '+',
            'speed': '>',
            'shield': 'O',
            'multiplier': 'x2',
        }.get(self.kind, '')

    @staticmethod
    def _random_position():
        return Vec3(random.uniform(-35, 35), random.uniform(-35, 35), -0.30)

    def _add_part(self, **kwargs):
        part = Entity(parent=self, double_sided=True, **kwargs)
        self.parts.append(part)
        return part

    def _build_mouse(self):
        self.shadow = self._add_part(
            model=Circle(28),
            color=color.rgba32(0, 0, 0, 48),
            scale=(1.03, 0.62, 1),
            position=(0.05, -0.08, 0.04),
        )
        self.tail = self._add_part(
            model='quad',
            color=self.tail_color,
            scale=(0.48, 0.055, 1),
            position=(-0.58, -0.08, -0.025),
            rotation_z=-22,
        )
        self.left_ear = self._add_part(
            model=Circle(22),
            color=self.ear_color,
            scale=(0.30, 0.30, 1),
            position=(-0.27, 0.32, -0.035),
        )
        self.right_ear = self._add_part(
            model=Circle(22),
            color=self.ear_color,
            scale=(0.30, 0.30, 1),
            position=(0.27, 0.32, -0.035),
        )
        self._add_part(
            model=Circle(18),
            color=self.inner_ear_color,
            scale=(0.16, 0.16, 1),
            position=(-0.27, 0.32, -0.055),
        )
        self._add_part(
            model=Circle(18),
            color=self.inner_ear_color,
            scale=(0.16, 0.16, 1),
            position=(0.27, 0.32, -0.055),
        )
        self.muzzle = self._add_part(
            model=Circle(24),
            color=color.rgb32(255, 238, 226),
            scale=(0.24, 0.15, 1),
            position=(0.0, -0.23, -0.04),
        )
        self._add_part(
            model=Circle(16),
            color=self.eye_color,
            scale=(0.075, 0.095, 1),
            position=(-0.17, 0.05, -0.06),
        )
        self._add_part(
            model=Circle(16),
            color=self.eye_color,
            scale=(0.075, 0.095, 1),
            position=(0.17, 0.05, -0.06),
        )
        self.nose = self._add_part(
            model=Circle(14),
            color=color.rgb32(215, 80, 102),
            scale=(0.065, 0.045, 1),
            position=(0.0, -0.27, -0.065),
        )
        self.whiskers = [
            self._add_part(model='quad', color=color.rgba32(95, 58, 65, 175), scale=(0.19, 0.012, 1),
                           position=(-0.18, -0.24, -0.07), rotation_z=10),
            self._add_part(model='quad', color=color.rgba32(95, 58, 65, 175), scale=(0.19, 0.012, 1),
                           position=(0.18, -0.24, -0.07), rotation_z=-10),
        ]

        self.glow = self._add_part(
            model=Circle(36),
            color=Color(self.accent_color.r, self.accent_color.g, self.accent_color.b, 0.22 if self.kind != 'food' else 0.15),
            scale=1.35 if self.kind != 'food' else 1.14,
            position=(0, 0, 0.05),
        )
        self.marker = None
        if self.kind != 'food':
            self.marker = Text(
                parent=self,
                text=self._marker_text(),
                scale=0.95,
                color=color.white,
                origin=(0, 0),
                position=(0, 0.03, -0.08),
            )

    @staticmethod
    def _exp_step(rate, dt):
        return 1.0 - math.exp(-rate * dt)

    def _update_idle_motion(self, dt):
        self.wiggle_timer -= dt
        if self.wiggle_timer <= 0:
            self.wiggle_timer = random.uniform(0.45, 1.35)
            self.wiggle_target = Vec2(random.uniform(-0.28, 0.28), random.uniform(-0.28, 0.28))
            self._turn = random.choice((-1, 1))

        t = self._exp_step(5.5, dt)
        self.wiggle_offset = self.wiggle_offset * (1.0 - t) + self.wiggle_target * t
        self.x = self.home.x + self.wiggle_offset.x
        self.y = self.home.y + self.wiggle_offset.y

    def update(self):
        dt = time.dt
        self._update_idle_motion(dt)

        if self._spawn_t < 1.0:
            self._spawn_t = min(1.0, self._spawn_t + dt * 4.5)
            t = self._spawn_t
            ease = 1.0 - (1.0 - t) * (1.0 - t)
            overshoot = ease * (1.0 + math.sin(t * math.pi) * 0.25 * (1.0 - t))
            self.scale = self.base_scale * overshoot
            return

        idle = math.sin(time.time() * 5.2 + self.bob_offset) * 0.055
        skitter = math.sin(time.time() * 11.0 + self.bob_offset) * 0.018
        self.scale = self.base_scale + Vec3(idle + skitter, -idle * 0.45, 0)
        self.rotation_z = math.sin(time.time() * 3.0 + self.bob_offset) * 5.0 + self.wiggle_offset.x * 18.0
        self.tail.rotation_z = -22 + math.sin(time.time() * 8.0 + self.bob_offset) * 8.0
        self.left_ear.rotation_z = math.sin(time.time() * 6.0 + self.bob_offset) * 5.0
        self.right_ear.rotation_z = -self.left_ear.rotation_z

        glow_pulse = (1.18 if self.kind == 'food' else 1.42) + math.sin(time.time() * 5.0 + self.bob_offset) * 0.10
        self.glow.scale = Vec3(glow_pulse, glow_pulse, 1)

    def cleanup(self):
        if self.marker:
            destroy(self.marker)
        for part in self.parts:
            destroy(part)
        self.parts.clear()
        destroy(self)
