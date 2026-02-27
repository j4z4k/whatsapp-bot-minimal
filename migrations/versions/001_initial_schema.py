"""Initiales Datenbankschema: restaurants, menu_items, orders

Revision ID: 001
Revises:
Create Date: 2026-02-27
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "restaurants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("phone_number", sa.Text(), unique=True),
        sa.Column("whatsapp", sa.Text(), unique=True),
        sa.Column("language", sa.Text(), server_default="de"),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()")),
    )

    op.create_table(
        "menu_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("restaurant_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("restaurants.id"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("price", sa.Numeric(8, 2), nullable=False),
        sa.Column("category", sa.Text()),
        sa.Column("available", sa.Boolean(), server_default=sa.text("true")),
    )

    op.create_table(
        "orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("restaurant_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("restaurants.id"), nullable=False),
        sa.Column("channel", sa.Text(), nullable=False),
        sa.Column("items", postgresql.JSONB(), nullable=False),
        sa.Column("total", sa.Numeric(8, 2)),
        sa.Column("status", sa.Text(), server_default="pending"),
        sa.Column("customer_phone", sa.Text()),
        sa.Column("delivery_type", sa.Text()),
        sa.Column("address", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()")),
    )

    # Indizes für häufige Abfragen
    op.create_index("ix_menu_items_restaurant", "menu_items", ["restaurant_id"])
    op.create_index("ix_orders_restaurant", "orders", ["restaurant_id"])
    op.create_index("ix_orders_status", "orders", ["status"])


def downgrade() -> None:
    op.drop_index("ix_orders_status")
    op.drop_index("ix_orders_restaurant")
    op.drop_index("ix_menu_items_restaurant")
    op.drop_table("orders")
    op.drop_table("menu_items")
    op.drop_table("restaurants")
