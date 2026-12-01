from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from src.repositories.billing import close_period, get_closing, list_closings
from src.security.access import Actor, actor, is_admin


router = APIRouter(prefix="/api/billing", tags=["billing"])


@router.post("/closings", status_code=201)
def close(current: Actor = Depends(is_admin)):
    return close_period(current.email)


@router.get("/closings", dependencies=[Depends(actor)])
def closings(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    return {"items": list_closings(limit, offset), "limit": limit, "offset": offset}


@router.get("/closings/{closing_id}", dependencies=[Depends(actor)])
def closing(closing_id: UUID):
    value = get_closing(str(closing_id))
    if value is None:
        raise HTTPException(404, "Billing closing not found")
    return value
