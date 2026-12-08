from abc import ABC, abstractmethod
from collections import Counter
from collections.abc import Iterable, Iterator, Callable
from datetime import datetime, timezone
from task_4 import Course, Student, Submission


class CourseEvent(ABC):
    """Define the common event interface."""
    def __init__(self) -> None:
        self.created_at = datetime.now(timezone.utc)

    @property
    @abstractmethod
    def student_id(self) -> str:
        """Return the associated student identifier."""
        raise NotImplementedError

    @abstractmethod
    def describe(self) -> str:
        """Describe the event."""
        raise NotImplementedError


class SubmissionEvent(CourseEvent):
    """Wrap a laboratory submission."""
    def __init__(self, submission: Submission) -> None:
        super().__init__()
        self.submission = submission

    @property
    def student_id(self) -> str:
        """Return the submission owner."""
        return self.submission.student_id

    def describe(self) -> str:
        """Describe the attempt."""
        s = self.submission
        return f'{s.student_id}: {s.laboratory_id}, attempt {s.attempt}, score {s.score}'


class AttendanceEvent(CourseEvent):
    """Record attendance at a lesson."""
    def __init__(self, student_id: str, lesson: str) -> None:
        super().__init__()
        self._student_id, self.lesson = student_id, lesson

    @property
    def student_id(self) -> str:
        """Return the attendee identifier."""
        return self._student_id

    def describe(self) -> str:
        """Describe attendance."""
        return f'{self.student_id}: attended {self.lesson}'


class CommentEvent(CourseEvent):
    """Record textual feedback."""
    def __init__(self, student_id: str, comment: str) -> None:
        super().__init__()
        self._student_id, self.comment = student_id, comment

    @property
    def student_id(self) -> str:
        """Return the feedback recipient."""
        return self._student_id

    def describe(self) -> str:
        """Describe feedback."""
        return f'{self.student_id}: feedback: {self.comment}'


class DeadlineEvent(CourseEvent):
    """Record a laboratory deadline."""
    def __init__(self, student_id: str, laboratory_id: str, deadline: str) -> None:
        super().__init__()
        self._student_id, self.laboratory_id, self.deadline = student_id, laboratory_id, deadline

    @property
    def student_id(self) -> str:
        """Return the student identifier."""
        return self._student_id

    def describe(self) -> str:
        """Describe the deadline."""
        return f'{self.student_id}: {self.laboratory_id} deadline {self.deadline}'


class CourseJournal:
    """Store events in insertion order."""
    def __init__(self) -> None:
        self._events: list[CourseEvent] = []

    def add(self, event: CourseEvent) -> None:
        """Append a course event."""
        if not isinstance(event, CourseEvent):
            raise TypeError('Expected CourseEvent')
        self._events.append(event)

    def __len__(self) -> int:
        """Return event count."""
        return len(self._events)

    def __iter__(self) -> Iterator[CourseEvent]:
        """Iterate in insertion order."""
        return iter(self._events)

    def __getitem__(self, index: int | slice) -> CourseEvent | tuple[CourseEvent, ...]:
        """Return an event or an immutable slice."""
        return tuple(self._events[index]) if isinstance(index, slice) else self._events[index]

    def __str__(self) -> str:
        """Return a readable journal summary."""
        return f'Course journal: {len(self)} events'

    def __repr__(self) -> str:
        """Return event descriptions for debugging."""
        return f'CourseJournal(events={[e.describe() for e in self]!r})'

    def events_for_student(self, student_id: str) -> Iterator[CourseEvent]:
        """Yield events for a student."""
        for event in self:
            if event.student_id == student_id:
                yield event

    def events_by_type(self, event_type: type[CourseEvent]) -> Iterator[CourseEvent]:
        """Yield events matching a type, including subclasses."""
        for event in self:
            if isinstance(event, event_type):
                yield event

    def summary(self) -> dict[str, int]:
        """Return independent counts by event type."""
        return dict(Counter(type(e).__name__ for e in self))


def render_timeline(events: Iterable[CourseEvent]) -> str:
    """Render events using their common interface."""
    return '\n'.join(f'{e.created_at.isoformat()} | {e.describe()}' for e in events)


class ScoreView:
    """Provide a reusable lazy view of submission scores."""
    def __init__(self, journal: CourseJournal) -> None:
        self._journal = journal

    def __iter__(self) -> Iterator[float]:
        """Yield scores without materializing them."""
        for event in self._journal:
            if isinstance(event, SubmissionEvent):
                yield event.submission.score


class FilteredJournalView:
    """Provide a reusable lazy predicate-based event view."""
    def __init__(self, journal: CourseJournal, predicate: Callable[[CourseEvent], bool]) -> None:
        self._journal, self._predicate = journal, predicate

    def __iter__(self) -> Iterator[CourseEvent]:
        """Yield matching events."""
        for event in self._journal:
            if self._predicate(event):
                yield event


def is_attendance(event: CourseEvent) -> bool:
    """Check whether an event records attendance."""
    return isinstance(event, AttendanceEvent)


if __name__ == '__main__':
    course, journal = Course(), CourseJournal()
    for sid, name in [('S1','Alice'),('S2','Bob'),('S3','Carol')]:
        course.add_student(Student(sid,name))
        journal.add(AttendanceEvent(sid,'Python'))
        journal.add(CommentEvent(sid,'Keep practicing'))
    for s in [Submission('S1','L1',1,75),Submission('S1','L1',2,95),Submission('S2','L1',1,85),Submission('S3','L1',1,90)]:
        course.submit(s)
        journal.add(SubmissionEvent(s))
    journal.add(DeadlineEvent('S1','L2','2026-12-15'))
    print('Students:', len(course))
    print(journal, repr(journal), sep='\n')
    print('Summary:', journal.summary())
    print('First:', journal[0].describe())
    print('Slice:', [e.describe() for e in journal[1:4]])
    print('Student events:', [e.describe() for e in journal.events_for_student('S1')])
    print('Submission events:', [e.describe() for e in journal.events_by_type(SubmissionEvent)])
    print('Timeline:\n'+render_timeline(journal))
    scores = ScoreView(journal)
    print('Scores:', list(scores), list(scores))
    print('Statistics:', min(scores), max(scores), sum(scores)/sum(1 for _ in scores))
    view = FilteredJournalView(journal,is_attendance)
    print('Named filter:', [e.describe() for e in view])
    print('Repeated:', [e.describe() for e in view])
    print('Lambda filter:', [e.describe() for e in FilteredJournalView(journal,lambda e: e.student_id == 'S2')])