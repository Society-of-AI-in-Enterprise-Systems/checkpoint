# Contributing to Checkpoint

## Rules

1. **No real business data in this repo. Ever.** Synthetic data only. Real data, if a business agrees, stays on club machines and never gets committed.
2. **No secrets.** API keys and passwords go in a local `.env` file, which is ignored by git.
3. **No real bank account numbers**, even fake-looking ones. Use `bank_account_hash`.

## Workflow

1. Pick or open an issue and assign it to yourself.
2. Make a branch from `main` named `yourname/short-description`, e.g. `jared/synthetic-generator`.
3. Keep pull requests small: one idea per pull request.
4. Run `pytest` before you open a pull request.
5. One other person reviews before merging into `main`.

## Already did some of your part?

Upload it to `work/<yourname>/` (see the README for the no-code steps). Rough drafts are welcome.

## Where things go

- Work you already did, and anything rough: `work/<yourname>/`
- Exploration: `notebooks/<yourname>/`
- Code other people will use: `src/checkpoint/` with a test in `tests/`
- Decisions (why we chose X over Y): add a short note to `docs/decisions.md`
