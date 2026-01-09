import pygame
import sys
import threading
import time
import os
import argparse

from src.core.board import Board, WHITE, BLACK
from src.core.game import ChessGame
from src.ai.engine import ChessAI
from src.gui.renderer import BoardRenderer
from src.gui.input_handler import InputHandler
from src.gui.ui_components import Button, Label, Panel, Dropdown, MessageBox
from src.gui.promotion_menu import PromotionMenu


SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 760
BOARD_SIZE = 600
SQUARE_SIZE = BOARD_SIZE // 8
BG_COLOR = (30, 30, 30)

class ChessApplication:
    """Main chess application."""
    def __init__(self, model_path: str=None, num_res_blocks: int=8, num_filters: int=128, fen: str=None):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Chess Engine")
        self.clock = pygame.time.Clock()
        self.move_sound = None
        self.capture_sound = None
        self._load_sounds()
        self.board = Board(fen=fen)
        self.game = ChessGame(fen=fen)
        self.model_path = model_path
        self.num_res_blocks = num_res_blocks
        self.num_filters = num_filters
        self.use_alphazero = False
        self.use_neural_network = False
        self.use_bitboards = False
        self.ai = ChessAI(self.game.board, difficulty=3, model_path=model_path, use_alphazero=self.use_alphazero, num_res_blocks=num_res_blocks, num_filters=num_filters)
        self.ai_thinking = False

        # Automatische Spielerfarbe und AI-Farbe anhand FEN
        if fen:
            # 0 = WHITE, 1 = BLACK
            self.player_color = self.board.side_to_move
        else:
            self.player_color = WHITE
        self.game.player_color = self.player_color

        self.board_renderer = BoardRenderer(self.screen, self.game, SQUARE_SIZE)
        self.input_handler = InputHandler(self.game, self.board_renderer)
        self.input_handler.set_on_move_made(self.on_player_move_made)
        self.game.input_handler = self.input_handler

        # Create promotion menu
        self.promotion_menu = PromotionMenu(
            self.screen,
            self.board_renderer.piece_images,
            True,
            SQUARE_SIZE
        )
        self.input_handler.set_promotion_menu(self.promotion_menu)

        self._create_ui_components()

        # Highlight the selected color button passend zur Spielerfarbe (nach UI-Erstellung!)
        if self.player_color == WHITE:
            self.white_button.bg_color = (150, 200, 150)
            self.black_button.bg_color = None
        else:
            self.white_button.bg_color = None
            self.black_button.bg_color = (150, 200, 150)

        # AI macht sofort ihren Zug, wenn sie laut FEN am Zug ist
        if self.player_color != self.board.side_to_move:
            self.ai_thinking = True
            threading.Thread(target=self.ai_move, daemon=True).start()

        self.game_over = False

    def _create_ui_components(self):
        """Create UI panels and components."""
        # Calculate centered board position
        board_left = (SCREEN_WIDTH - BOARD_SIZE) // 2
                
        # Side panel positioned to the far right to avoid blocking the board
        panel_width = 280
        self.status_panel = Panel(
            SCREEN_WIDTH - panel_width - 20, 20, 
            panel_width, SCREEN_HEIGHT - 40
        )
        
        # Game status label
        self.status_label = Label(
            SCREEN_WIDTH - panel_width, 40, 
            "Game in progress", 24
        )
        
        # Turn indicator
        self.turn_label = Label(
            SCREEN_WIDTH - panel_width, 90, 
            "White to move", 20
        )
        
        # Color selection
        self.color_label = Label(
            SCREEN_WIDTH - panel_width, 140,
            "Play as:", 20
        )
        
        # White button
        self.white_button = Button(
            SCREEN_WIDTH - panel_width, 170,
            (panel_width - 50) // 2, 40,
            "White",
            lambda: self.set_player_color(WHITE)
        )
        
        # Black button
        self.black_button = Button(
            SCREEN_WIDTH - panel_width + (panel_width - 50) // 2 + 10, 170,
            (panel_width - 50) // 2, 40,
            "Black",
            lambda: self.set_player_color(BLACK)
        )
        
        # AI difficulty dropdown
        self.difficulty_label = Label(
            SCREEN_WIDTH - panel_width, 230, 
            "AI Difficulty:", 20
        )
        
        self.difficulty_dropdown = Dropdown(
            SCREEN_WIDTH - panel_width, 260, 
            panel_width - 40, 40,
            ["Easy (Depth 2)", "Medium (Depth 3)", "Hard (Depth 4)", "Expert (Depth 5)"],
            self.on_difficulty_changed
        )
        
        # AI algorithm options
        self.algorithm_label = Label(
            SCREEN_WIDTH - panel_width, 320, 
            "AI Algorithm:", 20
        )
        
        # Use neural network button
        self.nn_button = Button(
            SCREEN_WIDTH - panel_width, 350, 
            panel_width - 40, 45,
            "Use Neural Network", 
            self.toggle_neural_network
        )
        
        # Use bitboards button
        self.bitboard_button = Button(
            SCREEN_WIDTH - panel_width, 405, 
            panel_width - 40, 45,
            "Use Bitboards", 
            self.toggle_bitboards
        )
        
        # Use AlphaZero button
        self.alphazero_button = Button(
            SCREEN_WIDTH - panel_width, 460,
            panel_width - 40, 45,
            "Use AlphaZero",
            self.toggle_alphazero
        )

        # New game button
        self.new_game_button = Button(
            SCREEN_WIDTH - panel_width, 515,
            panel_width - 40, 50,
            "New Game", 
            self.new_game
        )
        
        # Undo move button
        self.undo_button = Button(
            SCREEN_WIDTH - panel_width, 575,
            panel_width - 40, 50,
            "Undo Move", 
            self.undo_move
        )
        
        # Add components to panel
        self.status_panel.add_component(self.status_label)
        self.status_panel.add_component(self.turn_label)
        self.status_panel.add_component(self.color_label)
        self.status_panel.add_component(self.white_button)
        self.status_panel.add_component(self.black_button)
        self.status_panel.add_component(self.difficulty_label)
        self.status_panel.add_component(self.difficulty_dropdown)
        self.status_panel.add_component(self.algorithm_label)
        self.status_panel.add_component(self.nn_button)
        self.status_panel.add_component(self.bitboard_button)
        self.status_panel.add_component(self.alphazero_button)
        self.status_panel.add_component(self.new_game_button)
        self.status_panel.add_component(self.undo_button)
        
        # Message box for game over (initially not visible)
        self.message_box = None
    
    def _load_sounds(self):
        """Load sound effects from assets directory."""
        try:
            # Initialize the mixer
            pygame.mixer.init()
            
            # Load move sound
            move_sound_path = os.path.join("assets", "audio", "Move.mp3")
            self.move_sound = pygame.mixer.Sound(move_sound_path)
            self.move_sound.set_volume(0.4)
            
            # Load capture sound
            capture_sound_path = os.path.join("assets", "audio", "Capture.mp3")
            self.capture_sound = pygame.mixer.Sound(capture_sound_path)
            self.capture_sound.set_volume(0.4)
            
            print("Successfully loaded sound effects")
        except Exception as e:
            print(f"Error loading sound effects: {e}")
    
    def _play_move_sound(self, is_capture=False):
        """Play the appropriate move sound."""
        if is_capture and self.capture_sound:
            self.capture_sound.play()
        elif self.move_sound:
            self.move_sound.play()
    
    def on_difficulty_changed(self, difficulty_text):
        """Handle difficulty dropdown selection."""
        if "Easy" in difficulty_text:
            self.ai.set_difficulty(2)
        elif "Medium" in difficulty_text:
            self.ai.set_difficulty(3)
        elif "Hard" in difficulty_text:
            self.ai.set_difficulty(4)
        elif "Expert" in difficulty_text:
            self.ai.set_difficulty(5)
    
    def toggle_neural_network(self):
        """Toggle neural network usage."""
        currently_using_nn = self.ai.use_neural_network
        self.ai.toggle_neural_network(not currently_using_nn)
        
        # Update button text
        self.nn_button.text = "Traditional Evaluation" if self.ai.use_neural_network else "Use Neural Network"
        
        # If neural network is enabled, disable bitboards
        if self.ai.use_neural_network:
            self.bitboard_button.text = "Use Bitboards"
    
    def toggle_bitboards(self):
        """Toggle bitboard usage."""
        currently_using_bb = self.ai.use_bitboards
        self.ai.toggle_bitboards(not currently_using_bb)
        
        # Update button text
        self.bitboard_button.text = "Traditional Search" if self.ai.use_bitboards else "Use Bitboards"
        
        # If bitboards are enabled, disable neural network and AlphaZero
        if self.ai.use_bitboards:
            self.nn_button.text = "Use Neural Network"
            self.alphazero_button.text = "Use AlphaZero"

    def toggle_alphazero(self):
        """Toggle AlphaZero MCTS usage."""
        currently_using_az = self.ai.use_alphazero
        self.ai.toggle_alphazero(not currently_using_az)

        # Update button text
        self.alphazero_button.text = "Traditional Search" if self.ai.use_alphazero else "Use AlphaZero"

        # If AlphaZero is enabled, disable other methods
        if self.ai.use_alphazero:
            self.nn_button.text = "Use Neural Network"
            self.bitboard_button.text = "Use Bitboards"

    def set_player_color(self, color):
        """Set the player's color (WHITE or BLACK)."""
        # Immer ein neues Spiel starten, wenn die Farbe gewechselt wird
        self.player_color = color
        # Highlight the selected button
        if color == WHITE:
            self.white_button.bg_color = (150, 200, 150)  # Green highlight
            self.black_button.bg_color = None  # Default color
        else:
            self.white_button.bg_color = None  # Default color
            self.black_button.bg_color = (150, 200, 150)  # Green highlight
        self.new_game()
    
    def new_game(self):
        """Start a new game."""
        self.board = Board()
        self.game = ChessGame()
        self.game.player_color = self.player_color  # Spielerfarbe übertragen
        self.ai.set_board(self.game.board)
        self.board_renderer = BoardRenderer(self.screen, self.game, SQUARE_SIZE)
        self.input_handler = InputHandler(self.game, self.board_renderer)
        self.input_handler.set_on_move_made(self.on_player_move_made)
        self.game.input_handler = self.input_handler  # Input-Handler verknüpfen
        
        # Create promotion menu
        self.promotion_menu = PromotionMenu(
            self.screen,
            self.board_renderer.piece_images,
            True,
            SQUARE_SIZE
        )
        self.input_handler.set_promotion_menu(self.promotion_menu)
        
        # Update status
        self.status_label.set_text("Game in progress")
        self.turn_label.set_text("White to move")
        
        # Hide game over message box if visible
        if self.message_box:
            self.message_box.visible = False
            
        self.game_over = False
            
        # If player is black, make AI move first
        if self.player_color == BLACK:
            self.ai_thinking = True
            threading.Thread(target=self.ai_move, daemon=True).start()
    
    def undo_move(self):
        """Undo the last two moves (player and AI)."""
        # Undo AI move
        self.game.undo_move()
        # Undo player move
        self.game.undo_move()

        # Sync the board reference
        self.board = self.game.board
        self.board_renderer.board = self.game.board

        # Update turn indicator
        self.turn_label.set_text("White to move" if self.game.board.side_to_move == 0 else "Black to move")

        # Nach jedem Undo: Spielstatus immer zurücksetzen
        self.game_over = False
        if self.message_box:
            self.message_box.visible = False
        self.status_label.set_text("Game in progress")

        # Falls nach Undo die AI am Zug ist, sofort AI-Zug starten
        ai_color = 1 if self.player_color == 0 else 0
        if self.game.board.side_to_move == ai_color:
            self.ai_thinking = True
            threading.Thread(target=self.ai_move, daemon=True).start()
    
    def on_player_move_made(self):
        """Called when the player makes a move."""
        # Play the move sound (check if it was a capture by looking at the last move)
        last_move_details = self.game.board.move_history[-1] if self.game.board.move_history else None
        is_capture = False
        if last_move_details:
            is_capture = last_move_details.get('captured_piece', 0) != 0
        self._play_move_sound(is_capture)

        # Update board renderer
        self.board_renderer.board = self.game.board
        
        # Set last move for highlighting
        if last_move_details:
            move = last_move_details.get('move')
            if move:
                self.board_renderer.set_last_move(move)

        # Update turn indicator
        self.turn_label.set_text("Black to move" if self.game.board.side_to_move == BLACK else "White to move")

        # Check for game over
        if self.game.is_game_over():
            self.show_game_over_message()
        ai_color = BLACK if self.player_color == WHITE else WHITE
        if self.game.board.side_to_move == ai_color and not self.ai_thinking:
            self.ai_thinking = True
            threading.Thread(target=self.ai_move, daemon=True).start()

    def ai_move(self):
        """Make AI move in a separate thread."""
        try:
            # Block AI move if game is over
            if self.game.is_game_over():
                self.ai_thinking = False
                return
            # Add a small delay for better UX
            time.sleep(0.5)
            ai_color = BLACK if self.player_color == WHITE else WHITE
            # Nur wenn die KI am Zug ist
            if (self.player_color == WHITE and self.game.board.side_to_move == BLACK) or \
               (self.player_color == BLACK and self.game.board.side_to_move == WHITE):
                # Update AI mit aktuellem Board
                self.ai.set_board(self.game.board)
                move = self.ai.get_move()
                if move:
                    # Prüfe, ob es eine Capture ist
                    from_sq, to_sq = move[0], move[1]
                    captured_piece = self.game.board.get_piece(to_sq)
                    is_capture = captured_piece != 0
                    self.game.make_move(*move)
                    self._play_move_sound(is_capture)
                    self.board_renderer.board = self.game.board
                    # Set last move for highlighting
                    self.board_renderer.set_last_move(move)
                    self.turn_label.set_text("White to move" if self.game.board.side_to_move == WHITE else "Black to move")
                    if self.game.is_game_over():
                        self.show_game_over_message()
                else:
                    print(f"Error: AI returned no move!")
            else:
                print(f"Warning: Not AI's turn. Current side: {self.game.board.side_to_move}, AI color: {ai_color}")
        finally:
            self.ai_thinking = False

    def show_game_over_message(self):
        game_state = self.game.get_game_state()
        # Prüfe, ob das Remis durch Threefold Repetition kam
        repetition_draw = False
        if game_state == "draw":
            # Zugriff auf die Methode im Game-Objekt
            if hasattr(self.game, '_is_threefold_repetition') and self.game._is_threefold_repetition():
                repetition_draw = True
        if repetition_draw:
            message = "Game over! Draw by threefold repetition."
        else:
            message = f"Game over! {game_state.capitalize()}."
        self.status_label.set_text(message)
        self.message_box = MessageBox(SCREEN_WIDTH, SCREEN_HEIGHT, message)
        self.game_over = True

    def run(self):
        previous_board_state = None
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                # Always allow New Game and Undo Move, even after game over
                handled = False
                if self.status_panel:
                    handled = self.status_panel.handle_event(event)
                # If game is over, only allow message box, new game, and undo
                if self.game_over:
                    if self.message_box and self.message_box.visible:
                        self.message_box.handle_event(event)
                    # Don't process input handler if game is over
                    continue
                # Normal input handling
                if self.message_box and self.message_box.visible:
                    self.message_box.handle_event(event)
                elif not self.ai_thinking:
                    if not handled:
                        self.input_handler.handle_event(event)
                else:
                    # Allow mouse motion events during AI thinking for smooth drag-and-drop
                    if event.type == pygame.MOUSEMOTION:
                        self.input_handler.handle_event(event)
            self.screen.fill(BG_COLOR)
            if self.ai_thinking:
                if previous_board_state is None:
                    previous_board_state = self.game.board.get_copy()
                original_board = self.board_renderer.board
                self.board_renderer.board = previous_board_state
                self.board_renderer.draw()
                self.board_renderer.board = original_board
            else:
                previous_board_state = None
                self.board_renderer.draw()
            self.status_panel.draw(self.screen)
            if self.ai_thinking:
                font = pygame.font.SysFont('Arial', 24)
                text = font.render("AI is thinking...", True, (255, 255, 255))
                self.screen.blit(text, (BOARD_SIZE // 2 - 80, 10))
            if self.message_box and self.message_box.visible:
                self.message_box.draw(self.screen)

            # Draw promotion menu (must be last to be on top)
            if self.promotion_menu and self.promotion_menu.is_shown():
                self.promotion_menu.draw()

            pygame.display.flip()
            self.clock.tick(60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chess Engine with AI")
    parser.add_argument("--model", type=str, default="models/chess_model.pth", help="Path to the AI model file (default: models/chess_model.pth)")
    parser.add_argument("--num-res-blocks", type=int, default=4, help="Number of residual blocks for AlphaZero")
    parser.add_argument("--num-filters", type=int, default=64, help="Number of filters for AlphaZero")
    parser.add_argument("--fen", type=str, default=None, help="FEN notation to load a specific position (default: standard starting position)")
    args = parser.parse_args()
    app = ChessApplication(model_path=args.model, num_res_blocks=args.num_res_blocks, num_filters=args.num_filters, fen=args.fen)
    app.run()
