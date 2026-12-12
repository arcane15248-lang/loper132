"""Pure-logic tests (no network / no DeltaChat core required).

Run with:  python -m pytest tests/   or   python tests/test_logic.py
"""
import os
import sys
import json
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from invite import to_clickable, extract_addr, dclogin_qr  # noqa: E402
from onboarding import build_welcome, build_start, build_help, build_about  # noqa: E402


def test_to_clickable_raw_qr():
    qr = "OPENPGP4FPR:abc123#a=bot@arcanechat.me&n=Bot&i=7&s=x"
    link = to_clickable(qr)
    assert link.startswith("https://i.delta.chat/#"), link
    assert "abc123" in link
    assert "&a=bot@arcanechat.me" in link
    # the '#' that followed the fingerprint must be replaced by '&'
    assert "#a=" not in link


def test_to_clickable_already_link():
    link = "https://i.delta.chat/#abc&a=bot@arcanechat.me"
    assert to_clickable(link) == link


def test_extract_addr():
    qr = "OPENPGP4FPR:abc#a=bot@arcanechat.me&n=Bot"
    assert extract_addr(qr) == "bot@arcanechat.me"


def test_dclogin_qr():
    q = dclogin_qr("bot@arcanechat.me", "p@ss word")
    assert q.startswith("dclogin://bot@arcanechat.me?p=")
    assert "v=1" in q
    # password special chars must be percent-encoded
    assert "%40" in q and "%20" in q


def test_welcome_contains_invite_and_start():
    w = build_welcome("https://i.delta.chat/#x", "MiBot")
    assert "/start" in w
    assert "https://i.delta.chat/#x" in w
    assert "MiBot" in w
    assert "Reglas" in w


def test_start_and_help_and_about():
    assert "/start" in build_start()
    assert "echo" in build_start().lower()
    assert "/help" in build_help()
    assert "arcanechat" in build_about().lower()


def test_seen_tracking():
    # Simulate the seen_contacts persistence used by bot.py
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        seen_file = os.path.join(d, "seen.json")

        def load():
            try:
                with open(seen_file) as f:
                    return set(json.load(f))
            except Exception:
                return set()

        def save(s):
            with open(seen_file, "w") as f:
                json.dump(sorted(s), f)

        assert load() == set()
        s = load()
        s.add("a@x.me")
        save(s)
        assert "a@x.me" in load()
        assert "b@x.me" not in load()


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("\nAll logic tests passed ✅")
