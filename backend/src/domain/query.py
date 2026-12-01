from collections import Counter

from .codec import EncodedSweep
from .inputs import Inspection
from .runs import intersect


def compressed_select(page: EncodedSweep, inspection: Inspection):
    first = inspection.first_sample
    stop = min(page.size, inspection.past_last_sample)
    accepted = set(inspection.surfaces)
    counts = Counter()
    intervals: list[tuple[int, int]] = []
    fragments = 0
    for low, high, (surface_id, pass_id, depth) in intersect(page.columns, first, stop):
        fragments += 1
        if page.surfaces[surface_id] not in accepted or depth < inspection.minimum_depth_um:
            continue
        counts[page.passes[pass_id]] += high - low
        if intervals and intervals[-1][1] == low:
            intervals[-1] = intervals[-1][0], high
        else:
            intervals.append((low, high))
    return dict(counts), intervals, fragments
