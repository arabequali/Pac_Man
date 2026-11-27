"""The only module that talks to pygame.

Every method has an equivalent in the MiniLibX (see the README).
"""

import pygame

from src.maze.maze import Cell

Image = pygame.Surface
Color = tuple[int, int, int] | tuple[int, int, int, int]
WHITE: Color = (255, 255, 255)
WALL_COLOR: Color = (33, 33, 222)


class GraphicsError(Exception):
    """Raised when the window cannot be used."""


class Graphics:
    """A small MLX-like wrapper: window, images, pixels, text, events."""

    def __init__(self) -> None:
        """Prepare the wrapper. The window is opened by open_window()."""
        self._window_title: str = "Pac-Man"
        self._window: Image | None = None
        self._fonts: dict[int, pygame.font.Font] = {}

    @property
    def window_title(self) -> str:
        """Title of the window."""
        return self._window_title

    @property
    def window(self) -> Image:
        """The window surface.

        Raises:
            GraphicsError: the window is not open.
        """
        if self._window is None:
            raise GraphicsError("The window is not open.")
        return self._window

    def get_window_size(self) -> tuple[int, int]:
        """Width and height of the window, (0, 0) when it is closed."""
        if self._window is None:
            return (0, 0)
        size: tuple[int, int] = self._window.get_size()
        return size

    def open_window(self) -> None:
        """Open a window as large as the screen (MLX: mlx_new_window).

        Raises:
            GraphicsError: no display is available.
        """
        try:
            pygame.init()
            self._window = pygame.display.set_mode((0, 0))
            pygame.display.set_caption(self._window_title)
        except pygame.error as e:
            raise GraphicsError(f"Cannot open the window: {e}") from None

    def clear_window(self, color: Color) -> None:
        """Fill the window with one colour (MLX: mlx_clear_window)."""
        self.window.fill(color)

    def update_window(self) -> None:
        """Show the frame drawn since the last update."""
        pygame.display.flip()

    def get_actions(self) -> list[str]:
        """Return the pending events as strings like 'KEYDOWN_UP'."""
        actions = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                actions.append("QUIT")
            elif event.type == pygame.KEYDOWN:
                name = pygame.key.name(event.key).upper()
                actions.append(f"KEYDOWN_{name}")
        return actions

    def close_window(self) -> None:
        """Close the window and free pygame (MLX: mlx_destroy_window)."""
        self._fonts.clear()
        self._window = None
        pygame.quit()

    def new_image(self, width: int, height: int,
                  transparent: bool = False) -> Image:
        """Create an image, opaque black or transparent (mlx_new_image)."""
        if transparent:
            return pygame.Surface((width, height), pygame.SRCALPHA)
        return pygame.Surface((width, height))

    def put_pixel(self, image: Image, x: int, y: int, color: Color) -> None:
        """Write one pixel in an image (MLX: write in the image buffer)."""
        image.set_at((x, y), color)

    def draw_cell(self, image: Image, cell: Cell, cell_size: int,
                  x: int, y: int) -> Image:
        """Draw the closed walls of a cell in an image, pixel by pixel."""
        last = cell_size - 1
        for i in range(cell_size):
            if cell.north_wall:
                self.put_pixel(image, x + i, y, WALL_COLOR)
            if cell.south_wall:
                self.put_pixel(image, x + i, y + last, WALL_COLOR)
            if cell.west_wall:
                self.put_pixel(image, x, y + i, WALL_COLOR)
            if cell.east_wall:
                self.put_pixel(image, x + last, y + i, WALL_COLOR)
        return image

    def put_image(self, image: Image, x: int, y: int) -> None:
        """Put an image in the window (MLX: mlx_put_image_to_window)."""
        self.window.blit(image, (x, y))

    def _font(self, font_size: int) -> pygame.font.Font:
        """Return the default font at a size, loaded once."""
        if font_size not in self._fonts:
            self._fonts[font_size] = pygame.font.Font(None, font_size)
        return self._fonts[font_size]

    def get_string_size(self, text: str, font_size: int) -> tuple[int, int]:
        """Width and height in pixels of a text."""
        size: tuple[int, int] = self._font(font_size).size(text)
        return size

    def draw_string(self, x: int, y: int, text: str, font_size: int,
                    color: Color) -> None:
        """Draw a text in the window (MLX: mlx_string_put)."""
        surface = self._font(font_size).render(text, True, color)
        self.window.blit(surface, (x, y))

    def draw_centered(self, y: int, text: str, font_size: int,
                      color: Color = WHITE) -> int:
        """Draw a text centred horizontally; return its height."""
        width, height = self.get_string_size(text, font_size)
        self.draw_string(self.get_window_size()[0] // 2 - width // 2, y,
                         text, font_size, color)
        return height
