
"""
Perft (Performance Test) - Validate chess move generation.

Perft counts the number of leaf nodes at a given depth in the game tree.
This is used to verify that move generation is correct.

Bekannte Testpositionen aus dem Chess Programming Wiki:
- Position 1: Startposition
- Position 2: Kiwipete (Rochade, En Passant, Promotions)
- Position 3: Endspiel mit En Passant
- Position 4: Komplexe Position mit Promotions
- Position 5: Discovered Checks und Pins (TalkChess Bug-Finder)
- Position 6: Mittelspieltaktik
"""
import argparse
import chess
import time

from src.core.game import ChessGame



PERFT_TEST_POSITIONS = {
    "Position 1 (Start)": {
        "fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        "expected": {1: 20, 2: 400, 3: 8902, 4: 197281, 5: 4865609}
    },
    "Position 2 (Kiwipete)": {
        "fen": "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
        "expected": {1: 48, 2: 2039, 3: 97862, 4: 4085603}
    },
    "Position 3 (Endgame)": {
        "fen": "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",
        "expected": {1: 14, 2: 191, 3: 2812, 4: 43238, 5: 674624}
    },
    "Position 4 (Promotions)": {
        "fen": "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1",
        "expected": {1: 6, 2: 264, 3: 9467, 4: 422333}
    },
    "Position 5 (Discovered Checks, Pins - TalkChess Bug Finder)": {
        "fen": "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8",
        "expected": {1: 44, 2: 1486, 3: 62379, 4: 2103487, 5: 89941194}
    },
    "Position 6 (Middlegame)": {
        "fen": "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10",
        "expected": {1: 46, 2: 2079, 3: 89890, 4: 3894594}
    },
    "En Passant Pin Test": {
        "fen": "8/8/8/8/k2Pp2Q/8/8/3K4 b - d3 0 1",
        "expected": {1: 6, 2: 136, 3: 863}  # Corrected values from python-chess
    },
    "Castling Rook Captured": {
        "fen": "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
        "expected": {1: 26, 2: 568, 3: 13744, 4: 314346}
    }
}


def perft(game: ChessGame, depth: int) -> int:
    """
    Count number of positions at given depth.
    
    Args:
        game: ChessGame instance
        depth: Search depth
        
    Returns:
        Number of leaf nodes at depth
    """
    if depth == 0:
        return 1
    
    nodes = 0
    legal_moves = game.get_legal_moves()
    
    for move in legal_moves:
        # Make move - handle both 2-tuple and 3-tuple (promotion) moves
        if len(move) == 3:
            from_sq, to_sq, promo = move
            game.make_move(from_sq, to_sq, promo)
        else:
            from_sq, to_sq = move
            game.make_move(from_sq, to_sq)
        
        # Recursively count positions
        nodes += perft(game, depth - 1)
        
        # Undo move
        game.undo_move()
    
    return nodes


def perft_divide(game: ChessGame, depth: int):
    """
    Perft with per-move breakdown for debugging.
    Shows how many positions arise from each move.
    
    Args:
        game: ChessGame instance
        depth: Search depth
    """
    print(f"\nPerft Divide (Depth {depth}):")
    print("-" * 50)
    
    total_nodes = 0
    legal_moves = game.get_legal_moves()
    move_results = []
    
    for move in legal_moves:
        # Unpack move - handle both 2-tuple and 3-tuple (promotion) moves
        if len(move) == 3:
            from_sq, to_sq, promo = move
            game.make_move(from_sq, to_sq, promo)
            promo_char = {5: 'q', 4: 'r', 3: 'b', 2: 'n'}.get(promo, '')
        else:
            from_sq, to_sq = move
            game.make_move(from_sq, to_sq)
            promo_char = ''
        
        # Count positions from this move
        nodes = perft(game, depth - 1)
        total_nodes += nodes
        
        # Undo move
        game.undo_move()
        
        # Store result
        from_str = chr(ord('a') + from_sq[1]) + str(from_sq[0] + 1)
        to_str = chr(ord('a') + to_sq[1]) + str(to_sq[0] + 1)
        move_str = f"{from_str}{to_str}{promo_char}"
        move_results.append((move_str, nodes))
    
    # Sort by move name for easier comparison with Stockfish
    move_results.sort(key=lambda x: x[0])
    
    for move_str, nodes in move_results:
        print(f"{move_str}: {nodes:,}")
    
    print("-" * 50)
    print(f"Total: {total_nodes:,}")
    print(f"Moves: {len(legal_moves)}")
    
    return total_nodes


