"""add payout destination fields and payouts table

Revision ID: 0002
Revises: 0001
Create Date: 2026-09-12

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    postgresql.ENUM("PLATFORM", "CHARITY", "CUSTOM", name="payout_destination_type").create(bind)
    postgresql.ENUM("PENDING", "PAID", "FAILED", name="payout_status").create(bind)

    # create_type=False on every column usage below: the types are already created above,
    # and letting SQLAlchemy auto-create them again on table/column creation raises DuplicateObjectError.
    def destination_type_col() -> postgresql.ENUM:
        return postgresql.ENUM(
            "PLATFORM", "CHARITY", "CUSTOM", name="payout_destination_type", create_type=False
        )

    def status_col() -> postgresql.ENUM:
        return postgresql.ENUM("PENDING", "PAID", "FAILED", name="payout_status", create_type=False)

    op.add_column(
        "commitments",
        sa.Column(
            "payout_destination_type",
            destination_type_col(),
            nullable=False,
            server_default="PLATFORM",
        ),
    )
    op.add_column("commitments", sa.Column("payout_destination_label", sa.String(255), nullable=True))
    op.add_column("commitments", sa.Column("payout_destination_address", sa.String(255), nullable=True))

    op.create_table(
        "payouts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "commitment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("commitments.id", ondelete="CASCADE"),
            unique=True,
            nullable=False,
        ),
        sa.Column("destination_type", destination_type_col(), nullable=False),
        sa.Column("destination_label", sa.String(255), nullable=True),
        sa.Column("destination_address", sa.String(255), nullable=False),
        sa.Column("stars_amount", sa.Integer(), nullable=False),
        sa.Column("platform_fee_percent", sa.Numeric(5, 2), nullable=False),
        sa.Column("status", status_col(), nullable=False, server_default="PENDING"),
        sa.Column("ton_amount_paid", sa.Numeric(20, 9), nullable=True),
        sa.Column("tx_hash", sa.String(128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_payouts_status", "payouts", ["status"])


def downgrade() -> None:
    op.drop_index("ix_payouts_status", table_name="payouts")
    op.drop_table("payouts")
    op.drop_column("commitments", "payout_destination_address")
    op.drop_column("commitments", "payout_destination_label")
    op.drop_column("commitments", "payout_destination_type")
    postgresql.ENUM(name="payout_status").drop(op.get_bind())
    postgresql.ENUM(name="payout_destination_type").drop(op.get_bind())
