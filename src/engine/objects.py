"""Game objects: pellets, Pac-Man and the ghosts.

The class tree is:

    GameObject (position)
    +-- Pellet (can be eaten, gives points)
    |   +-- PacGum
    |   +-- SuperPacGum
    +-- MovingObject (direction, "do not cross walls" rule, respawn)
        +-- Pacman
        +-- Ghost

Everything works in maze cells, never in pixels.
"""

from enum import Enum

from src.config.models import Config
from src.maze.maze import Direction, Maze

Position = tuple[int, int]  # (x, y) in maze cells, y grows downwards

DELTAS: dict[Direction, Position] = {
    Direction.NORTH: (0, -1),
    Direction.EAST: (1, 0),
    Direction.SOUTH: (0, 1),
    Direction.WEST: (-1, 0),
}

OPPOSITE: dict[Direction, Direction] = {
    Direction.NORTH: Direction.SOUTH,
    Direction.SOUTH: Direction.NORTH,
    Direction.EAST: Direction.WEST,
    Direction.WEST: Direction.EAST,
}


class GhostColor(Enum):
    """Which ghost it is (RGBA colour of its body)."""

    RED = (255, 0, 0, 255)
    PINK = (255, 184, 255, 255)
    CYAN = (0, 255, 255, 255)
    ORANGE = (255, 184, 82, 255)


class GhostLook(Enum):
    """State of a ghost, which also decides how it is drawn."""

    NORMAL = "normal"      # chases Pac-Man
    EDIBLE = "edible"      # runs away, can be eaten
    FLASHING = "flashing"  # still edible, power-up about to end
    EATEN = "eaten"        # only the eyes, waiting in its corner


class GameObject:
    """Anything placed on a maze cell."""

    def __init__(self, x: int, y: int) -> None:
        """Place the object on cell (x, y)."""
        self.x: int = x
        self.y: int = y

    @property
    def position(self) -> Position:
        """Current cell as (x, y)."""
        return self.x, self.y


class Pellet(GameObject):
    """Something Pac-Man eats for points."""

    def __init__(self, x: int, y: int, points: int) -> None:
        """Create an active pellet worth `points`."""
        super().__init__(x, y)
        self.active: bool = True
        self.points: int = points

    def eat(self) -> int:
        """Remove the pellet and return the points it gives (0 if gone)."""
        if not self.active:
            return 0
        self.active = False
        return self.points


class PacGum(Pellet):
    """A small pellet."""


class SuperPacGum(Pellet):
    """A power pellet: eating it makes the ghosts edible."""


class MovingObject(GameObject):
    """A character that walks along the corridors of the maze."""

    def __init__(self, x: int, y: int) -> None:
        """Place the character on its starting cell."""
        super().__init__(x, y)
        self.start_x: int = x
        self.start_y: int = y
        self.previous_x: int = x
        self.previous_y: int = y
        self.direction: Direction = Direction.EAST

    def can_go(self, maze: Maze, direction: Direction | None) -> bool:
        """The shared rule: a character never crosses a wall."""
        return maze.can_move(self.x, self.y, direction)

    def begin_step(self) -> None:
        """Remember where the character was before this step."""
        self.previous_x, self.previous_y = self.x, self.y

    def try_move(self, maze: Maze, direction: Direction | None) -> bool:
        """Move one cell toward `direction` if no wall is in the way."""
        if direction is None or not self.can_go(maze, direction):
            return False
        dx, dy = DELTAS[direction]
        self.x += dx
        self.y += dy
        self.direction = direction
        return True

    def respawn(self) -> None:
        """Go back to the starting cell, without sliding animation."""
        self.x, self.y = self.start_x, self.start_y
        self.previous_x, self.previous_y = self.x, self.y


class Pacman(MovingObject):
    """The player. Keeps going straight and turns when it can."""

    def __init__(self, x: int, y: int) -> None:
        """Create Pac-Man on cell (x, y)."""
        super().__init__(x, y)
        self.wanted_direction: Direction | None = None
        self.mouth_open: bool = True

    def routine(self, maze: Maze, wanted: Direction | None) -> None:
        """Do one step: turn if asked and possible, else keep going."""
        self.begin_step()
        if wanted is not None:
            self.wanted_direction = wanted
        if self.try_move(maze, self.wanted_direction):
            self.wanted_direction = None
        else:
            self.try_move(maze, self.direction)
        self.mouth_open = not self.mouth_open


