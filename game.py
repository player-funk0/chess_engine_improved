import os
import threading
import pygame
from board import Board
from evaluate import Evaluate
from search import Search

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

AI_DEPTH = 4   # iterative deepening target depth (increase for stronger/slower play)


class Game:
    def __init__(self):
        pygame.init()

        self.board    = Board()
        self.evaluate = Evaluate()
        self.search   = Search()

        self.screen_size = 1000
        self.screen      = pygame.display.set_mode((self.screen_size, self.screen_size))
        pygame.display.set_caption('Chess Engine')
        self.font  = pygame.font.SysFont(None, 36)
        self.clock = pygame.time.Clock()
        self.running = True

        self.square_size = self.screen_size // 10
        self.board_size  = len(self.board.state)
        self.piece_size  = int(self.square_size * 0.80)

        self.selected_square = None
        self.current_row     = None
        self.current_col     = None
        self.active_team     = 1          # 1 = white (human), -1 = black (AI)

        self.white_king_check_pos = None
        self.black_king_check_pos = None

        self.promotion_possible = False
        self.promotion_rects    = {}
        self.matched_moves      = []

        self.white_win = False
        self.black_win = False
        self.stalemate = False

        # AI threading
        self.ai_thinking   = False
        self._ai_move_lock = threading.Lock()
        self._pending_move  = None   # set by background thread when ready

        def _img(name):
            path = os.path.join(BASE_DIR, name)
            return pygame.transform.smoothscale(
                pygame.image.load(path), (self.piece_size, self.piece_size))

        self.piece_images = {
             1: _img('w_pawn_png_1024px.png'),
             2: _img('w_knight_png_1024px.png'),
             3: _img('w_bishop_png_1024px.png'),
             4: _img('w_rook_png_1024px.png'),
             5: _img('w_queen_png_1024px.png'),
             6: _img('w_king_png_1024px.png'),
            -1: _img('b_pawn_png_1024px.png'),
            -2: _img('b_knight_png_1024px.png'),
            -3: _img('b_bishop_png_1024px.png'),
            -4: _img('b_rook_png_1024px.png'),
            -5: _img('b_queen_png_1024px.png'),
            -6: _img('b_king_png_1024px.png'),
        }

    # ── AI background thread ───────────────────────────────────────────────────

    def _ai_worker(self):
        print(f'\nAI thinking (depth {AI_DEPTH})…')
        best_eval, best_move = self.search.minmax(self.board, -1, AI_DEPTH)
        print(f'AI chose {best_move}  eval={best_eval:+.2f}')
        with self._ai_move_lock:
            self._pending_move = best_move
        self.ai_thinking = False

    def _start_ai(self):
        if not self.ai_thinking:
            self.ai_thinking = True
            t = threading.Thread(target=self._ai_worker, daemon=True)
            t.start()

    def _apply_pending_move(self):
        with self._ai_move_lock:
            move = self._pending_move
            self._pending_move = None
        if move is None:
            # No legal moves – should have been caught by check_for_win
            self.active_team = 1
            return
        self.board.move_piece(move[0], move[1], move[2], move[3], move[4])
        self.active_team = 1
        result = self.board.check_for_win(self.active_team)
        if result == 1:   self.white_win = True
        elif result == 0: self.stalemate = True
        elif result == -1:self.black_win = True
        self._update_check_highlights()

    # ── Check highlight helper ─────────────────────────────────────────────────

    def _update_check_highlights(self):
        w, b, wp, bp = self.board.king_check_check()
        self.white_king_check_pos = wp
        self.black_king_check_pos = bp

    # ── Event handling ─────────────────────────────────────────────────────────

    def _finish_move(self, from_sq, to_row, to_col, promo):
        self.board.move_piece(from_sq[0], from_sq[1], to_row, to_col, promo)
        self.selected_square = None
        self.current_row     = None
        self.current_col     = None
        self.active_team    *= -1
        result = self.board.check_for_win(self.active_team)
        if result == 1:    self.white_win = True
        elif result == 0:  self.stalemate = True
        elif result == -1: self.black_win = True
        self._update_check_highlights()

    def check_click(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            if self.active_team == 1 and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # ── Promotion picker ───────────────────────────────────────────
                if self.promotion_possible:
                    for piece, rect in self.promotion_rects.items():
                        if rect.collidepoint(event.pos):
                            for mv in self.matched_moves:
                                if mv[2] == piece:
                                    self._finish_move(self.selected_square, mv[0], mv[1], mv[2])
                                    self.promotion_possible = False
                                    self.matched_moves      = []
                                    return
                    return

                mx, my = event.pos
                bx = mx - self.square_size
                by = my - self.square_size
                if not (0 <= bx < self.board_size * self.square_size
                        and 0 <= by < self.board_size * self.square_size):
                    return

                col = bx // self.square_size
                row = by // self.square_size
                piece = self.board.state[row][col]

                if self.selected_square is not None:
                    moves = self.board.get_legal_moves(self.selected_square[0], self.selected_square[1])
                    matched = [mv for mv in moves if mv[0] == row and mv[1] == col]

                    if matched:
                        if len(matched) > 1:   # promotion
                            self.promotion_possible = True
                            self.matched_moves      = matched
                            return
                        mv = matched[0]
                        self._finish_move(self.selected_square, mv[0], mv[1], mv[2])
                        return

                    # Clicked a different own piece – re-select
                    if piece != 0 and piece * self.active_team > 0:
                        self.selected_square = (row, col)
                        self.current_row, self.current_col = row, col
                    else:
                        self.selected_square = None
                        self.current_row = self.current_col = None
                else:
                    if piece != 0 and piece * self.active_team > 0:
                        self.selected_square = (row, col)
                        self.current_row, self.current_col = row, col

        # ── AI turn (non-blocking) ─────────────────────────────────────────────
        if self.active_team == -1 and not (self.white_win or self.black_win or self.stalemate):
            if not self.ai_thinking:
                # Check if a move is waiting to be applied
                with self._ai_move_lock:
                    has_pending = self._pending_move is not None
                if has_pending:
                    self._apply_pending_move()
                else:
                    self._start_ai()

        self._update_check_highlights()

    # ── Drawing ────────────────────────────────────────────────────────────────

    def draw(self):
        self.screen.fill('#000000')
        self.promotion_rects = {}

        # Board squares
        for row in range(self.board_size):
            for col in range(self.board_size):
                x = col * self.square_size + self.square_size
                y = row * self.square_size + self.square_size
                color = '#061F0B' if (row + col) % 2 else '#42AB52'
                pygame.draw.rect(self.screen, color, (x, y, self.square_size, self.square_size))

                # Check highlight
                if (row, col) in (self.white_king_check_pos, self.black_king_check_pos):
                    pygame.draw.rect(self.screen, 'red', (x, y, self.square_size, self.square_size), 4)

                # Selection highlight
                if self.selected_square == (row, col):
                    pygame.draw.rect(self.screen, '#D95A88', (x, y, self.square_size, self.square_size), 4)

                # Legal move dots
                if self.selected_square is not None:
                    sel_moves = self.board.get_legal_moves(self.selected_square[0], self.selected_square[1])
                    for mv in sel_moves:
                        if mv[0] == row and mv[1] == col:
                            cx = x + self.square_size // 2
                            cy = y + self.square_size // 2
                            pygame.draw.circle(self.screen, (0, 0, 0, 80), (cx, cy), self.square_size // 6)

                # Piece image
                piece = self.board.state[row][col]
                if piece != 0 and piece != 7 and piece != -7:
                    self.screen.blit(self.piece_images[piece],
                                     (x + self.square_size * 0.1, y + self.square_size * 0.1))

        # Promotion picker
        if self.promotion_possible:
            pw = self.screen_size // 2
            ph = self.screen_size // 4
            px = self.screen_size // 4
            py = self.screen_size // 2 - ph // 2
            pygame.draw.rect(self.screen, 'white', (px, py, pw, ph), border_radius=8)
            pygame.draw.rect(self.screen, 'black', (px, py, pw, ph), 2, border_radius=8)

            imgs = [2, 3, 4, 5]
            spacing = pw // len(imgs)
            for i, pc in enumerate(imgs):
                rx = px + i * spacing + (spacing - self.piece_size) // 2
                ry = py + (ph - self.piece_size) // 2
                rect = pygame.Rect(rx, ry, self.piece_size, self.piece_size)
                self.promotion_rects[pc] = rect
                self.screen.blit(self.piece_images[pc], (rx, ry))

        # "Thinking…" indicator
        if self.ai_thinking:
            surf = self.font.render('Thinking…', True, 'white')
            self.screen.blit(surf, (self.screen_size // 2 - surf.get_width() // 2, 5))

        # Result banner
        result_text = None
        if   self.white_win: result_text = 'White Wins!'
        elif self.black_win: result_text = 'Black Wins!'
        elif self.stalemate: result_text = 'Stalemate'

        if result_text:
            bw = self.screen_size // 2
            bx = self.screen_size // 4
            pygame.draw.rect(self.screen, 'white', (bx, 15, bw, 50))
            pygame.draw.rect(self.screen, 'black', (bx, 15, bw, 50), 2)
            surf = self.font.render(result_text, True, 'black')
            self.screen.blit(surf, (self.screen_size // 2 - surf.get_width() // 2, 30))

    # ── Main loop ──────────────────────────────────────────────────────────────

    def run(self):
        while self.running:
            self.check_click()
            self.draw()
            pygame.display.flip()
            self.clock.tick(60)
        pygame.quit()


game = Game()
game.run()
