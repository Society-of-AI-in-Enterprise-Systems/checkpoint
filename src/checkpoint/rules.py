"""Starter rule checks for Checkpoint.

Each rule takes the payments table and returns a True/False column: True means
"flag this payment". Every flag comes with a plain-English reason, because an
owner needs to know *why* a payment was held.

Run on a CSV:
    python -m checkpoint.rules data/synthetic/payments.csv [--vendors data/synthetic/vendors.csv]
"""

from __future__ import annotations

import argparse
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

REASONS = {
    "duplicate_invoice": "Looks like a repeat of an earlier payment to this vendor",
    "bank_account_changed": "Paying a bank account this vendor doesn't normally use",
    "amount_outlier": "Much larger than this vendor's usual amount",
    "new_vendor_large_bill": "First payment to a new vendor, and it's a large one",
    "lookalike_vendor_name": "Vendor name looks almost like a known vendor, but it's a different vendor",
}


def duplicate_invoice(df: pd.DataFrame, window_days: int = 7) -> pd.Series:
    """Same vendor + invoice number seen before, or same vendor + amount within a few days."""
    d = df.sort_values("payment_date")
    same_invoice = d.duplicated(subset=["vendor_id", "invoice_number"], keep="first")

    prev_date = d.groupby(["vendor_id", "amount"])["payment_date"].shift(1)
    gap = (pd.to_datetime(d["payment_date"]) - pd.to_datetime(prev_date)).dt.days
    same_amount_soon = gap.le(window_days).fillna(False)

    return (same_invoice | same_amount_soon).reindex(df.index)


def bank_account_changed(df: pd.DataFrame, vendors: pd.DataFrame | None = None) -> pd.Series:
    """Destination account differs from the vendor's usual account."""
    if vendors is not None:
        usual = vendors.set_index("vendor_id")["bank_account_hash"]
    else:
        usual = df.groupby("vendor_id")["bank_account_hash"].agg(lambda s: s.mode().iat[0])
    expected = df["vendor_id"].map(usual)
    return expected.notna() & (df["bank_account_hash"] != expected)


def amount_outlier(df: pd.DataFrame, multiple: float = 3.0) -> pd.Series:
    """Amount is more than `multiple` times the vendor's median amount."""
    median = df.groupby("vendor_id")["amount"].transform("median")
    counts = df.groupby("vendor_id")["amount"].transform("size")
    return (counts >= 5) & (df["amount"] > multiple * median)


def new_vendor_large_bill(
    df: pd.DataFrame, vendors: pd.DataFrame | None = None, large_quantile: float = 0.90
) -> pd.Series:
    """A large payment to a vendor that isn't on the approved list.

    Without a vendor list, a vendor's first payment in the data counts as new.
    "Large" means at or above the business's own 90th percentile of payment amounts.
    """
    large = df["amount"] >= df["amount"].quantile(large_quantile)
    if vendors is not None:
        is_new = ~df["vendor_id"].isin(vendors["vendor_id"])
    else:
        order = pd.to_datetime(df["payment_date"]).rank(method="first")
        is_new = order == order.groupby(df["vendor_id"]).transform("min")
    return is_new & large


def _known_names(df: pd.DataFrame, vendors: pd.DataFrame | None) -> pd.DataFrame:
    if vendors is not None and "vendor_name" in vendors.columns:
        return vendors[["vendor_id", "vendor_name"]].drop_duplicates()
    counts = df.groupby("vendor_id").size()
    established = counts[counts >= 5].index
    return df[df["vendor_id"].isin(established)][["vendor_id", "vendor_name"]].drop_duplicates()


def _norm(name: str) -> str:
    return "".join(ch for ch in str(name).lower() if ch.isalnum())


def lookalike_vendor_name(
    df: pd.DataFrame, vendors: pd.DataFrame | None = None, threshold: float = 0.85
) -> pd.Series:
    """Vendor name is very close to a known vendor's name, but the vendor ID is different.

    Catches "Acme Supply" vs "Acrne Supply" or "Acme Supply Co" vs "Acme Supplies Co".
    """
    known = _known_names(df, vendors)
    known_pairs = [(vid, _norm(name)) for vid, name in zip(known["vendor_id"], known["vendor_name"])]

    cache: dict[tuple[str, str], bool] = {}

    def check(vid: str, name: str) -> bool:
        key = (vid, name)
        if key not in cache:
            n = _norm(name)
            cache[key] = any(
                kid != vid and kn != n and SequenceMatcher(None, n, kn).ratio() >= threshold
                for kid, kn in known_pairs
            )
        return cache[key]

    return pd.Series([check(v, n) for v, n in zip(df["vendor_id"], df["vendor_name"])], index=df.index)


def run_all(df: pd.DataFrame, vendors: pd.DataFrame | None = None) -> pd.DataFrame:
    """Run every rule. Returns one True/False column per rule plus `flagged` and `reasons`."""
    flags = pd.DataFrame(
        {
            "duplicate_invoice": duplicate_invoice(df),
            "bank_account_changed": bank_account_changed(df, vendors),
            "amount_outlier": amount_outlier(df),
            "new_vendor_large_bill": new_vendor_large_bill(df, vendors),
            "lookalike_vendor_name": lookalike_vendor_name(df, vendors),
        },
        index=df.index,
    )
    flags["flagged"] = flags.any(axis=1)
    flags["reasons"] = flags.drop(columns="flagged").apply(
        lambda row: "; ".join(REASONS[name] for name, hit in row.items() if hit), axis=1
    )
    return flags


def score(df: pd.DataFrame, flags: pd.DataFrame) -> dict[str, float]:
    """Recall, precision and flag rate against planted fraud (synthetic data only)."""
    truth = df["is_fraud"].astype(bool)
    hit = flags["flagged"]
    caught = (truth & hit).sum()
    return {
        "recall": caught / truth.sum() if truth.sum() else float("nan"),
        "precision": caught / hit.sum() if hit.sum() else float("nan"),
        "flag_rate": hit.mean(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Checkpoint rule checks on a payments CSV.")
    parser.add_argument("payments", type=Path)
    parser.add_argument("--vendors", type=Path, default=None, help="approved vendor list (CSV)")
    args = parser.parse_args()

    df = pd.read_csv(args.payments)
    vendors_path = args.vendors or args.payments.with_name("vendors.csv")
    vendors = pd.read_csv(vendors_path) if vendors_path.exists() else None

    flags = run_all(df, vendors)
    print(f"{len(df):,} payments, {flags['flagged'].sum():,} flagged ({flags['flagged'].mean():.1%})\n")
    print("Flags by rule:")
    for name in REASONS:
        print(f"  {name:<22} {int(flags[name].sum()):>6}")

    if "is_fraud" in df.columns:
        s = score(df, flags)
        print(f"\nAgainst planted fraud: recall {s['recall']:.1%}, precision {s['precision']:.1%}, flag rate {s['flag_rate']:.1%}")


if __name__ == "__main__":
    main()
