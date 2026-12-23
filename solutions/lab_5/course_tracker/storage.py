import csv
import json
import os
import tempfile
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path

from .exceptions import CourseError, ValidationError
from .models import Student, Laboratory, Submission


def encode(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, set):
        return sorted(value)
    raise TypeError(type(value).__name__)


def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                                         dir=path.parent, delete=False) as file:
            temp = Path(file.name)
            json.dump(data, file, default=encode, ensure_ascii=False, indent=2)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def save(course, path):
    atomic_json(path, {'students': [asdict(s) for s in course],
                       'labs': [asdict(lab) for lab in course.labs.values()],
                       'submissions': [asdict(s) for s in course.submissions]})


def load(course, path):
    path = Path(path)
    if not path.exists():
        return
    data = json.loads(path.read_text(encoding='utf-8'))
    with course.transaction():
        for row in data['students']:
            row['registered_at'] = date.fromisoformat(row['registered_at'])
            course.add_student(Student(**row))
        for row in data['labs']:
            row['deadline'] = date.fromisoformat(row['deadline'])
            row['tags'] = set(row['tags'])
            course.add_lab(Laboratory(**row))
        for row in data['submissions']:
            row['submitted_at'] = datetime.fromisoformat(row['submitted_at'])
            submission = Submission(**row)
            course.get_student(submission.student_id)
            lab = course.get_lab(submission.laboratory_id)
            expected = course.next_attempt(submission.student_id, submission.laboratory_id)
            if submission.score > lab.max_score or submission.attempt != expected:
                raise ValidationError('Invalid saved submission')
            course.submissions.append(submission)
    course._undo.clear()


def import_csv(course, kind, path):
    if kind not in {'students', 'submissions'}:
        raise ValidationError('Unknown import type')
    accepted, errors = 0, []
    with open(path, encoding='utf-8-sig', newline='') as file:
        for number, row in enumerate(csv.DictReader(file), 2):
            try:
                if kind == 'students':
                    course.add_student(Student(row['student_id'], row['full_name'], row['group']))
                else:
                    course.submit(row['student_id'], row['laboratory_id'],
                                  float(row['score']), row.get('comment') or '')
                accepted += 1
            except (CourseError, ValueError, TypeError, KeyError, AttributeError) as error:
                errors.append(f'Row {number}: {error}')
    return accepted, errors


def export_report(course, kind, path):
    if kind == 'json':
        atomic_json(path, list(course.reports()))
    elif kind == 'csv':
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w', encoding='utf-8', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=['student_id', 'group', 'student', 'attempts',
                                    'best', 'average', 'completed', 'total', 'missing', 'distribution'])
            writer.writeheader()
            writer.writerows(course.reports())
    else:
        raise ValidationError('Unknown export format')
