"""
CSV -> Excel export script
- Her CSV-ni ayri .xlsx faylina yazir
- Hamisini bir multi-sheet Excel faylinda birleshdirir (wef_foj25_scrape_all.xlsx)
"""

import os
import sys
import pandas as pd
from pathlib import Path

# Fix Windows console encoding
sys.stdout.reconfigure(encoding="utf-8")

# -- Output qovlugu (script-in oldugu yer) --
BASE = Path(__file__).resolve().parent

# -- Fayl xeritesi: (sheet_adi, csv_yolu) --
FILE_MAP = {
    "regions_long":     BASE / "Regions scraped"   / "regions_long.csv",
    "economies_long":   BASE / "Economies Scraped" / "economies_long_with_region.csv",
    "industries_long":  BASE / "Industries scraped" / "industries_long.csv",
    "regions_matrix":   BASE / "Regions scraped"   / "regions_matrix.csv",
    "economies_matrix": BASE / "Economies Scraped" / "economies_matrix.csv",
    "industries_matrix":BASE / "Industries scraped" / "industries_matrix.csv",
}

# Tek fayl ucun Excel adlari
SINGLE_XLSX_NAMES = {
    "regions_long":     "regions_long.xlsx",
    "economies_long":   "economies_long_with_region.xlsx",
    "industries_long":  "industries_long.xlsx",
    "regions_matrix":   "regions_matrix.xlsx",
    "economies_matrix": "economies_matrix.xlsx",
    "industries_matrix":"industries_matrix.xlsx",
}

MULTI_XLSX = BASE / "wef_foj25_scrape_all.xlsx"


def read_csv_safe(path: Path):
    """CSV-ni oxu; fayl yoxdursa None qaytar."""
    if not path.exists():
        print(f"  [SKIP] fayl tapilmadi: {path}")
        return None
    df = pd.read_csv(path, encoding="utf-8-sig")
    return df


def main():
    loaded = {}
    summary_rows = []

    print("=" * 60)
    print("CSV -> Excel export")
    print("=" * 60)

    # -- 1. CSV-leri oxu --
    for key, csv_path in FILE_MAP.items():
        print(f"\n> {key}")
        df = read_csv_safe(csv_path)
        if df is not None:
            loaded[key] = df
            print(f"  [OK] {df.shape[0]} rows x {df.shape[1]} cols")
            summary_rows.append((key, df.shape[0], df.shape[1]))

    if not loaded:
        print("\nHec bir CSV tapilmadi - cixilir.")
        return

    # -- 2. Her birini ayri Excel faylina yaz --
    print("\n" + "-" * 60)
    print("Tek Excel faylari yaradilir...")
    created_files = []
    for key, df in loaded.items():
        out = BASE / SINGLE_XLSX_NAMES[key]
        df.to_excel(out, index=False, sheet_name=key)
        created_files.append(out.name)
        print(f"  [OK] {out.name}")

    # -- 3. Multi-sheet Excel --
    print("\n" + "-" * 60)
    print("Multi-sheet Excel yaradilir...")
    with pd.ExcelWriter(MULTI_XLSX, engine="openpyxl") as writer:
        for key, df in loaded.items():
            df.to_excel(writer, index=False, sheet_name=key)
    created_files.append(MULTI_XLSX.name)
    print(f"  [OK] {MULTI_XLSX.name}  ({len(loaded)} sheet)")

    # -- 4. Yekun hesabat --
    print("\n" + "=" * 60)
    print("YEKUN")
    print("=" * 60)
    print(f"\nYaradilan Excel faylari ({len(created_files)}):")
    for f in created_files:
        print(f"  - {f}")

    print(f"\nHer fayldaki row / col sayi:")
    print(f"  {'Sheet/Fayl':<25} {'Rows':>7}  {'Cols':>5}")
    print(f"  {'-'*25} {'-'*7}  {'-'*5}")
    for name, rows, cols in summary_rows:
        print(f"  {name:<25} {rows:>7,}  {cols:>5}")

    print("\nBitdi!")


if __name__ == "__main__":
    main()
