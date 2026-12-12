#!/usr/bin/env python3
"""ArcaneChat / DeltaChat echo bot with onboarding, 24/7-friendly.

Runs on:
  - GitHub Actions  (self-restarting 24/7, see .github/workflows/)
  - Deplexo / Wispbyte (long-lived service + persistent volume at BOT_DATA_DIR)

Behaviour:
  * On first run it creates an anonymous chatmail account on CHATMAIL_DOMAIN
    (default arcanechat.me) and prints the real USER / PASSWORD / invite link.
  * On every first contact (after the encrypted chat is established) it sends a
    welcome message with simple rules and the /start command.
  * /start begins the bot's initial process; any other text is echoed back.
  * The bot identity (keypair + account db) lives in BOT_DATA_DIR so it survives
    restarts (persistent volume on Deplexo/Wispbyte, or a GitHub Artifact).

No CLI is required to run it: hosting platforms just launch `python bot.py`.
"""
import os
import sys
import json
import time
import logging
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

import config
from invite import to_clickable, dclogin_qr
from onboarding import build_welcome, build_start, build_help, build_about

from deltachat2 import Bot, Rpc, IOTransport, events, MessageData

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("arcanebot")

cfg = config.get_config()

# Persist the bot identity (keypair + account database) across restarts.
os.makedirs(cfg["data_dir"], exist_ok=True)
os.environ["DC_ACCOUNTS_PATH"] = cfg["data_dir"]
os.environ["DELTACHAT_ACCOUNTS_DIR"] = cfg["data_dir"]

SEEN_FILE = os.path.join(cfg["data_dir"], "seen_contacts.json")
_INVITE_LINK = {"value": ""}
_MY_ADDR = {"value": None}
_STARTED_AT = time.time()


# --------------------------------------------------------------------------
# seen_contacts persistence (so the welcome is only sent once per contact)
# --------------------------------------------------------------------------
def load_seen():
    try:
        with open(SEEN_FILE) as f:
            return set(json.load(f))
    except Exception:
        return set()


def save_seen(seen):
    try:
        with open(SEEN_FILE, "w") as f:
            json.dump(sorted(seen), f)
    except Exception as e:
        log.warning("No se pudo guardar seen_contacts: %s", e)



# --------------------------------------------------------------------------
# Enriquecer HTML: imágenes embebidas + quitar videos/sonidos
# --------------------------------------------------------------------------
def _enrich_html(html_bytes, base_url, out_path):
    from bs4 import BeautifulSoup
    import base64
    try:
        soup = BeautifulSoup(html_bytes, "lxml")
    except Exception:
        soup = BeautifulSoup(html_bytes, "html.parser")
    # Quitar videos, audios, fuentes de sonido
    for tag in soup.find_all(["video", "audio", "source", "track"]):
        tag.decompose()
    # Descargar imágenes y embebidas como base64 (sin truncar estructura)
    for img in soup.find_all("img"):
        src = img.get("src")
        if not src:
            continue
        try:
            import urllib.parse
            abs_url = urllib.parse.urljoin(str(base_url), str(src))
            req = urllib.request.Request(abs_url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            })
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = resp.read()
            # Evitar archivos gigantes (> 2 MB) para no romper el mensaje
            if len(data) > 2_000_000:
                continue
            ct = resp.headers.get("Content-Type", "")
            mime = "image/png"
            if "jpeg" in ct or "jpg" in ct or str(src).lower().endswith((".jpg", ".jpeg")):
                mime = "image/jpeg"
            elif "gif" in ct or str(src).lower().endswith(".gif"):
                mime = "image/gif"
            elif "svg" in ct or str(src).lower().endswith(".svg"):
                mime = "image/svg+xml"
            b64 = base64.b64encode(data).decode("ascii")
            img["src"] = f"data:{mime};base64,{b64}"
        except Exception:
            pass  # si falla la imagen, deja la original
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(str(soup))

