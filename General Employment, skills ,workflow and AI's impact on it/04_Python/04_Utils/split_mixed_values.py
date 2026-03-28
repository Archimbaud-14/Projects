"""
wef_foj25_scrape_all.xlsx — mixed value splitter
Separates percentage vs number values in matrix and long sheets,
writes side-by-side tables to wef_foj25_scrape_all_split.xlsx.
"""

import re
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from pathlib import Path

# ── paths ──────────────────────────────────────────────────────────────
SRC = Path(r"c:\Users\user\Desktop\Scraping Data\Reframed Scrapes\wef_foj25_scrape_all.xlsx")
DST = SRC.parent / "wef_foj25_scrape_all_split.xlsx"

# ── classification helpers ─────────────────────────────────────────────
_MISSING_TOKENS = {"-", "not applicable", "n/a", ""}

def classify(val) -> str:
    """Return 'percentage', 'number', 'missing', or 'text'."""
    if pd.isna(val):
        return "missing"
    s = str(val).strip()
    if s.lower() in _MISSING_TOKENS:
        return "missing"
    if "%" in s:
        return "percentage"
    # try to parse as number after removing thousand separators
    cleaned = s.replace(",", "").replace("\u00a0", "").replace(" ", "")
    try:
        float(cleaned)
        return "number"
    except ValueError:
        return "text"


def _header_style():
    return Font(bold=True, size=12, color="FFFFFF")

def _header_fill(kind):
    if kind == "pct":
        return PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    return PatternFill(start_color="7B2D26", end_color="7B2D26", fill_type="solid")

SEPARATOR_COLS = 2  # blank columns between the two tables

# ── MATRIX MODE ────────────────────────────────────────────────────────
def process_matrix(df: pd.DataFrame, ws, sheet_name: str, summary: dict):
    """Process a _matrix sheet: split pct/num into side-by-side tables."""
    metric_col = df.columns[0]
    data_cols = df.columns[1:]

    pct_count = 0
    num_count = 0
    missing_count = 0
    text_count = 0

    # classify every data cell
    types = df[data_cols].map(classify)
    for cls in types.values.ravel():
        if cls == "percentage":
            pct_count += 1
        elif cls == "number":
            num_count += 1
        elif cls == "missing":
            missing_count += 1
        else:
            text_count += 1

    mixed = pct_count > 0 and num_count > 0
    summary[sheet_name] = {
        "mixed": mixed,
        "pct_count": pct_count,
        "num_count": num_count,
        "missing_count": missing_count,
        "text_count": text_count,
        "mode": "MATRIX",
    }

    if not mixed:
        # write sheet as-is
        _write_df(ws, df, start_row=1, start_col=1)
        return

    # build PCT table (keep pct cells, replace others with "-")
    pct_df = df.copy()
    num_df = df.copy()
    for col in data_cols:
        for idx in df.index:
            cls = types.at[idx, col]
            if cls == "percentage":
                num_df.at[idx, col] = "-"
            elif cls == "number":
                pct_df.at[idx, col] = "-"
            else:
                pct_df.at[idx, col] = "-"
                num_df.at[idx, col] = "-"

    # -- write to worksheet --
    n_cols_left = len(pct_df.columns)
    gap_start = n_cols_left + 1
    right_start = gap_start + SEPARATOR_COLS

    # title rows
    ws.cell(row=1, column=1, value="PERCENTAGE VALUES").font = _header_style()
    ws.cell(row=1, column=1).fill = _header_fill("pct")
    ws.cell(row=1, column=right_start, value="NUMBER VALUES").font = _header_style()
    ws.cell(row=1, column=right_start).fill = _header_fill("num")

    _write_df(ws, pct_df, start_row=2, start_col=1)
    _write_df(ws, num_df, start_row=2, start_col=right_start)


