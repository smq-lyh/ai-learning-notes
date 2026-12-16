---
name: wastewater-microbial-data-analysis
description: Analyze wastewater-treatment microbial community and process data with an EMBRACE-compliant workflow covering data audit, preprocessing, EDA, visualization, feature engineering, modeling, leakage checks, and reporting. Use for 16S/ASV/OTU tables, taxonomy, reactor operating data, SVI/settling/effluent targets, or wastewater microbial ML. Do not use for generic non-environmental datasets or pure CFD-only studies.
metadata:
  short-description: EMBRACE-compliant wastewater microbial data analysis
---

# Wastewater Microbial Data Analysis

Use this skill for data-analysis projects that combine wastewater process measurements with microbial community data (for example 16S/ASV/OTU tables, taxonomy, reactor operating data, SVI/settleability, effluent quality, bulking risk, or granular-sludge stability).

## Official Sources

Read the official EMBRACE materials before making modeling or reporting claims:

- [EMBRACE local mirror](references/EMBRACE/README.md)
- [EMBRACE Checklist v1.0](references/EMBRACE/Checklist%20and%20Instructions/EMBRACE%20Checklist%20version%201.0.pdf)
- [EMBRACE Checklist Instructions, October 2024](references/EMBRACE/Checklist%20and%20Instructions/Checklist%20instructions%20(10-2024).pdf)
- [EMBRACE-aligned working summary](references/embrace-checklist.md)
- [Wastewater microbial workflow](references/workflow.md)
- [Recommended data schema](references/data-schema.md)

The full official repository snapshot is also available at:

- `C:\Users\116机房教师端\Documents\EMBRACE`
- Upstream: <https://github.com/starfriend10/EMBRACE>

Use the official examples in `references/EMBRACE/Studies adopted/` as provenance, not as invented templates. In particular, inspect:

- `Liu et al. (2025)_Checklist_An artificial intelligence modeling framework based on microbial community structure_JEM.pdf`
- `Lei et al. (2026)_Checklist_Predicting aerobic granular sludge structural instability_JEM.pdf`
- `Yan et al. (2026)_Checklist_Machine Learning Uncovers N2O Emission Patterns_EST.pdf`

## Non-Negotiable Rules

1. Do not invent sample sizes, metrics, plots, citations, or checklist answers. Every number must come from the dataset, an executed script, or a cited source.
2. Use the EMBRACE checklist structure exactly: Project Overview plus Sections I–VIII. Do not silently drop a section; mark it `N/A` with a reason when it does not apply.
3. Treat the target definition and prediction time explicitly. State what is known at prediction time and what is measured later.
4. For time-series or grouped wastewater data, do not use a naive random split. Use time-block, reactor/plant-grouped, batch-grouped, or sub-group block splitting as appropriate.
5. Fit imputation, scaling, feature selection, encoding, and other preprocessing on training data only. Inside cross-validation, fit them inside each fold.
6. Never treat relative microbial abundance as ordinary independent Gaussian variables. State the compositional method used (for example CLR/ILR) or use rank-based/permutation methods.
7. Do not claim causality from feature importance or SHAP. Report associations and explicitly separate prediction from causal inference.
8. Compare a non-ML statistical baseline with any ML model. Report at least two complementary metrics.
9. Keep raw data immutable. Write derived tables, figures, and reports to a separate output directory.
10. If a needed official item is unclear, open the official PDF or example and quote/record the source rather than guessing.

## Workflow

### 0. Frame the project

Record the project objective, learning type (regression, classification, or both), prediction type (deterministic, probabilistic, or both), target unit, forecast horizon, sampling unit, and decision use. Complete the seven EMBRACE feasibility dimensions: data availability, model accessibility, computation resources, knowledge preparation, time availability, financial availability, and risk tolerance.

### 1. Inventory and audit the data

Identify the sample identifier, time column, reactor/plant/batch grouping columns, process variables, microbial table or abundance columns, taxonomy fields, target variable(s), units, detection limits, and QA/QC flags.

Run:

```powershell
python scripts/profile_dataset.py INPUT.csv --out outputs/profile --time-col sample_time --target-cols effluent_tss,SVI
```

Read `outputs/profile/profile.md` before analysis. Confirm row count, variable count, missingness, duplicates, temporal coverage, candidate targets, and whether microbial columns look like a compositional table.

### 2. Preprocess and build features

Follow EMBRACE Section III: data cleaning, data enrichment, feature engineering, data splitting, and final data quantity.

