# Recommended Data Schema

Use these tables as a contract, not as a requirement to reshape source files unnecessarily. If the source is a single wide table, document how each field maps to this schema.

## `samples.csv`

| Column | Required | Meaning |
|---|---|---|
| `sample_id` | Yes | Stable unique identifier used for every join |
| `sample_time` | Recommended | Sampling timestamp with timezone if available |
| `plant_id` | Recommended | Treatment plant identifier |
| `reactor_id` | Recommended | Reactor/train/zone identifier |
| `phase` | Optional | Operational phase or experimental period |
| `treatment` | Optional | Process configuration or intervention |
| `depth` | Optional | Sampling depth or profile position |
| `replicate` | Recommended | Biological/technical replicate label |
| `control_flag` | Recommended | Sample, blank, negative control, standard, etc. |
| `batch_id` | Optional | Batch, campaign, or sequencing run |

## `process_measurements.csv` (long format preferred)

| Column | Required | Meaning |
|---|---|---|
| `sample_id` | Yes | Join key |
| `variable` | Yes | Parameter name, e.g. `SVI`, `SV30`, `MLSS`, `TSS`, `COD`, `NH4_N`, `DO`, `pH`, `temperature`, `flow`, `SRT`, `HRT`, `sludge_blanket_height` |
| `value` | Yes | Numeric or categorical value |
| `unit` | Yes | Explicit unit |
| `method` | Optional | Analytical or sensor method |
| `detection_limit` | Optional | Reporting limit or method detection limit |
| `censored_flag` | Optional | Below/above detection limit |
| `qc_flag` | Recommended | Valid, suspect, failed, maintenance, imputed |
| `source` | Optional | Lab, SCADA, manual reading, literature |

Keep units consistent within a variable. If unit conversion is performed, preserve the original value and unit alongside the converted field.

## `microbial_abundance_long.csv`

| Column | Required | Meaning |
|---|---|---|
| `sample_id` | Yes | Join key |
| `taxon_id` | Yes | Stable ASV/OTU/taxon identifier |
| `count` | Recommended | Raw count if available |
| `abundance` | Optional | Relative abundance, percentage, or normalized value |
| `abundance_unit` | Recommended | `count`, `proportion`, `percent`, `CLR`, etc. |

Do not mix raw counts and relative abundances in the same column without an explicit unit field.

## `microbial_abundance_wide.csv`

- First column: `sample_id`.
- Remaining columns: taxa/ASVs/OTUs.
- Record whether the matrix is counts, proportions, percentages, rarefied counts, or transformed values in the data dictionary.
- Preserve zeros. Document zero-handling before CLR/ILR or distance-based analysis.

## `taxonomy.csv`

| Column | Required | Meaning |
|---|---|---|
| `taxon_id` | Yes | Matches abundance table |
| `kingdom` | Optional | Kingdom/domain |
| `phylum` | Optional | Phylum |
| `class` | Optional | Class |
| `order` | Optional | Order |
| `family` | Optional | Family |
| `genus` | Optional | Genus |
| `species` | Optional | Species or lowest rank |
| `confidence` | Optional | Taxonomic assignment confidence |
| `reference_database` | Recommended | Database and version used for assignment |

Keep unclassified and ambiguous assignments. Record taxonomy harmonization and rank aggregation rules.

## `targets.csv`

| Column | Required | Meaning |
|---|---|---|
| `sample_id` | Yes | Join key |
| `target` | Yes | Target name |
| `value` | Yes | Target value or class label |
| `unit` | Yes | Unit or class definition |
| `prediction_time` | Recommended | Time at which the target is considered known |
| `horizon` | Recommended | Forecast horizon or measurement window |

Use separate target rows when a project has multiple targets. Do not silently combine targets with different units or sampling windows.

## Join and Validation Rules

1. Validate that `sample_id` values are unique in `samples.csv` or deliberately repeated for a documented reason.
2. Join process, microbial, taxonomy, and target tables by `sample_id` and report unmatched rows on both sides.
3. If process and microbial timestamps differ, define a documented time-window rule and produce both matched and unmatched counts.
4. Preserve a data dictionary with variable names, units, allowed ranges, missing codes, and detection limits.
5. Compute a SHA-256 hash of each input file before analysis and record it in `reproducibility/`.

## Default Column-Detection Hints for Scripts

The helper scripts recognize common names but never hide unrecognized columns:

- Time: names containing `time`, `date`, `timestamp`, `datetime`, `日期`, `时间`.
- Targets: names containing `target`, `effluent`, `tss`, `cod`, `svi`, `sv30`, `zsv`, `blanket`, `bulking`, `removal`, `stability`, `n2o`, `ch4`, `nh4`, `no3`, `tp`, `tn`.
- Microbial abundance: names containing `asv`, `otu`, `taxon`, `genus`, `family`, `phylum`, `class`, `order`, `species`, `microb`, `bacter`; explicit `--abundance-prefix` or `--count-prefix` overrides auto-detection.
- Groups: explicit `--group-col`; otherwise inspect reactor, plant, batch, phase, treatment, depth, replicate.
