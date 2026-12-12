"""Onboarding copy: welcome message (with rules + /start), the /start flow,
help and about text for the ArcaneChat / DeltaChat echo bot."""

BOT_DEFAULT_NAME = "EchoBot Arcane"

RULES = [
    "1. Sé respetuoso y no envíes spam.",
    "2. El bot responde en chats 1:1 y en grupos donde lo agreguen.",
    "3. Todo el contenido es cifrado de extremo a extremo (E2EE).",
    "4. Escribe /start en cualquier momento para reiniciar el proceso.",
]


def build_welcome(invite_link: str, bot_name: str = BOT_DEFAULT_NAME) -> str:
    lines = [
        f"\U0001F916 ¡Hola! Soy {bot_name}, un bot de eco para ArcaneChat y DeltaChat.",
        "",
        "Reglas sencillas:",
    ]
    lines += RULES
    lines += [
        "",
        "Escribe /start para iniciar el proceso inicial del bot.",
        "",
        "Comparte este enlace de invitación (XDC) para que otros se conecten:",
        invite_link or "(enlace no disponible todavía)",
    ]
    return "\n".join(lines)


def build_start(bot_name: str = BOT_DEFAULT_NAME) -> str:
    lines = [
        f"✅ Proceso inicial de {bot_name} iniciado.",
        "",
        "Soy un bot de eco: lo que me escribas, te lo devuelvo (echo).",
        "Comandos disponibles:",
        "  /start - reinicia este mensaje",
        "  /help  - muestra la ayuda",
        "  /about - información del bot",
        "",
        "¡Escríbeme algo y lo repetiré!",
    ]
    return "\n".join(lines)


def build_help() -> str:
    return (
        "Comandos:\n"
        "  /start - inicia el proceso inicial\n"
        "  /help  - esta ayuda\n"
        "  /about - información del bot\n"
        "Cualquier otro texto será devuelto como eco."
    )


def build_about(bot_name: str = BOT_DEFAULT_NAME) -> str:
    return (
        f"{bot_name}\n"
        "Bot de eco para ArcaneChat / DeltaChat.\n"
        "Cifrado de extremo a extremo vía chatmail (arcanechat.me).\n"
        "Hecho con deltachat2 + deltabot-cli."
    )
