from dataclasses import dataclass
from struct import Struct

from .inputs import Sweep
from .runs import Run, dictionary_encode, make_runs


HEADER = Struct(">4sH")
UINT = Struct(">H")
ENTRY = Struct(">HH")
MAGIC = b"ICE1"


@dataclass(frozen=True)
class EncodedSweep:
    size: int
    surfaces: tuple[str, ...]
    passes: tuple[str, ...]
    columns: tuple[tuple[Run, ...], ...]


def encode(sweep: Sweep) -> bytes:
    surfaces, surface_runs = dictionary_encode([row.surface for row in sweep.readings])
    passes, pass_runs = dictionary_encode([row.pass_code for row in sweep.readings])
    depth_runs = make_runs(row.depth_um for row in sweep.readings)
    result = bytearray(HEADER.pack(MAGIC, len(sweep.readings)))
    for dictionary in (surfaces, passes):
        result.extend(UINT.pack(len(dictionary)))
        for value in dictionary:
            encoded = value.encode("ascii")
            result.extend(UINT.pack(len(encoded)))
            result.extend(encoded)
    for column in (surface_runs, pass_runs, depth_runs):
        result.extend(UINT.pack(len(column)))
        for run in column:
            result.extend(ENTRY.pack(run.value, run.length))
    return bytes(result)


class Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.position = 0

    def take(self, count: int) -> bytes:
        end = self.position + count
        if end > len(self.data):
            raise ValueError("编码页截断")
        result = self.data[self.position:end]
        self.position = end
        return result

    def dictionary(self) -> tuple[str, ...]:
        count, = UINT.unpack(self.take(UINT.size))
        words = []
        for _ in range(count):
            length, = UINT.unpack(self.take(UINT.size))
            words.append(self.take(length).decode("ascii"))
        if not words or list(sorted(set(words))) != words:
            raise ValueError("字典缺失、重复或次序无效")
        return tuple(words)

    def runs(self, size: int, maximum: int) -> tuple[Run, ...]:
        count, = UINT.unpack(self.take(UINT.size))
        runs = tuple(Run(*ENTRY.unpack(self.take(ENTRY.size))) for _ in range(count))
        if sum(run.length for run in runs) != size or any(
            not run.length or run.value > maximum for run in runs
        ):
            raise ValueError("游程长度或值越界")
        return runs


def decode(data: bytes) -> EncodedSweep:
    reader = Reader(data)
    magic, size = HEADER.unpack(reader.take(HEADER.size))
    if magic != MAGIC or not 1 <= size <= 1024:
        raise ValueError("编码页头无效")
    surfaces = reader.dictionary()
    passes = reader.dictionary()
    columns = (
        reader.runs(size, len(surfaces) - 1),
        reader.runs(size, len(passes) - 1),
        reader.runs(size, 10_000),
    )
    if reader.position != len(data):
        raise ValueError("编码页含尾部数据")
    return EncodedSweep(size, surfaces, passes, columns)
