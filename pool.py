import math
import os
import sys
import pygame
import pymunk
import pymunk.pygame_util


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
    return pygame.font.Font(None, int(size * 1.4))


def main():
    if not pygame.get_init():
        pygame.init()

    screen_width = 1200
    screen_height = 678
    bottom_panel = 50

    screen = pygame.display.set_mode((screen_width, screen_height + bottom_panel))
    pygame.display.set_caption("Pool")

    space = pymunk.Space()
    static_body = space.static_body
    clock = pygame.time.Clock()
    fps = 120

    dia = 36
    pocket_dia = 66
    max_force = 10000
    bg = (50, 50, 50)
    red = (255, 0, 0)

    cue_image = pygame.image.load(_get_asset_path("pool-assets/cue.png")).convert_alpha()
    table_image = pygame.image.load(_get_asset_path("pool-assets/table.png")).convert_alpha()

    all_ball_images = []
    for i in range(1, 17):
        img_path = _get_asset_path(f"pool-assets/ball_{i}.png")
        all_ball_images.append(pygame.image.load(img_path).convert_alpha())

    pixel_font = _load_font(24)
    lives_font = _load_font(16)

    pockets = [
        (55, 63),
        (592, 48),
        (1134, 64),
        (55, 616),
        (592, 629),
        (1134, 616),
    ]

    cushions = [
        [(88, 56), (109, 77), (555, 77), (564, 56)],
        [(621, 56), (630, 77), (1081, 77), (1102, 56)],
        [(89, 621), (110, 600), (556, 600), (564, 621)],
        [(622, 621), (630, 600), (1081, 600), (1102, 621)],
        [(56, 96), (77, 117), (77, 560), (56, 581)],
        [(1143, 96), (1122, 117), (1122, 560), (1143, 581)],
    ]

    def create_cushion(poly_dims):
        body = pymunk.Body(body_type=pymunk.Body.STATIC)
        body.position = (0, 0)
        shape = pymunk.Poly(body, poly_dims)
        shape.elasticity = 0.8
        space.add(body, shape)

    for c in cushions:
        create_cushion(c)

    ball_pivots = {}
    rows = 5
    cue_ball_start_pos = (888, screen_height / 2)

    def create_ball(radius, pos):
        body = pymunk.Body()
        body.position = pos
        shape = pymunk.Circle(body, radius)
        shape.mass = 5
        shape.elasticity = 0.8

        pivot = pymunk.PivotJoint(static_body, body, (0, 0), (0, 0))
        pivot.max_bias = 0
        pivot.max_force = 1000

        space.add(body, shape, pivot)
        ball_pivots[shape] = pivot
        return shape

    class Cue:
        def __init__(self, pos):
            self.original_image = cue_image
            self.angle = 0
            self.image = pygame.transform.rotate(self.original_image, self.angle)
            self.rect = self.image.get_rect()
            self.rect.center = pos

        def update(self, angle):
            self.angle = angle

        def draw(self, surface):
            self.image = pygame.transform.rotate(self.original_image, self.angle)
            surface.blit(
                self.image,
                (
                    self.rect.centerx - self.image.get_width() / 2,
                    self.rect.centery - self.image.get_height() / 2,
                ),
            )

    balls = []
    ball_images = []
    potted_balls = []
    lives = 3
    cue_ball_potted = False
    taking_shot = True
    powering_up = False
    force = 0
    force_direction = 1
    cue_angle = 0.0
    game_over = False
    game_won = False

    def reset_game():
        nonlocal balls, ball_images, potted_balls, lives, cue_ball_potted
        nonlocal taking_shot, powering_up, force, force_direction, cue_angle
        nonlocal game_over, game_won

        for b in balls:
            pivot = ball_pivots.pop(b, None)
            if pivot is not None:
                space.remove(pivot, b, b.body)

        balls = []
        for col in range(rows):
            for row in range(col + 1):
                pos = (
                    250 + (rows - 1 - col) * (dia + 5) * 0.866,
                    screen_height / 2 + (row - col / 2) * (dia + 5),
                )
                balls.append(create_ball(dia / 2, pos))
        balls.append(create_ball(dia / 2, cue_ball_start_pos))

        ball_images = all_ball_images.copy()
        potted_balls = []
        lives = 3
        cue_ball_potted = False
        taking_shot = True
        powering_up = False
        force = 0
        force_direction = 1
        cue_angle = 0.0
        game_over = False
        game_won = False

    reset_game()
    cue = Cue(balls[-1].body.position)

    power_bar = pygame.Surface((10, 20))
    power_bar.fill(red)

    run = True
    while run:
        clock.tick(fps)
        space.step(1 / fps)

        screen.fill(bg)
        screen.blit(table_image, (0, 0))

        cue_ball = balls[-1]
        if any(
            math.hypot(cue_ball.body.position[0] - p[0], cue_ball.body.position[1] - p[1])
            <= pocket_dia / 2
            for p in pockets
        ):
            lives -= 1
            cue_ball_potted = True
            cue_ball.body.position = (-100, -100)
            cue_ball.body.velocity = (0.0, 0.0)
            if lives <= 0:
                game_over = True

        for i in range(len(balls) - 2, -1, -1):
            b = balls[i]
            if any(
                math.hypot(b.body.position[0] - p[0], b.body.position[1] - p[1]) <= pocket_dia / 2
                for p in pockets
            ):
                pivot = ball_pivots.pop(b, None)
                if pivot is not None:
                    space.remove(pivot, b, b.body)
                else:
                    space.remove(b, b.body)
                if i < len(ball_images):
                    potted_balls.append(ball_images.pop(i))
                balls.pop(i)

        if not balls[:-1]:
            game_won = True

        for i, b in enumerate(balls):
            if i < len(ball_images):
                screen.blit(
                    ball_images[i],
                    (b.body.position[0] - b.radius, b.body.position[1] - b.radius),
                )

        taking_shot = all(
            b.body.velocity.length < 1
            for b in (balls[:-1] if cue_ball_potted else balls)
        )

        if taking_shot and not game_over and not game_won:
            if cue_ball_potted:
                balls[-1].body.position = cue_ball_start_pos
                balls[-1].body.velocity = (0.0, 0.0)
                cue_ball_potted = False
            mouse_pos = pygame.mouse.get_pos()
            cue.rect.center = balls[-1].body.position
            x_dist = balls[-1].body.position[0] - mouse_pos[0]
            y_dist = -(balls[-1].body.position[1] - mouse_pos[1])
            cue_angle = math.degrees(math.atan2(y_dist, x_dist))
            cue.update(cue_angle)
            cue.draw(screen)

        if powering_up and not game_over and not game_won:
            force += 100 * force_direction
            if force >= max_force or force <= 0:
                force_direction *= -1
            for bar_idx in range(math.ceil(force / 2000)):
                screen.blit(
                    power_bar,
                    (
                        balls[-1].body.position[0] - 30 + (bar_idx * 15),
                        balls[-1].body.position[1] + 30,
                    ),
                )
        elif not powering_up and taking_shot and force > 0:
            x_impulse = math.cos(math.radians(cue_angle))
            y_impulse = math.sin(math.radians(cue_angle))
            balls[-1].body.apply_impulse_at_local_point(
                (force * -x_impulse, force * y_impulse), (0, 0)
            )
            force = 0
            force_direction = 1

        pygame.draw.rect(screen, bg, (0, screen_height, screen_width, bottom_panel))

        if game_won:
            status_text = pixel_font.render(
                "YOU WIN - PRESS R TO RESTART", True, (255, 255, 255)
            )
            screen.blit(
                status_text,
                status_text.get_rect(
                    center=(screen_width // 2, screen_height + bottom_panel // 2)
                ),
            )
        elif game_over:
            status_text = pixel_font.render(
                "GAME OVER - PRESS R TO RESTART", True, (255, 255, 255)
            )
            screen.blit(
                status_text,
                status_text.get_rect(
                    center=(screen_width // 2, screen_height + bottom_panel // 2)
                ),
            )
        else:
            lives_text = lives_font.render(f"LIVES: {lives}", True, (255, 255, 255))
            screen.blit(
                lives_text,
                lives_text.get_rect(
                    midright=(screen_width - 20, screen_height + bottom_panel // 2)
                ),
            )
            for i, p_ball in enumerate(potted_balls):
                screen.blit(p_ball, (160 + (i * 50), screen_height + 10))

        for event in pygame.event.get(
            (pygame.QUIT, pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)
        ):
            if event.type == pygame.QUIT:
                run = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    run = False
                elif event.key == pygame.K_r and (game_over or game_won):
                    reset_game()
            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and taking_shot
                and not game_won
                and not game_over
            ):
                powering_up = True
            elif (
                event.type == pygame.MOUSEBUTTONUP
                and event.button == 1
                and taking_shot
                and not game_won
                and not game_over
            ):
                powering_up = False

        pygame.display.update()


if __name__ == "__main__":
    main()
    pygame.quit()
    sys.exit()