"""Game rules: levels, score, lives, power-up, collisions and cheats."""

from src.config.models import Config
from src.engine.level import Level
from src.engine.objects import Ghost, GhostLook, ObjectSet, SuperPacGum
from src.maze.maze import Direction

FLASH_TIME = 2.0  # seconds before the end of the power-up when ghosts flash


class GameEngine:
    """The state of one game, from level 1 to the end."""

    def __init__(self, config: Config) -> None:
        """Start a new game on level 1.

        Raises:
            MazeGenerationError: the maze package failed.
        """
        self._config = config
        self.score: int = 0
        self.lives: int = config.lives
        self.power_timer: float = 0.0
        self.invincible: bool = False
        self.ghosts_frozen: bool = False
        self.current_level: Level = Level(config, 1)

    # ---- read-only helpers for the interface ----------------------------

    @property
    def level_number(self) -> int:
        """Number of the current level (1 is the first)."""
        return self.current_level.number

    @property
    def object_set(self) -> ObjectSet:
        """Objects of the current level."""
        return self.current_level.objects

    @property
    def is_last_level(self) -> bool:
        """True on the last level of the game."""
        return self.level_number >= self._config.level_count

    # ---- levels ---------------------------------------------------------

    def next_level(self) -> None:
        """Go to the next level, keeping score and lives.

        Raises:
            MazeGenerationError: the maze package failed.
        """
        self.power_timer = 0.0
        self.current_level = Level(self._config, self.level_number + 1)

    # ---- time -----------------------------------------------------------

    def update_timers(self, elapsed: float) -> None:
        """Advance the countdown, the power-up and the ghost respawns."""
        self.current_level.timer = max(0.0,
                                       self.current_level.timer - elapsed)
        if self.power_timer > 0:
            self.power_timer = max(0.0, self.power_timer - elapsed)
            for ghost in self.object_set.ghosts:
                if ghost.edible:
                    ghost.look = (GhostLook.FLASHING
                                  if self.power_timer <= FLASH_TIME
                                  else GhostLook.EDIBLE)
                    if self.power_timer == 0:
                        ghost.look = GhostLook.NORMAL
        for ghost in self.object_set.ghosts:
            if ghost.look == GhostLook.EATEN:
                ghost.eaten_timer += elapsed
                if ghost.eaten_timer >= self._config.ghost_respawn_time:
                    ghost.look = GhostLook.NORMAL

    def time_is_up(self) -> bool:
        """True when the level countdown reached zero."""
        return self.current_level.timer <= 0

    def game_over(self) -> bool:
        """True when no life is left."""
        return self.lives <= 0

    # ---- one movement step ---------------------------------------------

    def step(self, wanted: Direction | None) -> None:
        """Move every character by one cell, then apply the rules."""
        objects = self.object_set
        objects.pacman.routine(self.current_level.maze, wanted)
        self._eat_pellet()
        for ghost in objects.ghosts:
            if self.ghosts_frozen:
                ghost.begin_step()
            else:
                ghost.routine(objects.pacman, self.current_level.maze)
        self._check_collisions()

    def _eat_pellet(self) -> None:
        """Eat the pellet under Pac-Man, if any."""
        pellet = self.object_set.pellet_at(self.object_set.pacman.position)
        if pellet is None:
            return
        self.score += pellet.eat()
        if isinstance(pellet, SuperPacGum):
            self.power_timer = self._config.power_duration
            for ghost in self.object_set.ghosts:
                if ghost.look != GhostLook.EATEN:
                    ghost.look = GhostLook.EDIBLE

    def _touches(self, ghost: Ghost) -> bool:
        """True if Pac-Man and the ghost are on the same cell or crossed."""
        pac = self.object_set.pacman
        same_cell = ghost.position == pac.position
        crossed = ((ghost.previous_x, ghost.previous_y) == pac.position
                   and (pac.previous_x, pac.previous_y) == ghost.position)
        return same_cell or crossed

    def _check_collisions(self) -> None:
        """Eat edible ghosts, or lose a life on a normal ghost."""
        for ghost in self.object_set.ghosts:
            if not self._touches(ghost) or ghost.look == GhostLook.EATEN:
                continue
            if ghost.edible:
                ghost.get_eaten()
                self.score += self._config.points_per_ghosts
            elif not self.invincible:
                self._lose_life()
                return

    def _lose_life(self) -> None:
        """Lose a life; Pac-Man and the ghosts go back to their start."""
        self.lives -= 1
        self.object_set.pacman.respawn()
        self.object_set.pacman.wanted_direction = None
        for ghost in self.object_set.ghosts:
            ghost.respawn()

    # ---- cheats (only reachable when cheat_mode is true) ---------------

    def cheat_skip_level(self) -> None:
        """Eat every pellet so the level is won at the next step."""
        self.object_set.eat_all_pellets()

    def cheat_toggle_invincible(self) -> None:
        """Ghosts can no longer kill Pac-Man (or can again)."""
        self.invincible = not self.invincible

    def cheat_toggle_freeze(self) -> None:
        """Stop the ghosts (or let them move again)."""
        self.ghosts_frozen = not self.ghosts_frozen

    def cheat_extra_life(self) -> None:
        """Add one life."""
        self.lives += 1

    def cheat_power_up(self) -> None:
        """Make the ghosts edible, as if a super-pacgum was eaten."""
        self.power_timer = self._config.power_duration
        for ghost in self.object_set.ghosts:
            if ghost.look != GhostLook.EATEN:
                ghost.look = GhostLook.EDIBLE

    def cheat_add_time(self) -> None:
        """Give 30 more seconds on the countdown."""
        self.current_level.timer += 30
