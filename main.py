import asyncio
import pygame
import chess
import os
import math
import random

# --- KONFIGURACJA ---
WIDTH, HEIGHT = 800, 800
BOARD_SIZE = 640
OFFSET_X = (WIDTH - BOARD_SIZE) // 2
OFFSET_Y = (HEIGHT - BOARD_SIZE) // 2
SQ_SIZE = BOARD_SIZE // 8

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Szachy")
clock = pygame.time.Clock()

font_btn = pygame.font.SysFont("arial", 18, bold=True)
font_banner = pygame.font.SysFont("arial", 32, bold=True)
font_sub = pygame.font.SysFont("arial", 18, bold=True)

# --- ŁADOWANIE GRAFIK ---
bg_img = pygame.transform.scale(pygame.image.load("assets/bg.png"), (WIDTH, HEIGHT))
board_img_normal = pygame.transform.scale(pygame.image.load("assets/board.png"), (BOARD_SIZE, BOARD_SIZE))
board_img_flipped = pygame.transform.rotate(board_img_normal, 180)

crown_path = os.path.join("pliki", "crown.png")
crown_img = None
if os.path.exists(crown_path):
    crown_img = pygame.transform.scale(pygame.image.load(crown_path), (int(SQ_SIZE * 0.45), int(SQ_SIZE * 0.35)))

PIECE_FILES = {
    'P': 'wP.png', 'R': 'wR.png', 'N': 'wN.png', 'B': 'wB.png', 'Q': 'wQ.png', 'K': 'wK.png',
    'p': 'bP.png', 'r': 'bR.png', 'n': 'bN.png', 'b': 'bB.png', 'q': 'bQ.png', 'k': 'bK.png'
}

pieces_img = {}
for symbol, filename in PIECE_FILES.items():
    path = os.path.join("assets", "pieces", filename)
    img = pygame.image.load(path)
    pieces_img[symbol] = pygame.transform.scale(img, (SQ_SIZE, SQ_SIZE))

# --- STAN GRY I ANIMACJI ---
board = chess.Board()
selected_sq = None
auto_flip = True
btn_rect = pygame.Rect(WIDTH - 210, 18, 190, 38)

mate_anim_timer = 0.0
confetti = []

def reset_game():
    global selected_sq, mate_anim_timer, confetti
    board.reset()
    selected_sq = None
    mate_anim_timer = 0.0
    confetti = []

def start_mate_animation():
    global mate_anim_timer, confetti
    mate_anim_timer = 0.01
    colors = [(255, 215, 0), (255, 180, 0), (255, 245, 150), (255, 100, 100), (100, 220, 255)]
    confetti = []
    for _ in range(80):
        confetti.append({
            "x": random.uniform(OFFSET_X, OFFSET_X + BOARD_SIZE),
            "y": random.uniform(OFFSET_Y - 120, OFFSET_Y),
            "vx": random.uniform(-1.2, 1.2),
            "vy": random.uniform(2.0, 4.5),
            "size": random.randint(5, 9),
            "color": random.choice(colors),
            "angle": random.uniform(0, 6.28),
            "spin": random.uniform(-0.15, 0.15),
        })

def is_board_flipped():
    return auto_flip and (board.turn == chess.BLACK)

def sq_to_screen(sq, flipped):
    file_idx = chess.square_file(sq)
    rank_idx = chess.square_rank(sq)
    if not flipped:
        col, row = file_idx, 7 - rank_idx
    else:
        col, row = 7 - file_idx, rank_idx
    return OFFSET_X + col * SQ_SIZE, OFFSET_Y + row * SQ_SIZE

def screen_to_sq(mx, my, flipped):
    if not (OFFSET_X <= mx < OFFSET_X + BOARD_SIZE and OFFSET_Y <= my < OFFSET_Y + BOARD_SIZE):
        return None
    col = (mx - OFFSET_X) // SQ_SIZE
    row = (my - OFFSET_Y) // SQ_SIZE
    if not flipped:
        file_idx, rank_idx = col, 7 - row
    else:
        file_idx, rank_idx = 7 - col, row
    return chess.square(file_idx, rank_idx)

