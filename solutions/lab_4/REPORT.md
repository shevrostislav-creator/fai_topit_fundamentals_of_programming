# Лабораторная работа № 4. Итераторы, генераторы и объектная модель Python

## 1. Общая информация

**Темы курса:**

1. Протокол итерации, генераторы, включения.
2. Классы, композиция, наследование и специальные методы.

## 2. Цель работы

Изучить механизм цикла `for`, создание ленивых последовательностей и проектирование типов, совместимых со стандартными протоколами Python.

## 3. Задачи работы

- исследовать протокол итерации и обработку StopIteration;
- реализовать независимые итераторы и ленивые генераторы;
- применять включения и исследовать потребление памяти;
- разработать объектную модель сдачи лабораторных работ;
- применять композицию, наследование и специальные методы Python.

## 4. Ход работы

Эксперименты выполнены на Python 3.13.5. Каждый файл запущен отдельно; ниже приведены фактические результаты. Полные исходные коды находятся в отдельных файлах `task_1.py`–`task_5.py`; в отчете приведены только фрагменты, необходимые для анализа.


---

## Задание 1. Протокол итерации

**Прогноз:** `iter(list)` создаст отдельный объект, а `iter(iterator)` вернет его самого. Четвертый вызов `next()` вызовет `StopIteration`. Повторный обход списка возможен, а исчерпанного итератора — нет.

Функция `consume` использует цикл `while`, `iter`, `next` и обработку исключения. Намеренно ошибочный вызов закомментирован; исключение дополнительно воспроизводится безопасно в `try/except`. Аналоги `enumerate` и `zip` используют тот же протокол, причем `my_zip` прекращает выдачу пар при исчерпании любого источника.

### Эксперимент A. Ручной обход

В файле `task_1.py` исследуем следующий фрагмент:

```python
values = [10,20,30]
iterator = iter(values)
print(iterator is values)
print(iter(iterator) is iterator)
print(next(iterator))
print(next(iterator))
print(next(iterator))
# next(iterator)  # StopIteration
```

### Эксперимент B. Функция consume

```python
iterator = iter(iterable)
while True:
    try:
        result.append(next(iterator))
    except StopIteration:
        return result
```

Список `result` первоначально пуст. Исключение завершает накопление без цикла `for`.

### Практическое расширение: аналоги enumerate и zip

В `my_enumerate` после получения элемента выполняются `yield start, value` и `start += 1`. В `my_zip` используется следующий фрагмент:

```python
try:
    x, y = next(a), next(b)
except StopIteration:
    return
yield x, y
```

**Прогноз:** нумерация начнется с 1, а пары будут выдаваться до исчерпания короткого источника.

### Фактический результат

```text
False
True
10
20
30
StopIteration
Consume: [10, 20, 30]
Consume: [1, 2]
Consume: ['a', 'b', 'c']
Consume: [0, 1, 2]
Consume: [20, 30]
List twice: [10, 20, 30] [10, 20, 30]
Iterator twice: [10, 20, 30] []
Enumerate: [(1, 1), (2, 2), (3, 3)]
Zip: [(1, 'x'), (2, 'y')]
Enumerate: [(1, 'a'), (2, 'b'), (3, 'c')]
Zip: [('a', 'x'), ('b', 'y')]
Enumerate: [(1, 0), (2, 1), (3, 4)]
Zip: [(0, 'x'), (1, 'y')]
Enumerate: [(1, 2), (2, 5), (3, 8)]
Zip: [(2, 'x'), (5, 'y')]
```

### Вопросы для анализа

1. `iter()` возвращает итератор, поддерживающий `__next__()` и `__iter__()`.
2. После исчерпания `next()` должен возбуждать `StopIteration`, в том числе при повторных вызовах.
3. Итератор возвращает себя, чтобы сохранять текущее состояние при передаче в цикл `for`.

Результаты подтверждают прогноз: список создает новый итератор при каждом обходе, а частично использованный итератор выдает только оставшиеся элементы. Проверены список, кортеж, строка, range, генератор и StepRange.


---

## Задание 2. Собственный итератор

**Прогноз:** положительный и отрицательный шаги дадут последовательности без включения правой границы; пустые диапазоны не дадут элементов. Два итератора будут независимы.

