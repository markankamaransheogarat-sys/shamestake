"""Bot/channel copy in Russian and English.

Language is decided once from Telegram's `language_code` (ru* -> "ru", else
"en") and stored on the user, since some messages (the deadline job) fire
with no live Telegram update to read a language_code from.
"""

Lang = str  # "ru" | "en"


def resolve_lang(language_code: str | None) -> Lang:
    return "ru" if (language_code or "").lower().startswith("ru") else "en"


_STRINGS: dict[str, dict[Lang, str]] = {
    "start": {
        "ru": (
            "👋 Привет! Это <b>ShameStake</b> — ставь звёзды на кон под свои обещания.\n\n"
            "Открой Mini App, поставь цель и залог. Не сдержишь слово — залог сгорит "
            "и уйдёт в «Стену Позора». Сдержишь — вернём 100%."
        ),
        "en": (
            "👋 Hey! This is <b>ShameStake</b> — put your Stars on the line for your own promises.\n\n"
            "Open the Mini App, set a goal and a deposit. Break your word and the deposit burns, "
            "posted straight to the Wall of Shame. Keep it and you get 100% back."
        ),
    },
    "start_button": {
        "ru": "🎯 Открыть ShameStake",
        "en": "🎯 Open ShameStake",
    },
    "activated": {
        "ru": (
            "🎯 <b>Цель активирована!</b>\n\n"
            "Депозит {amount} ⭐️ захолдирован.\n"
            "Дедлайн: {deadline}.\n"
            "Жду фото-пруф прямо в этот чат!"
        ),
        "en": (
            "🎯 <b>Goal activated!</b>\n\n"
            "{amount} ⭐️ is on hold.\n"
            "Deadline: {deadline}.\n"
            "Send your photo proof right here in this chat!"
        ),
    },
    "no_active_goal": {
        "ru": "У тебя нет активных целей прямо сейчас.",
        "en": "You don't have any active goals right now.",
    },
    "proof_accepted": {
        "ru": (
            "✅ <b>ПРУФ ПРИНЯТ!</b>\n\n"
            "Вердикт ИИ: {reason}\n"
            "💰 {amount} ⭐️ полностью возвращены на твой баланс."
        ),
        "en": (
            "✅ <b>PROOF ACCEPTED!</b>\n\n"
            "AI verdict: {reason}\n"
            "💰 {amount} ⭐️ fully refunded to your balance."
        ),
    },
    "proof_rejected": {
        "ru": "❌ <b>ИИ отклонил фото:</b> {reason}\nПопробуй переделать чётче, пока не вышел дедлайн!",
        "en": "❌ <b>The AI rejected the photo:</b> {reason}\nTry again with a clearer shot before the deadline!",
    },
    "refund_failed": {
        "ru": "✅ Пруф принят, но возврат звёзд не прошёл автоматически — передал администратору, разберёмся вручную.",
        "en": "✅ Proof accepted, but the automatic refund failed — flagged for manual review.",
    },
    "deadline_missed": {
        "ru": (
            "💀 <b>ВРЕМЯ ВЫШЛО.</b>\n\n"
            "Ты не прислал пруф вовремя. "
            "Твой залог в {amount} ⭐️ сгорел и направлен на позор.{destination_note}"
        ),
        "en": (
            "💀 <b>TIME'S UP.</b>\n\n"
            "You didn't send proof in time. "
            "Your {amount} ⭐️ deposit burned and is heading to the Wall of Shame.{destination_note}"
        ),
    },
    "destination_note": {
        "ru": " 90% уйдёт на {kind} ({label}), как ты и указал.",
        "en": " 90% is going to {kind} ({label}), as you set up.",
    },
    "destination_kind_charity": {"ru": "благотворительность", "en": "charity"},
    "destination_kind_custom": {"ru": "получателя", "en": "the recipient"},
    "deadline_future_error": {
        "ru": "Дедлайн должен быть в будущем",
        "en": "Deadline must be in the future",
    },
    "invoice_title": {
        "ru": "Залог: {title}",
        "en": "Deposit: {title}",
    },
    "invoice_description": {
        "ru": "Внесите депозит. Пруф до {deadline}. При успехе вернём 100%.",
        "en": "Pay the deposit. Send proof by {deadline}. Succeed and get 100% back.",
    },
    "invoice_label": {
        "ru": "Залог дисциплины",
        "en": "Discipline deposit",
    },
    "shame_post": {
        "ru": (
            "🚨 <b>СЛИВ ДНЯ</b> 🚨\n\n"
            "Пользователь {handle} поставил на кон {amount} ⭐️, поклявшись: "
            "«{title}» — и не справился!\n\n"
            "Залог конфискован.{destination_note} Позор ленивцу!"
        ),
        "en": (
            "🚨 <b>FAIL OF THE DAY</b> 🚨\n\n"
            "{handle} staked {amount} ⭐️, swearing to: "
            '"{title}" — and blew it!\n\n'
            "Deposit confiscated.{destination_note} Shame on the quitter!"
        ),
    },
}


def t(key: str, lang: Lang, **kwargs: object) -> str:
    template = _STRINGS[key][lang]
    return template.format(**kwargs) if kwargs else template
