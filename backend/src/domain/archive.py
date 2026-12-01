from hashlib import sha256

from sqlalchemy import Column, Connection, SmallInteger, String, Table, func, select
from sqlalchemy.dialects.mysql import LONGBLOB, insert

from src.models import metadata

from .inputs import Sweep


cold_pages = Table(
    "snow_cold_pages", metadata,
    Column("line_id", String(16, collation="ascii_bin"), primary_key=True),
    Column("sample_pitch_mm", SmallInteger, primary_key=True),
    Column("digest", String(64, collation="ascii_bin"), primary_key=True),
    Column("content", LONGBLOB, nullable=False),
    mysql_engine="InnoDB",
    mysql_charset="ascii",
)


def store(connection: Connection, sweep: Sweep, content: bytes) -> str:
    digest = sha256(content).hexdigest()
    statement = insert(cold_pages).values(
        line_id=sweep.line_id,
        sample_pitch_mm=sweep.sample_pitch_mm,
        digest=digest,
        content=func.unhex(content.hex()),
    )
    connection.execute(statement.on_duplicate_key_update(digest=cold_pages.c.digest))
    return digest


def read(connection: Connection, line_id: str, pitch: int, digest: str) -> bytes | None:
    statement = select(cold_pages.c.content, func.sha2(cold_pages.c.content, 256).label("actual_digest"))
    row = connection.execute(statement.where(
        cold_pages.c.line_id == line_id,
        cold_pages.c.sample_pitch_mm == pitch,
        cold_pages.c.digest == digest,
    )).one_or_none()
    if row is None:
        return None
    data = bytes(row.content)
    if row.actual_digest != digest or sha256(data).hexdigest() != digest:
        raise RuntimeError("数据库回读页校验和不一致")
    return data