- Separate abnormal/duplicate rows, statistical outliers, and domain/technical outliers.
- Document deletion, interpolation, imputation, aggregation, and balancing decisions.
- Keep taxonomy harmonization explicit: preserve unclassified taxa, record rank aggregation, and do not silently drop rare taxa.
- For abundance data, check row sums and zeros. Use CLR/ILR only with explicit zero-handling; otherwise use rank-based/permutation analyses.
- Build process features such as SRT/HRT context, F/M ratio, settling indicators, load ratios, rolling means, lagged values, and aeration/flow summaries only when they are available at prediction time.
- Record final sample size, feature count, testing ratio (0.1–0.4 recommended by EMBRACE), and sample-to-feature ratio (SFR). EMBRACE notes a minimum SFR of 10 for classification and 100 recommended for regression.

### 3. Explore and visualize

Run:

```powershell
python scripts/eda_visualize.py INPUT.csv --out outputs/eda --time-col sample_time --target-col SVI --group-col reactor_id --count-prefix ASV_
```

Inspect the generated figures and tables. At minimum review:

- missingness and data-coverage plots;
- numeric distributions and outlier patterns;
- Spearman correlation heatmap and target correlations;
- time-series plots when a time column exists;
- grouped boxplots for reactor/phase comparisons;
- top-taxa stacked composition plots for microbial abundance columns;
- alpha-diversity summaries when count columns are supplied.

For beta diversity, use Bray–Curtis or Jaccard distances, ordination such as PCoA/NMDS, and PERMANOVA only when sample design supports it. Report distance metric, transformation, zero handling, and group design.

### 4. Select methods and initialize models

Start with a statistical baseline (for example median/mean prediction, regularized linear/logistic regression, or a simple process-only model), then test ML methods appropriate to sample size. Do not compare an optimized model against an unoptimized baseline. Use the same split and evaluation protocol for all methods.

For time-series prediction, use lagged features, rolling features, and blocked validation. For microbial community prediction, compare:

- process-only baseline;
- taxonomy/composition features;
- process + microbial features;
- hybrid or mechanistic-plus-residual models only when justified.

### 5. Evaluate, explain, and audit leakage

Follow EMBRACE Sections V–VII:

- set a performance goal before final evaluation;
- report at least two complementary metrics, for example R² + RMSE for regression or F1 + PR-AUC for classification;
- evaluate the final model on the held-out test set only;
- examine random seeds and repeated runs for uncertainty;
- tune at least two hyperparameters with at least three options each where HPO is used;
- use SHAP, permutation importance, partial dependence, or another explanation method on the final selected model;
- align explanations with wastewater domain knowledge and report counterintuitive findings;
- verify no response-variable leakage, no future-to-current leakage, no current-to-current leakage, no train/test overlap, and no preprocessing leakage.

### 6. Package outputs and complete EMBRACE reporting

Generate a working checklist:

```powershell
python scripts/embrace_checklist.py --out outputs/EMBRACE_checklist.md --project-title "My wastewater microbial project" --data-path INPUT.csv
```

Complete the checklist with actual evidence paths, decisions, metrics, and limitations. Include:

- `analysis_report.md`: objective, data audit, methods, results, figures, limitations;
- `figures/`: exported plots;
- `tables/`: derived summaries and model results;
- `EMBRACE_checklist.md`: section-by-section evidence ledger;
- `reproducibility/`: commands, package versions, random seeds, data hashes, and environment notes.

## Wastewater-Microbial Analysis Checklist

- Is the target an operational decision (effluent quality, SVI/settleability, bulking risk, granule stability, pollutant removal, N₂O/CH₄, etc.) with a stated unit and prediction horizon?
- Are reactor, phase, treatment, depth, batch, and sampling time recorded so grouping and time blocking are possible?
- Are process measurements merged to microbial samples by a stable `sample_id`, not by row position?
- Are sample replicates and negative controls distinguished from independent samples?
- Are taxa names harmonized across ranks and datasets, with unclassified taxa retained and reported?
- Are relative abundances checked for closure/row sums, and are zeros handled explicitly?
- Are process-only, microbial-only, and combined models compared?
- Is the train/test split honest for time, reactor, batch, and study provenance?
- Are feature importance and SHAP interpreted as model behavior, not causality?
- Are data/code availability and permissions reported under EMBRACE Section VIII?

## Completion Criteria

Do not call the analysis complete until:

1. the data audit is generated and reviewed;
2. EDA figures are generated from the actual input;
3. the split and leakage checks are documented;
4. baseline and final models use the same evaluation protocol;
5. at least two complementary metrics and uncertainty checks are reported;
6. the completed EMBRACE checklist points to concrete evidence;
7. every reported result is reproducible from saved commands and data.
