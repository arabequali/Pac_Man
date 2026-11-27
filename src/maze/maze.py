"""Maze data: cells with walls, directions and movement rules."""

from enum import Enum


class Direction(Enum):
    """The four directions a character can move in."""

    NORTH = "north"
    EAST = "east"
    SOUTH = "south"
    WEST = "west"


class Cell:
    """One square of the maze, with a flag for each of its four walls."""

    def __init__(
            self,
            north_wall: bool,
            east_wall: bool,
            south_wall: bool,
            west_wall: bool
    ) -> None:
        """Create a cell from its four walls (True means closed)."""
        self.north_wall: bool = north_wall
        self.east_wall: bool = east_wall
        self.south_wall: bool = south_wall
        self.west_wall: bool = west_wall


class Maze:
    """A grid of cells, indexed grid[y][x], y growing downwards."""

    def __init__(self, maze: list[list[Cell]]) -> None:
        """Wrap a validated grid of cells."""
        self._width, self._height = len(maze[0]), len(maze)
        self._maze_grid = maze

    @property
    def width(self) -> int:
        """Number of columns."""
        return self._width

    @property
    def height(self) -> int:
        """Number of rows."""
        return self._height

    @property
    def maze_grid(self) -> list[list[Cell]]:
        """The grid of cells, grid[y][x]."""
        return self._maze_grid

    def get_cell(self, x: int, y: int) -> Cell:
        """Return the cell at (x, y).

        Raises:
            IndexError: (x, y) is outside the maze.
        """
        if not self.is_within_bounds(x, y):
            raise IndexError("Cell coordinates out of bounds")
        return self._maze_grid[y][x]

    def is_within_bounds(self, x: int, y: int) -> bool:
        """Tell whether (x, y) is inside the maze."""
        return 0 <= x < self._width and 0 <= y < self._height

    def cell_sealed(self, x: int, y: int) -> bool:
        """Tell whether the cell is closed on all four sides."""
        cell = self.get_cell(x, y)
        return (cell.north_wall and cell.east_wall
                and cell.south_wall and cell.west_wall)

    def can_move(self, x: int, y: int, direction: Direction | None) -> bool:
        """Tell whether one can leave the cell (x, y) toward `direction`."""
        if direction is None or not self.is_within_bounds(x, y):
            return False
        cell = self.get_cell(x, y)
        if direction == Direction.NORTH:
            return not cell.north_wall
        if direction == Direction.EAST:
            return not cell.east_wall
        if direction == Direction.SOUTH:
            return not cell.south_wall
        return not cell.west_wall
