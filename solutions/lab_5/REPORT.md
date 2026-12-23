# Лабораторная работа № 5. Итоговое консольное приложение CourseTracker

## 1. Общая информация

**Темы курса:**

1. Типы данных, коллекции, алгоритмы.
2. Классы, объектная и ссылочная модели Python.
3. Итераторы, генераторы и специальные методы.
4. Исключения, файловые операции, JSON и CSV.
5. Декораторы, контекстные менеджеры, логирование и тестирование.

## 2. Цель работы

Разработать многофайловое консольное приложение для управления учебным курсом, регистрации студентов, учета сдачи лабораторных работ и формирования статистики.

## 3. Задачи работы

- разработать модели студента, лабораторной работы и попытки сдачи;
- реализовать регистрацию, поиск, сортировку и построение отчетов;
- применить итераторы, генераторы и специальные методы;
- организовать сохранение данных, импорт и экспорт, откат изменений;
- реализовать интерактивный интерфейс, логирование и анализ памяти;
- провести автоматическое тестирование.

## 4. Ход работы

Приложение реализовано на Python 3.14.10. Исходные коды находятся в пакете `course_tracker`, тесты — в каталоге `tests`. Приложение запускается командой:

```
python -m course_tracker
```

---

## Этап 1. Модели предметной области

В файле `models.py` созданы классы `Student`, `Laboratory` и `Submission`. Декоратор `dataclass` формирует конструктор, метод `__post_init__` проверяет инварианты.

### Часть 1. Модель студента

```python
@dataclass
class Student:
    student_id: str
    full_name: str
    group: str
    registered_at: date = field(default_factory=date.today)
    active: bool = True
```

Идентификатор должен быть непустым и не содержать пробелов, имя очищается методом `strip()`. Дата регистрации и признак активности устанавливаются автоматически.

### Часть 2. Модели лабораторной работы и попытки

Лабораторная работа содержит название, описание, максимальный результат, срок сдачи и теги. Теги нормализуются при создании объекта:

```python
tags = set()
for tag in self.tags:
    tag = tag.strip().casefold()
    if tag:
        tags.add(tag)
self.tags = tags
```

Попытка содержит идентификаторы студента и работы, номер попытки, полученный балл, комментарий, дату и статус. Декоратор `@dataclass(frozen=True)` запрещает обычное присваивание полям созданного объекта. Для изменения статуса используется `dataclasses.replace`.

### Диаграмма классов

```mermaid
classDiagram
    Course "1" --> "*" Student
    Course "1" --> "*" Laboratory
    Course "1" --> "*" Submission
    Submission --> Student : student_id
    Submission --> Laboratory : laboratory_id
    Console --> Course
    class Student {
        student_id
        full_name
        group
        registered_at
        active
    }
    class Laboratory {
        laboratory_id
        title
        description
        max_score
        deadline
        tags
    }
    class Submission {
        student_id
        laboratory_id
        attempt
        score
        submitted_at
        comment
        status
    }
    class Course {
        add_student()
        submit()
        history()
        student_report()
        transaction()
        undo()
    }
```

### Фактический результат

Проверены создание студента, отклонение пустого идентификатора и имени, создание работы и нормализация тегов. Все проверки завершились успешно.

---

## Этап 2. Основной сервис

### Часть 1. Выбор коллекций и регистрация

Класс `Course` из файла `services.py` хранит три основные коллекции:

```python
self.students = {}
self.labs = {}
self.submissions = []
```

| Коллекция | Назначение | Обоснование |
|---|---|---|
| dict | Студенты и лабораторные работы | Уникальные ключи, поиск по ID в среднем O(1) |
| list | Попытки сдачи | Сохранение порядка добавления |
| set | Теги и принятые работы | Уникальность элементов |
| list | История отмены | Стек, использование append и pop |

При добавлении студента проверяется наличие его идентификатора:

```python
def add_student(self, student):
    if student.student_id in self.students:
        raise DuplicateError('Duplicate student identifier')
    self.students[student.student_id] = student
```