`StepRange` хранит три параметра, а `StepRangeIterator` — текущее значение и границы. Длина вычисляется округлением расстояния вверх после деления на модуль шага. Принадлежность проверяется границами и остатком от деления.

### Часть 1. Создание независимого итератора

Ключевой метод класса `StepRange`:

```python
def __iter__(self) -> StepRangeIterator:
    """Create an independent iterator."""
    return StepRangeIterator(self.start, self.stop, self.step)
```

В `__next__` проверяется граница с учетом знака шага, после чего возвращается текущее значение и состояние сдвигается на шаг.

### Часть 2. Проверка принадлежности

```python
bounded = self.start <= value < self.stop if self.step > 0 else self.stop < value <= self.start
return bounded and (value - self.start) % self.step == 0
```

**Прогноз:** число 999998 принадлежит диапазону с шагом 2; последовательный поиск проверит все 500 000 элементов, а арифметическая проверка не потребует обхода.

### Фактический результат

```text
StepRange(2, 11, 3) [2, 5, 8] 3 [2, 5, 8]
StepRange(0, 5, 1) [0, 1, 2, 3, 4] 5 [0, 1, 2, 3, 4]
StepRange(5, 0, -1) [5, 4, 3, 2, 1] 5 [5, 4, 3, 2, 1]
StepRange(0, 0, 1) [] 0 []
StepRange(0, 5, -1) [] 0 []
Initial: 2 2
Next: 2 State: 5 2
Next: 2 State: 5 5
Next: 5 State: 8 5
Next: 5 State: 8 8
Next: 8 State: 11 8
Next: 8 State: 11 11
Step must not be zero
Direct membership: True
Sequential comparisons: 500000
```

### Схема состояния независимых итераторов

```mermaid
flowchart LR
    R[StepRange 2,11,3] --> A[Iterator A]
    R --> B[Iterator B]
```

| Шаг | Возвращенное значение | Следующее A | Следующее B |
|---|---:|---:|---:|
| Начало | — | 2 | 2 |
| next(A) | 2 | 5 | 2 |
| next(B) | 2 | 5 | 5 |
| next(A) | 5 | 8 | 5 |
| next(B) | 5 | 8 | 8 |
| next(A) | 8 | 11 | 8 |
| next(B) | 8 | 11 | 11 |

Прямой поиск требует постоянного числа арифметических операций O(1), тогда как последовательный поиск последнего элемента выполнил 500 000 сравнений (O(n)).

### Вопросы для анализа

1. Отдельное состояние позволяет независимо обходить один диапазон, включая вложенные циклы.
2. Один общий изменяемый итератор приводил бы к совместному продвижению и невозможности повторного обхода после исчерпания.
3. Память диапазона и одного итератора — O(1) относительно числа элементов (при фиксированном размере чисел).


---

## Задание 3. Генераторы и ленивый конвейер

**Прогноз:** пустая строка и значение 100 будут исключены, а повторный обход исчерпанного генератора даст пустой список.

Выбраны границы [9, 15] и окно из двух элементов, поскольку условие не задает их численно. Для сравнения памяти используются одинаковые 100 000 измерений и окно из трех элементов.

```mermaid
flowchart LR
    A[Strings] --> B[read_measurements]
    B --> C[filter_range]
    C --> D[moving_average]
    D --> E[Consumer]
```

Окно реализовано через deque и накопительную сумму; удаление старого элемента выполняется до добавления нового. `take`, `drop`, `batch` не материализуют весь источник.

### Часть 1. Построение конвейера

```python
return moving_average(filter_range(read_measurements(lines), 9, 15), 2)
```

Фрагмент скользящего окна:

```python
if len(window) == window_size:
    total -= window.popleft()
window.append(value)
total += value
if len(window) == window_size:
    yield total / window_size
```

### Часть 2. Включения и генераторные выражения

```python
[x*x for x in range(1,21) if x%2==0]
{len(s) for s in raw_lines if s}
{x:x*x for x in range(1,11)}
sum(x*x for x in range(100000))
```

### Практическое расширение: пакеты и исследование памяти

```python
list(batch(take(3, drop(1, pipeline(raw_lines))),2))
```

