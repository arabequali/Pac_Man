"""Where the maze goes in the window, and its pre-drawn image."""

from src.maze.maze import Maze
from src.ui.graphics import Graphics, Image


class MazeLayout:
    """Cell size, offsets and cached image of one maze."""

    def __init__(self, maze: Maze, cell_size: int,
                 graphics: Graphics) -> None:
        """Compute the layout and draw the maze image once."""
        self.cell_size: int = cell_size
        self.maze_size: int = cell_size * max(maze.width, maze.height)
        window_width, window_height = graphics.get_window_size()
        self.origin_x: int = (window_width - self.maze_size) // 2
        self.origin_y: int = (window_height - self.maze_size) // 2
        self.maze_image: Image = self._create_maze_image(graphics, maze)

    def _create_maze_image(self, graphics: Graphics, maze: Maze) -> Image:
        """Draw every wall of the maze in one image."""
        image = graphics.new_image(self.maze_size, self.maze_size)
        for y, row in enumerate(maze.maze_grid):
            for x, cell in enumerate(row):
                graphics.draw_cell(image, cell, self.cell_size,
                                   x * self.cell_size, y * self.cell_size)
        return image

    def convert_maze_coordinates(self, x: float, y: float,
                                 sprite_size: int = 0) -> tuple[int, int]:
        """Window pixel where a sprite on maze cell (x, y) is drawn.

        The sprite is centred in the cell when it is smaller than it.
        """
        margin = max(0, (self.cell_size - sprite_size) // 2)
        return (round(self.origin_x + self.cell_size * x) + margin,
                round(self.origin_y + self.cell_size * y) + margin)


class Renderer:
    """Builds a MazeLayout that fits the window."""

    def __init__(self, graphics: Graphics) -> None:
        """Remember the graphics wrapper."""
        self._graphics = graphics

    @property
    def graphics(self) -> Graphics:
        """The graphics wrapper."""
        return self._graphics

    def calculate_cell_size(self, maze_width: int, maze_height: int) -> int:
        """Biggest cell size that keeps the maze in 80% of the window."""
        window_width, window_height = self.graphics.get_window_size()
        cell_width = (window_width * 8 // 10) // maze_width
        cell_height = (window_height * 8 // 10) // maze_height
        return max(3, min(cell_width, cell_height))

    def get_maze_layout(self, maze: Maze) -> MazeLayout:
        """Return the layout of a maze for the current window."""
        cell_size = self.calculate_cell_size(maze.width, maze.height)
        return MazeLayout(maze, cell_size, self.graphics)
