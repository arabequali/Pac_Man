*This project has been created as part of the 42 curriculum by avally, dazema.*

# Pac-Man

## Description

A playable recreation of the arcade game Pac-Man, written in Python with
object-oriented code and a modular architecture.

The player crosses a maze, eats every pacgum, and avoids four ghosts. The
four large pacgums in the corners (super-pacgums) make the ghosts edible for
a short time. The game has 10 levels with growing mazes, a time limit per
level, lives, a score, a persistent top-10 highscore table, and a menu
system. Mazes are produced by an external maze generator package assigned
to the project (see [Maze Generation](#maze-generation)).

Graphics use `pygame`, restricted to a small set of operations that have an
equivalent in the MiniLibX (MLX) library (see [Implementation](#implementation)).

**Main features**

- Configuration file in JSON with comments; invalid values fall back to safe defaults.
- Levels generated with the assigned maze package, validated before use.
- Main menu, instructions, options, game screen with HUD, pause menu, win and game-over screens.
- Cheat mode for the peer review (level skip, invincibility, ghost freeze, extra life, power-up, extra time).
- Persistent top-10 highscores with name entry.
- Sprites drawn pixel by pixel at start of each level (no image files).

## Instructions

### Requirements

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/) (recommended), or `pip` and `venv`
- A display (the game opens a window the size of the screen)

### Installation

```
make install
```

This runs `uv sync`, which installs the dependencies, including the assigned
maze package from `packages/mazegenerator-2.1.0-py3-none-any.whl`.

Without `uv`:

```
python3 -m venv .venv
. .venv/bin/activate
pip install packages/mazegenerator-2.1.0-py3-none-any.whl pygame flake8 mypy
```

### Running

```
make run                      # uses config.json
make run CONFIG=my_conf.json  # another configuration file
python3 pac-man.py config.json  # same thing, from an activated virtualenv
```

The program takes exactly one argument: the configuration file. A wrong
number of arguments, a missing or unreadable file, or invalid JSON prints a
clear message and stops, with no Python traceback. Invalid *values* do not
stop the game (see [Configuration](#configuration)).

### Developer commands

| Command | What it does |
|---|---|
| `make debug` | Runs the game under the Python debugger (`pdb`) |
| `make lint` | `flake8 .` and `mypy .` with the project flags |
| `make lint-strict` | `flake8 .` and `mypy . --strict` |
| `make clean` | Removes `__pycache__`, `.mypy_cache`, `.pytest_cache`, build folders |
| `make package` | Builds the executable with PyInstaller (`pac-man.spec`) and the itch.io archive (`package.sh`) in `dist/` |

### Controls

| Where | Keys |
|---|---|
| Menus | Up / Down (or W / S, Z / S) to move, Enter to choose, Escape to go back |
| Options | Up / Down to choose a setting, Left / Right to change it, Escape to go back |
| In game | Arrow keys, WASD or ZQSD to move. Escape opens the pause menu (Resume / Main Menu) |
| Name entry (end of game) | Letters, digits and Space (10 characters max), Backspace to erase, Enter to save, Escape to skip |
| Cheats (only with `cheat_mode: true`) | N next level, I invincible, F freeze ghosts, L extra life, P power-up, T +30 seconds |

Pac-Man keeps moving in his current direction. A direction pressed while a
wall is in the way is remembered and taken as soon as the maze allows it.

## Configuration

The file given on the command line is JSON. Lines whose first non-space
characters are `#` or `//` are comments and are ignored. See `config.json`
for a commented example.

**Faulty values never stop the game:**

- a **missing** key takes its default value;
- a value of the **wrong type** (`"lives": "three"`) takes its default value;
- a number **out of range** is clamped to the nearest limit;
- **unknown keys** are ignored;
- each correction is logged on the terminal, for example
  `[config] WARNING: 'level_count' = 3 is out of range [10, 50]: set to 10.`

Only an unreadable file or invalid JSON stops the program, with a message
(there is nothing to clamp in that case).

| Key | Type | Range | Default | Meaning |
|---|---|---|---|---|
| `level_1_seed` | integer | 1 to 2147483647 | 42 | Seed of the first maze: level 1 is always the same. Later levels are random |
| `level_1_size` | `[w, h]` or integer | 11 to 99 | `[15, 15]` | Size of level 1 in cells. Mazes are square: if `w != h` the bigger value is used |
| `level_size_increase` | integer | 0 to 8 | 2 | Cells added to the side at each new level |
| `level_count` | integer | 10 to 50 | 10 | Number of levels |
| `level_max_time` | integer | 30 to 3600 | 90 | Time limit of each level, in seconds |
| `lives` | integer | 1 to 99 | 3 | Lives at the start of a game |
| `points_per_pacgum` | integer | 1 to 100000 | 10 | Score for a pacgum |
| `points_per_super_pacgum` | integer | 1 to 100000 | 50 | Score for a super-pacgum |
| `points_per_ghosts` | integer | 1 to 100000 | 200 | Score for eating an edible ghost |
| `power_duration` | number | 1 to 60 | 10.0 | Seconds the ghosts stay edible after a super-pacgum |
| `ghost_respawn_time` | number | 0 to 60 | 5.0 | Seconds before an eaten ghost comes back in its corner |
| `cheat_mode` | `true` / `false` | | `false` | Enables the cheat keys |
| `highscore_filename_path` | text | not empty | `"highscore.json"` | File holding the highscores |

**Rule across keys:** the last level must fit in 99 cells:
`level_1_size + level_size_increase * (level_count - 1) <= 99`. If not,
`level_size_increase` is lowered (and a warning is logged).

The rules live in one table, `NUMBER_RULES` in `src/config/models.py`, used
both by the loader (`src/config/loader.py`) and by the options screen. The
game never writes the configuration file: changes made in the Options
screen only last until the game is closed.

## Highscore

**How it works.** The table keeps the 10 best scores, each with a player name.
At the end of a game (win or loss), the final score is compared with the
table. If it enters, the player types a name and the table is saved.

- **Name rules:** 1 to 10 characters, ASCII letters, digits and spaces only,
  no space at the start or the end.
- **Score rules:** non-negative integer.
- **Ranking:** best score first. A tie does not push out an older entry, and a
  new score equal to the lowest one in a full table does not enter.
- **File format:** a JSON list of `{"name": ..., "score": ...}` objects, at
  the path given by `highscore_filename_path`.
- **Loading** happens once at start-up and again when the highscore screen is
  opened. **Saving** happens immediately after each new entry.

**Why this design.**

- JSON from the standard library is readable by a human and needs no
  dependency.
- The file is not critical, so a missing, empty or damaged file never stops
  the game: it gives an empty table, or keeps only the valid lines, and a
  warning is logged.
- Saving writes a temporary file and then replaces the real one, so a crash
  during saving cannot leave a half-written file.
- A save failure (read-only folder) is logged and the game continues.
- Names are limited to ASCII because the default font may not draw accents.
- The logic lives in `src/scores/highscores.py`, with no dependency on the
  interface, so it can be tested alone.

## Maze Generation

Mazes come from the assigned `mazegenerator` package, installed unmodified
from `packages/`. We did not write our own generator.

- **Call:** `mazegenerator.MazeGenerator((width, height), perfect=False, seed=seed)`.
  `perfect=False` removes dead ends so corridors suit Pac-Man.
- **Output:** a grid of integers where each bit is a wall of the cell:
  1 = north, 2 = east, 4 = south, 8 = west. A cell with all four walls (15)
  is sealed: it belongs to the "42" pattern drawn in the middle of larger
  mazes and is never part of the playable area.
- **Seeds:** level 1 uses `level_1_seed`. Levels 2 and up use seed `0`,
  which the package treats as random, so each game differs.
- **Size:** level *n* has `level_1_size + level_size_increase * (n - 1)`
  cells per side.

**Adapter and validation (`src/maze/generator.py`).** This is the only file
that knows the package exists. Its job is to refuse anything the game cannot
use, with a `MazeGenerationError` and a message. It checks that:

1. the requested size and seed are valid;
2. the package is installed and does not raise;
3. the result has the requested number of rows and columns, with every value
   an integer from 0 to 15;
4. the outer border is closed;
5. a wall between two cells is the same seen from both sides;
6. every non-sealed cell can be reached from every other.

If the package is replaced (it is re-installed during review) only this file
may need to change.

## Implementation

**Main loop.** `Application.run` repeats: read the events, give them to the
current screen, call the screen's `update` with the elapsed time, clear the
window, call `draw`, show the frame. Time is measured, never assumed, so
the game speed does not depend on the computer.

**Screens.** Every screen derives from `Screen` and implements
`handle_actions`, `update` and `draw`. A screen changes the current screen by
returning its name (`"game"`, `"win"`, `"main_menu"`, ...), so screens do not
need to know each other.

**Game rules (`src/engine/`).**

- Movement is grid-based: Pac-Man and the ghosts advance one cell every
  0.2 s. The display interpolates between the previous and the current cell
  so the motion looks continuous.
- Pac-Man starts in the middle of the maze; the ghosts and the super-pacgums
  are in the four corners; a pacgum is on every other open cell.
- A level is won when every pellet is eaten. After the last level the game
  is won. Score and lives are kept between levels.
- Each level has a countdown of `level_max_time` seconds. Reaching zero ends
  the game (game over screen, the score can still be saved).
- A super-pacgum makes the ghosts edible for `power_duration` seconds; they
  flash during the last 2 seconds. An eaten ghost goes back to its corner
  as a pair of eyes and becomes normal after `ghost_respawn_time` seconds.
- Touching a normal ghost costs a life: Pac-Man and the ghosts go back to
  their starting cells.
- **Ghost behaviour:** at each crossing a ghost picks the direction that
  brings it closest to its target, without U-turns. Each ghost has its own
  target: the red one chases Pac-Man, the pink one aims 4 cells ahead of
  him, the cyan one 4 cells behind, the orange one chases from far away and
  goes home when close. When edible, a ghost picks the direction that takes
  it **furthest** from Pac-Man.
- **OOP:** `GameObject` → `Pellet` (`PacGum`, `SuperPacGum`) and
  `MovingObject` (`Pacman`, `Ghost`). The "never cross a wall" rule
  (`MovingObject.can_go` / `try_move`) is written once and inherited by
  Pac-Man and the ghosts.

**Cheat mode.** With `"cheat_mode": true` (or toggled in Options), the cheat
keys are shown under the maze: N next level, I invincible, F freeze ghosts,
L extra life, P power-up (ghosts edible), T +30 seconds.

**Graphics and the MLX equivalence rule.** Only `src/ui/graphics.py` imports
`pygame`. It exposes a small, MLX-shaped interface:

| `Graphics` method | MLX counterpart |
|---|---|
| `open_window` | create a window |
| `new_image` | create an image |
| `put_pixel` | write a pixel in an image |
| `put_image` | put an image in the window |
| `draw_string` | draw a string in the window |
| `get_actions` | key and close events |
| `close_window` | destroy the window |
| `clear_window`, `update_window` | clear and refresh the frame |

`draw_cell` only calls `put_pixel`. `get_string_size` and `draw_centered`
are layout helpers built on the text drawing (pygame's font is proportional,
MLX's is not).

Because MLX cannot resize images, sprites (Pac-Man, ghosts, pellets) are
drawn pixel by pixel in `src/ui/sprites.py` at the size of the current cells,
once per level, and then only placed on the window each frame. The maze is
drawn the same way into one cached image.

**Other points.**

- Errors are turned into clear messages and no traceback is shown:
  `pac-man.py` catches the known errors (configuration, maze, window) and
  has a final safety net for anything else.
- Mypy and flake8 are part of `make lint`.
- Window size, cell size and offsets are computed once per level in a
  `MazeLayout` object, which also converts maze coordinates to window pixels.

**Packaging.** `make package` runs PyInstaller with `pac-man.spec` (one
executable, the maze package included), then `package.sh` builds
`dist/pac-man-<os>.zip` with the executable, `config.json`, a `play.sh`
launcher and a `README.txt` with controls, rules and configuration. That
archive is what is uploaded to itch.io.

## General Software Architecture

```mermaid
flowchart TD
    main["pac-man.py"] --> cfg["config: loader, models"]
    main --> app["ui.Application"]
    app --> screens["ui.screens"]
    app --> scores["scores: HighscoreManager"]
    screens --> engine["engine: GameEngine, Level, objects"]
    screens --> render["ui: renderer, sprites"]
    render --> gfx["ui.graphics (pygame)"]
    engine --> maze["maze: Maze, generator adapter"]
    maze --> pkg["mazegenerator (assigned package)"]
    screens --> scores
```

| Module | Responsibility |
|---|---|
| `pac-man.py` | Entry point: arguments, configuration, start, final error handling |
| `src/config/` | `Config` (all keys and defaults), `NUMBER_RULES` (ranges), `ConfigLoader` (reads, strips comments, clamps), `ConfigError` |
| `src/maze/` | `Maze` (cells and walls, movement rules), `Cell`, `Direction`; `MazeGenerator` adapter and `MazeGenerationError` |
| `src/engine/` | `GameEngine` (levels, lives, scoring, timers, cheats), `Level` (maze + objects + countdown), `ObjectSet` and game objects |
| `src/application.py` | `Application`: main loop and screen switching |
| `src/ui/` | Screens (`MainMenuScreen`, `GameScreen`, `PauseScreen`, `WinScreen`/`LoseScreen` from `EndScreen`, ...), `Renderer` and `MazeLayout`, `SpriteBuilder` and `SpriteSet`, `Graphics` |
| `src/scores/` | `HighscoreEntry`, `HighscoreManager` |

**Dependency rule:** arrows go from the interface toward the game rules and
the maze, never back. The maze package knows nothing about the engine, and
only `graphics.py` knows `pygame`.

## Project Management

The project was run by two people, one on the interface and one on the
gameplay, with a written interface contract between the two halves (what the
engine exposes, what the interface sends in). The planning, the risk
analysis, the decisions, the test plan and the blocking points are in
[`project_management/`](project_management/).

## Resources

### References

- Python documentation: <https://docs.python.org/3/> (`json`, `dataclasses`, `logging`, `pdb`, `pathlib`)
- pygame documentation: <https://www.pygame.org/docs/>
- PyInstaller documentation: <https://pyinstaller.org/>
- itch.io creator documentation: <https://itch.io/docs/creators/>
- uv documentation: <https://docs.astral.sh/uv/>
- flake8: <https://flake8.pycqa.org/> and mypy: <https://mypy.readthedocs.io/>
- PEP 8 and PEP 257: <https://peps.python.org/pep-0008/>, <https://peps.python.org/pep-0257/>
- MiniLibX documentation, to match the allowed graphics operations
- Pac-Man ghost behaviour: *The Pac-Man Dossier* (Jamey Pittman)

### Use of AI

An AI assistant (Claude, by Anthropic) was used during the project:

- **As a mentor and reviewer:** to discuss the architecture, the order of work,
  the design of each module, and to review code and find bugs. Suggestions
  were discussed, and the code was written and adapted by the team.
- **To generate first versions of some modules**, which were then integrated
  and modified by the team:
  - the validation and error handling of the maze adapter (`src/maze/generator.py`);
  - the pixel sprite builder (`src/ui/sprites.py`);
  - the placement of objects on a maze (`ObjectSet`);
  - the highscore system (`src/scores/highscores.py`);
  - the `Makefile`, this README and the templates in `project_management/`.
- **To review and fix the project against the subject and the evaluation
  scale:** find crash paths, make the configuration clamp invalid values,
  finish the pause menu, cheat mode and ghost respawn, clean `flake8` /
  `mypy`, and write the packaging spec and script.
- Every part was read, run and tested by the team, and each member can
  explain it.