Для измерения пика используется `tracemalloc.get_traced_memory()[1]`. Оба сценария обрабатывают одинаковые данные и суммируют результаты, не сохраняя итоговый список в ленивом варианте.

**Прогноз:** результаты вычислений совпадут, но пиковая память спискового варианта будет существенно больше.

### Фактический результат

```text
First two: 11.25 12.0
Remaining: [12.25, 11.25]
Exhausted: []
New pipeline: [11.25, 12.0, 12.25, 11.25]
Source: ['10.0', '', '12.5', '100.0', '11.5', '13.0', '9.5']
Squares: [4, 16, 36, 64, 100, 144, 196, 256, 324, 400]
Lengths: [3, 4, 5]
Dictionary: {1: 1, 2: 4, 3: 9, 4: 16, 5: 25, 6: 36, 7: 49, 8: 64, 9: 81, 10: 100}
Generator sum: 333328333350000
Batches: [(12.0, 12.25), (11.25,)]
Window size must be positive
Lazy: 4999850001.0 Peak bytes: 2516
Eager: 4999850001.0 Peak bytes: 12592554
```

### Анализ результатов

После фильтрации остаются 10, 12.5, 11.5, 13, 9.5. Средние соседних пар: 11.25, 12, 12.25, 11.25. Первые два извлекаются через next, оставшиеся — через list. Новый конвейер начинает вычисления заново. Исходные строки не изменяются.

Включения list/set/dict вычисляются сразу и хранят результаты; генераторное выражение вычисляет очередное значение по запросу. Полный обход требует O(n) времени в обоих случаях, но генератор не хранит все результаты. Скользящее окно требует O(w) памяти, где w — размер окна. Пакеты требуют O(size). Проверка неверного окна происходит при начале обхода, поскольку тело генератора выполняется лениво.

| Сценарий | Пиковая память, байт | Пиковая память, КиБ |
|---|---:|---:|
| Ленивый | 2516 | 2.46 |
| Списковый | 12592554 | 12297.42 |

Пик спискового варианта в 5005.0 раза больше.

Сравнение tracemalloc показывает пиковые выделения Python, а не полный расход памяти процесса. Оба варианта вычисляют одинаковую сумму; списковый вариант хранит промежуточные коллекции O(n), ленивый — только окно и состояния генераторов. Числа могут различаться между запусками.


---

## Задание 4. Модель предметной области

**Прогноз:** студент будет хранить собственные попытки, курс — зарегистрированных студентов; сортировка не изменит исходный порядок. Некорректные попытки и дубли идентификаторов будут отклонены.

Используем неизменяемый dataclass для Submission, свойства и альтернативный конструктор для Student, словарь для Course. Средняя оценка считается по всем попыткам, при отсутствии попыток равна 0; отсутствие оценки по конкретной работе обозначается None. Рейтинг строится по средней оценке с разрешением равенства по идентификатору.

### Часть 1. Проверка инвариантов Submission

```python
if not self.student_id.strip() or not self.laboratory_id.strip():
    raise ValueError('Identifiers must not be empty')
if self.attempt <= 0 or not 0 <= self.score <= 100:
    raise ValueError('Invalid attempt or score')
```

### Часть 2. Инкапсуляция и сортировка работ

```python
@property
def submissions(self) -> tuple[Submission, ...]:
    """Return a read-only snapshot."""
    return tuple(self._submissions)
```

Для сортировки используется `sorted(self, key=lambda s: (s.attempt, s.score))`. Исходный список не изменяется.

### Часть 3. Регистрация и рейтинг студентов

Метод `submit` передает работу зарегистрированному студенту:

```python
self.get_student(submission.student_id).add_submission(submission)
```

**Прогноз:** средняя оценка S1 составит (95 + 75) / 2 = 85, лучшая — 95. В рейтинге S3 с оценкой 90 будет первым, при равенстве средних S1 и S2 порядок определяется идентификатором.

### Фактический результат

