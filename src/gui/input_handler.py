import pygame
from typing import Tuple, Optional, Callable
from src.core.game import ChessGame
from src.gui.renderer import BoardRenderer
from src.gui.promotion_menu import PromotionMenu

class InputHandler:
    """Handles user input for the chess game."""
    
    def __init__(self, game: ChessGame, renderer: BoardRenderer):
        self.game = game
        self.renderer = renderer
        self.selected_square = None
        self.drag_start = None
        self.drag_piece = None
        self.dragging = False
        
        # Promotion menu
        self.promotion_menu = None
        self.pending_promotion_move = None  # (from_square, to_square)

        # Callback for when the player makes a move
        self.on_move_made: Optional[Callable] = None

        self.drag_pos = None

    def set_promotion_menu(self, promotion_menu: PromotionMenu):
        """Set the promotion menu."""
        self.promotion_menu = promotion_menu

    def handle_event(self, event) -> bool:
        """
        Handle pygame events.
        Returns True if the event was handled, False otherwise.
        """
        # Block all input if game is over (draw, checkmate, stalemate, etc.)
        if hasattr(self.game, 'is_game_over') and callable(self.game.is_game_over) and self.game.is_game_over():
            return False

        # Handle promotion menu clicks first
        if self.promotion_menu and self.promotion_menu.is_shown():
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                selected_piece = self.promotion_menu.handle_click(event.pos)
                if selected_piece is not None and self.pending_promotion_move:
                    from_square, to_square = self.pending_promotion_move
                    # Verstecke das Menü
                    self.promotion_menu.hide()
                    # Mache den Zug mit der gewählten Promotion-Figur
                    move_success = self.game.make_move(from_square, to_square, promotion=selected_piece)
                    self.pending_promotion_move = None
                    self._reset_selection()
                    if move_success and self.on_move_made:
                        self.on_move_made()
                    return True
                elif selected_piece is None:
                    # Klick außerhalb des Menüs - abbrechen
                    self.promotion_menu.hide()
                    self.pending_promotion_move = None
                    self._reset_selection()
                    return True
            return True  # Block other events while menu is shown

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:  # Left mouse button
                return self._handle_mouse_down(event.pos)
        
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:  # Left mouse button
                return self._handle_mouse_up(event.pos)
        
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                return self._handle_mouse_motion(event.pos)
            else:
                self._update_cursor(event.pos)

        elif event.type == pygame.KEYDOWN:
            return self._handle_key_down(event.key)
        
        return False
    
    def _handle_mouse_down(self, pos: Tuple[int, int]) -> bool:
        """Handle mouse button down event."""
        square = self.renderer.screen_to_board_position(pos)
        if square is None:
            # Click outside the board
            return False
        # Get the piece at the square
        rank, file = square
        piece = self.game.board.get_piece(square)
        # Check if clicking on a piece of the current side to move AND it's the player's color
        current_side = self.game.board.side_to_move
        player_color = getattr(self.game, 'player_color', 0)
        is_current_side = (piece > 0 and current_side == 0) or (piece < 0 and current_side == 1)
        is_player_piece = (piece > 0 and player_color == 0) or (piece < 0 and player_color == 1)
        if is_current_side and is_player_piece:
            # Wenn das Spiel im Status 'invalid' ist, keine Auswahl und keine legalen Züge anzeigen
            if hasattr(self.game, 'game_state') and self.game.game_state == "invalid":
                self.selected_square = None
                self.renderer.set_selected_square(None)
                self.renderer.set_legal_moves([])
                return False

            # Start dragging the piece
            self.selected_square = square
            self.drag_start = pos
            self.drag_piece = piece
            self.dragging = True
            self.drag_pos = pos  # Initialisiere Drag-Position

            # Change cursor to grabbing hand
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)

            # Update renderer to show selected square and legal moves
            self.renderer.set_selected_square(square)
            # Find legal moves for this piece
            legal_moves = []
            for move in self.game.get_legal_moves():
                from_square, _ = move
                if from_square == square:
                    legal_moves.append(move)
            self.renderer.set_legal_moves(legal_moves)
            return True
        elif self.selected_square is not None:
            # Try to make a move to this square
            move_success = self.game.make_move(self.selected_square, square)
            if move_success:
                # Call the move made callback if set
                if self.on_move_made:
                    self.on_move_made()
            else:
                # Invalid move, reset selection
                self._reset_selection()
            return True
        return False

    def _handle_mouse_up(self, pos: Tuple[int, int]) -> bool:
        """Handle mouse button up event mit grafischem Promotion-Menü."""
        if not self.dragging:
            return False
        square = self.renderer.screen_to_board_position(pos)
        self.dragging = False
        self.drag_pos = None
        if square is None or square == self.selected_square:
            self._reset_selection()
            return True
        from_square = self.selected_square
        to_square = square
        piece = self.game.board.get_piece(from_square)
        # Prüfe auf Bauernumwandlung
        is_pawn = abs(piece) == 1
        promotion_rank = 7 if piece > 0 else 0
        if is_pawn and to_square[0] == promotion_rank:
            # Prüfe ob der Zug legal ist
            move = (from_square, to_square)
            legal_moves = self.game.get_legal_moves()
            if move not in legal_moves:
                # Illegaler Zug
                self._reset_selection()
                return True
            # Zeige grafisches Promotion-Menü
            if self.promotion_menu:
                self.pending_promotion_move = (from_square, to_square)
                self.promotion_menu.show(is_white=(piece > 0))
                # NICHT self._reset_selection() hier aufrufen!
                # Das Menü ist jetzt offen und wartet auf Eingabe
                return True
            else:
                # Fallback: automatische Dame-Umwandlung
                move_success = self.game.make_move(from_square, to_square, promotion=5)
                if move_success and self.on_move_made:
                    self.on_move_made()
                self._reset_selection()
                return True
        # Normale Züge
        move_success = self.game.make_move(from_square, to_square)
        if move_success:
            if self.on_move_made:
                self.on_move_made()
            self._reset_selection()
        else:
            self._reset_selection()
        return True

    def _handle_mouse_motion(self, pos: Tuple[int, int]) -> bool:
        """Handle mouse motion event while dragging."""
        if self.dragging:
            self.drag_pos = pos  # Drag-Position aktualisieren
        return True
    
    def _update_cursor(self, pos: Tuple[int, int]):
        """Update cursor style based on whether hovering over draggable piece."""
        square = self.renderer.screen_to_board_position(pos)
        if square is None:
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
            return

        piece = self.game.board.get_piece(square)
        current_side = self.game.board.side_to_move
        is_draggable = (piece > 0 and current_side == 0) or (piece < 0 and current_side == 1)

        if is_draggable:
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
        else:
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)

    def _handle_key_down(self, key: int) -> bool:
        """Handle key down event."""
        if key == pygame.K_ESCAPE:
            # Cancel selection
            if self.selected_square is not None:
                self._reset_selection()
                return True
        
        elif key == pygame.K_u:
            # Undo last move
            if self.game.undo_move():
                self._reset_selection()
                return True
        
        return False
    
    def _reset_selection(self):
        """Reset selection state."""
        self.selected_square = None
        self.drag_start = None
        self.drag_piece = None
        self.dragging = False
        self.drag_pos = None

        # Reset cursor to default
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)

        # Update renderer
        self.renderer.set_selected_square(None)
        self.renderer.set_legal_moves([])
    
    def set_on_move_made(self, callback: Callable):
        """Set callback for when a move is made."""
        self.on_move_made = callback

    def get_drag_info(self):
        """Gibt Drag-Status, gezogene Figur und Mausposition zurück."""
        return self.dragging, self.drag_piece, self.drag_pos, self.selected_square
