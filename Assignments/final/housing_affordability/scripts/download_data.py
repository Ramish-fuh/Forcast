"""Download and freeze public data used by the housing-affordability project."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import FRED_SERIES, RAW, ZILLOW_INVENTORY_URL, ZILLOW_RENT_URL, ZILLOW_URL  # noqa: E402


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    # curl uses the operating system's certificate store, which is more reliable
    # than the Python.org framework certificate bundle on macOS.
    subprocess.run(
        ["curl", "-fsSL", "--retry", "3", "--max-time", "120", url, "-o", str(destination)],
        check=True,
    )


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = {
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "sources": {},
    }

    zillow_path = RAW / "zillow_metro_zhvi.csv"
    download(ZILLOW_URL, zillow_path)
    manifest["sources"]["zillow_zhvi"] = {
        "url": ZILLOW_URL,
        "file": zillow_path.name,
        "description": "Seasonally adjusted monthly ZHVI for the typical home, metro level",
    }

    for name, url, filename, description in [
        ("zillow_inventory", ZILLOW_INVENTORY_URL, "zillow_metro_inventory.csv", "Smoothed monthly for-sale inventory"),
        ("zillow_rent", ZILLOW_RENT_URL, "zillow_metro_rent.csv", "Smoothed monthly Zillow Observed Rent Index"),
    ]:
        path = RAW / filename
        download(url, path)
        manifest["sources"][name] = {"url": url, "file": filename, "description": description}

    for name, series_id in FRED_SERIES.items():
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
        path = RAW / f"fred_{series_id}.csv"
        download(url, path)
        manifest["sources"][name] = {
            "url": url,
            "file": path.name,
            "series_id": series_id,
        }

    # The Census API now requires a key. The official table-based summary files
    # remain public and reproducible, so we use the 2024 metro cross-section to
    # anchor local income levels and the national FRED income series for history.
    census_files = {
        "acs_2024_income": (
            "https://www2.census.gov/programs-surveys/acs/summary_file/2024/"
            "table-based-SF/data/1YRData/acsdt1y2024-b19013.dat",
            "acsdt1y2024-b19013.dat",
        ),
        "acs_2024_geography": (
            "https://www2.census.gov/programs-surveys/acs/summary_file/2024/"
            "table-based-SF/documentation/Geos20241YR.txt",
            "Geos20241YR.txt",
        ),
    }
    for name, (url, filename) in census_files.items():
        path = RAW / filename
        download(url, path)
        manifest["sources"][name] = {"url": url, "file": filename}

    # Remove unsuccessful API responses from older runs so every raw file is a
    # valid input documented in the manifest.
    for stale in RAW.glob("acs_metro_income_*.json"):
        stale.unlink()

    (RAW / "source_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"Downloaded {len(manifest['sources'])} sources to {RAW}")


if __name__ == "__main__":
    main()

