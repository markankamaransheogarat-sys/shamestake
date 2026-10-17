import logging

from aiogram import F, Router, types
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, PreCheckoutQuery, WebAppInfo

from app import crud
from app.config import settings
from app.db import async_session_factory
from app.i18n import resolve_lang, t
from app.services.scheduler import cancel_deadline_check, schedule_deadline_check
from app.services.vision import verify_with_gpt4o
from app.bot.bot_instance import bot

logger = logging.getLogger(__name__)
router = Router()


@router.message(F.text == "/start")
async def start_handler(message: types.Message) -> None:
    lang = resolve_lang(message.from_user.language_code)

    async with async_session_factory() as db:
        await crud.upsert_user(
            db, message.from_user.id, message.from_user.username, message.from_user.first_name, lang
        )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t("start_button", lang), web_app=WebAppInfo(url=settings.webapp_url))]]
    )
    await message.answer(t("start", lang), reply_markup=keyboard)


@router.pre_checkout_query()
async def pre_checkout_handler(query: PreCheckoutQuery) -> None:
    # Telegram gives 10 seconds to confirm we're ready to accept the order.
    await query.answer(ok=True)


@router.message(F.successful_payment)
async def successful_payment_handler(message: types.Message) -> None:
    lang = resolve_lang(message.from_user.language_code)
    sp = message.successful_payment
    commitment_id = sp.invoice_payload
    charge_id = sp.telegram_payment_charge_id  # required to issue a refund later

    async with async_session_factory() as db:
        commitment = await crud.activate_commitment(db, commitment_id, charge_id)

    schedule_deadline_check(str(commitment.id), commitment.deadline_at)

    await message.answer(
        t(
            "activated",
            lang,
            amount=sp.total_amount,
            deadline=commitment.deadline_at.strftime("%d.%m %H:%M"),
        )
    )


@router.message(F.photo)
async def handle_proof_photo(message: types.Message) -> None:
    user_id = message.from_user.id
    lang = resolve_lang(message.from_user.language_code)

    async with async_session_factory() as db:
        commitment = await crud.get_active_commitment_for_user(db, user_id)
        if commitment is None:
            await message.answer(t("no_active_goal", lang))
            return

        photo = message.photo[-1]

        if settings.ai_verification_enabled:
            file = await bot.get_file(photo.file_id)
            file_bytes = await bot.download_file(file.file_path)
            verdict = await verify_with_gpt4o(
                image_bytes=file_bytes.read(),
                task=commitment.title,
                instruction=commitment.verification_instruction,
            )
        else:
            verdict = {
                "passed": True,
                "confidence": 1.0,
                "reason": "AI check disabled, photo auto-approved" if lang == "en" else "ИИ-проверка временно отключена, фото подтверждено автоматически",
            }

        if verdict.get("passed"):
            cancel_deadline_check(str(commitment.id))

            try:
                await bot.refund_star_payment(
                    user_id=user_id,
                    telegram_payment_charge_id=commitment.telegram_charge_id,
                )
            except Exception:
                logger.exception("Refund failed for commitment %s", commitment.id)
                await message.answer(t("refund_failed", lang))
                return

            await crud.mark_success(db, commitment.id, verdict, photo.file_id)

            await message.answer(
                t("proof_accepted", lang, reason=verdict.get("reason"), amount=commitment.deposit_stars)
            )
        else:
            await message.answer(t("proof_rejected", lang, reason=verdict.get("reason")))
