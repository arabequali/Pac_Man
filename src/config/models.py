"""Game configuration: every key, its default value and its allowed range."""

from dataclasses import dataclass, field, fields

MAX_MAZE_SIZE = 99


class ConfigError(Exception):
    """Raised when the configuration file cannot be used at all."""


@dataclass(frozen=True)
class Rule:
    """Default value, allowed range and options-screen step of a number."""

    default: int | float
    minimum: int | float
    maximum: int | float
    step: int | float
    integer: bool = True


#  Every numeric key of the configuration file.
NUMBER_RULES: dict[str, Rule] = {
    "level_1_seed": Rule(42, 1, 2_147_483_647, 1),
    "level_size_increase": Rule(2, 0, 8, 1),
    "level_count": Rule(10, 10, 50, 1),
    "level_max_time": Rule(90, 30, 3600, 5),
    "lives": Rule(3, 1, 99, 1),
    "points_per_pacgum": Rule(10, 1, 100_000, 10),
    "points_per_super_pacgum": Rule(50, 1, 100_000, 10),
    "points_per_ghosts": Rule(200, 1, 100_000, 10),
    "power_duration": Rule(10.0, 1.0, 60.0, 0.5, integer=False),
    "ghost_respawn_time": Rule(5.0, 0.0, 60.0, 0.5, integer=False),
}

#  Width and height of the first level (the game uses square mazes).
SIZE_RULE = Rule(15, 11, MAX_MAZE_SIZE, 2)

DEFAULT_HIGHSCORE_FILE = "highscore.json"


@dataclass
class Config:
    """Validated game configuration. Every value is inside its range."""

    level_1_seed: int = 42
    level_1_size: list[int] = field(default_factory=lambda: [15, 15])
    level_size_increase: int = 2
    level_count: int = 10
    level_max_time: int = 90
    lives: int = 3
    points_per_pacgum: int = 10
    points_per_super_pacgum: int = 50
    points_per_ghosts: int = 200
    power_duration: float = 10.0
    ghost_respawn_time: float = 5.0
    cheat_mode: bool = False
    highscore_filename_path: str = DEFAULT_HIGHSCORE_FILE

    def last_level_size(self) -> int:
        """Return the side of the biggest (last) maze, in cells."""
        return (self.level_1_size[0]
                + self.level_size_increase * (self.level_count - 1))

    def fits(self) -> bool:
        """Tell whether the last level stays within MAX_MAZE_SIZE."""
        return self.last_level_size() <= MAX_MAZE_SIZE

    def level_size(self, level_number: int) -> list[int]:
        """Return [width, height] of a level (level 1 is the first)."""
        side = (self.level_1_size[0]
                + self.level_size_increase * (level_number - 1))
        return [side, side]

    def adjustable_keys(self) -> list[str]:
        """Keys the options screen can change, in file order."""
        return [f.name for f in fields(self)
                if f.name != "highscore_filename_path"]

    def value_text(self, name: str) -> str:
        """Return a key's value as text, for the options screen."""
        value = getattr(self, name)
        if name == "level_1_size":
            return f"{value[0]} x {value[1]}"
        return str(value)

    def adjust(self, name: str, increase: bool) -> None:
        """Change one key by one step, staying in its allowed range.

        Args:
            name: the key to change.
            increase: True to go up, False to go down.
        """
        if name == "cheat_mode":
            self.cheat_mode = not self.cheat_mode
            return
        if name == "level_1_size":
            size_rule = SIZE_RULE
            old_size = list(self.level_1_size)
            side = self.level_1_size[0] + (size_rule.step if increase
                                           else -size_rule.step)
            side = int(min(max(side, size_rule.minimum), size_rule.maximum))
            self.level_1_size = [side, side]
            if not self.fits():
                self.level_1_size = old_size
            return
        rule = NUMBER_RULES.get(name)
        if rule is None:
            return
        old = getattr(self, name)
        new = old + (rule.step if increase else -rule.step)
        new = min(max(new, rule.minimum), rule.maximum)
        setattr(self, name, int(new) if rule.integer else float(new))
        if not self.fits():
            setattr(self, name, old)