class Ghost(MovingObject):
    """An enemy. Each ghost has a target cell depending on its index."""

    def __init__(self, x: int, y: int, color: GhostColor,
                 index: int) -> None:
        """Create ghost number `index` (0 to 3) in its corner (x, y)."""
        super().__init__(x, y)
        self.color: GhostColor = color
        self.index: int = index
        self.look: GhostLook = GhostLook.NORMAL
        self.eaten_timer: float = 0.0
        self._last_direction: Direction | None = None

    @property
    def edible(self) -> bool:
        """True while Pac-Man can eat this ghost."""
        return self.look in (GhostLook.EDIBLE, GhostLook.FLASHING)

    def chase_target(self, pac: Pacman) -> Position:
        """The cell this ghost goes to when it chases Pac-Man."""
        dx, dy = DELTAS[pac.direction]
        if self.index == 0:                  # direct chase
            return pac.x, pac.y
        if self.index == 1:                  # aims 4 cells ahead
            return pac.x + 4 * dx, pac.y + 4 * dy
        if self.index == 2:                  # aims 4 cells behind
            return pac.x - 4 * dx, pac.y - 4 * dy
        distance = abs(self.x - pac.x) + abs(self.y - pac.y)
        if distance > 8:                     # chases from far away,
            return pac.x, pac.y
        return self.start_x, self.start_y    # goes home when close

    def get_eaten(self) -> None:
        """Go back to the corner, as eyes, until the respawn time."""
        self.respawn()
        self.look = GhostLook.EATEN
        self.eaten_timer = 0.0
        self._last_direction = None

    def routine(self, pac: Pacman, maze: Maze) -> None:
        """Do one step: chase Pac-Man, or flee when edible."""
        self.begin_step()
        if self.look == GhostLook.EATEN:
            return
        options = [d for d in DELTAS if self.can_go(maze, d)]
        if not options:
            return
        if self._last_direction is not None:
            forward = [d for d in options
                       if d != OPPOSITE[self._last_direction]]
            if forward:
                options = forward    # no U-turn unless it is a dead end

        def distance_after(d: Direction, target: Position) -> int:
            dx, dy = DELTAS[d]
            return abs(self.x + dx - target[0]) + abs(self.y + dy - target[1])

        if self.edible:   # run away: get as far from Pac-Man as possible
            best = max(options, key=lambda d: distance_after(d, pac.position))
        else:
            target = self.chase_target(pac)
            best = min(options, key=lambda d: distance_after(d, target))
        self._last_direction = best
        self.try_move(maze, best)


class ObjectSet:
    """Pac-Man, the four ghosts and every pellet of one maze."""

    def __init__(self, maze: Maze, config: Config) -> None:
        """Place every object on the maze.

        Pac-Man starts in the middle, ghosts and super-pacgums in the four
        corners, and a pacgum is put on every other open cell.

        Raises:
            ValueError: the maze has no open cell.
        """
        open_cells = self._open_cells(maze)
        if not open_cells:
            raise ValueError("The maze has no open cell.")

        spawn = self._nearest(open_cells, maze.width // 2, maze.height // 2)
        right, bottom = maze.width - 1, maze.height - 1
        corners = [
            self._nearest(open_cells, x, y)
            for x, y in ((0, 0), (right, 0), (0, bottom), (right, bottom))
        ]
        taken = {spawn, *corners}

        self.pacman: Pacman = Pacman(spawn[0], spawn[1])
        self.ghosts: list[Ghost] = [
            Ghost(x, y, color, index=i)
            for i, ((x, y), color) in enumerate(zip(corners, GhostColor))
        ]
        self.super_pacgums: list[SuperPacGum] = [
            SuperPacGum(x, y, config.points_per_super_pacgum)
            for x, y in corners
        ]
        self.pacgums: list[PacGum] = [
            PacGum(x, y, config.points_per_pacgum)
            for x, y in open_cells if (x, y) not in taken
        ]
        self._pellets: dict[Position, Pellet] = {
            p.position: p for p in [*self.pacgums, *self.super_pacgums]
        }

    def pellet_at(self, position: Position) -> Pellet | None:
        """Return the active pellet on a cell, or None."""
        pellet = self._pellets.get(position)
        if pellet is None or not pellet.active:
            return None
        return pellet

    @property
    def remaining_pellets(self) -> int:
        """Number of pellets (small and super) not eaten yet."""
        return sum(1 for p in self._pellets.values() if p.active)

    def eat_all_pellets(self) -> None:
        """Remove every pellet (used by the level-skip cheat)."""
        for pellet in self._pellets.values():
            pellet.active = False

    @staticmethod
    def _open_cells(maze: Maze) -> list[Position]:
        """Every cell that is not sealed, row by row."""
        return [
            (x, y)
            for y in range(maze.height)
            for x in range(maze.width)
            if not maze.cell_sealed(x, y)
        ]

    @staticmethod
    def _nearest(cells: list[Position], target_x: int,
                 target_y: int) -> Position:
        """The cell closest to a target."""
        return min(
            cells,
            key=lambda c: (abs(c[0] - target_x) + abs(c[1] - target_y),
                           c[1], c[0]),
        )
