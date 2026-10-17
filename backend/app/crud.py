import math
import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models import Commitment, CommitmentStatus, Payout, PayoutDestinationType, User
from app.schemas import CommitmentCreateSchema


async def upsert_user(
    db: AsyncSession, user_id: int, username: str | None, first_name: str | None, language: str
) -> None:
    stmt = pg_insert(User).values(id=user_id, username=username, first_name=first_name, language=language)
    stmt = stmt.on_conflict_do_update(
        index_elements=[User.id], set_={"username": username, "first_name": first_name, "language": language}
    )
    await db.execute(stmt)
    await db.commit()


async def create_commitment(db: AsyncSession, user_id: int, data: CommitmentCreateSchema) -> Commitment:
    commitment = Commitment(
        user_id=user_id,
        title=data.title,
        verification_instruction=data.verification_instruction,
        deposit_stars=data.deposit_stars,
        deadline_at=data.deadline_at,
        status=CommitmentStatus.PENDING_PAYMENT,
        payout_destination_type=data.payout_destination_type,
        payout_destination_label=data.payout_destination_label,
        payout_destination_address=data.payout_destination_address,
    )
    db.add(commitment)
    await db.commit()
    await db.refresh(commitment)
    return commitment


async def get_commitment(db: AsyncSession, commitment_id: uuid.UUID | str) -> Commitment | None:
    # eager-load user: deadline.py reads commitment.user.language after the session
    # that fetched it may have moved on, and async SQLAlchemy can't lazy-load implicitly.
    result = await db.execute(
        select(Commitment).options(selectinload(Commitment.user)).where(Commitment.id == commitment_id)
    )
    return result.scalar_one_or_none()


async def get_active_commitment_for_user(db: AsyncSession, user_id: int) -> Commitment | None:
    result = await db.execute(
        select(Commitment)
        .where(Commitment.user_id == user_id, Commitment.status == CommitmentStatus.ACTIVE)
        .order_by(Commitment.deadline_at.asc())
    )
    return result.scalars().first()


async def activate_commitment(db: AsyncSession, commitment_id: uuid.UUID | str, charge_id: str) -> Commitment:
    commitment = await get_commitment(db, commitment_id)
    if commitment is None:
        raise ValueError(f"Commitment {commitment_id} not found")
    commitment.status = CommitmentStatus.ACTIVE
    commitment.telegram_charge_id = charge_id
    await db.commit()
    await db.refresh(commitment)
    return commitment


async def mark_success(db: AsyncSession, commitment_id: uuid.UUID | str, verdict: dict, proof_file_id: str) -> Commitment:
    commitment = await get_commitment(db, commitment_id)
    if commitment is None:
        raise ValueError(f"Commitment {commitment_id} not found")
    commitment.status = CommitmentStatus.SUCCESS_REFUNDED
    commitment.ai_verdict = verdict
    commitment.proof_file_id = proof_file_id
    await db.commit()
    await db.refresh(commitment)
    return commitment


async def mark_failed(db: AsyncSession, commitment_id: uuid.UUID | str) -> Commitment:
    commitment = await get_commitment(db, commitment_id)
    if commitment is None:
        raise ValueError(f"Commitment {commitment_id} not found")
    commitment.status = CommitmentStatus.FAILED_FORFEITED

    if commitment.payout_destination_type != PayoutDestinationType.PLATFORM:
        stars_owed = math.floor(commitment.deposit_stars * (100 - settings.platform_fee_percent) / 100)
        if stars_owed > 0:
            db.add(
                Payout(
                    commitment_id=commitment.id,
                    destination_type=commitment.payout_destination_type,
                    destination_label=commitment.payout_destination_label,
                    destination_address=commitment.payout_destination_address,
                    stars_amount=stars_owed,
                    platform_fee_percent=settings.platform_fee_percent,
                )
            )

    await db.commit()
    # not db.refresh(): that would expire the eager-loaded `user` relationship,
    # forcing an implicit lazy-load later that async SQLAlchemy can't do (see get_commitment).
    return await get_commitment(db, commitment_id)