```text
Course: 3 True False
Students: ['Alice Smith', 'Bob Jones', 'Carol Lee']
Alice Smith (S1): 2 attempts, average 85.00
Student(student_id='S1', name='Alice Smith', submissions=(Submission(student_id='S1', laboratory_id='L1', attempt=2, score=95, comment=''), Submission(student_id='S1', laboratory_id='L1', attempt=1, score=75, comment='')))
Best: 95 Missing: None
Attempts: 2 [Submission(student_id='S1', laboratory_id='L1', attempt=2, score=95, comment=''), Submission(student_id='S1', laboratory_id='L1', attempt=1, score=75, comment='')]
Sorted: [Submission(student_id='S1', laboratory_id='L1', attempt=1, score=75, comment=''), Submission(student_id='S1', laboratory_id='L1', attempt=2, score=95, comment='')]
Original: (Submission(student_id='S1', laboratory_id='L1', attempt=2, score=95, comment=''), Submission(student_id='S1', laboratory_id='L1', attempt=1, score=75, comment=''))
Equality: True
Top: ['S3', 'S1', 'S2']
Rejected: Identifiers must not be empty
Rejected: Invalid attempt or score
Rejected: Invalid attempt or score
Rejected: Submission belongs to another student
Rejected: Duplicate student identifier
ID validation: True False
```

### Диаграмма классов

```mermaid
classDiagram
    Course *-- "0..*" Student
    Student *-- "0..*" Submission
    class Course {
        +add_student(student)
        +submit(submission)
        +top_students(limit)
    }
    class Student {
        +student_id
        +name
        +submissions
        +average_score
        +best_score(laboratory_id)
    }
    class Submission {
        +student_id: str
        +laboratory_id: str
        +attempt: int
        +score: float
        +comment: str
    }
```

Композиция выражает отношения «курс содержит студентов» и «студент содержит работы». Student не является разновидностью Submission, поэтому наследование между ними нарушило бы смысл модели.

| Класс | Инварианты |
|---|---|
| Submission | Непустые идентификаторы, положительная попытка, оценка 0–100; frozen защищает поля от изменения |
| Student | Непустое имя, идентификатор без пробелов, работы принадлежат этому студенту; наружу возвращается кортеж |
| Course | Уникальность идентификаторов, сдача только зарегистрированным студентом |

`len(student)` вызывает `__len__`, `iter(student)` — `__iter__`, а `'S1' in course` — `__contains__`. Dataclass автоматически реализует сравнение по полям. `sorted` формирует новый список, не переставляя исходные работы.


---

## Задание 5. Расширяемый журнал учебного курса

**Прогноз:** журнал сохранит порядок добавления, поддержит индекс, срез и повторный обход представлений. Новый DeadlineEvent будет отображаться без изменения render_timeline.

Создаем три объекта Student, четыре события сдачи, три посещения, три комментария и одно событие срока сдачи (всего 11). Для демонстрации использованы вымышленные имена и дата срока сдачи.

### Часть 1. Полиморфная обработка событий

```python
def render_timeline(events: Iterable[CourseEvent]) -> str:
    """Render events using their common interface."""
    return '\n'.join(f'{e.created_at.isoformat()} | {e.describe()}' for e in events)
```

### Часть 2. Ленивое представление оценок

Фрагмент метода `ScoreView.__iter__`:

```python
for event in self._journal:
    if isinstance(event, SubmissionEvent):
        yield event.submission.score
```

### Практическое расширение: DeadlineEvent и фильтрация

```python
view = FilteredJournalView(journal,is_attendance)
FilteredJournalView(journal,lambda e: e.student_id == 'S2')
```

**Прогноз:** новый тип события появится во временной шкале без изменения функции отображения; повторный обход представления посещений даст те же три события.

### Фактический результат