По аналогии регистрируются лабораторные работы. Поиск выполняется через проверку подстроки после преобразования текста методом `casefold()`. Сортировка использует `sorted()` с ключом по имени, группе или идентификатору.

### Часть 2. Регистрация попыток

Номер попытки определяется методом `next_attempt`:

```python
def next_attempt(self, student_id, lab_id):
    number = 0
    for submission in self.history(student_id, lab_id):
        if submission.attempt > number:
            number = submission.attempt
    return number + 1
```

**Псевдокод алгоритма:**

```text
Проверить студента, работу и результат
number ← 0
Для каждой попытки выбранного студента по выбранной работе:
    number ← max(number, номер попытки)
Создать попытку с номером number + 1
Добавить попытку в список
```

Время работы алгоритма O(A), дополнительная память O(1), где A — количество попыток. Создание снимка при выполнении изменяющей консольной команды дополнительно требует копирования текущего состояния.

### Часть 3. Расчет статистики

Лучший результат определяется последовательным поиском максимума. Средний — делением суммы баллов на число попыток. Для пустой истории возвращается 0.

```python
def average_score(self, student_id):
    scores = [s.score for s in self.history(student_id)]
    if not scores:
        return 0.0
    return sum(scores) / len(scores)
```

Для получения списка несданных работ используются множества:

```python
completed = set()
for submission in self.history(student_id):
    if submission.status == 'accepted':
        completed.add(submission.laboratory_id)
return sorted(set(self.labs) - completed)
```

**Псевдокод алгоритма:**

```text
completed ← пустое множество
Для каждой попытки студента:
    Если статус accepted:
        Добавить идентификатор работы в completed
Вернуть отсортированный список всех работ за вычетом completed
```

Сложность O(A + L log L), дополнительная память O(L), где L — число лабораторных работ. Лучший и средний результаты учитывают все попытки. Работа считается выполненной при наличии принятой попытки.

Рейтинг строится по убыванию среднего балла. При равном результате на границе рейтинга включаются все студенты с таким баллом.

### Фактический результат

```text
course-tracker> student add s001 "Анна Смирнова" P3120
Студент s001 добавлен.
course-tracker> lab add lab_01 Python 100 2026-10-15 python,Python
Лабораторная работа lab_01 добавлена.
course-tracker> lab add lab_02 "Файлы" 50 2026-10-20 files
Лабораторная работа lab_02 добавлена.
course-tracker> submit s001 lab_01 60 "Первая попытка"
Сохранена попытка № 1.
course-tracker> submit s001 lab_01 90 "Вторая попытка"
Сохранена попытка № 2.
course-tracker> submission accept s001 lab_01 2
Статус попытки изменён.
course-tracker> report student s001
{'attempts': 2,
 'average': 75.0,
 'best': 90.0,
 'completed': 1,
 'distribution': {'0–49%': 0, '50–74%': 1, '75–89%': 0, '90–100%': 1},
 'missing': ['lab_02'],
 'student': 'Анна Смирнова',
 'total': 2}
course-tracker> submit s001 lab_02 51
Ошибка: Score outside laboratory range
```

Получено две попытки, лучший результат 90, средний результат (60 + 90) / 2 = 75. Одна из двух работ выполнена. Попытка с 51 баллом отклонена, поскольку максимальный результат второй работы равен 50.

---

## Этап 3. Итерационная модель

### Часть 1. Специальные методы

```python
def __iter__(self):
    return iter(self.students.values())

def __len__(self):
    return len(self.students)

def __contains__(self, student_id):
    return student_id in self.students
```

Методы позволяют использовать стандартные операции `iter(course)`, `len(course)` и проверку принадлежности через `in`.

### Часть 2. Генератор истории

```python
def history(self, student_id=None, lab_id=None):
    for submission in self.submissions:
        if student_id is not None and submission.student_id != student_id:
            continue
        if lab_id is not None and submission.laboratory_id != lab_id:
            continue
        yield submission
```

