from collections import deque
from collections.abc import Iterable, Iterator, Callable
from itertools import islice
from typing import TypeVar
import tracemalloc

T = TypeVar('T')


def read_measurements(lines: Iterable[str]) -> Iterator[float]:
    for line in lines:
        if line.strip():
            yield float(line)


def filter_range(values: Iterable[float], minimum: float, maximum: float) -> Iterator[float]:
    for value in values:
        if minimum <= value <= maximum:
            yield value


def moving_average(values: Iterable[float], window_size: int) -> Iterator[float]:
    if window_size <= 0:
        raise ValueError('Window size must be positive')
    window: deque[float] = deque()
    total = 0.0
    for value in values:
        if len(window) == window_size:
            total -= window.popleft()
        window.append(value)
        total += value
        if len(window) == window_size:
            yield total / window_size


def take(n: int, iterable: Iterable[T]) -> Iterator[T]:
    if n < 0:
        raise ValueError('Count must be nonnegative')
    yield from islice(iterable, n)


def drop(n: int, iterable: Iterable[T]) -> Iterator[T]:
    if n < 0:
        raise ValueError('Count must be nonnegative')
    yield from islice(iterable, n, None)


def batch(iterable: Iterable[T], size: int) -> Iterator[tuple[T, ...]]:
    if size <= 0:
        raise ValueError('Batch size must be positive')
    iterator = iter(iterable)
    while chunk := tuple(islice(iterator, size)):
        yield chunk


def pipeline(lines: Iterable[str]) -> Iterator[float]:
    return moving_average(filter_range(read_measurements(lines), 9, 15), 2)


def lazy_sum() -> float:
    return sum(moving_average(filter_range(read_measurements(str(i) for i in range(100000)), 0, 99999), 3))


def eager_sum() -> float:
    lines = [str(i) for i in range(100000)]
    numbers = [float(line) for line in lines]
    filtered = [v for v in numbers if 0 <= v <= 99999]
    averages = [sum(filtered[i:i+3])/3 for i in range(len(filtered)-2)]
    return sum(averages)


def measure(action: Callable[[], float]) -> tuple[float, int]:
    tracemalloc.start()
    try:
        result = action()
        return result, tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


if __name__ == '__main__':
    raw_lines = ['10.0','','12.5','100.0','11.5','13.0','9.5']
    stream = pipeline(raw_lines)
    print('First two:', next(stream), next(stream))
    print('Remaining:', list(stream))
    print('Exhausted:', list(stream))
    print('New pipeline:', list(pipeline(raw_lines)))
    print('Source:', raw_lines)
    print('Squares:', [x*x for x in range(1,21) if x%2==0])
    print('Lengths:', sorted({len(s) for s in raw_lines if s}))
    print('Dictionary:', {x:x*x for x in range(1,11)})
    print('Generator sum:', sum(x*x for x in range(100000)))
    print('Batches:', list(batch(take(3, drop(1, pipeline(raw_lines))),2)))
    try:
        next(moving_average([1.0],0))
    except ValueError as error:
        print(error)
    lazy, lp = measure(lazy_sum)
    eager, ep = measure(eager_sum)
    assert lazy == eager
    print('Lazy:', lazy, 'Peak bytes:', lp)
    print('Eager:', eager, 'Peak bytes:', ep)