# Finance-with-Python

Financial data analytics with Python, by Dr. Tirthajyoti Sarkar.

The [financeAPI example](financeAPI/Test_FinanceAPI.ipynb) builds pandas DataFrames of company profiles, financial ratios and key metrics, then visualizes those fields with Matplotlib.

## Quick start (offline)

Use Python 3.12 or 3.13. The example runs with bundled **fictional demonstration data**; no API key or network is required.

```bash
python -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
jupyter notebook financeAPI/Test_FinanceAPI.ipynb
```

From a Python session at the repository root:

```python
from financeAPI import FinanceAPI

f = FinanceAPI.demo()
df = f.build_dataframe(["AAPL", "MSFT", "NVDA"])
print(df[["symbol", "Market Cap", "Book Value per Share"]])
f.bar_chart("Book Value per Share")
```

## Optional live mode

The client defaults to [FMP's stable API](https://site.financialmodelingprep.com/developer/docs). Request a key from FMP and set `FMP_API_KEY` in your environment; never put it in source code or commit it. Set `FINANCEAPI_LIVE=1` before launching the notebook to explicitly select live mode. The original `Secret_Key.txt` mechanism remains as a git-ignored fallback for the notebook. Access to the profile, annual key-metrics and annual ratios endpoints depends on your FMP subscription.

```python
import os
from financeAPI import FinanceAPI

f = FinanceAPI(api_key=os.environ["FMP_API_KEY"])
df = f.build_dataframe(["AAPL", "MSFT"])
```

The legacy `registerKey_` method is retained. If a provider account still supports the old v3 API, `FinanceAPI(api_key=..., api_version="v3")` opts in to it. The provider's live behavior and entitlement have not been verified with a real key. Reported metrics are not investment advice.

## Development and testing

```bash
python -m pip install -r requirements-dev.txt
python -m pip check
python -m pytest -q --cov=financeAPI --cov-report=term-missing --cov-fail-under=85
python scripts/run_notebooks.py
```

The last command launches a fresh Jupyter kernel, forces offline demo mode and saves the executed notebook to `artifacts/notebooks/`. GitHub Actions runs the suite on Python 3.12 and 3.13 and uploads executed notebooks as artifacts. Ordinary notebook files are kept without stale outputs.

See [modernization report](MODERNIZATION_REPORT.md) for changes and validation scope.
