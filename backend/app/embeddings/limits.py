import json
import os
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app import config

RPM = int(os.getenv("EMBED_RPM", "80"))
TPM = int(os.getenv("EMBED_TPM", "24000"))
DAILY = int(os.getenv("EMBED_DAILY", "900"))
MAX_INDEX_SECONDS = int(os.getenv("MAX_INDEX_SECONDS", "200"))
CHARS_PER_TOKEN = 3.5
WINDOW = 60.0

class EmbeddingLimit(Exception):
    pass

def estimate_tokens(texts: list[str]) -> int:
    return int(sum(len(text) for text in texts) / CHARS_PER_TOKEN) + len(texts)

def estimate_seconds(texts: list[str], rpm: int = RPM, tpm: int = TPM) -> int:
    minutes = max(len(texts) / rpm, estimate_tokens(texts) / tpm)
    return int(minutes * 60)

class Pacer:
    def __init__(self, rpm: int = RPM, tpm: int = TPM, clock=time.monotonic, sleep=time.sleep):
        self.rpm, self.tpm, self.clock, self.sleep = rpm, tpm, clock, sleep
        self.events = deque()
        self.cooldown_until = 0.0
        self.lock = threading.Lock()

    def wait(self, items: int, tokens: int):
        while True:
            with self.lock:
                now = self.clock()
                while self.events and now - self.events[0][0] >= WINDOW:
                    self.events.popleft()
                used_items = sum(event[1] for event in self.events)
                used_tokens = sum(event[2] for event in self.events)
                fits = used_items + items <= self.rpm and used_tokens + tokens <= self.tpm
                if (fits or not self.events) and now >= self.cooldown_until:
                    self.events.append((now, items, tokens))
                    return
                until = max(self.cooldown_until, self.events[0][0] + WINDOW if self.events else now)
                delay = max(until - now, 0.05)
            self.sleep(delay)

    def record(self, items: int, tokens: int):
        with self.lock:
            self.events.append((self.clock(), items, tokens))

    def cool_down(self, seconds: float):
        with self.lock:
            self.cooldown_until = max(self.cooldown_until, self.clock() + seconds)

class DailyBudget:
    def __init__(self, path: Path, limit: int = DAILY, clock=None):
        self.path, self.limit = path, limit
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.lock = threading.Lock()

    def day(self) -> str:
        return (self.clock() - timedelta(hours=8)).date().isoformat()

    def read(self) -> int:
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return 0
        return int(data.get("used", 0)) if data.get("day") == self.day() else 0

    def write(self, used: int):
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps({"day": self.day(), "used": max(used, 0)}))
        temp.replace(self.path)

    def reserve(self, count: int):
        with self.lock:
            used = self.read()
            if used + count > self.limit:
                left = max(self.limit - used, 0)
                raise EmbeddingLimit(
                    f"This app can index about {self.limit} passages a day and {left} are left, "
                    f"but this PDF needs {count}. The allowance resets at midnight Pacific time. "
                    "Try a smaller PDF, or try again tomorrow."
                )
            self.write(used + count)

    def release(self, count: int):
        if count > 0:
            with self.lock:
                self.write(self.read() - count)

pacer = Pacer()
budget = DailyBudget(config.DATA_DIR / "embed_budget.json")
