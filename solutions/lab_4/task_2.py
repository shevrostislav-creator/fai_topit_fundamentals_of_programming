from collections.abc import Iterator


class StepRangeIterator(Iterator[int]):
    def __init__(self, start: int, stop: int, step: int) -> None:
        self.current, self.stop, self.step = start, stop, step

    def __iter__(self) -> 'StepRangeIterator':
        return self

    def __next__(self) -> int:
        if (self.step > 0 and self.current >= self.stop) or (self.step < 0 and self.current <= self.stop):
            raise StopIteration
        value = self.current
        self.current += self.step
        return value


class StepRange:
    def __init__(self, start: int, stop: int, step: int = 1) -> None:
        if step == 0:
            raise ValueError('Step must not be zero')
        self.start, self.stop, self.step = start, stop, step

    def __iter__(self) -> StepRangeIterator:
        return StepRangeIterator(self.start, self.stop, self.step)

    def __len__(self) -> int:
        distance = (self.stop - self.start) * (1 if self.step > 0 else -1)
        return max(0, (distance + abs(self.step) - 1) // abs(self.step))

    def __contains__(self, value: object) -> bool:
        if not isinstance(value, int):
            return False
        bounded = self.start <= value < self.stop if self.step > 0 else self.stop < value <= self.start
        return bounded and (value - self.start) % self.step == 0

    def __repr__(self) -> str:
        return f'StepRange({self.start}, {self.stop}, {self.step})'


if __name__ == '__main__':
    for args in [(2,11,3),(0,5,1),(5,0,-1),(0,0,1),(0,5,-1)]:
        r = StepRange(*args)
        print(r, list(r), len(r), list(r))
    a, b = iter(StepRange(2,11,3)), iter(StepRange(2,11,3))
    r = StepRange(2,11,3)
    a, b = iter(r), iter(r)
    print('Initial:', a.current, b.current)
    for it in (a,b,a,b,a,b):
        print('Next:', next(it), 'State:', a.current,b.current)
    try:
        StepRange(0,5,0)
    except ValueError as error:
        print(error)
    r = StepRange(0, 1000000, 2)
    target = 999998
    print('Direct membership:', target in r)
    count = 0
    for value in r:
        count += 1
        if value == target:
            break
    print('Sequential comparisons:', count)