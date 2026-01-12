from typing import List, Tuple
from src.core.board import Board, PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING, WHITE, BLACK, EMPTY

class MoveGenerator:
    """Generates legal moves for a chess position."""
    
    def __init__(self, board: Board):
        self.board = board
    
    def get_legal_moves(self) -> List:
        """Generate all legal moves for the current position.
        
        Returns moves as tuples:
        - (from_square, to_square) for normal moves
        - (from_square, to_square, promotion_piece) for promotions
        """
        pseudo_legal_moves = self._generate_pseudo_legal_moves()
        legal_moves = []
        
        # Filter out moves that would leave the king in check
        for move in pseudo_legal_moves:
            # Save board state
            saved_squares = self.board.squares.copy()
            saved_side = self.board.side_to_move
            saved_castling = self.board.castling_rights.copy()
            saved_ep = self.board.en_passant_square
            saved_halfmove = self.board.halfmove_clock

            try:
                # Make the move - handle both 2-tuple and 3-tuple (promotion) moves
                if len(move) == 3:
                    from_sq, to_sq, promo = move
                    self.board.make_move((from_sq, to_sq), promo)
                else:
                    from_sq, to_sq = move
                    self.board.make_move((from_sq, to_sq))

                # Check if king is in check
                if not self.is_king_in_check(1 - self.board.side_to_move):
                    legal_moves.append(move)

                # Undo the move
                self.board.undo_move()
            except Exception as e:
                # If anything goes wrong, restore from saved state
                print(f"Warning: Error during legal move check: {e}")
                self.board.squares = saved_squares
                self.board.side_to_move = saved_side
                self.board.castling_rights = saved_castling
                self.board.en_passant_square = saved_ep
                self.board.halfmove_clock = saved_halfmove

        return legal_moves

    def get_legal_moves_for_piece(self, square: Tuple[int, int]) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Generate all legal moves for a piece on a given square."""
        piece = self.board.get_piece(square)
        if piece == EMPTY or (piece > 0 and self.board.side_to_move != WHITE) or (piece < 0 and self.board.side_to_move != BLACK):
            return []

        pseudo_legal_moves = self._generate_pseudo_legal_moves_for_piece(square)
        legal_moves = []

        for move in pseudo_legal_moves:
            self.board.make_move(move)
            if not self.is_king_in_check(1 - self.board.side_to_move):
                legal_moves.append(move)
            self.board.undo_move()
            
        return legal_moves
    
    def _generate_pseudo_legal_moves_for_piece(self, from_square: Tuple[int, int]) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Generate pseudo-legal moves for a single piece."""
        piece = self.board.get_piece(from_square)
        piece_type = abs(piece)
        
        if piece_type == PAWN:
            return self._generate_pawn_moves(from_square)
        elif piece_type == KNIGHT:
            return self._generate_knight_moves(from_square)
        elif piece_type == BISHOP:
            return self._generate_bishop_moves(from_square)
        elif piece_type == ROOK:
            return self._generate_rook_moves(from_square)
        elif piece_type == QUEEN:
            return self._generate_queen_moves(from_square)
        elif piece_type == KING:
            return self._generate_king_moves(from_square)
        return []
    
    def _generate_pseudo_legal_moves(self) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Generate all pseudo-legal moves (not checking for checks)."""
        moves = []
        side = self.board.side_to_move
        
        # Loop through all squares
        for rank in range(8):
            for file in range(8):
                piece = self.board.squares[rank][file]
                
                # Skip empty squares and opponent's pieces
                if piece == EMPTY:
                    continue
                
                # For white pieces (positive values) when white to move, or black pieces when black to move
                if (piece > 0 and side == WHITE) or (piece < 0 and side == BLACK):
                    from_square = (rank, file)
                    moves.extend(self._generate_pseudo_legal_moves_for_piece(from_square))
        
        return moves
    
    def is_king_in_check(self, side: int) -> bool:
        """
        Check if the king of the given side is in check.
        This is now a public method for external use.

        Args:
            side: The side to check (WHITE or BLACK)

        Returns:
            True if the king is in check, False otherwise
        """
        # Find the king
        king_value = KING if side == WHITE else -KING
        king_pos = None
        
        for rank in range(8):
            for file in range(8):
                if self.board.squares[rank][file] == king_value:
                    king_pos = (rank, file)
                    break
            if king_pos:
                break
        
        if not king_pos:
            return False  # No king found (shouldn't happen in a legal chess position)
        
        # Check if any opponent piece can capture the king
        for rank in range(8):
            for file in range(8):
                piece = self.board.squares[rank][file]
                
                # Skip empty squares and friendly pieces
                if piece == EMPTY or (piece > 0 and side == WHITE) or (piece < 0 and side == BLACK):
                    continue
                
                from_square = (rank, file)
                piece_type = abs(piece)
                
                # Generate opponent's moves
                opponent_moves = []
                if piece_type == PAWN:
                    opponent_moves = self._generate_pawn_captures(from_square)
                elif piece_type == KNIGHT:
                    opponent_moves = self._generate_knight_moves(from_square)
                elif piece_type == BISHOP:
                    opponent_moves = self._generate_bishop_moves(from_square)
                elif piece_type == ROOK:
                    opponent_moves = self._generate_rook_moves(from_square)
                elif piece_type == QUEEN:
                    opponent_moves = self._generate_queen_moves(from_square)
                elif piece_type == KING:
                    # For king attacks, just check if king is one square away (no castling check needed)
                    if abs(rank - king_pos[0]) <= 1 and abs(file - king_pos[1]) <= 1:
                        return True
                    continue

                # Check if any move can capture the king
                for _, to_square in opponent_moves:
                    if to_square == king_pos:
                        return True
        
        return False
    
    def _generate_pawn_moves(self, from_square: Tuple[int, int]) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Generate pawn moves, including captures and promotions (4 moves per promotion)."""
        rank, file = from_square
        side = self.board.side_to_move
        moves = []
        
        # Promotion pieces
        promotion_pieces = [QUEEN, ROOK, BISHOP, KNIGHT]

        # Direction of pawn movement (white moves up, black moves down)
        direction = 1 if side == WHITE else -1
        
        # Promotion rank (7 for white, 0 for black)
        promotion_rank = 7 if side == WHITE else 0

        # Forward move
        to_rank = rank + direction
        if 0 <= to_rank < 8 and self.board.squares[to_rank][file] == EMPTY:
            if to_rank == promotion_rank:
                # Promotion - generate 4 moves (one for each piece)
                for promo in promotion_pieces:
                    moves.append((from_square, (to_rank, file), promo))
            else:
                moves.append((from_square, (to_rank, file)))

                # Double move from starting position
                start_rank = 1 if side == WHITE else 6
                if rank == start_rank:
                    to_rank = rank + 2 * direction
                    if 0 <= to_rank < 8 and self.board.squares[to_rank][file] == EMPTY:
                        moves.append((from_square, (to_rank, file)))

        # Captures
        for file_offset in [-1, 1]:
            to_file = file + file_offset
            to_rank = rank + direction

            if 0 <= to_rank < 8 and 0 <= to_file < 8:
                to_piece = self.board.squares[to_rank][to_file]

                # Regular capture
                if to_piece != EMPTY and ((to_piece < 0 and side == WHITE) or (to_piece > 0 and side == BLACK)):
                    if to_rank == promotion_rank:
                        # Capture with promotion - generate 4 moves
                        for promo in promotion_pieces:
                            moves.append((from_square, (to_rank, to_file), promo))
                    else:
                        moves.append((from_square, (to_rank, to_file)))

                # En passant capture (never on promotion rank)
                elif self.board.en_passant_square is not None and (to_rank, to_file) == self.board.en_passant_square:
                    moves.append((from_square, (to_rank, to_file)))

        return moves
    
    def _is_square_attacked(self, square: Tuple[int, int], by_side: int) -> bool:
        """
        Check if a square is attacked by a specific side.

        Args:
            square: The square to check (rank, file)
            by_side: The side doing the attacking (WHITE or BLACK)

        Returns:
            True if the square is attacked by the specified side, False otherwise
        """
        rank, file = square

        # Check all squares for opponent pieces
        for r in range(8):
            for f in range(8):
                piece = self.board.squares[r][f]

                # Skip empty squares and pieces of the wrong color
                # We want to find pieces that belong to by_side
                # WHITE pieces are positive (piece > 0), BLACK pieces are negative (piece < 0)
                # by_side: WHITE=0, BLACK=1
                if piece == EMPTY:
                    continue
                # Skip if piece doesn't belong to by_side
                # WHITE (by_side=0) attacks with positive pieces (piece > 0)
                # BLACK (by_side=1) attacks with negative pieces (piece < 0)
                if by_side == WHITE and piece < 0:
                    continue
                if by_side == BLACK and piece > 0:
                    continue

                # Check if this piece can attack the target square
                piece_type = abs(piece)
                from_square = (r, f)

                # Generate pseudo-legal moves for this piece
                attacking_moves = []
                if piece_type == PAWN:
                    attacking_moves = self._generate_pawn_captures(from_square)
                elif piece_type == KNIGHT:
                    attacking_moves = self._generate_knight_moves(from_square)
                elif piece_type == BISHOP:
                    attacking_moves = self._generate_bishop_moves(from_square)
                elif piece_type == ROOK:
                    attacking_moves = self._generate_rook_moves(from_square)
                elif piece_type == QUEEN:
                    attacking_moves = self._generate_queen_moves(from_square)
                elif piece_type == KING:
                    # For king, check if target is one square away
                    if abs(r - rank) <= 1 and abs(f - file) <= 1 and (r != rank or f != file):
                        return True

                # Check if any move attacks the target square
                for _, to_square in attacking_moves:
                    if to_square == square:
                        return True

        return False

    def _generate_pawn_captures(self, from_square: Tuple[int, int]) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """
        Generate pawn capture squares (for attack detection).
        Returns all diagonal squares a pawn attacks, regardless of whether a piece is there.
        This is used to check if squares are under attack (e.g., for castling).
        """
        rank, file = from_square
        piece = self.board.squares[rank][file]
        side = WHITE if piece > 0 else BLACK
        moves = []
        
        # Pawn capture direction
        direction = 1 if side == WHITE else -1
        
        # Diagonal attack squares - pawns always attack diagonally
        for file_offset in [-1, 1]:
            to_rank = rank + direction
            to_file = file + file_offset

            if 0 <= to_rank < 8 and 0 <= to_file < 8:
                # For attack detection, we include all diagonal squares
                # The pawn attacks these squares even if empty
                moves.append((from_square, (to_rank, to_file)))

        return moves

    def _generate_knight_moves(self, from_square: Tuple[int, int]) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Generate knight moves."""
        rank, file = from_square
        piece = self.board.squares[rank][file]
        side = WHITE if piece > 0 else BLACK
        moves = []
        
        # Knight moves in all 8 L-shapes
        knight_offsets = [
            (-2, -1), (-2, 1), (-1, -2), (-1, 2),
            (1, -2), (1, 2), (2, -1), (2, 1)
        ]
        
        for rank_offset, file_offset in knight_offsets:
            to_rank = rank + rank_offset
            to_file = file + file_offset
            
            if 0 <= to_rank < 8 and 0 <= to_file < 8:
                to_piece = self.board.squares[to_rank][to_file]
                
                # Move to empty square or capture
                if to_piece == EMPTY or (to_piece > 0 and side == BLACK) or (to_piece < 0 and side == WHITE):
                    moves.append((from_square, (to_rank, to_file)))
        
        return moves
    
    def _generate_sliding_moves(self, from_square: Tuple[int, int], directions) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Generate sliding piece moves (bishop, rook, queen)."""
        rank, file = from_square
        piece = self.board.squares[rank][file]
        side = WHITE if piece > 0 else BLACK
        moves = []
        
        for rank_dir, file_dir in directions:
            for distance in range(1, 8):
                to_rank = rank + rank_dir * distance
                to_file = file + file_dir * distance
                
                # Break if we're off the board
                if to_rank < 0 or to_rank >= 8 or to_file < 0 or to_file >= 8:
                    break
                
                to_piece = self.board.squares[to_rank][to_file]
                
                if to_piece == EMPTY:
                    # Move to empty square
                    moves.append((from_square, (to_rank, to_file)))
                elif (to_piece > 0 and side == BLACK) or (to_piece < 0 and side == WHITE):
                    # Capture opponent's piece
                    moves.append((from_square, (to_rank, to_file)))
                    break
                else:
                    # Blocked by own piece
                    break
        
        return moves
    
    def _generate_bishop_moves(self, from_square: Tuple[int, int]) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Generate bishop moves."""
        # Bishop moves diagonally
        diagonal_directions = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        return self._generate_sliding_moves(from_square, diagonal_directions)
    
    def _generate_rook_moves(self, from_square: Tuple[int, int]) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Generate rook moves."""
        # Rook moves horizontally and vertically
        straight_directions = [(-1, 0), (0, -1), (0, 1), (1, 0)]
        return self._generate_sliding_moves(from_square, straight_directions)
    
    def _generate_queen_moves(self, from_square: Tuple[int, int]) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Generate queen moves."""
        # Queen moves diagonally, horizontally, and vertically
        all_directions = [
            (-1, -1), (-1, 0), (-1, 1), (0, -1),
            (0, 1), (1, -1), (1, 0), (1, 1)
        ]
        return self._generate_sliding_moves(from_square, all_directions)
    
    def _generate_king_moves(self, from_square: Tuple[int, int]) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Generate king moves, including castling."""
        rank, file = from_square
        piece = self.board.squares[rank][file]
        side = WHITE if piece > 0 else BLACK
        moves = []
        
        # Regular king moves in all 8 directions
        king_offsets = [
            (-1, -1), (-1, 0), (-1, 1), (0, -1),
            (0, 1), (1, -1), (1, 0), (1, 1)
        ]
        
        for rank_offset, file_offset in king_offsets:
            to_rank = rank + rank_offset
            to_file = file + file_offset
            
            if 0 <= to_rank < 8 and 0 <= to_file < 8:
                to_piece = self.board.squares[to_rank][to_file]
                
                # Move to empty square or capture
                if to_piece == EMPTY or (to_piece > 0 and side == BLACK) or (to_piece < 0 and side == WHITE):
                    moves.append((from_square, (to_rank, to_file)))
        
        # Castling
        # White kingside castling (e1 to g1)
        if side == WHITE and self.board.castling_rights.get('K', False):
            if (self.board.squares[0][5] == EMPTY and
                self.board.squares[0][6] == EMPTY and
                not self._is_square_attacked((0, 4), BLACK) and
                not self._is_square_attacked((0, 5), BLACK) and
                not self._is_square_attacked((0, 6), BLACK)):
                moves.append((from_square, (0, 6)))

        # White queenside castling (e1 to c1)
        if side == WHITE and self.board.castling_rights.get('Q', False):
            if (self.board.squares[0][3] == EMPTY and
                self.board.squares[0][2] == EMPTY and
                self.board.squares[0][1] == EMPTY and
                not self._is_square_attacked((0, 4), BLACK) and
                not self._is_square_attacked((0, 3), BLACK) and
                not self._is_square_attacked((0, 2), BLACK)):
                moves.append((from_square, (0, 2)))

        # Black kingside castling (e8 to g8)
        if side == BLACK and self.board.castling_rights.get('k', False):
            if (self.board.squares[7][5] == EMPTY and
                self.board.squares[7][6] == EMPTY and
                not self._is_square_attacked((7, 4), WHITE) and
                not self._is_square_attacked((7, 5), WHITE) and
                not self._is_square_attacked((7, 6), WHITE)):
                moves.append((from_square, (7, 6)))

        # Black queenside castling (e8 to c8)
        if side == BLACK and self.board.castling_rights.get('q', False):
            if (self.board.squares[7][3] == EMPTY and
                self.board.squares[7][2] == EMPTY and
                self.board.squares[7][1] == EMPTY and
                not self._is_square_attacked((7, 4), WHITE) and
                not self._is_square_attacked((7, 3), WHITE) and
                not self._is_square_attacked((7, 2), WHITE)):
                moves.append((from_square, (7, 2)))

        return moves 