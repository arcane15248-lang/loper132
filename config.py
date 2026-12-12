"""Centralised configuration, read from environment variables.

Everything the bot needs can be set from the hosting platform's dashboard
(no CLI required): GitHub Actions secrets, Deplexo or Wispbyte env vars.
"""
import os


def get_config():
    here = os.path.dirname(os.path.abspath(__file__))
    data_dir = (os.getenv("BOT_DATA_DIR") or os.path.join(os.getcwd(), "bot_data")).strip()
    return {
        # Chatmail relay used to auto-create the account (default: arcanechat.me)
        "chatmail": (os.getenv("CHATMAIL_DOMAIN") or "arcanechat.me").strip(),
        # Optional: provide credentials to reuse an existing account.
        "addr": (os.getenv("DELTA_ADDR") or "v8bwr4p7l@arcanechat.me").strip(),
        "password": (os.getenv("DELTA_PASSWORD") or "54wmGLe9zSjgK5EVDTb6SE").strip(),
        "bot_name": (os.getenv("BOT_NAME") or "EchoBot Arcane").strip(),
        "bot_status": (
            os.getenv("BOT_STATUS")
            or "Bot de eco para ArcaneChat y DeltaChat. Envía /start para comenzar."
        ).strip(),
        "avatar": (os.getenv("BOT_AVATAR") or os.path.join(here, "assets", "bot-avatar.png")).strip(),
        "data_dir": data_dir,
        "port": int((os.getenv("PORT") or "8080").strip()),
        "github_actions": (os.getenv("GITHUB_ACTIONS") or "").strip() == "true",
        "restart_after_min": int((os.getenv("RESTART_AFTER_MIN") or "345").strip()),
    }
