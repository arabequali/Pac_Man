"""Every screen of the game.

A screen reacts to key presses (handle_actions), advances with time
(update) and draws itself (draw). To go to another screen, handle_actions
or update returns that screen's name ("game", "pause", "main_menu", ...).
Screens never know each other: the Application does the switching.
"""

from abc import ABC, abstractmethod

from src.config.models import Config
from src.engine.engine import GameEngine
from src.maze.maze import Direction
from src.scores.highscores import (
    MAX_NAME_LENGTH, HighscoreManager, is_valid_name,
)
from src.ui.graphics import Color, Graphics
from src.ui.renderer import MazeLayout
from src.ui.sprites import SpriteSet

MOVE_INTERVAL = 0.2  # seconds for Pac-Man and the ghosts to move one cell

WHITE: Color = (255, 255, 255)
GREY: Color = (110, 110, 110)
YELLOW: Color = (255, 255, 0)
RED: Color = (255, 80, 80)

DIRECTION_KEYS: dict[str, Direction] = {
    "KEYDOWN_UP": Direction.NORTH,
    "KEYDOWN_W": Direction.NORTH,
    "KEYDOWN_Z": Direction.NORTH,
    "KEYDOWN_RIGHT": Direction.EAST,
    "KEYDOWN_D": Direction.EAST,
    "KEYDOWN_DOWN": Direction.SOUTH,
    "KEYDOWN_S": Direction.SOUTH,
    "KEYDOWN_LEFT": Direction.WEST,
    "KEYDOWN_A": Direction.WEST,
    "KEYDOWN_Q": Direction.WEST,
}

CHEAT_HELP = ("CHEATS  N: next level  I: invincible  F: freeze ghosts  "
              "L: +1 life  P: power-up  T: +30 s")


class Screen(ABC):
    """Base class for all screens."""

    @abstractmethod
    def handle_actions(self, action: str) -> str | None:
        """React to one key press; return the next screen name or None."""

    def update(self, time_elapsed: float) -> str | None:
        """Advance with time; return the next screen name or None."""
        return None

    @abstractmethod
    def draw(self, graphics: Graphics) -> None:
        """Draw the screen."""

    def on_enter(self) -> None:
        """Called when the screen becomes the current one."""


