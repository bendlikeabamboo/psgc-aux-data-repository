from __future__ import annotations

from pathlib import Path

import pandas as pd

from psgc_aux_data_repository.parser import _find_datafile, SKIP_DATES


def investigate(input_base: Path) -> None:
    import os

    dates = sorted(
        d
        for d in os.listdir(input_base)
        if os.path.isdir(os.path.join(input_base, d))
    )

    for date in dates:
        dpath = input_base / date
        datafile = _find_datafile(dpath)
        if datafile is None:
            print(f"=== {date}: NO DATAFILE ===\n")
            continue

        try:
            xl = pd.ExcelFile(datafile)
            sheets = xl.sheet_names
            if "PSGC" not in sheets:
                print(f"=== {date}: sheets={sheets} (no PSGC) ===\n")
                continue

            df = pd.read_excel(datafile, sheet_name="PSGC", dtype=str)
            print(f"=== {date} ({datafile.name}) ===")
            print(f"  rows: {len(df)}")
            print(f"  columns: {list(df.columns)}")
            for col in df.columns:
                nn = df[col].notna().sum()
                pct = nn / len(df) * 100
                if pct > 0:
                    print(f"    {col}: {nn}/{len(df)} ({pct:.1f}%)")
            print()
        except Exception as e:
            print(f"=== {date}: ERROR: {e} ===\n")


if __name__ == "__main__":
    investigate(Path.home() / "commons" / "barangay-old")
