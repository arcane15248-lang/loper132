"""Helpers to turn a DeltaChat/ArcaneChat secure-join QR into a clickable link.

A secure-join QR (the text printed by the core) looks like:

    OPENPGP4FPR:<fingerprint>#a=<addr>&r=...&n=...&i=...&s=...

The universal, clickable invite link is:

    https://i.delta.chat/#<fingerprint>&a=<addr>&...
"""

from urllib.parse import unquote, quote


def to_clickable(qr_text: str) -> str:
    """Convert a secure-join QR string into a clickable https invite link."""
    if not qr_text:
        return qr_text
    if qr_text.startswith("OPENPGP4FPR:"):
        body = qr_text[len("OPENPGP4FPR:"):]
        # Replace the single '#' that follows the fingerprint with '&'
        idx = body.find("#")
        if idx != -1:
            body = body[:idx] + "&" + body[idx + 1:]
        return "https://i.delta.chat/#" + body
    # Already a link (https://i.delta.chat/..., dcaccount:, dclogin:) -> as-is
    return qr_text


def extract_addr(qr_text: str):
    """Best-effort extraction of the bot address from a secure-join QR string."""
    if not qr_text:
        return None
    import re
    m = re.search(r"[?&#]a=([^&]+)", qr_text)
    if m:
        return unquote(m.group(1))
    return None


def dclogin_qr(addr: str, password: str) -> str:
    """Build a DCLOGIN QR string from existing credentials (re-use an account).

    The email address is kept literal (as in DeltaChat's documented example
    ``dclogin://me@example.com?p=secret&v=1``); only the password is encoded.
    """
    return f"dclogin://{addr}?p={quote(password)}&v=1"
