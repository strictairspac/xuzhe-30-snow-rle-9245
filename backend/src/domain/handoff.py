def locate(intervals: list[tuple[int, int]], pitch: int, threshold: int) -> dict:
    work = {"resurface": [], "spot_check": []}
    for first, stop in intervals:
        samples = stop - first
        destination = "resurface" if samples >= threshold else "spot_check"
        work[destination].append({
            "first_sample": first,
            "past_last_sample": stop,
            "start_mm": first * pitch,
            "end_mm_exclusive": stop * pitch,
            "samples": samples,
        })
    return work
