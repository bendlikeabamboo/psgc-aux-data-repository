from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path

from typing import cast

import pandas as pd

PSGC_ID_COL_CANDIDATES = ["10-digit PSGC", "Code"]

POPULATION_COL_PATTERN = re.compile(r"(\d{4})\s+Population", re.IGNORECASE)

STATUS_CANDIDATES = ["Status"]

OUTPUT_COLUMNS = [
    "psgc_id",
    "correspondence_code",
    "old_names",
    "city_class",
    "income_classification",
    "urban_rural",
    "population",
    "status",
]

SKIP_DATES = {"2022-03-22"}


def _find_datafile(directory: Path) -> Path | None:
    for f in sorted(directory.iterdir()):
        if f.suffix == ".xlsx" and "Datafile" in f.name:
            return f
    return None


def _find_column(columns: list[str], candidates: list[str]) -> str | None:
    for c in candidates:
        for col in columns:
            if col == c:
                return col
    return None


def _find_population_col(columns: list[str]) -> str | None:
    best: tuple[int, str] | None = None
    for col in columns:
        m = POPULATION_COL_PATTERN.search(col)
        if m:
            year = int(m.group(1))
            if best is None or year > best[0]:
                best = (year, col)
    return best[1] if best else None


def _find_income_col(columns: list[str]) -> str | None:
    for col in columns:
        if "Income" in col and "Classification" in col:
            return col
    return None


def _find_urban_rural_col(columns: list[str]) -> str | None:
    for col in columns:
        if "Urban" in col or "Rural" in col:
            return col
    return None


def zero_pad_psgc_id(series: pd.Series) -> pd.Series:
    return cast(
        pd.Series,
        series.apply(lambda val: str(int(val)).zfill(10) if pd.notna(val) else None),
    )


def clean_string(series: pd.Series) -> pd.Series:
    return cast(
        pd.Series,
        series.apply(
            lambda val: (
                str(val).strip()
                if pd.notna(val)
                and str(val).strip() != ""
                and str(val).strip().lower() != "nan"
                else None
            )
        ),
    )


def clean_int(series: pd.Series) -> pd.Series:
    def _to_int(val):
        if pd.isna(val):
            return None
        s = str(val).strip()
        if s == "" or s == "-" or s.lower() == "nan":
            return None
        digits = re.sub(r"[^\d]", "", s)
        if not digits:
            return None
        return int(digits)

    return cast(pd.Series, series.apply(_to_int))


def normalize_income(series: pd.Series) -> pd.Series:
    return cast(
        pd.Series,
        series.apply(
            lambda val: (
                re.sub(r"\s+", " ", str(val).strip())
                if pd.notna(val)
                and str(val).strip() != ""
                and str(val).strip().lower() != "nan"
                else None
            )
        ),
    )


def normalize_urban_rural(series: pd.Series) -> pd.Series:
    def _norm(val):
        if pd.isna(val):
            return None
        s = str(val).strip()
        if s == "" or s.lower() == "nan" or s == "-":
            return None
        if s.upper() == "U":
            return "U"
        if s.upper() == "R":
            return "R"
        return s

    return cast(pd.Series, series.apply(_norm))


def parse_release(directory: Path) -> list[dict]:
    datafile = _find_datafile(directory)
    if datafile is None:
        raise FileNotFoundError(f"No Datafile xlsx found in {directory}")

    df = pd.read_excel(datafile, sheet_name="PSGC", dtype=str)
    columns = list(df.columns)

    psgc_col = _find_column(columns, PSGC_ID_COL_CANDIDATES)
    if psgc_col is None:
        raise ValueError(f"No PSGC ID column found in {directory}: {columns}")

    corr_col = _find_column(columns, ["Correspondence Code"])
    old_names_col = _find_column(columns, ["Old names"])
    city_class_col = _find_column(columns, ["City Class"])
    income_col = _find_income_col(columns)
    urban_rural_col = _find_urban_rural_col(columns)
    pop_col = _find_population_col(columns)
    status_col = _find_column(columns, STATUS_CANDIDATES)

    psgc_ids = zero_pad_psgc_id(df[psgc_col])
    df = df[psgc_ids.notna()].assign(psgc_id=psgc_ids)

    result = pd.DataFrame({"psgc_id": df["psgc_id"]})

    result["correspondence_code"] = zero_pad_psgc_id(df[corr_col]) if corr_col else None
    result["old_names"] = clean_string(df[old_names_col]) if old_names_col else None
    result["city_class"] = clean_string(df[city_class_col]) if city_class_col else None
    result["income_classification"] = (
        normalize_income(df[income_col]) if income_col else None
    )
    result["urban_rural"] = (
        normalize_urban_rural(df[urban_rural_col]) if urban_rural_col else None
    )
    result["population"] = clean_int(df[pop_col]) if pop_col else None
    result["status"] = clean_string(df[status_col]) if status_col else None

    return result.to_dict(orient="records")


def _export(records: list[dict], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    def _sanitize(obj):
        if isinstance(obj, dict):
            return {k: _sanitize(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [_sanitize(v) for v in obj]
        if isinstance(obj, float):
            if math.isnan(obj) or math.isinf(obj):
                return None
            if obj == int(obj):
                return int(obj)
            return obj
            return None
        return obj

    sanitized = _sanitize(records)

    with open(out_dir / "psgc-aux-data.json", "w", encoding="utf-8") as f:
        json.dump(sanitized, f, indent=2, ensure_ascii=False)

    df_out = pd.DataFrame(records, columns=OUTPUT_COLUMNS)
    df_out.to_csv(out_dir / "psgc-aux-data.csv", index=False)


def parse_all(input_base: Path, output_base: Path) -> list[str]:
    output_base.mkdir(parents=True, exist_ok=True)

    dates = sorted(
        d
        for d in os.listdir(input_base)
        if os.path.isdir(os.path.join(input_base, d))
        and d not in SKIP_DATES
        and _find_datafile(Path(input_base) / d) is not None
    )

    parsed = []
    for date in dates:
        input_dir = input_base / date
        records = parse_release(input_dir)
        out_dir = output_base / date
        _export(records, out_dir)
        parsed.append(date)

    return parsed
