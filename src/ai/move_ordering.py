"""
Move Ordering - Order moves for better alpha-beta pruning

Move ordering is crucial for efficient alpha-beta search.
Good move ordering leads to better pruning and faster search.

Ordering heuristics:
1. Hash/PV move (from transposition table)
2. Winning captures (MVV-LVA: Most Valuable Victim - Least Valuable Attacker)
3. Killer moves (non-captures that caused beta cutoffs)
4. History heuristic (moves that historically caused cutoffs)
5. Other moves
"""

from typing import List, Tuple, Dict
from src.core.board import Board, PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING, EMPTY


class MoveOrderer:
    """
    Orders moves for better alpha-beta pruning efficiency.
    """

    def __init__(self):
        # Killer moves: non-capture moves that caused beta cutoffs
        # killer_moves[depth] = [move1, move2]
        self.killer_moves: Dict[int, List[Tuple]] = {}

        # History heuristic: tracks how often moves cause cutoffs
        # history[from_square][to_square] = score
        self.history = [[0 for _ in range(64)] for _ in range(64)]

        # Piece values for MVV-LVA (Most Valuable Victim - Least Valuable Attacker)
        self.piece_values = {
            EMPTY: 0,
            PAWN: 100,
            KNIGHT: 320,
            BISHOP: 330,
            ROOK: 500,
            QUEEN: 900,
            KING: 20000
        }

    def order_moves(self, board: Board, moves: List[Tuple],
                    depth: int = 0, pv_move: Tuple = None) -> List[Tuple]:
        """
        Order moves from most to least promising.

        Args:
            board: Current board position
            moves: List of legal moves to order
            depth: Current search depth
            pv_move: Principal variation move (from transposition table)

        Returns:
            Ordered list of moves
        """
        if not moves:
            return []

        # Score each move
        scored_moves = []
        for move in moves:
            score = self._score_move(board, move, depth, pv_move)
            scored_moves.append((score, move))

        # Sort by score (descending)
        scored_moves.sort(key=lambda x: x[0], reverse=True)

        # Return just the moves
        return [move for _, move in scored_moves]

    def _score_move(self, board: Board, move: Tuple,
                    depth: int, pv_move: Tuple = None) -> int:
        """
        Score a single move for ordering.
        Higher scores = better moves (searched first).
        """
        from_square, to_square = move
        from_rank, from_file = from_square
        to_rank, to_file = to_square

        # PV move gets highest priority
        if pv_move and move == pv_move:
            return 10000000

        # Convert to Python int to avoid numpy int8 overflow
        moving_piece = int(abs(board.squares[from_rank][from_file]))
        captured_piece = int(abs(board.squares[to_rank][to_file]))

        # Captures
        if captured_piece != EMPTY:
            # MVV-LVA: prioritize capturing valuable pieces with less valuable pieces
            victim_value = self.piece_values.get(captured_piece, 0)
            attacker_value = self.piece_values.get(moving_piece, 0)

            # Score: victim value - (attacker value / 100)
            # This means: Queen captures are prioritized, but QxP > PxQ
            return 1000000 + victim_value * 100 - attacker_value

        # Promotions (non-capture)
        if moving_piece == PAWN and (to_rank == 7 or to_rank == 0):
            return 900000  # Almost as good as a queen capture

        # Killer moves
        if depth in self.killer_moves:
            if move in self.killer_moves[depth]:
                killer_index = self.killer_moves[depth].index(move)
                return 800000 - killer_index * 1000

        # History heuristic
        from_index = from_rank * 8 + from_file
        to_index = to_rank * 8 + to_file
        history_score = self.history[from_index][to_index]

        return history_score

    def update_killer(self, move: Tuple, depth: int):
        """
        Update killer move heuristic.
        Stores non-capture moves that caused beta cutoffs.
        """
        # Keep only 2 killer moves per depth
        if depth not in self.killer_moves:
            self.killer_moves[depth] = []

        # Don't add duplicates
        if move in self.killer_moves[depth]:
            return

        # Add to front, remove oldest if we have too many
        self.killer_moves[depth].insert(0, move)
        if len(self.killer_moves[depth]) > 2:
            self.killer_moves[depth].pop()

    def update_history(self, move: Tuple, depth: int):
        """
        Update history heuristic.
        Increase score for moves that caused cutoffs.
        """
        from_square, to_square = move
        from_rank, from_file = from_square
        to_rank, to_file = to_square

        from_index = from_rank * 8 + from_file
        to_index = to_rank * 8 + to_file

        # Increase history score (depth^2 bonus for deeper cutoffs)
        self.history[from_index][to_index] += depth * depth

    def reset(self):
        """Reset all heuristics."""
        self.killer_moves = {}
        self.history = [[0 for _ in range(64)] for _ in range(64)]

