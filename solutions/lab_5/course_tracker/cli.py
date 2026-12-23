import logging
import shlex
import tracemalloc
from datetime import date
from pathlib import Path
from pprint import pprint

from .exceptions import CourseError, ValidationError
from .memory import memory_report, profile
from .models import Student, Laboratory
from .services import Course
from .storage import load, save, import_csv, export_report

HELP = """help | exit | save
student add ID "NAME" GROUP | list [name|group|id] | show ID
student activate ID | deactivate ID | search QUERY
lab add ID "TITLE" MAX YYYY-MM-DD tags ["DESCRIPTION"]
lab list | show ID | search QUERY
submit STUDENT LAB SCORE ["COMMENT"]
submission accept STUDENT LAB ATTEMPT
submission reject STUDENT LAB ATTEMPT ["COMMENT"]
history STUDENT
report student ID | group | lab ID | missing
top N
import students PATH | import submissions PATH
export json PATH | export csv PATH
snapshot create | snapshot restore | undo
memory | memory profile"""
logger = logging.getLogger(__name__)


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


class Console:
    def __init__(self, course, path):
        self.course = course
        self.path = path

    @logged
    def execute(self, line):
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
            case ['save']:
                save(c, self.path)
                print('Данные сохранены.')
            case ['student', 'add', sid, name, group]:
                with c.transaction():
                    c.add_student(Student(sid, name, group))
                print(f'Студент {sid} добавлен.')
            case ['student', 'list']:
                pprint(c.list_students())
            case ['student', 'list', sort]:
                pprint(c.list_students(sort))
            case ['student', 'show', sid]:
                print(c.get_student(sid))
            case ['student', action, sid] if action in {'activate', 'deactivate'}:
                with c.transaction():
                    c.get_student(sid).active = action == 'activate'
                print('Статус изменён.')
            case ['student', 'search', query]:
                pprint(c.search_students(query))
            case ['lab', 'add', lid, title, maximum, deadline, tags, *description] if len(description) <= 1:
                text = ''
                if description:
                    text = description[0]
                lab = Laboratory(lid, title, float(maximum), date.fromisoformat(deadline),
                                 set(tags.split(',')), text)
                with c.transaction():
                    c.add_lab(lab)
                print(f'Лабораторная работа {lid} добавлена.')
            case ['lab', 'list']:
                pprint(list(c.labs.values()))
            case ['lab', 'show', lid]:
                print(c.get_lab(lid))
            case ['lab', 'search', query]:
                pprint(c.search_labs(query))
            case ['submit', sid, lid, score, *comment] if len(comment) <= 1:
                text = ''
                if comment:
                    text = comment[0]
                with c.transaction():
                    s = c.submit(sid, lid, float(score), text)
                print(f'Сохранена попытка № {s.attempt}.')
            case ['submission', action, sid, lid, number, *comment] if action in {'accept', 'reject'} and len(comment) <= 1:
                status = 'accepted'
                if action == 'reject':
                    status = 'rejected'
                text = None
                if comment:
                    text = comment[0]
                with c.transaction():
                    c.set_status(sid, lid, int(number), status, text)
                print('Статус попытки изменён.')
            case ['history', sid]:
                c.get_student(sid)
                pprint(list(c.history(sid)))
            case ['report', 'student', sid]:
                pprint(c.student_report(sid))
            case ['report', 'group']:
                pprint(c.summary())
                pprint(list(c.reports()))
            case ['report', 'lab', lid]:
                pprint(c.summary(lid))
            case ['report', 'missing']:
                pprint({s.student_id: c.missing(s.student_id) for s in c})
            case ['top', limit]:
                pprint(c.top(int(limit)))
            case ['import', kind, path]:
                with c.transaction():
                    accepted, errors = import_csv(c, kind, path)
                print(f'Принято: {accepted}, отклонено: {len(errors)}')
                print('\n'.join(errors))
            case ['export', kind, path]:
                export_report(c, kind, path)
                print('Отчёт экспортирован.')
            case ['snapshot', 'create']:
                c.snapshot_create()
                print('Снимок создан.')
            case ['snapshot', 'restore']:
                c.snapshot_restore()
                print('Снимок восстановлен.')
            case ['undo']:
                c.undo()
                print('Изменение отменено.')
            case ['memory']:
                pprint(memory_report(c))
            case ['memory', 'profile']:
                pprint(profile(c))
            case _:
                raise ValidationError('Неизвестная команда или неверные аргументы. Введите help.')
        return True


def main():
    path = Path('data/course.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename='data/course.log', level=logging.INFO,
                        format='%(asctime)s %(levelname)s %(message)s', encoding='utf-8')
    tracemalloc.start()
    course = Course()
    try:
        load(course, path)
    except (CourseError, OSError, ValueError, KeyError, TypeError) as error:
        print(f'Не удалось загрузить данные: {error}')
        return
    console = Console(course, path)
    print('CourseTracker 1.0\nВведите help для просмотра команд.\n')
    while True:
        try:
            line = input('course-tracker> ')
        except (EOFError, KeyboardInterrupt):
            line = 'exit'
        try:
            if not console.execute(line):
                break
        except (CourseError, OSError, ValueError) as error:
            print(f'Ошибка: {error}')
