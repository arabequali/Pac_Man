"""Main loop and screen switching."""

import time

from src.config.models import Config
from src.engine.engine import GameEngine
from src.scores.highscores import HighscoreManager
from src.ui.graphics import Graphics
from src.ui.renderer import Renderer
from src.ui.screens import (
    GameScreen, HighscoreScreen, InstructionScreen, LoseScreen,
    MainMenuScreen, OptionsScreen, PauseScreen, Screen, WinScreen,
)
from src.ui.sprites import SpriteBuilder, SpriteSet
from src.ui.renderer import MazeLayout

MAX_DT = 0.1  # longest time step, so a slow frame never jumps the game
FRAME_TIME = 1 / 60


class Application:
    """Owns the window, the screens and the main loop."""

    def __init__(self, config: Config, graphics: Graphics,
                 renderer: Renderer) -> None:
        """Create the application. The window opens in run()."""
        self._config = config
        self._graphics = graphics
        self._renderer = renderer
        self._highscores = HighscoreManager(config.highscore_filename_path)
        self._highscores.load()
        self._game: GameScreen | None = None
        self._running = False
        self.screens: dict[str, Screen] = {
            "main_menu": MainMenuScreen(self._highscores),
            "highscores": HighscoreScreen(self._highscores),
            "options": OptionsScreen(config),
            "instructions": InstructionScreen(),
        }
        self.current_screen_name = "main_menu"
        self._last_time = time.monotonic()

    @property
    def config(self) -> Config:
        """The game configuration."""
        return self._config

    @property
    def current_screen(self) -> Screen:
        """The screen shown now."""
        return self.screens[self.current_screen_name]

    def _time_elapsed(self) -> float:
        """Seconds since the last call, capped at MAX_DT."""
        now = time.monotonic()
        elapsed = now - self._last_time
        self._last_time = now
        return min(elapsed, MAX_DT)

    # ---- screen switching ----------------------------------------------

    def _level_graphics(self, engine: GameEngine) -> tuple[MazeLayout,
                                                           SpriteSet]:
        """Build the maze image and the sprites for the current level."""
        layout = self._renderer.get_maze_layout(engine.current_level.maze)
        sprites = SpriteBuilder(self._graphics, layout.cell_size).build()
        return layout, sprites

    def change_screen(self, target: str) -> None:
        """Go to the screen named `target`, building it if needed.

        Raises:
            MazeGenerationError: a new level could not be generated.
        """
        if target == "exit":
            self._running = False
            return
        if target == "game":
            engine = GameEngine(self._config)
            layout, sprites = self._level_graphics(engine)
            self._game = GameScreen(self._config, engine, layout, sprites)
            self.screens["game"] = self._game
        elif target == "level" and self._game is not None:
            self._game.engine.next_level()
            self._game.set_level_graphics(
                *self._level_graphics(self._game.engine))
            self._last_time = time.monotonic()
            return
        elif target == "resume":
            target = "game"
        elif target == "pause" and self._game is not None:
            self.screens["pause"] = PauseScreen(self._game)
        elif target in ("win", "lose") and self._game is not None:
            engine = self._game.engine
            if target == "win":
                self.screens["win"] = WinScreen(engine.score,
                                                self._highscores)
            else:
                reason = ("Time is up!" if engine.time_is_up()
                          else "You have no life left.")
                self.screens["lose"] = LoseScreen(engine.score,
                                                  self._highscores, reason)
            self._game = None
        if target == "main_menu":
            self._game = None
            self.screens.pop("game", None)
            self.screens.pop("pause", None)
        if target not in self.screens:
            return
        self.current_screen_name = target
        self.current_screen.on_enter()
        self._last_time = time.monotonic()

    def handle_events(self, actions: list[str]) -> None:
        """Give each event to the current screen."""
        for action in actions:
            if action == "QUIT":
                self._running = False
                return
            target = self.current_screen.handle_actions(action)
            if target is not None:
                self.change_screen(target)
                if not self._running:
                    return

    def update_and_draw(self) -> None:
        """Update the current screen, then draw one frame."""
        target = self.current_screen.update(self._time_elapsed())
        if target is not None:
            self.change_screen(target)
        self._graphics.clear_window((0, 0, 0))
        self.current_screen.draw(self._graphics)
        self._graphics.update_window()

    def run(self) -> None:
        """Open the window and loop until the player quits."""
        self._graphics.open_window()
        self._running = True
        try:
            while self._running:
                start = time.monotonic()
                self.handle_events(self._graphics.get_actions())
                if not self._running:
                    break
                self.update_and_draw()
                spare = FRAME_TIME - (time.monotonic() - start)
                if spare > 0:
                    time.sleep(spare)
        finally:
            self._graphics.close_window()