Метод последовательно обходит список попыток и пропускает записи, которые не соответствуют фильтрам. Метод `reports()` аналогично формирует отчеты по одному студенту.

### Вопросы для анализа

1. Каждый вызов `iter(course)` создает отдельный итератор, поэтому обходы независимы.
2. Генератор сохраняет состояние между вызовами и выдает очередной элемент через `yield`.
3. Последовательная обработка позволяет избежать создания списка всех строк отчета.

---

## Этап 4. Хранилище и транзакции

### Часть 1. Ссылочная модель

```python
def state(self):
    return deepcopy((self.students, self.labs, self.submissions))

def restore(self, state):
    self.students, self.labs, self.submissions = deepcopy(state)
```

```mermaid
flowchart LR
    C[Course] --> S[Текущее состояние]
    S -->|deepcopy| B[Независимая копия]
    M[Snapshot] --> B
```

Глубокое копирование применяется к коллекциям и вложенным объектам. В снимке сохраняются прежние значения полей студентов.

### Часть 2. Транзакция и отмена

```python
@contextmanager
def transaction(self):
    before = self.state()
    try:
        yield
    except Exception:
        self.restore(before)
        raise
    else:
        if before != (self.students, self.labs, self.submissions):
            self._undo.append(before)
```

Перед выполнением изменяющей команды создается снимок. При исключении восстанавливается прежнее состояние. После успешного изменения копия сохраняется в стеке `_undo`. Команда `undo` извлекает последний снимок через `pop()`. Ручной снимок хранится отдельно.

### Часть 3. Атомарное сохранение

Модуль `storage.py` преобразует объекты в словари через `asdict()`. Даты записываются в формате ISO, множества преобразуются в списки. Запись выполняется во временный файл в том же каталоге:

```python
json.dump(data, file, default=encode, ensure_ascii=False, indent=2)
file.flush()
os.fsync(file.fileno())
os.replace(temp, path)
```

В завершение временный файл удаляется, если остался после ошибки. При загрузке данные преобразуются обратно в объекты с проверкой инвариантов и ссылок.

### Часть 4. Импорт и экспорт

CSV читается построчно с помощью `csv.DictReader`. Каждая строка проверяется отдельно, ошибки учитываются вместе с номерами строк. Корректные строки сохраняются.

Экспорт отчетов выполняется в JSON и CSV. Полное состояние курса сохраняется в `data/course.json`.

### Фактический результат

```text
course-tracker> snapshot create
Снимок создан.
course-tracker> student deactivate s001
Статус изменён.
course-tracker> undo
Изменение отменено.
course-tracker> import students data/students.csv
Принято: 2, отклонено: 1
Row 3: Duplicate student identifier
course-tracker> export json exports/report.json
Отчёт экспортирован.
course-tracker> export csv exports/report.csv
Отчёт экспортирован.
course-tracker> save
Данные сохранены.
course-tracker> exit
Работа завершена.
```

После отмены студент был активен. CSV содержал две корректные записи и одну запись с повторным идентификатором. Обе корректные записи были импортированы. При повторном запуске отчет студента сохранил две попытки, средний результат 75 и лучший результат 90.

---

## Этап 5. Интерактивный интерфейс

### Часть 1. Обработка команд

В файле `cli.py` реализована консольная оболочка. Для разбора строк с кавычками используется `shlex.split()`, для выбора обработчика — `match/case`.

```python
args = shlex.split(line)
c = self.course
if not args:
    return True

match args:
    case ['help']:
        print(HELP)
    case ['exit']:
        save(c, self.path)
        print('Работа завершена.')
        return False
```

Изменяющие команды используют транзакцию, операции поиска и статистики вызывают методы класса `Course`.

### Часть 2. Иерархия исключений

```text
Exception
└── CourseError
    ├── ValidationError
    │   └── DuplicateError
    └── NotFoundError
```

