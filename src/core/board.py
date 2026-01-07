import numpy as np
from typing import Tuple, List, Optional
import chess

# Piece constants
EMPTY = 0
PAWN = 1
KNIGHT = 2
BISHOP = 3
ROOK = 4
QUEEN = 5
KING = 6

# Color constants
WHITE = 0
BLACK = 1

class Board:
    """Chess board representation with piece positions and game state."""
    
    def __init__(self, fen: str = None):
        # Board is represented as 8x8 numpy array
        # 0 = empty, 1-6 = piece type, sign indicates color (+ for white, - for black)
        self.squares = np.zeros((8, 8), dtype=np.int8)
        
        # Game state
        self.side_to_move = WHITE
        self.castling_rights = {"K": True, "Q": True, "k": True, "q": True}
        self.en_passant_square = None
        self.halfmove_clock = 0  # For 50-move rule
        self.fullmove_number = 1
        self.move_history = []
        
        # Initialize the board
        if fen:
            self.load_from_fen(fen)
        else:
            self.setup_initial_position()
    
    def setup_initial_position(self):
        """Set up the initial position of a chess game."""
        # Set up pawns
        for file in range(8):
            self.squares[1][file] = PAWN  # White pawns
            self.squares[6][file] = -PAWN  # Black pawns
        
        # Set up other pieces
        back_rank = [ROOK, KNIGHT, BISHOP, QUEEN, KING, BISHOP, KNIGHT, ROOK]
        for file in range(8):
            self.squares[0][file] = back_rank[file]     # White pieces
            self.squares[7][file] = -back_rank[file]    # Black pieces
    
    def load_from_fen(self, fen: str):
        """Load position from FEN notation."""
        parts = fen.split()
        
        # Parse board position
        position = parts[0]
        rank, file = 7, 0
        
        fen_piece_map = {
            'P': PAWN, 'N': KNIGHT, 'B': BISHOP, 'R': ROOK, 'Q': QUEEN, 'K': KING,
            'p': -PAWN, 'n': -KNIGHT, 'b': -BISHOP, 'r': -ROOK, 'q': -QUEEN, 'k': -KING
        }
        
        for char in position:
            if char == '/':
                rank -= 1
                file = 0
            elif char.isdigit():
                file += int(char)
            else:
                self.squares[rank][file] = fen_piece_map[char]
                file += 1
        
        # Parse side to move
        self.side_to_move = WHITE if parts[1] == 'w' else BLACK
        
        # Parse castling rights
        self.castling_rights = {
            'K': 'K' in parts[2],
            'Q': 'Q' in parts[2],
            'k': 'k' in parts[2],
            'q': 'q' in parts[2]
        }
        
        # Parse en passant target square
        self.en_passant_square = None if parts[3] == '-' else self._algebraic_to_coords(parts[3])
        
        # Parse halfmove clock and fullmove number
        if len(parts) > 4:
            self.halfmove_clock = int(parts[4])
        if len(parts) > 5:
            self.fullmove_number = int(parts[5])
    
    def _algebraic_to_coords(self, algebraic: str) -> Tuple[int, int]:
        """Convert algebraic notation (e.g., 'e4') to board coordinates."""
        file = ord(algebraic[0]) - ord('a')
        rank = int(algebraic[1]) - 1
        return rank, file
    
    def _coords_to_algebraic(self, coords: Tuple[int, int]) -> str:
        """Convert board coordinates to algebraic notation."""
        rank, file = coords
        return chr(file + ord('a')) + str(rank + 1)
    
    def get_piece(self, square: Tuple[int, int]) -> int:
        """Get the piece at a given square."""
        rank, file = square
        return self.squares[rank][file]
    
    def is_game_over(self) -> bool:
        """Check if the game is over."""
        from src.core.move_generator import MoveGenerator

        # Check if there are any legal moves
        move_gen = MoveGenerator(self)
        legal_moves = move_gen.get_legal_moves()

        # No legal moves = checkmate or stalemate
        if len(legal_moves) == 0:
            return True

        # Check for 50-move rule
        if self.halfmove_clock >= 100:  # 50 moves = 100 half-moves
            return True

        # Check for insufficient material (basic check)
        pieces = []
        for rank in range(8):
            for file in range(8):
                piece = self.squares[rank][file]
                if piece != EMPTY:
                    pieces.append(abs(piece))

        # King vs King
        if len(pieces) == 2:
            return True

        # King + minor piece vs King
        if len(pieces) == 3:
            if KNIGHT in pieces or BISHOP in pieces:
                return True

        return False
    
    def get_legal_moves(self) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Get all legal moves for the current position."""
        # For full implementation, this would use a move generator
        # For now, returning an empty list as a placeholder
        return []
    
    def make_move(self, move: Tuple[Tuple[int, int], Tuple[int, int]], promotion: int=None) -> Optional[int]:
        """
        Make a move on the board. Supports pawn promotion to any piece.

        Args:
            move: Tuple of ((from_rank, from_file), (to_rank, to_file))
            promotion: Optional piece type for promotion (QUEEN, ROOK, BISHOP, KNIGHT)

        Returns:
            The captured piece, if any. None if move is invalid.

        Raises:
            ValueError: If the move format is invalid or coordinates are out of bounds
        """
        if not move or not isinstance(move, tuple) or len(move) != 2:
            raise ValueError(f"Invalid move format: {move}")

        from_square, to_square = move

        if not isinstance(from_square, tuple) or len(from_square) != 2:
            raise ValueError(f"Invalid from_square format: {from_square}")
        if not isinstance(to_square, tuple) or len(to_square) != 2:
            raise ValueError(f"Invalid to_square format: {to_square}")

        from_rank, from_file = from_square
        to_rank, to_file = to_square
        
        # Validate coordinates
        if not (0 <= from_rank < 8 and 0 <= from_file < 8):
            raise ValueError(f"from_square out of bounds: {from_square}")
        if not (0 <= to_rank < 8 and 0 <= to_file < 8):
            raise ValueError(f"to_square out of bounds: {to_square}")

        moving_piece = self.squares[from_rank, from_file]

        if moving_piece == EMPTY:
            raise ValueError(f"No piece at from_square: {from_square}")

        captured_piece = self.squares[to_rank, to_file]

        # Store detailed state for undoing the move
        move_details = {
            'move': move,
            'moving_piece': moving_piece,  # Store original piece for undo
            'captured_piece': captured_piece,
            'old_castling_rights': self.castling_rights.copy(),
            'old_en_passant_square': self.en_passant_square,
            'old_halfmove_clock': self.halfmove_clock,
            'promotion': promotion
        }
        self.move_history.append(move_details)

        # Update halfmove clock (reset on pawn move or capture)
        if abs(moving_piece) == PAWN or captured_piece != EMPTY:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        # Handle en passant capture
        if abs(moving_piece) == PAWN and to_square == self.en_passant_square:
            if self.side_to_move == WHITE:
                self.squares[to_rank - 1, to_file] = EMPTY
            else:
                self.squares[to_rank + 1, to_file] = EMPTY

        # Set new en passant square
        self.en_passant_square = None
        if abs(moving_piece) == PAWN and abs(from_rank - to_rank) == 2:
            self.en_passant_square = ((from_rank + to_rank) // 2, from_file)

        # Move the piece
        self.squares[to_rank, to_file] = moving_piece
        self.squares[from_rank, from_file] = EMPTY

        # Handle promotion - only on last rank (rank 7 for white, rank 0 for black)
        if abs(moving_piece) == PAWN and (
            (to_rank == 7 and moving_piece > 0) or (to_rank == 0 and moving_piece < 0)
        ):
            if promotion is not None:
                promotion_piece = promotion if moving_piece > 0 else -promotion
            else:
                promotion_piece = QUEEN if moving_piece > 0 else -QUEEN
            self.squares[to_rank, to_file] = promotion_piece

        # Update castling rights
        if abs(moving_piece) == KING:
            if self.side_to_move == WHITE:
                self.castling_rights['K'] = False
                self.castling_rights['Q'] = False
            else:
                self.castling_rights['k'] = False
                self.castling_rights['q'] = False
        elif abs(moving_piece) == ROOK:
            if from_square == (0, 0): self.castling_rights['Q'] = False
            if from_square == (0, 7): self.castling_rights['K'] = False
            if from_square == (7, 0): self.castling_rights['q'] = False
            if from_square == (7, 7): self.castling_rights['k'] = False
        
        if captured_piece == ROOK:
            if to_square == (0, 7): self.castling_rights['K'] = False
            if to_square == (0, 0): self.castling_rights['Q'] = False
        elif captured_piece == -ROOK:
            if to_square == (7, 7): self.castling_rights['k'] = False
            if to_square == (7, 0): self.castling_rights['q'] = False

        # Handle castling move
        if abs(moving_piece) == KING and abs(from_file - to_file) == 2:
            if to_file == 6:  # Kingside
                rook = self.squares[from_rank, 7]
                self.squares[from_rank, 7] = EMPTY
                self.squares[from_rank, 5] = rook
            elif to_file == 2:  # Queenside
                rook = self.squares[from_rank, 0]
                self.squares[from_rank, 0] = EMPTY
                self.squares[from_rank, 3] = rook
        
        # Switch sides
        self.side_to_move = 1 - self.side_to_move
        
        # Update fullmove counter
        if self.side_to_move == WHITE:
            self.fullmove_number += 1
            
        return captured_piece
    
    def undo_move(self) -> bool:
        """
        Undo the last move.

        Returns:
            True if a move was undone, False if there was no move to undo
        """
        if not self.move_history:
            return False

        last_move_details = None
        try:
            last_move_details = self.move_history.pop()
            move = last_move_details['move']
            from_square, to_square = move
            from_rank, from_file = from_square
            to_rank, to_file = to_square

            # Get the ORIGINAL piece that was moved (before any promotion)
            original_piece = last_move_details.get('moving_piece', self.squares[to_square])
            current_piece = self.squares[to_square]

            # Check if this was a castling move
            was_castling = abs(original_piece) == KING and abs(from_file - to_file) == 2

            # Check if this was an en passant capture
            was_en_passant = (abs(original_piece) == PAWN and
                            to_square == last_move_details['old_en_passant_square'] and
                            last_move_details['captured_piece'] == EMPTY)

            # Restore state from before the move
            self.castling_rights = last_move_details['old_castling_rights']
            self.en_passant_square = last_move_details['old_en_passant_square']
            self.halfmove_clock = last_move_details['old_halfmove_clock']

            # Switch sides back
            self.side_to_move = 1 - self.side_to_move

            # Update fullmove counter
            if self.side_to_move == BLACK:
                self.fullmove_number -= 1

            # Undo castling move
            if was_castling:
                # Move king back
                self.squares[from_square] = original_piece
                self.squares[to_square] = EMPTY

                # Move rook back
                if to_file == 6:  # Kingside castling
                    rook = self.squares[from_rank, 5]
                    self.squares[from_rank, 7] = rook
                    self.squares[from_rank, 5] = EMPTY
                elif to_file == 2:  # Queenside castling
                    rook = self.squares[from_rank, 3]
                    self.squares[from_rank, 0] = rook
                    self.squares[from_rank, 3] = EMPTY

            # Undo en passant capture
            elif was_en_passant:
                # Move pawn back
                self.squares[from_square] = original_piece
                self.squares[to_square] = EMPTY

                # Restore captured pawn
                captured_pawn_rank = from_rank  # Same rank as capturing pawn
                captured_pawn_file = to_file
                captured_pawn = -PAWN if self.side_to_move == WHITE else PAWN
                self.squares[captured_pawn_rank, captured_pawn_file] = captured_pawn

            # Undo normal move (including promotions - original_piece is the pawn, not the promoted piece)
            else:
                self.squares[from_square] = original_piece
                self.squares[to_square] = last_move_details['captured_piece']

            return True

        except (KeyError, IndexError, ValueError) as e:
            # If undo fails, restore the move_details to history
            if last_move_details is not None:
                self.move_history.append(last_move_details)
            raise RuntimeError(f"Failed to undo move: {e}")


    def to_fen(self) -> str:
        """Convert the current board position to FEN notation."""
        fen = ""
        # Piece placement
        for rank in range(7, -1, -1):
            empty_count = 0
            for file in range(8):
                piece = self.squares[rank, file]
                if piece == EMPTY:
                    empty_count += 1
                else:
                    if empty_count > 0:
                        fen += str(empty_count)
                        empty_count = 0
                    
                    piece_char = ''
                    if abs(piece) == PAWN: piece_char = 'p'
                    elif abs(piece) == KNIGHT: piece_char = 'n'
                    elif abs(piece) == BISHOP: piece_char = 'b'
                    elif abs(piece) == ROOK: piece_char = 'r'
                    elif abs(piece) == QUEEN: piece_char = 'q'
                    elif abs(piece) == KING: piece_char = 'k'
                    
                    fen += piece_char.upper() if piece > 0 else piece_char

            if empty_count > 0:
                fen += str(empty_count)
            if rank > 0:
                fen += '/'
        
        # Side to move
        fen += ' w' if self.side_to_move == WHITE else ' b'
        
        # Castling rights
        castling = ""
        if self.castling_rights.get('K'): castling += 'K'
        if self.castling_rights.get('Q'): castling += 'Q'
        if self.castling_rights.get('k'): castling += 'k'
        if self.castling_rights.get('q'): castling += 'q'
        fen += f" {castling if castling else '-'}"
        
        # En passant
        if self.en_passant_square:
            fen += f" {self._coords_to_algebraic(self.en_passant_square)}"
        else:
            fen += " -"
            
        # Halfmove and fullmove
        fen += f" {self.halfmove_clock} {self.fullmove_number}"
        
        return fen
        
    def get_copy(self) -> 'Board':
        """Create and return a deep copy of the current board."""
        board_copy = Board()
        
        # Copy the board state
        board_copy.squares = self.squares.copy()
        board_copy.side_to_move = self.side_to_move
        board_copy.castling_rights = self.castling_rights.copy()
        board_copy.en_passant_square = self.en_passant_square
        board_copy.halfmove_clock = self.halfmove_clock
        board_copy.fullmove_number = self.fullmove_number
        
        # Note: We don't copy move_history as it's not needed for display
        
        return board_copy
    
    def get_king_square(self, side: int) -> Optional[Tuple[int, int]]:
        """Find the square of the king for a given side."""
        king_value = KING if side == WHITE else -KING
        for r in range(8):
            for f in range(8):
                if self.squares[r, f] == king_value:
                    return (r, f)
        return None

    def to_chess_board(self) -> chess.Board:
        """Converts the current board to a python-chess Board object."""
        return chess.Board(self.to_fen())

    def get_san_move(self, move: Tuple[Tuple[int, int], Tuple[int, int]]) -> str:
        """Get the Standard Algebraic Notation (SAN) for a move."""
        try:
            board_copy = self.to_chess_board()
            from_sq, to_sq = move
            from_idx = chess.square(from_sq[1], from_sq[0])
            to_idx = chess.square(to_sq[1], to_sq[0])
            
            # Handle promotions
            piece = self.get_piece(from_sq)
            promotion = None
            if abs(piece) == PAWN and (to_sq[0] == 0 or to_sq[0] == 7):
                promotion = chess.QUEEN # Default to queen

            uci_move = chess.Move(from_idx, to_idx, promotion)
            
            if uci_move in board_copy.legal_moves:
                return board_copy.san(uci_move)
            else:
                # Fallback for castling, which might be represented differently
                if abs(piece) == KING and abs(from_sq[1] - to_sq[1]) == 2:
                    if to_sq[1] > from_sq[1]: # Kingside
                        return "O-O"
                    else: # Queenside
                        return "O-O-O"
                return board_copy.uci(uci_move) # Fallback to UCI
        except Exception:
            # If anything goes wrong, just return a simple coordinate notation
            return f"{self._coords_to_algebraic(move[0])}-{self._coords_to_algebraic(move[1])}"
