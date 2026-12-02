import time
from collections import defaultdict, deque
from threading import Lock

class SimpleRateLimiter:
    def __init__(self, per_minute=30):
        self.per_minute = per_minute
        self.events = defaultdict(deque)
        self.lock = Lock()

    def allow(self, key: str) -> bool:
        now = time.time()
        win = 60.0
        with self.lock:
            q = self.events[key]
            while q and now - q[0] > win:
                q.popleft()
            if len(q) >= self.per_minute:
                return False
            q.append(now)
            return True
