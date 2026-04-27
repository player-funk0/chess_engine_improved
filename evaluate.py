from board import Board

# ──────────────────────────────────────────────────────────────────────────────
# Piece-Square Tables  (white's perspective: row 0 = rank 8, row 7 = rank 1)
# Values are in centipawns; divide by 100 to convert to pawn units.
# Black mirrors these tables vertically (index 7-row).
# ──────────────────────────────────────────────────────────────────────────────

PAWN_PST = [
    [  0,  0,  0,  0,  0,  0,  0,  0],
    [ 50, 50, 50, 50, 50, 50, 50, 50],
    [ 10, 10, 20, 30, 30, 20, 10, 10],
    [  5,  5, 10, 25, 25, 10,  5,  5],
    [  0,  0,  0, 20, 20,  0,  0,  0],
    [  5, -5,-10,  0,  0,-10, -5,  5],
    [  5, 10, 10,-20,-20, 10, 10,  5],
    [  0,  0,  0,  0,  0,  0,  0,  0],
]

KNIGHT_PST = [
    [-50,-40,-30,-30,-30,-30,-40,-50],
    [-40,-20,  0,  0,  0,  0,-20,-40],
    [-30,  0, 10, 15, 15, 10,  0,-30],
    [-30,  5, 15, 20, 20, 15,  5,-30],
    [-30,  0, 15, 20, 20, 15,  0,-30],
    [-30,  5, 10, 15, 15, 10,  5,-30],
    [-40,-20,  0,  5,  5,  0,-20,-40],
    [-50,-40,-30,-30,-30,-30,-40,-50],
]

BISHOP_PST = [
    [-20,-10,-10,-10,-10,-10,-10,-20],
    [-10,  0,  0,  0,  0,  0,  0,-10],
    [-10,  0,  5, 10, 10,  5,  0,-10],
    [-10,  5,  5, 10, 10,  5,  5,-10],
    [-10,  0, 10, 10, 10, 10,  0,-10],
    [-10, 10, 10, 10, 10, 10, 10,-10],
    [-10,  5,  0,  0,  0,  0,  5,-10],
    [-20,-10,-10,-10,-10,-10,-10,-20],
]

ROOK_PST = [
    [  0,  0,  0,  0,  0,  0,  0,  0],
    [  5, 10, 10, 10, 10, 10, 10,  5],
    [ -5,  0,  0,  0,  0,  0,  0, -5],
    [ -5,  0,  0,  0,  0,  0,  0, -5],
    [ -5,  0,  0,  0,  0,  0,  0, -5],
    [ -5,  0,  0,  0,  0,  0,  0, -5],
    [ -5,  0,  0,  0,  0,  0,  0, -5],
    [  0,  0,  0,  5,  5,  0,  0,  0],
]

QUEEN_PST = [
    [-20,-10,-10, -5, -5,-10,-10,-20],
    [-10,  0,  0,  0,  0,  0,  0,-10],
    [-10,  0,  5,  5,  5,  5,  0,-10],
    [ -5,  0,  5,  5,  5,  5,  0, -5],
    [  0,  0,  5,  5,  5,  5,  0, -5],
    [-10,  5,  5,  5,  5,  5,  0,-10],
    [-10,  0,  5,  0,  0,  0,  0,-10],
    [-20,-10,-10, -5, -5,-10,-10,-20],
]

KING_MG_PST = [
    [-30,-40,-40,-50,-50,-40,-40,-30],
    [-30,-40,-40,-50,-50,-40,-40,-30],
    [-30,-40,-40,-50,-50,-40,-40,-30],
    [-30,-40,-40,-50,-50,-40,-40,-30],
    [-20,-30,-30,-40,-40,-30,-30,-20],
    [-10,-20,-20,-20,-20,-20,-20,-10],
    [ 20, 20,  0,  0,  0,  0, 20, 20],
    [ 20, 30, 10,  0,  0, 10, 30, 20],
]