# --------------------------------------------------------------------------
# Account setup
# --------------------------------------------------------------------------
def ensure_account(rpc):
    """Create/configure the bot account. Returns the account id."""
    accounts = rpc.get_all_account_ids()
    accid = accounts[0] if accounts else rpc.add_account()

    if not rpc.is_configured(accid):
        log.info("Cuenta no configurada, configurando...")
        rpc.set_config(accid, "bot", "1")

        if cfg["addr"] and cfg["password"]:
            log.info("Reutilizando credenciales existentes (DELTA_ADDR / DELTA_PASSWORD).")
            qr = dclogin_qr(cfg["addr"], cfg["password"])
            rpc.add_transport_from_qr(accid, qr)
        else:
            log.info("Creando cuenta nueva en el chatmail %s ...", cfg["chatmail"])
            rpc.add_transport_from_qr(accid, f"dcaccount:{cfg['chatmail']}")
            addr = rpc.get_config(accid, "addr")
            pw = rpc.get_config(accid, "mail_pw")
            log.info("=" * 64)
            log.info("CUENTA CREADA AUTOMATICAMENTE ✅")
            log.info("USUARIO / EMAIL : %s", addr)
            log.info("CONTRASEÑA      : %s", pw)
            log.info("Guárdalas en DELTA_ADDR / DELTA_PASSWORD para reutilizarla.")
            log.info("=" * 64)
            try:
                with open(os.path.join(cfg["data_dir"], "credentials.txt"), "w") as f:
                    f.write(f"addr={addr}\npassword={pw}\n")
            except Exception:
                pass

        # Profile: display name, status and avatar (icon for ArcaneChat & DeltaChat)
        rpc.set_config(accid, "displayname", cfg["bot_name"])
        rpc.set_config(accid, "selfstatus", cfg["bot_status"])
        if os.path.exists(cfg["avatar"]):
            rpc.set_config(accid, "selfavatar", cfg["avatar"])
        else:
            log.warning("Avatar no encontrado en %s", cfg["avatar"])
    else:
        log.info("Cuenta ya configurada: %s", rpc.get_config(accid, "addr"))

    _MY_ADDR["value"] = rpc.get_config(accid, "addr")

    # Build the invite link (secure-join QR -> clickable https link)
    try:
        qr = rpc.get_chat_securejoin_qr_code(accid, None)
        _INVITE_LINK["value"] = to_clickable(qr)
    except Exception as e:  # noqa: BLE001
        log.warning("No se pudo generar el enlace de invitación: %s", e)
        _INVITE_LINK["value"] = ""

    return accid


# --------------------------------------------------------------------------
# Event handlers
# --------------------------------------------------------------------------
hooks = events.HookCollection()


def _kind(e):
    if isinstance(e, dict):
        return e.get("kind")
    return getattr(e, "kind", None)


@hooks.on(events.RawEvent)
def log_event(_bot, _accid, event):
    kind = _kind(event)
    if kind in ("IncomingMsg", "OutgoingMsg", "SecurejoinInviterProgress"):
        log.info("DeltaChat event: %s", kind)
    elif kind in ("Warning", "Error", "ImapDisconnected", "ConnectivityChanged"):
        log.info("DeltaChat event: %s | %s", kind, event)


