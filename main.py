from ursina import *
from game_manager import GameManager

app = Ursina(
    title='PySnake 2D',
    borderless=False,
    fullscreen=False,
    size=(1280, 720),
)

window.color = color.rgb32(8, 10, 18)
window.exit_button.visible = False
window.fps_counter.enabled = True

game = GameManager()

app.run()
