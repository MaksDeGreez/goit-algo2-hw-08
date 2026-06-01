import random
import time
from collections import deque
from typing import Deque, Dict


class SlidingWindowRateLimiter:
    def __init__(self, window_size: int = 10, max_requests: int = 1):
        if window_size <= 0:
            raise ValueError("Розмір вікна має бути додатним числом")
        if max_requests <= 0:
            raise ValueError("Максимальна кількість повідомлень має бути додатною")

        self.window_size = window_size
        self.max_requests = max_requests
        self.user_messages: Dict[str, Deque[float]] = {}

    def _cleanup_window(self, user_id: str, current_time: float) -> None:
        if user_id not in self.user_messages:
            return

        window_start = current_time - self.window_size
        timestamps = self.user_messages[user_id]
        while timestamps and timestamps[0] <= window_start:
            timestamps.popleft()

        if not timestamps:
            del self.user_messages[user_id]

    def can_send_message(self, user_id: str) -> bool:
        current_time = time.time()
        self._cleanup_window(user_id, current_time)
        return len(self.user_messages.get(user_id, ())) < self.max_requests

    def record_message(self, user_id: str) -> bool:
        current_time = time.time()
        self._cleanup_window(user_id, current_time)

        timestamps = self.user_messages.setdefault(user_id, deque())
        if len(timestamps) >= self.max_requests:
            return False

        timestamps.append(current_time)
        return True

    def time_until_next_allowed(self, user_id: str) -> float:
        current_time = time.time()
        self._cleanup_window(user_id, current_time)

        timestamps = self.user_messages.get(user_id)
        if not timestamps or len(timestamps) < self.max_requests:
            return 0.0

        next_time = timestamps[0] + self.window_size
        return max(0.0, next_time - current_time)


def test_rate_limiter() -> None:
    limiter = SlidingWindowRateLimiter(window_size=10, max_requests=1)

    print("\n=== Симуляція потоку повідомлень ===")
    for message_id in range(1, 11):
        user_id = str(message_id % 5 + 1)

        result = limiter.record_message(user_id)
        wait_time = limiter.time_until_next_allowed(user_id)

        status = "дозволено" if result else f"відхилено, очікування {wait_time:.1f} с"
        print(f"Повідомлення {message_id:2d} | Користувач {user_id} | {status}")

        time.sleep(random.uniform(0.1, 1.0))

    print("\nОчікуємо 4 секунди...")
    time.sleep(4)

    print("\n=== Нова серія повідомлень після очікування ===")
    for message_id in range(11, 21):
        user_id = str(message_id % 5 + 1)

        result = limiter.record_message(user_id)
        wait_time = limiter.time_until_next_allowed(user_id)

        status = "дозволено" if result else f"відхилено, очікування {wait_time:.1f} с"
        print(f"Повідомлення {message_id:2d} | Користувач {user_id} | {status}")

        time.sleep(random.uniform(0.1, 1.0))


if __name__ == "__main__":
    test_rate_limiter()
