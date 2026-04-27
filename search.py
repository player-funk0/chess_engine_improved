import random
from board import Board
from evaluate import Evaluate

# ──────────────────────────────────────────────────────────────────────────────
# Zobrist hashing  (seeded for reproducibility)
# ──────────────────────────────────────────────────────────────────────────────
random.seed(0xDEADBEEF)
ZOBRIST = {}
for _piece in list(range(-6, 0)) + list(range(1, 7)):
    for _r in range(8):
        for _c in range(8):
            ZOBRIST[(_piece, _r, _c)] = random.getrandbits(64)
ZOBRIST_SIDE = random.getrandbits(64)   # XOR when it is white's turn

# Transposition-table entry flags
TT_EXACT = 0   # exact score
TT_LOWER = 1   # lower bound (failed high / beta cut)
TT_UPPER = 2   # upper bound (failed low / no improvement)

MAX_PLY = 32   # maximum search depth


class Search:
    def __init__(self):
        self.evaluate  = Evaluate()
        self.tt        = {}                            # transposition table
        self.killers   = [[None, None] for _ in range(MAX_PLY)]
        self.history   = {}                            # (from_r, from_c, to_r, to_c) -> score
        self.nodes     = 0

    # ── Board copy ─────────────────────────────────────────────────────────────

    def copy_board(self, board):
        nb = Board()
        nb.state              = [r[:] for r in board.state]
        nb.white_king_moved   = board.white_king_moved
        nb.black_king_moved   = board.black_king_moved
        nb.white_rook_a_moved = board.white_rook_a_moved
        nb.white_rook_h_moved = board.white_rook_h_moved
        nb.black_rook_a_moved = board.black_rook_a_moved
        nb.black_rook_h_moved = board.black_rook_h_moved
        return nb

    # ── Zobrist hash ───────────────────────────────────────────────────────────

    def compute_hash(self, board, team):
        h = 0
        for r in range(8):
            for c in range(8):
                p = board.state[r][c]
                if p != 0 and p != 7 and p != -7:
                    h ^= ZOBRIST.get((p, r, c), 0)
        if team == 1:
            h ^= ZOBRIST_SIDE
        return h

    # ── Move helpers ───────────────────────────────────────────────────────────

    def is_capture(self, board, move):
        t = board.state[move[2]][move[3]]
        return t != 0 and t != 7 and t != -7

    def move_score(self, board, move, ply, tt_move=None):
        """Higher = search this move earlier."""
        fr, fc, tr, tc, promo = move
        target  = board.state[tr][tc]
        mover   = board.state[fr][fc]

        # TT best move is searched first
        if tt_move and move == tt_move:
            return 10_000_000

        # Promotions
        if promo is not None:
            return 9_000_000 + promo * 100_000

        # MVV-LVA: most-valuable-victim / least-valuable-attacker
        if target != 0 and target != 7 and target != -7:
            return 1_000_000 + abs(target) * 10 - abs(mover)

        # Killer moves (quiet moves that caused a beta cut at the same ply)
        if move == self.killers[ply][0]:
            return 900_000
        if move == self.killers[ply][1]:
            return 800_000

        # History heuristic
        return self.history.get((fr, fc, tr, tc), 0)

    def store_killer(self, move, ply):
        if move != self.killers[ply][0]:
            self.killers[ply][1] = self.killers[ply][0]
            self.killers[ply][0] = move

    # ── Quiescence search ──────────────────────────────────────────────────────

    def quiescence(self, board, team, alpha, beta, ply):
        """Extend search with captures only to avoid the horizon effect."""
        self.nodes += 1

        # Static evaluation from the current player's point of view
        raw = self.evaluate.evaluate(board)
        stand_pat = raw if team == 1 else -raw

        if stand_pat >= beta:
            return beta
        if stand_pat > alpha:
            alpha = stand_pat

        # Generate and sort captures (and promotions) only
        legal = board.get_all_legal_moves(team)
        captures = [m for m in legal if self.is_capture(board, m) or m[4] is not None]
        captures.sort(key=lambda m: self.move_score(board, m, ply), reverse=True)

        for m in captures:
            child = self.copy_board(board)
            child.move_piece(m[0], m[1], m[2], m[3], m[4])
            score = -self.quiescence(child, -team, -beta, -alpha, ply + 1)
            if score >= beta:
                return beta
            if score > alpha:
                alpha = score

        return alpha

    # ── Negamax with alpha-beta, TT, null-move, LMR ───────────────────────────

    def negamax(self, board, team, depth, alpha, beta, ply):
        self.nodes += 1
        original_alpha = alpha

        # Transposition table lookup
        h = self.compute_hash(board, team)
        tt_entry = self.tt.get(h)
        tt_move  = None
        if tt_entry and tt_entry['depth'] >= depth:
            s, flag = tt_entry['score'], tt_entry['flag']
            tt_move = tt_entry.get('move')
            if flag == TT_EXACT:
                return s, tt_move
            elif flag == TT_LOWER:
                alpha = max(alpha, s)
            elif flag == TT_UPPER:
                beta  = min(beta, s)
            if alpha >= beta:
                return s, tt_move

        # Terminal / leaf
        legal = board.get_all_legal_moves(team)

        if len(legal) == 0:
            w_in_check, b_in_check, _, _ = board.king_check_check()
            in_check = w_in_check if team == 1 else b_in_check
            return (-100_000 + ply, None) if in_check else (0, None)

        if depth == 0:
            return self.quiescence(board, team, alpha, beta, ply), None

        # Check detection (disables null-move & LMR when in check)
        w_chk, b_chk, _, _ = board.king_check_check()
        in_check = w_chk if team == 1 else b_chk

        # ── Null-move pruning ──────────────────────────────────────────────────
        # Skip only in middlegame, not in check, not at root
        if (not in_check and depth >= 3 and ply > 0):
            # Count non-pawn, non-king pieces to skip zugzwang-prone positions
            np = sum(1 for r in board.state for p in r if abs(p) in (2, 3, 4, 5))
            if np >= 2:
                R = 3 if depth >= 6 else 2          # adaptive reduction
                null_score, _ = self.negamax(board, -team, depth - 1 - R, -beta, -beta + 1, ply + 1)
                null_score = -null_score
                if null_score >= beta:
                    return beta, None

        # Move ordering
        legal.sort(key=lambda m: self.move_score(board, m, ply, tt_move), reverse=True)

        best_eval = None
        best_move = None
        moves_done = 0

        for m in legal:
            child = self.copy_board(board)
            child.move_piece(m[0], m[1], m[2], m[3], m[4])

            # ── Late Move Reduction (LMR) ──────────────────────────────────────
            do_full = True
            if (moves_done >= 4 and depth >= 3 and not in_check
                    and not self.is_capture(board, m) and m[4] is None):
                reduction = 1 + (moves_done >= 8)       # reduce by 1 or 2
                score, _ = self.negamax(child, -team, depth - 1 - reduction, -alpha - 1, -alpha, ply + 1)
                score = -score
                do_full = score > alpha                  # re-search if it beat alpha

            if do_full:
                score, _ = self.negamax(child, -team, depth - 1, -beta, -alpha, ply + 1)
                score = -score

            moves_done += 1

            if best_eval is None or score > best_eval:
                best_eval = score
                best_move = m

            if score > alpha:
                alpha = score

            if alpha >= beta:
                # Beta cut-off: update killers & history for quiet moves
                if not self.is_capture(board, m):
                    self.store_killer(m, ply)
                    key = (m[0], m[1], m[2], m[3])
                    self.history[key] = self.history.get(key, 0) + depth * depth
                break

        # Store in transposition table
        if best_eval is not None:
            if best_eval <= original_alpha:
                flag = TT_UPPER
            elif best_eval >= beta:
                flag = TT_LOWER
            else:
                flag = TT_EXACT
            self.tt[h] = {'depth': depth, 'score': best_eval, 'flag': flag, 'move': best_move}

        return best_eval, best_move

    # ── Public interface (kept compatible with game.py) ────────────────────────

    def minmax(self, board, team, depth, alpha=-99999, beta=99999):
        """Iterative-deepening negamax.  Returns (eval, best_move)."""
        self.nodes = 0
        self.killers = [[None, None] for _ in range(MAX_PLY)]
        # Note: history table is intentionally kept across calls for learning.

        best_move = None
        best_eval = None

        for d in range(1, depth + 1):
            score, move = self.negamax(board, team, d, -99999, 99999, 0)
            if move is not None:
                best_move = move
                best_eval = score
            print(f'  depth {d:2d} | eval {score:+.2f} | move {move} | nodes {self.nodes:,}')

        return best_eval, best_move