class MenuScreen(Screen):
    """A screen with a vertical list of choices."""

    def __init__(self, title: str, options: list[str]) -> None:
        """Create a menu with a title and its choices."""
        self._title = title
        self._options = options
        self._selected = 0

    @property
    def selected(self) -> str:
        """The highlighted choice."""
        return self._options[self._selected]

    def move_selection(self, action: str) -> None:
        """Move the highlight with Up/Down (or W/S, Z/S)."""
        if action in ("KEYDOWN_UP", "KEYDOWN_W", "KEYDOWN_Z"):
            self._selected = (self._selected - 1) % len(self._options)
        elif action in ("KEYDOWN_DOWN", "KEYDOWN_S"):
            self._selected = (self._selected + 1) % len(self._options)

    def draw_options(self, graphics: Graphics, top: int) -> None:
        """Draw the choices, the highlighted one in yellow."""
        y = top
        for i, option in enumerate(self._options):
            text = f"> {option} <" if i == self._selected else option
            color = YELLOW if i == self._selected else GREY
            y += graphics.draw_centered(y, text, 40, color) + 15

    def draw(self, graphics: Graphics) -> None:
        """Draw the title and the choices."""
        height = graphics.get_window_size()[1]
        graphics.draw_centered(height // 6, self._title, 120, YELLOW)
        self.draw_options(graphics, height // 2 - 60)


class MainMenuScreen(MenuScreen):
    """First screen: start, highscores, instructions, options, exit."""

    TARGETS = {
        "Start Game": "game",
        "Highscores": "highscores",
        "Instructions": "instructions",
        "Options": "options",
        "Exit": "exit",
    }

    def __init__(self, highscore_manager: HighscoreManager) -> None:
        """Create the main menu."""
        super().__init__("PAC-MAN", list(self.TARGETS))
        self._highscores = highscore_manager

    def handle_actions(self, action: str) -> str | None:
        """Move in the menu, Enter to choose, Escape to quit."""
        self.move_selection(action)
        if action == "KEYDOWN_RETURN":
            return self.TARGETS[self.selected]
        if action == "KEYDOWN_ESCAPE":
            return "exit"
        return None

    def draw(self, graphics: Graphics) -> None:
        """Draw the menu and the best score."""
        super().draw(graphics)
        entries = self._highscores.entries
        if entries:
            best = f"Best score: {entries[0].name}  {entries[0].score}"
            height = graphics.get_window_size()[1]
            graphics.draw_centered(height // 6 + 110, best, 32, WHITE)


class HighscoreScreen(Screen):
    """The top 10 scores."""

    def __init__(self, highscore_manager: HighscoreManager) -> None:
        """Create the screen."""
        self._highscores = highscore_manager

    def on_enter(self) -> None:
        """Reload the file each time the screen is opened."""
        self._highscores.load()

    def handle_actions(self, action: str) -> str | None:
        """Escape or Enter goes back to the main menu."""
        if action in ("KEYDOWN_ESCAPE", "KEYDOWN_RETURN"):
            return "main_menu"
        return None

    def draw(self, graphics: Graphics) -> None:
        """Draw the table."""
        y = 60
        y += graphics.draw_centered(y, "HIGHSCORES - TOP 10", 70, YELLOW) + 30
        entries = self._highscores.entries
        if not entries:
            graphics.draw_centered(y, "No score yet.", 36, GREY)
        for rank, entry in enumerate(entries, start=1):
            line = f"{rank:>2}.  {entry.name:<10}  {entry.score:>8}"
            y += graphics.draw_centered(y, line, 40, WHITE) + 10
        height = graphics.get_window_size()[1]
        graphics.draw_centered(height - 60, "Escape: back", 30, GREY)


class InstructionScreen(Screen):
    """Controls and rules of the game."""

    LINES = [
        ("CONTROLS", YELLOW),
        ("Move: arrow keys, WASD or ZQSD", WHITE),
        ("Pause: Escape (or P when cheat mode is off)", WHITE),
        ("Menus: Up / Down to choose, Enter to confirm, Escape to go back",
         WHITE),
        ("", WHITE),
        ("RULES", YELLOW),
        ("Eat every pellet of the maze to finish the level.", WHITE),
        ("Small pellet: points. Big pellet in a corner: points, and the "
         "ghosts become blue.", WHITE),
        ("Blue ghosts run away and can be eaten for extra points. "
         "They come back after a while.", WHITE),
        ("Touching a normal ghost costs a life. No life left: game over.",
         WHITE),
        ("Each level has a time limit: when it reaches 0, the game is over.",
         WHITE),
        ("Finish every level to win. Score and lives are kept between "
         "levels.", WHITE),
        ("At the end, type your name to enter the top 10.", WHITE),
        ("", WHITE),
        ("CHEAT MODE (set \"cheat_mode\": true in the config or in Options)",
         YELLOW),
        ("N: next level   I: invincible   F: freeze ghosts", WHITE),
        ("L: extra life   P: power-up   T: +30 seconds", WHITE),
    ]

    def handle_actions(self, action: str) -> str | None:
        """Escape or Enter goes back to the main menu."""
        if action in ("KEYDOWN_ESCAPE", "KEYDOWN_RETURN"):
            return "main_menu"
        return None

    def draw(self, graphics: Graphics) -> None:
        """Draw the help text."""
        y = 50
        for text, color in self.LINES:
            y += graphics.draw_centered(y, text, 34, color) + 8
        height = graphics.get_window_size()[1]
        graphics.draw_centered(height - 60, "Escape: back", 30, GREY)


class OptionsScreen(Screen):
    """Change the configuration for this session (the file is unchanged)."""

    def __init__(self, config: Config) -> None:
        """Create the screen for a configuration."""
        self._config = config
        self._options = config.adjustable_keys() + ["Back"]
        self._selected = 0

    def handle_actions(self, action: str) -> str | None:
        """Up/Down to choose, Left/Right to change, Escape to go back."""
        if action == "KEYDOWN_UP":
            self._selected = (self._selected - 1) % len(self._options)
        elif action == "KEYDOWN_DOWN":
            self._selected = (self._selected + 1) % len(self._options)
        elif action in ("KEYDOWN_RIGHT", "KEYDOWN_LEFT"):
            name = self._options[self._selected]
            if name != "Back":
                self._config.adjust(name, action == "KEYDOWN_RIGHT")
        elif action == "KEYDOWN_RETURN":
            if self._options[self._selected] == "Back":
                return "main_menu"
        elif action == "KEYDOWN_ESCAPE":
            return "main_menu"
        return None

    def draw(self, graphics: Graphics) -> None:
        """Draw every setting with its value."""
        y = 40
        y += graphics.draw_centered(y, "OPTIONS", 70, YELLOW) + 20
        for i, name in enumerate(self._options):
            color = YELLOW if i == self._selected else GREY
            if name == "Back":
                text = name
            else:
                label = name.replace("_", " ").capitalize()
                text = f"{label}: {self._config.value_text(name)}"
            y += graphics.draw_centered(y, text, 34, color) + 6
        graphics.draw_centered(
            y + 20, "Left / Right: change   Escape: back "
            "(changes last until the game is closed)", 28, GREY)


class GameScreen(Screen):
    """The maze, the characters and the HUD."""

    def __init__(self, config: Config, game_engine: GameEngine,
                 maze_layout: MazeLayout, sprite_set: SpriteSet) -> None:
        """Create the game view for a running game."""
        self._config = config
        self.engine = game_engine
        self.maze_layout = maze_layout
        self.sprite_set = sprite_set
        self._next_direction: Direction | None = None
        self._step_timer = 0.0

    def set_level_graphics(self, maze_layout: MazeLayout,
                           sprite_set: SpriteSet) -> None:
        """Use the layout and sprites of a new level."""
        self.maze_layout = maze_layout
        self.sprite_set = sprite_set
        self._next_direction = None
        self._step_timer = 0.0

    def handle_actions(self, action: str) -> str | None:
        """Directions, pause, and cheats when cheat mode is on."""
        if action == "KEYDOWN_ESCAPE":
            return "pause"
        if action in DIRECTION_KEYS:
            self._next_direction = DIRECTION_KEYS[action]
            return None
        if not self._config.cheat_mode:
            if action == "KEYDOWN_P":
                return "pause"
            return None
        cheats = {
            "KEYDOWN_N": self.engine.cheat_skip_level,
            "KEYDOWN_I": self.engine.cheat_toggle_invincible,
            "KEYDOWN_F": self.engine.cheat_toggle_freeze,
            "KEYDOWN_L": self.engine.cheat_extra_life,
            "KEYDOWN_P": self.engine.cheat_power_up,
            "KEYDOWN_T": self.engine.cheat_add_time,
        }
        if action in cheats:
            cheats[action]()
        return None

    def update(self, time_elapsed: float) -> str | None:
        """Advance the timers, and move one cell every MOVE_INTERVAL."""
        engine = self.engine
        engine.update_timers(time_elapsed)
        if engine.time_is_up() or engine.game_over():
            return "lose"
        self._step_timer += time_elapsed
        if self._step_timer < MOVE_INTERVAL:
            return None
        self._step_timer -= MOVE_INTERVAL
        if engine.current_level.completed():
            return "win" if engine.is_last_level else "level"
        engine.step(self._next_direction)
        self._next_direction = None
        if engine.game_over():
            return "lose"
        return None

    def draw(self, graphics: Graphics) -> None:
        """Draw everything, with characters sliding between cells."""
        self.draw_frame(graphics, min(self._step_timer / MOVE_INTERVAL, 1.0))

    def draw_frame(self, graphics: Graphics, progress: float) -> None:
        """Draw the game, characters at `progress` (0 to 1) of their step."""
        layout = self.maze_layout
        sprites = self.sprite_set
        objects = self.engine.object_set
        graphics.put_image(layout.maze_image, layout.origin_x,
                           layout.origin_y)

        for gum in objects.pacgums:
            if gum.active:
                x, y = layout.convert_maze_coordinates(
                    gum.x, gum.y, sprites.size)
                graphics.put_image(sprites.pacgum, x, y)
        for super_gum in objects.super_pacgums:
            if super_gum.active:
                x, y = layout.convert_maze_coordinates(
                    super_gum.x, super_gum.y, sprites.size)
                graphics.put_image(sprites.super_pacgum, x, y)

        pac = objects.pacman
        x, y = layout.convert_maze_coordinates(
            pac.previous_x + (pac.x - pac.previous_x) * progress,
            pac.previous_y + (pac.y - pac.previous_y) * progress,
            sprites.size)
        graphics.put_image(sprites.get_pacman(pac.direction, pac.mouth_open),
                           x, y)

        for ghost in objects.ghosts:
            x, y = layout.convert_maze_coordinates(
                ghost.previous_x + (ghost.x - ghost.previous_x) * progress,
                ghost.previous_y + (ghost.y - ghost.previous_y) * progress,
                sprites.size)
            image = sprites.get_ghost(ghost.color, ghost.look,
                                      ghost.direction)
            graphics.put_image(image, x, y)

        self.draw_hud(graphics)

    def draw_hud(self, graphics: Graphics) -> None:
        """Score, lives, level and time above the maze; cheats below."""
        engine = self.engine
        parts = [
            f"Score: {engine.score}",
            f"Lives: {engine.lives}",
            f"Level: {engine.level_number}/{self._config.level_count}",
            f"Time: {int(engine.current_level.timer + 0.999)}",
        ]
        layout = self.maze_layout
        hud_y = max(5, layout.origin_y - 45)
        graphics.draw_centered(hud_y, "     ".join(parts), 40, WHITE)
        if not self._config.cheat_mode:
            return
        bottom = layout.origin_y + layout.maze_size + 8
        graphics.draw_centered(bottom, CHEAT_HELP, 26, RED)
        active = [name for name, on in (
            ("INVINCIBLE", engine.invincible),
            ("GHOSTS FROZEN", engine.ghosts_frozen),
        ) if on]
        if active:
            graphics.draw_centered(bottom + 24, "  ".join(active), 26, RED)


class PauseScreen(MenuScreen):
    """Resume, or leave the game, over a frozen image of the game."""

    TARGETS = {"Resume": "resume", "Main Menu": "main_menu"}

    def __init__(self, game_screen: GameScreen) -> None:
        """Create the pause menu over a game."""
        super().__init__("PAUSE", list(self.TARGETS))
        self._game_screen = game_screen

    def handle_actions(self, action: str) -> str | None:
        """Up/Down, Enter to choose, Escape to resume."""
        self.move_selection(action)
        if action == "KEYDOWN_RETURN":
            return self.TARGETS[self.selected]
        if action == "KEYDOWN_ESCAPE":
            return "resume"
        return None

    def draw(self, graphics: Graphics) -> None:
        """Draw the frozen game and the menu over it."""
        self._game_screen.draw_frame(graphics, 1.0)
        height = graphics.get_window_size()[1]
        graphics.draw_centered(height // 3, "PAUSE", 120, YELLOW)
        self.draw_options(graphics, height // 2)


class EndScreen(Screen):
    """Final score and name entry, shared by victory and game over."""

    def __init__(self, title: str, message: str, score: int,
                 highscore_manager: HighscoreManager) -> None:
        """Create the end screen for a final score."""
        self._title = title
        self._message = message
        self.score = score
        self._highscores = highscore_manager
        self._qualifies = highscore_manager.qualifies(score)
        self.name: str = ""
        self._error: str = ""

    def handle_actions(self, action: str) -> str | None:
        """Type a name, Backspace to erase, Enter to save, Escape to skip."""
        if action == "KEYDOWN_ESCAPE":
            return "main_menu"
        if action == "KEYDOWN_RETURN":
            return self._save()
        if not self._qualifies:
            return None
        if action == "KEYDOWN_BACKSPACE":
            self.name = self.name[:-1]
        elif len(self.name) < MAX_NAME_LENGTH:
            key = action.removeprefix("KEYDOWN_")
            if key == "SPACE":
                key = " "
            if len(key) == 1 and key.isascii() and (key.isalnum()
                                                    or key == " "):
                self.name += key
        self._error = ""
        return None

    def _save(self) -> str | None:
        """Save the name, or explain why it cannot be saved."""
        if not self._qualifies:
            return "main_menu"
        name = self.name.strip()
        if not is_valid_name(name):
            self._error = "Type a name first (letters, digits, spaces)."
            return None
        self._highscores.add(name, self.score)
        return "main_menu"

    def draw(self, graphics: Graphics) -> None:
        """Draw the title, the score and the name prompt."""
        y = graphics.get_window_size()[1] // 6
        y += graphics.draw_centered(y, self._title, 120, YELLOW) + 10
        y += graphics.draw_centered(y, self._message, 40, WHITE) + 40
        y += graphics.draw_centered(y, f"Final score: {self.score}",
                                    70, WHITE) + 50
        if self._qualifies:
            y += graphics.draw_centered(
                y, f"Enter your name ({MAX_NAME_LENGTH} characters max):",
                40, WHITE) + 15
            y += graphics.draw_centered(y, f"[ {self.name:<10} ]",
                                        70, YELLOW) + 15
            if self._error:
                y += graphics.draw_centered(y, self._error, 32, RED)
            help_text = "Enter: save   Escape: skip"
        else:
            y += graphics.draw_centered(
                y, "This score does not enter the top 10.", 40, GREY)
            help_text = "Enter or Escape: main menu"
        height = graphics.get_window_size()[1]
        graphics.draw_centered(height - 80, help_text, 34, GREY)


class WinScreen(EndScreen):
    """Shown when every level is completed."""

    def __init__(self, score: int,
                 highscore_manager: HighscoreManager) -> None:
        """Create the victory screen."""
        super().__init__("YOU WIN!", "Congratulations, you cleared every "
                         "level!", score, highscore_manager)


class LoseScreen(EndScreen):
    """Shown when no life or no time is left."""

    def __init__(self, score: int, highscore_manager: HighscoreManager,
                 reason: str) -> None:
        """Create the game over screen."""
        super().__init__("GAME OVER", reason, score, highscore_manager)
