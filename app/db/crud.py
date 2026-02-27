import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import MenuItem, Order, Restaurant


async def get_restaurant_by_phone(db: AsyncSession, phone: str) -> Restaurant | None:
    result = await db.execute(
        select(Restaurant).where(Restaurant.phone_number == phone, Restaurant.active)
    )
    return result.scalar_one_or_none()


async def get_restaurant_by_whatsapp(db: AsyncSession, wa: str) -> Restaurant | None:
    result = await db.execute(
        select(Restaurant).where(Restaurant.whatsapp == wa, Restaurant.active)
    )
    return result.scalar_one_or_none()


async def get_restaurant_by_id(db: AsyncSession, restaurant_id: uuid.UUID) -> Restaurant | None:
    result = await db.execute(
        select(Restaurant).where(Restaurant.id == restaurant_id)
    )
    return result.scalar_one_or_none()


async def get_menu(
    db: AsyncSession, restaurant_id: uuid.UUID, category: str | None = None
) -> list[MenuItem]:
    stmt = select(MenuItem).where(
        MenuItem.restaurant_id == restaurant_id, MenuItem.available
    )
    if category and category != "all":
        stmt = stmt.where(MenuItem.category == category)
    result = await db.execute(stmt.order_by(MenuItem.category, MenuItem.name))
    return list(result.scalars().all())


async def create_order(
    db: AsyncSession,
    restaurant_id: uuid.UUID,
    channel: str,
    items: list[dict],
    total: Decimal,
    customer_phone: str | None,
    delivery_type: str,
    address: str | None,
) -> Order:
    order = Order(
        restaurant_id=restaurant_id,
        channel=channel,
        items=items,
        total=total,
        customer_phone=customer_phone,
        delivery_type=delivery_type,
        address=address,
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)
    return order


async def update_order_status(db: AsyncSession, order_id: uuid.UUID, status: str) -> Order | None:
    result = await db.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    if order:
        order.status = status
        await db.commit()
        await db.refresh(order)
    return order
