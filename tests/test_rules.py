import pandas as pd

from checkpoint import rules


def _payments():
    return pd.DataFrame(
        {
            "payment_id": ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8"],
            "vendor_id": ["V1", "V1", "V1", "V1", "V1", "V1", "V2", "X9"],
            "invoice_number": ["A1", "A2", "A3", "A4", "A1", "A6", "B1", "C1"],
            "amount": [100.0, 110.0, 95.0, 105.0, 100.0, 900.0, 50.0, 70.0],
            "bank_account_hash": ["b1", "b1", "b1", "b1", "b1", "b1", "zz", "x9"],
            "payment_date": [
                "2026-03-02", "2026-03-09", "2026-03-16", "2026-03-23",
                "2026-03-24", "2026-03-30", "2026-03-31", "2026-04-04",
            ],
        }
    )


def _vendors():
    return pd.DataFrame({"vendor_id": ["V1", "V2"], "bank_account_hash": ["b1", "b2"]})


def test_duplicate_invoice_flags_repeat():
    flags = rules.duplicate_invoice(_payments())
    assert flags.tolist() == [False, False, False, False, True, False, False, False]


def test_bank_account_changed_uses_vendor_list():
    flags = rules.bank_account_changed(_payments(), _vendors())
    assert flags.tolist() == [False] * 6 + [True, False]


def test_amount_outlier_flags_big_jump():
    flags = rules.amount_outlier(_payments())
    assert flags.iloc[5]
    assert flags.sum() == 1


def test_unknown_vendor():
    flags = rules.unknown_vendor(_payments(), _vendors())
    assert flags.tolist() == [False] * 7 + [True]


def test_weekend_payment():
    flags = rules.weekend_payment(_payments())
    assert flags.tolist() == [False] * 7 + [True]  # 2026-04-04 is a Saturday


def test_run_all_gives_reasons():
    out = rules.run_all(_payments(), _vendors())
    assert out.loc[7, "flagged"]
    assert "approved vendor list" in out.loc[7, "reasons"]
    assert out.loc[0, "reasons"] == ""
