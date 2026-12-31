# Modernization report — Finance-with-Python

## Scope and changes

- Retained the original FinanceAPI example, notebook sequence, author credit, financial data collection, filters, bar charts and scatter plots.
- Replaced removed pandas.np access and deprecated Matplotlib annotation usage; made charting robust to nonconsecutive DataFrame indexes, missing values and zero-sized markers.
- Migrated live requests to documented FMP stable profile, annual key-metrics and annual ratios endpoints. Preserved the public registration, build and plotting method names and the notebook's legacy field aliases. Explicit v3 mode supports the original wrapped response shapes. The three raw response attributes now hold normalized individual records rather than the old provider-specific wrappers.
- Added timeout, URL query encoding, response validation, credential-safe HTTP errors, and git-ignore rules for local keys.
- Preserved profile market capitalization instead of replacing it with dated annual metrics; kept separate metric/ratio reporting dates. Replaced obsolete ticker examples with META and GOOGL.
- Added a fictional six-company fixture and offline default mode. Live mode is opt-in and remains unverified without real provider credentials.
- Added Python 3.12/3.13 dependency ranges, development dependencies, automated regression tests, notebook execution script and a GitHub Actions matrix.

## Local verification

| Check | Result |
| --- | --- |
| Python 3.12.16 | 19 tests passed, 93.20% statement coverage |
| Python 3.13.5 | 19 tests passed, 93.20% statement coverage |
| Notebook code-cell execution | All 19 code cells passed in sequence; six demo companies, five filtered companies, five figures verified |
| Direct notebook-directory import | Passed |
| Core dependencies | NumPy 2.6.0, pandas 3.1.2, Matplotlib 3.11.2 |
| Jupyter fresh-kernel run | Blocked locally by sandbox socket restrictions (both TCP and IPC); CI workflow runs this separately |
| Live authenticated request | Not run; account access and current entitlement not verified |

The local notebook code-cell test executes the real notebook source in a shared Python namespace. This is not a substitute for the separate fresh-kernel test; it verifies calculation and plotting without requiring local socket privileges.

## Continuous integration

The workflow runs dependency installation/checks, pytest with an 85% coverage floor, and fresh-kernel execution using nbclient, then uploads the executed notebook. It forces offline mode and requires no API credentials. The workflow is designed for GitHub-hosted runners; check the PR's Actions status for the actual remote outcome.

## Remaining risks

- Real provider response schemas, annual period access and quotas can change. The client uses a tested mock of the documented contract, not a live integration test.
- Current profile prices and market capitalization and annual financial ratios can describe different dates; users must interpret them appropriately.
- The legacy v3 option is only for accounts that still support those endpoints and is validated against a mock.
- Demo figures are entirely synthetic, not financial recommendations or actual historical observations.
