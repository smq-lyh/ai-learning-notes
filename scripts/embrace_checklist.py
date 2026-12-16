#!/usr/bin/env python3
"""Create a project-specific working copy of the EMBRACE Checklist.

This script leaves all answers blank for the analyst to complete from evidence.
The official PDF remains authoritative.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


SECTIONS = {
    "Project Overview": [
        "Project Title",
        "Contributing Authors",
        "Date Completed by",
        "Contact Email",
        "DOI (if published)",
        "Domain Category or Specify",
        "Learning Type: Regression / Classification / Regression + Classification",
        "Prediction Type: Deterministic / Probabilistic / Deterministic + Probabilistic",
        "Other Information",
    ],
    "I. Problem Formulation": [
        "Project Objective(s)",
        "Feasibility Assessment: Data Availability",
        "Feasibility Assessment: Model Accessibility",
        "Feasibility Assessment: Computation Resources",
        "Feasibility Assessment: Knowledge Preparation",
        "Feasibility Assessment: Time Availability",
        "Feasibility Assessment: Financial Availability",
        "Feasibility Assessment: Risk Tolerance",
        "Feasibility levels and supporting evidence",
    ],
    "II. Data Collection": [
        "Data Sources: Time-series Monitoring / Field Campaigns / Government Database / Scientific Literature / Laboratory Experiments / Simulation Outputs / Others",
        "Source Types: Ordinary / Time-series / Literature-based / Others",
        "Data Types: Continuous Numerical / Categorical / Textual / Visual / Graphical / Auditory / Others",
        "Data Ethics: special ethical considerations and permissions",
        "Data Ethics: appropriate credit to data source(s)",
        "Data Availability: public PURL/DOI or available as requested",
        "Raw Sample Size",
        "Raw Variable Size",
        "Raw Total Data Volume",
        "Raw Sample-Variable Ratio",
        "Raw Data Quality: internal QA/QC before retrieval",
        "Raw Data Quality: peer-review or similar process",
    ],
    "III. Data Preprocessing": [
        "Data Cleaning: Abnormal Data Management",
        "Data Cleaning: Statistical Outlier Management",
        "Data Cleaning: Technical Outlier Management",
        "Data Cleaning: Data Correction due to Technical Limitations",
        "Data Enrichment: Missing Data Management",
        "Data Enrichment: Data Augmentation",
        "Data Enrichment: Data Aggregation",
        "Data Enrichment: Data Balancing",
        "Data Enrichment: upper sample ratio among groups",
        "Feature Engineering: Initial Variable(s) Exclusion",
        "Feature Engineering: Feature Importance Analysis",
        "Feature Engineering: Feature Extraction",
        "Feature Engineering: Categorical Feature Transformation",
        "Feature Engineering: Dummy Feature Removal",
        "Feature Engineering: Ordinal Encoding",
        "Feature Engineering: Feature Selection",
        "Feature Engineering: Feature Scaling for X",
        "Feature Engineering: Feature Scaling for Y",
        "Feature Engineering: Circular Feature Scaling",
        "Feature Engineering: Ordinary Mathematical Transformation(s)",
        "Feature Engineering: Time-Dependent Feature Transformation(s)",
        "Feature Engineering: Spatial Feature Transformation(s)",
        "Feature Engineering: Sparse dataset and preprocessing to increase information density",
        "Feature Engineering: Normality Test before/after transformation",
        "Data Splitting: Framework (TT / TVT / CVT)",
        "Data Splitting: Method (Simple Random / Grouped Random / Simple Block / Sub-Group R/B)",
        "Data Splitting: training coverage of possible scenarios",
        "Final Data Quantity: Testing Ratio",
        "Final Data Quantity: Preprocessed Sample Size",
        "Final Data Quantity: Preprocessed Feature Size",
        "Final Data Quantity: Sample-Feature Ratio",
        "Final Data Quantity: Training SFR",
    ],
    "IV. Methods Selection and Model Initialization": [
        "Methods Selection: methods chosen based on case needs",
        "Methods Studied: N ML and M Statistical",
        "ML Family: Tree-based / Neural Network / Others",
        "ML Type: Shallow ML / Deep ML",
        "Final Optimal Method(s)",
        "Model Uncertainty: Examined Random Seeds",
        "Model Uncertainty: Replicated Modeling Process",
        "Model Uncertainty: Assessed probabilistic prediction results",
    ],
    "V. Model Evaluation and Model Optimization": [
        "Model Evaluation: goal model performance set before evaluation",
        "Model Evaluation: evaluation metrics",
        "Model Evaluation: under-fitting issue studied",
        "Model Evaluation: over-fitting issue studied",
        "Model Evaluation: final evaluation based on testing data",
        "Model Evaluation: weighted metrics used for imbalanced data",
        "Model Evaluation: comparison with statistical models",
        "Hyperparameter Optimization: HPO method",
        "Hyperparameter Optimization: number of methods tuned by HPO",
        "Hyperparameter Optimization: number of hyperparameters searched",
        "Hyperparameter Optimization: number of values in each hyperparameter",
        "Hyperparameter Optimization: continuous/discrete search",
        "CV Method: No CV / k-fold / Leave-one-out / Stratified / Pre-defined or other",
    ],
    "VI. Model Explanation": [
        "Model Interpretability: reported intrinsic property",
        "Model Interpretability: described tradeoff between interpretability and complexity",
        "Model Interpretability: explained limitations of low interpretability",
        "Model Interpretability: compared methods with different interpretabilities",
        "Model Explainability: explanation method(s) used for FIA",
        "Model Explainability: reminded high accuracy might not imply trustable explanation",
        "Model Explainability: described application on optimal model",
        "Model Explainability: reflected limitations and possible incorrectness",
        "Causality: higher accuracy does not imply logical causal relationships",
        "Causality: explanation results do not indicate causality",
        "Causality: alignment with environmental domain knowledge",
        "Causality: identified illogical or counterintuitive parts",
        "Causality: described study of illogical or counterintuitive parts",
    ],
    "VII. Data Leakage Management": [
        "General/Data Source: verified no response-variable Y leakage",
        "General/Data Source: verified no future-to-current leakage",
        "General/Data Source: verified no current-to-current leakage",
        "General/Data Source: confirmed no overlapped data between training and testing",
        "General/Data Source: data splitting method for literature-source data",
        "Data Enrichment: missing-data replacement used only seen dataset (N/A/Yes/No)",
        "Data Enrichment: missing-data interpolation used neighbor data in same subset (N/A/Yes/No)",
        "Data Enrichment: model-based imputation used only seen data (N/A/Yes/No)",
        "Feature Engineering: feature engineering used only seen dataset (N/A/Yes/No)",
        "Feature Engineering: feature scaling used only seen dataset (N/A/Yes/No)",
        "Feature Engineering: data splitting method for time-dependent data",
        "CV Loop: missing-data replacement used only seen data in each split (N/A/Yes/No)",
        "CV Loop: missing-data interpolation used neighbor data in each split (N/A/Yes/No)",
        "CV Loop: feature engineering used only seen data in each split (N/A/Yes/No)",
        "CV Loop: feature scaling used only seen data in each split (N/A/Yes/No)",
        "CV Loop: data splitting method for literature-source data",
        "CV Loop: data splitting method for time-dependent data",
        "CV Loop: others / self-specify",
    ],
    "VIII. Additional Items": [
        "PURL or DOI publicly available: Data",
        "Email or URL available to request: Data",
        "Code availability",
        "Self-specified Item",
    ],
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Output Markdown path")
    parser.add_argument("--project-title", default="")
    parser.add_argument("--authors", default="")
    parser.add_argument("--data-path", type=Path, default=None)
    parser.add_argument("--code-path", type=Path, default=None)
    args = parser.parse_args()

    out = args.out
    out.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# EMBRACE Checklist Working Copy",
        "",
        "Official source: EMBRACE Checklist Version 1.0 (September 2024) and Instructions (October 2024).",
        "Official PDFs are in `references/EMBRACE/Checklist and Instructions/`. This working copy is for evidence tracking; the PDF remains authoritative.",
        "",
        f"- Project title: {args.project_title}",
        f"- Authors: {args.authors}",
    ]
    if args.data_path:
        if not args.data_path.exists():
            raise FileNotFoundError(args.data_path)
        lines.append(f"- Input data: `{args.data_path.resolve()}`")
        lines.append(f"- Input SHA-256: `{sha256_file(args.data_path)}`")
    if args.code_path:
        lines.append(f"- Code path: `{args.code_path.resolve()}`")
    lines.extend(
        [
            "",
            "For each item, record: `[ ] TODO`, `[x] Done`, or `[N/A]` with a reason, then add an evidence path or result location.",
            "",
        ]
    )

    for section, items in SECTIONS.items():
        lines.append(f"## {section}")
        lines.append("")
        for item in items:
            lines.append(f"- [ ] **{item}** — Evidence/notes:")
        lines.append("")

    lines.extend(
        [
            "## Required Evidence Files",
            "",
            "- Data profile: `outputs/profile/profile.md`",
            "- EDA summary: `outputs/eda/eda_summary.md`",
            "- Figures and tables: `outputs/eda/figures/`, `outputs/eda/tables/`",
            "- Model results and leakage audit: `outputs/model/`",
            "- Reproducibility record: `reproducibility/`",
            "",
            "## Official Citations",
            "",
            "- Zhu, J.-J., Yang, M., & Ren, Z. J. (2023). Machine learning in environmental research: common pitfalls and best practices. *Environmental Science & Technology*, 57(46), 17671–17689. <https://doi.org/10.1021/acs.est.3c00026>",
            "- Zhu, J.-J., Boehm, A. B., & Ren, Z. J. (2024). Environmental Machine-learning, Baseline Reporting, And Comprehensive Evaluation: The EMBRACE Checklist. *Environmental Science & Technology*, 58(45), 19909–19912. <https://doi.org/10.1021/acs.est.4c09611>",
            "",
        ]
    )

    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"EMBRACE working checklist written to: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
