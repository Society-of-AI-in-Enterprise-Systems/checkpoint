# Checkpoint

**An AI "second look" on small-business vendor payments, before the money leaves.**

Checkpoint is the AABS (Applied AI in Business & Society, Cal State LA) fintech flagship project. A small business is about to pay a vendor. Checkpoint scores that payment for risk (changed bank details, large bills from new vendors, unusual amounts, duplicate invoices, lookalike vendor names) and flags the risky ones for a human to review before anything is sent.

Small businesses are hit hardest by payment fraud and have the fewest controls. Checkpoint is built for them.

## Status

| Stage | What it means | Status |
| --- | --- | --- |
| 0. Repo and synthetic data | Shared code base, fake payment data with planted fraud | In progress |
| 1. Rule checks | The 5 checks: changed bank details, new vendor with a large bill, unusual amount, duplicate invoice, lookalike vendor name | Started (`src/checkpoint/rules.py`) |
| 2. Model | A model that learns risk from features, compared against rules | Not started |
| 3. Review screen | A simple page where an owner sees flagged payments and why | Not started |
| 4. Real-world test | Run on a real business's payments, with permission | Not started |

### First baseline (2026-12-21)

On 5,000 synthetic payments with 150 planted fraud cases, the 5 checks catch 97.3% of the fraud and flag 3.0% of payments (97.3% of flags are real fraud). The 4 misses are new-vendor bills that weren't big enough to count as "large."

**That number is too good to trust.** The planted fraud is obvious on purpose. The next job is harder fraud that looks like real life:

- invoices inflated by 15–40%, not 4–10x
- a bank change that sticks for several payments
- fake vendors that pass a name check (a whole new name, not one letter off)
- normal payments that look odd but aren't (a real one-time big order)

The rules need to keep working once the data gets realistic, and the model (stage 2) has to beat them.

## How it works

```
payment request -> clean + features -> rule checks + model -> risk score + reasons -> human review
```

See [`docs/architecture.md`](docs/architecture.md).

## Repo layout

```
checkpoint/
  data/              # synthetic data only (see data/README.md)
  docs/              # architecture, roles, decisions
  notebooks/         # exploration; one folder per person
  scripts/           # data generation and one-off tools
  src/checkpoint/    # the product code
  tests/             # tests for src/
```

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .

# make fake payments with planted fraud
python scripts/generate_synthetic_payments.py --rows 5000 --out data/synthetic/payments.csv

# run the rule checks
python -m checkpoint.rules data/synthetic/payments.csv

# run tests
pytest
```

## Already did some of your part?

Add it, even if it's rough. Put it in your own folder under [`work/`](work/) (for example `work/michael/`).

**Easiest way (no coding needed):**

1. Open your folder on GitHub, like `work/michael`.
2. Click **Add file**, then **Upload files**.
3. Drag in your docs, notebooks, slides or code.
4. At the bottom, choose **Create a new branch**, then **Propose changes**, and open the pull request.

Then fill in the short table in your folder's README: what each file is and whether it's a draft or done.

You need to be added to the repo first. Ask Daniel.

## How to contribute

Read [`CONTRIBUTING.md`](CONTRIBUTING.md). Short version: one branch per person, small pull requests, no real business data, no secrets.

## Team

See [`docs/roles.md`](docs/roles.md).
