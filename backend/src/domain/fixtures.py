def repeated(surface, pass_code, depth_um, count):
    return [
        {"surface": surface, "pass_code": pass_code, "depth_um": depth_um}
        for _ in range(count)
    ]


SAMPLE = {
    "sweeps": [
        {
            "line_id": "LANE-EAST-4",
            "sample_pitch_mm": 20,
            "readings": (
                repeated("clear", "P-1", 0, 3)
                + repeated("groove", "P-1", 800, 4)
                + repeated("ridge", "P-2", 900, 4)
                + repeated("ridge", "P-2", 200, 2)
                + repeated("groove", "P-3", 900, 2)
                + repeated("clear", "P-3", 0, 5)
            ),
        },
        {
            "line_id": "LANE-TURN-2",
            "sample_pitch_mm": 25,
            "readings": (
                repeated("clear", "P-2", 0, 5)
                + repeated("groove", "P-2", 650, 2)
                + repeated("soft", "P-3", 800, 4)
            ),
        },
    ],
    "inspection": {
        "surfaces": ["groove", "ridge"], "minimum_depth_um": 500,
        "first_sample": 4, "past_last_sample": 17, "service_samples": 4,
    },
}