KING_EG_PST = [
    [-50,-40,-30,-20,-20,-30,-40,-50],
    [-30,-20,-10,  0,  0,-10,-20,-30],
    [-30,-10, 20, 30, 30, 20,-10,-30],
    [-30,-10, 30, 40, 40, 30,-10,-30],
    [-30,-10, 30, 40, 40, 30,-10,-30],
    [-30,-10, 20, 30, 30, 20,-10,-30],
    [-30,-30,  0,  0,  0,  0,-30,-30],
    [-50,-30,-30,-30,-30,-30,-30,-50],
]

PIECE_VALUES = {1: 1.0, 2: 3.0, 3: 3.25, 4: 5.0, 5: 9.0, 6: 0.0}
PST_MAP = {1: PAWN_PST, 2: KNIGHT_PST, 3: BISHOP_PST, 4: ROOK_PST, 5: QUEEN_PST}


class Evaluate:
    def __init__(self):
        pass

    def get_game_phase(self, board):
        """0.0 = opening/middlegame, 1.0 = deep endgame."""
        material = 0
        for row in board.state:
            for p in row:
                ap = abs(p)
                if ap == 2 or ap == 3:
                    material += 1
                elif ap == 4:
                    material += 2
                elif ap == 5:
                    material += 4
        return max(0.0, min(1.0, (24 - material) / 24.0))

    def evaluate(self, board):
        score = 0.0
        phase = self.get_game_phase(board)

        # Precompute pawn columns & bishop counts
        w_pawns = [0] * 8
        b_pawns = [0] * 8
        w_bishops = 0
        b_bishops = 0

        for ri, row in enumerate(board.state):
            for ci, p in enumerate(row):
                if p == 1:
                    w_pawns[ci] += 1
                elif p == -1:
                    b_pawns[ci] += 1
                elif p == 3:
                    w_bishops += 1
                elif p == -3:
                    b_bishops += 1

        # Bishop pair bonus
        if w_bishops >= 2:
            score += 0.5
        if b_bishops >= 2:
            score -= 0.5

        # Per-piece evaluation
        for ri, row in enumerate(board.state):
            for ci, p in enumerate(row):
                if p == 0 or p == 7 or p == -7:
                    continue

                team = 1 if p > 0 else -1
                ap = abs(p)

                # Base piece value
                score += PIECE_VALUES[ap] * team

                # Piece-square table (mirror for black)
                pst_row = ri if team == 1 else (7 - ri)

                if ap == 6:
                    mg = KING_MG_PST[pst_row][ci]
                    eg = KING_EG_PST[pst_row][ci]
                    pst_val = mg * (1.0 - phase) + eg * phase
                elif ap in PST_MAP:
                    pst_val = PST_MAP[ap][pst_row][ci]
                else:
                    pst_val = 0

                score += (pst_val / 100.0) * team

                # Pawn structure
                if ap == 1:
                    own_col = w_pawns if team == 1 else b_pawns

                    # Doubled pawns
                    if own_col[ci] > 1:
                        score -= 0.2 * team

                    # Isolated pawn
                    left  = own_col[ci - 1] if ci > 0 else 0
                    right = own_col[ci + 1] if ci < 7 else 0
                    if left == 0 and right == 0:
                        score -= 0.25 * team

                    # Passed pawn
                    is_passed = True
                    if team == 1:
                        for check_row in range(ri):
                            for dc in (-1, 0, 1):
                                c2 = ci + dc
                                if 0 <= c2 <= 7 and board.state[check_row][c2] == -1:
                                    is_passed = False
                                    break
                            if not is_passed:
                                break
                        if is_passed:
                            score += (7 - ri) * 0.12
                    else:
                        for check_row in range(ri + 1, 8):
                            for dc in (-1, 0, 1):
                                c2 = ci + dc
                                if 0 <= c2 <= 7 and board.state[check_row][c2] == 1:
                                    is_passed = False
                                    break
                            if not is_passed:
                                break
                        if is_passed:
                            score -= ri * 0.12

                # Rook on open / semi-open file
                elif ap == 4:
                    own_p = w_pawns[ci] if team == 1 else b_pawns[ci]
                    opp_p = b_pawns[ci] if team == 1 else w_pawns[ci]
                    if own_p == 0 and opp_p == 0:
                        score += 0.4 * team
                    elif own_p == 0:
                        score += 0.2 * team

        return score
