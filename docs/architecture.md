# Checkpoint architecture (v0)

## The flow

1. **Payment request comes in.** Vendor, amount, invoice number, bank account, date, who approved it.
2. **Clean and build features.** Compare each payment against that vendor's history and the business's vendor list.
3. **Score it two ways.**
   - **Rules:** simple checks a bookkeeper would understand. Each rule returns a flag and a plain-English reason.
   - **Model (stage 2):** learns patterns the rules miss. Must beat the rules on the same test set to earn its place.
4. **Combine into a risk score with reasons.** A score alone is useless to an owner. Every flag says *why*.
5. **Human review.** Low risk goes through. High risk waits for the owner to approve or reject.

## Data model (shared field names)

Every part of the code uses these column names. Change them only by pull request, and update this table.

| Column | Type | Meaning |
| --- | --- | --- |
| `payment_id` | string | Unique ID for this payment |
| `vendor_id` | string | Vendor's ID in the business's vendor list |
| `vendor_name` | string | Vendor name as typed on the invoice |
| `invoice_number` | string | Invoice number from the vendor |
| `amount` | float | Payment amount in USD |
| `bank_account_hash` | string | Hash of the destination account (never the real number) |
| `payment_date` | date | Date the payment is scheduled |
| `approved_by` | string | Who approved it |
| `is_fraud` | int (0/1) | Synthetic data only: the planted answer, for testing |
| `fraud_type` | string | Synthetic data only: which kind of fraud was planted |

## The 5 version-1 checks (in `src/checkpoint/rules.py`)

| Rule | Flags when | Why it matters |
| --- | --- | --- |
| Duplicate invoice | Same vendor + invoice number, or same vendor + amount within 7 days | Double billing and double payment |
| Bank account changed | A vendor's destination account differs from its usual one | The classic vendor-impersonation scam |
| Amount outlier | Amount is far above that vendor's normal range | Inflated or fake invoices |
| New vendor, large bill | A vendor not on the approved list, with an amount in the business's top 10% | Fake vendors set up to receive one big payment |
| Lookalike vendor name | Name almost matches a known vendor ("Acrne" vs "Acme") but it's a different vendor | Impersonation that a busy owner won't notice |

## How we measure (owned by the measurement lead)

On synthetic data with planted fraud:

- **Recall:** of the planted fraud, what % did we catch?
- **Precision:** of what we flagged, what % was actually fraud?
- **Flag rate:** what % of all payments get flagged? Owners won't review more than a few a week.

Report all three every time. A checker that flags everything catches 100% of fraud and is useless.

## Hardware

- Rules and small models run on any laptop.
- Language-model features (reading invoice text, writing explanations) run locally on the club's DGX Spark-class machine, so business data never goes to a cloud API.
