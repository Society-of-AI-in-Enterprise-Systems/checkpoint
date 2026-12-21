"""Generate fake vendor payments with planted fraud.

Every row is made up. Planted fraud is marked in `is_fraud` and `fraud_type`
so we can measure how much each check catches.

Usage:
    python scripts/generate_synthetic_payments.py --rows 5000 --out data/synthetic/payments.csv
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

FRAUD_TYPES = ["duplicate_invoice", "bank_change", "inflated_amount", "fake_vendor"]


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def make_vendors(n: int, rng: np.random.Generator) -> pd.DataFrame:
    kinds = ["Supply", "Freight", "Packaging", "Parts", "Services", "Utilities", "Printing", "Cleaning"]
    rows = []
    for i in range(n):
        typical = float(rng.choice([150, 400, 900, 2500, 6000]))
        rows.append(
            {
                "vendor_id": f"V{i:03d}",
                "vendor_name": f"{rng.choice(kinds)} Co {i:03d}",
                "bank_account_hash": _hash(f"bank-{i}"),
                "typical_amount": typical,
            }
        )
    return pd.DataFrame(rows)


def make_payments(rows: int, vendors: pd.DataFrame, fraud_rate: float, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n_fraud = int(rows * fraud_rate)
    n_normal = rows - n_fraud

    # Normal payments: weekdays across one year, amounts around each vendor's typical amount.
    weekdays = pd.bdate_range("2026-01-01", "2026-12-31")
    picks = vendors.sample(n=n_normal, replace=True, random_state=seed).reset_index(drop=True)
    normal = pd.DataFrame(
        {
            "vendor_id": picks["vendor_id"],
            "vendor_name": picks["vendor_name"],
            "invoice_number": [f"INV-{rng.integers(10_000, 99_999)}" for _ in range(n_normal)],
            "amount": (picks["typical_amount"] * rng.lognormal(0, 0.25, n_normal)).round(2),
            "bank_account_hash": picks["bank_account_hash"],
            "payment_date": rng.choice(weekdays, n_normal),
            "approved_by": rng.choice(["owner", "manager", "bookkeeper"], n_normal),
            "is_fraud": 0,
            "fraud_type": "",
        }
    )

    # Planted fraud: copy a real-looking payment, then break it in one way.
    all_days = pd.date_range("2026-01-01", "2026-12-31")
    fraud_rows = []
    for _ in range(n_fraud):
        base = normal.iloc[int(rng.integers(0, n_normal))].copy()
        kind = FRAUD_TYPES[int(rng.integers(0, len(FRAUD_TYPES)))]
        if kind == "duplicate_invoice":
            base["payment_date"] = pd.Timestamp(base["payment_date"]) + pd.Timedelta(days=int(rng.integers(1, 6)))
        elif kind == "bank_change":
            base["bank_account_hash"] = _hash(f"scam-{rng.integers(1e9)}")
            base["invoice_number"] = f"INV-{rng.integers(10_000, 99_999)}"
            base["payment_date"] = rng.choice(all_days)
        elif kind == "inflated_amount":
            base["amount"] = round(float(base["amount"]) * float(rng.uniform(4, 10)), 2)
            base["invoice_number"] = f"INV-{rng.integers(10_000, 99_999)}"
        elif kind == "fake_vendor":
            fake_id = f"X{rng.integers(100, 999)}"
            base["vendor_id"] = fake_id
            base["vendor_name"] = f"Supply Co {fake_id}"
            base["bank_account_hash"] = _hash(f"fake-{fake_id}")
            base["invoice_number"] = f"INV-{rng.integers(10_000, 99_999)}"
            base["payment_date"] = rng.choice(all_days)
        base["is_fraud"] = 1
        base["fraud_type"] = kind
        fraud_rows.append(base)

    df = pd.concat([normal, pd.DataFrame(fraud_rows)], ignore_index=True)
    df["payment_date"] = pd.to_datetime(df["payment_date"]).dt.date
    df = df.sample(frac=1, random_state=seed).sort_values("payment_date", kind="stable").reset_index(drop=True)
    df.insert(0, "payment_id", [f"P{i:06d}" for i in range(len(df))])
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rows", type=int, default=5000)
    parser.add_argument("--vendors", type=int, default=40)
    parser.add_argument("--fraud-rate", type=float, default=0.03)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", type=Path, default=Path("data/synthetic/payments.csv"))
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    vendors = make_vendors(args.vendors, rng)
    payments = make_payments(args.rows, vendors, args.fraud_rate, args.seed)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    payments.to_csv(args.out, index=False)
    vendors[["vendor_id", "vendor_name", "bank_account_hash"]].to_csv(args.out.with_name("vendors.csv"), index=False)
    print(f"Wrote {len(payments):,} payments ({payments['is_fraud'].sum()} planted fraud) to {args.out}")
    print(f"Wrote {len(vendors)} approved vendors to {args.out.with_name('vendors.csv')}")


if __name__ == "__main__":
    main()
