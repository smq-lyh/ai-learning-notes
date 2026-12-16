#!/usr/bin/env python3
"""Generate exploratory tables and figures for wastewater microbial data.

The script is intentionally conservative: it plots the actual input, labels
derived metrics, and never fills missing values or chooses a model.
"""

from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

if "MPLCONFIGDIR" not in os.environ:
    for candidate in (Path(tempfile.gettempdir()) / "mplconfig", Path.cwd() / ".mplconfig"):
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            os.environ["MPLCONFIGDIR"] = str(candidate)
            break
        except OSError:
            continue

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from profile_dataset import MICROBIAL_PATTERN, parse_csv_list, read_table


def to_datetime_naive(series: pd.Series) -> pd.Series:
    parsed = pd.to_datetime(series, errors="coerce")
    if getattr(parsed.dt, "tz", None) is not None:
        parsed = parsed.dt.tz_localize(None)
    return parsed


def select_numeric_columns(
    df: pd.DataFrame,
    max_columns: int,
    exclude: set[str] | None = None,
) -> list[str]:
    exclude = exclude or set()
    candidates = [
        c
        for c in df.select_dtypes(include=[np.number]).columns
        if c not in exclude and df[c].notna().any()
    ]
    if not candidates:
        return []
    scored = []
    for column in candidates:
        values = pd.to_numeric(df[column], errors="coerce").replace([np.inf, -np.inf], np.nan)
        non_null = int(values.notna().sum())
        variance = float(values.var(skipna=True)) if non_null > 1 else 0.0
        scored.append((column, non_null, variance))
    scored.sort(key=lambda item: (item[1], item[2]), reverse=True)
    return [item[0] for item in scored[:max_columns]]


def save_missingness(df: pd.DataFrame, out_dir: Path) -> None:
    missing_pct = (df.isna().mean() * 100).sort_values(ascending=False).head(25)
    missing_pct = missing_pct[missing_pct > 0]
    if missing_pct.empty:
        return
    fig, ax = plt.subplots(figsize=(9, max(3.5, 0.32 * len(missing_pct))))
    ax.barh(missing_pct.index[::-1], missing_pct.values[::-1], color="#4C78A8")
    ax.set_xlabel("Missing values (%)")
    ax.set_title("Top missing columns")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "missingness.png", bbox_inches="tight")
    plt.close(fig)