def run_all_perft_tests(max_depth: int = 3):
    """
    Run all known perft test positions.
    
    Args:
        max_depth: Maximum depth to test for each position
    """
    print("=" * 70)
    print("PERFT TEST SUITE - Chess Move Generation Validation")
    print("=" * 70)
    print("Testing all known positions from Chess Programming Wiki...")
    print(f"Max depth: {max_depth}")
    print()
    
    all_passed = True
    total_tests = 0
    passed_tests = 0
    
    for name, data in PERFT_TEST_POSITIONS.items():
        fen = data["fen"]
        expected = data["expected"]
        
        print(f"\n{'='*70}")
        print(f" {name}")
        print(f"{'='*70}")
        print(f"FEN: {fen}")
        
        try:
            game = ChessGame(fen=fen)
        except Exception as e:
            print(f" ERROR loading position: {e}")
            all_passed = False
            continue
        
        for depth in range(1, max_depth + 1):
            if depth not in expected:
                continue
            
            total_tests += 1
            expected_nodes = expected[depth]
            
            start_time = time.time()
            result = perft(game, depth)
            elapsed = time.time() - start_time
            
            status = "-> PASS" if result == expected_nodes else "-> FAIL"
            
            if result == expected_nodes:
                passed_tests += 1
            else:
                all_passed = False
            
            speed = result / elapsed if elapsed > 0 else 0
            print(f"  Depth {depth}: {result:>12,} nodes (expected: {expected_nodes:>12,}) "
                  f"[{elapsed:.3f}s, {speed:,.0f} n/s] {status}")
            
            if result != expected_nodes:
                diff = result - expected_nodes
                print(f"             Difference: {diff:+,} nodes")
    
    print("\n" + "=" * 70)
    print(f"SUMMARY: {passed_tests}/{total_tests} tests passed")
    print("=" * 70)
    
    if all_passed:
        print(" ALL TESTS PASSED!")
        print("Move generation appears to be correct.")
    else:
        print(" SOME TESTS FAILED!")
        print("There are issues with move generation.")
        print("\nTip: Use --divide to see per-move breakdown and compare with Stockfish:")
        print("  python test_perft.py --fen \"<FEN>\" --divide 2")
    
    return all_passed


def run_single_position_test(fen: str, max_depth: int = 4):
    """
    Run perft on a single position.
    
    Args:
        fen: FEN string of position
        max_depth: Maximum depth to test
    """
    print(f"\nTesting position: {fen}")
    print(f"Max depth: {max_depth}")
    
    # Check if this is a known position
    known_expected = None
    for name, data in PERFT_TEST_POSITIONS.items():
        if data["fen"] == fen:
            known_expected = data["expected"]
            print(f"Known position: {name}")
            break
    
    try:
        game = ChessGame(fen=fen)
    except Exception as e:
        print(f" ERROR loading position: {e}")
        return
    
    print(f"\nLegal moves: {len(game.get_legal_moves())}")
    
    for depth in range(1, max_depth + 1):
        start_time = time.time()
        result = perft(game, depth)
        elapsed = time.time() - start_time
        
        speed = result / elapsed if elapsed > 0 else 0
        
        expected_str = ""
        if known_expected and depth in known_expected:
            exp = known_expected[depth]
            status = "✓" if result == exp else "✗"
            expected_str = f" (expected: {exp:,}) {status}"
        
        print(f"Depth {depth}: {result:>12,} nodes [{elapsed:.3f}s, {speed:,.0f} n/s]{expected_str}")


def compare_with_stockfish(fen: str, depth: int = 2):
    """
    Show divide output in a format that can be compared with Stockfish.
    
    Run in Stockfish:
      position fen <FEN>
      go perft <depth>
    
    Args:
        fen: FEN string of position
        depth: Search depth
    """
    print(f"\n{'='*70}")
    print("COMPARE WITH STOCKFISH")
    print("=" * 70)
    print(f"FEN: {fen}")
    print(f"\nTo compare, run in Stockfish:")
    print(f"  position fen {fen}")
    print(f"  go perft {depth}")
    print()
    
    try:
        game = ChessGame(fen=fen)
    except Exception as e:
        print(f" ERROR loading position: {e}")
        return
    
    perft_divide(game, depth)


if __name__ == "__main__":
    
    
    parser = argparse.ArgumentParser(
        description="Perft test for chess move generation validation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python test_perft.py                    # Run all test positions (depth 3)
  python test_perft.py --depth 4          # Run all tests up to depth 4
  python test_perft.py --fen "..." --depth 3  # Test specific position
  python test_perft.py --fen "..." --divide 2 # Show per-move breakdown
  python test_perft.py --position 5       # Test only Position 5
        """
    )
    parser.add_argument(
        "--depth", 
        type=int, 
        default=3,
        help="Maximum depth to test (default: 3, warning: 4+ can be slow)"
    )
    parser.add_argument(
        "--divide",
        type=int,
        default=0,
        help="Show per-move breakdown at given depth (for debugging)"
    )
    parser.add_argument(
        "--fen",
        type=str,
        default=None,
        help="Test specific FEN position"
    )
    parser.add_argument(
        "--position",
        type=int,
        default=0,
        help="Test only a specific position number (1-8)"
    )
    
    args = parser.parse_args()
    
    if args.fen:
        if args.divide > 0:
            compare_with_stockfish(args.fen, args.divide)
        else:
            run_single_position_test(args.fen, args.depth)
    elif args.position > 0:
        # Test specific position by number
        positions = list(PERFT_TEST_POSITIONS.items())
        if 1 <= args.position <= len(positions):
            name, data = positions[args.position - 1]
            print(f"Testing {name}...")
            if args.divide > 0:
                compare_with_stockfish(data["fen"], args.divide)
            else:
                run_single_position_test(data["fen"], args.depth)
        else:
            print(f"Invalid position number. Valid: 1-{len(positions)}")
    else:
        # Run all tests
        run_all_perft_tests(args.depth)

