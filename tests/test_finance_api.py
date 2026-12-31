"""Offline regression tests for API contracts, normalization and plotting."""

from urllib.parse import parse_qs, urlsplit

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from financeAPI import FinanceAPI, FinanceAPIError


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def test_no_key_does_not_call_transport():
    def fail(*args):
        pytest.fail("Request was made without registering a key")
    f = FinanceAPI(transport=fail)
    assert f.build_dict("AAPL") is None
    assert f.build_dataframe(["AAPL"]) is None
    assert not f.key_registered


@pytest.mark.parametrize("key", [None, "", "   ", 123])
def test_invalid_key(key):
    with pytest.raises(ValueError):
        FinanceAPI().registerKey_(key)


def test_stable_contract_query_encoding_and_aliases():
    calls = []
    def transport(url, timeout):
        parsed = urlsplit(url)
        query = parse_qs(parsed.query)
        calls.append((parsed.path, query, timeout))
        if parsed.path.endswith("/profile"):
            return [{"symbol": "BRK.B", "marketCap": 123, "companyName": "Demo", "price": 10}]
        if parsed.path.endswith("/key-metrics"):
            return [{"symbol": "BRK.B", "marketCap": 99, "evToEBITDA": 7, "date": "2020-12-31"}]
        return [{"symbol": "BRK.B", "bookValuePerShare": 5, "debtToEquityRatio": 2,
                 "quickRatio": 1.4, "date": "2020-12-31"}]

    f = FinanceAPI(" x&y ", timeout=3, transport=transport)
    record = f.build_dict(" brk.b ")
    assert [x[0] for x in calls] == ["/stable/profile", "/stable/key-metrics", "/stable/ratios"]
    assert all(c[1]["apikey"] == ["x&y"] and c[1]["symbol"] == ["BRK.B"] and c[2] == 3 for c in calls)
    assert calls[1][1]["period"] == ["annual"] and calls[1][1]["limit"] == ["1"]
    assert record["Market Cap"] == 123
    assert record["marketCap"] == 123
    assert record["Book Value per Share"] == 5
    assert record["Enterprise Value over EBITDA"] == 7
    assert record["debtEquityRatio"] == 2
    assert record["metrics_date"] == "2020-12-31"


def test_legacy_wrapped_contract():
    def transport(url, timeout):
        if "/company/profile/" in url:
            return {"symbol": "AAPL", "profile": {"companyName": "Example", "mktCap": 100}}
        if "/company-key-metrics/" in url:
            return {"symbol": "AAPL", "metrics": [{"Book Value per Share": 8, "Market Cap": 90}]}
        return [{"debtEquityRatio": 0.3, "quickRatio": 1.2, "symbol": "AAPL", "date": "2020"}]
    f = FinanceAPI("dummy", api_version="v3", transport=transport)
    r = f.build_dict("AAPL")
    assert r["Market Cap"] == 100
    assert r["Book Value per Share"] == 8
    assert r["debtEquityRatio"] == 0.3
    assert r["quickRatio"] == 1.2


@pytest.mark.parametrize("response", [[], None, {"Error Message": "invalid key"}, [{"symbol": "WRONG"}], [1]])
def test_malformed_response(response):
    f = FinanceAPI("not-a-real-key", transport=lambda url, timeout: response)
    with pytest.raises(FinanceAPIError) as exc:
        f.build_dict("AAPL")
    assert "not-a-real-key" not in str(exc.value)


def test_demo_dataframe_and_legacy_aliases():
    f = FinanceAPI.demo()
    df = f.build_dataframe(["MSFT", "AAPL", "CRM"])
    assert df["symbol"].tolist() == ["MSFT", "AAPL", "CRM"]
    assert all("(demo)" in name for name in df["companyName"])
    assert pd.api.types.is_numeric_dtype(df["Market Cap"])
    assert df.loc[0, "Market Cap"] == 780e9
    assert df.loc[1, "Book Value per Share"] == 9.0
    assert f.available_data("ratios") == ["symbol", "date", "period", "bookValuePerShare", "debtToEquityRatio", "quickRatio"]
    with pytest.raises(FinanceAPIError):
        f.build_dict("UNKNOWN")


def test_numeric_and_identifier_conversion():
    f = FinanceAPI()
    f.df = pd.DataFrame({"cik": ["00001", "00002"], "number": ["2.5", None],
                         "mixed": ["10", "text"], "flag": [True, False]})
    f.replace_None_()
    f.cols_numeric_()
    assert f.df["cik"].tolist() == ["00001", "00002"]
    assert f.df["number"].iloc[0] == 2.5
    assert pd.isna(f.df["number"].iloc[1])
    assert f.df["mixed"].tolist() == ["10", "text"]
    assert f.df["flag"].tolist() == [True, False]


def test_empty_and_invalid_data_types():
    f = FinanceAPI.demo()
    assert f.build_dataframe([]).empty
    with pytest.raises(TypeError):
        f.build_dataframe("AAPL")
    with pytest.raises(ValueError):
        f.available_data("unknown")
    with pytest.raises(ValueError):
        f.available_data("profile")
    with pytest.raises(KeyError):
        f.bar_chart("missing", show=False)


def test_charts_filtered_index_and_zero_sizes():
    f = FinanceAPI.demo()
    df = f.build_dataframe(["AAPL", "CRM", "MSFT"])
    f.df = df.loc[df["Market Cap"] > 200e9].copy()
    f.df["zero"] = 0
    ax = f.bar_chart("Book Value per Share", show=False)
    assert len(ax.patches) == 2
    ax = f.scatter("quickRatio", "Book Value per Share", sizeZ="zero", show=False)
    assert [t.get_text() for t in ax.texts] == ["AAPL", "MSFT"]
    assert np.isfinite(ax.collections[0].get_sizes()).all()
    ax2 = f.scatter("quickRatio", "Book Value per Share", sizeZ="price", show=False)
    assert max(ax2.collections[0].get_sizes()) == 1000


def test_scatter_missing_numeric_values():
    f = FinanceAPI()
    f.df = pd.DataFrame({"symbol": ["A", "B", "C"], "x": [1, np.nan, 2],
                         "y": [3, 4, np.inf], "z": [0, 2, 3]})
    ax = f.scatter("x", "y", sizeZ="z", show=False)
    assert len(ax.texts) == 1
    assert ax.texts[0].get_text() == "A"


def test_live_transport_http_failure_hides_credentials(monkeypatch):
    from urllib.error import HTTPError
    import financeAPI.financeAPI as mod
    def fail(url, timeout):
        raise HTTPError(url, 403, "forbidden", None, None)
    monkeypatch.setattr(mod, "urlopen", fail)
    f = FinanceAPI("super-secret")
    with pytest.raises(FinanceAPIError, match="HTTP 403") as exc:
        f.build_dict("AAPL")
    assert "super-secret" not in str(exc.value)
