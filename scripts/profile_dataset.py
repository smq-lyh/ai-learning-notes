#!/usr/bin/env python3
"""Audit a wastewater process and/or microbial dataset.

Generates a JSON, Markdown, and CSV profile from the actual input data. Nothing
is inferred as a final modeling decision; candidate targets, time columns, and
microbial columns are reported for review.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


TIME_PATTERN = re.compile(r"(time|date|timestamp|datetime|日期|时间)", re.IGNORECASE)
TARGET_PATTERN = re.compile(
    r"(target|effluent|tss|cod|svi|sv30|zsv|blanket|bulking|removal|"
    r"stability|n2o|ch4|nh4|no3|tp|tn|出水|污泥|沉降)",
    re.IGNORECASE,
)
MICROBIAL_PATTERN = re.compile(
    r"(asv|otu|taxon|genus|family|phylum|class|order|species|microb|bacter|菌|门|属)",
    re.IGNORECASE,
)


def parse_csv_list(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_table(path: Path, sheet: str | None = None, encoding: str = "utf-8-sig") -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        try:
            return pd.read_csv(path, encoding=encoding)
        except UnicodeDecodeError:
            return pd.read_csv(path, encoding="gb18030")
    if suffix in {".tsv", ".txt"}:
        try:
            return pd.read_csv(path, sep="\t", encoding=encoding)
        except UnicodeDecodeError:
            return pd.read_csv(path, sep="\t", encoding="gb18030")
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path, sheet_name=sheet)
    if suffix == ".parquet":
        return pd.read_parquet(path)
    if suffix == ".json":
        return pd.read_json(path)
    raise ValueError(f"Unsupported input format: {suffix}")


def format_example(value: object, limit: int = 80) -> str:
    text = str(value).replace("\n", " ").strip()
    return text[:limit] + ("..." if len(text) > limit else "")


def unique_non_null(series: pd.Series) -> list[str]:
    values = series.dropna().drop_duplicates().head(3).tolist()
    return [format_example(v) for v in values]


def detect_datetime_columns(df: pd.DataFrame) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for column in df.columns:
        series = df[column]
        if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
            continue
        non_null = series.dropna()
        if non_null.empty:
            continue
        name_hint = bool(TIME_PATTERN.search(str(column)))
        text_sample = " ".join(non_null.head(50).astype(str).tolist())
        value_hint = bool(re.search(r"(\d{4}[-/]\d{1,2}[-/]\d{1,2})|(\d{1,2}:\d{2})", text_sample))
        if not (name_hint or value_hint):
            continue
        sample = non_null.head(200)
        parsed = pd.to_datetime(sample, errors="coerce")
        success = float(parsed.notna().mean())
        if success >= 0.8 and parsed.notna().sum() >= 2:
            all_parsed = pd.to_datetime(series, errors="coerce")
            results.append(
                {
                    "column": column,
                    "parse_success_sample": round(success, 4),
                    "min": str(all_parsed.min()),
                    "max": str(all_parsed.max()),
                    "valid_count": int(all_parsed.notna().sum()),
                }
            )
    return results


def find_columns(df: pd.DataFrame, pattern: re.Pattern[str]) -> list[str]:
    return [column for column in df.columns if pattern.search(str(column))]


def find_prefixed_columns(df: pd.DataFrame, prefixes: Iterable[str]) -> list[str]:
    prefix_list = [prefix for prefix in prefixes if prefix]
    if not prefix_list:
        return []
    return [column for column in df.columns if any(str(column).startswith(prefix) for prefix in prefix_list)]


def numeric_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for column in df.select_dtypes(include=[np.number]).columns:
        series = pd.to_numeric(df[column], errors="coerce")
        valid = series.replace([np.inf, -np.inf], np.nan).dropna()
        rows.append(
            {
                "column": column,
                "count": int(valid.count()),
                "missing": int(series.isna().sum()),
                "mean": float(valid.mean()) if not valid.empty else np.nan,
                "std": float(valid.std()) if len(valid) > 1 else np.nan,
                "min": float(valid.min()) if not valid.empty else np.nan,
                "p25": float(valid.quantile(0.25)) if not valid.empty else np.nan,
                "median": float(valid.median()) if not valid.empty else np.nan,
                "p75": float(valid.quantile(0.75)) if not valid.empty else np.nan,
                "max": float(valid.max()) if not valid.empty else np.nan,
                "zero_count": int((valid == 0).sum()),
                "negative_count": int((valid < 0).sum()),
                "inf_count": int(np.isinf(series).sum()),
            }
        )
    return pd.DataFrame(rows)


def abundance_summary(df: pd.DataFrame, columns: list[str]) -> dict[str, object] | None:
    numeric_columns = [c for c in columns if c in df.columns and pd.api.types.is_numeric_dtype(df[c])]
    if not numeric_columns:
        return None
    matrix = df[numeric_columns].apply(pd.to_numeric, errors="coerce")
    values = matrix.to_numpy(dtype=float)
    finite = np.isfinite(values)
    if not finite.any():
        return None
    row_sums = np.nansum(values, axis=1)
    return {
        "columns": numeric_columns,
        "column_count": len(numeric_columns),
        "non_negative_values": bool(np.all(values[finite] >= 0)),
        "zero_fraction": float(np.mean(values[finite] == 0)),
        "row_sum_min": float(np.nanmin(row_sums)),
        "row_sum_median": float(np.nanmedian(row_sums)),
        "row_sum_max": float(np.nanmax(row_sums)),
        "rows_with_zero_sum": int((row_sums == 0).sum()),
    }


def markdown_table(df: pd.DataFrame, max_rows: int = 80) -> str:
    if df.empty:
        return "_No rows._"
    shown = df.head(max_rows).copy()
    for column in shown.columns:
        if np.issubdtype(shown[column].dtype, np.number):
            shown[column] = shown[column].map(
                lambda x: "" if pd.isna(x) else f"{x:.4g}" if isinstance(x, (float, np.floating)) else str(x)
            )
        else:
            shown[column] = shown[column].fillna("").astype(str).str.replace("|", "\\|", regex=False)
    headers = [str(c).replace("|", "\\|") for c in shown.columns]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for _, row in shown.iterrows():
        lines.append("| " + " | ".join(str(v) for v in row.tolist()) + " |")
    if len(df) > max_rows:
        lines.append(f"\n_Showing first {max_rows} of {len(df)} rows; full table is in the CSV output._")
    return "\n".join(lines)


def build_profile(
    df: pd.DataFrame,
    path: Path,
    time_col: str | None,
    target_cols: list[str],
    abundance_prefixes: list[str],
) -> tuple[dict[str, object], pd.DataFrame, pd.DataFrame]:
    column_rows: list[dict[str, object]] = []
    for column in df.columns:
        series = df[column]
        missing = int(series.isna().sum())
        column_rows.append(
            {
                "column": str(column),
                "dtype": str(series.dtype),
                "non_null": int(series.notna().sum()),
                "missing": missing,
                "missing_pct": round(100 * missing / len(df), 3) if len(df) else 0.0,
                "unique_non_null": int(series.nunique(dropna=True)),
                "examples": "; ".join(unique_non_null(series)),
            }
        )
    column_df = pd.DataFrame(column_rows)
    numeric_df = numeric_summary(df)

    datetime_columns = detect_datetime_columns(df)
    explicit_time: dict[str, object] | None = None
    if time_col and time_col in df.columns:
        parsed = pd.to_datetime(df[time_col], errors="coerce")
        explicit_time = {
            "column": time_col,
            "min": str(parsed.min()),
            "max": str(parsed.max()),
            "valid_count": int(parsed.notna().sum()),
            "invalid_count": int(parsed.isna().sum()),
        }

    candidate_targets = sorted(set(target_cols + find_columns(df, TARGET_PATTERN)))
    prefixed_abundance = find_prefixed_columns(df, abundance_prefixes)
    detected_abundance = sorted(set(prefixed_abundance + find_columns(df, MICROBIAL_PATTERN)))
    abundance_info = abundance_summary(df, detected_abundance)

    profile: dict[str, object] = {
        "input": {
            "path": str(path.resolve()),
            "suffix": path.suffix.lower(),
            "sha256": sha256_file(path),
            "size_bytes": path.stat().st_size,
        },
        "shape": {"rows": int(len(df)), "columns": int(len(df.columns))},
        "memory_mb": round(float(df.memory_usage(deep=True).sum()) / 1_000_000, 4),
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_column_names": int(sum(1 for c in df.columns if list(df.columns).count(c) > 1)),
        "empty_rows": int(df.isna().all(axis=1).sum()),
        "empty_columns": [str(c) for c in df.columns[df.isna().all(axis=0)]],
        "time_column_requested": time_col,
        "explicit_time_summary": explicit_time,
        "datetime_candidates": datetime_columns,
        "candidate_target_columns": candidate_targets,
        "microbial_abundance_candidates": detected_abundance,
        "microbial_abundance_summary": abundance_info,
    }
    return profile, column_df, numeric_df


def write_markdown(
    out_path: Path,
    profile: dict[str, object],
    column_df: pd.DataFrame,
    numeric_df: pd.DataFrame,
) -> None:
    shape = profile["shape"]
    input_info = profile["input"]
    lines = [
        "# Dataset Profile",
        "",
        f"- Input: `{input_info['path']}`",
        f"- SHA-256: `{input_info['sha256']}`",
        f"- Rows: **{shape['rows']}**",
        f"- Columns: **{shape['columns']}**",
        f"- Duplicate rows: **{profile['duplicate_rows']}**",
        f"- Memory: **{profile['memory_mb']} MB**",
        "",
        "## Time and Target Candidates",
        "",
        f"- Requested time column: `{profile['time_column_requested']}`",
        f"- Datetime candidates: `{profile['datetime_candidates']}`",
        f"- Candidate target columns: `{profile['candidate_target_columns']}`",
        "",
        "## Microbial Abundance Candidates",
        "",
        f"- Detected columns: `{profile['microbial_abundance_candidates']}`",
        f"- Abundance summary: `{profile['microbial_abundance_summary']}`",
        "",
        "## Column Summary",
        "",
        markdown_table(column_df),
        "",
        "## Numeric Summary",
        "",
        markdown_table(numeric_df),
        "",
        "## Required Review",
        "",
        "- Confirm the target, unit, prediction time, and grouping columns.",
        "- Confirm whether microbial values are counts, proportions, percentages, or transformed values.",
        "- Review missingness, zeros, negative values, duplicates, and time coverage before preprocessing.",
        "- Candidate detections above are hints only; they are not modeling decisions.",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="CSV, TSV, Excel, Parquet, or JSON dataset")
    parser.add_argument("--out", type=Path, required=True, help="Output directory")
    parser.add_argument("--sheet", default=None, help="Excel sheet name")
    parser.add_argument("--encoding", default="utf-8-sig", help="Text file encoding")
    parser.add_argument("--time-col", default=None, help="Explicit time column")
    parser.add_argument("--target-cols", default=None, help="Comma-separated target columns")
    parser.add_argument(
        "--abundance-prefix",
        action="append",
        default=[],
        help="Column prefix for microbial abundance/count columns; may be repeated",
    )
    args = parser.parse_args()

    if not args.input.exists():
        raise FileNotFoundError(args.input)

    out_dir = args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    df = read_table(args.input, sheet=args.sheet, encoding=args.encoding)
    if args.time_col and args.time_col not in df.columns:
        raise KeyError(f"Time column not found: {args.time_col}")
    target_cols = parse_csv_list(args.target_cols)
    missing_targets = [c for c in target_cols if c not in df.columns]
    if missing_targets:
        raise KeyError(f"Target columns not found: {missing_targets}")

    profile, column_df, numeric_df = build_profile(
        df=df,
        path=args.input,
        time_col=args.time_col,
        target_cols=target_cols,
        abundance_prefixes=args.abundance_prefix,
    )
    (out_dir / "profile.json").write_text(
        json.dumps(profile, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    column_df.to_csv(out_dir / "column_summary.csv", index=False, encoding="utf-8-sig")
    numeric_df.to_csv(out_dir / "numeric_summary.csv", index=False, encoding="utf-8-sig")
    write_markdown(out_dir / "profile.md", profile, column_df, numeric_df)

    print(f"Profile written to: {out_dir / 'profile.md'}")
    print(f"Rows x columns: {len(df)} x {len(df.columns)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
