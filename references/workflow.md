# Wastewater Microbial Data Analysis Workflow

This workflow maps a complete wastewater microbial analysis to the official EMBRACE sections. Keep the input data read-only and write all derived files to a separate output directory.

## 1. Project Contract

Before touching the data, define:

- **Decision**: What operational or scientific decision will the result support?
- **Target**: Effluent TSS/COD/NH₄-N/TP, SVI/SV30, ZSV, sludge blanket height, bulking risk, granule stability, pollutant removal efficiency, N₂O/CH₄, or another explicit target.
- **Unit and aggregation**: concentration, removal percentage, 30-minute volume, index, class label, and sample/aggregation level.
- **Prediction time**: What is known at prediction time? What is measured later? What forecast horizon is required?
- **Unit of analysis**: sequencing sample, reactor-day, batch, grab sample, profile, or image.
- **Grouping**: plant, reactor, train, batch, depth, season, study, sequencing run, or sampling campaign.
- **Feasibility**: complete the seven EMBRACE feasibility items and record limitations.

Write the project contract to `analysis_report.md` before modeling. If the target or prediction time is ambiguous, stop and resolve it first.

## 2. Data Inventory

Inventory every input file and record:

- path, file type, row/column count, checksum, and creation date;
- sample identifier and time column;
- process variables and units;
- microbial count/abundance matrix and taxonomy table;
- metadata (reactor, phase, depth, treatment, batch, sequencing run);
- target and QA/QC flags;
- detection limits and missing-value codes;
- permissions, licenses, and citation requirements.

Use `scripts/profile_dataset.py` to generate a first audit. Do not manually transcribe numbers that the script can compute.

## 3. Data Cleaning and Harmonization

### 3.1 Sample and metadata integrity

- Verify `sample_id` uniqueness or deliberate replicate structure.
- Check date/time parsing, timezone, duplicate timestamps, and sampling intervals.
- Separate independent samples from technical/biological replicates, controls, and blanks.
- Verify process-to-microbial joins use `sample_id` or a documented time-window rule, never row order.

### 3.2 Process measurements

- Check units (mg/L vs g/L, m³/d vs L/h, percent vs fraction).
- Distinguish below-detection values from zero and missing values.
- Flag statistical outliers and domain/technical outliers separately.
- Review SVI/SV30, MLSS/MLVSS, settling velocity, sludge blanket height, DO, pH, temperature, flow, SRT, HRT, and return/waste sludge flows for physically impossible values.
- Do not automatically delete extreme values: inspect against maintenance logs, storm events, sensor faults, and process changes.

### 3.3 Microbial tables

- Choose one primary representation: long (`sample_id`, `taxon`, `count`/`abundance`) or wide (`sample_id` × taxa).
- Harmonize taxonomy ranks and names; record renaming decisions.
- Preserve unclassified taxa and unknown categories.
- Check whether values are raw counts, rarefied counts, percentages, or relative abundances.
- Check row sums and zeros. Never silently convert zeros to a small constant.
- Do not drop low-abundance taxa without a stated rule and sensitivity check.

## 4. Feature Construction

### Process features

Construct only features available at prediction time:

- load/flow ratios and hydraulic loading indicators;
- SRT, HRT, F/M, sludge production and return ratios;
- SVI/SV30, ZSV, sludge blanket height and clarifier loading indicators;
- rolling means/standard deviations, lagged values, time-of-day/day-of-week, and event indicators;
- aeration, DO, temperature, pH, and nutrient summaries.

### Microbial features

Possible feature families:

- alpha diversity: observed ASVs/OTUs, Shannon, Simpson, Pielou evenness;
- taxonomic aggregates: phylum/class/order/family/genus proportions;
- key taxa or functional guilds defined from taxonomy or prior domain knowledge;
- beta-diversity coordinates or distance-based representations only when fitted within training folds;
- CLR/ILR coordinates with an explicit zero-handling method;
- microbial–process interaction features only when sample size supports them.

