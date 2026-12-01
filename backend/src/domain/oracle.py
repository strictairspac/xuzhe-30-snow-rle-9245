from collections import Counter
from itertools import groupby

from .inputs import Inspection, Sweep


def row_scan(sweep: Sweep, inspection: Inspection):
    start = inspection.first_sample
    stop = min(len(sweep.readings), inspection.past_last_sample)
    indexes = [
        index for index in range(start, stop)
        if sweep.readings[index].surface in inspection.surfaces
        and sweep.readings[index].depth_um >= inspection.minimum_depth_um
    ]
    counts = Counter(sweep.readings[index].pass_code for index in indexes)
    spans = []
    for _, run in groupby(enumerate(indexes), key=lambda item: item[1] - item[0]):
        sample_ids = [index for _, index in run]
        spans.append((sample_ids[0], sample_ids[-1] + 1))
    return dict(counts), spans, max(0, stop - start)
