# Python package to collect financial metrics and ratios data
## Dr. Tirthajyoti Sarkar, Fremont, CA, June 2020

This Python client interfaces with [Financial Modeling Prep](https://financialmodelingprep.com/) and builds pandas DataFrames with company profile, key metric, and ratio data. It also provides simple bar charts and scatter plots.

The [example notebook](Test_FinanceAPI.ipynb) now runs offline by default with clearly labeled fictional demonstration records. The original plotting method names and fields used by the notebook remain available.

For real data, obtain your own FMP API key, set `FMP_API_KEY` and opt in by setting `FINANCEAPI_LIVE=1` before opening the notebook. The old git-ignored `Secret_Key.txt` file is also supported. Credentials and provider access are your responsibility; current live endpoint entitlement has not been verified.

See the [repository README](../README.md) for setup, live mode and regression testing.
