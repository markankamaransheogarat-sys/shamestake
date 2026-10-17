"""Run manually after converting forfeited Stars to TON via Fragment.

Usage:
    python scripts/reconcile_payouts.py --received-ton 12.5 [--dry-run]

Splits the TON you just received proportionally across every PENDING payout
(by their stars_amount share) and sends it on-chain to each destination
address, marking each row PAID with its tx hash. --dry-run prints the plan
without sending anything or touching the database.
"""
import argparse
import asyncio
import sys
from datetime import datetime, timezone
from decimal import Decimal

sys.path.insert(0, ".")

from sqlalchemy import select

from app.db import async_session_factory
from app.models import Payout, PayoutStatus
from app.services import ton_wallet


async def main(received_ton: Decimal, dry_run: bool) -> None:
    async with async_session_factory() as db:
        result = await db.execute(select(Payout).where(Payout.status == PayoutStatus.PENDING))
        pending = list(result.scalars().all())

        if not pending:
            print("No pending payouts.")
            return

        total_stars = sum(p.stars_amount for p in pending)
        print(f"{len(pending)} pending payout(s), {total_stars} stars total, distributing {received_ton} TON\n")

        for payout in pending:
            share = (Decimal(payout.stars_amount) / Decimal(total_stars)) * received_ton
            share = share.quantize(Decimal("0.000000001"))
            label = payout.destination_label or payout.destination_address
            print(f"  {payout.stars_amount} stars -> {label} ({payout.destination_address}): {share} TON")

            if dry_run:
                continue

            try:
                tx_hash = await ton_wallet.send_ton(
                    payout.destination_address, share, comment=f"ShameStake payout {payout.commitment_id}"
                )
            except Exception as exc:  # noqa: BLE001
                print(f"    FAILED: {exc}")
                payout.status = PayoutStatus.FAILED
                await db.commit()
                continue

            payout.status = PayoutStatus.PAID
            payout.ton_amount_paid = share
            payout.tx_hash = tx_hash
            payout.paid_at = datetime.now(timezone.utc)
            await db.commit()
            print(f"    sent, tx {tx_hash}")

        if dry_run:
            print("\nDry run — nothing was sent, database unchanged.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--received-ton", type=Decimal, required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    asyncio.run(main(args.received_ton, args.dry_run))
