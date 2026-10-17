"""Sends TON from the platform's hot wallet to payout destinations.

This only handles the TON-leg of a payout. Converting forfeited Telegram
Stars into TON still has to happen manually via Fragment (no public API for
that exists) — see scripts/reconcile_payouts.py for the workflow this feeds
into.
"""
import logging
from decimal import Decimal
from pathlib import Path

import httpx
from tonsdk.contract.wallet import WalletVersionEnum, Wallets
from tonsdk.utils import bytes_to_b64str, to_nano

from app.config import settings

logger = logging.getLogger(__name__)

_TONCENTER_BASE = "https://toncenter.com/api/v2" if settings.ton_network == "mainnet" else "https://testnet.toncenter.com/api/v2"


class TonWalletError(RuntimeError):
    pass


def _load_wallet():
    mnemonic_path = Path(settings.ton_wallet_mnemonic_file)
    if not mnemonic_path.is_absolute():
        mnemonic_path = Path(__file__).resolve().parent.parent.parent / mnemonic_path
    if not mnemonic_path.exists():
        raise TonWalletError(
            f"No wallet mnemonic at {mnemonic_path}. Run scripts/generate_wallet.py first."
        )
    mnemonics = mnemonic_path.read_text(encoding="utf-8").split()
    _, _, _, wallet = Wallets.from_mnemonics(mnemonics, WalletVersionEnum.v4r2, workchain=0)
    return wallet


async def get_wallet_address() -> str:
    wallet = _load_wallet()
    return wallet.address.to_string(True, True, True)


async def get_balance_ton() -> Decimal:
    address = await get_wallet_address()
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(
            f"{_TONCENTER_BASE}/getAddressBalance",
            params={"address": address, "api_key": settings.toncenter_api_key},
        )
        resp.raise_for_status()
        data = resp.json()
    if not data.get("ok"):
        raise TonWalletError(f"getAddressBalance failed: {data}")
    return Decimal(data["result"]) / Decimal(10**9)


async def _get_seqno(address: str) -> int:
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(
            f"{_TONCENTER_BASE}/runGetMethod",
            params={"address": address, "method": "seqno", "stack": "[]", "api_key": settings.toncenter_api_key},
        )
        resp.raise_for_status()
        data = resp.json()
    if not data.get("ok"):
        raise TonWalletError(f"runGetMethod(seqno) failed: {data}")
    stack = data["result"]["stack"]
    if not stack:
        return 0  # uninitialized wallet, no transactions yet
    return int(stack[0][1], 16)


async def send_ton(destination_address: str, amount_ton: Decimal, comment: str = "") -> str:
    """Sends `amount_ton` TON to `destination_address`. Returns the toncenter-assigned tx hash."""
    wallet = _load_wallet()
    address = wallet.address.to_string(True, True, True)
    seqno = await _get_seqno(address)

    query = wallet.create_transfer_message(
        to_addr=destination_address,
        amount=to_nano(str(amount_ton), "ton"),
        seqno=seqno,
        payload=comment,
    )
    boc = bytes_to_b64str(query["message"].to_boc(False))

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{_TONCENTER_BASE}/sendBocReturnHash",
            json={"boc": boc},
            params={"api_key": settings.toncenter_api_key},
        )
        resp.raise_for_status()
        data = resp.json()

    if not data.get("ok"):
        raise TonWalletError(f"sendBoc failed: {data}")

    tx_hash = data["result"]["hash"]
    logger.info("Sent %s TON to %s, tx hash %s", amount_ton, destination_address, tx_hash)
    return tx_hash
