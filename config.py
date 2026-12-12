"""Centralised configuration, read from environment variables.

Everything the bot needs can be set from the hosting platform's dashboard
(no CLI required): GitHub Actions secrets, Deplexo or Wispbyte env vars.
"""
import os


def get_config():
    here = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.getenv("BOT_DATA_DIR", os.path.join(os.getcwd(), "bot_data"))
    return {
        # Chatmail relay used to auto-create the account (default: arcanechat.me)
        "chatmail": os.getenv("CHATMAIL_DOMAIN", "arcanechat.me"),
        # Optional: provide credentials to reuse an existing account.
        "addr": os.getenv("DELTA_ADDR", ""),
        "password": os.getenv("DELTA_PASSWORD", ""),
        "bot_name": os.getenv("BOT_NAME", "EchoBot Arcane"),
        "bot_status": os.getenv(
            "BOT_STATUS",
            "Bot de eco para ArcaneChat y DeltaChat. Envía /start para comenzar.",
        ),
        "avatar": os.getenv(
            "BOT_AVATAR", os.path.join(here, "assets", "bot-avatar.png")
        ),
        "data_dir": data_dir,
        "port": int(os.getenv("PORT", "8080")),
        "github_actions": os.getenv("GITHUB_ACTIONS", "") == "true",
        "restart_after_min": int(os.getenv("RESTART_AFTER_MIN", "345")),
    }
