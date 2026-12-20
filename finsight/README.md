# FinSight

A local-first personal finance dashboard and wealth simulator built with Python and Streamlit.

## Features

- Record income and expenses in a local SQLite database.
- Review net cash flow, savings rate and spending categories.
- Visualize monthly income and expenses.
- Export transaction history as CSV.
- Plan a savings goal and estimate the time required.
- Simulate compound growth with monthly contributions and an inflation-adjusted value.
- Select a display currency label (display only; no FX conversion).

## Run locally

Requires Python 3.10 or newer.

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501.

## Data and privacy

Transactions are stored in `finsight.db` on the machine running the app. The database is created automatically. Do not commit this file or enter sensitive financial information into a demo deployment.

## Important calculation assumptions

- Savings rate = (total income - total expenses) / total income.
- Savings goal estimate assumes fixed monthly contributions and no interest, fees or withdrawals.
- The wealth simulator assumes a constant annual return, converted to an effective monthly rate, with contributions added at month-end.
- Inflation adjustment divides the nominal future value by cumulative assumed inflation.
- Taxes, fees, market volatility and sequence-of-returns risk are excluded.

## Roadmap

- [ ] Add monthly budgets and budget-vs-actual tracking.
- [ ] Add recurring transactions.
- [ ] Add unit tests for financial calculations.
- [ ] Add account/category filters and date-range analysis.
- [ ] Add optional encrypted backup/export.
- [ ] Add a deployment guide that does not expose personal data.

## Disclaimer

FinSight is an educational software project, not financial advice. Simulated returns are hypothetical and do not predict future performance.