@hooks.on(events.NewMessage)
def on_message(bot, accid, event):
    msg = getattr(event, "msg", None)
    if msg is None:
        return
    chat_id = getattr(msg, "chat_id", None)
    text = (getattr(msg, "text", "") or "").strip()
    sender = getattr(msg, "sender", None)
    sender_addr = None
    if sender is not None:
        sender_addr = getattr(sender, "address", None) or getattr(sender, "addr", None)

    # Avoid echoing our own outgoing messages (prevents loops)
    if sender_addr and _MY_ADDR["value"] and sender_addr == _MY_ADDR["value"]:
        return

    # ---- commands ----
    if text == "/start":
        bot.rpc.send_msg(accid, chat_id, MessageData(text=build_start(cfg["bot_name"])))
        return
    if text == "/help":
        bot.rpc.send_msg(accid, chat_id, MessageData(text=build_help()))
        return
    if text == "/about":
        bot.rpc.send_msg(accid, chat_id, MessageData(text=build_about(cfg["bot_name"])))
        return
    if text.startswith("/echo "):
        bot.rpc.send_msg(accid, chat_id, MessageData(text=text[len("/echo "):]))
        return
    if text == "/echo":
        bot.rpc.send_msg(accid, chat_id, MessageData(text="Uso: /echo <texto a repetir>"))
        return

    # ---- first contact -> welcome (after encryption is established) ----
    seen = load_seen()
    is_first = bool(sender_addr) and sender_addr not in seen
    if is_first:
        seen.add(sender_addr)
        save_seen(seen)
        welcome = build_welcome(_INVITE_LINK["value"], cfg["bot_name"])
        bot.rpc.send_msg(accid, chat_id, MessageData(text=welcome))
        # (no echo on the very first message; the welcome is the reply)
        return

    # ---- bot de navegación: si envía un link, devuelve su HTML completo como archivo ----
    import re, tempfile, os
    url_match = re.search(r"https?://[^\s]+", text)
    if url_match:
        url = url_match.group(0)
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "es-ES,es;q=0.9",
                "Connection": "keep-alive",
            })
            with urllib.request.urlopen(req, timeout=15) as resp:
                html_bytes = resp.read()
            html_fd, html_path = tempfile.mkstemp(suffix=".html", dir=cfg["data_dir"])
            os.close(html_fd)
            _enrich_html(html_bytes, url, html_path)
            # Enviar HTML como archivo adjunto
            bot.rpc.send_msg(accid, chat_id, MessageData(text=f"🌐 HTML completo de: {url}"))
            bot.rpc.send_msg(accid, chat_id, MessageData(file=html_path))
            # Opcional: captura del sitio (thumbnail)
            try:
                thumb_url = "https://image.thum.io/get/" + url
                thumb_fd, thumb_path = tempfile.mkstemp(suffix="_thumb.png", dir=cfg["data_dir"])
                try:
                    thumb_req = urllib.request.Request(thumb_url, headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                    })
                    with urllib.request.urlopen(thumb_req, timeout=15) as resp:
                        thumb_bytes = resp.read()
                    with os.fdopen(thumb_fd, "wb") as f:
                        f.write(thumb_bytes)
                    bot.rpc.send_msg(accid, chat_id, MessageData(text="📸 Captura del sitio:"))
                    bot.rpc.send_msg(accid, chat_id, MessageData(file=thumb_path))
                except Exception:
                    if os.path.exists(thumb_path):
                        try: os.unlink(thumb_path)
                        except: pass
            except Exception:
                pass
            return
        except Exception as e:
            bot.rpc.send_msg(
                accid,
                chat_id,
                MessageData(text=f"⚠️ No se pudo obtener HTML de {url}: {e}"),
            )
            return

    # ---- búsqueda en DuckDuckGo (texto sin comando ni link) ----
    if text:
        import urllib.parse
        query = urllib.parse.quote(text)
        search_url = f"https://html.duckduckgo.com/html/?q={query}&kl=es-es"
        try:
            req = urllib.request.Request(search_url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "es-ES,es;q=0.9",
                "Connection": "keep-alive",
            })
            with urllib.request.urlopen(req, timeout=15) as resp:
                html_bytes = resp.read()
            html_fd, html_path = tempfile.mkstemp(suffix=".html", dir=cfg["data_dir"])
            os.close(html_fd)
            _enrich_html(html_bytes, search_url, html_path)
            bot.rpc.send_msg(accid, chat_id, MessageData(text=f"🔍 Resultados para: {text}"))
            bot.rpc.send_msg(accid, chat_id, MessageData(file=html_path))
            # Captura opcional
            try:
                thumb_url = "https://image.thum.io/get/" + search_url
                thumb_fd, thumb_path = tempfile.mkstemp(suffix="_search.png", dir=cfg["data_dir"])
                try:
                    thumb_req = urllib.request.Request(thumb_url, headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                    })
                    with urllib.request.urlopen(thumb_req, timeout=15) as resp:
                        thumb_bytes = resp.read()
                    with os.fdopen(thumb_fd, "wb") as f:
                        f.write(thumb_bytes)
                    bot.rpc.send_msg(accid, chat_id, MessageData(text="📸 Captura de resultados:"))
                    bot.rpc.send_msg(accid, chat_id, MessageData(file=thumb_path))
                except Exception:
                    if os.path.exists(thumb_path):
                        try: os.unlink(thumb_path)
                        except: pass
            except Exception:
                pass
            return
        except Exception as e:
            bot.rpc.send_msg(accid, chat_id, MessageData(text=f"⚠️ Búsqueda fallida para '{text}': {e}"))
            return

    # echo a file/attachment if there is no text
    f = getattr(msg, "file", None)
    if f:
        try:
            bot.rpc.send_msg(accid, chat_id, MessageData(file=f))
            return
        except Exception:  # noqa: BLE001
            pass