def save_distributions(df: pd.DataFrame, numeric_cols: list[str], out_dir: Path) -> None:
    if not numeric_cols:
        return
    cols = numeric_cols[:12]
    ncols = min(3, len(cols))
    nrows = int(np.ceil(len(cols) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.2 * ncols, 3.1 * nrows), squeeze=False)
    for ax, column in zip(axes.flat, cols):
        values = pd.to_numeric(df[column], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        ax.hist(values, bins=min(30, max(8, int(np.sqrt(len(values))))), color="#72B7B2", edgecolor="white")
        ax.set_title(str(column), fontsize=9)
        ax.set_ylabel("Count")
        ax.tick_params(labelsize=8)
    for ax in axes.flat[len(cols):]:
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(out_dir / "numeric_distributions.png", bbox_inches="tight")
    plt.close(fig)


def save_correlation_heatmap(df: pd.DataFrame, numeric_cols: list[str], out_dir: Path, table_dir: Path) -> None:
    if len(numeric_cols) < 2:
        return
    cols = numeric_cols[:14]
    numeric = df[cols].apply(pd.to_numeric, errors="coerce")
    corr = numeric.corr(method="spearman")
    corr.to_csv(table_dir / "spearman_correlation.csv", encoding="utf-8-sig")

    fig_size = max(6.0, 0.55 * len(cols))
    fig, ax = plt.subplots(figsize=(fig_size, fig_size * 0.85))
    image = ax.imshow(np.nan_to_num(corr.to_numpy(), nan=0.0), cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
    ax.set_xticks(range(len(cols)))
    ax.set_yticks(range(len(cols)))
    ax.set_xticklabels(cols, rotation=45, ha="right", fontsize=8)
    ax.set_yticklabels(cols, fontsize=8)
    if len(cols) <= 12:
        for row in range(len(cols)):
            for col in range(len(cols)):
                value = corr.iloc[row, col]
                if np.isfinite(value):
                    ax.text(col, row, f"{value:.2f}", ha="center", va="center", fontsize=7)
    ax.set_title("Spearman correlation matrix")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(out_dir / "correlation_heatmap.png", bbox_inches="tight")
    plt.close(fig)


def save_target_correlations(
    df: pd.DataFrame,
    target_col: str,
    numeric_cols: list[str],
    out_dir: Path,
    table_dir: Path,
) -> None:
    if target_col not in df.columns or not pd.api.types.is_numeric_dtype(df[target_col]):
        return
    target = pd.to_numeric(df[target_col], errors="coerce")
    rows = []
    for column in numeric_cols:
        if column == target_col:
            continue
        feature = pd.to_numeric(df[column], errors="coerce")
        paired = pd.concat([feature, target], axis=1).dropna()
        if len(paired) >= 3 and paired.iloc[:, 0].nunique() > 1 and paired.iloc[:, 1].nunique() > 1:
            rho = paired.iloc[:, 0].corr(paired.iloc[:, 1], method="spearman")
            if np.isfinite(rho):
                rows.append({"feature": column, "spearman_rho": float(rho), "n_pairs": int(len(paired))})
    if not rows:
        return
    result = pd.DataFrame(rows)
    result["abs_rho"] = result["spearman_rho"].abs()
    result = result.sort_values("abs_rho", ascending=False).head(20)
    result.to_csv(table_dir / "target_correlations.csv", index=False, encoding="utf-8-sig")

    plot_data = result.sort_values("spearman_rho")
    fig, ax = plt.subplots(figsize=(9, max(3.5, 0.34 * len(plot_data))))
    colors = ["#E45756" if x < 0 else "#54A24B" for x in plot_data["spearman_rho"]]
    ax.barh(plot_data["feature"], plot_data["spearman_rho"], color=colors)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel(f"Spearman rho with {target_col}")
    ax.set_title(f"Target associations: {target_col}")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "target_correlations.png", bbox_inches="tight")
    plt.close(fig)


def save_time_series(
    df: pd.DataFrame,
    time_col: str,
    target_col: str | None,
    numeric_cols: list[str],
    out_dir: Path,
) -> None:
    parsed = to_datetime_naive(df[time_col])
    valid_mask = parsed.notna()
    if valid_mask.sum() < 2:
        return
    work = df.loc[valid_mask].copy()
    work["_time"] = parsed.loc[valid_mask].to_numpy()
    work = work.sort_values("_time")

    if target_col and target_col in work.columns and pd.api.types.is_numeric_dtype(work[target_col]):
        values = pd.to_numeric(work[target_col], errors="coerce")
        fig, ax = plt.subplots(figsize=(11, 4.2))
        ax.plot(work["_time"], values, alpha=0.35, linewidth=0.7, label="Observed")
        window = max(5, min(200, max(5, len(work) // 50)))
        ax.plot(
            work["_time"],
            values.rolling(window=window, center=True, min_periods=1).median(),
            linewidth=1.8,
            label=f"Rolling median (window={window})",
        )
        ax.set_title(f"{target_col} over time")
        ax.set_ylabel(str(target_col))
        ax.legend()
        ax.grid(alpha=0.25)
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(out_dir / "target_timeseries.png", bbox_inches="tight")
        plt.close(fig)

    feature_cols = [c for c in numeric_cols if c != target_col and c in work.columns][:5]
    if not feature_cols:
        return
    fig, ax = plt.subplots(figsize=(11, 4.8))
    for column in feature_cols:
        series = pd.to_numeric(work[column], errors="coerce")
        std = series.std(skipna=True)
        if not np.isfinite(std) or std == 0:
            continue
        standardized = (series - series.mean()) / std
        ax.plot(work["_time"], standardized, linewidth=1.0, label=str(column))
    ax.set_title("Standardized process features over time")
    ax.set_ylabel("z-score")
    ax.legend(ncol=2, fontsize=8)
    ax.grid(alpha=0.25)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out_dir / "feature_timeseries.png", bbox_inches="tight")
    plt.close(fig)


def save_group_plot(
    df: pd.DataFrame,
    target_col: str | None,
    group_col: str | None,
    out_dir: Path,
    table_dir: Path,
) -> None:
    if not target_col or not group_col or target_col not in df.columns or group_col not in df.columns:
        return
    groups = df[group_col].fillna("NA").astype(str)
    top_groups = groups.value_counts().head(20).index.tolist()
    subset = df.loc[groups.isin(top_groups)].copy()

    if pd.api.types.is_numeric_dtype(subset[target_col]):
        data = []
        labels = []
        for group in top_groups:
            values = pd.to_numeric(subset.loc[groups.loc[subset.index] == group, target_col], errors="coerce").dropna()
            if not values.empty:
                data.append(values.to_numpy())
                labels.append(group)
        if not data:
            return
        fig, ax = plt.subplots(figsize=(max(7, 0.5 * len(labels)), 4.8))
        ax.boxplot(data, tick_labels=labels, showfliers=True)
        ax.set_ylabel(str(target_col))
        ax.set_xlabel(str(group_col))
        ax.set_title(f"{target_col} by {group_col}")
        ax.grid(axis="y", alpha=0.25)
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
        fig.tight_layout()
        fig.savefig(out_dir / "target_by_group.png", bbox_inches="tight")
        plt.close(fig)
    else:
        counts = pd.crosstab(groups.loc[subset.index], subset[target_col].fillna("NA")).head(20)
        counts.to_csv(table_dir / "target_by_group_counts.csv", encoding="utf-8-sig")
        fig, ax = plt.subplots(figsize=(max(7, 0.45 * len(counts)), 4.8))
        counts.plot(kind="bar", stacked=True, ax=ax)
        ax.set_ylabel("Count")
        ax.set_xlabel(str(group_col))
        ax.set_title(f"{target_col} classes by {group_col}")
        ax.legend(title=str(target_col), fontsize=8)
        fig.tight_layout()
        fig.savefig(out_dir / "target_by_group.png", bbox_inches="tight")
        plt.close(fig)


def detect_abundance_columns(
    df: pd.DataFrame,
    prefixes: list[str],
    explicit_cols: list[str],
) -> list[str]:
    columns = []
    if prefixes:
        columns.extend([c for c in df.columns if any(str(c).startswith(p) for p in prefixes)])
    if explicit_cols:
        columns.extend([c for c in explicit_cols if c in df.columns])
    if not columns:
        columns = [c for c in df.columns if MICROBIAL_PATTERN.search(str(c))]
    numeric = [c for c in dict.fromkeys(columns) if pd.api.types.is_numeric_dtype(df[c])]
    return numeric


def save_abundance_plot(
    df: pd.DataFrame,
    abundance_cols: list[str],
    group_col: str | None,
    top_n: int,
    out_dir: Path,
    table_dir: Path,
) -> None:
    if not abundance_cols:
        return
    matrix = df[abundance_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    matrix = matrix.clip(lower=0)
    means = matrix.mean(axis=0).sort_values(ascending=False)
    selected = means.head(top_n).index.tolist()
    composition = matrix[selected].copy()
    remainder = matrix.drop(columns=selected).sum(axis=1)
    if len(abundance_cols) > len(selected):
        composition["Other"] = remainder
    row_sums = composition.sum(axis=1).replace(0, np.nan)
    composition_pct = composition.div(row_sums, axis=0) * 100
    composition_pct = composition_pct.fillna(0.0)

    if group_col and group_col in df.columns:
        grouped = composition_pct.groupby(df[group_col].fillna("NA").astype(str)).mean()
        grouped.index.name = group_col
    else:
        grouped = composition_pct.mean().to_frame().T
        grouped.index = ["All samples"]
    grouped.to_csv(table_dir / "mean_taxa_composition_percent.csv", encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(max(9, 0.55 * len(grouped)), 5.2))
    bottom = np.zeros(len(grouped))
    for column in grouped.columns:
        values = grouped[column].to_numpy()
        ax.bar(grouped.index.astype(str), values, bottom=bottom, label=str(column))
        bottom += values
    ax.set_ylabel("Mean composition (%)")
    ax.set_xlabel(str(group_col) if group_col else "Dataset")
    ax.set_title("Top microbial taxa composition")
    ax.set_ylim(0, 100)
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(out_dir / "top_taxa_composition.png", bbox_inches="tight")
    plt.close(fig)


def compute_alpha_diversity(
    df: pd.DataFrame,
    count_cols: list[str],
    group_col: str | None,
    out_dir: Path,
    table_dir: Path,
) -> None:
    numeric_cols = [c for c in count_cols if c in df.columns and pd.api.types.is_numeric_dtype(df[c])]
    if not numeric_cols:
        return
    counts = df[numeric_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0).clip(lower=0)
    totals = counts.sum(axis=1).replace(0, np.nan)
    proportions = counts.div(totals, axis=0)
    richness = (counts > 0).sum(axis=1)
    shannon_terms = -proportions.where(proportions > 0, 0) * np.log(proportions.where(proportions > 0, 1))
    shannon = shannon_terms.sum(axis=1)
    simpson = 1 - (proportions**2).sum(axis=1)
    pielou = np.where(richness > 1, shannon / np.log(richness.replace(0, np.nan)), 0.0)
    alpha = pd.DataFrame(
        {
            "observed_taxa": richness.astype(int),
            "shannon": shannon,
            "simpson": simpson,
            "pielou_evenness": pielou,
            "total_count": totals.fillna(0.0),
        }
    )
    if group_col and group_col in df.columns:
        alpha.insert(0, group_col, df[group_col].fillna("NA").astype(str).to_numpy())
    alpha.to_csv(table_dir / "alpha_diversity.csv", index=False, encoding="utf-8-sig")

    if group_col and group_col in alpha.columns:
        groups = alpha[group_col].value_counts().head(20).index.tolist()
        data = [alpha.loc[alpha[group_col] == g, "shannon"].dropna().to_numpy() for g in groups]
        data = [values for values in data if len(values)]
        labels = [g for g, values in zip(groups, data) if len(values)]
        if data:
            fig, ax = plt.subplots(figsize=(max(7, 0.5 * len(labels)), 4.8))
            ax.boxplot(data, tick_labels=labels, showfliers=True)
            ax.set_ylabel("Shannon diversity")
            ax.set_xlabel(str(group_col))
            ax.set_title("Alpha diversity by group")
            ax.grid(axis="y", alpha=0.25)
            plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
            fig.tight_layout()
            fig.savefig(out_dir / "alpha_diversity_by_group.png", bbox_inches="tight")
            plt.close(fig)
    else:
        fig, ax = plt.subplots(figsize=(7, 4.5))
        ax.hist(alpha["shannon"].dropna(), bins=20, color="#F58518", edgecolor="white")
        ax.set_xlabel("Shannon diversity")
        ax.set_ylabel("Count")
        ax.set_title("Alpha diversity distribution")
        fig.tight_layout()
        fig.savefig(out_dir / "alpha_diversity_distribution.png", bbox_inches="tight")
        plt.close(fig)


def write_summary(
    out_dir: Path,
    fig_dir: Path,
    table_dir: Path,
    target_col: str | None,
    time_col: str | None,
    group_col: str | None,
) -> None:
    figures = sorted(p.name for p in fig_dir.glob("*.png"))
    tables = sorted(p.name for p in table_dir.glob("*"))
    lines = [
        "# EDA Summary",
        "",
        f"- Target: `{target_col}`",
        f"- Time column: `{time_col}`",
        f"- Group column: `{group_col}`",
        "",
        "## Figures",
        "",
        *[f"- `{name}`" for name in figures],
        "",
        "## Tables",
        "",
        *[f"- `{name}`" for name in tables],
        "",
        "## Review Notes",
        "",
        "- Figures are generated only from available non-missing values; no imputation was performed.",
        "- Spearman correlations are associations, not causal evidence.",
        "- Taxa composition plots normalize each sample/group to 100% for display; inspect raw row sums in the profile.",
        "- Alpha diversity uses the supplied count columns and treats missing values as zero only within those columns; verify that this matches the source data.",
    ]
    (out_dir / "eda_summary.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="CSV, TSV, Excel, Parquet, or JSON dataset")
    parser.add_argument("--out", type=Path, required=True, help="Output directory")
    parser.add_argument("--sheet", default=None, help="Excel sheet name")
    parser.add_argument("--encoding", default="utf-8-sig", help="Text file encoding")
    parser.add_argument("--time-col", default=None)
    parser.add_argument("--target-col", default=None)
    parser.add_argument("--group-col", default=None)
    parser.add_argument("--max-numeric", type=int, default=14)
    parser.add_argument("--top-n", type=int, default=12)
    parser.add_argument(
        "--abundance-prefix",
        action="append",
        default=[],
        help="Prefix for microbial abundance/count columns; may be repeated",
    )
    parser.add_argument("--abundance-cols", default=None, help="Comma-separated abundance columns")
    parser.add_argument(
        "--count-prefix",
        action="append",
        default=[],
        help="Prefix for raw microbial count columns for alpha diversity; may be repeated",
    )
    parser.add_argument("--count-cols", default=None, help="Comma-separated raw count columns")
    args = parser.parse_args()

    if not args.input.exists():
        raise FileNotFoundError(args.input)
    for column_arg in [args.time_col, args.target_col, args.group_col]:
        if column_arg and column_arg not in read_table(args.input, sheet=args.sheet, encoding=args.encoding).columns:
            raise KeyError(f"Column not found: {column_arg}")

    df = read_table(args.input, sheet=args.sheet, encoding=args.encoding)
    out_dir = args.out
    fig_dir = out_dir / "figures"
    table_dir = out_dir / "tables"
    fig_dir.mkdir(parents=True, exist_ok=True)
    table_dir.mkdir(parents=True, exist_ok=True)

    abundance_cols = detect_abundance_columns(
        df,
        prefixes=args.abundance_prefix,
        explicit_cols=parse_csv_list(args.abundance_cols),
    )
    count_cols = []
    if args.count_prefix:
        count_cols.extend([c for c in df.columns if any(str(c).startswith(p) for p in args.count_prefix)])
    if args.count_cols:
        count_cols.extend(parse_csv_list(args.count_cols))
    count_cols = [c for c in dict.fromkeys(count_cols) if c in df.columns]

    exclude = set(abundance_cols)
    numeric_cols = select_numeric_columns(df, max_columns=max(args.max_numeric, 6), exclude=exclude)
    if args.target_col and args.target_col in df.columns and pd.api.types.is_numeric_dtype(df[args.target_col]):
        if args.target_col not in numeric_cols:
            numeric_cols.insert(0, args.target_col)

    save_missingness(df, fig_dir)
    save_distributions(df, numeric_cols, fig_dir)
    save_correlation_heatmap(df, numeric_cols, fig_dir, table_dir)
    if args.target_col:
        save_target_correlations(df, args.target_col, numeric_cols, fig_dir, table_dir)
    if args.time_col:
        save_time_series(df, args.time_col, args.target_col, numeric_cols, fig_dir)
    if args.target_col and args.group_col:
        save_group_plot(df, args.target_col, args.group_col, fig_dir, table_dir)
    save_abundance_plot(df, abundance_cols, args.group_col, args.top_n, fig_dir, table_dir)
    if count_cols:
        compute_alpha_diversity(df, count_cols, args.group_col, fig_dir, table_dir)

    write_summary(out_dir, fig_dir, table_dir, args.target_col, args.time_col, args.group_col)
    print(f"EDA outputs written to: {out_dir}")
    print(f"Figures: {len(list(fig_dir.glob('*.png')))}; tables: {len(list(table_dir.glob('*')))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
