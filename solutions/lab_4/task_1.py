from task_2 import StepRange

p
def consume(iterable) -> list:
    result = []
    iterator = iter(iterable)
    while True:
        try:
            result.append(next(iterator))
        except StopIteration:
            return result


def my_enumerate(iterable, start=0):
    iterator = iter(iterable)
    while True:
        try:
            value = next(iterator)
        except StopIteration:
            return
        yield start, value
        start += 1


def my_zip(first, second):
    a, b = iter(first), iter(second)
    while True:
        try:
            x, y = next(a), next(b)
        except StopIteration:
            return
        yield x, y


if __name__ == '__main__':
    values = [10,20,30]
    iterator = iter(values)
    print(iterator is values)
    print(iter(iterator) is iterator)
    print(next(iterator))
    print(next(iterator))
    print(next(iterator))
    try:
        next(iterator)
    except StopIteration as error:
        print(type(error).__name__)
    partial = iter(values)
    next(partial)
    for source in (values, (1,2), 'abc', range(3), partial):
        print('Consume:', consume(source))
    print('List twice:', consume(values), consume(values))
    iterator = iter(values)
    print('Iterator twice:', consume(iterator), consume(iterator))
    for factory in (lambda: [1,2,3], lambda: 'abc', lambda: (x*x for x in range(3)), lambda: StepRange(2,11,3)):
        print('Enumerate:', consume(my_enumerate(factory(), 1)))
        print('Zip:', consume(my_zip(factory(), 'xy')))