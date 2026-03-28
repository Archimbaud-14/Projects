"""
Convert string values in wef_foj25_scrape_all_split.xlsx to proper numeric values.
- "%" values -> numeric / 100 with "0.00%" format
- number strings -> numeric with "0" or "0.00" format
- "-", "not applicable", blank, text -> skip
"""
import openpyxl
import re
import random

FILEPATH = "wef_foj25_scrape_all_split.xlsx"

MISSING_VALUES = {"", "-", "not applicable", "n/a", "none"}

# ──────────────────────────────────────────────────────
#  Parsing helpers
# ──────────────────────────────────────────────────────

def parse_percentage(raw: str):
    """If string contains '%', strip it, clean separators, divide by 100. Return float or None."""
    if "%" not in raw:
        return None
    s = raw.replace("%", "").strip()
    # Remove spaces (thousand separator)
    s = s.replace(" ", "")

    # Decide comma role: decimal vs thousand separator
    # If there's both comma and dot -> comma is thousand sep
    # If only comma and digits after comma <= 2 and no dot -> treat as decimal
    # If comma with 3+ digits after -> thousand separator
    if "," in s and "." in s:
        # comma is thousand separator
        s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts) == 2 and len(parts[1]) <= 2:
            # decimal comma: "12,5" -> "12.5"
            s = s.replace(",", ".")
        else:
            # thousand separator: "1,234" -> "1234"
            s = s.replace(",", "")

    try:
        val = float(s) / 100.0
        return val
    except ValueError:
        return None


def parse_number(raw: str):
    """Try to parse a non-percentage string as a number. Return float or None."""
    s = raw.strip()
    # Remove spaces (thousand separator like "1 500")
    s = s.replace(" ", "")
    # Remove '+' prefix like "+100%"  (but % case already handled)
    if s.startswith("+"):
        s = s[1:]

    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts) == 2 and len(parts[1]) <= 2:
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")

    try:
        val = float(s)
        return val
    except ValueError:
        return None


def is_missing(val):
    """Check if a cell value is missing/skip-worthy."""
    if val is None:
        return True
    s = str(val).strip().lower()
    return s in MISSING_VALUES


def convert_cell(cell):
    """
    Try to convert a cell's string value to numeric.
    Returns: ('pct', original_str) | ('num', original_str) | ('skip', None)
    """
    val = cell.value
    if val is None:
        return ("skip", None)

    # Already numeric
    if isinstance(val, (int, float)):
        return ("skip", None)

    raw = str(val).strip()
    if raw.lower() in MISSING_VALUES:
        return ("skip", None)

    # Try percentage first
    pct = parse_percentage(raw)
    if pct is not None:
        cell.value = pct
        cell.number_format = "0.00%"
        return ("pct", raw)

    # Try number
    num = parse_number(raw)
    if num is not None:
        cell.value = num
        if num == int(num):
            cell.value = int(num)
            cell.number_format = "0"
        else:
            cell.number_format = "0.00"
        return ("num", raw)

    # Text -> skip
    return ("skip", None)


# ──────────────────────────────────────────────────────
#  Sheet processing
# ──────────────────────────────────────────────────────

def process_matrix_sheet(ws):
    """For _matrix sheets: skip col 1 (metric_label), convert rest."""
    pct_c = 0
    num_c = 0
    skipped = 0
    samples = []

    # Row 1 = section header (PERCENTAGE VALUES / NUMBER VALUES) -> skip
    # Row 2 = column headers -> skip
    for row in range(3, ws.max_row + 1):
        for col in range(2, ws.max_column + 1):  # skip col 1
            cell = ws.cell(row, col)
            result, original = convert_cell(cell)
            if result == "pct":
                pct_c += 1
                samples.append((original, cell.value, cell.number_format))
            elif result == "num":
                num_c += 1
            else:
                skipped += 1
    return pct_c, num_c, skipped, samples


def process_long_sheet(ws):
    """For _long sheets: find 'value' columns in row 2, convert only those."""
    pct_c = 0
    num_c = 0
    skipped = 0
    samples = []

    # Find value columns in row 2 (the actual header row)
    value_cols = []
    for col in range(1, ws.max_column + 1):
        hdr = ws.cell(2, col).value
        if hdr and str(hdr).strip().lower() == "value":
            value_cols.append(col)

    if not value_cols:
        # Fallback: also check row 1
        for col in range(1, ws.max_column + 1):
            hdr = ws.cell(1, col).value
            if hdr and str(hdr).strip().lower() == "value":
                value_cols.append(col)

    print(f"  Value columns found at: {value_cols}")

    for row in range(3, ws.max_row + 1):  # data starts at row 3
        for col in value_cols:
            cell = ws.cell(row, col)
            result, original = convert_cell(cell)
            if result == "pct":
                pct_c += 1
                samples.append((original, cell.value, cell.number_format))
            elif result == "num":
                num_c += 1
            else:
                skipped += 1
    return pct_c, num_c, skipped, samples


def process_other_sheet(ws):
    """For sheets without _matrix or _long: cautiously convert all parseable cells."""
    pct_c = 0
    num_c = 0
    skipped = 0
    samples = []
    for row in range(1, ws.max_row + 1):
        for col in range(1, ws.max_column + 1):
            cell = ws.cell(row, col)
            result, original = convert_cell(cell)
            if result == "pct":
                pct_c += 1
                samples.append((original, cell.value, cell.number_format))
            elif result == "num":
                num_c += 1
            else:
                skipped += 1
    return pct_c, num_c, skipped, samples


# ──────────────────────────────────────────────────────
#  Main
# ──────────────────────────────────────────────────────

def main():
    print(f"Loading {FILEPATH}...")
    wb = openpyxl.load_workbook(FILEPATH)

    all_pct_samples = []
    total_pct = 0
    total_num = 0
    total_skip = 0

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        print(f"\nProcessing sheet: {sheet_name} ({ws.max_row} rows x {ws.max_column} cols)")

        if "_matrix" in sheet_name:
            pct_c, num_c, skipped, samples = process_matrix_sheet(ws)
        elif "_long" in sheet_name:
            pct_c, num_c, skipped, samples = process_long_sheet(ws)
        else:
            pct_c, num_c, skipped, samples = process_other_sheet(ws)

        total_pct += pct_c
        total_num += num_c
        total_skip += skipped
        all_pct_samples.extend(samples)

        print(f"  pct_converted: {pct_c}")
        print(f"  num_converted: {num_c}")
        print(f"  skipped: {skipped}")

    # Log 10 random percentage samples
    print(f"\n{'='*60}")
    print(f"TOTAL: pct={total_pct}, num={total_num}, skipped={total_skip}")
    print(f"{'='*60}")

    if all_pct_samples:
        n = min(10, len(all_pct_samples))
        chosen = random.sample(all_pct_samples, n)
        print(f"\n--- Random {n} percentage conversion samples ---")
        for orig, numeric, fmt in chosen:
            print(f'  "{orig}" -> {numeric} -> "{fmt}"')

    # Save (overwrite)
    wb.save(FILEPATH)
    print(f"\nSaved to {FILEPATH} (overwrite).")


if __name__ == "__main__":
    main()
