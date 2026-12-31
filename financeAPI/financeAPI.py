"""Financial Modeling Prep client and small financial-data plotting utilities.

Use FinanceAPI.demo() for a deterministic, offline demonstration. Live requests
use FMP's stable API by default; an explicit v3 mode retains the old schema.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlencode, urlsplit
from urllib.request import urlopen

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


class FinanceAPIError(RuntimeError):
    """A request failed or an endpoint returned an unexpected response."""


def _read_json(url, timeout):
    # Do not include the request URL or server error text in exceptions: the
    # query string contains the API key.
    try:
        with urlopen(url, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as exc:
        raise FinanceAPIError(f"Financial data request failed (HTTP {exc.code}).") from None
    except (URLError, OSError, ValueError):
        raise FinanceAPIError("Financial data request failed or returned invalid JSON.") from None


class FinanceAPI:
    """Retrieve company profiles, annual key metrics and annual ratios."""

    _BASE = "https://financialmodelingprep.com"
    _V3 = {"profile": "company/profile", "key-metrics": "company-key-metrics",
           "ratios": "ratios"}
    _IDENTIFIERS = {"symbol", "companyName", "cik", "isin", "cusip", "date",
                    "fiscalYear", "calendarYear", "period", "reportedCurrency",
                    "currency", "zip"}
    _ALIASES = {
        "Market Cap": ("marketCap", "mktCap"),
        "Book Value per Share": ("bookValuePerShare",),
        "Enterprise Value over EBITDA": ("evToEBITDA", "enterpriseValueMultiple"),
        "debtEquityRatio": ("debtToEquityRatio",),
    }

    def __init__(self, api_key=None, *, timeout=15, api_version="stable", transport=None):
        if api_version not in {"stable", "v3"}:
            raise ValueError("api_version must be 'stable' or 'v3'.")
        if not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be positive and finite.")
        self.key = ""
        self.key_registered = False
        self.timeout = timeout
        self.api_version = api_version
        self._transport = transport or _read_json
        self.profile = None
        self.metrics = None
        self.ratios = None
        self.df = pd.DataFrame()
        if api_key is not None:
            self.registerKey_(api_key)

    @classmethod
    def demo(cls):
        """Create a client whose requests use bundled fictional data, not the network."""
        path = Path(__file__).with_name("demo_data.json")
        dataset = json.loads(path.read_text(encoding="utf-8"))

        def transport(url, timeout):
            parsed = urlsplit(url)
            endpoint = parsed.path.rsplit("/", 1)[-1]
            symbol = parse_qs(parsed.query).get("symbol", [""])[0]
            try:
                return [dataset[symbol][endpoint].copy()]
            except KeyError:
                raise FinanceAPIError(f"No demo record for {symbol}.") from None

        return cls(api_key="offline-demo", transport=transport)

    def registerKey_(self, key):
        """Register a key, retaining the original public method name."""
        if not isinstance(key, str) or not key.strip():
            raise ValueError("API key must be a non-empty string.")
        self.key = key.strip()
        self.key_registered = True

    def __repr__(self):
        return "This is a finance API class.\n"

    def _ready(self):
        if not self.key_registered:
            print("API key not registered yet.")
        return self.key_registered

    @staticmethod
    def _symbol(symbol):
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError("A ticker symbol must be a non-empty string.")
        return symbol.strip().upper()

    def _fetch(self, endpoint, symbol):
        symbol = self._symbol(symbol)
        if self.api_version == "stable":
            params = {"symbol": symbol, "apikey": self.key}
            if endpoint != "profile":
                params.update(period="annual", limit=1)
            url = f"{self._BASE}/stable/{endpoint}?{urlencode(params)}"
        else:
            params = {"apikey": self.key}
            url = f"{self._BASE}/api/v3/{self._V3[endpoint]}/{quote(symbol, safe='')}?{urlencode(params)}"

        data = self._transport(url, self.timeout)
        # Legacy profile/metric endpoints used wrapper objects; the stable
        # endpoints return arrays. Normalize both to a single record.
        if isinstance(data, dict):
            if endpoint == "profile":
                data = data.get("profile")
            elif endpoint == "key-metrics":
                data = data.get("metrics")
        record = data[0] if isinstance(data, list) and data else data
        if not isinstance(record, dict) or not record or (
            "Error Message" in record or "error" in record or "message" in record
        ):
            raise FinanceAPIError(f"No valid {endpoint} data for {symbol}. Check API access and symbol.")
        if record.get("symbol") and str(record["symbol"]).upper() != symbol:
            raise FinanceAPIError(f"Unexpected symbol in {endpoint} response for {symbol}.")
        return record

    def profile_data_(self, symbol):
        """Populate the company profile."""
        if self._ready():
            self.profile = self._fetch("profile", symbol)

    def metrics_data_(self, symbol):
        """Populate the most recent annual key metrics."""
        if self._ready():
            self.metrics = self._fetch("key-metrics", symbol)

    def ratios_data_(self, symbol):
        """Populate the most recent annual financial ratios."""
        if self._ready():
            self.ratios = self._fetch("ratios", symbol)

    def build_dict(self, symbol):
        """Return a combined company record with legacy notebook field aliases."""
        if not self._ready():
            return None
        symbol = self._symbol(symbol)
        # Fetch atomically so a failed second/third request cannot leave mixed
        # state from two companies in the client.
        profile = self._fetch("profile", symbol)
        metrics = self._fetch("key-metrics", symbol)
        ratios = self._fetch("ratios", symbol)
        self.profile, self.metrics, self.ratios = profile, metrics, ratios
        record = {**profile, **metrics, **ratios, "symbol": symbol}
        # Preserve current profile market capitalization; annual metric market
        # capitalization can be as of the reporting date instead.
        for key in ("marketCap", "mktCap", "price", "companyName", "currency"):
            if profile.get(key) is not None:
                record[key] = profile[key]
        # Keep date/period provenance separately for the two financial records.
        record["metrics_date"] = metrics.get("date")
        record["ratios_date"] = ratios.get("date")
        for alias, candidates in self._ALIASES.items():
            # Legacy Market Cap from a metrics record may overlap the profile.
            # Prefer the stable, current profile when available.
            if alias == "Market Cap":
                for key in ("marketCap", "mktCap", "Market Cap"):
                    if profile.get(key) is not None:
                        record[alias] = profile[key]
                        break
            if record.get(alias) is None:
                for key in candidates:
                    if record.get(key) is not None:
                        record[alias] = record[key]
                        break
        return record

    def available_data(self, data_type="profile"):
        """Print and return populated field names for the last fetched record."""
        if data_type not in {"profile", "metrics", "ratios"}:
            raise ValueError("data_type must be profile, metrics or ratios.")
        record = getattr(self, data_type)
        if record is None:
            raise ValueError(f"No {data_type} data loaded yet.")
        fields = [key for key, value in record.items() if value is not None]
        print(f"Following data are available for {data_type}")
        print("=" * 60)
        print(", ".join(fields) + ("." if fields else ""))
        return fields

    def replace_None_(self):
        """Normalize missing values without the removed pandas.np alias."""
        self.df = self.df.where(self.df.notna(), np.nan)

    def cols_numeric_(self):
        """Convert wholly numeric columns, preserving identifiers and text."""
        for column in self.df:
            if column in self._IDENTIFIERS or column.endswith("_date"):
                continue
            values = self.df[column]
            if not values.notna().any() or pd.api.types.is_bool_dtype(values):
                continue
            numeric = pd.to_numeric(values, errors="coerce")
            if numeric.notna().sum() == values.notna().sum():
                self.df[column] = numeric

    def build_dataframe(self, lst):
        """Build a DataFrame for the requested symbols, preserving input order."""
        if not self._ready():
            return None
        if isinstance(lst, (str, bytes)):
            raise TypeError("Pass an iterable of ticker symbols, not a string.")
        records = [self.build_dict(symbol) for symbol in lst]
        self.df = pd.DataFrame(records)
        self.replace_None_()
        self.cols_numeric_()
        return self.df

    def _plot_columns(self, *columns):
        missing = [column for column in columns if column not in self.df]
        if missing:
            raise KeyError(f"Missing chart fields: {', '.join(missing)}")
        if self.df.empty:
            raise ValueError("No company data to plot.")

    def bar_chart(self, var="price", *, show=True, **kwargs):
        """Plot a metric by company name; return the Matplotlib Axes."""
        self._plot_columns("companyName", var)
        _, ax = plt.subplots(figsize=(10, 4))
        ax.bar(self.df["companyName"], pd.to_numeric(self.df[var], errors="coerce"), **kwargs)
        ax.set_title(var, fontsize=18)
        ax.set_ylabel(var, fontsize=16)
        ax.tick_params(axis="x", labelrotation=45, labelsize=14)
        ax.tick_params(axis="y", labelsize=14)
        ax.figure.tight_layout()
        if show:
            plt.show()
        return ax

    def scatter(self, varX, varY, sizeZ=None, *, show=True, **kwargs):
        """Plot two numeric metrics; optionally scale marker area by a third."""
        fields = ["symbol", varX, varY] + ([sizeZ] if sizeZ is not None else [])
        self._plot_columns(*fields)
        x = pd.to_numeric(self.df[varX], errors="coerce").to_numpy(dtype=float)
        y = pd.to_numeric(self.df[varY], errors="coerce").to_numpy(dtype=float)
        valid = np.isfinite(x) & np.isfinite(y)
        sizes = np.full(len(self.df), 200.0)
        if sizeZ is not None:
            z = pd.to_numeric(self.df[sizeZ], errors="coerce").to_numpy(dtype=float)
            valid &= np.isfinite(z)
            if valid.any():
                max_abs = np.abs(z[valid]).max()
                if max_abs > 0:
                    sizes[valid] = 1000 * (z[valid] / max_abs) ** 2
        if not valid.any():
            raise ValueError("No finite values to plot.")
        _, ax = plt.subplots(figsize=(10, 4))
        ax.scatter(x[valid], y[valid], s=sizes[valid], **kwargs)
        # Positional iteration also works on filtered/nonconsecutive indexes.
        for label, xi, yi in zip(self.df["symbol"].to_numpy()[valid], x[valid], y[valid]):
            ax.annotate(str(label), xy=(xi, yi))
        ax.set_title(f"{varX} vs. {varY}", fontsize=18)
        ax.set_xlabel(varX, fontsize=16)
        ax.set_ylabel(varY, fontsize=16)
        ax.tick_params(labelsize=14)
        ax.figure.tight_layout()
        if show:
            plt.show()
        return ax
