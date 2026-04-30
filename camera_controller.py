import math

from ursina import *


class CameraController:
    def __init__(self, target, view_size=26):
        self.target = target
        self.base_view = view_size
        self.view_size = view_size
        self.shake = 0.0
        self.lead_amount = 2.0
        self._smooth_x = target.x
        self._smooth_y = target.y

        camera.orthographic = True
        camera.fov = self.view_size
        camera.rotation = Vec3(0, 0, 0)
        camera.position = Vec3(target.x, target.y, -20)

    def add_shake(self, amount=0.35):
        self.shake = min(1.2, self.shake + amount)

    def update(self):
        if not self.target:
            return

        dt = time.dt

        speed_ratio = min(1.0, self.target.current_speed / 10.0)
        target_fov = self.base_view + speed_ratio * 3.5
        self.view_size += (target_fov - self.view_size) * min(1.0, dt * 3.0)

        lead_x = self.target.x + self.target.direction.x * self.lead_amount * speed_ratio
        lead_y = self.target.y + self.target.direction.y * self.lead_amount * speed_ratio

        follow_speed = 8.0
        t = 1.0 - math.exp(-follow_speed * dt)
        self._smooth_x += (lead_x - self._smooth_x) * t
        self._smooth_y += (lead_y - self._smooth_y) * t

        shake_x = 0
        shake_y = 0
        if self.shake > 0:
            intensity = self.shake * self.shake
            shake_x = math.sin(time.time() * 71) * intensity * 0.22
            shake_y = math.cos(time.time() * 67) * intensity * 0.22
            self.shake = max(0.0, self.shake - dt * 3.2)

        camera.orthographic = True
        camera.fov = self.view_size
        camera.rotation = Vec3(0, 0, 0)
        camera.position = Vec3(
            self._smooth_x + shake_x,
            self._smooth_y + shake_y,
            -20,
        )
