"""Add unique constraint for KPI.

Revision ID: e8b7f02c315a
Revises: c7a6e91b204f
"""

from alembic import op


revision = "e8b7f02c315a"
down_revision = "c7a6e91b204f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("kpi") as batch_op:
        batch_op.create_unique_constraint(
            "uq_kpi_period_metric_name",
            ["period", "metric_name"]
        )


def downgrade() -> None:
    with op.batch_alter_table("kpi") as batch_op:
        batch_op.drop_constraint(
            "uq_kpi_period_metric_name",
            type_="unique"
        )
