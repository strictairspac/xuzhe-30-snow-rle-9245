import json

from sqlalchemy import Engine

from . import archive
from .codec import decode, encode
from .handoff import locate
from .inputs import Inspection, Payload, Sweep
from .oracle import row_scan
from .query import compressed_select


def analyze(sweep: Sweep, inspection: Inspection, pitch: int, content: bytes, digest: str) -> dict:
    page = decode(content)
    counts, intervals, fragments = compressed_select(page, inspection)
    oracle_counts, oracle_intervals, full_scan_rows = row_scan(sweep, inspection)
    if counts != oracle_counts or intervals != oracle_intervals or page.size != len(sweep.readings):
        raise RuntimeError("压缩查询与逐行扫描不一致")
    raw = json.dumps([row.model_dump() for row in sweep.readings], separators=(",", ":")).encode("ascii")
    return {
        "line_id": sweep.line_id,
        "page": {
            "codec": "ICE1",
            "sha256": digest,
            "download_path": f"/api/cold-pages/{sweep.line_id}/{pitch}/{digest}",
            "samples": page.size,
            "sample_pitch_mm": pitch,
            "encoded_bytes": len(content),
            "raw_json_bytes": len(raw),
            "run_counts": dict(zip(("surface", "pass_code", "depth_um"), map(len, page.columns))),
        },
        "hits_by_pass": counts,
        "hits": sum(counts.values()),
        "compressed_fragments_visited": fragments,
        "reference_rows_visited": full_scan_rows,
        "matches_reference": True,
        "handoff": locate(intervals, pitch, inspection.service_samples),
    }


def compute(payload: Payload, db: Engine) -> dict:
    with db.begin() as connection:
        reports = []
        for sweep in sorted(payload.sweeps, key=lambda line: line.line_id):
            pitch = sweep.sample_pitch_mm
            digest = archive.store(connection, sweep, encode(sweep))
            content = archive.read(connection, sweep.line_id, pitch, digest)
            if content is None:
                raise RuntimeError("新归档页无法回读")
            reports.append(analyze(sweep, payload.inspection, pitch, content, digest))
    return {
        "sweeps": reports,
        "resurface_spans": sum(len(report["handoff"]["resurface"]) for report in reports),
        "spot_check_spans": sum(len(report["handoff"]["spot_check"]) for report in reports),
        "encoded_bytes": sum(report["page"]["encoded_bytes"] for report in reports),
        "raw_json_bytes": sum(report["page"]["raw_json_bytes"] for report in reports),
    }
