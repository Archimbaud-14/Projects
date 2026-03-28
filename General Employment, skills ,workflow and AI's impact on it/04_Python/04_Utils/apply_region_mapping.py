#!/usr/bin/env python3
"""
Apply economy -> region mapping to economies_long.csv.
The WEF Future of Jobs Report 2025 uses these 9 regions:
  Central Asia, Eastern Asia, Europe, Latin America and the Caribbean,
  Middle East and Northern Africa, Northern America, South-eastern Asia,
  Southern Asia, Sub-Saharan Africa

The mapping is derived from the WEF's official regional classification
used in the Future of Jobs Report 2025.
"""

import os, json
import pandas as pd

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

# Official WEF Future of Jobs 2025 economy -> region mapping
# Based on the report's regional classification
ECONOMY_REGION_MAP = {
    # Central Asia
    "Kazakhstan":       "Central Asia",
    "Uzbekistan":       "Central Asia",

    # Eastern Asia
    "Australia":        "Eastern Asia",
    "China":            "Eastern Asia",
    "Hong Kong SAR, China": "Eastern Asia",
    "Japan":            "Eastern Asia",
    "Korea, Republic of": "Eastern Asia",

    # Europe
    "Austria":          "Europe",
    "Belgium":          "Europe",
    "Czech Republic":   "Europe",
    "Denmark":          "Europe",
    "Estonia":          "Europe",
    "France":           "Europe",
    "Germany":          "Europe",
    "Greece":           "Europe",
    "Hungary":          "Europe",
    "Ireland":          "Europe",
    "Italy":            "Europe",
    "Latvia":           "Europe",
    "Lithuania":        "Europe",
    "Netherlands":      "Europe",
    "Norway":           "Europe",
    "Poland":           "Europe",
    "Portugal":         "Europe",
    "Romania":          "Europe",
    "Serbia":           "Europe",
    "Slovenia":         "Europe",
    "Spain":            "Europe",
    "Sweden":           "Europe",
    "Switzerland":      "Europe",
    "Türkiye":          "Europe",
    "United Kingdom":   "Europe",

    # Latin America and the Caribbean
    "Argentina":        "Latin America and the Caribbean",
    "Brazil":           "Latin America and the Caribbean",
    "Colombia":         "Latin America and the Caribbean",
    "Mexico":           "Latin America and the Caribbean",

    # Middle East and Northern Africa
    "Bahrain":          "Middle East and Northern Africa",
    "Egypt":            "Middle East and Northern Africa",
    "Israel":           "Middle East and Northern Africa",
    "Morocco":          "Middle East and Northern Africa",
    "Saudi Arabia":     "Middle East and Northern Africa",
    "Tunisia":          "Middle East and Northern Africa",
    "United Arab Emirates": "Middle East and Northern Africa",

    # Northern America
    "Canada":           "Northern America",
    "United States of America": "Northern America",

    # South-eastern Asia
    "Indonesia":        "South-eastern Asia",
    "Malaysia":         "South-eastern Asia",
    "Philippines":      "South-eastern Asia",
    "Singapore":        "South-eastern Asia",
    "Thailand":         "South-eastern Asia",
    "Viet Nam":         "South-eastern Asia",

    # Southern Asia
    "India":            "Southern Asia",

    # Sub-Saharan Africa
    "Nigeria":          "Sub-Saharan Africa",
    "South Africa":     "Sub-Saharan Africa",
    "Zimbabwe":         "Sub-Saharan Africa",
}

# Also include alternate name for Türkiye (CSV may have it as T\u00fcrkiye)
ECONOMY_REGION_MAP["Türkiye"] = "Europe"


def main():
    # Load economies_long.csv
    csv_path = os.path.join(OUTPUT_DIR, "economies_long.csv")
    df = pd.read_csv(csv_path)
    print(f"Loaded: {csv_path} ({len(df)} rows)")

    economies_in_csv = df['economy'].unique().tolist()
    print(f"Economies in CSV: {len(economies_in_csv)}")

    # Apply mapping
    df['region'] = df['economy'].map(ECONOMY_REGION_MAP)
    
    # Check for unmapped
    unmapped = df[df['region'].isna()]['economy'].unique()
    if len(unmapped) > 0:
        print(f"\nUnmapped economies ({len(unmapped)}):")
        for e in unmapped:
            print(f"  '{e}' (repr: {repr(e)})")
            # Try fuzzy matching
            for map_name in ECONOMY_REGION_MAP:
                if map_name.lower().startswith(e[:5].lower()) or e.lower().startswith(map_name[:5].lower()):
                    print(f"    Possible match: '{map_name}' -> {ECONOMY_REGION_MAP[map_name]}")
                    df.loc[df['economy'] == e, 'region'] = ECONOMY_REGION_MAP[map_name]
                    break
    
    # Fill any remaining NaN with "unknown"
    still_unmapped = df[df['region'].isna()]['economy'].unique()
    if len(still_unmapped) > 0:
        print(f"\nStill unmapped: {list(still_unmapped)}")
    df['region'] = df['region'].fillna('unknown')

    # Reorder columns: economy, region, section, metric_label, value
    df = df[['economy', 'region', 'section', 'metric_label', 'value']]

    # Save
    out_path = os.path.join(OUTPUT_DIR, "economies_long_with_region.csv")
    df.to_csv(out_path, index=False, encoding='utf-8-sig')
    print(f"\nSaved: {out_path} ({len(df)} rows)")

    # Save mapping as JSON
    mapping_path = os.path.join(OUTPUT_DIR, "economy_region_mapping.json")
    with open(mapping_path, 'w', encoding='utf-8') as f:
        json.dump(ECONOMY_REGION_MAP, f, indent=2, ensure_ascii=False)
    print(f"Saved mapping: {mapping_path}")

    # ── Summary ──
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"Mapping count: {len(ECONOMY_REGION_MAP)}")
    unknown_count = len(df[df['region'] == 'unknown']['economy'].unique())
    print(f"Unknown count: {unknown_count}")

    print(f"\nRegion distribution:")
    region_dist = df.groupby('region')['economy'].nunique().sort_values(ascending=False)
    for region, count in region_dist.items():
        economies_in_region = sorted(df[df['region'] == region]['economy'].unique())
        print(f"  {region}: {count} economies")
        for e in economies_in_region:
            print(f"    - {e}")

    print(f"\nFirst 10 rows:")
    print(df.head(10).to_string(index=False))
    
    print(f"\nTotal rows: {len(df)}")
    print(f"Total economies: {df['economy'].nunique()}")
    print(f"Total regions: {df['region'].nunique()}")


if __name__ == "__main__":
    main()