def find_checkmating_piece_sq(current_board):
    if not current_board.is_checkmate():
        return None
    king_sq = current_board.king(current_board.turn)
    if king_sq is None:
        return None
    enemy_color = not current_board.turn
    for sq in current_board.attackers(enemy_color, king_sq):
        return sq
    return None

def draw_crown_inside_square(sq_x, sq_y, scale=1.0):
    if crown_img is not None:
        w = max(1, min(SQ_SIZE - 8, int(crown_img.get_width() * scale)))
        h = max(1, min(SQ_SIZE // 2, int(crown_img.get_height() * scale)))
        scaled = pygame.transform.scale(crown_img, (w, h))
        cx = sq_x + (SQ_SIZE - w) // 2
        cy = sq_y + 4
        screen.blit(scaled, (cx, cy))
        return

    cx = sq_x + SQ_SIZE // 2
    top_y = sq_y + 5
    base_y = sq_y + 23
    w = max(8, int(18 * scale))
    points = [
        (cx - w, base_y),
        (cx - w, top_y + 6),
        (cx - w // 2, top_y + 11),
        (cx, top_y),
        (cx + w // 2, top_y + 11),
        (cx + w, top_y + 6),
        (cx + w, base_y),
    ]
    pygame.draw.polygon(screen, (255, 215, 0), points)
    pygame.draw.polygon(screen, (140, 90, 0), points, 2)

def draw_toggle_button():
    bg_color = (45, 135, 75) if auto_flip else (120, 60, 60)
    pygame.draw.rect(screen, (20, 20, 20), btn_rect.move(2, 3), border_radius=10)
    pygame.draw.rect(screen, bg_color, btn_rect, border_radius=10)
    pygame.draw.rect(screen, (235, 235, 235), btn_rect, 2, border_radius=10)

    label = f"Auto-obrót: {'TAK' if auto_flip else 'NIE'}"
    txt = font_btn.render(label, True, (255, 255, 255))
    screen.blit(txt, txt.get_rect(center=btn_rect.center))

def draw_mate_effects(flipped, dt):
    global mate_anim_timer
    mate_anim_timer += dt

    mating_sq = find_checkmating_piece_sq(board)
    if mating_sq is not None:
        mx_sq, my_sq = sq_to_screen(mating_sq, flipped)
        pulse = (math.sin(mate_anim_timer * 6) + 1) * 0.5
        glow_surf = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
        glow_surf.fill((255, 215, 0, int(65 + pulse * 85)))
        screen.blit(glow_surf, (mx_sq, my_sq))
        pygame.draw.rect(screen, (255, 215, 0), (mx_sq + 2, my_sq + 2, SQ_SIZE - 4, SQ_SIZE - 4), width=3, border_radius=6)

        drop_t = min(1.0, mate_anim_timer / 0.5)
        ease_out = 1 - (1 - drop_t) ** 3
        y_offset = int((1 - ease_out) * 18) + (int(math.sin(mate_anim_timer * 5) * 2) if drop_t >= 1.0 else 0)
        scale = 0.85 + 0.2 * ease_out + (pulse * 0.06 if drop_t >= 1.0 else 0)
        draw_crown_inside_square(mx_sq, my_sq + y_offset, scale=scale)

    board_clip = pygame.Rect(OFFSET_X, OFFSET_Y, BOARD_SIZE, BOARD_SIZE)
    prev_clip = screen.get_clip()
    screen.set_clip(board_clip)
    for p in confetti:
        p["x"] += p["vx"] + math.sin(mate_anim_timer * 3 + p["angle"]) * 0.6
        p["y"] += p["vy"]
        p["angle"] += p["spin"]
        if p["y"] > OFFSET_Y + BOARD_SIZE:
            p["y"] = OFFSET_Y - 10
            p["x"] = random.uniform(OFFSET_X, OFFSET_X + BOARD_SIZE)
        w = max(2, int(p["size"] * abs(math.cos(p["angle"]))))
        pygame.draw.rect(screen, p["color"], (int(p["x"]), int(p["y"]), w, p["size"]))
    screen.set_clip(prev_clip)

    winner = "Białe" if board.turn == chess.BLACK else "Czarne"
    banner_w, banner_h = 440, 72
    banner_rect = pygame.Rect((WIDTH - banner_w) // 2, (HEIGHT - banner_h) // 2, banner_w, banner_h)
    overlay = pygame.Surface((banner_w, banner_h), pygame.SRCALPHA)
    overlay.fill((20, 20, 25, 220))
    screen.blit(overlay, banner_rect.topleft)
    pygame.draw.rect(screen, (255, 215, 0), banner_rect, 3, border_radius=12)

    title = font_banner.render(f"SZACH-MAT! Wygrywają {winner}", True, (255, 220, 70))
    sub = font_sub.render("Naciśnij [R], aby zagrać ponownie", True, (230, 230, 230))
    screen.blit(title, title.get_rect(center=(WIDTH // 2, banner_rect.y + 25)))
    screen.blit(sub, sub.get_rect(center=(WIDTH // 2, banner_rect.y + 53)))

def draw_capture_indicator(tx, ty):
    cap_surf = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
    cap_surf.fill((235, 50, 50, 95))
    screen.blit(cap_surf, (tx, ty))
    pygame.draw.rect(screen, (220, 25, 25), (tx + 2, ty + 2, SQ_SIZE - 4, SQ_SIZE - 4), width=5, border_radius=8)

def draw(dt):
    flipped = is_board_flipped()

    screen.blit(bg_img, (0, 0))
    screen.blit(board_img_flipped if flipped else board_img_normal, (OFFSET_X, OFFSET_Y))

    if board.is_check():
        king_sq = board.king(board.turn)
        if king_sq is not None:
            kx, ky = sq_to_screen(king_sq, flipped)
            red_surf = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
            red_surf.fill((220, 30, 30, 155))
            screen.blit(red_surf, (kx, ky))

    if selected_sq is not None:
        sx, sy = sq_to_screen(selected_sq, flipped)
        s = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
        s.fill((255, 255, 0, 100))
        screen.blit(s, (sx, sy))

        for move in board.legal_moves:
            if move.from_square == selected_sq:
                tx, ty = sq_to_screen(move.to_square, flipped)
                if board.is_capture(move):
                    draw_capture_indicator(tx, ty)
                else:
                    center = (tx + SQ_SIZE // 2, ty + SQ_SIZE // 2)
                    pygame.draw.circle(screen, (50, 200, 50), center, 12)

    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece:
            px, py = sq_to_screen(sq, flipped)
            screen.blit(pieces_img[piece.symbol()], (px, py))

    if board.is_checkmate():
        draw_mate_effects(flipped, dt)

    draw_toggle_button()
    pygame.display.flip()

async def main():
    global selected_sq, auto_flip

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        draw(dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()

                if btn_rect.collidepoint(mx, my):
                    auto_flip = not auto_flip
                    continue

                if not board.is_game_over():
                    flipped = is_board_flipped()
                    clicked_sq = screen_to_sq(mx, my, flipped)

                    if clicked_sq is not None:
                        if selected_sq is None:
                            piece = board.piece_at(clicked_sq)
                            if piece and piece.color == board.turn:
                                selected_sq = clicked_sq
                        else:
                            move = chess.Move(selected_sq, clicked_sq)
                            if chess.Move(selected_sq, clicked_sq, promotion=chess.QUEEN) in board.legal_moves:
                                move = chess.Move(selected_sq, clicked_sq, promotion=chess.QUEEN)

                            if move in board.legal_moves:
                                board.push(move)
                                selected_sq = None
                                if board.is_checkmate():
                                    start_mate_animation()
                            else:
                                piece = board.piece_at(clicked_sq)
                                selected_sq = clicked_sq if (piece and piece.color == board.turn) else None

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    reset_game()
                elif event.key == pygame.K_o:
                    auto_flip = not auto_flip

        await asyncio.sleep(0)

    pygame.quit()

if __name__ == "__main__":
    asyncio.run(main())
