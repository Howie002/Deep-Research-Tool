"""Tell the person's Second Brain (Knowledge Base, :3041) what they asked, so durable facts about how
they work are remembered across Foundation AI tools. Best effort: never raises, never blocks a job.

The Knowledge Base decides what is worth keeping and never keeps donor, prospect or constituent
details, money figures or credentials. Signed as the person with the dashboard's gate key, the same
way the other fleet tools call it."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import urllib.request

_KB_URL = os.getenv("KB_URL", "http://127.0.0.1:3041/Knowledge").rstrip("/")


def _post(user_id: str, email: str, role: str, text: str, kind: str) -> None:
    secret = os.getenv("GATE_HMAC_SECRET", "").encode()
    if not secret or not email:
        return
    sig = hmac.new(secret, f"{user_id}|{email}|{role}".encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request(
        f"{_KB_URL}/api/memory/observe",
        data=json.dumps({"text": text[:2000], "kind": kind}).encode(),
        headers={
            "Content-Type": "application/json",
            "x-foundation-user": user_id,
            "x-foundation-email": email,
            "x-foundation-role": role,
            "x-foundation-sig": sig,
            "X-KB-Client": "deep-research-agent",
        },
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=60).read()
    except Exception:
        pass


def observe(headers, text: str, kind: str = "said") -> None:
    """`headers`: the request's headers (the dashboard proxy's x-foundation-* identity)."""
    user_id = headers.get("x-foundation-user") or ""
    email = headers.get("x-foundation-email") or ""
    role = headers.get("x-foundation-role") or "user"
    if not (user_id and email and text and text.strip()):
        return
    threading.Thread(target=_post, args=(user_id, email, role, text, kind), daemon=True).start()
