"""Executable mutation controls and property checks shared by the public suites."""

from pathlib import Path
from types import ModuleType


class Violation(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Violation(message)


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Mutation site changed: {before!r}")
    return source.replace(before, after)


def mutant(module, before, after):
    path = Path(module.__file__)
    source = replace_once(path.read_text(), before, after)
    altered = ModuleType(module.__name__)
    exec(compile(source, str(path), "exec"), altered.__dict__)
    return altered


def control(name, exercise, expected):
    try:
        exercise()
    except Violation as error:
        if expected not in str(error):
            raise ValueError(
                f"{name} failed for a different reason: {error}"
            ) from error
        print(f"EXPECTED FAILURE {name}: {error}")
        return
    raise ValueError(f"Mutation survived: {name}")
