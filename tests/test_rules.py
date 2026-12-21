import pandas as pd

from checkpoint import rules


def _payments():
    return pd.DataFrame(
        {
            "payment_id": ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"],
            "vendor_id": ["V1", "V1", "V1", "V1", "V1", "V1", "V2", "X9", "X7"],
            "vendor_name": [
                "Acme Packaging", "Acme Packaging", "Acme Packaging", "Acme Packaging",
                "Acme Packaging", "Acme Packaging", "Brightline Freight",
                "Acrne Packaging", "Prime Supply LLC",
            ],
            "invoice_number": ["A1", "A2", "A3", "A4", "A1", "A6", "B1", "C1", "D1"],
            "amount": [100.0, 110.0, 95.0, 105.0, 100.0, 900.0, 50.0, 70.0, 5000.0],
            "bank_account_hash": ["b1", "b1", "b1", "b1", "b1", "b1", "zz", "x9", "x7"],
            "payment_date": [
                "2026-03-02", "2026-03-09", "2026-03-16", "2026-03-23",
                "2026-03-24", "2026-03-30", "2026-03-31", "2026-04-01", "2026-04-02",
            ],
        }
    )


def _vendors():
    return pd.DataFrame(
        {
            "vendor_id": ["V1", "V2"],
            "vendor_name": ["Acme Packaging", "Brightline Freight"],
            "bank_account_hash": ["b1", "b2"],
        }
    )


def test_duplicate_invoice_flags_repeat():
    flags = rules.duplicate_invoice(_payments())
    assert flags.tolist() == [False, False, False, False, True, False, False, False, False]


def test_bank_account_changed_uses_vendor_list():
    flags = rules.bank_account_changed(_payments(), _vendors())
    assert flags.tolist() == [False] * 6 + [True, False, False]


def test_amount_outlier_flags_big_jump():
    flags = rules.amount_outlier(_payments())
    assert flags.iloc[5]
    assert flags.sum() == 1


def test_new_vendor_large_bill():
    flags = rules.new_vendor_large_bill(_payments(), _vendors())
    assert flags.tolist() == [False] * 8 + [True]  # new vendor, $5,000


def test_new_vendor_small_bill_is_not_flagged():
    flags = rules.new_vendor_large_bill(_payments(), _vendors())
    assert not flags.iloc[7]  # new vendor, but only $70


def test_lookalike_vendor_name():
    flags = rules.lookalike_vendor_name(_payments(), _vendors())
    assert flags.tolist() == [False] * 7 + [True, False]  # "Acrne" vs "Acme"


def test_run_all_gives_reasons():
    out = rules.run_all(_payments(), _vendors())
    assert out.loc[7, "flagged"]
    assert "almost like a known vendor" in out.loc[7, "reasons"]
    assert out.loc[0, "reasons"] == ""
