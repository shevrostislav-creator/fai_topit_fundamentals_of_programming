from datetime import date

import pytest

from course_tracker.exceptions import ValidationError
from course_tracker.models import Student, Laboratory


def test_student():
    student = Student('s001', 'Анна Смирнова', 'P3120')
    assert student.student_id == 's001'
    assert student.full_name == 'Анна Смирнова'


def test_invalid_student():
    with pytest.raises(ValidationError):
        Student('', 'Анна', 'P3120')
    with pytest.raises(ValidationError):
        Student('s001', ' ', 'P3120')


def test_lab():
    lab = Laboratory('lab_01', 'Python', 100, date(2026, 10, 15), {'Python', 'python'})
    assert lab.max_score == 100
    assert lab.tags == {'python'}
