from dataclasses import dataclass
from itertools import groupby
from typing import Iterable


@dataclass(frozen=True)
class Run:
    value: int
    length: int


def make_runs(values: Iterable[int]) -> tuple[Run, ...]:
    return tuple(Run(value, sum(1 for _ in group)) for value, group in groupby(values))


def dictionary_encode(values: list[str]) -> tuple[tuple[str, ...], tuple[Run, ...]]:
    dictionary = tuple(sorted(set(values)))
    ids = {value: index for index, value in enumerate(dictionary)}
    return dictionary, make_runs(ids[value] for value in values)


def intersect(columns: tuple[tuple[Run, ...], ...], start: int, stop: int):
    if start >= stop:
        return
    streams = [iter(column) for column in columns]
    current = [next(stream) for stream in streams]
    ends = [run.length for run in current]
    position = 0
    while position < stop:
        boundary = min(ends)
        if boundary > start:
            yield max(position, start), min(boundary, stop), tuple(run.value for run in current)
        if boundary >= stop:
            return
        position = boundary
        for idx, end in enumerate(ends):
            if end == boundary:
                current[idx] = next(streams[idx])
                ends[idx] += current[idx].length
