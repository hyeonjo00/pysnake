from collections import deque
import math
import random

from ursina import *
from ursina.models.procedural.circle import Circle


class Player(Entity):
    def __init__(self, **kwargs):
        super().__init__(
            model=Circle(48),
            color=color.rgb32(110, 200, 50),
            scale=(1.8, 1.5, 1),
            position=(0, 0, -0.4),
            collider=None,
            double_sided=True,
            **kwargs,
        )
        self.soft_green = color.rgb32(190, 226, 128)
        self.light_green = color.rgb32(210, 238, 148)
        self.shadow_green = color.rgb32(139, 190, 92)
        self.belly_color = color.rgb32(250, 248, 232)
        self.flower_petal = color.rgb32(255, 224, 112)
        self.flower_center = color.rgb32(247, 181, 42)
        self.base_head_scale = Vec3(1.8, 1.5, 1)
        self.head_color = self.soft_green
        self.color = self.head_color

        self.speed = 5.8
        self.base_speed = self.speed
        self.current_speed = self.speed
        self.target_speed = self.speed
        self.rotation_speed = 215
        self.heading = 90.0
        self.direction = Vec2(0, 1)
        self.velocity = Vec2(0, self.speed)
        self._turn_input = 0.0
        self._turn_velocity = 0.0
        self._boost_was_active = False

        self.body_segments = []
        self.segment_spacing = 0.82
        self.trail = deque()
        self.trail_resolution = 0.035
        self._last_trail_pos = Vec2(self.x, self.y)

        self.alive = True
        self.boost_timer = 0.0
        self.shield_timer = 0.0
        self.score_multiplier_timer = 0.0
        self.score_multiplier = 1
        self._pulse_time = 0.0
        self._eat_pop = 0.0
        self.foods_eaten = 0

        self._build_character_details()
        self._build_initial_body(4)

    def _build_character_details(self):
        self.head_shadow = Entity(
            parent=self,
            model=Circle(48),
            color=color.rgba32(120, 165, 82, 90),
            scale=(1.06, 0.92, 1),
            position=(0.04, -0.05, 0.03),
            double_sided=True,
        )
        self.head_fluff = []
        for x, y, sx, sy in (
            (-0.28, 0.02, 0.56, 0.72),
            (0.28, 0.02, 0.56, 0.72),
            (0.0, 0.20, 0.68, 0.62),
            (0.0, -0.25, 0.72, 0.58),
        ):
            self.head_fluff.append(Entity(
                parent=self,
                model=Circle(28),
                color=self.light_green,
                scale=(sx, sy, 1),
                position=(x, y, -0.015),
                double_sided=True,
            ))

        self.face_muzzle = Entity(
            parent=self,
            model=Circle(36),
            color=self.belly_color,
            scale=(0.46, 0.26, 1),
            position=(0, -0.18, -0.035),
            double_sided=True,
        )
        self.left_eye = Entity(
            parent=self,
            model=Circle(32),
            color=color.rgb32(16, 21, 18),
            scale=(0.16, 0.20, 1),
            position=(-0.23, 0.08, -0.06),
            double_sided=True,
        )
        self.right_eye = Entity(
            parent=self,
            model=Circle(32),
            color=color.rgb32(16, 21, 18),
            scale=(0.16, 0.20, 1),
            position=(0.23, 0.08, -0.06),
            double_sided=True,
        )
        Entity(
            parent=self.left_eye,
            model=Circle(16),
            color=color.white,
            scale=(0.32, 0.32, 1),
            position=(-0.16, 0.18, -0.02),
            double_sided=True,
        )
        Entity(
            parent=self.right_eye,
            model=Circle(16),
            color=color.white,
            scale=(0.32, 0.32, 1),
            position=(-0.16, 0.18, -0.02),
            double_sided=True,
        )
        Entity(
            parent=self.face_muzzle,
            model='quad',
            color=color.rgb32(62, 94, 46),
            scale=(0.08, 0.018, 1),
            position=(-0.10, -0.07, -0.02),
            rotation_z=-18,
            double_sided=True,
        )
        Entity(
            parent=self.face_muzzle,
            model='quad',
            color=color.rgb32(62, 94, 46),
            scale=(0.08, 0.018, 1),
            position=(0.10, -0.07, -0.02),
            rotation_z=18,
            double_sided=True,
        )

        self.flower = Entity(parent=self, position=(0, 0.52, -0.08))
        for angle in range(0, 360, 60):
            rad = math.radians(angle)
            Entity(
                parent=self.flower,
                model=Circle(24),
                color=self.flower_petal,
                scale=(0.24, 0.32, 1),
                position=(math.cos(rad) * 0.17, math.sin(rad) * 0.17, -0.01),
                rotation_z=angle,
                double_sided=True,
            )
        Entity(
            parent=self.flower,
            model=Circle(24),
            color=self.flower_center,
            scale=(0.26, 0.26, 1),
            position=(0, 0, -0.02),
            double_sided=True,
        )

        self.left_cheek = Entity(
            parent=self,
            model=Circle(20),
            color=color.rgba32(255, 230, 210, 120),
            scale=(0.16, 0.08, 1),
            position=(-0.33, -0.08, -0.05),
            double_sided=True,
        )
        self.right_cheek = Entity(
            parent=self,
            model=Circle(20),
            color=color.rgba32(255, 230, 210, 120),
            scale=(0.16, 0.08, 1),
            position=(0.33, -0.08, -0.05),
            double_sided=True,
        )

    @property
    def shielded(self):
        return self.shield_timer > 0

    @property
    def boosted(self):
        return self.boost_timer > 0

    @property
    def multiplier_active(self):
        return self.score_multiplier_timer > 0

    def _build_initial_body(self, count):
        for _ in range(count):
            self._add_segment()
        self._seed_trail()

    def _seed_trail(self):
        self.trail.clear()
        for k in range(260):
            dist = k * self.trail_resolution
            self.trail.append(Vec2(
                self.x - self.direction.x * dist,
                self.y - self.direction.y * dist,
            ))
        self._last_trail_pos = Vec2(self.x, self.y)

    def _add_segment(self):
        idx = len(self.body_segments)
        shade = max(0.72, 1.0 - idx * 0.015)
        size = 0.95 - min(idx * 0.012, 0.20)
        pos = Vec2(self.x, self.y) - self.direction * self.segment_spacing * (idx + 1)
        seg = Entity(
            model=Circle(36),
            color=color.rgb32(int(190 * shade), int(226 * shade), 128),
            scale=(size * 1.04, size * 0.92, 1),
            position=(pos.x, pos.y, -0.2),
            double_sided=True,
        )
        self._decorate_body_segment(seg, idx)
        self.body_segments.append(seg)

    def _decorate_body_segment(self, seg, idx):
        Entity(
            parent=seg,
            model=Circle(24),
            color=color.rgba32(228, 246, 170, 150),
            scale=(0.72, 0.50, 1),
            position=(0, 0.08, -0.015),
            double_sided=True,
        )
        Entity(
            parent=seg,
            model=Circle(24),
            color=self.belly_color,
            scale=(0.40, 0.30, 1),
            position=(0, -0.22, -0.03),
            double_sided=True,
        )
        side = -0.38 if idx % 2 == 0 else 0.38
        Entity(
            parent=seg,
            model=Circle(18),
            color=color.rgba32(250, 248, 232, 210),
            scale=(0.18, 0.30, 1),
            position=(side, -0.02, -0.025),
            double_sided=True,
        )

    def grow(self):
        self._eat_pop = 0.20
        self._add_segment()
        self.foods_eaten += 1
        self.base_speed = min(self.base_speed + 0.025, 8.4)
        self.target_speed = max(self.target_speed, self.base_speed)

    def apply_powerup(self, kind):
        if kind == 'speed':
            self.boost_timer = max(self.boost_timer, 6.0)
        elif kind == 'shield':
            self.shield_timer = max(self.shield_timer, 8.0)
        elif kind == 'multiplier':
            self.score_multiplier_timer = max(self.score_multiplier_timer, 10.0)
            self.score_multiplier = 2

    @staticmethod
    def _exp_step(rate, dt):
        return 1.0 - math.exp(-rate * dt)

    @staticmethod
    def _ease_out_cubic(x):
        x = min(max(x, 0.0), 1.0)
        return 1.0 - pow(1.0 - x, 3)

    def update(self):
        if not self.alive:
            return

        dt = time.dt
        self._update_powerups(dt)
        self._update_movement(dt)
        self._wrap_world()
        self._record_trail()
        self._update_body()
        self._update_visual_state(dt)

    def _update_movement(self, dt):
        turn = 0
        if held_keys['a'] or held_keys['left arrow']:
            turn += 1
        if held_keys['d'] or held_keys['right arrow']:
            turn -= 1

        response = 34.0 if turn else 38.0
        self._turn_input = lerp(self._turn_input, turn, self._exp_step(response, dt))
        if abs(self._turn_input) < 0.001 and not turn:
            self._turn_input = 0.0

        turn_strength = self._ease_out_cubic(abs(self._turn_input))
        self._turn_velocity = math.copysign(turn_strength, self._turn_input) if turn_strength else 0.0
        self.heading += self._turn_velocity * self.rotation_speed * dt

        rad = math.radians(self.heading)
        self.direction = Vec2(math.cos(rad), math.sin(rad)).normalized()

        move_speed = self.base_speed * (1.25 if self.boosted else 1.0)
        if held_keys['w'] or held_keys['up arrow']:
            move_speed *= 1.25
        if held_keys['s'] or held_keys['down arrow']:
            move_speed *= 0.65

        self.target_speed = move_speed
        accel = 18.0 if self.target_speed > self.current_speed else 12.0
        self.current_speed = lerp(self.current_speed, self.target_speed, self._exp_step(accel, dt))
        self.speed = self.current_speed
        self.velocity = self.direction * self.current_speed

        self.x += self.velocity.x * dt
        self.y += self.velocity.y * dt
        self.rotation_z = self.heading - 90

    def _wrap_world(self):
        bound = 39
        wrapped = False
        if self.x > bound:
            self.x = -bound
            wrapped = True
        elif self.x < -bound:
            self.x = bound
            wrapped = True
        if self.y > bound:
            self.y = -bound
            wrapped = True
        elif self.y < -bound:
            self.y = bound
            wrapped = True
        if wrapped:
            self._seed_trail()

    def _update_powerups(self, dt):
        self.boost_timer = max(0.0, self.boost_timer - dt)
        self.shield_timer = max(0.0, self.shield_timer - dt)
        self.score_multiplier_timer = max(0.0, self.score_multiplier_timer - dt)
        if self.score_multiplier_timer <= 0:
            self.score_multiplier = 1

    def _update_visual_state(self, dt):
        self._pulse_time += dt
        self._eat_pop = max(0.0, self._eat_pop - dt)
        idle = math.sin(self._pulse_time * 4.0) * 0.025
        eat = (self._eat_pop / 0.20) ** 2 * 0.16 if self._eat_pop > 0 else 0.0
        squash = Vec3(idle + eat, -idle * 0.4 + eat * 0.35, 0)

        if self.shielded:
            shield_pulse = 0.04 * math.sin(self._pulse_time * 10)
            self.color = color.rgb32(164, 224, 210)
            self.scale = self.base_head_scale + squash + Vec3(shield_pulse, shield_pulse, 0)
        elif self.boosted:
            self.color = color.rgb32(218, 232, 118)
            self.scale = self.base_head_scale + squash + Vec3(0.06, 0.02, 0)
        elif self.multiplier_active:
            self.color = color.rgb32(224, 226, 112)
            self.scale = self.base_head_scale + squash
        else:
            self.color = self.head_color
            self.scale = self.base_head_scale + squash

        flower_bob = math.sin(self._pulse_time * 5.0) * 0.025
        self.flower.y = 0.52 + flower_bob
        blink = math.sin(self._pulse_time * 1.7)
        eye_y = 0.07 if blink > 0.96 else 0.20
        self.left_eye.scale_y = eye_y
        self.right_eye.scale_y = eye_y

    def _record_trail(self):
        head = Vec2(self.x, self.y)
        delta = head - self._last_trail_pos
        dist = delta.length()
        if dist >= self.trail_resolution:
            steps = int(dist / self.trail_resolution)
            for i in range(1, steps + 1):
                self.trail.appendleft(self._last_trail_pos + delta * (i / steps))
            self._last_trail_pos = head

        needed = int((len(self.body_segments) + 2) * self.segment_spacing / self.trail_resolution) + 80
        while len(self.trail) > needed:
            self.trail.pop()

    def _update_body(self):
        if len(self.trail) < 2:
            return

        prev_pos = Vec2(self.x, self.y)
        prev_heading = self.heading
        for i, seg in enumerate(self.body_segments):
            placed = self._walk_trail((i + 1) * self.segment_spacing)
            if placed is None:
                placed = prev_pos - self.direction * self.segment_spacing

            seg.x = placed.x
            seg.y = placed.y

            delta = prev_pos - placed
            if delta.length_squared() > 0.0001:
                seg.rotation_z = math.degrees(math.atan2(delta.y, delta.x)) - 90
            else:
                seg.rotation_z = prev_heading - 90

            prev_pos = placed
            prev_heading = seg.rotation_z + 90

    def _walk_trail(self, target_dist):
        prev = Vec2(self.x, self.y)
        accumulated = 0.0
        for point in self.trail:
            segment = point - prev
            length = segment.length()
            if length < 0.00001:
                prev = point
                continue
            if accumulated + length >= target_dist:
                return prev + segment * ((target_dist - accumulated) / length)
            accumulated += length
            prev = point
        return None

    def die(self):
        self.alive = False
        self.color = color.gray
        for i, seg in enumerate(self.body_segments):
            seg.color = color.dark_gray
            angle = random.uniform(0, math.pi * 2)
            dist = 0.5 + i * 0.15
            seg.animate_position(
                Vec3(seg.x + math.cos(angle) * dist, seg.y + math.sin(angle) * dist, seg.z),
                duration=0.45, curve=curve.out_cubic,
            )
            seg.animate_scale(0.01, duration=0.55, curve=curve.in_cubic)

    def cleanup(self):
        for seg in self.body_segments:
            destroy(seg)
        self.body_segments.clear()
        self.trail.clear()
        destroy(self)
