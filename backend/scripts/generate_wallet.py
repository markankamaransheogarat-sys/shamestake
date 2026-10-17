"""Run once to create the platform's TON payout wallet.

Writes the mnemonic straight to a local file (never printed to stdout) and
prints only the public address, which is safe to share.
"""
from pathlib import Path

from tonsdk.contract.wallet import WalletVersionEnum, Wallets

OUT_FILE = Path(__file__).resolve().parent.parent / "ton_wallet_mnemonic.txt"

mnemonics, pub_k, priv_k, wallet = Wallets.create(WalletVersionEnum.v4r2, workchain=0)

OUT_FILE.write_text(" ".join(mnemonics), encoding="utf-8")

print(f"Mnemonic written to: {OUT_FILE}")
print("Back this file up somewhere offline, then keep it out of git (already covered by .gitignore).")
print()
print("Wallet address (bounceable, safe to share/fund):")
print(wallet.address.to_string(True, True, True))
