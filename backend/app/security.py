import hashlib
import hmac
import re
import secrets
import time
from collections import defaultdict, deque

from app import config

SCRYPT = (2 ** 14, 8, 1)
USERNAME = re.compile(r"^[a-z0-9][a-z0-9_-]{2,31}$")
RESERVED = {"local", "owner", "admin", "root", "system", "api"}

def hash_password(password: str) -> str:
    n, r, p = SCRYPT
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${salt.hex()}${digest.hex()}"

def check_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        candidate = hashlib.scrypt(
            password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate.hex(), digest)

DUMMY_HASH = hash_password("not-a-real-password")

def new_token() -> str:
    return secrets.token_urlsafe(32)

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def user_for_key(key: str):
    match = None
    for known, name in config.USERS.items():
        if secrets.compare_digest(key.encode(), known.encode()):
            match = name
    return match

def is_reserved(username: str) -> bool:
    return (
        username in RESERVED
        or username.startswith("guest")
        or username in set(config.USERS.values())
    )

class Limiter:
    def __init__(self):
        self.hits = defaultdict(deque)

    def count(self, key: str, window: int) -> int:
        queue = self.hits.get(key)
        if queue is None:
            return 0
        cutoff = time.monotonic() - window
        while queue and queue[0] < cutoff:
            queue.popleft()
        if not queue:
            del self.hits[key]
            return 0
        return len(queue)

    def hit(self, key: str):
        if len(self.hits) > 20000:
            self.hits.clear()
        self.hits[key].append(time.monotonic())

    def clear(self, key: str):
        self.hits.pop(key, None)

    def reset(self):
        self.hits.clear()

limiter = Limiter()
