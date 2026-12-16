# EMBRACE Working Checklist

Source: EMBRACE Checklist Version 1.0 (September 2024), Instructions updated October 2024, and the official GitHub repository. The official PDFs in `references/EMBRACE/Checklist and Instructions/` are authoritative. This Markdown file is a working transcription for project execution and must not replace the official form.

Official citations:

- Zhu, J.-J., Yang, M., & Ren, Z. J. (2023). Machine learning in environmental research: common pitfalls and best practices. *Environmental Science & Technology*, 57(46), 17671–17689. <https://doi.org/10.1021/acs.est.3c00026>
- Zhu, J.-J., Boehm, A. B., & Ren, Z. J. (2024). Environmental Machine-learning, Baseline Reporting, And Comprehensive Evaluation: The EMBRACE Checklist. *Environmental Science & Technology*, 58(45), 19909–19912. <https://doi.org/10.1021/acs.est.4c09611>

## Official Terms and Thresholds

- **Data size**: number of data units, e.g. sample size × variable size when there are no missing values.
- **Sample size**: number of samples or observations.
- **Variable size**: number of initial variables.
- **Feature size**: number of predictors used for a model.
- **SFR**: sample size / feature size.
- **TT**: training–testing split.
- **TVT**: (pre-)training–validation–testing split.
- **CVT**: cross-validation–testing split.
- **Testing ratio**: testing sample size / all sample size; a range of **0.1–0.4** is recommended.
- **SFR guidance**: minimum **10** for classification and **100** recommended for regression.
- **HPO guidance**: tune at least two hyperparameters with at least three options each where HPO is used.
- **Data leakage**: information from unavailable or unseen data enters training and produces biased results.

## Project Overview

- Project Title:
- Contributing Authors:
- Date Completed by:
- Contact Email:
- DOI (if published):
- Domain Category or Specify:
- Learning Type: Regression / Classification / Regression + Classification
- Prediction Type: Deterministic / Probabilistic / Deterministic + Probabilistic
- Other Information:

## I. Problem Formulation

- Project Objective(s):
- Feasibility Assessment:
  - [ ] Data Availability
  - [ ] Model Accessibility
  - [ ] Computation Resources
  - [ ] Knowledge Preparation
  - [ ] Time Availability
  - [ ] Financial Availability
  - [ ] Risk Tolerance
- Levels and evidence:

## II. Data Collection

- Data Sources: Time-series Monitoring / Field Campaigns / Government Database / Scientific Literature / Laboratory Experiments / Simulation Outputs / Others
- Source Types: Ordinary / Time-series / Literature-based / Others
- Data Types: Continuous Numerical / Categorical / Textual / Visual / Graphical / Auditory / Others
- Data Ethics:
  - [ ] No special ethical considerations are required, or necessary requirements were followed
  - [ ] No special permissions are required, or necessary permissions were obtained
  - [ ] Appropriate credit(s) were provided to data source(s)
- Data Availability: PURL/DOI publicly available / available as requested
- Raw Data Quantity:
  - Raw Sample Size:
  - Raw Variable Size:
  - Raw Total Data Volume:
  - Raw Sample-Variable Ratio:
- Raw Data Quality:
  - Internal QA/QC before retrieval: Yes / No
  - Peer-reviewed or similar process: Yes / No

## III. Data Preprocessing

### Data Cleaning

- [ ] Abnormal Data Management
- [ ] Statistical Outlier Management
- [ ] Technical Outlier Management
- [ ] Data Correction due to Technical Limitations
- [ ] Others / Specify

### Data Enrichment

- [ ] Missing Data Management
- [ ] Data Augmentation
- [ ] Data Aggregation
- [ ] Data Balancing
- Upper sample ratio among groups:
- Others / Specify:

### Feature Engineering

- [ ] Initial Variable(s) Exclusion
- [ ] Feature Importance Analysis
- [ ] Feature Extraction
- [ ] Categorical Feature Transformation
- [ ] Dummy Feature Removal
- [ ] Ordinal Encoding; encoded variables:
- [ ] Feature Selection
- [ ] Feature Scaling for X
- [ ] Feature Scaling for Y
- [ ] Circular Feature Scaling
- [ ] Ordinary Mathematical Transformation(s)
- [ ] Time-Dependent Feature Transformation(s)
- [ ] Spatial Feature Transformation(s)
- [ ] Others / Specify
- Sparse dataset? Yes / No
- Preprocessed to increase information density? Yes / No
- Normality Test before/after transformation:
- Others / Specify:

### Data Splitting

- Framework: Training–Testing (TT) / (Pre-)Training–Validation–Testing (TVT) / Cross-Validation–Testing (CVT)
- Splitting Method: Simple Random / Grouped Random / Simple Block / Sub-Group R/B
- [ ] Ensured training dataset covered most possible scenarios (e.g. different seasons)
- Final Data Quantity:
  - Testing Ratio:
  - Preprocessed Sample Size:
  - Preprocessed Feature Size:
  - Sample-Feature Ratio:
  - Training SFR:

