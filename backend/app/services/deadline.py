import logging

from aiogram.types import BufferedInputFile

from app import crud
from app.config import settings
from app.db import async_session_factory
from app.i18n import t
from app.models import CommitmentStatus, PayoutDestinationType
from app.services.image_gen import generate_shame_image

logger = logging.getLogger(__name__)


async def check_deadline_job(commitment_id: str) -> None:
    """Fires when a commitment's deadline passes without an accepted proof.

    Runs in the APScheduler event loop, so it opens its own DB session and
    imports the bot lazily to avoid a circular import with app.bot.bot_instance.
    """
    from app.bot.bot_instance import bot

    async with async_session_factory() as db:
        commitment = await crud.get_commitment(db, commitment_id)
        if commitment is None or commitment.status != CommitmentStatus.ACTIVE:
            return  # already resolved (proof accepted) or unknown

        commitment = await crud.mark_failed(db, commitment.id)
        lang = commitment.user.language

        destination_note = ""
        if commitment.payout_destination_type != PayoutDestinationType.PLATFORM:
            kind_key = (
                "destination_kind_charity"
                if commitment.payout_destination_type == PayoutDestinationType.CHARITY
                else "destination_kind_custom"
            )
            destination_note = t(
                "destination_note", lang, kind=t(kind_key, lang), label=commitment.payout_destination_label
            )

        await bot.send_message(
            chat_id=commitment.user_id,
            text=t("deadline_missed", lang, amount=commitment.deposit_stars, destination_note=destination_note),
        )

        shame_channel_id = settings.shame_channel_id_ru if lang == "ru" else settings.shame_channel_id_en

        try:
            user_info = await bot.get_chat(commitment.user_id)
            handle = f"@{user_info.username}" if user_info.username else (user_info.first_name or "Anonymous")
            shame_text = t(
                "shame_post",
                lang,
                handle=handle,
                amount=commitment.deposit_stars,
                title=commitment.title,
                destination_note=destination_note,
            )

            image_bytes = await generate_shame_image(commitment.title)
            if image_bytes:
                photo = BufferedInputFile(image_bytes, filename="shame.png")
                await bot.send_photo(chat_id=shame_channel_id, photo=photo, caption=shame_text)
            else:
                await bot.send_message(chat_id=shame_channel_id, text=shame_text)
        except Exception:  # noqa: BLE001 - shame post is best-effort, must not break the flow
            logger.exception("Failed to post to shame channel for commitment %s", commitment_id)
