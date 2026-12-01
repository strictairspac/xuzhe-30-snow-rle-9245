"""封账出账：按两次封账间完成的交班出账，中断可恢复，重试不重复。"""

from sqlalchemy import func, select, tuple_
from sqlalchemy.exc import IntegrityError

from src.constants import Action, Billing, Status
from src.database import engine
from src.domain.archive import cold_pages
from src.domain.billing import allocate
from src.encoding import checksum, new_id, now_ms
from src.models import (
    billing_closings, billing_page_entries, billing_run_entries, billing_shares,
    inputs, results, runs,
)
from src.repositories.audit import record


public = [column for column in billing_closings.c if column.name != "pending"]


def close_period(actor: str) -> dict:
    """开立一期封账并完成出账。

    若存在中断未完成的封账，沿用其原封账范围恢复出账，不另开新期。
    """
    closing_id = _open_or_resume(actor)
    _settle(closing_id, actor)
    return get_closing(closing_id)


def _open_or_resume(actor: str) -> str:
    for _attempt in range(3):
        try:
            with engine.begin() as connection:
                pending = connection.execute(
                    select(billing_closings.c.id)
                    .where(billing_closings.c.status == Billing.OPEN)
                    .order_by(billing_closings.c.created_at_ms)
                    .limit(1)
                ).scalar_one_or_none()
                if pending is not None:
                    return pending
                previous_end = connection.execute(
                    select(billing_closings.c.range_end_ms)
                    .where(billing_closings.c.status == Billing.CLOSED)
                    .order_by(billing_closings.c.range_end_ms.desc(), billing_closings.c.id.desc())
                    .limit(1)
                ).scalar_one_or_none()
                closing_id = new_id()
                connection.execute(billing_closings.insert().values(
                    id=closing_id, range_start_ms=previous_end, range_end_ms=now_ms(),
                    status=Billing.OPEN, pending=1, actor=actor, created_at_ms=now_ms(),
                ))
                return closing_id
        except IntegrityError:
            # 并发封账：另一请求已开立未完成的封账（pending 唯一），重新读取并恢复它。
            continue
    raise RuntimeError("无法开立封账")


def _settle(closing_id: str, actor: str) -> None:
    with engine.begin() as connection:
        closing = connection.execute(
            select(billing_closings).where(billing_closings.c.id == closing_id).with_for_update()
        ).mappings().first()
        if closing is None or closing["status"] == Billing.CLOSED:
            return
        # 出账范围：封账边界前已成功、且从未出过账的交班。未完成的交班不入账，
        # 等完成后由后续封账接住；归档与查询只读不写，封账不阻塞归档。
        run_rows = connection.execute(
            select(runs.c.id, runs.c.finished_at_ms, inputs.c.owner, results.c.evidence)
            .select_from(
                runs.join(inputs, runs.c.input_id == inputs.c.id)
                .join(results, results.c.run_id == runs.c.id)
            )
            .where(
                runs.c.status == Status.SUCCEEDED,
                runs.c.finished_at_ms <= closing["range_end_ms"],
                runs.c.id.not_in(select(billing_run_entries.c.run_id)),
            )
            .order_by(runs.c.finished_at_ms, runs.c.id)
        ).mappings().all()

        page_owners: dict[tuple[str, int, str], set[str]] = {}
        page_hint: dict[tuple[str, int, str], int] = {}
        for row in run_rows:
            for sweep in row["evidence"]["sweeps"]:
                page = sweep["page"]
                key = (sweep["line_id"], page["sample_pitch_mm"], page["sha256"])
                page_owners.setdefault(key, set()).add(row["owner"])
                page_hint[key] = page["encoded_bytes"]

        stored = {}
        if page_owners:
            statement = select(
                cold_pages.c.line_id, cold_pages.c.sample_pitch_mm, cold_pages.c.digest,
                func.octet_length(cold_pages.c.content),
            ).where(tuple_(
                cold_pages.c.line_id, cold_pages.c.sample_pitch_mm, cold_pages.c.digest,
            ).in_(list(page_owners)))
            stored = {
                (row.line_id, row.sample_pitch_mm, row.digest): row[3]
                for row in connection.execute(statement)
            }
        pages = {
            key: (stored.get(key, page_hint[key]), owners)
            for key, owners in page_owners.items()
        }
        shares, total = allocate(pages)

        for row in run_rows:
            connection.execute(billing_run_entries.insert().values(
                run_id=row["id"], closing_id=closing_id, owner=row["owner"],
                finished_at_ms=row["finished_at_ms"],
            ))
        for (line_id, pitch, digest), (stored_bytes, owners) in sorted(pages.items()):
            connection.execute(billing_page_entries.insert().values(
                closing_id=closing_id, line_id=line_id, sample_pitch_mm=pitch, digest=digest,
                stored_bytes=stored_bytes, owners=sorted(owners),
            ))
        for owner, amount in sorted(shares.items()):
            connection.execute(billing_shares.insert().values(
                closing_id=closing_id, owner=owner, share_bytes=amount,
            ))
        bill_checksum = checksum({
            "closing_id": closing_id,
            "range_start_ms": closing["range_start_ms"],
            "range_end_ms": closing["range_end_ms"],
            "runs": [row["id"] for row in run_rows],
            "pages": [
                {
                    "line_id": key[0], "sample_pitch_mm": key[1], "digest": key[2],
                    "stored_bytes": value[0], "owners": sorted(value[1]),
                }
                for key, value in sorted(pages.items())
            ],
            "shares": dict(sorted(shares.items())),
        })
        connection.execute(billing_closings.update().where(
            billing_closings.c.id == closing_id,
        ).values(
            status=Billing.CLOSED, pending=None, total_bytes=total,
            run_count=len(run_rows), page_count=len(pages),
            checksum=bill_checksum, closed_at_ms=now_ms(),
        ))
        record(connection, actor, Action.BILL_CLOSE, closing_id)


def get_closing(closing_id: str) -> dict | None:
    with engine.connect() as connection:
        row = connection.execute(
            select(*public).where(billing_closings.c.id == closing_id)
        ).mappings().first()
        if row is None:
            return None
        closing = dict(row)
        closing["shares"] = [dict(item) for item in connection.execute(
            select(billing_shares.c.owner, billing_shares.c.share_bytes.label("bytes"))
            .where(billing_shares.c.closing_id == closing_id)
            .order_by(billing_shares.c.owner)
        ).mappings()]
        closing["pages"] = [dict(item) for item in connection.execute(
            select(
                billing_page_entries.c.line_id, billing_page_entries.c.sample_pitch_mm,
                billing_page_entries.c.digest, billing_page_entries.c.stored_bytes,
                billing_page_entries.c.owners,
            )
            .where(billing_page_entries.c.closing_id == closing_id)
            .order_by(
                billing_page_entries.c.line_id,
                billing_page_entries.c.sample_pitch_mm,
                billing_page_entries.c.digest,
            )
        ).mappings()]
        closing["runs"] = [dict(item) for item in connection.execute(
            select(
                billing_run_entries.c.run_id, billing_run_entries.c.owner,
                billing_run_entries.c.finished_at_ms,
            )
            .where(billing_run_entries.c.closing_id == closing_id)
            .order_by(billing_run_entries.c.finished_at_ms, billing_run_entries.c.run_id)
        ).mappings()]
        return closing


def list_closings(limit: int, offset: int):
    query = select(*public).order_by(
        billing_closings.c.created_at_ms.desc(), billing_closings.c.id.desc()
    )
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(query.limit(limit).offset(offset)).mappings()]
