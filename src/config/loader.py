"""Read the configuration file and turn it into a safe Config.

Only an unreadable file or invalid JSON stops the program. A missing or
invalid value is replaced by its default (or clamped into its range), a
warning is logged and the game continues. Unknown keys are ignored.
"""

import json
import logging
from pathlib import Path
from typing import Any

from src.config.models import (
    DEFAULT_HIGHSCORE_FILE, NUMBER_RULES, SIZE_RULE, Config, ConfigError,
    Rule,
)

logger = logging.getLogger("config")


class ConfigLoader:
    """Load a JSON configuration file (with comments) into a Config."""

    def __init__(self, path: Path) -> None:
        """Load the file and build the configuration.

        Raises:
            ConfigError: the file cannot be read or is not valid JSON.
        """
        self.config: Config = self._build(self._load_file(path))

    @staticmethod
    def _strip_comments(text: str) -> str:
        """Blank out full-line comments (# or //), keeping line numbers."""
        lines = []
        for line in text.splitlines():
            if line.lstrip().startswith(("#", "//")):
                lines.append("")
            else:
                lines.append(line)
        return "\n".join(lines)

    def _load_file(self, path: Path) -> dict[str, Any]:
        """Read the file and return its content as a dict."""
        if path.suffix.lower() != ".json":
            raise ConfigError(f"{path} is not a .json file.")
        try:
            with path.open(encoding="utf-8") as file:
                text = file.read()
        except FileNotFoundError:
            raise ConfigError(f"Config file not found: {path}") from None
        except IsADirectoryError:
            raise ConfigError(f"{path} is a directory, not a file.") from None
        except (OSError, UnicodeDecodeError) as e:
            raise ConfigError(f"Cannot read {path}: {e}") from None

        try:
            data = json.loads(self._strip_comments(text))
        except json.JSONDecodeError as e:
            raise ConfigError(
                f"Invalid JSON in {path} "
                f"(line {e.lineno}, column {e.colno}): {e.msg}."
            ) from None
        if not isinstance(data, dict):
            raise ConfigError(f"{path} must contain a JSON object {{...}}.")
        return data

    # ---- building the configuration -----------------------------------

    def _build(self, data: dict[str, Any]) -> Config:
        """Check every key, replace bad values, and return the Config."""
        known = set(NUMBER_RULES) | {
            "level_1_size", "cheat_mode", "highscore_filename_path"
        }
        for key in data:
            if key not in known:
                logger.warning("unknown key '%s' ignored.", key)

        config = Config()
        for name, rule in NUMBER_RULES.items():
            setattr(config, name, self._number(data, name, rule))
        config.level_1_size = self._size(data)
        config.cheat_mode = self._boolean(data, "cheat_mode", False)
        config.highscore_filename_path = self._text(
            data, "highscore_filename_path", DEFAULT_HIGHSCORE_FILE
        )

        if not config.fits():
            room = (SIZE_RULE.maximum - config.level_1_size[0])
            increase = int(room // (config.level_count - 1))
            logger.warning(
                "the last level would be %d cells wide (maximum %d): "
                "level_size_increase set to %d.",
                config.last_level_size(), SIZE_RULE.maximum, increase,
            )
            config.level_size_increase = increase
        return config

    @staticmethod
    def _number(data: dict[str, Any], name: str, rule: Rule) -> int | float:
        """Return a valid number for `name`: given, clamped or default."""
        if name not in data:
            logger.warning("missing key '%s': using default %s.",
                           name, rule.default)
            return rule.default
        value = data[name]
        is_number = (isinstance(value, (int, float))
                     and not isinstance(value, bool)
                     and value == value  # rejects NaN
                     and value not in (float("inf"), float("-inf")))
        if is_number and rule.integer and value != int(value):
            is_number = False
        if not is_number:
            logger.warning("invalid value %r for '%s': using default %s.",
                           value, name, rule.default)
            return rule.default
        clamped = min(max(value, rule.minimum), rule.maximum)
        if clamped != value:
            logger.warning("'%s' = %s is out of range [%s, %s]: set to %s.",
                           name, value, rule.minimum, rule.maximum, clamped)
        return int(clamped) if rule.integer else float(clamped)

    @staticmethod
    def _size(data: dict[str, Any]) -> list[int]:
        """Return a valid square [side, side] for 'level_1_size'."""
        default = int(SIZE_RULE.default)
        value = data.get("level_1_size")
        if value is None:
            logger.warning("missing key 'level_1_size': using default %s.",
                           [default, default])
            return [default, default]
        if isinstance(value, int) and not isinstance(value, bool):
            value = [value, value]
        valid = (isinstance(value, list) and len(value) == 2
                 and all(isinstance(v, int) and not isinstance(v, bool)
                         for v in value))
        if not valid:
            logger.warning("invalid value %r for 'level_1_size' "
                           "(expected [width, height]): using default %s.",
                           value, [default, default])
            return [default, default]
        side = max(value)
        if value[0] != value[1]:
            logger.warning("'level_1_size' must be square: using %s.",
                           [side, side])
        clamped = int(min(max(side, SIZE_RULE.minimum), SIZE_RULE.maximum))
        if clamped != side:
            logger.warning("'level_1_size' %d is out of range [%d, %d]: "
                           "set to %d.", side, SIZE_RULE.minimum,
                           SIZE_RULE.maximum, clamped)
        return [clamped, clamped]

    @staticmethod
    def _boolean(data: dict[str, Any], name: str, default: bool) -> bool:
        """Return a valid boolean for `name`, or the default."""
        if name not in data:
            logger.warning("missing key '%s': using default %s.",
                           name, default)
            return default
        value = data[name]
        if not isinstance(value, bool):
            logger.warning("invalid value %r for '%s' (expected true or "
                           "false): using default %s.", value, name, default)
            return default
        return value

    @staticmethod
    def _text(data: dict[str, Any], name: str, default: str) -> str:
        """Return a non-empty string for `name`, or the default."""
        if name not in data:
            logger.warning("missing key '%s': using default '%s'.",
                           name, default)
            return default
        value = data[name]
        if not isinstance(value, str) or not value.strip():
            logger.warning("invalid value %r for '%s': using default '%s'.",
                           value, name, default)
            return default
        return value.strip()
