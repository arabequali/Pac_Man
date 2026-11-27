"""One level: its maze, its objects and its countdown."""

from src.config.models import Config
from src.engine.objects import ObjectSet
from src.maze.generator import MazeGenerator
from src.maze.maze import Maze


class Level:
    """A maze filled with Pac-Man, ghosts and pellets, plus a countdown."""

    def __init__(self, config: Config, number: int) -> None:
        """Generate level `number` (1 is the first).

        Level 1 always uses the seed from the config, so it is the same
        maze every game. Later levels use seed 0, which the maze package
        treats as random.

        Raises:
            MazeGenerationError: the maze package failed.
        """
        seed = config.level_1_seed if number == 1 else 0
        generated = MazeGenerator(config.level_size(number), seed=seed)
        self.number: int = number
        self.maze: Maze = Maze(generated.maze)
        self.objects: ObjectSet = ObjectSet(self.maze, config)
        self.timer: float = float(config.level_max_time)

    def completed(self) -> bool:
        """True when every pellet has been eaten."""
        return self.objects.remaining_pellets == 0