# ── LONG MODE ──────────────────────────────────────────────────────────
def process_long(df: pd.DataFrame, ws, sheet_name: str, summary: dict):
    """Process a _long sheet: split rows by value type."""
    # find the value column (last column)
    value_col = df.columns[-1]

    df["_cls"] = df[value_col].apply(classify)

    pct_rows = df[df["_cls"] == "percentage"].drop(columns="_cls").reset_index(drop=True)
    num_rows = df[df["_cls"] == "number"].drop(columns="_cls").reset_index(drop=True)
    missing_count = int((df["_cls"] == "missing").sum())
    text_count = int((df["_cls"] == "text").sum())

    df.drop(columns="_cls", inplace=True)

    mixed = len(pct_rows) > 0 and len(num_rows) > 0
    summary[sheet_name] = {
        "mixed": mixed,
        "pct_count": len(pct_rows),
        "num_count": len(num_rows),
        "missing_count": missing_count,
        "text_count": text_count,
        "mode": "LONG",
    }

    if not mixed:
        _write_df(ws, df, start_row=1, start_col=1)
        return

    n_cols_left = len(pct_rows.columns)
    gap_start = n_cols_left + 1
    right_start = gap_start + SEPARATOR_COLS

    # title rows
    ws.cell(row=1, column=1, value="PERCENTAGE ROWS").font = _header_style()
    ws.cell(row=1, column=1).fill = _header_fill("pct")
    ws.cell(row=1, column=right_start, value="NUMBER ROWS").font = _header_style()
    ws.cell(row=1, column=right_start).fill = _header_fill("num")

    _write_df(ws, pct_rows, start_row=2, start_col=1)
    _write_df(ws, num_rows, start_row=2, start_col=right_start)


# ── helpers ────────────────────────────────────────────────────────────
def _write_df(ws, df: pd.DataFrame, start_row: int, start_col: int):
    """Write a DataFrame to an openpyxl worksheet at the given offset."""
    header_font = Font(bold=True)
    # headers
    for j, col_name in enumerate(df.columns):
        cell = ws.cell(row=start_row, column=start_col + j, value=str(col_name))
        cell.font = header_font
    # data
    for i, row in enumerate(df.itertuples(index=False), start=1):
        for j, val in enumerate(row):
            cell = ws.cell(row=start_row + i, column=start_col + j)
            if pd.isna(val):
                cell.value = "-"
            else:
                cell.value = val


# ── main ───────────────────────────────────────────────────────────────
def main():
    if not SRC.exists():
        print(f"ERROR: source file not found: {SRC}")
        return

    xls = pd.ExcelFile(SRC, engine="openpyxl")
    wb_out = Workbook()
    # remove the default sheet created by Workbook()
    wb_out.remove(wb_out.active)

    summary = {}

    for sheet_name in xls.sheet_names:
        if "_matrix" in sheet_name:
            mode = "matrix"
        elif "_long" in sheet_name:
            mode = "long"
        else:
            print(f"SKIP  {sheet_name} (not matrix/long)")
            continue

        print(f"Processing  {sheet_name}  ({mode.upper()} mode) ...")
        df = pd.read_excel(xls, sheet_name=sheet_name, dtype=str)
        ws = wb_out.create_sheet(title=sheet_name)

        if mode == "matrix":
            process_matrix(df, ws, sheet_name, summary)
        else:
            process_long(df, ws, sheet_name, summary)

    wb_out.save(DST)
    xls.close()
    print(f"\n{'='*60}")
    print(f"Output saved -> {DST}")
    print(f"{'='*60}\n")

    # ── summary table ──────────────────────────────────────────────────
    print(f"{'Sheet':<25} {'Mode':<8} {'Mixed':<7} {'PCT':<8} {'NUM':<8} {'Miss':<8} {'Text':<8}")
    print("-" * 72)
    mixed_sheets = []
    for sn, info in summary.items():
        print(
            f"{sn:<25} {info['mode']:<8} {str(info['mixed']):<7} "
            f"{info['pct_count']:<8} {info['num_count']:<8} "
            f"{info['missing_count']:<8} {info['text_count']:<8}"
        )
        if info["mixed"]:
            mixed_sheets.append(sn)

    print(f"\nMixed sheets ({len(mixed_sheets)}): {mixed_sheets}\n")

    # ── preview 1 long + 1 matrix ──────────────────────────────────────
    for sn in xls.sheet_names:
        if "_long" in sn:
            print(f"\n-- Preview: {sn} (first 5 rows) --")
            df = pd.read_excel(SRC, sheet_name=sn, dtype=str, nrows=5)
            print(df.to_string(index=False))
            break

    for sn in xls.sheet_names:
        if "_matrix" in sn:
            print(f"\n-- Preview: {sn} (first 5 rows) --")
            df = pd.read_excel(SRC, sheet_name=sn, dtype=str, nrows=5)
            print(df.to_string(index=False))
            break


if __name__ == "__main__":
    main()
