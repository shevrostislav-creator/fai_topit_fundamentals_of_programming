# CourseTracker

Консольное приложение для управления студентами, лабораторными работами и попытками сдачи. Требуется Python 3.10+.

## Запуск

Из каталога solutions/lab_5:

```
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m course_tracker
python -m pytest -q
```

## Команды

```
help
exit
save
student add s001 "Анна Смирнова" P3120
student list [name|group|id]
student show s001
student activate s001
student deactivate s001
student search смир
lab add lab_01 "Базовые типы" 100 2026-10-15 python,types "Описание"
lab list
lab show lab_01
lab search python
submit s001 lab_01 87.5 "Первая попытка"
submission accept s001 lab_01 1
submission reject s001 lab_01 1 "Причина"
history s001
report student s001
report group
report lab lab_01
report missing
top 5
import students data/students.csv
import submissions data/submissions.csv
export json exports/report.json
export csv exports/report.csv
snapshot create
snapshot restore
undo
memory
memory profile
```

## Данные

JSON состояния содержит массивы students, labs, submissions. Даты записываются в ISO 8601, теги — массив строк. Импорт CSV студентов: student_id,full_name,group. Импорт CSV попыток: student_id,laboratory_id,score,comment. Экспорт содержит статистику студентов и списки несданных работ. Кодировка UTF-8. Данные и журнал находятся в каталоге data.

## Архитектура

models — dataclass-модели и инварианты; services — коллекции, поиск, статистика, транзакции; storage — JSON и CSV; memory — измерения памяти; cli — разбор команд, ввод и вывод; exceptions — ошибки предметной области.

## Ограничения

Приложение рассчитано на один процесс. История undo и ручной снимок живут до конца сеанса. Дедлайн хранится для информации. Выполненной считается принятая работа; лучший и средний результаты учитывают все попытки. Рейтинг использует средний балл по попыткам. Для пустой истории статистика равна нулю. Деактивированные студенты сохраняются в отчётах.
