class CourseError(Exception):
    pass


class ValidationError(CourseError):
    pass


class NotFoundError(CourseError):
    pass


class DuplicateError(ValidationError):
    pass
