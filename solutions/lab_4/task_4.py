from dataclasses import dataclass
from collections.abc import Iterator


@dataclass(frozen=True)
class Submission:
    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ''

    def __post_init__(self) -> None:
        if not self.student_id.strip() or not self.laboratory_id.strip():
            raise ValueError('Identifiers must not be empty')
        if self.attempt <= 0 or not 0 <= self.score <= 100:
            raise ValueError('Invalid attempt or score')


class Student:
    def __init__(self, student_id: str, name: str) -> None:
        if not self.is_valid_id(student_id) or not name.strip():
            raise ValueError('Invalid student identifier or name')
        self._student_id, self.name = student_id, name.strip()
        self._submissions: list[Submission] = []

    @property
    def student_id(self) -> str:
        return self._student_id

    @staticmethod
    def is_valid_id(student_id: str) -> bool:
        return bool(student_id) and not any(c.isspace() for c in student_id)

    @classmethod
    def from_full_name(cls, student_id: str, full_name: str) -> 'Student':
        return cls(student_id, ' '.join(full_name.split()))

    def add_submission(self, submission: Submission) -> None:
        if submission.student_id != self.student_id:
            raise ValueError('Submission belongs to another student')
        self._submissions.append(submission)

    @property
    def submissions(self) -> tuple[Submission, ...]:
        return tuple(self._submissions)

    @property
    def average_score(self) -> float:
        return sum(s.score for s in self._submissions)/len(self) if len(self) else 0.0

    def best_score(self, laboratory_id: str) -> float | None:
        return max((s.score for s in self if s.laboratory_id == laboratory_id), default=None)

    def sorted_submissions(self) -> list[Submission]:
        return sorted(self, key=lambda s: (s.attempt, s.score))

    def __len__(self) -> int:
        return len(self._submissions)

    def __iter__(self) -> Iterator[Submission]:
        return iter(self._submissions)

    def __str__(self) -> str:
        return f'{self.name} ({self.student_id}): {len(self)} attempts, average {self.average_score:.2f}'

    def __repr__(self) -> str:
        return f'Student(student_id={self.student_id!r}, name={self.name!r}, submissions={self.submissions!r})'


class Course:
    def __init__(self) -> None:
        self._students: dict[str, Student] = {}

    def add_student(self, student: Student) -> None:
        if student.student_id in self:
            raise ValueError('Duplicate student identifier')
        self._students[student.student_id] = student

    def get_student(self, student_id: str) -> Student:
        return self._students[student_id]

    def submit(self, submission: Submission) -> None:
        self.get_student(submission.student_id).add_submission(submission)

    def top_students(self, limit: int = 3) -> list[Student]:
        if limit < 0:
            raise ValueError('Limit must be nonnegative')
        return sorted(self, key=lambda s: (-s.average_score, s.student_id))[:limit]

    def __contains__(self, student_id: object) -> bool:
        return isinstance(student_id, str) and student_id in self._students

    def __len__(self) -> int:
        return len(self._students)

    def __iter__(self) -> Iterator[Student]:
        return iter(self._students.values())


if __name__ == '__main__':
    course = Course()
    for sid, name in [('S1','Alice Smith'),('S2','Bob Jones'),('S3','Carol Lee')]:
        course.add_student(Student.from_full_name(sid,name))
    for s in [Submission('S1','L1',2,95),Submission('S1','L1',1,75),Submission('S2','L1',1,85),Submission('S3','L1',1,90)]:
        course.submit(s)
    student = course.get_student('S1')
    print('Course:', len(course), 'S1' in course, 'S9' in course)
    print('Students:', [s.name for s in course])
    print(student, repr(student), sep='\n')
    print('Best:', student.best_score('L1'), 'Missing:', student.best_score('L2'))
    print('Attempts:', len(student), list(iter(student)))
    print('Sorted:', student.sorted_submissions())
    print('Original:', student.submissions)
    print('Equality:', student.submissions[0] == Submission('S1','L1',2,95))
    print('Top:', [s.student_id for s in course.top_students()])
    for args in [('', 'L1',1,50),('S1','L1',0,50),('S1','L1',1,101)]:
        try:
            Submission(*args)
        except ValueError as error:
            print('Rejected:', error)
    try:
        student.add_submission(Submission('S2','L1',1,50))
    except ValueError as error:
        print('Rejected:', error)
    try:
        course.add_student(student)
    except ValueError as error:
        print('Rejected:', error)
    print('ID validation:', Student.is_valid_id('S1'), Student.is_valid_id(' '))