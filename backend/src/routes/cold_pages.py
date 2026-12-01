from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response

from src.database import engine
from src.domain.archive import read
from src.security.access import actor


router = APIRouter(prefix="/api/cold-pages", tags=["cold archives"])


@router.get("/{line_id}/{pitch}/{digest}", dependencies=[Depends(actor)])
def download_page(
    line_id: Annotated[str, Path(pattern=r"^[A-Z0-9][A-Z0-9_-]{0,15}$")],
    pitch: Annotated[int, Path(ge=5, le=100)],
    digest: Annotated[str, Path(pattern=r"^[0-9a-f]{64}$")],
):
    with engine.connect() as connection:
        data = read(connection, line_id, pitch, digest)
    if data is None:
        raise HTTPException(404, "Encoded sweep page not found")
    return Response(data, media_type="application/octet-stream", headers={
        "ETag": f'"{digest}"',
        "Content-Disposition": f'attachment; filename="{line_id}-{pitch}.ice1"',
    })
