import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import crud
from app.db.models import Order
from app.db.session import get_db

router = APIRouter(prefix="/api/orders", tags=["orders"])


class OrderStatusUpdate(BaseModel):
    status: str


@router.get("")
async def list_orders(
    restaurant_id: uuid.UUID | None = None,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Alle Bestellungen auflisten, optional gefiltert."""
    stmt = select(Order).order_by(Order.created_at.desc())
    if restaurant_id:
        stmt = stmt.where(Order.restaurant_id == restaurant_id)
    if status:
        stmt = stmt.where(Order.status == status)
    result = await db.execute(stmt.limit(50))
    orders = result.scalars().all()
    return [
        {
            "id": str(o.id),
            "channel": o.channel,
            "items": o.items,
            "total": str(o.total) if o.total else None,
            "status": o.status,
            "delivery_type": o.delivery_type,
            "address": o.address,
            "customer_phone": o.customer_phone,
            "created_at": o.created_at.isoformat(),
        }
        for o in orders
    ]


@router.patch("/{order_id}")
async def update_order(
    order_id: uuid.UUID,
    body: OrderStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Bestellstatus aktualisieren (pending → in_preparation → done)."""
    order = await crud.update_order_status(db, order_id, body.status)
    if not order:
        raise HTTPException(status_code=404, detail="Bestellung nicht gefunden")
    return {"id": str(order.id), "status": order.status}
