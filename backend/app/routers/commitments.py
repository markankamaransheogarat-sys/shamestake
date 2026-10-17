from datetime import datetime, timezone

from aiogram.types import LabeledPrice
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.bot.bot_instance import bot
from app.db import get_db
from app.deps import get_current_user
from app.i18n import resolve_lang, t
from app.models import Commitment
from app.schemas import CommitmentCreateResponse, CommitmentCreateSchema, CommitmentOut

router = APIRouter(prefix="/api/commitments", tags=["commitments"])


@router.post("/create", response_model=CommitmentCreateResponse)
async def create_commitment(
    data: CommitmentCreateSchema,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CommitmentCreateResponse:
    lang = resolve_lang(current_user.get("language_code"))

    if data.deadline_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=t("deadline_future_error", lang))

    await crud.upsert_user(db, current_user["id"], current_user.get("username"), current_user.get("first_name"), lang)
    commitment = await crud.create_commitment(db, current_user["id"], data)

    deadline_str = data.deadline_at.strftime("%d.%m %H:%M")
    invoice_link = await bot.create_invoice_link(
        title=t("invoice_title", lang, title=data.title),
        description=t("invoice_description", lang, deadline=deadline_str),
        payload=str(commitment.id),
        currency="XTR",  # Telegram Stars
        prices=[LabeledPrice(label=t("invoice_label", lang), amount=data.deposit_stars)],
    )

    return CommitmentCreateResponse(invoice_link=invoice_link, commitment_id=commitment.id)


@router.get("/mine", response_model=list[CommitmentOut])
async def list_my_commitments(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CommitmentOut]:
    result = await db.execute(
        select(Commitment)
        .where(Commitment.user_id == current_user["id"])
        .order_by(Commitment.created_at.desc())
    )
    return list(result.scalars().all())
