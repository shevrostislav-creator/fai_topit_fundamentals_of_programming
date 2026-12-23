from datetime import date

import pytest

from course_tracker.exceptions import ValidationError
from course_tracker.models import Student, Laboratory
from course_tracker.services import Course


def make_course():
    course = Course()
    course.add_student(Student('s001', 'Анна', 'P3120'))
    course.add_lab(Laboratory('lab_01', 'Python', 100, date(2026, 10, 15)))
    return course


def test_duplicate():
    course = make_course()
    with pytest.raises(ValidationError):
        course.add_student(Student('s001', 'Иван', 'P3120'))


def test_invalid_score():
    course = make_course()
    with pytest.raises(ValidationError):
        course.submit('s001', 'lab_01', 101)


def test_best():
    course = make_course()
    course.submit('s001', 'lab_01', 60)
    assert course.submit('s001', 'lab_01', 90).attempt == 2
    assert course.best_score('s001') == 90


def test_average():
    course = make_course()
    course.submit('s001', 'lab_01', 60)
    course.submit('s001', 'lab_01', 90)
    assert course.average_score('s001') == pytest.approx(75)


def test_missing():
    course = make_course()
    assert course.missing('s001') == ['lab_01']
    course.submit('s001', 'lab_01', 90)
    course.set_status('s001', 'lab_01', 1, 'accepted')
    assert course.missing('s001') == []


def test_snapshot_and_undo():
    course = make_course()
    course.snapshot_create()
    with course.transaction():
        course.submit('s001', 'lab_01', 90)
    course.undo()
    assert list(course.history()) == []
    with course.transaction():
        course.get_student('s001').active = False
    course.snapshot_restore()
    assert course.get_student('s001').active


def test_rollback():
    course = make_course()
    with pytest.raises(ValidationError):
        with course.transaction():
            course.submit('s001', 'lab_01', 90)
            course.submit('s001', 'lab_01', 101)
    assert not list(course.history())
