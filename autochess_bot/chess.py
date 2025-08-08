"""Chess game logic using python-chess library."""
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import chess


class ChessBoard:
    """Represents a chess board with pieces using python-chess library."""

    def __init__(self) -> None:
        """Initialize a chess board in starting position."""
        self.board = chess.Board()
        self.move_history: List[str] = []

    def move_piece(self, move_str: str) -> Tuple[bool, str]:
        """Make a move using algebraic notation."""
        try:
            move = self.board.parse_san(move_str)
            # Check if move is legal
            if move in self.board.legal_moves:
                # Get detailed move description before making the move
                move_description = self._get_move_description(move, move_str)

                # Make the move
                self.board.push(move)
                self.move_history.append(move_str)
                return True, move_description
            else:
                return False, f"Illegal move: `{move_str}`"
        except ValueError:
            return False, f"Invalid move format: `{move_str}`"

    def _get_move_description(self, move: chess.Move, move_str: str) -> str:
        """Generate a detailed description of the move."""
        piece = self.board.piece_at(move.from_square)
        if not piece:
            return f"Move {move_str} played successfully"

        piece_names = {
            chess.PAWN: "pawn",
            chess.KNIGHT: "knight",
            chess.BISHOP: "bishop",
            chess.ROOK: "rook",
            chess.QUEEN: "queen",
            chess.KING: "king",
        }
        piece_name = piece_names.get(piece.piece_type, "piece")

        # Get piece color
        color = "White" if piece.color == chess.WHITE else "Black"
        colored_piece = f"{color} {piece_name}"

        to_square = chess.square_name(move.to_square)

        # Check if it's a capture
        captured_piece = self.board.piece_at(move.to_square)

        # Special moves
        if self.board.is_castling(move):
            return (
                f"{color} castles kingside (O-O)"
                if move.to_square > move.from_square
                else f"{color} castles queenside (O-O-O)"
            )

        if self.board.is_en_passant(move):
            return f"{colored_piece} captures en passant on `{to_square}`"

        # Promotion
        if move.promotion:
            promoted_piece = piece_names.get(move.promotion, "piece")
            if captured_piece:
                return (
                    f"{colored_piece} captures on `{to_square}` and promotes to "
                    f"{promoted_piece}"
                )
            else:
                return (
                    f"{colored_piece} advances to `{to_square}` and promotes to "
                    f"{promoted_piece}"
                )

        # Regular moves
        if captured_piece:
            captured_color = "White" if captured_piece.color == chess.WHITE else "Black"
            captured_name = piece_names.get(captured_piece.piece_type, "piece")
            return (
                f"{colored_piece} captures {captured_color} {captured_name} "
                f"on `{to_square}`"
            )
        else:
            return f"{colored_piece} moves to `{to_square}`"

    def get_board_image_url(self, size: int = 3) -> str:
        """Get Chess.com board image URL for this board state."""
        import time

        fen = self.board.fen().split(" ")[0]
        # Add timestamp to prevent Slack caching issues

        flip = "flip=true" if self.board.turn == chess.BLACK else ""
        timestamp = int(time.time())
        # Chess.com board API with customizable parameters
        base_url = "https://www.chess.com/dynboard"
        params = (
            f"?fen={fen}&board=green&piece=neo&size={size}"
            f"&coordinates=true&t={timestamp}&{flip}"
        )
        return f"{base_url}{params}"

    def get_game_status(self) -> str:
        """Get current game status (check, checkmate, stalemate, etc.)."""
        if self.board.is_checkmate():
            winner = "Black" if self.board.turn == chess.WHITE else "White"
            return f"Checkmate! {winner} wins!"
        elif self.board.is_stalemate():
            return "Stalemate! Game is a draw."
        elif self.board.is_insufficient_material():
            return "Draw by insufficient material."
        elif self.board.is_check():
            player = "White" if self.board.turn == chess.WHITE else "Black"
            return f"{player} is in check!"
        else:
            player = "White" if self.board.turn == chess.WHITE else "Black"
            return f"{player} to move."

    def get_legal_moves(self) -> List[str]:
        """Get all legal moves in algebraic notation."""
        return [self.board.san(move) for move in self.board.legal_moves]


class ChessGame:
    """Manages a chess game session."""

    def __init__(self, player_white: str, player_black: str):
        """Initialize a new chess game."""
        self.board = ChessBoard()
        self.player_white = player_white
        self.player_black = player_black
        self.game_id = f"{player_white}_vs_{player_black}"
        self.is_active = True
        self.thread_ts = None
        self.main_message_ts = None  # Store main message timestamp for updates
        self.channel_id = None  # Store channel ID for message updates

    def make_move(self, player: str, move: str) -> Tuple[bool, str]:
        """Make a move in the game."""
        # Check if it's the correct player's turn
        current_player = (
            self.player_white
            if self.board.board.turn == chess.WHITE
            else self.player_black
        )

        if player != current_player:
            expected = "White" if self.board.board.turn == chess.WHITE else "Black"
            return False, f"It's {expected}'s turn, not yours!"

        # Attempt to make the move
        success, message = self.board.move_piece(move)

        # Check if game ended
        if success and (
            self.board.board.is_checkmate()
            or self.board.board.is_stalemate()
            or self.board.board.is_insufficient_material()
        ):
            self.is_active = False

        return success, message

    def get_status(self) -> str:
        """Get current game status."""
        move_count = len(self.board.move_history)
        last_move = self.board.move_history[-1] if self.board.move_history else "None"
        game_status = self.board.get_game_status()

        return (
            f"Game: {self.player_white} (White) vs "
            f"{self.player_black} (Black) | "
            f"Moves: {move_count} | Last: `{last_move}` | {game_status}"
        )

    def get_board_display(self) -> str:
        """Get a display-friendly board representation with image URL."""
        board_image_url = self.board.get_board_image_url()
        return f"<{board_image_url}| View Board>\n"

    def get_current_player_info(self) -> Tuple[str, str]:
        """Get current player and their color."""
        import chess

        current_player = (
            self.player_white
            if self.board.board.turn == chess.WHITE
            else self.player_black
        )
        current_color = "White" if self.board.board.turn == chess.WHITE else "Black"
        return current_player, current_color


class GameManager:
    """Manages multiple chess games in memory."""

    def __init__(self) -> None:
        """Initialize the game manager with empty game storage."""
        self.active_games: Dict[str, ChessGame] = {}
        self.game_counter = 0

    def create_game(self, player_white: str, player_black: str) -> ChessGame:
        """Create a new chess game between two players."""
        self.game_counter += 1
        game_id = f"game_{self.game_counter}"

        # Create new game instance
        game = ChessGame(player_white, player_black)
        game.game_id = game_id

        # Store in active games dictionary
        self.active_games[game_id] = game
        return game

    def get_game(self, game_id: str) -> Optional[ChessGame]:
        """Retrieve a game by its ID."""
        return self.active_games.get(game_id)

    def make_move(self, game_id: str, player: str, move: str) -> Tuple[bool, str]:
        """Make a move in a specific game."""
        game = self.get_game(game_id)
        if not game:
            return False, f"Game {game_id} not found"

        # Verify player is part of this game
        if player not in [game.player_white, game.player_black]:
            return False, "You are not a player in this game"
        return game.make_move(player, move)

    def get_player_games(self, player: str) -> List[str]:
        """Get all active game IDs where the player is participating."""
        player_games = []
        for game_id, game in self.active_games.items():
            if player in [game.player_white, game.player_black] and game.is_active:
                player_games.append(game_id)
        return player_games


game_manager = GameManager()
