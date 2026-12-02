import ctypes
import os
import sys
import pygame


def _get_asset_path(relative_path):
    base_dirs = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dirs.append(sys._MEIPASS)
    base_dirs.append(os.path.dirname(os.path.abspath(__file__)))
    for folder in base_dirs:
        candidate = os.path.join(folder, relative_path)
        if os.path.exists(candidate):
            return candidate
    return os.path.join(base_dirs[0], relative_path)


def _load_font(size):
    for font_name in ("pixeled.ttf", "Pixeled.ttf"):
        path = _get_asset_path(font_name)
        if os.path.exists(path):
            try:
                return pygame.font.Font(path, size)
            except (OSError, pygame.error):
                pass
    return pygame.font.SysFont(None, int(size * 1.25))


def main():
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass

    if not pygame.get_init():
        pygame.init()

    width = 893
    height = 800
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Arcade Flashback Classics - Breakout")
    clock = pygame.time.Clock()
    fps = 60

    white = (255, 255, 255)
    grey = (212, 210, 212)
    black = (0, 0, 0)
    blue = (0, 97, 148)
    red = (162, 8, 8)
    orange = (183, 119, 0)
    green = (0, 127, 33)
    yellow = (197, 199, 37)

    base_velocity = 4
    paddle_width = 60
    paddle_height = 20
    wall_width = 16
    brick_width = 55
    brick_height = 16
    x_gap = 7
    y_gap = 5

    class Brick(pygame.sprite.Sprite):
        def __init__(self, color, b_width, b_height):
            super().__init__()
            self.image = pygame.Surface([b_width, b_height])
            pygame.draw.rect(self.image, color, [0, 0, b_width, b_height])
            self.rect = self.image.get_rect()

    class Paddle(pygame.sprite.Sprite):
        def __init__(self, color, p_width, p_height):
            super().__init__()
            self.image = pygame.Surface([p_width, p_height])
            pygame.draw.rect(self.image, color, [0, 0, p_width, p_height])
            self.rect = self.image.get_rect()

        def move_right(self, pixels):
            self.rect.x += pixels
            if self.rect.x > width - wall_width - paddle_width:
                self.rect.x = width - wall_width - paddle_width

        def move_left(self, pixels):
            self.rect.x -= pixels
            if self.rect.x < wall_width:
                self.rect.x = wall_width

    class Ball(pygame.sprite.Sprite):
        def __init__(self, color, ball_w, ball_h):
            super().__init__()
            self.image = pygame.Surface([ball_w, ball_h])
            self.image.fill(color)
            self.rect = self.image.get_rect()
            self.velocity = [base_velocity, -base_velocity]

        def update(self):
            self.rect.x += self.velocity[0]
            self.rect.y += self.velocity[1]

    all_sprites_list = pygame.sprite.Group()
    all_bricks = pygame.sprite.Group()

    paddle = Paddle(blue, paddle_width, paddle_height)
    ball = Ball(white, 10, 10)

    def clear_bricks():
        for b in list(all_bricks):
            all_bricks.remove(b)
            all_sprites_list.remove(b)

    def create_default_bricks():
        row_colors = [red, red, orange, orange, green, green, yellow, yellow]
        for j, color in enumerate(row_colors):
            for i in range(14):
                brick = Brick(color, brick_width, brick_height)
                brick.rect.x = wall_width + i * (brick_width + x_gap)
                brick.rect.y = 215 + j * (y_gap + brick_height)
                all_sprites_list.add(brick)
                all_bricks.add(brick)

    def create_generated_level(lvl_num):
        clear_bricks()
        rows = min(8, 4 + (lvl_num - 2) // 2)
        row_colors = [red, orange, green, yellow]
        pattern = lvl_num % 4

        for row in range(rows):
            for column in range(14):
                if pattern == 0:
                    include_brick = (column + row + lvl_num) % 6 != 0
                elif pattern == 1:
                    include_brick = (column + row * 2 + lvl_num) % 4 != 0
                elif pattern == 2:
                    include_brick = abs(column - 6.5) <= 2.5 + row
                else:
                    include_brick = column % 4 != (row + lvl_num) % 4

                if include_brick:
                    color = row_colors[(row + lvl_num - 2) % len(row_colors)]
                    brick = Brick(color, brick_width, brick_height)
                    brick.rect.topleft = (
                        wall_width + column * (brick_width + x_gap),
                        215 + row * (brick_height + y_gap),
                    )
                    all_bricks.add(brick)
                    all_sprites_list.add(brick)

    def load_level(lvl_num):
        filename = "level.txt" if lvl_num == 1 else f"level{lvl_num}.txt"
        path = _get_asset_path(filename)
        if not os.path.isfile(path):
            if lvl_num > 1:
                create_generated_level(lvl_num)
                return True
            return False

        colors = {
            "R": red,
            "O": orange,
            "G": green,
            "Y": yellow,
            "1": red,
            "2": orange,
            "3": green,
            "4": yellow,
            "#": white,
            "X": white,
        }
        clear_bricks()
        with open(path, "r", encoding="utf-8") as level_file:
            for row, line in enumerate(level_file):
                if row >= 8:
                    break
                for column, symbol in enumerate(line.rstrip("\r\n").upper()):
                    if column >= 14:
                        break
                    color = colors.get(symbol)
                    if color is not None:
                        brick = Brick(color, brick_width, brick_height)
                        brick.rect.topleft = (
                            wall_width + column * (brick_width + x_gap),
                            215 + row * (brick_height + y_gap),
                        )
                        all_bricks.add(brick)
                        all_sprites_list.add(brick)
        return True

    def reset_match():
        nonlocal score, lives, level_number, game_over, won
        score = 0
        lives = 3
        level_number = 1
        game_over = False
        won = False

        all_sprites_list.empty()
        all_bricks.empty()

        if not load_level(1):
            create_default_bricks()

        paddle.rect.x = width // 2 - paddle_width // 2
        paddle.rect.y = height - 65

        ball.rect.center = (width // 2, height // 2)
        ball.velocity = [base_velocity, -base_velocity]

        all_sprites_list.add(paddle)
        all_sprites_list.add(ball)

    score = 0
    lives = 3
    level_number = 1
    game_over = False
    won = False
    reset_match()

    hud_font = _load_font(22)
    game_over_font = _load_font(40)

    run = True
    while run:
        clock.tick(fps)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    run = False
                elif game_over and event.key == pygame.K_r:
                    reset_match()

        if game_over:
            screen.fill(black)
            title = game_over_font.render("YOU WIN!" if won else "GAME OVER", True, white)
            score_text = hud_font.render(f"SCORE: {score}", True, white)
            prompt = hud_font.render("R: RESTART   ESC: QUIT", True, white)
            screen.blit(title, title.get_rect(center=(width // 2, height // 2 - 60)))
            screen.blit(score_text, score_text.get_rect(center=(width // 2, height // 2)))
            screen.blit(prompt, prompt.get_rect(center=(width // 2, height // 2 + 50)))
            pygame.display.flip()
            continue

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            paddle.move_left(10)
        if keys[pygame.K_RIGHT]:
            paddle.move_right(10)

        ball.update()

        if ball.rect.y <= 20:
            ball.velocity[1] = abs(ball.velocity[1])

        if ball.rect.x >= width - wall_width - 10:
            ball.velocity[0] = -abs(ball.velocity[0])

        if ball.rect.x <= wall_width:
            ball.velocity[0] = abs(ball.velocity[0])

        if ball.rect.colliderect(paddle.rect):
            if ball.velocity[1] > 0:
                ball.rect.y = paddle.rect.y - ball.rect.height
                ball.velocity[1] = -abs(ball.velocity[1])
                hit_pos = (ball.rect.centerx - paddle.rect.centerx) / (paddle_width / 2)
                ball.velocity[0] = int(hit_pos * 6)

        for brick in list(all_bricks):
            if ball.rect.colliderect(brick.rect):
                if (
                    abs(ball.rect.right - brick.rect.left) < 10
                    or abs(ball.rect.left - brick.rect.right) < 10
                ):
                    ball.velocity[0] = -ball.velocity[0]
                else:
                    ball.velocity[1] = -ball.velocity[1]
                all_bricks.remove(brick)
                all_sprites_list.remove(brick)
                score += 1
                break

        if ball.rect.y > height:
            lives -= 1
            if lives <= 0:
                game_over = True
            else:
                ball.rect.center = (width // 2, height // 2)
                ball.velocity = [base_velocity, -base_velocity]

        if not all_bricks and not game_over:
            level_number += 1
            if not load_level(level_number):
                won = True
                game_over = True
            else:
                ball.rect.center = (width // 2, height // 2)
                ball.velocity = [base_velocity, -base_velocity]

        screen.fill(black)

        pygame.draw.line(screen, grey, [0, 19], [width, 19], 40)
        pygame.draw.line(screen, grey, [(wall_width / 2) - 1, 0], [(wall_width / 2) - 1, height], wall_width)
        pygame.draw.line(screen, grey, [(width - wall_width / 2) - 1, 0], [(width - wall_width / 2) - 1, height], wall_width)

        pygame.draw.line(screen, blue, [(wall_width / 2) - 1, height - 65 + paddle_height / 2 - 54 / 2], [(wall_width / 2) - 1, height - 65 + paddle_height / 2 - 54 / 2 + 54], wall_width)
        pygame.draw.line(screen, blue, [(width - wall_width / 2) - 1, height - 65 + paddle_height / 2 - 54 / 2], [(width - wall_width / 2) - 1, height - 65 + paddle_height / 2 - 54 / 2 + 54], wall_width)

        pygame.draw.line(screen, red, [(wall_width / 2) - 1, 212.5], [(wall_width / 2) - 1, 212.5 + 2 * brick_height + 2 * y_gap], wall_width)
        pygame.draw.line(screen, red, [(width - wall_width / 2) - 1, 212.5], [(width - wall_width / 2) - 1, 212.5 + 2 * brick_height + 2 * y_gap], wall_width)

        pygame.draw.line(screen, orange, [(wall_width / 2) - 1, 212.5 + 2 * brick_height + 2 * y_gap], [(wall_width / 2) - 1, 212.5 + 4 * brick_height + 4 * y_gap], wall_width)
        pygame.draw.line(screen, orange, [(width - wall_width / 2) - 1, 212.5 + 2 * brick_height + 2 * y_gap], [(width - wall_width / 2) - 1, 212.5 + 4 * brick_height + 4 * y_gap], wall_width)

        pygame.draw.line(screen, green, [(wall_width / 2) - 1, 212.5 + 4 * brick_height + 4 * y_gap], [(wall_width / 2) - 1, 212.5 + 6 * brick_height + 6 * y_gap], wall_width)
        pygame.draw.line(screen, green, [(width - wall_width / 2) - 1, 212.5 + 4 * brick_height + 4 * y_gap], [(width - wall_width / 2) - 1, 212.5 + 6 * brick_height + 6 * y_gap], wall_width)

        pygame.draw.line(screen, yellow, [(wall_width / 2) - 1, 212.5 + 6 * brick_height + 6 * y_gap], [(wall_width / 2) - 1, 212.5 + 8 * brick_height + 8 * y_gap], wall_width)
        pygame.draw.line(screen, yellow, [(width - wall_width / 2) - 1, 212.5 + 6 * brick_height + 6 * y_gap], [(width - wall_width / 2) - 1, 212.5 + 8 * brick_height + 8 * y_gap], wall_width)

        all_sprites_list.draw(screen)
        score_text = hud_font.render(f"SCORE: {score}", True, white)
        lives_text = hud_font.render(f"LIVES: {lives}", True, white)
        level_text = hud_font.render(f"LEVEL: {level_number}", True, white)
        screen.blit(score_text, (30, 55))
        screen.blit(lives_text, lives_text.get_rect(center=(width // 2, 67)))
        screen.blit(level_text, (width - level_text.get_width() - 30, 55))
        pygame.display.flip()


if __name__ == "__main__":
    main()
    pygame.quit()
    sys.exit()