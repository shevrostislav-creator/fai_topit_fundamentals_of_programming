from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace

from .exceptions import DuplicateError, NotFoundError, ValidationError
from .models import Submission


class Course:
    def __init__(self):
        self.students = {}
        self.labs = {}
        self.submissions = []
        self._undo = []
        self._snapshot = None

    def __iter__(self):
        return iter(self.students.values())

    def __len__(self):
        return len(self.students)

    def __contains__(self, student_id):
        return student_id in self.students

    def state(self):
        return deepcopy((self.students, self.labs, self.submissions))

    def restore(self, state):
        self.students, self.labs, self.submissions = deepcopy(state)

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

    def undo(self):
        if not self._undo:
            raise ValidationError('No changes to undo')
        self.restore(self._undo.pop())

    def snapshot_create(self):
        self._snapshot = self.state()

    def snapshot_restore(self):
        if self._snapshot is None:
            raise ValidationError('No snapshot')
        with self.transaction():
            self.restore(self._snapshot)

    def add_student(self, student):
        if student.student_id in self.students:
            raise DuplicateError('Duplicate student identifier')
        self.students[student.student_id] = student

    def add_lab(self, lab):
        if lab.laboratory_id in self.labs:
            raise DuplicateError('Duplicate laboratory identifier')
        self.labs[lab.laboratory_id] = lab

    def get_student(self, student_id):
        if student_id not in self.students:
            raise NotFoundError('Student not found')
        return self.students[student_id]

    def get_lab(self, lab_id):
        if lab_id not in self.labs:
            raise NotFoundError('Laboratory not found')
        return self.labs[lab_id]

    def list_students(self, sort='name'):
        students = list(self.students.values())
        if sort == 'name':
            return sorted(students, key=lambda student: student.full_name.casefold())
        if sort == 'group':
            return sorted(students, key=lambda student: student.group.casefold())
        if sort == 'id':
            return sorted(students, key=lambda student: student.student_id)
        raise ValidationError('Sort must be name, group or id')

    def search_students(self, query):
        result = []
        query = query.casefold()
        for student in self.list_students():
            text = student.student_id + ' ' + student.full_name + ' ' + student.group
            if query in text.casefold():
                result.append(student)
        return result

    def search_labs(self, query):
        result = []
        query = query.casefold()
        for lab in self.labs.values():
            text = lab.title + ' ' + lab.description + ' ' + ' '.join(lab.tags)
            if query in text.casefold():
                result.append(lab)
        return result

    def history(self, student_id=None, lab_id=None):
        for submission in self.submissions:
            if student_id is not None and submission.student_id != student_id:
                continue
            if lab_id is not None and submission.laboratory_id != lab_id:
                continue
            yield submission

    def next_attempt(self, student_id, lab_id):
        number = 0
        for submission in self.history(student_id, lab_id):
            if submission.attempt > number:
                number = submission.attempt
        return number + 1

    def submit(self, student_id, lab_id, score, comment=''):
        if not self.get_student(student_id).active:
            raise ValidationError('Student is inactive')
        lab = self.get_lab(lab_id)
        if not 0 <= score <= lab.max_score:
            raise ValidationError('Score outside laboratory range')
        attempt = self.next_attempt(student_id, lab_id)
        submission = Submission(student_id, lab_id, attempt, score, comment)
        self.submissions.append(submission)
        return submission

    def set_status(self, student_id, lab_id, attempt, status, comment=None):
        for index, s in enumerate(self.submissions):
            if (s.student_id, s.laboratory_id, s.attempt) == (student_id, lab_id, attempt):
                if comment is None:
                    comment = s.comment
                self.submissions[index] = replace(s, status=status, comment=comment)
                return
        raise NotFoundError('Submission not found')

    def best_score(self, student_id, lab_id=None):
        best = 0.0
        for submission in self.history(student_id, lab_id):
            if submission.score > best:
                best = submission.score
        return best

    def average_score(self, student_id):
        scores = [s.score for s in self.history(student_id)]
        if not scores:
            return 0.0
        return sum(scores) / len(scores)

    def missing(self, student_id):
        self.get_student(student_id)
        completed = set()
        for submission in self.history(student_id):
            if submission.status == 'accepted':
                completed.add(submission.laboratory_id)
        return sorted(set(self.labs) - completed)

    def distribution(self, attempts):
        result = {'0–49%': 0, '50–74%': 0, '75–89%': 0, '90–100%': 0}
        for s in attempts:
            percent = s.score / self.labs[s.laboratory_id].max_score * 100
            if percent < 50:
                result['0–49%'] += 1
            elif percent < 75:
                result['50–74%'] += 1
            elif percent < 90:
                result['75–89%'] += 1
            else:
                result['90–100%'] += 1
        return result

    def student_report(self, student_id):
        student = self.get_student(student_id)
        missing = self.missing(student_id)
        attempts = len(list(self.history(student_id)))
        return {'student': student.full_name, 'attempts': attempts,
                'best': self.best_score(student_id), 'average': self.average_score(student_id),
                'completed': len(self.labs) - len(missing), 'total': len(self.labs),
                'missing': missing, 'distribution': self.distribution(self.history(student_id))}

    def reports(self):
        for student in self:
            report = self.student_report(student.student_id)
            report['student_id'] = student.student_id
            report['group'] = student.group
            yield report

    def summary(self, lab_id=None):
        if lab_id is not None:
            self.get_lab(lab_id)
        attempts = list(self.history(lab_id=lab_id))
        scores = [s.score for s in attempts]
        return {'attempts': len(attempts), 'best': max(scores, default=0),
                'average': sum(scores) / len(scores) if scores else 0,
                'distribution': self.distribution(attempts)}

    def top(self, limit):
        if limit <= 0:
            raise ValidationError('Limit must be positive')
        rows = sorted(self.reports(), key=lambda r: (-r['average'], r['student_id']))
        if len(rows) <= limit:
            return rows
        last_score = rows[limit - 1]['average']
        result = []
        for row in rows:
            if row['average'] >= last_score:
                result.append(row)
        return result
