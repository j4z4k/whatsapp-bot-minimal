"""Seed: Pizzeria Roma mit Speisekarte

Revision ID: 002
Revises: 001
Create Date: 2026-02-27
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RESTAURANT_ID = "00000000-0000-0000-0000-000000000001"

MENU_ITEMS = [
    ("Margherita", "Tomatensoße, Mozzarella, Basilikum", 8.90, "pizza"),
    ("Salami", "Tomatensoße, Mozzarella, Salami", 10.90, "pizza"),
    ("Prosciutto", "Tomatensoße, Mozzarella, Schinken", 10.90, "pizza"),
    ("Quattro Stagioni", "Tomatensoße, Mozzarella, Schinken, Pilze, Artischocken, Oliven", 12.50, "pizza"),
    ("Quattro Formaggi", "Mozzarella, Gorgonzola, Parmesan, Pecorino", 12.50, "pizza"),
    ("Diavola", "Tomatensoße, Mozzarella, scharfe Salami, Peperoni", 11.90, "pizza"),
    ("Tonno", "Tomatensoße, Mozzarella, Thunfisch, Zwiebeln", 11.50, "pizza"),
    ("Hawaii", "Tomatensoße, Mozzarella, Schinken, Ananas", 10.90, "pizza"),
    ("Spaghetti Bolognese", "Spaghetti mit Hackfleischsoße", 9.90, "pasta"),
    ("Spaghetti Carbonara", "Spaghetti mit Speck, Ei, Parmesan", 10.50, "pasta"),
    ("Penne Arrabiata", "Penne mit scharfer Tomatensoße", 9.50, "pasta"),
    ("Lasagne", "Klassische Lasagne al Forno", 11.50, "pasta"),
    ("Cola 0.5l", None, 2.50, "getraenke"),
    ("Fanta 0.5l", None, 2.50, "getraenke"),
    ("Wasser 0.5l", None, 1.80, "getraenke"),
    ("Bier 0.33l", None, 3.00, "getraenke"),
]


def upgrade() -> None:
    op.execute(
        sa.text(
            "INSERT INTO restaurants (id, name, phone_number, whatsapp, language, active) "
            "VALUES (:id, :name, :phone, :wa, 'de', true)"
        ).bindparams(
            id=RESTAURANT_ID,
            name="Pizzeria Roma",
            phone="+4930000000001",
            wa="whatsapp:+4930000000001",
        )
    )

    for name, desc, price, category in MENU_ITEMS:
        op.execute(
            sa.text(
                "INSERT INTO menu_items (restaurant_id, name, description, price, category) "
                "VALUES (:rid, :name, :desc, :price, :cat)"
            ).bindparams(
                rid=RESTAURANT_ID,
                name=name,
                desc=desc,
                price=price,
                cat=category,
            )
        )


def downgrade() -> None:
    op.execute(
        sa.text("DELETE FROM menu_items WHERE restaurant_id = :rid").bindparams(
            rid=RESTAURANT_ID
        )
    )
    op.execute(
        sa.text("DELETE FROM restaurants WHERE id = :id").bindparams(id=RESTAURANT_ID)
    )
