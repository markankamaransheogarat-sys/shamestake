import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

INIT_DATA_MAX_AGE_SECONDS = 24 * 60 * 60  # reject stale sessions older than 24h


class InitDataError(ValueError):
    pass


def validate_telegram_init_data(init_data: str, bot_token: str) -> dict:
    """Validates and parses Telegram Mini App `initData`.

    Never trust the raw `user` field from the client without this check —
    it is attacker-controlled unless the HMAC signature verifies.
    """
    if not init_data:
        raise InitDataError("Empty initData")

    parsed_data = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed_data.pop("hash", None)
    if not received_hash:
        raise InitDataError("Missing hash")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed_data.items()))

    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        raise InitDataError("Invalid initData signature")

    auth_date = int(parsed_data.get("auth_date", 0))
    if auth_date and time.time() - auth_date > INIT_DATA_MAX_AGE_SECONDS:
        raise InitDataError("initData expired")

    if "user" in parsed_data:
        parsed_data["user"] = json.loads(parsed_data["user"])

    return parsed_data
