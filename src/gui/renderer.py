import pygame
import os
import chess
from typing import Tuple, Optional, Dict, List

class BoardRenderer:
    """Chess board renderer using Pygame."""
    
    def __init__(self, screen: pygame.Surface, game, square_size: int = 80):
        self.screen = screen
        self.game = game  # ChessGame object
        self.square_size = square_size
        self.board = game.board  # Referenz auf das aktuelle Board

        # Colors (Lichess-style)
        self.light_square = (240, 217, 181)  # Light beige (Lichess)
        self.dark_square = (181, 136, 99)   # Dark brown (Lichess)
        self.highlight = (100, 150, 200, 128)  # Semi-transparent blue
        self.move_highlight = (100, 200, 100, 128)  # Semi-transparent green
        self.coordinate_color = (220, 220, 220)  # Lighter color for coordinates
        self.border_color = (80, 70, 60)  # Dark border around the board
        self.highlight_selected = (155, 199, 0, 120)  # Lichess green for selected square
        self.move_dot_color = (20, 85, 30, 150)  # Dark green for move dots

        # Dimensions
        screen_width, screen_height = screen.get_size()
        self.board_size = 8 * square_size
        
        # Center the board in the available space
        # Leave more room on the right for the UI panel
        right_panel_width = 300  # Estimated width of the right panel
        usable_width = screen_width - right_panel_width
        self.coord_margin = 40  # Space for coordinates
        
        # Center the board in the usable space (left portion of screen)
        self.board_offset_x = (usable_width - self.board_size) // 2
        self.board_offset_y = (screen_height - self.board_size) // 2
        
        # Load piece images
        self.piece_images = self._load_piece_images()
        
        # State
        self.selected_square = None
        self.legal_moves = []
        self.last_move = None  # (from_square, to_square)
    
    def _load_piece_images(self) -> Dict[str, pygame.Surface]:
        """Load chess piece images from individual PNG files."""
        piece_images = {}
        
        # Path to the pieces directory
        pieces_dir = os.path.join("assets", "graphic", "piece", "pieces-basic-png")
        
        # Mapping for piece notation
        pieces = ['king', 'queen', 'bishop', 'knight', 'rook', 'pawn']
        colors = ['white', 'black']
        
        try:
            # Load each piece image individually
            for color in colors:
                for piece in pieces:
                    filename = f"{color}-{piece}.png"
                    filepath = os.path.join(pieces_dir, filename)
                    img = pygame.image.load(filepath)
                    img = pygame.transform.scale(img, (int(self.square_size * 0.9), int(self.square_size * 0.9)))
                    # Use chess piece notation (e.g., 'wK' for white king, 'bQ' for black queen)
                    key = f"{color[0]}{piece[0].upper()}"
                    if piece == 'knight':
                        key = f"{color[0]}N"
                    piece_images[key] = img
            
            print("Successfully loaded piece images from assets folder")
            
        except Exception as e:
            print(f"Error loading piece images: {e}")
            # Fall back to Unicode symbols
            piece_symbols = {
                'wK': '♔', 'wQ': '♕', 'wR': '♖', 'wB': '♗', 'wN': '♘', 'wP': '♙',
                'bK': '♚', 'bQ': '♛', 'bR': '♜', 'bB': '♝', 'bN': '♞', 'bP': '♟'
            }
            
            font = pygame.font.SysFont('Arial', int(self.square_size * 0.8))
            
            for key, symbol in piece_symbols.items():
                color = (240, 240, 240) if key[0] == 'w' else (30, 30, 30)
                piece_surface = pygame.Surface((self.square_size, self.square_size), pygame.SRCALPHA)
                piece_surface.fill((0, 0, 0, 0))
                
                text = font.render(symbol, True, color)
                x = (self.square_size - text.get_width()) // 2
                y = (self.square_size - text.get_height()) // 2
                piece_surface.blit(text, (x, y))
                
                piece_images[key] = piece_surface
        
        return piece_images
    
    def draw(self):
        """Draw the chess board and pieces."""
        # Draw border around the board
        border_width = 3
        pygame.draw.rect(
            self.screen, 
            self.border_color, 
            (
                self.board_offset_x - border_width, 
                self.board_offset_y - border_width,
                self.board_size + border_width * 2, 
                self.board_size + border_width * 2
            )
        )

        self._draw_board()
        self._draw_last_move_highlight()
        self._draw_highlights()
        self._draw_pieces()
        self._draw_coordinates()
        # Drag-and-drop: Ziehe Figur an Mausposition, falls aktiv
        if hasattr(self.game, 'input_handler'):
            dragging, drag_piece, drag_pos, drag_square = self.game.input_handler.get_drag_info()
            if dragging and drag_piece and drag_pos and drag_square:
                self._draw_dragged_piece(drag_piece, drag_pos)

    def set_last_move(self, move):
        self.last_move = move

    def _draw_last_move_highlight(self):
        """Highlight the last move (from and to squares) like lichess."""
        if not self.last_move:
            return
        from_sq, to_sq = self.last_move
        player_color = getattr(self.game, 'player_color', 0)
        for sq, color in zip([from_sq, to_sq], [(246, 246, 105, 140), (186, 202, 43, 180)]):
            rank, file = sq
            if player_color == 1:  # BLACK
                x = (7 - file) * self.square_size + self.board_offset_x
                y = rank * self.square_size + self.board_offset_y
            else:  # WHITE
                x = file * self.square_size + self.board_offset_x
                y = (7 - rank) * self.square_size + self.board_offset_y
            surf = pygame.Surface((self.square_size, self.square_size), pygame.SRCALPHA)
            surf.fill(color)
            self.screen.blit(surf, (x, y))

    def _draw_board(self):
        """Draw the chess board squares."""
        player_color = getattr(self.game, 'player_color', 0)
        for rank in range(8):
            for file in range(8):
                if player_color == 1:  # BLACK
                    x = (7 - file) * self.square_size + self.board_offset_x
                    y = rank * self.square_size + self.board_offset_y
                else:  # WHITE
                    x = file * self.square_size + self.board_offset_x
                    y = (7 - rank) * self.square_size + self.board_offset_y
                
                # Alternate colors for the chess board pattern
                if (rank + file) % 2 == 0:
                    color = self.light_square
                else:
                    color = self.dark_square
                
                pygame.draw.rect(self.screen, color, (x, y, self.square_size, self.square_size))
    
    def _draw_highlights(self):
        """Draw highlights for selected square and legal moves."""
        player_color = getattr(self.game, 'player_color', 0)
        if self.selected_square is not None:
            rank, file = self.selected_square
            if player_color == 1:  # BLACK
                x = (7 - file) * self.square_size + self.board_offset_x
                y = rank * self.square_size + self.board_offset_y
            else:  # WHITE
                x = file * self.square_size + self.board_offset_x
                y = (7 - rank) * self.square_size + self.board_offset_y
            
            # Create a surface with alpha channel for transparency
            highlight_surface = pygame.Surface((self.square_size, self.square_size), pygame.SRCALPHA)
            # Use a more subtle highlight color similar to lichess (light yellow/green)
            highlight_surface.fill((155, 199, 0, 120))  # Lichess-style green highlight
            self.screen.blit(highlight_surface, (x, y))
        
        # Highlight legal moves
        for move in self.legal_moves:
            from_square, to_square = move
            to_rank, to_file = to_square
            if player_color == 1:  # BLACK
                x = (7 - to_file) * self.square_size + self.board_offset_x
                y = to_rank * self.square_size + self.board_offset_y
            else:  # WHITE
                x = to_file * self.square_size + self.board_offset_x
                y = (7 - to_rank) * self.square_size + self.board_offset_y
            
            # Create a surface for the legal move highlight
            move_surface = pygame.Surface((self.square_size, self.square_size), pygame.SRCALPHA)
            
            # Get the target square piece
            target_piece = self.game.board.get_piece((to_rank, to_file))

            # Check if this is an en passant capture (target is en passant square)
            is_en_passant = (to_rank, to_file) == self.game.board.en_passant_square

            if target_piece or is_en_passant:
                # If capturing, draw a semi-transparent circle around the piece (lichess style)
                # Draw outer ring in highlight color
                pygame.draw.circle(
                    move_surface,
                    (20, 85, 30, 150),  # Darker green for captures
                    (self.square_size // 2, self.square_size // 2),
                    self.square_size // 2 - 4,
                    width=4  # Draw as a ring
                )
            else:
                # Empty square, draw a dot in the center
                pygame.draw.circle(
                    move_surface, 
                    (20, 85, 30, 150),  # Dark green dot
                    (self.square_size // 2, self.square_size // 2),
                    self.square_size // 6
                )
            
            self.screen.blit(move_surface, (x, y))
    
    def _draw_pieces(self):
        """Draw chess pieces on the board, highlight king in check."""
        player_color = getattr(self.game, 'player_color', 0)
        dragging = False
        drag_square = None
        if hasattr(self.game, 'input_handler'):
            dragging, _, _, drag_square = self.game.input_handler.get_drag_info()

        # Highlight king in check
        king_in_check = False
        king_pos = None
        # Find king position for current side to move
        side = self.game.board.side_to_move
        king_piece = 6 if side == 0 else -6
        for rank in range(8):
            for file in range(8):
                if self.game.board.get_piece((rank, file)) == king_piece:
                    king_pos = (rank, file)
                    break
            if king_pos:
                break
        # Check if king is in check
        if king_pos:
            try:
                king_in_check = self.game.move_generator.is_king_in_check(side)
            except Exception:
                king_in_check = False

        for rank in range(8):
            for file in range(8):
                piece = self.game.board.get_piece((rank, file))
                if piece:
                    if dragging and drag_square == (rank, file):
                        continue
                    if player_color == 1:  # BLACK
                        x = (7 - file) * self.square_size + self.board_offset_x
                        y = rank * self.square_size + self.board_offset_y
                    else:  # WHITE
                        x = file * self.square_size + self.board_offset_x
                        y = (7 - rank) * self.square_size + self.board_offset_y
                    color_char = 'w' if piece > 0 else 'b'
                    piece_type_map = {1: 'P', 2: 'N', 3: 'B', 4: 'R', 5: 'Q', 6: 'K'}
                    piece_char = piece_type_map.get(abs(piece), '?')
                    piece_key = f"{color_char}{piece_char}"
                    piece_img = self.piece_images.get(piece_key)
                    # Draw red highlight under king if in check
                    if king_in_check and king_pos == (rank, file) and abs(piece) == 6:
                        highlight_surface = pygame.Surface((self.square_size, self.square_size), pygame.SRCALPHA)
                        highlight_surface.fill((220, 40, 40, 120))  # semi-transparent red
                        self.screen.blit(highlight_surface, (x, y))
                    if piece_img:
                        piece_x = x + (self.square_size - piece_img.get_width()) // 2
                        piece_y = y + (self.square_size - piece_img.get_height()) // 2
                        self.screen.blit(piece_img, (piece_x, piece_y))

    def _draw_dragged_piece(self, piece, pos):
        """Zeichne die gezogene Figur an der Mausposition mit Animation wie auf Lichess."""
        color_char = 'w' if piece > 0 else 'b'
        piece_type_map = {1: 'P', 2: 'N', 3: 'B', 4: 'R', 5: 'Q', 6: 'K'}
        piece_char = piece_type_map.get(abs(piece), '?')
        piece_key = f"{color_char}{piece_char}"
        piece_img = self.piece_images.get(piece_key)
        if piece_img:
            # Lichess-Style: Figur etwas größer und zentriert auf der Maus
            scale = 1.15
            scaled_width = int(piece_img.get_width() * scale)
            scaled_height = int(piece_img.get_height() * scale)
            img = pygame.transform.smoothscale(piece_img, (scaled_width, scaled_height))

            # Keine Spiegelung mehr nötig, da die Mausposition jetzt direkt passt
            x, y = pos
            x -= img.get_width() // 2
            y -= img.get_height() // 2

            # Zeichne einen leichten Schatten für Tiefe (optional)
            shadow_surface = pygame.Surface((scaled_width + 4, scaled_height + 4), pygame.SRCALPHA)
            shadow_surface.fill((0, 0, 0, 40))
            self.screen.blit(shadow_surface, (x - 2, y + 3))

            self.screen.blit(img, (x, y))

    def set_selected_square(self, square: Optional[Tuple[int, int]]):
        """Set the currently selected square."""
        self.selected_square = square

    def set_legal_moves(self, moves: List[Tuple[Tuple[int, int], Tuple[int, int]]]):
        """Set the list of legal moves to highlight."""
        self.legal_moves = moves

    def screen_to_board_position(self, pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        """
        Convert screen coordinates to board position.
        Returns (rank, file) or None if outside the board.
        """
        x, y = pos

        # Check if the click is within the board boundaries
        if (x < self.board_offset_x or
            x >= self.board_offset_x + self.board_size or
            y < self.board_offset_y or
            y >= self.board_offset_y + self.board_size):
            return None

        player_color = getattr(self.game, 'player_color', 0)
        # Convert to file and rank
        if player_color == 1:  # BLACK
            file = 7 - ((x - self.board_offset_x) // self.square_size)
            rank = (y - self.board_offset_y) // self.square_size
        else:  # WHITE
            file = (x - self.board_offset_x) // self.square_size
            rank = 7 - ((y - self.board_offset_y) // self.square_size)

        return (rank, file)

    def _draw_coordinates(self):
        """Draw rank and file coordinates."""
        player_color = getattr(self.game, 'player_color', 0)
        font = pygame.font.SysFont('Arial', int(self.square_size // 3.5))
        font_bold = pygame.font.SysFont('Arial', int(self.square_size // 3.5), bold=True)
        # Draw file coordinates (a-h) at the bottom of the board
        for file in range(8):
            if player_color == 1:  # BLACK
                x = (7 - file) * self.square_size + self.board_offset_x + self.square_size // 2
            else:  # WHITE
                x = file * self.square_size + self.board_offset_x + self.square_size // 2
            y = self.board_offset_y + self.board_size + 25
            file_letter = chr(ord('a') + file)
            text = font_bold.render(file_letter, True, (240, 240, 240))
            pygame.draw.circle(
                self.screen,
                (60, 60, 60),
                (x, y),
                self.square_size // 6,
                0
            )
            text_rect = text.get_rect(center=(x, y))
            self.screen.blit(text, text_rect)
        # Draw rank coordinates (1-8) on the left side of the board
        for rank in range(8):
            x = self.board_offset_x - 25
            if player_color == 1:  # BLACK
                y = rank * self.square_size + self.board_offset_y + self.square_size // 2
            else:  # WHITE
                y = (7 - rank) * self.square_size + self.board_offset_y + self.square_size // 2
            rank_number = str(rank + 1)
            text = font_bold.render(rank_number, True, (240, 240, 240))
            pygame.draw.circle(
                self.screen,
                (60, 60, 60),
                (x, y),
                self.square_size // 6,
                0
            )
            text_rect = text.get_rect(center=(x, y))
            self.screen.blit(text, text_rect)