# --------------------------------------------------------------------------
# Tiny health-check server (so hosting platforms see the process as alive)
# --------------------------------------------------------------------------
class _Health(BaseHTTPRequestHandler):
    def do_GET(self):
        body = (
            f"arcanebot OK | up {int(time.time() - _STARTED_AT)}s | "
            f"addr {_MY_ADDR['value']}"
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):  # silence default logging
        return


def start_health_server(port):
    try:
        srv = HTTPServer(("0.0.0.0", port), _Health)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        log.info("Health server en 0.0.0.0:%s", port)
    except Exception as e:  # noqa: BLE001
        log.warning("No se pudo iniciar el health server: %s", e)


# --------------------------------------------------------------------------
# Self redispatch for GitHub Actions (keeps the bot alive past the 6h limit)
# --------------------------------------------------------------------------
def _self_redispatch(minutes):
    time.sleep(minutes * 60)
    token = os.getenv("GITHUB_TOKEN")
    repo = os.getenv("GITHUB_REPOSITORY")
    ref = os.getenv("GITHUB_REF_NAME", "main")
    wf = os.getenv("SELF_DISPATCH_WORKFLOW", "bot.yml")
    if not (token and repo):
        log.warning("Falta GITHUB_TOKEN/REPOSITORY; no se reprograma el bot.")
        return
    url = f"https://api.github.com/repos/{repo}/actions/workflows/{wf}/dispatches"
    data = json.dumps({"ref": ref}).encode()
    req = urllib.request.Request(
        url, data=data,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        urllib.request.urlopen(req, timeout=30)
        log.info("Workflow %s reprogramado en %s (ref %s).", wf, repo, ref)
    except Exception as e:  # noqa: BLE001
        log.warning("No se pudo reprogramar el workflow: %s", e)
    finally:
        log.info("Reiniciando el bot (auto-redespacho 24/7)...")
        logging.shutdown()
        os._exit(0)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main():
    start_health_server(cfg["port"])

    print_link_only = "--print-link" in sys.argv

    with IOTransport() as trans:
        rpc = Rpc(trans)
        bot = Bot(rpc, hooks)
        accid = ensure_account(rpc)

        log.info("=" * 64)
        log.info("BOT LISTO ✅")
        log.info("Cuenta : %s", _MY_ADDR["value"])
        log.info("Enlace de invitación (XDC) para ArcaneChat / DeltaChat:")
        log.info("  %s", _INVITE_LINK["value"])
        log.info("=" * 64)

        if print_link_only:
            log.info("Modo --print-link: se muestra el enlace y se sale.")
            return

        if cfg["github_actions"]:
            log.info(
                "GitHub Actions detectado: auto-redespacho 24/7 cada %s min.",
                cfg["restart_after_min"],
            )
            threading.Thread(
                target=_self_redispatch, args=(cfg["restart_after_min"],), daemon=True
            ).start()

        bot.run_forever()


if __name__ == "__main__":
    main()
