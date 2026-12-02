import random
import sys

import pygame

# ---------- Settings ----------
CELL = 20                      # size of one grid square (pixels)
COLS, ROWS = 30, 24            # grid size
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL
HUD_HEIGHT = 40                # top bar for score
START_FPS = 8                  # starting speed
MAX_FPS = 25

# Colors
BG = (18, 18, 24)
GRID = (28, 28, 38)
SNAKE_HEAD = (80, 250, 123)
SNAKE_BODY = (46, 160, 80)
FOOD = (255, 85, 85)
TEXT = (240, 240, 240)
HUD_BG = (10, 10, 14)

UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)


def random_food(snake):
    """Return a random grid cell that is not on the snake."""
    free = [(x, y) for x in range(COLS) for y in range(ROWS) if (x, y) not in snake]
    return random.choice(free)


def draw_text(screen, font, text, color, center):
    surf = font.render(text, True, color)
    rect = surf.get_rect(center=center)
    screen.blit(surf, rect)


def new_game():
    start = (COLS // 2, ROWS // 2)
    snake = [start, (start[0] - 1, start[1]), (start[0] - 2, start[1])]
    return {
        "snake": snake,
        "direction": RIGHT,
        "next_direction": RIGHT,
        "food": random_food(snake),
        "score": 0,
        "fps": START_FPS,
        "game_over": False,
        "paused": False,
    }


def main():
    pygame.init()
    pygame.display.set_caption("Snake Game")
    screen = pygame.display.set_mode((WIDTH, HEIGHT + HUD_HEIGHT))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 24, bold=True)
    big_font = pygame.font.SysFont("arial", 48, bold=True)

    high_score = 0
    state = new_game()

    while True:
        # ---------- Input ----------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

                if state["game_over"]:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        state = new_game()
                    continue

                if event.key == pygame.K_p:
                    state["paused"] = not state["paused"]

                d = state["direction"]
                if event.key in (pygame.K_UP, pygame.K_w) and d != DOWN:
                    state["next_direction"] = UP
                elif event.key in (pygame.K_DOWN, pygame.K_s) and d != UP:
                    state["next_direction"] = DOWN
                elif event.key in (pygame.K_LEFT, pygame.K_a) and d != RIGHT:
                    state["next_direction"] = LEFT
                elif event.key in (pygame.K_RIGHT, pygame.K_d) and d != LEFT:
                    state["next_direction"] = RIGHT

        # ---------- Update ----------
        if not state["game_over"] and not state["paused"]:
            state["direction"] = state["next_direction"]
            snake = state["snake"]
            dx, dy = state["direction"]
            head = (snake[0][0] + dx, snake[0][1] + dy)

            hit_wall = not (0 <= head[0] < COLS and 0 <= head[1] < ROWS)
            hit_self = head in snake[:-1]

            if hit_wall or hit_self:
                state["game_over"] = True
                high_score = max(high_score, state["score"])
            else:
                snake.insert(0, head)
                if head == state["food"]:
                    state["score"] += 10
                    state["fps"] = min(MAX_FPS, START_FPS + state["score"] // 50)
                    if len(snake) == COLS * ROWS:      # board full = win
                        state["game_over"] = True
                        high_score = max(high_score, state["score"])
                    else:
                        state["food"] = random_food(snake)
                else:
                    snake.pop()

        # ---------- Draw ----------
        screen.fill(BG)

        # HUD
        pygame.draw.rect(screen, HUD_BG, (0, 0, WIDTH, HUD_HEIGHT))
        screen.blit(font.render(f"Score: {state['score']}", True, TEXT), (10, 8))
        best = font.render(f"Best: {max(high_score, state['score'])}", True, TEXT)
        screen.blit(best, (WIDTH - best.get_width() - 10, 8))

        # Grid
        for x in range(COLS):
            for y in range(ROWS):
                if (x + y) % 2 == 0:
                    pygame.draw.rect(
                        screen, GRID, (x * CELL, y * CELL + HUD_HEIGHT, CELL, CELL)
                    )

        # Food
        fx, fy = state["food"]
        pygame.draw.rect(
            screen, FOOD, (fx * CELL + 2, fy * CELL + HUD_HEIGHT + 2, CELL - 4, CELL - 4),
            border_radius=6,
        )

        # Snake
        for i, (x, y) in enumerate(state["snake"]):
            color = SNAKE_HEAD if i == 0 else SNAKE_BODY
            pygame.draw.rect(
                screen, color, (x * CELL + 1, y * CELL + HUD_HEIGHT + 1, CELL - 2, CELL - 2),
                border_radius=5,
            )

        # Overlays
        if state["paused"]:
            draw_text(screen, big_font, "PAUSED", TEXT, (WIDTH // 2, HEIGHT // 2 + HUD_HEIGHT))
        if state["game_over"]:
            draw_text(screen, big_font, "GAME OVER", FOOD, (WIDTH // 2, HEIGHT // 2 - 10 + HUD_HEIGHT))
            draw_text(
                screen, font, "Press SPACE to play again  |  ESC to quit",
                TEXT, (WIDTH // 2, HEIGHT // 2 + 40 + HUD_HEIGHT),
            )

        pygame.display.flip()
        clock.tick(state["fps"])


if __name__ == "__main__":
    main()