Ошибки предметной области, формата аргументов и файловых операций обрабатываются в основном цикле:

```python
try:
    if not console.execute(line):
        break
except (CourseError, OSError, ValueError) as error:
    print(f'Ошибка: {error}')
```

### Архитектура приложения

```mermaid
flowchart TD
    MAIN[__main__] --> CLI[cli]
    CLI --> S[services]
    CLI --> ST[storage]
    CLI --> MEM[memory]
    CLI --> M[models]
    S --> M
    ST --> M
    S --> E[exceptions]
    M --> E
    ST --> E
    CLI --> E
```

### Фактический результат

Проверено создание студента и работ, регистрация и принятие попыток, получение отчета, сообщение о недопустимой оценке, сохранение и завершение. После ошибочного ввода приложение продолжило прием команд.

---

## Этап 6. Инженерные механизмы

### Часть 1. Декоратор журналирования

Декоратор `logged` оборачивает обработчик команды. При успешном выполнении в журнал записывается информационное сообщение, при исключении — предупреждение.

```python
def logged(function):
    def wrapper(self, line):
        try:
            result = function(self, line)
        except Exception:
            logger.warning('Command failed: %s', line, exc_info=True)
            raise
        logger.info('Command completed: %s', line)
        return result
    return wrapper
```

Журнал записывается в `data/course.log`.

### Часть 2. Исследование потребления памяти

Для анализа использованы `sys.getsizeof()` и `tracemalloc`. В эксперименте создано 200 студентов и 200 попыток по одной лабораторной работе. Сумма средних результатов вычислялась двумя способами:

```python
list_total = total_score(list(course.reports()))
generator_total = total_score(course.reports())
```

### Фактический результат

| Способ | Сумма средних баллов | Дополнительная пиковая память, байт |
|---|---:|---:|
| Список | 16000 | 112848 |
| Генератор | 16000 | 1240 |

Результаты вычисления совпали. При использовании генератора не создается список всех строк отчета. Размер внешних коллекций и показатели отслеживаемой памяти выводятся командой `memory`, сравнение способов — командой `memory profile`.

### Часть 3. Автоматическое тестирование

Использован pytest. Тесты размещены в двух файлах, отдельные классы и методы проверяются прямыми вызовами. Запуск:

```
python -m pytest -q
```

| Тест | Проверяемое поведение | Результат |
|---|---|---|
| test_student | Создание студента | PASSED |
| test_invalid_student | Пустой ID или имя | PASSED |
| test_lab | Создание работы и нормализация тегов | PASSED |
| test_duplicate | Повторная регистрация | PASSED |
| test_invalid_score | Балл вне диапазона | PASSED |
| test_best | Номера попыток и лучший результат | PASSED |
| test_average | Средний балл | PASSED |
| test_missing | Несданные работы | PASSED |
| test_snapshot_and_undo | Снимок и отмена | PASSED |
| test_rollback | Откат при исключении | PASSED |

### Фактический результат

```text
..........                                                               [100%]
10 passed in 0.01s
```

### Исправленные дефекты

1. Ограничение оценки значением 100 из модели предыдущей лабораторной не учитывало произвольный максимальный результат работы. Проверка перенесена в `Course.submit`, где доступно поле `max_score` выбранной лабораторной работы.
2. Поверхностное копирование словаря оставляло бы общими изменяемые объекты студентов, из-за чего изменение активности отражалось бы в снимке. Для независимых снимков применено `deepcopy()`, восстановление проверено тестом.

## 5. Вывод

В ходе лабораторной работы разработано многофайловое консольное приложение CourseTracker. Реализованы регистрация студентов и работ, история сдач, поиск, статистика, импорт и экспорт, сохранение данных, снимки состояния и отмена изменений. Применены классы, коллекции, итераторы, генераторы, исключения, декораторы и контекстные менеджеры. Эксперимент подтвердил снижение дополнительной памяти при ленивом формировании отчетов. Все десять модульных тестов завершились успешно.
