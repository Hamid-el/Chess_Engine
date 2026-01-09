import time
from typing import Tuple, Optional, List
import torch
import torch.nn as nn
import torch.nn.functional as F

from src.core.board import Board
from src.core.move_generator import MoveGenerator
from src.ai.evaluation import Evaluator

class AlphaBetaSearch:
    """Alpha-beta pruning search algorithm for finding the best move."""
    
    def __init__(self, board: Board, evaluator: Evaluator):
        self.board = board
        self.evaluator = evaluator
        self.move_generator = MoveGenerator(board)
        self.transposition_table = {}  # For storing previously evaluated positions
        self.nodes_searched = 0
        self.start_time = 0
        self.time_limit = 0  # Time limit in seconds

    def update_board(self, board: Board):
        """Update the board reference without recreating the search engine."""
        self.board = board
        self.move_generator = MoveGenerator(board)
        # Keep transposition table for now - could be cleared if needed

    def search(self, depth: int, time_limit: float = 5.0) -> Optional[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """
        Search for the best move using alpha-beta pruning.
        Returns the best move as (from_square, to_square) or None if no moves available.
        """
        self.nodes_searched = 0
        self.start_time = time.time()
        self.time_limit = time_limit
        
        # Initialize alpha and beta values for alpha-beta pruning
        alpha = float('-inf')
        beta = float('inf')
        
        best_move = None
        best_value = float('-inf')
        
        # Get all legal moves
        legal_moves = self.move_generator.get_legal_moves()
        
        # If there are no legal moves, return None
        if not legal_moves:
            return None
        
        # ORDER MOVES: Better moves first for alpha-beta pruning
        legal_moves = self._order_moves(legal_moves)

        # Try each move and select the best one
        for move in legal_moves:
            # Make the move
            self.board.make_move(move)

            # Check for repetition - heavily penalize repeating moves
            repetition_penalty = 0
            if self._is_repetition():
                repetition_penalty = -5000  # Strong penalty for repetition

            # Check for stalemate after this move
            is_stalemate = False
            if self.board.is_game_over() and hasattr(self.board, 'game_state'):
                if getattr(self.board, 'game_state', None) == 'stalemate':
                    is_stalemate = True
            # Alternative fallback: check if keine legalen Züge und König nicht im Schach
            elif self.board.is_game_over():
                from src.core.move_generator import MoveGenerator
                move_gen = MoveGenerator(self.board)
                if not move_gen.get_legal_moves():
                    if not move_gen.is_king_in_check(self.board.side_to_move):
                        is_stalemate = True

            # Search the resulting position
            if is_stalemate:
                value = -10000  # Strong penalty for stalemate
            else:
                value = -self._alpha_beta(depth - 1, -beta, -alpha, False) + repetition_penalty

            # Undo the move
            self.board.undo_move()
            # Update best move if necessary
            if value > best_value:
                best_value = value
                best_move = move
            # Update alpha
            alpha = max(alpha, value)
            # Check if time limit is exceeded
            if time.time() - self.start_time > self.time_limit:
                break
        print(f"Nodes searched: {self.nodes_searched}, Best value: {best_value}")
        return best_move
    
    def _alpha_beta(self, depth: int, alpha: float, beta: float, is_maximizing: bool) -> float:
        """
        Alpha-beta pruning search algorithm.
        Returns the evaluation of the position.
        """
        self.nodes_searched += 1
        
        # Check if time limit is exceeded
        if self.nodes_searched % 1000 == 0 and time.time() - self.start_time > self.time_limit:
            return 0
        
        # Check for draw or checkmate
        if self.board.is_game_over():
            # Adjust for distance to checkmate
            if self._is_checkmate():
                return -100000 if is_maximizing else 100000
            return 0  # Draw
        
        # Reached maximum depth, evaluate position
        if depth == 0:
            return self.evaluator.evaluate(self.board)
        
        # Generate moves
        legal_moves = self.move_generator.get_legal_moves()
        
        # Sort moves (move ordering for better pruning)
        # In a full implementation, capture moves would be tried first
        
        if is_maximizing:
            max_eval = float('-inf')
            for move in legal_moves:
                self.board.make_move(move)
                eval = self._alpha_beta(depth - 1, alpha, beta, False)
                self.board.undo_move()
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha:
                    break  # Beta cutoff
            return max_eval
        else:
            min_eval = float('inf')
            for move in legal_moves:
                self.board.make_move(move)
                eval = self._alpha_beta(depth - 1, alpha, beta, True)
                self.board.undo_move()
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha:
                    break  # Alpha cutoff
            return min_eval
    
    def _order_moves(self, moves: List[Tuple[Tuple[int, int], Tuple[int, int]]]) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Order moves to improve alpha-beta pruning efficiency."""
        def move_priority(move):
            from_square, to_square = move
            from_rank, from_file = from_square
            to_rank, to_file = to_square

            priority = 0

            # Captures are good
            target_piece = self.board.squares[to_rank][to_file]
            if target_piece != 0:
                # MVV-LVA: Most Valuable Victim - Least Valuable Attacker
                # Convert to Python int to avoid numpy int8 overflow
                moving_piece = int(abs(self.board.squares[from_rank][from_file]))
                target_value = int(abs(target_piece))
                priority += 10000 + target_value * 100 - moving_piece

            # Moving to center is generally good
            center_distance = abs(to_rank - 3.5) + abs(to_file - 3.5)
            priority -= int(center_distance * 10)

            # Penalize moving pieces backwards
            if self.board.side_to_move == 0:  # White
                if to_rank < from_rank:
                    priority -= 50
            else:  # Black
                if to_rank > from_rank:
                    priority -= 50

            return -priority  # Negative for descending sort

        return sorted(moves, key=move_priority)

    def _is_repetition(self) -> bool:
        """Check if the current position is a repetition of a previous position."""
        if len(self.board.move_history) < 4:
            return False

        # Simple check: if the last move undoes the previous move
        if len(self.board.move_history) >= 2:
            last_move = self.board.move_history[-1]['move'] if isinstance(self.board.move_history[-1], dict) else self.board.move_history[-1]
            prev_move = self.board.move_history[-2]['move'] if isinstance(self.board.move_history[-2], dict) else self.board.move_history[-2]

            # Check if moves are inverses (A->B followed by B->A)
            if last_move[0] == prev_move[1] and last_move[1] == prev_move[0]:
                return True

        return False

    def _is_checkmate(self) -> bool:
        """Check if the current position is checkmate."""
        return len(self.move_generator.get_legal_moves()) == 0 and \
               self.move_generator.is_king_in_check(self.board.side_to_move)


class ChessConvNet(nn.Module):
    """
    Convolutional Neural Network for chess position evaluation.
    Based on the architecture from https://int8.io/chess-position-evaluation-with-convolutional-neural-networks-in-julia/
    """

    def __init__(self):
        super(ChessConvNet, self).__init__()

        # Input: 12 channels (6 piece types × 2 colors) × 8×8 board
        # This represents the board as a 3D tensor where each channel represents a piece type

        # Convolutional layers - extract spatial features
        self.conv1 = nn.Conv2d(12, 32, kernel_size=3, padding=1)  # 12 -> 32 channels, preserve 8x8
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)  # 32 -> 64 channels
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, padding=1) # 64 -> 128 channels

        # Batch normalization for stable training
        self.bn1 = nn.BatchNorm2d(32)
        self.bn2 = nn.BatchNorm2d(64)
        self.bn3 = nn.BatchNorm2d(128)

        # Dropout for regularization
        self.dropout1 = nn.Dropout2d(0.25)
        self.dropout2 = nn.Dropout2d(0.25)
        self.dropout3 = nn.Dropout2d(0.5)

        # Global average pooling instead of flattening to reduce parameters
        self.global_avg_pool = nn.AdaptiveAvgPool2d(1)

        # Fully connected layers for final evaluation
        self.fc1 = nn.Linear(128, 64)
        self.fc2 = nn.Linear(64, 32)
        self.fc3 = nn.Linear(32, 1)

        # Dropout for FC layers
        self.fc_dropout1 = nn.Dropout(0.5)
        self.fc_dropout2 = nn.Dropout(0.3)

    def forward(self, x):
        """
        Forward pass through the network.
        Input: (batch_size, 12, 8, 8) - board representation
        Output: (batch_size, 1) - position evaluation
        """
        # First convolutional block
        x = self.conv1(x)
        x = self.bn1(x)
        x = F.relu(x)
        x = self.dropout1(x)

        # Second convolutional block
        x = self.conv2(x)
        x = self.bn2(x)
        x = F.relu(x)
        x = self.dropout2(x)

        # Third convolutional block
        x = self.conv3(x)
        x = self.bn3(x)
        x = F.relu(x)
        x = self.dropout3(x)

        # Global average pooling
        x = self.global_avg_pool(x)
        x = x.view(x.size(0), -1)  # Flatten to (batch_size, 128)

        # Fully connected layers
        x = self.fc1(x)
        x = F.relu(x)
        x = self.fc_dropout1(x)

        x = self.fc2(x)
        x = F.relu(x)
        x = self.fc_dropout2(x)

        x = self.fc3(x)
        x = torch.tanh(x)  # Output between -1 and 1

        # Scale to chess evaluation range (-1000 to 1000)
        x = x * 1000

        return x


# Keep the old network as fallback
class NeuralNetwork(nn.Module):
    """Legacy neural network for position evaluation (kept for compatibility)."""

    def __init__(self):
        super(NeuralNetwork, self).__init__()
        
        # Input layer: 12 piece types * 64 squares = 768 inputs (one-hot encoded)
        # 6 piece types for each color (pawn, knight, bishop, rook, queen, king)
        
        # Hidden layers
        self.fc1 = nn.Linear(768, 512)
        self.fc2 = nn.Linear(512, 256)
        self.fc3 = nn.Linear(256, 128)
        self.fc4 = nn.Linear(128, 64)
        
        # Output layer: 1 for position evaluation
        self.output = nn.Linear(64, 1)
        
    def forward(self, x):
        """Forward pass."""
        x = F.relu(self.fc1(x))
        x = F.relu(self.fc2(x))
        x = F.relu(self.fc3(x))
        x = F.relu(self.fc4(x))
        x = torch.tanh(self.output(x))  # Output between -1 and 1
        
        # Scale to a reasonable evaluation range (-1000 to 1000)
        x = x * 1000
        
        return x


class NeuralNetworkSearch:
    """Search algorithm that uses a neural network for position evaluation."""
    
    def __init__(self, board: Board):
        self.board = board
        self.move_generator = MoveGenerator(board)
        self.model = NeuralNetwork()
        self.model_loaded = False

        # Don't try to load a model automatically - only when explicitly requested
        # self.model will use random weights initially, which is fine for testing
        print("Neural Network initialized (using random weights - no trained model loaded)")

    def load_model(self, model_path: str):
        """Load a pre-trained model from file."""
        try:
            self.model.load_state_dict(torch.load(model_path))
            self.model.eval()
            self.model_loaded = True
            print(f"Successfully loaded neural network model from {model_path}")
            return True
        except Exception as e:
            print(f"Could not load neural network model: {e}")
            return False

    def update_board(self, board: Board):
        """Update the board reference without recreating the search engine."""
        self.board = board
        self.move_generator = MoveGenerator(board)

    def search(self, depth: int, time_limit: float = 5.0) -> Optional[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Search for the best move using the neural network."""
        # If no trained model is loaded, fall back to simple material counting
        if not self.model_loaded:
            return self._search_with_simple_evaluation(depth)

        # Use neural network evaluation
        best_move = None
        best_value = float('-inf')
        
        # Get all legal moves
        legal_moves = self.move_generator.get_legal_moves()
        
        # If there are no legal moves, return None
        if not legal_moves:
            return None
        
        # Try each move and select the best one
        for move in legal_moves:
            # Make the move
            self.board.make_move(move)
            
            # Evaluate the position with minimax using the neural network
            value = -self._minimax(depth - 1, False)
            
            # Undo the move
            self.board.undo_move()
            
            # Update best move if necessary
            if value > best_value:
                best_value = value
                best_move = move
        
        return best_move
    
    def _search_with_simple_evaluation(self, depth: int) -> Optional[Tuple[Tuple[int, int], Tuple[int, int]]]:
        """Fallback search using simple material evaluation when no NN model is loaded."""
        best_move = None
        best_value = float('-inf')

        # Get all legal moves
        legal_moves = self.move_generator.get_legal_moves()

        # If there are no legal moves, return None
        if not legal_moves:
            return None

        # Try each move and select the best one
        for move in legal_moves:
            # Make the move
            self.board.make_move(move)

            # Simple material evaluation
            value = -self._simple_evaluate()

            # Undo the move
            self.board.undo_move()

            # Update best move if necessary
            if value > best_value:
                best_value = value
                best_move = move

        return best_move

    def _simple_evaluate(self) -> float:
        """Simple material-based evaluation when no trained model is available."""
        piece_values = {1: 100, 2: 320, 3: 330, 4: 500, 5: 900, 6: 20000}  # pawn, knight, bishop, rook, queen, king

        score = 0
        for rank in range(8):
            for file in range(8):
                piece = self.board.squares[rank][file]
                if piece != 0:
                    piece_type = abs(piece)
                    score += piece_values.get(piece_type, 0) * (1 if piece > 0 else -1)

        # Return from current player's perspective
        return score if self.board.side_to_move == 0 else -score

    def _minimax(self, depth: int, is_maximizing: bool) -> float:
        """
        Minimax search algorithm using the neural network for evaluation.
        Returns the evaluation of the position.
        """
        # Check for draw or checkmate
        if self.board.is_game_over():
            # Adjust for distance to checkmate
            if self._is_checkmate():
                return -100000 if is_maximizing else 100000
            return 0  # Draw
        
        # Reached maximum depth, evaluate position using the neural network
        if depth == 0:
            return self._evaluate_with_nn()
        
        # Generate moves
        legal_moves = self.move_generator.get_legal_moves()
        
        if is_maximizing:
            max_eval = float('-inf')
            for move in legal_moves:
                self.board.make_move(move)
                eval = self._minimax(depth - 1, False)
                self.board.undo_move()
                max_eval = max(max_eval, eval)
            return max_eval
        else:
            min_eval = float('inf')
            for move in legal_moves:
                self.board.make_move(move)
                eval = self._minimax(depth - 1, True)
                self.board.undo_move()
                min_eval = min(min_eval, eval)
            return min_eval
    
    def _evaluate_with_nn(self) -> float:
        """Evaluate the position using the neural network."""
        # Convert board state to input tensor
        input_tensor = self._board_to_tensor()
        
        # Predict position evaluation
        with torch.no_grad():
            output = self.model(input_tensor)
        
        # Adjust for the side to move
        if self.board.side_to_move == 1:  # BLACK
            return -output.item()
        return output.item()
    
    def _board_to_tensor(self) -> torch.Tensor:
        """Convert board state to input tensor."""
        # Create a tensor of shape (1, 768) - 12 piece types on 64 squares
        input_tensor = torch.zeros(1, 768)
        
        # Fill the tensor with the board state
        for rank in range(8):
            for file in range(8):
                piece = self.board.squares[rank][file]
                if piece == 0:
                    continue
                
                # Calculate the index in the tensor
                piece_type = abs(piece) - 1  # 0-5 for piece types
                if piece < 0:
                    piece_type += 6  # 6-11 for black pieces
                
                # Set the corresponding position to 1
                index = piece_type * 64 + rank * 8 + file
                input_tensor[0, index] = 1
        
        return input_tensor
    
    def _is_checkmate(self) -> bool:
        """Check if the current position is checkmate."""
        return len(self.move_generator.get_legal_moves()) == 0 and \
               self.move_generator.is_king_in_check(self.board.side_to_move)