Use the same transformation inside each cross-validation fold; never fit a transformation on the full dataset first.

## 5. EDA and Visualization

Use `scripts/eda_visualize.py` for the initial visual audit and supplement it when the design requires:

1. **Missingness and coverage**: missingness bar plot, sample timeline, reactor/phase counts.
2. **Distributions**: histograms/boxplots for process variables, targets, and key diversity metrics.
3. **Outliers**: time-series overlays with flagged points and group-level boxplots.
4. **Target relationships**: Spearman correlations and scatter plots with transparent zero/outlier handling.
5. **Time series**: target and key process variables over time; mark events, gaps, and train/test boundaries.
6. **Microbial composition**: top-taxa stacked bars by sample/group/phase, with the remainder grouped as `Other`.
7. **Diversity**: alpha-diversity distributions by group; rarefaction curves when raw counts are used.
8. **Beta diversity**: Bray–Curtis/Jaccard distance, PCoA/NMDS, and PERMANOVA when the sample design supports it.
9. **Model diagnostics**: predicted vs observed, residuals, calibration if probabilistic, confusion matrix/PR curve if classification, learning curve, and feature importance/SHAP.

Every figure must record the input file, filtering rule, sample count, transformation, and random seed if applicable.

## 6. Data Splitting and Leakage Control

Choose the split from the data provenance, not by convenience:

- **Time series**: simple block split or sub-group block split; train on earlier periods and test on later periods.
- **Multiple reactors/plants**: grouped split by reactor/plant.
- **Batches or sequencing runs**: grouped split by batch/run.
- **Literature datasets**: grouped split by study/source to avoid near-duplicate leakage.
- **Small data**: cross-validation–testing (CVT) with preprocessing inside each fold.

Before training, audit:

- response-variable leakage;
- future-to-current leakage;
- current-to-current leakage;
- train/test overlap;
- preprocessing fitted on all data;
- target-derived features;
- duplicated samples or near-duplicate time windows.

## 7. Modeling

Start with an explicit baseline:

- regression: median/mean, linear/regularized regression, process-only model;
- classification: majority class, regularized logistic regression, process-only model.

Then compare methods suited to sample size and structure. Use tree-based models for tabular data as a strong baseline; use neural networks only when data size, temporal structure, or representation justifies them. For temporal data, compare naive persistence and lagged-feature models. For microbial data, compare process-only, microbial-only, and combined models so the incremental value of microbiology is visible.

Record model family, hyperparameters, search space, random seeds, training time, and software versions.

## 8. Evaluation

- Set the performance goal before final evaluation.
- Use at least two complementary metrics:
  - regression: R² + RMSE or MAE + bias;
  - classification: F1 + PR-AUC, or balanced accuracy + ROC-AUC for imbalanced classes;
  - probabilistic: interval coverage + interval width or proper scoring rule.
- Evaluate on the held-out test set only.
- Check underfitting and overfitting.
- Repeat runs with multiple random seeds and report variability.
- Compare against unoptimized and optimized baselines fairly.

## 9. Explanation

Use the final selected model for explanation. Report feature importance, permutation importance, SHAP, partial dependence, or another method appropriate to the model. Align results with wastewater domain knowledge. If an explanation is counterintuitive, investigate it rather than forcing a causal story. Explicitly state that feature importance/SHAP is not causal proof.

## 10. Reporting and Reproducibility

Generate the EMBRACE working checklist and fill it with evidence paths:

```powershell
python scripts/embrace_checklist.py --out outputs/EMBRACE_checklist.md --project-title "Project title" --data-path data/input.csv
```

Deliver:

- `analysis_report.md`;
- `EMBRACE_checklist.md`;
- `figures/` with figure source data or scripts;
- `tables/` with metrics and summary tables;
- `reproducibility/` with commands, environment versions, random seeds, and input hashes;
- data/code availability statement and limitations.
