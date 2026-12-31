"""Execute tracked educational notebooks in isolated kernels, offline by default."""

import argparse
import os
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="artifacts/notebooks")
    args = parser.parse_args()
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    # The automated workflow must never spend live API quota or consume secrets.
    os.environ["FINANCEAPI_LIVE"] = "0"
    os.environ.pop("FMP_API_KEY", None)
    os.environ.setdefault("MPLBACKEND", "Agg")
    notebooks = sorted((ROOT / "financeAPI").glob("*.ipynb"))
    if not notebooks:
        raise RuntimeError("No notebooks found.")
    for path in notebooks:
        nb = nbformat.read(path, as_version=4)
        client = NotebookClient(nb, timeout=180, kernel_name="python3",
                                resources={"metadata": {"path": str(path.parent)}})
        client.execute()
        target = output / path.name
        nbformat.write(nb, target)
        print(f"PASS {path.relative_to(ROOT)} -> {target}")


if __name__ == "__main__":
    main()
