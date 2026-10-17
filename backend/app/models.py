import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class CommitmentStatus(str, enum.Enum):
    PENDING_PAYMENT = "PENDING_PAYMENT"
    ACTIVE = "ACTIVE"
    SUCCESS_REFUNDED = "SUCCESS_REFUNDED"
    FAILED_FORFEITED = "FAILED_FORFEITED"


class PayoutDestinationType(str, enum.Enum):
    PLATFORM = "PLATFORM"  # forfeited deposit stays with the bot owner entirely, no payout row
    CHARITY = "CHARITY"
    CUSTOM = "CUSTOM"  # user-chosen recipient ("condition enemy"), a TON address


class PayoutStatus(str, enum.Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # telegram user_id
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    language: Mapped[str] = mapped_column(String(8), default="en")  # "ru" or "en", from Telegram's language_code
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    commitments: Mapped[list["Commitment"]] = relationship(back_populates="user")


class Commitment(Base):
    __tablename__ = "commitments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(255))
    verification_instruction: Mapped[str] = mapped_column(Text)
    deposit_stars: Mapped[int] = mapped_column(Integer)
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[CommitmentStatus] = mapped_column(
        Enum(CommitmentStatus, name="commitment_status"), default=CommitmentStatus.PENDING_PAYMENT
    )
    telegram_charge_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    proof_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ai_verdict: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    payout_destination_type: Mapped[PayoutDestinationType] = mapped_column(
        Enum(PayoutDestinationType, name="payout_destination_type"), default=PayoutDestinationType.PLATFORM
    )
    payout_destination_label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payout_destination_address: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="commitments")
    payout: Mapped["Payout | None"] = relationship(back_populates="commitment", uselist=False)


class Payout(Base):
    __tablename__ = "payouts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    commitment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("commitments.id", ondelete="CASCADE"), unique=True
    )
    destination_type: Mapped[PayoutDestinationType] = mapped_column(
        Enum(PayoutDestinationType, name="payout_destination_type")
    )
    destination_label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    destination_address: Mapped[str] = mapped_column(String(255))

    stars_amount: Mapped[int] = mapped_column(Integer)  # the payout's share of the forfeited deposit
    platform_fee_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2))  # snapshot at forfeiture time

    status: Mapped[PayoutStatus] = mapped_column(Enum(PayoutStatus, name="payout_status"), default=PayoutStatus.PENDING)
    ton_amount_paid: Mapped[Decimal | None] = mapped_column(Numeric(20, 9), nullable=True)
    tx_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    commitment: Mapped["Commitment"] = relationship(back_populates="payout")
