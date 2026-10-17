from fastapi import Header, HTTPException, status

from app.config import settings
from app.security import InitDataError, validate_telegram_init_data


async def get_current_user(x_telegram_init_data: str = Header(..., alias="X-Telegram-Init-Data")) -> dict:
    """FastAPI dependency: verifies the Mini App session and returns the Telegram user dict."""
    try:
        parsed = validate_telegram_init_data(x_telegram_init_data, settings.bot_token)
    except InitDataError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    user = parsed.get("user")
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No user in initData")

    return user
