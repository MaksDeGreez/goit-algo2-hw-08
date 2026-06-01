import argparse
import random
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Iterable


class LRUCache:
    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("Місткість кешу має бути додатним числом")
        self.capacity = capacity
        self.cache: OrderedDict[tuple[int, int], int] = OrderedDict()

    def get(self, key: tuple[int, int]) -> int:
        if key not in self.cache:
            return -1
        self.cache.move_to_end(key)
        return self.cache[key]

    def put(self, key: tuple[int, int], value: int) -> None:
        if key in self.cache:
            self.cache.move_to_end(key)
        self.cache[key] = value
        if len(self.cache) > self.capacity:
            self.cache.popitem(last=False)

    def delete(self, key: tuple[int, int]) -> None:
        self.cache.pop(key, None)

    def keys(self) -> Iterable[tuple[int, int]]:
        return self.cache.keys()

    def clear(self) -> None:
        self.cache.clear()

    def __len__(self) -> int:
        return len(self.cache)


K = 1000
_RANGE_CACHE = LRUCache(K)


@dataclass
class CacheStats:
    hits: int = 0
    misses: int = 0
    invalidated: int = 0


_CACHE_STATS = CacheStats()


def reset_lru_cache() -> None:
    _RANGE_CACHE.clear()
    _CACHE_STATS.hits = 0
    _CACHE_STATS.misses = 0
    _CACHE_STATS.invalidated = 0


def range_sum_no_cache(array: list[int], left: int, right: int) -> int:
    return sum(array[left : right + 1])


def update_no_cache(array: list[int], index: int, value: int) -> None:
    array[index] = value


def range_sum_with_cache(array: list[int], left: int, right: int) -> int:
    key = (left, right)
    cached_value = _RANGE_CACHE.get(key)
    if cached_value != -1:
        _CACHE_STATS.hits += 1
        return cached_value

    _CACHE_STATS.misses += 1
    result = sum(array[left : right + 1])
    _RANGE_CACHE.put(key, result)
    return result


def update_with_cache(array: list[int], index: int, value: int) -> None:
    array[index] = value

    keys_to_delete = [
        (left, right)
        for left, right in list(_RANGE_CACHE.keys())
        if left <= index <= right
    ]
    for key in keys_to_delete:
        _RANGE_CACHE.delete(key)
    _CACHE_STATS.invalidated += len(keys_to_delete)


def make_queries(
    n: int,
    q: int,
    hot_pool: int = 30,
    p_hot: float = 0.95,
    p_update: float = 0.03,
) -> list[tuple[str, int, int]]:
    hot = [
        (random.randint(0, n // 2), random.randint(n // 2, n - 1))
        for _ in range(hot_pool)
    ]
    queries = []
    for _ in range(q):
        if random.random() < p_update:
            idx = random.randint(0, n - 1)
            val = random.randint(1, 100)
            queries.append(("Update", idx, val))
        else:
            if random.random() < p_hot:
                left, right = random.choice(hot)
            else:
                left = random.randint(0, n - 1)
                right = random.randint(left, n - 1)
            queries.append(("Range", left, right))
    return queries


def run_queries_without_cache(
    array: list[int], queries: list[tuple[str, int, int]]
) -> tuple[float, int]:
    checksum = 0
    start = time.perf_counter()
    for query_type, first, second in queries:
        if query_type == "Range":
            checksum += range_sum_no_cache(array, first, second)
        else:
            update_no_cache(array, first, second)
    return time.perf_counter() - start, checksum


def run_queries_with_cache(
    array: list[int], queries: list[tuple[str, int, int]]
) -> tuple[float, int, CacheStats]:
    reset_lru_cache()
    checksum = 0
    start = time.perf_counter()
    for query_type, first, second in queries:
        if query_type == "Range":
            checksum += range_sum_with_cache(array, first, second)
        else:
            update_with_cache(array, first, second)
    elapsed = time.perf_counter() - start
    return (
        elapsed,
        checksum,
        CacheStats(
            hits=_CACHE_STATS.hits,
            misses=_CACHE_STATS.misses,
            invalidated=_CACHE_STATS.invalidated,
        ),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Порівняння виконання Range/Update-запитів без кешу та з LRU-кешем"
    )
    parser.add_argument("--n", type=int, default=100_000, help="розмір масиву")
    parser.add_argument("--q", type=int, default=50_000, help="кількість запитів")
    parser.add_argument("--seed", type=int, default=42, help="зерно генератора")
    parser.add_argument(
        "--hot-pool",
        type=int,
        default=30,
        help="кількість популярних діапазонів",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    random.seed(args.seed)

    array = [random.randint(1, 100) for _ in range(args.n)]
    queries = make_queries(args.n, args.q, hot_pool=args.hot_pool)

    no_cache_array = array.copy()
    cached_array = array.copy()

    time_no_cache, checksum_no_cache = run_queries_without_cache(
        no_cache_array, queries
    )
    time_with_cache, checksum_with_cache, stats = run_queries_with_cache(
        cached_array, queries
    )

    if checksum_no_cache != checksum_with_cache:
        raise RuntimeError("Результати з кешем і без кешу не збігаються")

    speedup = time_no_cache / time_with_cache if time_with_cache > 0 else float("inf")
    range_queries = stats.hits + stats.misses
    hit_rate = stats.hits / range_queries * 100 if range_queries else 0.0

    print("=== Порівняння продуктивності Range-запитів ===")
    print(f"Розмір масиву: {args.n:,}".replace(",", " "))
    print(f"Кількість запитів: {args.q:,}".replace(",", " "))
    print(f"Без кешу : {time_no_cache:.2f} с")
    print(f"LRU-кеш  : {time_with_cache:.2f} с")
    print(f"Прискорення: x{speedup:.2f}")
    print(f"Cache hits: {stats.hits}, cache misses: {stats.misses}")
    print(f"Hit rate: {hit_rate:.2f}%")
    print(f"Інвалідовано діапазонів після Update: {stats.invalidated}")


if __name__ == "__main__":
    main()
