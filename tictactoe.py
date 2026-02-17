import sys

import pygame as pg
from pygame.locals import QUIT, MOUSEBUTTONDOWN


WIDTH = 400
BOARD_HEIGHT = 400
STATUS_HEIGHT = 100
WINDOW_HEIGHT = BOARD_HEIGHT + STATUS_HEIGHT

BACKGROUND = (255, 255, 255)
LINE_COLOR = (0, 0, 0)
STATUS_BG = (0, 0, 0)
STATUS_FG = (255, 255, 255)
WIN_LINE_COLOR = (250, 0, 0)

FPS = 60
PAUSE_AFTER_WIN_MS = 10_000
PAUSE_AFTER_DRAW_MS = 10_000


current_player = "x"
current_winner = None
is_draw = False
game_over_at_ms = None
win_line = None  # (start_pos, end_pos) or None

grid = [[None] * 3 for _ in range(3)]

pg.init()
clock = pg.time.Clock()
screen = pg.display.set_mode((WIDTH, WINDOW_HEIGHT), 0, 32)  # 400 x 500 display
pg.display.set_caption("Tic Tac Toe")


def _cell_rect(row: int, col: int) -> pg.Rect:
    cell_w = WIDTH / 3
    cell_h = BOARD_HEIGHT / 3
    x = int(col * cell_w)
    y = int(row * cell_h)
    return pg.Rect(x, y, int(cell_w), int(cell_h))


def _cell_center(row: int, col: int) -> tuple[int, int]:
    rect = _cell_rect(row, col)
    return rect.centerx, rect.centery

def game_initiating_window() -> None:
    """Initializes (or re-initializes) the game window."""
    screen.fill(BACKGROUND)

    # Grid lines
    pg.draw.line(screen, LINE_COLOR, (WIDTH / 3, 0), (WIDTH / 3, BOARD_HEIGHT), 7)
    pg.draw.line(screen, LINE_COLOR, (WIDTH / 3 * 2, 0), (WIDTH / 3 * 2, BOARD_HEIGHT), 7)
    pg.draw.line(screen, LINE_COLOR, (0, BOARD_HEIGHT / 3), (WIDTH, BOARD_HEIGHT / 3), 7)
    pg.draw.line(
        screen,
        LINE_COLOR,
        (0, BOARD_HEIGHT / 3 * 2),
        (WIDTH, BOARD_HEIGHT / 3 * 2),
        7,
    )

    draw_status()
    pg.display.update()

def draw_status():
    """draws the status bar"""
    global is_draw
    if current_winner is None:
        message = current_player.upper() + "'s Turn"
    else:
        message = current_winner.upper() + " won!"

    if is_draw:
        message = "Game Draw!"

    font = pg.font.Font(None, 36)
    text = font.render(message, True, STATUS_FG)
    screen.fill(STATUS_BG, (0, BOARD_HEIGHT, WIDTH, STATUS_HEIGHT))
    text_rect = text.get_rect(center=(WIDTH / 2, BOARD_HEIGHT + STATUS_HEIGHT / 2))
    screen.blit(text, text_rect)
    pg.display.update()

def _set_win_line_for_row(row: int) -> None:
    global win_line
    cy = _cell_center(row, 1)[1]
    win_line = ((0, cy), (WIDTH, cy))


def _set_win_line_for_col(col: int) -> None:
    global win_line
    cx = _cell_center(1, col)[0]
    win_line = ((cx, 0), (cx, BOARD_HEIGHT))


def _set_win_line_for_diag() -> None:
    global win_line
    start = _cell_center(0, 0)
    end = _cell_center(2, 2)
    win_line = (start, end)


def _set_win_line_for_anti_diag() -> None:
    global win_line
    start = _cell_center(0, 2)
    end = _cell_center(2, 0)
    win_line = (start, end)


def check_win() -> None:
    """Checks game grid for wins or draws and prepares win UI state."""
    global current_winner, is_draw, game_over_at_ms

    if current_winner is not None or is_draw:
        return

    # Rows
    for row in range(3):
        if grid[row][0] is not None and grid[row][0] == grid[row][1] == grid[row][2]:
            current_winner = grid[row][0]
            _set_win_line_for_row(row)
            break

    # Cols
    if current_winner is None:
        for col in range(3):
            if grid[0][col] is not None and grid[0][col] == grid[1][col] == grid[2][col]:
                current_winner = grid[0][col]
                _set_win_line_for_col(col)
                break

    # Diagonals
    if current_winner is None and grid[0][0] is not None and grid[0][0] == grid[1][1] == grid[2][2]:
        current_winner = grid[0][0]
        _set_win_line_for_diag()

    if current_winner is None and grid[0][2] is not None and grid[0][2] == grid[1][1] == grid[2][0]:
        current_winner = grid[0][2]
        _set_win_line_for_anti_diag()

    if current_winner is None and all(all(cell is not None for cell in row) for row in grid):
        is_draw = True

    if current_winner is not None or is_draw:
        game_over_at_ms = pg.time.get_ticks()

    draw_status()

def drawXO(row: int, col: int) -> None:
    """Draws the X's and O's on the board (row/col are 0-based)."""
    global current_player

    rect = _cell_rect(row, col)
    padding = 18
    x0, y0 = rect.left + padding, rect.top + padding
    x1, y1 = rect.right - padding, rect.bottom - padding

    grid[row][col] = current_player

    if current_player == "x":
        pg.draw.line(screen, LINE_COLOR, (x0, y0), (x1, y1), 6)
        pg.draw.line(screen, LINE_COLOR, (x0, y1), (x1, y0), 6)
        current_player = "o"
    else:
        center = rect.center
        radius = min(rect.width, rect.height) // 2 - padding
        pg.draw.circle(screen, LINE_COLOR, center, radius, 6)
        current_player = "x"

    pg.display.update(rect)

def user_click():
    """finds the position of the user's click"""
    x, y = pg.mouse.get_pos()
    if y >= BOARD_HEIGHT:
        return

    cell_w = WIDTH / 3
    cell_h = BOARD_HEIGHT / 3
    col = int(x // cell_w)
    row = int(y // cell_h)

    if 0 <= row < 3 and 0 <= col < 3 and grid[row][col] is None:
        drawXO(row, col)
        check_win()



def reset_game() -> None:
    """Restarts game on win or draw."""
    global grid, current_winner, current_player, is_draw, game_over_at_ms, win_line
    current_player = "x"
    current_winner = None
    is_draw = False
    game_over_at_ms = None
    win_line = None
    grid = [[None] * 3 for _ in range(3)]
    game_initiating_window()

game_initiating_window()

while True:  # continue loop until user closes the window
    now_ms = pg.time.get_ticks()

    # If game ended, auto-reset after the specified delay.
    if game_over_at_ms is not None:
        delay = PAUSE_AFTER_WIN_MS if current_winner is not None else PAUSE_AFTER_DRAW_MS
        if now_ms - game_over_at_ms >= delay:
            reset_game()
            continue

    for event in pg.event.get():  # check for new events
        if event.type == QUIT:
            pg.quit()
            sys.exit()

        if event.type == MOUSEBUTTONDOWN and game_over_at_ms is None:
            user_click()

    # Draw win line (if any) on top of the board.
    if win_line is not None:
        (sx, sy), (ex, ey) = win_line
        pg.draw.line(screen, WIN_LINE_COLOR, (sx, sy), (ex, ey), 6)

    pg.display.update()
    clock.tick(FPS)