import os
from typing import Any
from typing import Dict

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from .chess import game_manager

load_dotenv()
app = App(
    token=os.environ.get("SLACK_BOT_TOKEN"),
    signing_secret=os.environ.get("SLACK_SIGNING_SECRET"),
)


@app.command("/autochess")
def handle_autochess_command(
    ack: Any, respond: Any, say: Any, command: Dict[str, Any]
) -> None:
    """Handle the /autochess slash command."""
    ack()

    text = command.get("text", "").strip()
    user = f'<@{command.get("user_name") or ""}>'

    if not text or text == "help":
        help_text = """
*Autochess Bot Commands:*
• `/autochess help` - Show this help message
• `/autochess challenge @user` - Challenge another player
• `/autochess move <game_id> <move>` - Make a move in a game
• `/autochess board <game_id>` - Show current board state
• `/autochess games` - List your active games
• `/autochess notation` - How to use algebraic notation
        """
        respond(help_text)

    elif text == "notation":
        respond(
            """
*Algebraic Notation:*
• Pieces: K=King | Q=Queen | R=Rook | B=Bishop | N=Knight | pawns (no letter)
• Rank names: 1-8 | File names: a-h
• Example moves:
• `e4` - Move the pawn from to e4
• `ed5` - Move the pawn in the e file to d5 (capture)
• `Qf3` - Move the Queen from f1 to f3
• `N3d2` - Knight from rank 3 moves to d2
• `O-O` - Castling kingside (short castling)
• `O-O-O` - Castling queenside (long castling)
• `a1=Q` - A-pawn promotion to Queen on A1
"""
        )
    elif text == "games":
        # List all active games for the user
        player_games = game_manager.get_player_games(user)

        if not player_games:
            respond(
                f"{user}, you have no active games. "
                "Use `/autochess challenge @user` to start one!"
            )
        else:
            games_info = []
            for game_id in player_games:
                game = game_manager.get_game(game_id)
                if game:
                    opponent = (
                        game.player_black
                        if game.player_white == user
                        else game.player_white
                    )
                    color = "White" if game.player_white == user else "Black"
                    games_info.append(f"• {game_id}: vs {opponent} (You are {color})")

            game_count = len(games_info)
            games_text = "\n".join(games_info)
            respond(f"*Your Active Games ({game_count}):*\n{games_text}")

    elif text.startswith("challenge"):
        # Parse challenge command to extract opponent
        parts = text.split()
        if len(parts) < 2:
            respond("Usage: `/autochess challenge @username`")
        else:
            opp_name = f"<{parts[1]}>"

            # Create new game with username
            game = game_manager.create_game(user, opp_name)

            # Create initial message with blocks
            board_image_url = game.board.get_board_image_url()
            blocks = [
                {
                    "type": "image",
                    "image_url": board_image_url,
                    "alt_text": "Chess Board",
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"*{user} (White) vs {opp_name} (Black)*\n"
                            f"Game ID: `{game.game_id}`\n\n"
                            f"*White to move first*\n"
                            f"Last move: *Game just started*"
                        ),
                    },
                },
            ]

            main_message = (
                f"*{user} (White) vs {opp_name} (Black)*\n"
                f"Game ID: `{game.game_id}`\n"
                f"*{user} (White) to move first*\n"
                f"Last move: *Game just started*"
            )

            result = say(text=main_message, blocks=blocks)

            # Store message info for updates
            if result and result.get("ts"):
                game.main_message_ts = result["ts"]
                game.thread_ts = result["ts"]
                game.channel_id = result.get("channel")

                # Post initial game info in thread
                say(
                    f"🎯 *New Chess Game Started!*\n"
                    f"Game ID: `{game.game_id}`\n"
                    f"Use `/autochess move {game.game_id} <move>` to make "
                    f"moves.\n"
                    f"Use `/autochess board {game.game_id}` to see the "
                    f"board.\n\n"
                    f"{user} (White) to move.",
                    thread_ts=game.thread_ts,
                )

    elif text.startswith("move"):
        # Parse move command
        parts = text.split(maxsplit=2)
        if len(parts) < 3:
            respond("Usage: `/autochess move <game_id> <move>`")
        else:
            game_id = parts[1]
            move = parts[2]
            success, message = game_manager.make_move(game_id, user, move)
            respond(f"Move result: {message}")

            if success:
                game = game_manager.get_game(game_id)
                if game:
                    # Get updated game info
                    board_display = game.get_board_display()
                    (
                        current_user,
                        current_player,
                    ) = game.get_current_player_info()
                    # Check if game is still active to show "to move" message
                    if game.is_active:
                        status_text = f"*{current_user} ({current_player}) to move*"
                    else:
                        # Game is over, show game status instead
                        game_status = game.board.get_game_status()
                        status_text = f"*{game_status}*"

                    # Update main message with complete game status
                    if game.main_message_ts and game.channel_id:
                        # Create blocks with image element for better control
                        board_image_url = game.board.get_board_image_url()

                        blocks = [
                            {
                                "type": "image",
                                "image_url": board_image_url,
                                "alt_text": "Chess Board",
                            },
                            {
                                "type": "section",
                                "text": {
                                    "type": "mrkdwn",
                                    "text": (
                                        f"*{game.player_white} (White) vs "
                                        f"{game.player_black} (Black)*\n"
                                        f"Game ID: `{game.game_id}`\n"
                                        f"{status_text}\n"
                                        f"Last move: - {message}"
                                    ),
                                },
                            },
                        ]

                        # Update message with blocks
                        app.client.chat_update(
                            channel=game.channel_id,
                            ts=game.main_message_ts,
                            text="Error updating message",
                            blocks=blocks,
                        )

                    # Post move notification in thread with @mention
                    if game.thread_ts:
                        thread_message = f"{message} - {status_text}"
                        say(thread_message, thread_ts=game.thread_ts)

    elif text.startswith("board"):
        # Show board for a specific game
        parts = text.split()
        if len(parts) < 2:
            respond("Usage: `/autochess board <game_id>`")
        else:
            game_id = parts[1]
            game = game_manager.get_game(game_id)
            if not game:
                respond(f"Game `{game_id}` not found")
            elif user not in [game.player_white, game.player_black]:
                respond("You are not a player in this game")
            else:
                board_display = game.get_board_display()
                status = game.get_status()
                # Post in thread if we have a thread timestamp
                say(f"\n{board_display}\n{status}")

    else:
        respond(
            f"Unknown command: `{text}`. "
            f"Use `/autochess help` for available commands."
        )


def main() -> None:
    """Start the Slack bot."""
    try:
        handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
        print("⚡️ Autochess Slack bot is running!")
        handler.start()
    except KeyError as e:
        print(f"Missing required environment variable: {e}")
        print("Please check your .env file and ensure all required tokens " "are set.")
    except Exception as e:
        print(f"Failed to start bot: {e}")


if __name__ == "__main__":
    main()
