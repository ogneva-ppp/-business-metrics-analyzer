"""Add sale check constraints.

Revision ID: c7a6e91b204f
Revises: bdc5b43c0955
"""

from alembic import op


revision = "c7a6e91b204f"
down_revision = "bdc5b43c0955"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("sales") as batch_op:
        batch_op.create_check_constraint(
            "ck_sales_revenue_positive",
            "revenue > 0"
        )
        batch_op.create_check_constraint(
            "ck_sales_cost_non_negative",
            "cost >= 0"
        )
        batch_op.create_check_constraint(
            "ck_sales_orders_positive",
            "orders_count >= 1"
        )


def downgrade() -> None:
    with op.batch_alter_table("sales") as batch_op:
        batch_op.drop_constraint(
            "ck_sales_orders_positive",
            type_="check"
        )
        batch_op.drop_constraint(
            "ck_sales_cost_non_negative",
            type_="check"
        )
        batch_op.drop_constraint(
            "ck_sales_revenue_positive",
            type_="check"
        )
