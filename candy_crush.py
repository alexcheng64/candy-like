#!/usr/bin/env python3
"""
Candy Crush-like Game
A match-3 puzzle game with swapping and disappearing animations.
"""

import pygame
import random
import sys
from enum import Enum
from dataclasses import dataclass
from typing import Optional, List, Tuple, Set

# Initialize Pygame
pygame.init()

# Constants
GRID_SIZE = 8
CELL_SIZE = 70
GRID_OFFSET_X = 50
GRID_OFFSET_Y = 50
WINDOW_WIDTH = GRID_SIZE * CELL_SIZE + GRID_OFFSET_X * 2
WINDOW_HEIGHT = GRID_SIZE * CELL_SIZE + GRID_OFFSET_Y * 2 + 50
FPS = 60

# Animation speeds
SWAP_SPEED = 8
FALL_SPEED = 12
DISAPPEAR_SPEED = 0.08

# Colors
BACKGROUND_COLOR = (40, 44, 52)
GRID_COLOR = (60, 64, 72)
SELECTED_COLOR = (255, 255, 255)
TEXT_COLOR = (255, 255, 255)

# Candy colors (vibrant colors for each candy type)
CANDY_COLORS = [
    (255, 80, 80),    # Red
    (80, 200, 80),    # Green
    (80, 120, 255),   # Blue
    (255, 220, 50),   # Yellow
    (200, 80, 255),   # Purple
    (255, 150, 50),   # Orange
]


class GameState(Enum):
    IDLE = 1
    SELECTED = 2
    SWAPPING = 3
    CHECKING = 4
    DISAPPEARING = 5
    FALLING = 6


@dataclass
class Candy:
    color_index: int
    x: float  # Pixel position for animation
    y: float
    target_x: float
    target_y: float
    scale: float = 1.0  # For disappearing animation
    alpha: float = 1.0  # For fade animation

    @property
    def color(self):
        return CANDY_COLORS[self.color_index]


class CandyCrushGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Candy Crush")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)

        self.grid: List[List[Optional[Candy]]] = []
        self.state = GameState.IDLE
        self.selected: Optional[Tuple[int, int]] = None
        self.swap_cells: Optional[Tuple[Tuple[int, int], Tuple[int, int]]] = None
        self.matches: Set[Tuple[int, int]] = set()
        self.score = 0

        self.init_grid()
        # Remove initial matches
        self.remove_initial_matches()

    def init_grid(self):
        """Initialize the grid with random candies."""
        self.grid = []
        for row in range(GRID_SIZE):
            grid_row = []
            for col in range(GRID_SIZE):
                candy = self.create_candy(row, col)
                grid_row.append(candy)
            self.grid.append(grid_row)

    def create_candy(self, row: int, col: int, above: bool = False) -> Candy:
        """Create a new candy at the specified grid position."""
        color_index = random.randint(0, len(CANDY_COLORS) - 1)
        x = GRID_OFFSET_X + col * CELL_SIZE + CELL_SIZE // 2
        y = GRID_OFFSET_Y + row * CELL_SIZE + CELL_SIZE // 2
        if above:
            y = GRID_OFFSET_Y - CELL_SIZE + CELL_SIZE // 2
        return Candy(
            color_index=color_index,
            x=x, y=y,
            target_x=x,
            target_y=GRID_OFFSET_Y + row * CELL_SIZE + CELL_SIZE // 2
        )

    def remove_initial_matches(self):
        """Remove any matches that exist at game start."""
        changed = True
        while changed:
            changed = False
            for row in range(GRID_SIZE):
                for col in range(GRID_SIZE):
                    # Check horizontal
                    if col >= 2:
                        if (self.grid[row][col].color_index ==
                            self.grid[row][col-1].color_index ==
                            self.grid[row][col-2].color_index):
                            self.grid[row][col] = self.create_candy(row, col)
                            changed = True
                    # Check vertical
                    if row >= 2:
                        if (self.grid[row][col].color_index ==
                            self.grid[row-1][col].color_index ==
                            self.grid[row-2][col].color_index):
                            self.grid[row][col] = self.create_candy(row, col)
                            changed = True

    def get_grid_pos(self, mouse_pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        """Convert mouse position to grid coordinates."""
        x, y = mouse_pos
        col = (x - GRID_OFFSET_X) // CELL_SIZE
        row = (y - GRID_OFFSET_Y) // CELL_SIZE
        if 0 <= row < GRID_SIZE and 0 <= col < GRID_SIZE:
            return (row, col)
        return None

    def are_adjacent(self, pos1: Tuple[int, int], pos2: Tuple[int, int]) -> bool:
        """Check if two grid positions are adjacent."""
        r1, c1 = pos1
        r2, c2 = pos2
        return abs(r1 - r2) + abs(c1 - c2) == 1

    def start_swap(self, pos1: Tuple[int, int], pos2: Tuple[int, int]):
        """Start the swap animation between two candies."""
        r1, c1 = pos1
        r2, c2 = pos2
        candy1 = self.grid[r1][c1]
        candy2 = self.grid[r2][c2]

        # Set target positions (swap them)
        candy1.target_x = GRID_OFFSET_X + c2 * CELL_SIZE + CELL_SIZE // 2
        candy1.target_y = GRID_OFFSET_Y + r2 * CELL_SIZE + CELL_SIZE // 2
        candy2.target_x = GRID_OFFSET_X + c1 * CELL_SIZE + CELL_SIZE // 2
        candy2.target_y = GRID_OFFSET_Y + r1 * CELL_SIZE + CELL_SIZE // 2

        self.swap_cells = (pos1, pos2)
        self.state = GameState.SWAPPING

    def update_swap_animation(self) -> bool:
        """Update the swap animation. Returns True when complete."""
        if not self.swap_cells:
            return True

        pos1, pos2 = self.swap_cells
        r1, c1 = pos1
        r2, c2 = pos2
        candy1 = self.grid[r1][c1]
        candy2 = self.grid[r2][c2]

        done = True
        for candy in [candy1, candy2]:
            # Move towards target
            dx = candy.target_x - candy.x
            dy = candy.target_y - candy.y
            if abs(dx) > SWAP_SPEED:
                candy.x += SWAP_SPEED if dx > 0 else -SWAP_SPEED
                done = False
            else:
                candy.x = candy.target_x
            if abs(dy) > SWAP_SPEED:
                candy.y += SWAP_SPEED if dy > 0 else -SWAP_SPEED
                done = False
            else:
                candy.y = candy.target_y

        return done

    def complete_swap(self):
        """Complete the swap by updating the grid."""
        if not self.swap_cells:
            return

        pos1, pos2 = self.swap_cells
        r1, c1 = pos1
        r2, c2 = pos2

        # Swap in grid
        self.grid[r1][c1], self.grid[r2][c2] = self.grid[r2][c2], self.grid[r1][c1]

        # Update candy positions to match new grid positions
        self.grid[r1][c1].target_x = GRID_OFFSET_X + c1 * CELL_SIZE + CELL_SIZE // 2
        self.grid[r1][c1].target_y = GRID_OFFSET_Y + r1 * CELL_SIZE + CELL_SIZE // 2
        self.grid[r1][c1].x = self.grid[r1][c1].target_x
        self.grid[r1][c1].y = self.grid[r1][c1].target_y

        self.grid[r2][c2].target_x = GRID_OFFSET_X + c2 * CELL_SIZE + CELL_SIZE // 2
        self.grid[r2][c2].target_y = GRID_OFFSET_Y + r2 * CELL_SIZE + CELL_SIZE // 2
        self.grid[r2][c2].x = self.grid[r2][c2].target_x
        self.grid[r2][c2].y = self.grid[r2][c2].target_y

    def find_matches(self) -> Set[Tuple[int, int]]:
        """Find all matching candies (3 or more in a row/column)."""
        matches = set()

        # Check horizontal matches
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE - 2):
                if self.grid[row][col] and self.grid[row][col+1] and self.grid[row][col+2]:
                    if (self.grid[row][col].color_index ==
                        self.grid[row][col+1].color_index ==
                        self.grid[row][col+2].color_index):
                        # Find the full extent of the match
                        color = self.grid[row][col].color_index
                        end = col + 2
                        while end + 1 < GRID_SIZE and self.grid[row][end+1] and \
                              self.grid[row][end+1].color_index == color:
                            end += 1
                        for c in range(col, end + 1):
                            matches.add((row, c))

        # Check vertical matches
        for col in range(GRID_SIZE):
            for row in range(GRID_SIZE - 2):
                if self.grid[row][col] and self.grid[row+1][col] and self.grid[row+2][col]:
                    if (self.grid[row][col].color_index ==
                        self.grid[row+1][col].color_index ==
                        self.grid[row+2][col].color_index):
                        # Find the full extent of the match
                        color = self.grid[row][col].color_index
                        end = row + 2
                        while end + 1 < GRID_SIZE and self.grid[end+1][col] and \
                              self.grid[end+1][col].color_index == color:
                            end += 1
                        for r in range(row, end + 1):
                            matches.add((r, col))

        return matches

    def start_disappear(self, matches: Set[Tuple[int, int]]):
        """Start the disappearing animation for matched candies."""
        self.matches = matches
        self.state = GameState.DISAPPEARING

    def update_disappear_animation(self) -> bool:
        """Update the disappearing animation. Returns True when complete."""
        done = True
        for row, col in self.matches:
            candy = self.grid[row][col]
            if candy:
                candy.scale -= DISAPPEAR_SPEED
                candy.alpha -= DISAPPEAR_SPEED
                if candy.scale > 0:
                    done = False
        return done

    def remove_matches(self):
        """Remove matched candies from the grid."""
        for row, col in self.matches:
            self.grid[row][col] = None
        self.score += len(self.matches) * 10
        self.matches = set()

    def start_falling(self):
        """Start the falling animation for candies above empty spaces."""
        # Process column by column
        for col in range(GRID_SIZE):
            # Find empty spaces and shift candies down
            empty_row = GRID_SIZE - 1
            for row in range(GRID_SIZE - 1, -1, -1):
                if self.grid[row][col] is not None:
                    if row != empty_row:
                        # Move candy down
                        self.grid[empty_row][col] = self.grid[row][col]
                        self.grid[row][col] = None
                        # Set target position
                        self.grid[empty_row][col].target_y = (
                            GRID_OFFSET_Y + empty_row * CELL_SIZE + CELL_SIZE // 2
                        )
                    empty_row -= 1

            # Fill in new candies from the top
            for row in range(empty_row, -1, -1):
                candy = self.create_candy(row, col, above=True)
                # Offset starting position based on how many candies need to fall
                candy.y = GRID_OFFSET_Y - (empty_row - row + 1) * CELL_SIZE + CELL_SIZE // 2
                self.grid[row][col] = candy

        self.state = GameState.FALLING

    def update_falling_animation(self) -> bool:
        """Update the falling animation. Returns True when complete."""
        done = True
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                candy = self.grid[row][col]
                if candy and candy.y < candy.target_y:
                    candy.y += FALL_SPEED
                    if candy.y >= candy.target_y:
                        candy.y = candy.target_y
                    else:
                        done = False
        return done

    def reverse_swap(self):
        """Reverse a swap that didn't result in a match."""
        if not self.swap_cells:
            return

        pos1, pos2 = self.swap_cells
        r1, c1 = pos1
        r2, c2 = pos2
        candy1 = self.grid[r1][c1]
        candy2 = self.grid[r2][c2]

        # Set target positions back
        candy1.target_x = GRID_OFFSET_X + c2 * CELL_SIZE + CELL_SIZE // 2
        candy1.target_y = GRID_OFFSET_Y + r2 * CELL_SIZE + CELL_SIZE // 2
        candy2.target_x = GRID_OFFSET_X + c1 * CELL_SIZE + CELL_SIZE // 2
        candy2.target_y = GRID_OFFSET_Y + r1 * CELL_SIZE + CELL_SIZE // 2

        self.state = GameState.SWAPPING

    def handle_click(self, pos: Tuple[int, int]):
        """Handle mouse click."""
        if self.state != GameState.IDLE and self.state != GameState.SELECTED:
            return

        grid_pos = self.get_grid_pos(pos)
        if not grid_pos:
            self.selected = None
            self.state = GameState.IDLE
            return

        if self.state == GameState.IDLE:
            self.selected = grid_pos
            self.state = GameState.SELECTED
        elif self.state == GameState.SELECTED:
            if grid_pos == self.selected:
                self.selected = None
                self.state = GameState.IDLE
            elif self.are_adjacent(self.selected, grid_pos):
                self.start_swap(self.selected, grid_pos)
                self.selected = None
            else:
                self.selected = grid_pos

    def update(self):
        """Update game state."""
        if self.state == GameState.SWAPPING:
            if self.update_swap_animation():
                self.complete_swap()
                self.state = GameState.CHECKING

        elif self.state == GameState.CHECKING:
            matches = self.find_matches()
            if matches:
                self.start_disappear(matches)
            else:
                # No matches - reverse the swap if this was a player move
                if self.swap_cells:
                    self.reverse_swap()
                    self.swap_cells = None
                else:
                    self.state = GameState.IDLE

        elif self.state == GameState.DISAPPEARING:
            if self.update_disappear_animation():
                self.remove_matches()
                self.swap_cells = None  # Clear swap cells after successful match
                self.start_falling()

        elif self.state == GameState.FALLING:
            if self.update_falling_animation():
                # Check for chain reactions
                matches = self.find_matches()
                if matches:
                    self.start_disappear(matches)
                else:
                    self.state = GameState.IDLE

    def draw_candy(self, candy: Candy):
        """Draw a single candy."""
        if candy.scale <= 0:
            return

        size = int(CELL_SIZE * 0.8 * candy.scale)
        if size <= 0:
            return

        # Create a surface with alpha
        surface = pygame.Surface((size, size), pygame.SRCALPHA)

        # Draw candy shape (circle with gradient effect)
        color = candy.color
        alpha = int(255 * candy.alpha)

        # Main circle
        pygame.draw.circle(surface, (*color, alpha), (size // 2, size // 2), size // 2)

        # Highlight (smaller, lighter circle offset to top-left)
        highlight_color = tuple(min(c + 60, 255) for c in color)
        highlight_size = size // 4
        pygame.draw.circle(
            surface,
            (*highlight_color, alpha),
            (size // 3, size // 3),
            highlight_size
        )

        # Blit to screen
        x = int(candy.x - size // 2)
        y = int(candy.y - size // 2)
        self.screen.blit(surface, (x, y))

    def draw(self):
        """Draw the game."""
        self.screen.fill(BACKGROUND_COLOR)

        # Draw grid background
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                x = GRID_OFFSET_X + col * CELL_SIZE
                y = GRID_OFFSET_Y + row * CELL_SIZE
                color = GRID_COLOR if (row + col) % 2 == 0 else (70, 74, 82)
                pygame.draw.rect(self.screen, color, (x, y, CELL_SIZE, CELL_SIZE))

        # Draw selection highlight
        if self.selected:
            row, col = self.selected
            x = GRID_OFFSET_X + col * CELL_SIZE
            y = GRID_OFFSET_Y + row * CELL_SIZE
            pygame.draw.rect(self.screen, SELECTED_COLOR, (x, y, CELL_SIZE, CELL_SIZE), 3)

        # Draw candies
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                candy = self.grid[row][col]
                if candy:
                    self.draw_candy(candy)

        # Draw score
        score_text = self.font.render(f"Score: {self.score}", True, TEXT_COLOR)
        self.screen.blit(score_text, (GRID_OFFSET_X, WINDOW_HEIGHT - 40))

        # Draw instructions
        instructions = self.font.render("Click to select, click adjacent to swap", True, (150, 150, 150))
        self.screen.blit(instructions, (GRID_OFFSET_X + 200, WINDOW_HEIGHT - 40))

        pygame.display.flip()

    def run(self):
        """Main game loop."""
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        self.handle_click(event.pos)
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r:
                        # Reset game
                        self.__init__()

            self.update()
            self.draw()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


def main():
    game = CandyCrushGame()
    game.run()


if __name__ == "__main__":
    main()