## IV. Methods Selection and Model Initialization

- [ ] Selected supervised learning methods to be tested based on case needs
- Methods Studied: N ML and M Statistical; N = ___; M = ___
- ML Family: Tree-based / Neural Network / Others
- ML Type: Shallow ML / Deep ML
- Final Optimal Method(s):
- Model Uncertainty:
  - [ ] Examined Random Seeds
  - [ ] Replicated Modeling Process
  - [ ] Assessed probabilistic prediction results
  - [ ] Others / Specify

## V. Model Evaluation and Model Optimization

### Model Evaluation

- [ ] Set a goal model performance before evaluation
- Evaluation Metrics:
- [ ] Studied under-fitting issue
- [ ] Studied over-fitting issue
- [ ] Final evaluation was based on testing data
- [ ] Weighted metrics were used for imbalanced data
- [ ] ML significantly outperformed statistical models
- [ ] Statistical models performed similarly or better than ML models

### Hyperparameter Optimization

- HPO Method: No HPO / Trial-and-Error or Experience / Grid or Random Search / Metaheuristics / Other
- Number of methods tuned by HPO:
- Number of hyperparameters searched:
- Number of values in each hyperparameter:
- Continuous Search / Discrete Search; specify:

### CV Method

- No CV / k-fold CV / Leave-one-out CV / Stratified CV / Pre-defined or other CV
- Specify:

## VI. Model Explanation

### Model Interpretability

- [ ] Reported model interpretability as an intrinsic property
- [ ] Described tradeoff between interpretability and complexity
- [ ] Explained limitations of low model interpretability
- [ ] Compared methods with different interpretabilities

### Model Explainability

- [ ] Reported explanation method(s) used for feature importance/attribution
- Explanation method(s):
- [ ] Reminded that high accuracy might not imply a trustable explanation
- [ ] Described application of explanation on the optimal model
- [ ] Reflected that explanations cannot cover all mechanisms and might be incorrect

### Causality

- [ ] Reflected that higher accuracy does not imply logical causal relationships
- [ ] Reported that explanation results do not indicate causality
- [ ] Described alignment of explanations with environmental domain knowledge
- [ ] Identified illogical or counterintuitive parts based on domain knowledge
- [ ] Described study of those illogical or counterintuitive parts

## VII. Data Leakage Management

### General / Data Source

- [ ] Verified no response-variable Y leakage
- [ ] Verified no future-to-current leakage
- [ ] Verified no current-to-current leakage
- [ ] Confirmed no overlapped data between training and testing
- Data splitting method for literature-source data:

### Data Enrichment

- [ ] Verified missing-data replacement used only the seen dataset (N/A / Yes / No)
- [ ] Verified missing-data interpolation used neighbor data in the same subset (N/A / Yes / No)
- [ ] Verified model-based imputation used only seen data (N/A / Yes / No)

### Feature Engineering

- [ ] Confirmed feature engineering used only the seen dataset (N/A / Yes / No)
- [ ] Confirmed feature scaling used only the seen dataset (N/A / Yes / No)
- [ ] Confirmed data-splitting method for time-dependent data:

### CV Loop

- [ ] Verified missing-data replacement used only seen data in each split (N/A / Yes / No)
- [ ] Verified missing-data interpolation used neighbor data in each split (N/A / Yes / No)
- [ ] Verified feature engineering used only seen data in each split (N/A / Yes / No)
- [ ] Verified feature scaling used only seen data in each split (N/A / Yes / No)
- Data splitting method for literature-source data in CV loop:
- Data splitting method for time-dependent data in CV loop:
- Others / Self-specify:

## VIII. Additional Items

- PURL or DOI publicly available. Data:
- Email or URL available to request. Data:
- Code:
- Self-specified Item:

## Official Wastewater-Relevant Examples in the Repository

- **Z Liu et al. (2025)**, *An artificial intelligence modeling framework based on microbial community structure prediction enhances the pollutant removal efficiency of the algae-bacteria granular sludge system*, *Journal of Environmental Management*. <https://doi.org/10.1016/j.jenvman.2025.126648>
- **J Lei et al. (2026)**, *Predicting aerobic granular sludge structural instability: An intelligent early-warning framework integrating convolutional neural network and fluorescence fingerprint features*, *Journal of Environmental Management*. <https://doi.org/10.1016/j.jenvman.2026.129115>
- **Y Yan et al. (2026)**, *Beyond Site-Specificity: Machine Learning Uncovers N2O Emission Patterns across Biological Nitrogen Removal Processes*, *Environmental Science & Technology*. <https://doi.org/10.1021/acs.est.6c07399>