```text
Students: 3
Course journal: 11 events
CourseJournal(events=['S1: attended Python', 'S1: feedback: Keep practicing', 'S2: attended Python', 'S2: feedback: Keep practicing', 'S3: attended Python', 'S3: feedback: Keep practicing', 'S1: L1, attempt 1, score 75', 'S1: L1, attempt 2, score 95', 'S2: L1, attempt 1, score 85', 'S3: L1, attempt 1, score 90', 'S1: L2 deadline 2026-12-15'])
Summary: {'AttendanceEvent': 3, 'CommentEvent': 3, 'SubmissionEvent': 4, 'DeadlineEvent': 1}
First: S1: attended Python
Slice: ['S1: feedback: Keep practicing', 'S2: attended Python', 'S2: feedback: Keep practicing']
Student events: ['S1: attended Python', 'S1: feedback: Keep practicing', 'S1: L1, attempt 1, score 75', 'S1: L1, attempt 2, score 95', 'S1: L2 deadline 2026-12-15']
Submission events: ['S1: L1, attempt 1, score 75', 'S1: L1, attempt 2, score 95', 'S2: L1, attempt 1, score 85', 'S3: L1, attempt 1, score 90']
Timeline:
2026-12-08T12:56:02.896059+00:00 | S1: attended Python
2026-12-08T12:56:02.896074+00:00 | S1: feedback: Keep practicing
2026-12-08T12:56:02.896085+00:00 | S2: attended Python
2026-12-08T12:56:02.896088+00:00 | S2: feedback: Keep practicing
2026-12-08T12:56:02.896092+00:00 | S3: attended Python
2026-12-08T12:56:02.896095+00:00 | S3: feedback: Keep practicing
2026-12-08T12:56:02.896110+00:00 | S1: L1, attempt 1, score 75
2026-12-08T12:56:02.896114+00:00 | S1: L1, attempt 2, score 95
2026-12-08T12:56:02.896117+00:00 | S2: L1, attempt 1, score 85
2026-12-08T12:56:02.896118+00:00 | S3: L1, attempt 1, score 90
2026-12-08T12:56:02.896119+00:00 | S1: L2 deadline 2026-12-15
Scores: [75, 95, 85, 90] [75, 95, 85, 90]
Statistics: 75 95 86.25
Named filter: ['S1: attended Python', 'S2: attended Python', 'S3: attended Python']
Repeated: ['S1: attended Python', 'S2: attended Python', 'S3: attended Python']
Lambda filter: ['S2: attended Python', 'S2: feedback: Keep practicing', 'S2: L1, attempt 1, score 85']
```

### Архитектура

```mermaid
classDiagram
    CourseEvent <|-- SubmissionEvent
    CourseEvent <|-- AttendanceEvent
    CourseEvent <|-- CommentEvent
    CourseEvent <|-- DeadlineEvent
    CourseJournal *-- "0..*" CourseEvent
    SubmissionEvent --> Submission
    ScoreView --> CourseJournal
    FilteredJournalView --> CourseJournal
    class CourseEvent {
        <<abstract>>
        +created_at
        +student_id
        +describe()
    }
    class CourseJournal {
        +add(event)
        +summary()
        +events_for_student(student_id)
        +events_by_type(event_type)
    }
```

| Механизм | Применение | Причина |
|---|---|---|
| Наследование | CourseEvent и четыре наследника | Общий интерфейс и время создания, полиморфный describe |
| Композиция | Журнал содержит события; SubmissionEvent содержит Submission; представления используют журнал | Повторное использование объектов без ложного отношения «является» |
| Протоколы Python | __iter__, __len__, __getitem__, __str__, __repr__ | Совместимость со стандартными операциями |

`render_timeline` вызывает общий метод describe без проверки конкретного класса. `ScoreView` и `FilteredJournalView` создают новый генератор при каждом обходе, поэтому повторно используемы и не копируют журнал. Проверка типа в ScoreView служит именно отбору результатов. Срез возвращает кортеж, summary — новый словарь счетчиков, не внутренний список. Время создания записывается в UTC; при повторном запуске временные метки изменятся.

Статистика по четырем оценкам: минимум 75, максимум 95, среднее 86.25. Две попытки S1 по L1 отражены отдельными событиями. Фильтрация именованной функцией выбирает посещения, lambda — события S2.


---

## 5. Вывод

В ходе лабораторной работы изучены iterable и iterator, ручной обход, StopIteration, генераторы и включения. Реализованы независимые итераторы, ленивый конвейер, объектная модель и расширяемый журнал. Эксперимент tracemalloc подтвердил преимущество ленивой обработки по памяти. Python Data Model связывает специальные методы с операциями языка: for и iter используют __iter__, next — __next__, len — __len__, in — __contains__, индексация — __getitem__. Наследование обеспечивает полиморфизм событий, композиция описывает отношения между объектами, а протоколы позволяют использовать стандартные операции без привязки к конкретному классу. Все пять сценариев завершились без ошибок.