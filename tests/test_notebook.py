"""Execute all Python code cells in order as an additional offline regression test."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat
import pandas as pd

NOTEBOOK = Path(__file__).resolve().parents[1] / "financeAPI" / "Test_FinanceAPI.ipynb"


def test_notebook_code_cells(monkeypatch):
    monkeypatch.setenv("FINANCEAPI_LIVE", "0")
    monkeypatch.delenv("FMP_API_KEY", raising=False)
    monkeypatch.chdir(NOTEBOOK.parent)
    monkeypatch.setattr(plt, "show", lambda: None)
    namespace = {"__name__": "__main__"}
    nb = nbformat.read(NOTEBOOK, as_version=4)
    try:
        for i, cell in enumerate(nb.cells):
            if cell.cell_type == "code":
                exec(compile(cell.source, f"<{NOTEBOOK.name}:cell-{i}>", "exec"), namespace)
        assert isinstance(namespace["df"], pd.DataFrame)
        assert namespace["df"]["symbol"].tolist() == ["GOOGL", "META", "MSFT", "NVDA", "AAPL", "CRM"]
        assert len(namespace["df_large_cap"]) == 5
        assert len(plt.get_fignums()) == 5
    finally:
        plt.close("all")
