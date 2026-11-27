"""Pac-Man entry point: python3 pac-man.py <config.json>."""

import logging
import os
import sys
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")


from src.application import Application  # noqa: E402
from src.config.loader import ConfigLoader  # noqa: E402
from src.config.models import ConfigError  # noqa: E402
from src.maze.generator import MazeGenerationError  # noqa: E402
from src.ui.graphics import Graphics, GraphicsError  # noqa: E402
from src.ui.renderer import Renderer  # noqa: E402

USAGE = "Usage: python3 pac-man.py <config_file.json>"


def main(argv: list[str]) -> int:
    """Check the arguments, load the config and run the game.

    Returns:
        The exit status: 0 on success, 1 on error, 2 on bad usage.
    """
    logging.basicConfig(level=logging.WARNING,
                        format="[%(name)s] %(levelname)s: %(message)s")
    if len(argv) != 2:
        print(f"Error: expected exactly one argument, got {len(argv) - 1}.",
              file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2
    try:
        config = ConfigLoader(Path(argv[1])).config
        graphics = Graphics()
        Application(config, graphics, Renderer(graphics)).run()
    except ConfigError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 1
    except MazeGenerationError as e:
        print(f"Maze generation error: {e}", file=sys.stderr)
        return 1
    except GraphicsError as e:
        print(f"Graphics error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except Exception as e:  # last safety net: never show a traceback
        print(f"Unexpected error ({type(e).__name__}): {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
