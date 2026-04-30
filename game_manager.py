from ursina import *
from player import Player
from enemy import Enemy
from food import Food
from camera_controller import CameraController
from ursina.models.procedural.circle import Circle
import math
import random


def _xy_distance_sq(a, b):
    dx = a.x - b.x
    dy = a.y - b.y
    return dx * dx + dy * dy


class GameManager(Entity):

    def __init__(self):
        super().__init__()
        self.score = 0
        self.high_score = 0
        self.game_active = False
        self.elapsed_time = 0.0
        self.combo = 0
        self.combo_timer = 0.0
        self.enemies = []
        self.foods = []
        self.effects = []
        self.player = None
        self.cam_ctrl = None
        self.enemy_timer = 0
        self.enemy_interval = 6
        self.food_count = 8
        self._space_pressed = False

        self._score_pop = 0.0
        self._combo_pop = 0.0
        self._prev_combo = 0
        self._display_score = 0.0
        self._enemies_defeated = 0
        self._is_new_best = False
        self._go_transition = 0.0
        self._start_transition = 0.0
        self._hud_transition = 0.0

        self._flash_timer = 0.0
        self._flash_duration = 0.0
        self._flash_rgb = (255, 255, 255)
        self._flash_intensity = 0

        self._build_ground()
        self._build_ui()
        self._show_start_screen()

    def _build_ground(self):
        self.ground = Entity(
            model='quad', texture='white_cube',
            color=color.rgb32(16, 78, 36),
            scale=(80, 80, 1), position=(0, 0, 0.4),
            double_sided=True,
        )
        self.grid = Entity(
            model='quad', texture='white_cube',
            color=color.rgba32(255, 255, 255, 10),
            scale=(80.1, 80.1, 1), position=(0, 0, 0.39),
            double_sided=True,
        )
        wall_specs = [
            ((0, 40.5, 0.35), (81, 0.7, 1)),
            ((0, -40.5, 0.35), (81, 0.7, 1)),
            ((40.5, 0, 0.35), (0.7, 81, 1)),
            ((-40.5, 0, 0.35), (0.7, 81, 1)),
        ]
        for pos, sc in wall_specs:
            Entity(model='quad', color=color.rgb32(10, 48, 38),
                   position=pos, scale=sc, double_sided=True)
        glow_specs = [
            ((0, 39.5, 0.345), (80, 2.2, 1)),
            ((0, -39.5, 0.345), (80, 2.2, 1)),
            ((39.5, 0, 0.345), (2.2, 80, 1)),
            ((-39.5, 0, 0.345), (2.2, 80, 1)),
        ]
        for pos, sc in glow_specs:
            Entity(model='quad', color=color.rgba32(0, 180, 100, 14),
                   position=pos, scale=sc, double_sided=True)
        for cx, cy in [(-40, 40), (40, 40), (40, -40), (-40, -40)]:
            Entity(model='quad', color=color.rgba32(0, 255, 136, 35),
                   scale=(1.0, 1.0, 1), position=(cx, cy, 0.34), double_sided=True)

    def _build_ui(self):
        ui_bg_z = 0.1
        ui_panel_z = 0.05
        ui_decor_z = 0.02
        ui_text_z = -0.05

        # ---- START SCREEN ----
        self.start_overlay = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(4, 4, 12, 218),
            scale=(3, 2), z=ui_bg_z, visible=False,
        )
        self._ambient = []
        for _ in range(16):
            sz = random.uniform(0.003, 0.013)
            p_ent = Entity(
                parent=camera.ui, model=Circle(10),
                color=color.rgba32(0, 255, 136, random.randint(4, 16)),
                scale=(sz, sz),
                position=(random.uniform(-0.88, 0.88), random.uniform(-0.48, 0.48)),
                z=0.08, visible=False,
            )
            p_ent._vx = random.uniform(-0.018, 0.018)
            p_ent._vy = random.uniform(-0.008, 0.012)
            self._ambient.append(p_ent)

        self.title_glow = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(0, 255, 136, 15),
            scale=(0.54, 0.008), position=(0, 0.105),
            z=ui_decor_z, visible=False,
        )
        self.title_text = Text(
            parent=camera.ui, text='PYSNAKE', scale=5.6,
            color=color.rgb32(0, 255, 136),
            origin=(0, 0), position=(0, 0.175, ui_text_z), visible=False,
        )
        self.title_sub = Text(
            parent=camera.ui, text='2 D', scale=2.0,
            color=color.rgba32(180, 195, 220, 180),
            origin=(0, 0), position=(0, 0.078, ui_text_z), visible=False,
        )
        self.title_rule = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(0, 255, 136, 50),
            scale=(0.28, 0.0015), position=(0, 0.03),
            z=ui_decor_z, visible=False,
        )
        self.start_prompt = Text(
            parent=camera.ui, text='PRESS  SPACE  TO  START', scale=1.25,
            color=color.rgba32(225, 230, 255, 230),
            origin=(0, 0), position=(0, -0.065, ui_text_z), visible=False,
        )
        self.controls_text = Text(
            parent=camera.ui,
            text='A / D  TURN     W / S  SPEED     COLLECT  POWER-UPS',
            scale=0.62,
            color=color.rgba32(65, 72, 95, 130),
            origin=(0, 0), position=(0, -0.155, ui_text_z), visible=False,
        )
        self.version_text = Text(
            parent=camera.ui, text='v1.0', scale=0.45,
            color=color.rgba32(35, 40, 55, 90),
            origin=(0, 0), position=(0, -0.44, ui_text_z), visible=False,
        )
        self._start_els = [
            self.start_overlay, self.title_glow, self.title_text,
            self.title_sub, self.title_rule, self.start_prompt,
            self.controls_text, self.version_text,
        ]

        # ---- HUD - score panel (top-left) ----
        self.hud_panel = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(5, 7, 14, 172),
            scale=(0.285, 0.185), position=(-0.75, 0.405),
            z=ui_panel_z, visible=False,
        )
        self.hud_shadow = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(0, 0, 0, 48),
            scale=(0.295, 0.195), position=(-0.746, 0.399),
            z=ui_panel_z + 0.01, visible=False,
        )
        self.hud_accent = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(0, 255, 170, 135),
            scale=(0.003, 0.155), position=(-0.892, 0.405),
            z=ui_decor_z, visible=False,
        )
        self.score_label = Text(
            parent=camera.ui, text='SCORE', position=(-0.874, 0.482, ui_text_z),
            scale=0.58, color=color.rgba32(95, 112, 140, 172),
            origin=(-0.5, 0), visible=False,
        )
        self.score_text = Text(
            parent=camera.ui, text='0', position=(-0.873, 0.445, ui_text_z),
            scale=2.8, color=color.rgb32(0, 255, 170),
            origin=(-0.5, 0), visible=False,
        )
        self.best_label = Text(
            parent=camera.ui, text='BEST', position=(-0.873, 0.405, ui_text_z),
            scale=0.48, color=color.rgba32(55, 62, 82, 130),
            origin=(-0.5, 0), visible=False,
        )
        self.best_text = Text(
            parent=camera.ui, text='0', position=(-0.873, 0.388, ui_text_z),
            scale=0.82, color=color.rgba32(140, 150, 172, 175),
            origin=(-0.5, 0), visible=False,
        )
        self.wave_pill = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(0, 175, 235, 18),
            scale=(0.085, 0.021), position=(-0.833, 0.358),
            z=ui_panel_z, visible=False,
        )
        self.wave_text = Text(
            parent=camera.ui, text='WAVE 1', position=(-0.833, 0.359, ui_text_z),
            scale=0.55, color=color.rgba32(0, 195, 255, 180),
            origin=(0, 0), visible=False,
        )
        self.time_text = Text(
            parent=camera.ui, text='00:00', position=(-0.698, 0.359, ui_text_z),
            scale=0.5, color=color.rgba32(120, 132, 158, 135),
            origin=(0, 0), visible=False,
        )
        self.length_icon = Text(
            parent=camera.ui, text='~', position=(-0.86, 0.332, ui_text_z),
            scale=0.5, color=color.rgba32(0, 255, 170, 120),
            origin=(-0.5, 0), visible=False,
        )
        self.length_text = Text(
            parent=camera.ui, text='4', position=(-0.84, 0.332, ui_text_z),
            scale=0.5, color=color.rgba32(120, 132, 158, 135),
            origin=(-0.5, 0), visible=False,
        )

        self._hud_static = [
            self.hud_shadow, self.hud_panel, self.hud_accent,
            self.score_label, self.score_text,
            self.best_label, self.best_text,
            self.wave_pill, self.wave_text,
            self.time_text, self.length_icon, self.length_text,
        ]

        # combo (center-top)
        self.combo_bg = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(0, 200, 255, 0),
            scale=(0.14, 0.038), position=(0, 0.435),
            z=ui_panel_z, visible=False,
        )
        self.combo_text = Text(
            parent=camera.ui, text='', position=(0, 0.436, ui_text_z),
            scale=1.8, color=color.rgba32(0, 230, 255, 0),
            origin=(0, 0), visible=False,
        )

        # ---- HUD - power-up indicators (top-right) ----
        self._pu_items = {}
        self.power_shadow = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(0, 0, 0, 42),
            scale=(0.215, 0.175), position=(0.792, 0.410),
            z=ui_panel_z + 0.01, visible=False,
        )
        self.power_panel = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(5, 7, 14, 155),
            scale=(0.205, 0.165), position=(0.788, 0.416),
            z=ui_panel_z, visible=False,
        )
        self.power_title = Text(
            parent=camera.ui, text='STATUS', position=(0.704, 0.488, ui_text_z),
            scale=0.52, color=color.rgba32(95, 112, 140, 165),
            origin=(-0.5, 0), visible=False,
        )
        _pu_cfg = [
            ('shield', 'SHIELD', color.rgba32(0, 185, 255, 225), color.rgba32(0, 185, 255, 18)),
            ('boost', 'BOOST', color.rgba32(0, 255, 170, 225), color.rgba32(0, 255, 170, 18)),
            ('multiplier', 'x2', color.rgba32(255, 218, 55, 225), color.rgba32(255, 218, 55, 18)),
        ]
        for idx, (key, label, tc, bgc) in enumerate(_pu_cfg):
            y = 0.454 - idx * 0.043
            bg = Entity(
                parent=camera.ui, model='quad', color=bgc,
                scale=(0.165, 0.030), position=(0.79, y),
                z=ui_panel_z, visible=False,
            )
            dot = Entity(
                parent=camera.ui, model=Circle(18), color=tc,
                scale=(0.007, 0.007), position=(0.714, y + 0.001),
                z=ui_decor_z, visible=False,
            )
            bar = Entity(
                parent=camera.ui, model='quad', color=tc,
                scale=(0.0, 0.004), position=(0.721, y - 0.017),
                origin=(-0.5, 0),
                z=ui_decor_z, visible=False,
            )
            lbl = Text(
                parent=camera.ui, text=label, position=(0.728, y + 0.002, ui_text_z),
                scale=0.52, color=tc, origin=(-0.5, 0), visible=False,
            )
            tmr = Text(
                parent=camera.ui, text='0.0', position=(0.858, y + 0.002, ui_text_z),
                scale=0.52, color=color.rgba32(190, 198, 218, 185),
                origin=(0.5, 0), visible=False,
            )
            self._pu_items[key] = {'bg': bg, 'dot': dot, 'bar': bar, 'label': lbl, 'timer': tmr, 'text_color': tc, 'bg_color': bgc}
        self._power_static = [self.power_shadow, self.power_panel, self.power_title]

        # ---- GAME OVER SCREEN ----
        self.gameover_bg = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(3, 3, 10, 225),
            scale=(3, 2), z=ui_bg_z, visible=False,
        )
        self.gameover_text = Text(
            parent=camera.ui, text='GAME OVER', scale=4.5,
            color=color.rgb32(255, 65, 65),
            origin=(0, 0), position=(0, 0.25, ui_text_z), visible=False,
        )
        self.go_rule = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(255, 65, 65, 40),
            scale=(0.24, 0.0015), position=(0, 0.18),
            z=ui_decor_z, visible=False,
        )
        self.go_panel = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(7, 7, 16, 155),
            scale=(0.38, 0.22), position=(0, 0.005),
            z=ui_panel_z, visible=False,
        )
        self.go_score_label = Text(
            parent=camera.ui, text='SCORE', scale=0.72,
            color=color.rgba32(85, 95, 120, 190),
            origin=(0, 0), position=(0, 0.095, ui_text_z), visible=False,
        )
        self.final_score_text = Text(
            parent=camera.ui, text='0', scale=3.2,
            color=color.rgb32(0, 255, 136),
            origin=(0, 0), position=(0, 0.045, ui_text_z), visible=False,
        )
        self.go_sep = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(85, 90, 115, 30),
            scale=(0.22, 0.001), position=(0, -0.005),
            z=ui_decor_z, visible=False,
        )
        self.go_best_text = Text(
            parent=camera.ui, text='BEST 0', scale=0.95,
            color=color.rgba32(160, 168, 188, 200),
            origin=(0, 0), position=(0, -0.035, ui_text_z), visible=False,
        )
        self.new_best_text = Text(
            parent=camera.ui, text='NEW BEST!', scale=1.4,
            color=color.rgb32(255, 215, 0),
            origin=(0, 0), position=(0, -0.072, ui_text_z), visible=False,
        )
        self.stats_text = Text(
            parent=camera.ui, text='', scale=0.6,
            color=color.rgba32(105, 115, 142, 148),
            origin=(0, 0), position=(0, -0.105, ui_text_z), visible=False,
        )
        self.restart_text = Text(
            parent=camera.ui, text='PRESS  SPACE  TO  RESTART', scale=1.15,
            color=color.rgba32(225, 230, 255, 225),
            origin=(0, 0), position=(0, -0.21, ui_text_z), visible=False,
        )
        self._go_els = [
            self.gameover_bg, self.gameover_text, self.go_rule,
            self.go_panel, self.go_score_label, self.final_score_text,
            self.go_sep, self.go_best_text, self.new_best_text,
            self.stats_text, self.restart_text,
        ]

        # ---- SCREEN FLASH ----
        self._flash = Entity(
            parent=camera.ui, model='quad',
            color=color.rgba32(255, 255, 255, 0),
            scale=(3, 2), z=-0.9, visible=False,
        )

    # ---- FLASH ----
    def _trigger_flash(self, r, g, b, intensity=30, duration=0.12):
        self._flash.visible = True
        self._flash_timer = duration
        self._flash_duration = duration
        self._flash_rgb = (r, g, b)
        self._flash_intensity = intensity

    def _update_flash(self, dt):
        if self._flash_timer > 0:
            self._flash_timer -= dt
            ratio = max(0.0, self._flash_timer / self._flash_duration) if self._flash_duration > 0 else 0
            a = int(self._flash_intensity * ratio * ratio)
            r, g, b = self._flash_rgb
            self._flash.color = color.rgba32(r, g, b, max(0, a))
            if self._flash_timer <= 0:
                self._flash.visible = False

    # ---- SCREEN TRANSITIONS ----
    def _show_start_screen(self):
        for e in self._start_els:
            e.visible = True
        for p in self._ambient:
            p.visible = True
        self._start_transition = 0.0
        camera.orthographic = True
        camera.fov = 24
        camera.rotation = Vec3(0, 0, 0)
        camera.position = Vec3(0, 0, -20)

    def _hide_start_screen(self):
        for e in self._start_els:
            e.visible = False
        for p in self._ambient:
            p.visible = False

    def _show_hud(self):
        self._hud_transition = 0.0
        for e in self._hud_static:
            e.visible = True
        for e in self._power_static:
            e.visible = True
        for entry in self._pu_items.values():
            for key, e in entry.items():
                if key not in ('text_color', 'bg_color'):
                    e.visible = True

    def _hide_hud(self):
        for e in self._hud_static:
            e.visible = False
        for e in self._power_static:
            e.visible = False
        self.combo_text.visible = False
        self.combo_bg.visible = False
        for entry in self._pu_items.values():
            for key, e in entry.items():
                if key not in ('text_color', 'bg_color'):
                    e.visible = False

    def _show_gameover(self):
        self._go_transition = 0.0
        self.gameover_bg.color = color.rgba32(3, 3, 10, 0)

        self.final_score_text.text = str(self.score)
        self.go_best_text.text = f'BEST {self.high_score}'

        mins = int(self.elapsed_time) // 60
        secs = int(self.elapsed_time) % 60
        length = len(self.player.body_segments) if self.player else 0
        self.stats_text.text = f'{mins:02d}:{secs:02d}   |   {length} segments'

        self._hide_hud()
        for e in self._go_els:
            e.visible = True
        self.new_best_text.visible = self._is_new_best

    def _hide_gameover(self):
        for e in self._go_els:
            e.visible = False

    # ---- GAME STATE ----
    def start_game(self):
        self._hide_start_screen()
        self._hide_gameover()

        self.score = 0
        self.elapsed_time = 0.0
        self.combo = 0
        self.combo_timer = 0.0
        self._score_pop = 0.0
        self._combo_pop = 0.0
        self._prev_combo = 0
        self._display_score = 0.0
        self._enemies_defeated = 0
        self._is_new_best = False

        self.score_text.text = '0'
        self.best_text.text = str(self.high_score)
        self.wave_text.text = 'WAVE 1'
        self.combo_text.text = ''
        self.time_text.text = '00:00'
        self.length_text.text = '4'
        self._show_hud()
        self._update_hud(0.0)

        self.enemy_timer = 0
        self.enemy_interval = 6

        self.player = Player()
        self.cam_ctrl = CameraController(self.player)

        for _ in range(self.food_count):
            self.foods.append(self._spawn_food())

        self.game_active = True

    def game_over(self):
        self.game_active = False
        old_high = self.high_score
        self.high_score = max(self.high_score, self.score)
        self._is_new_best = self.score > old_high and self.score > 0
        self.player.die()
        self._spawn_burst(self.player.position, color.red, count=28)
        if self.cam_ctrl:
            self.cam_ctrl.add_shake(0.9)
        self._trigger_flash(255, 50, 50, intensity=50, duration=0.3)
        self._show_gameover()

    def reset(self):
        if self.player:
            self.player.cleanup()
            self.player = None
        for e in self.enemies:
            e.cleanup()
        self.enemies.clear()
        for f in self.foods:
            f.cleanup()
        self.foods.clear()
        for fx in self.effects:
            fx.cleanup()
        self.effects.clear()
        self.cam_ctrl = None
        self.start_game()

    def _add_score(self, amount):
        self.score += amount
        self.high_score = max(self.high_score, self.score)
        self.best_text.text = str(self.high_score)
        self._score_pop = 0.15

    def _difficulty(self):
        return min(18.0, self.elapsed_time / 18.0 + self.score / 120.0)

    # ---- UI ANIMATION ----
    def _update_hud(self, dt):
        self._hud_transition = min(1.0, self._hud_transition + dt * 4.5)
        hud_ease = self._hud_transition * self._hud_transition * (3 - 2 * self._hud_transition)
        self.hud_panel.scale = (0.285 + (1.0 - hud_ease) * 0.018, 0.185 + (1.0 - hud_ease) * 0.012)
        self.hud_shadow.scale = (0.295 + (1.0 - hud_ease) * 0.018, 0.195 + (1.0 - hud_ease) * 0.012)
        self.power_panel.scale = (0.205 + (1.0 - hud_ease) * 0.014, 0.165 + (1.0 - hud_ease) * 0.010)
        self.power_shadow.scale = (0.215 + (1.0 - hud_ease) * 0.014, 0.175 + (1.0 - hud_ease) * 0.010)

        score_diff = self.score - self._display_score
        if abs(score_diff) < 1:
            self._display_score = float(self.score)
        else:
            self._display_score += score_diff * min(1.0, dt * 12.0)
        self.score_text.text = str(int(self._display_score))

        if self._score_pop > 0:
            self._score_pop = max(0.0, self._score_pop - dt)
            t = self._score_pop / 0.15
            self.score_text.scale = 2.8 + t * t * 0.65
        else:
            self.score_text.scale = 2.8

        wave = int(self._difficulty()) + 1
        self.wave_text.text = f'WAVE {wave}'

        mins = int(self.elapsed_time) // 60
        secs = int(self.elapsed_time) % 60
        self.time_text.text = f'{mins:02d}:{secs:02d}'

        if self.player:
            self.length_text.text = str(len(self.player.body_segments))

        if self.combo != self._prev_combo and self.combo > 1:
            self._combo_pop = 0.12
        self._prev_combo = self.combo

        if self.combo_timer > 0 and self.combo > 1:
            self.combo_text.visible = True
            self.combo_bg.visible = True
            self.combo_text.text = f'x{self.combo}'
            fade = min(1.0, self.combo_timer * 2.5)
            a = int(225 * fade)

            if self.combo >= 6:
                cr, cg, cb = 255, 150, 45
            elif self.combo >= 4:
                cr, cg, cb = 255, 218, 55
            else:
                cr, cg, cb = 0, 230, 255

            self.combo_text.color = color.rgba32(cr, cg, cb, a)
            self.combo_bg.color = color.rgba32(cr, cg, cb, int(a * 0.06))
            if self._combo_pop > 0:
                self._combo_pop = max(0.0, self._combo_pop - dt)
                p = self._combo_pop / 0.12
                self.combo_text.scale = 1.8 + p * 0.55
            else:
                self.combo_text.scale = 1.8
        else:
            self.combo_text.visible = False
            self.combo_bg.visible = False

        if self.player:
            pu_map = {
                'shield': (self.player.shielded, self.player.shield_timer, 8.0),
                'boost': (self.player.boosted, self.player.boost_timer, 6.0),
                'multiplier': (self.player.multiplier_active, self.player.score_multiplier_timer, 10.0),
            }
            for key, (active, timer_val, max_time) in pu_map.items():
                entry = self._pu_items[key]
                for entry_key, e in entry.items():
                    if entry_key not in ('text_color', 'bg_color'):
                        e.visible = True
                tc = entry['text_color']
                bgc = entry['bg_color']
                if active:
                    entry['timer'].text = f'{timer_val:.1f}'
                    entry['timer'].color = color.rgba32(210, 218, 235, 205)
                    entry['label'].color = tc
                    entry['dot'].color = tc
                    entry['bg'].color = bgc
                    entry['bar'].color = tc
                    entry['bar'].scale_x += ((max(0.0, timer_val / max_time) * 0.145) - entry['bar'].scale_x) * min(1.0, dt * 14.0)
                    pulse = 1.0 + math.sin(time.time() * 8.0) * 0.12
                    entry['dot'].scale = (0.007 * pulse, 0.007 * pulse)
                else:
                    entry['timer'].text = '--'
                    entry['timer'].color = color.rgba32(82, 92, 112, 120)
                    entry['label'].color = color.rgba32(95, 106, 128, 120)
                    entry['dot'].color = color.rgba32(80, 92, 108, 95)
                    entry['bg'].color = color.rgba32(255, 255, 255, 8)
                    entry['bar'].scale_x += (0.0 - entry['bar'].scale_x) * min(1.0, dt * 14.0)
                    entry['dot'].scale = (0.006, 0.006)

    def _animate_start_screen(self):
        dt = time.dt
        t = time.time()

        if self._start_transition < 1.0:
            self._start_transition = min(1.0, self._start_transition + dt * 1.5)
            fade = self._start_transition
            ease = fade * fade * (3 - 2 * fade)
            self.title_text.scale = 5.6 * ease
            self.title_sub.scale = 2.0 * ease
        else:
            breathe = 1.0 + math.sin(t * 1.2) * 0.012
            self.title_text.scale = 5.6 * breathe

        p = 0.7 + math.sin(t * 1.4) * 0.3
        self.title_glow.color = color.rgba32(0, 255, 136, int(18 * p))
        self.title_glow.scale_x = 0.54 + math.sin(t * 0.7) * 0.03

        a = int(155 + math.sin(t * 2.2) * 80)
        self.start_prompt.color = color.rgba32(225, 230, 255, a)
        self.start_prompt.scale = 1.25 + math.sin(t * 1.8) * 0.03

        for p_ent in self._ambient:
            p_ent.x += p_ent._vx * dt
            p_ent.y += p_ent._vy * dt
            if abs(p_ent.x) > 0.95:
                p_ent._vx *= -1
            if abs(p_ent.y) > 0.55:
                p_ent._vy *= -1

    def _animate_gameover_screen(self):
        dt = time.dt
        t = time.time()

        if self._go_transition < 0.6:
            self._go_transition += dt
            fade = min(1.0, self._go_transition / 0.6)
            ease = fade * fade * (3 - 2 * fade)
            self.gameover_bg.color = color.rgba32(3, 3, 10, int(225 * ease))
            self.gameover_text.scale = 4.5 + (1.0 - ease) * 0.65
            self.go_panel.scale = (0.38 + (1.0 - ease) * 0.045, 0.22 + (1.0 - ease) * 0.025)

        a = int(155 + math.sin(t * 1.8) * 70)
        self.restart_text.color = color.rgba32(225, 230, 255, a)
        self.restart_text.scale = 1.15 + math.sin(t * 1.5) * 0.025

        if self._is_new_best and self.new_best_text.visible:
            glow = 0.7 + math.sin(t * 3.0) * 0.3
            self.new_best_text.color = color.rgba32(255, 215, 0, int(255 * glow))
            self.new_best_text.scale = 1.4 + math.sin(t * 2.0) * 0.08

    # ---- GAMEPLAY HELPERS ----
    def _spawn_food(self):
        for _ in range(24):
            candidate = Food(position=self._random_safe_position())
            if self._is_clear_spawn(candidate.position):
                return candidate
            candidate.cleanup()
        return Food()

    def _random_safe_position(self):
        return Vec3(random.uniform(-35, 35), random.uniform(-35, 35), -0.30)

    def _is_clear_spawn(self, pos):
        if self.player and _xy_distance_sq(pos, self.player.position) < 25:
            return False
        for f in self.foods:
            if _xy_distance_sq(pos, f.position) < 4.0:
                return False
        for e in self.enemies:
            if _xy_distance_sq(pos, e.position) < 16.0:
                return False
        return True

    def _spawn_burst(self, pos, burst_color, count=14):
        self.effects.append(ParticleBurst(pos, burst_color, count=count))

    def _spawn_float_text(self, text, pos, text_color=color.white):
        self.effects.append(FloatingText(text, pos, text_color))

    def _cleanup_finished_effects(self):
        alive = []
        for fx in self.effects:
            if fx.alive:
                alive.append(fx)
            else:
                fx.cleanup()
        self.effects = alive

    def _collect_food(self, food_item):
        self.combo_timer = 2.0
        self.combo += 1
        combo_bonus = max(0, self.combo - 1) * 2
        multiplier = self.player.score_multiplier if self.player else 1
        gained = (food_item.score_value + combo_bonus) * multiplier
        self._add_score(gained)
        self.player.grow()

        if food_item.kind != 'food':
            self.player.apply_powerup(food_item.kind)
            self._trigger_flash(0, 200, 255, intensity=28, duration=0.14)
        else:
            self._trigger_flash(255, 255, 255, intensity=16, duration=0.08)

        burst_count = 18 if food_item.kind != 'food' else 10
        self._spawn_burst(food_item.position, food_item.color, count=burst_count)
        if self.cam_ctrl:
            self.cam_ctrl.add_shake(0.16 if food_item.kind == 'food' else 0.35)

        label = f'+{gained}'
        if self.combo > 1:
            label += f'  x{self.combo}'
        tc = color.rgb32(255, 220, 60) if multiplier > 1 else color.rgba32(220, 255, 220, 255)
        self._spawn_float_text(label, food_item.position, tc)

    # ---- MAIN UPDATE ----
    def update(self):
        self._update_flash(time.dt)

        if not self.game_active:
            if self.start_overlay.visible:
                self._animate_start_screen()
            if self.gameover_bg.visible:
                self._animate_gameover_screen()
            return

        if self.cam_ctrl:
            self.cam_ctrl.update()

        if not self.player:
            return

        dt = time.dt
        self.elapsed_time += dt
        self.combo_timer = max(0.0, self.combo_timer - dt)
        if self.combo_timer <= 0:
            self.combo = 0
        self._cleanup_finished_effects()
        self._update_hud(dt)

        pp = self.player.position
        food_threshold_sq = 0.81
        enemy_threshold_sq = 0.64
        body_threshold_sq = 0.2025

        eaten = []
        for i, f in enumerate(self.foods):
            if _xy_distance_sq(pp, f.position) < food_threshold_sq:
                eaten.append(i)

        for idx in reversed(eaten):
            f = self.foods.pop(idx)
            self._collect_food(f)
            f.cleanup()
            self.foods.append(self._spawn_food())

        for i in range(5, len(self.player.body_segments)):
            if _xy_distance_sq(pp, self.player.body_segments[i].position) < body_threshold_sq:
                self.game_over()
                return

        defeated = []
        for i, e in enumerate(self.enemies):
            if _xy_distance_sq(pp, e.position) < enemy_threshold_sq:
                if self.player.shielded:
                    defeated.append(i)
                else:
                    self.game_over()
                    return

        for idx in reversed(defeated):
            e = self.enemies.pop(idx)
            self._spawn_burst(e.position, color.red, count=22)
            self._spawn_float_text('+25', e.position, color.rgb32(0, 200, 255))
            if self.cam_ctrl:
                self.cam_ctrl.add_shake(0.5)
            e.cleanup()
            self._add_score(25)
            self._enemies_defeated += 1

        if defeated:
            self._trigger_flash(0, 220, 255, intensity=24, duration=0.1)

        self.enemy_timer += dt
        if self.enemy_timer >= self.enemy_interval:
            self.enemy_timer = 0
            diff = self._difficulty()
            self.enemy_interval = max(1.4, 6.0 - diff * 0.28)
            max_enemies = min(14, 3 + int(diff))
            if len(self.enemies) < max_enemies:
                self.enemies.append(Enemy(target=self.player, difficulty=diff))

        target_food = min(14, self.food_count + int(self._difficulty() // 4))
        while len(self.foods) < target_food:
            self.foods.append(self._spawn_food())

    def input(self, key):
        if key == 'escape':
            application.quit()
        if key == 'space':
            if not self.game_active and not self.player:
                self.start_game()
            elif not self.game_active and self.player:
                self.reset()


class ParticleBurst(Entity):
    def __init__(self, position, burst_color, count=12):
        super().__init__()
        self.alive = True
        self.life = 0.55
        self.particles = []
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2.0, 6.5)
            velocity = Vec2(math.cos(angle) * speed, math.sin(angle) * speed)
            particle = Entity(
                model=Circle(12),
                color=burst_color,
                scale=random.uniform(0.08, 0.20),
                position=Vec3(position.x, position.y, -0.65),
                double_sided=True,
            )
            self.particles.append((particle, velocity))

    def update(self):
        if not self.alive:
            return
        dt = time.dt
        self.life -= dt
        alpha = max(0, self.life / 0.55)
        for particle, velocity in self.particles:
            particle.x += velocity.x * dt
            particle.y += velocity.y * dt
            velocity *= max(0.0, 1.0 - dt * 2.8)
            particle.color = Color(particle.color.r, particle.color.g, particle.color.b, alpha)
            particle.scale *= max(0.86, 1.0 - dt * 1.8)
        if self.life <= 0:
            self.alive = False

    def cleanup(self):
        for particle, _ in self.particles:
            destroy(particle)
        self.particles.clear()
        destroy(self)


class FloatingText(Entity):
    def __init__(self, text, position, text_color):
        super().__init__()
        self.alive = True
        self.life = 1.0
        self._max_life = 1.0
        self.shadow = Text(
            parent=scene, text=text,
            position=(0, 0), scale=0.0,
            color=color.rgba32(0, 0, 0, 150), origin=(0, 0),
        )
        self.shadow.world_position = Vec3(position.x + 0.03, position.y + 0.77, -0.74)
        self.label = Text(
            parent=scene, text=text,
            position=(0, 0), scale=0.0,
            color=text_color, origin=(0, 0),
        )
        self.label.world_position = Vec3(position.x, position.y + 0.8, -0.75)

    def update(self):
        if not self.alive:
            return
        dt = time.dt
        self.life -= dt
        t = max(0.0, self.life / self._max_life)

        self.label.y += dt * 1.5
        self.shadow.y += dt * 1.5

        intro = min(1.0, (1.0 - t) * 6.0)
        bounce = 1.0 + math.sin(min(1.0, intro) * math.pi) * 0.12 if intro < 1.0 else 1.0
        target_scale = 1.8 * intro * bounce
        self.label.scale = target_scale
        self.shadow.scale = target_scale

        alpha = min(1.0, t * 2.5)
        self.label.color = Color(self.label.color.r, self.label.color.g, self.label.color.b, alpha)
        self.shadow.color = color.rgba32(0, 0, 0, int(120 * alpha))

        if self.life <= 0:
            self.alive = False

    def cleanup(self):
        destroy(self.shadow)
        destroy(self.label)
        destroy(self)
