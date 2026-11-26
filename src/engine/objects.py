import pygame

from src.maze.maze import Maze, Direction

from src.ui.sprites import GhostColor, GhostLook


Cell = tuple[int, int]  #  (x, y) in maze coordinates, y grows downwards


class ObjectSet:
    """Pac-Man, the four ghosts and every pellet of one maze."""

    def __init__(self, maze: Maze) -> None:
        """Place every object on the maze."""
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
            Ghost(x, y, color, corner=(x, y), index=i)
            for i, ((x, y), color) in enumerate(zip(corners, GhostColor))
        ]
        self.super_pacgums: list[SuperPacGum] = [
            SuperPacGum(x, y) for x, y in corners
        ]
        self.pacgums: list[PacGum] = [
            PacGum(x, y) for x, y in open_cells if (x, y) not in taken
        ]

    @property
    def remaining_pacgums(self) -> int:
        """Number of pacgums not eaten yet"""

        return sum(1 for pacgum in self.pacgums if pacgum.active)

    @staticmethod
    def _open_cells(maze: Maze) -> list[Cell]:
        """Every cell that is not sealed"""

        return [
            (x, y)
            for y in range(maze.height)
            for x in range(maze.width)
            if not maze.cell_sealed(x, y)
        ]

    @staticmethod
    def _nearest(cells: list[Cell], target_x: int, target_y: int) -> Cell:
        """The cell closest to a target."""

        return min(
            cells,
            key=lambda c: (abs(c[0] - target_x) + abs(c[1] - target_y),
                           c[1], c[0]),
        )

    @staticmethod
    def _open_cells(maze: Maze) -> list[Cell]:
        """Every cell that is not sealed, row by row."""
        return [
            (x, y)
            for y in range(maze.height)
            for x in range(maze.width)
            if not maze.cell_sealed(x, y)
        ]


class Objects():

    def __init__(self, x: int, y: int) -> None:
        self.x : int = x
        self.y : int = y


class Static(Objects):

    def __init__(self, x: int, y: int, score: int) -> None:
        super().__init__(x, y)
        self.active : bool = True
        self.score : int = score


class PacGum(Static):

    def __init__(self, x: int, y: int) -> None:
        super().__init__(x, y, 100)


class SuperPacGum(Static):

    def __init__(self, x: int, y: int) -> None:
        super().__init__(x, y, 500)


class Moving(Objects):

    def __init__(self, x: int, y: int, state: GhostLook | str) -> None:
        super().__init__(x, y)
        self.startx : int = x
        self.starty : int = y
        self.previous_x = x
        self.previous_y = y
        self.state = state
        self.direction = Direction.EAST

    def move(
            self,
            direction: Direction,
            cell_size: int
        ) -> None:
        if direction == Direction.NORTH:
            self.y -= 1
        elif direction == Direction.EAST:
            self.x += 1
        elif direction == Direction.SOUTH:
            self.y += 1
        elif direction == Direction.WEST:
            self.x -= 1

    def set_state(self, state: str) -> None:
        self.state = state


DELTAS: dict[Direction, tuple[int, int]] = {
    Direction.NORTH: (0, -1),   # y grows downward
    Direction.EAST:  (1, 0),
    Direction.SOUTH: (0, 1),
    Direction.WEST:  (-1, 0),
}


OPPOSITE: dict[Direction, Direction] = {
    Direction.NORTH: Direction.SOUTH,
    Direction.SOUTH: Direction.NORTH,
    Direction.EAST: Direction.WEST,
    Direction.WEST: Direction.EAST,
}

class Ghost(Moving):

    def __init__(self, x: int, y: int, color: GhostColor,
                 corner: tuple[int, int], index: int) -> None:
        super().__init__(x, y, GhostLook.NORMAL)
        self.color = color
        self.eaten_timer: float | None = None
        self.corner = corner          # coin où il fuit quand il a peur
        self.index = index            # 0, 1, 2, 3 : sa "personnalité"
        self.last_dir: Direction | None = None

    def target(self, pac: "Pacman") -> tuple[int, int]:
        if self.state == GhostLook.EDIBLE:
            return self.corner                      # chacun son coin
        dist = abs(self.x - pac.x) + abs(self.y - pac.y)
        if self.index == 0:                         # chasse directe
            return pac.x, pac.y
        if self.index == 1:                         # vise devant Pac-Man
            dx, dy = DELTAS.get(pac.direction, (0, 0))   # adapte au nom de ton attribut
            return pac.x + 4 * dx, pac.y + 4 * dy
        if self.index == 2:                         # vise derrière Pac-Man
            dx, dy = DELTAS.get(pac.direction, (0, 0))
            return pac.x - 4 * dx, pac.y - 4 * dy
        # index 3 : chasse de loin, retourne à son coin quand il est proche
        return (pac.x, pac.y) if dist > 8 else self.corner

    def routine(self, pac: "Pacman", maze: Maze) -> None:
        self.previous_x = self.x
        self.previous_y = self.y

        if self.state == GhostLook.EATEN:
            return

        options = [d for d in DELTAS if maze.can_move(self.x, self.y, d)]
        if not options:
            return

        # Pas de demi-tour, sauf si c'est la seule issue
        if self.last_dir is not None:
            forward = [d for d in options if d != OPPOSITE[self.last_dir]]
            if forward:
                options = forward

        tx, ty = self.target(pac)

        def distance_after(d: Direction) -> int:
            dx, dy = DELTAS[d]
            return abs(self.x + dx - tx) + abs(self.y + dy - ty)

        best = min(options, key=distance_after)     # toujours min : la cible change, pas la règle
        self.last_dir = best
        self.move(best, 1)


class Pacman(Moving):

    def __init__(self, x: int, y: int) -> None:
        super().__init__(x, y, "alive")
        self.new_direction = None
        self.direction: Direction | None = Direction.EAST
        self.mouth_open: bool = True
        self.is_super : bool = False
        self.visited : list[list[int]] = []
        self.state = "normal"

    #direction: up = 0, right = 1, down = 2, left = 3
    def set_direction(self, dir: Direction) -> None:
        self.direction = dir

    def routine(
            self,
            maze: Maze,
            cell_size: int,
            direction: Direction = None
        ):

        self.previous_x = self.x
        self.previous_y = self.y

        if direction:
            self.new_direction = direction

        if maze.can_move(self.x, self.y, self.new_direction):
            self.move(self.new_direction, cell_size)
            if [self.x, self.y] not in self.visited:
                self.visited.append([self.x, self.y]) #desactiver la pacgum a ces coords
            self.set_direction(self.new_direction)
            self.new_direction = None
        elif self.direction and maze.can_move(self.x, self.y, self.direction):
            self.move(self.direction, cell_size)
            if [self.x, self.y] not in self.visited:
                self.visited.append([self.x, self.y])

#dans le programme principal, tous les cycles, appeler toutes les routines
