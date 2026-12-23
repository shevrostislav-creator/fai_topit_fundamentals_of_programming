from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from math import isfinite

from .exceptions import ValidationError


@dataclass
class Student:
    student_id: str
    full_name: str
    group: str
    registered_at: date = field(default_factory=date.today)
    active: bool = True

    def __post_init__(self):
        if not self.student_id:
            raise ValidationError('Invalid student identifier')
        for char in self.student_id:
            if char.isspace():
                raise ValidationError('Invalid student identifier')
        self.full_name = self.full_name.strip()
        if not self.full_name:
            raise ValidationError('Name must not be empty')


@dataclass
class Laboratory:
    laboratory_id: str
    title: str
    max_score: float
    deadline: date
    tags: set[str] = field(default_factory=set)
    description: str = ''

    def __post_init__(self):
        if not self.laboratory_id.strip() or not self.title.strip():
            raise ValidationError('Identifier and title must not be empty')
        if not isfinite(self.max_score) or self.max_score <= 0:
            raise ValidationError('Maximum score must be positive')
        tags = set()
        for tag in self.tags:
            tag = tag.strip().casefold()
            if tag:
                tags.add(tag)
        self.tags = tags


@dataclass(frozen=True)
class Submission:
    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ''
    submitted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = 'submitted'

    def __post_init__(self):
        if not self.student_id or not self.laboratory_id or self.attempt <= 0:
            raise ValidationError('Invalid submission identifiers or attempt')
        if not isfinite(self.score) or self.score < 0:
            raise ValidationError('Invalid score')
        if self.status not in {'submitted', 'accepted', 'rejected'}:
            raise ValidationError('Invalid status')
