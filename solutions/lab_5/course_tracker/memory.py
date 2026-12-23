import sys
import tracemalloc


def memory_report(course):
    current, peak = tracemalloc.get_traced_memory()
    return {
        'students': len(course),
        'labs': len(course.labs),
        'submissions': len(course.submissions),
        'students_bytes': sys.getsizeof(course.students),
        'labs_bytes': sys.getsizeof(course.labs),
        'submissions_bytes': sys.getsizeof(course.submissions),
        'current': current,
        'peak': peak
    }


def total_score(reports):
    total = 0
    for report in reports:
        total += report['average']
    return total


def profile(course):
    tracemalloc.reset_peak()
    before = tracemalloc.get_traced_memory()[0]
    list_total = total_score(list(course.reports()))
    list_peak = tracemalloc.get_traced_memory()[1] - before

    tracemalloc.reset_peak()
    before = tracemalloc.get_traced_memory()[0]
    generator_total = total_score(course.reports())
    generator_peak = tracemalloc.get_traced_memory()[1] - before

    return {
        'list': {'total': list_total, 'peak_extra_bytes': list_peak},
        'generator': {'total': generator_total, 'peak_extra_bytes': generator_peak}
    }
