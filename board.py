# PIECES
#
# 0  = empty
# 7  = white en-passant marker   (invisible – target square only)
# -7 = black en-passant marker
#
# 1  white pawn    -1  black pawn
# 2  white knight  -2  black knight
# 3  white bishop  -3  black bishop
# 4  white rook    -4  black rook
# 5  white queen   -5  black queen
# 6  white king    -6  black king

class Board:
    def __init__(self):
        self.state = [[-4,-2,-3,-5,-6,-3,-2,-4],
                      [-1,-1,-1,-1,-1,-1,-1,-1],
                      [ 0, 0, 0, 0, 0, 0, 0, 0],
                      [ 0, 0, 0, 0, 0, 0, 0, 0],
                      [ 0, 0, 0, 0, 0, 0, 0, 0],
                      [ 0, 0, 0, 0, 0, 0, 0, 0],
                      [ 1, 1, 1, 1, 1, 1, 1, 1],
                      [ 4, 2, 3, 5, 6, 3, 2, 4]]

        self.white_king_moved   = False
        self.black_king_moved   = False
        self.white_rook_a_moved = False
        self.white_rook_h_moved = False
        self.black_rook_a_moved = False
        self.black_rook_h_moved = False

    # ── Move piece ─────────────────────────────────────────────────────────────

    def move_piece(self, row, column, new_row, new_column, promotion_piece=None):
        piece       = self.state[row][column]
        team        = 1 if piece > 0 else -1
        target      = self.state[new_row][new_column]

        ## WHITE KINGSIDE CASTLE
        if piece == 6 and row == 7 and column == 4 and new_row == 7 and new_column == 6 and self.state[7][7] == 4:
            self.state[7][4] = 0
            self.state[7][6] = 6
            self.state[7][5] = 4
            self.state[7][7] = 0

        ## WHITE QUEENSIDE CASTLE
        elif piece == 6 and row == 7 and column == 4 and new_row == 7 and new_column == 2 and self.state[7][0] == 4:
            self.state[7][4] = 0
            self.state[7][2] = 6
            self.state[7][3] = 4
            self.state[7][0] = 0

        ## BLACK KINGSIDE CASTLE
        elif piece == -6 and row == 0 and column == 4 and new_row == 0 and new_column == 6 and self.state[0][7] == -4:
            self.state[0][4] = 0
            self.state[0][6] = -6
            self.state[0][5] = -4
            self.state[0][7] = 0

        ## BLACK QUEENSIDE CASTLE
        elif piece == -6 and row == 0 and column == 4 and new_row == 0 and new_column == 2 and self.state[0][0] == -4:
            self.state[0][4] = 0
            self.state[0][2] = -6
            self.state[0][3] = -4
            self.state[0][0] = 0

        ## WHITE EN PASSANT CAPTURE
        elif piece == 1 and target == -7:
            self.state[row][column]         = 0
            self.state[new_row][new_column] = promotion_piece if promotion_piece is not None else piece
            self.state[new_row + 1][new_column] = 0

        ## BLACK EN PASSANT CAPTURE
        elif piece == -1 and target == 7:
            self.state[row][column]         = 0
            self.state[new_row][new_column] = -promotion_piece if promotion_piece is not None else piece
            self.state[new_row - 1][new_column] = 0

        ## NORMAL MOVE / PROMOTION
        else:
            self.state[row][column] = 0
            if promotion_piece is not None:
                self.state[new_row][new_column] = promotion_piece if team == 1 else -promotion_piece
            else:
                self.state[new_row][new_column] = piece

        ## CLEAR OLD EN-PASSANT MARKERS
        for i in range(8):
            for j in range(8):
                if self.state[i][j] == 7 or self.state[i][j] == -7:
                    self.state[i][j] = 0

        ## SET NEW EN-PASSANT MARKER
        if piece == 1  and new_row == row - 2:
            self.state[row - 1][column] = 7
        elif piece == -1 and new_row == row + 2:
            self.state[row + 1][column] = -7

        ## TRACK CASTLING RIGHTS
        if   piece ==  6:                              self.white_king_moved   = True
        elif piece == -6:                              self.black_king_moved   = True
        elif piece ==  4 and row == 7 and column == 0: self.white_rook_a_moved = True
        elif piece ==  4 and row == 7 and column == 7: self.white_rook_h_moved = True
        elif piece == -4 and row == 0 and column == 0: self.black_rook_a_moved = True
        elif piece == -4 and row == 0 and column == 7: self.black_rook_h_moved = True

        self.king_check_check()   # kept for side-effect compatibility

    # ── Sliding piece helper ───────────────────────────────────────────────────

    def long_range_moves(self, row, column, dirx, diry, team):
        """Return list of (r, c, None) reachable by a sliding piece."""
        moves = []
        r, c = row + dirx, column + diry
        while 0 <= r <= 7 and 0 <= c <= 7:
            p = self.state[r][c]
            if p == 0:
                moves.append((r, c, None))
            elif (team > 0 and p < 0) or (team < 0 and p > 0):
                moves.append((r, c, None))
                break
            else:
                break
            r += dirx
            c += diry
        return moves

    # Keep old name for backwards compatibility
    def long_range_recursion(self, row, column, dirx, diry, team):
        return self.long_range_moves(row, column, dirx, diry, team)

    # ── Check detection ────────────────────────────────────────────────────────

    def king_check_check(self):
        white_in_check = False
        black_in_check = False
        white_king_pos = None
        black_king_pos = None

        for row in range(8):
            for col in range(8):
                p = self.state[row][col]
                if p != 6 and p != -6:
                    continue

                team = 1 if p == 6 else -1

                ## Pawn attacks
                if team == 1:   # white king – attacked by black pawns
                    if row > 0:
                        if col < 7 and self.state[row-1][col+1] == -1: white_in_check = True
                        if col > 0 and self.state[row-1][col-1] == -1: white_in_check = True
                else:           # black king – attacked by white pawns
                    if row < 7:
                        if col < 7 and self.state[row+1][col+1] == 1: black_in_check = True
                        if col > 0 and self.state[row+1][col-1] == 1: black_in_check = True

                ## Knight attacks
                knight_sq = ((row+2,col+1),(row+2,col-1),(row-2,col+1),(row-2,col-1),
                              (row+1,col+2),(row+1,col-2),(row-1,col+2),(row-1,col-2))
                opp_knight = -2 if team == 1 else 2
                for (r, c) in knight_sq:
                    if 0 <= r <= 7 and 0 <= c <= 7 and self.state[r][c] == opp_knight:
                        if team == 1: white_in_check = True
                        else:         black_in_check = True

                ## Diagonal attacks (bishop / queen)
                opp_bq = (-3, -5) if team == 1 else (3, 5)
                for dx, dy in ((-1,-1),(-1,1),(1,-1),(1,1)):
                    for sq in self.long_range_moves(row, col, dx, dy, team):
                        r, c = sq[0], sq[1]
                        if self.state[r][c] in opp_bq:
                            if team == 1: white_in_check = True
                            else:         black_in_check = True

                ## Straight attacks (rook / queen)
                opp_rq = (-4, -5) if team == 1 else (4, 5)
                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    for sq in self.long_range_moves(row, col, dx, dy, team):
                        r, c = sq[0], sq[1]
                        if self.state[r][c] in opp_rq:
                            if team == 1: white_in_check = True
                            else:         black_in_check = True

                ## King proximity
                opp_king = -6 if team == 1 else 6
                king_sq = ((row+1,col-1),(row+1,col),(row+1,col+1),
                           (row,  col-1),             (row,  col+1),
                           (row-1,col-1),(row-1,col),(row-1,col+1))
                for (r, c) in king_sq:
                    if 0 <= r <= 7 and 0 <= c <= 7 and self.state[r][c] == opp_king:
                        if team == 1: white_in_check = True
                        else:         black_in_check = True

                if team == 1: white_king_pos = (row, col)
                else:         black_king_pos = (row, col)

        if not white_in_check: white_king_pos = None
        if not black_in_check: black_king_pos = None

        return white_in_check, black_in_check, white_king_pos, black_king_pos

    # ── Legal move generation ──────────────────────────────────────────────────

    def get_legal_moves(self, row, column):
        piece = self.state[row][column]
        team  = 1 if piece > 0 else -1
        pseudo = []   # pseudo-legal moves before check filtering

        # ── PAWNS ─────────────────────────────────────────────────────────────
        if piece == 1:   # WHITE PAWN
            legal_row = row - 1
            if legal_row >= 0:
                if legal_row == 0:
                    for promo in (2, 3, 4, 5):
                        if self.state[0][column] == 0:
                            pseudo.append((0, column, promo))
                else:
                    if self.state[legal_row][column] == 0:
                        pseudo.append((legal_row, column, None))
                        # Two-square advance: only if intermediate square clear
                        if row == 6 and self.state[row-2][column] == 0:
                            pseudo.append((row-2, column, None))

                # Captures
                for dc in (-1, 1):
                    c2 = column + dc
                    if 0 <= c2 <= 7:
                        target = self.state[legal_row][c2]
                        if legal_row == 0:
                            if target < 0:
                                for promo in (2, 3, 4, 5):
                                    pseudo.append((0, c2, promo))
                        else:
                            if target < 0 or target == -7:
                                pseudo.append((legal_row, c2, None))

        elif piece == -1:   # BLACK PAWN
            legal_row = row + 1
            if legal_row <= 7:
                if legal_row == 7:
                    for promo in (2, 3, 4, 5):
                        if self.state[7][column] == 0:
                            pseudo.append((7, column, promo))
                else:
                    if self.state[legal_row][column] == 0:
                        pseudo.append((legal_row, column, None))
                        if row == 1 and self.state[row+2][column] == 0:
                            pseudo.append((row+2, column, None))

                for dc in (-1, 1):
                    c2 = column + dc
                    if 0 <= c2 <= 7:
                        target = self.state[legal_row][c2]
                        if legal_row == 7:
                            if target > 0:
                                for promo in (2, 3, 4, 5):
                                    pseudo.append((7, c2, promo))
                        else:
                            if target > 0 or target == 7:
                                pseudo.append((legal_row, c2, None))

        # ── KNIGHTS ───────────────────────────────────────────────────────────
        elif piece == 2 or piece == -2:
            for dr, dc in ((2,1),(2,-1),(-2,1),(-2,-1),(1,2),(1,-2),(-1,2),(-1,-2)):
                r2, c2 = row+dr, column+dc
                if 0 <= r2 <= 7 and 0 <= c2 <= 7:
                    if (team == 1 and self.state[r2][c2] <= 0) or \
                       (team == -1 and self.state[r2][c2] >= 0):
                        pseudo.append((r2, c2, None))

        # ── BISHOPS ───────────────────────────────────────────────────────────
        elif piece == 3 or piece == -3:
            for dx, dy in ((-1,-1),(-1,1),(1,-1),(1,1)):
                pseudo += self.long_range_moves(row, column, dx, dy, team)

        # ── ROOKS ─────────────────────────────────────────────────────────────
        elif piece == 4 or piece == -4:
            for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                pseudo += self.long_range_moves(row, column, dx, dy, team)

        # ── QUEENS ────────────────────────────────────────────────────────────
        elif piece == 5 or piece == -5:
            for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(-1,-1),(-1,1),(1,-1),(1,1)):
                pseudo += self.long_range_moves(row, column, dx, dy, team)

        # ── KINGS ─────────────────────────────────────────────────────────────
        elif piece == 6 or piece == -6:
            for dr, dc in ((1,-1),(1,0),(1,1),(0,-1),(0,1),(-1,-1),(-1,0),(-1,1)):
                r2, c2 = row+dr, column+dc
                if 0 <= r2 <= 7 and 0 <= c2 <= 7:
                    if (team == 1 and self.state[r2][c2] <= 0) or \
                       (team == -1 and self.state[r2][c2] >= 0):
                        pseudo.append((r2, c2, None))

            # Castling
            if piece == 6 and row == 7 and column == 4 and not self.white_king_moved:
                if not self.white_rook_h_moved and self.state[7][7] == 4 \
                        and self.state[7][5] == 0 and self.state[7][6] == 0:
                    pseudo.append((7, 6, None))
                if not self.white_rook_a_moved and self.state[7][0] == 4 \
                        and self.state[7][1] == 0 and self.state[7][2] == 0 and self.state[7][3] == 0:
                    pseudo.append((7, 2, None))

            if piece == -6 and row == 0 and column == 4 and not self.black_king_moved:
                if not self.black_rook_h_moved and self.state[0][7] == -4 \
                        and self.state[0][5] == 0 and self.state[0][6] == 0:
                    pseudo.append((0, 6, None))
                if not self.black_rook_a_moved and self.state[0][0] == -4 \
                        and self.state[0][1] == 0 and self.state[0][2] == 0 and self.state[0][3] == 0:
                    pseudo.append((0, 2, None))

        # ── Filter pseudo-legal moves for legality (no self-check) ────────────
        saved_state = [r[:] for r in self.state]
        saved_wkm, saved_bkm   = self.white_king_moved, self.black_king_moved
        saved_wram, saved_wrhm = self.white_rook_a_moved, self.white_rook_h_moved
        saved_bram, saved_brhm = self.black_rook_a_moved, self.black_rook_h_moved

        def restore():
            self.state              = [r[:] for r in saved_state]
            self.white_king_moved   = saved_wkm
            self.black_king_moved   = saved_bkm
            self.white_rook_a_moved = saved_wram
            self.white_rook_h_moved = saved_wrhm
            self.black_rook_a_moved = saved_bram
            self.black_rook_h_moved = saved_brhm

        legal_moves = []
        for move in pseudo:
            nr, nc, promo = move

            # Extra castling check: cannot castle out of, through, or into check
            if abs(piece) == 6 and abs(nc - column) == 2:
                restore()
                w_in_check, b_in_check, _, _ = self.king_check_check()
                if (team == 1 and w_in_check) or (team == -1 and b_in_check):
                    continue
                mid_col = (column + nc) // 2
                self.move_piece(row, column, row, mid_col, None)
                w_in_check, b_in_check, _, _ = self.king_check_check()
                if (team == 1 and w_in_check) or (team == -1 and b_in_check):
                    continue

            restore()
            self.move_piece(row, column, nr, nc, promo)
            w_in_check, b_in_check, _, _ = self.king_check_check()
            in_check = w_in_check if team == 1 else b_in_check
            if not in_check:
                legal_moves.append(move)

        restore()
        return legal_moves

    # ── All legal moves for a side ─────────────────────────────────────────────

    def get_all_legal_moves(self, team):
        moves = []
        for r in range(8):
            for c in range(8):
                if self.state[r][c] * team > 0:
                    for mv in self.get_legal_moves(r, c):
                        moves.append((r, c, mv[0], mv[1], mv[2]))
        return moves

    # ── Win / draw check ──────────────────────────────────────────────────────

    def check_for_win(self, team):
        if len(self.get_all_legal_moves(team)) == 0:
            w_in_check, b_in_check, _, _ = self.king_check_check()
            if team == 1:
                return -1 if w_in_check else 0
            else:
                return  1 if b_in_check else 0
        return None
