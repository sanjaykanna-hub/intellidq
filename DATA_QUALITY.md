# IntelliDQ — Data Quality Engine Methodology

> **Version**: 0.1.0
> **Status**: This document describes the actual implemented methodology.

---

## 1. Overview

The IntelliDQ Data Quality Engine evaluates datasets across **7 quality dimensions**. Each dimension is scored independently (0–100), and the results are combined into the **IntelliDQ Quality Score** using configurable weights.

**Important**: The IntelliDQ Quality Score is an internal proprietary metric. It is not claimed to be an industry standard. The formula, weights, and methodology are documented here for transparency and reproducibility.

---

## 2. Quality Dimensions

### 2.1 Completeness (Default Weight: 0.25)

Measures the proportion of data that is present (non-null, non-empty).

**Metrics calculated**:
- Per-column null rate: `null_count / total_rows`
- Per-column empty string rate (for string columns): `empty_string_count / total_rows`
- Dataset-level missingness: `total_missing_cells / (rows × columns)`
- Missing pattern analysis: MCAR/MAR/MNAR indicators (descriptive only)

**Score formula**:
```
column_completeness = 1 - (null_pct + empty_pct)
dataset_completeness = mean(column_completeness for all columns)
completeness_score = dataset_completeness × 100
```

**Issue thresholds**:
- `null_pct > 0.50` → CRITICAL
- `null_pct > 0.20` → HIGH
- `null_pct > 0.05` → MEDIUM
- `null_pct > 0.01` → LOW

---

### 2.2 Validity (Default Weight: 0.20)

Measures whether values conform to expected formats, types, and ranges.

**Checks performed**:
- **Type validity**: Values in a column match the inferred/declared type
  - Numerical columns: are all values parseable as numbers?
  - Date columns: are all values parseable as dates?
- **Range validity**: Numerical values within expected bounds (based on statistical analysis: values beyond 5 standard deviations are flagged)
- **Pattern validity**: Email, phone, postal code patterns (if column name suggests it)
- **Categorical validity**: Values in allowed set (if cardinality is low enough to infer enumerated type)
- **Negative value flags**: Columns named `age`, `count`, `quantity`, `price` with negative values

**Score formula**:
```
column_validity = 1 - (invalid_value_count / total_non_null)
dataset_validity = weighted_mean(column_validity, weight=non_null_count)
validity_score = dataset_validity × 100
```

---

### 2.3 Consistency (Default Weight: 0.15)

Measures internal consistency across rows and columns.

**Checks performed**:
- **Label consistency**: Categorical values with same meaning but different formatting
  - Example: `"New York"`, `"new york"`, `"NEW YORK"` → inconsistent
- **Cross-column conflicts**: Logical relationship violations
  - Example: `end_date < start_date`
  - Example: `age = 5` but `employment_status = "employed"`
- **Unit inconsistency**: Mix of units in numeric columns (detected via outlier analysis)

**Score formula**:
```
consistency_score = 100 × (1 - inconsistency_rate)
```

---

### 2.4 Uniqueness (Default Weight: 0.15)

Measures the absence of unintended duplicates.

**Checks performed**:
- **Exact duplicate rows**: Rows where all columns are identical
- **Key column duplicates**: If an identifier column exists, duplicate key values
- **Near-duplicate detection**: Rows that differ only in whitespace/case

**Score formula**:
```
duplicate_rate = duplicate_row_count / total_rows
uniqueness_score = (1 - duplicate_rate) × 100
```

---

### 2.5 Freshness (Default Weight: 0.10)

Measures whether the data is up-to-date.

**Note**: Freshness requires metadata about expected update frequency. Without it, freshness is estimated from the upload timestamp.

**Score formula**:
```
If expected_update_frequency is known:
  delay = now - last_update
  freshness_score = max(0, 100 - (delay / expected_frequency) × 100)
Else:
  freshness_score = 100  # Cannot assess, assume fresh
```

---

### 2.6 Distribution Health (Default Weight: 0.10)

Measures whether the statistical distribution of columns is as expected.

**Checks performed**:
- **Skewness**: Extreme skewness (|skewness| > 2) in numerical columns
- **Kurtosis**: Extreme kurtosis indicating outlier concentration
- **Constant columns**: Zero variance
- **Near-constant columns**: >95% same value
- **High cardinality**: Categorical columns with unique_pct > 0.95 (potential identifier leakage)
- **Distribution shift**: Compared to reference version (when available)

**Score formula**:
```
distribution_health_score = 100 × (1 - weighted_issue_rate)
```

---

### 2.7 ML Readiness (Default Weight: 0.05)

Assesses whether the dataset is suitable for training machine learning models.

**Checks performed**:
- Missing values in target/feature columns (critical for ML)
- High duplicate rate (can inflate training metrics)
- Class imbalance (for classification: minority class < 5% → critical)
- High cardinality features without encoding
- Zero-variance features (useless for ML)
- Potential data leakage indicators (feature names containing "target", "label", "output")
- Distribution shift vs. reference (training/production skew)

**Score formula**:
```
ml_readiness_score = 100 × (1 - weighted_ml_issue_severity)
```

---

## 3. IntelliDQ Quality Score

```
Quality Score = Σ(dimension_score_i × weight_i) / Σ(weight_i)
```

**Default weights**:
```
Completeness       : 0.25
Validity           : 0.20
Consistency        : 0.15
Uniqueness         : 0.15
Freshness          : 0.10
Distribution Health: 0.10
ML Readiness       : 0.05
Total              : 1.00
```

**Score interpretation**:
```
≥ 90  → EXCELLENT  — Dataset is highly reliable
80–89 → GOOD       — Minor issues, generally usable
60–79 → WARNING    — Significant issues, review before ML use
40–59 → POOR       — Major issues, repair recommended
< 40  → CRITICAL   — Dataset is unreliable, do not use without repair
```

**Important**: This scoring system is designed to be **transparent and reproducible**. Given the same dataset and weights, the score will always be the same. Weights are stored alongside results so scores remain interpretable over time.

---

## 4. Anomaly Detection

See ML_METHODS.md for the anomaly detection methodology.

---

## 5. Drift Detection

### 5.1 Numerical Drift — Kolmogorov-Smirnov Test

The two-sample KS test compares the empirical cumulative distribution functions of a column in the reference and current datasets.

- **Statistic**: KS statistic D (0–1, higher = more drift)
- **p-value**: Probability of observing this drift by chance
- **Threshold**: p-value < 0.05 → drift detected

### 5.2 Categorical Drift — Population Stability Index (PSI)

PSI measures the shift in the distribution of a categorical variable:

```
PSI = Σ (actual_pct - expected_pct) × ln(actual_pct / expected_pct)
```

**PSI interpretation**:
```
< 0.10 → Negligible drift
0.10–0.25 → Moderate drift — monitor
> 0.25 → Significant drift — investigate
```

### 5.3 Jensen-Shannon Divergence

Used for numerical distributions where KS assumptions may not hold. JSD is symmetric and bounded (0–1).

### 5.4 Schema Drift

Detected by comparing column lists and types between versions:
- Added columns
- Removed columns
- Type changes
- Nullable changes

---

## 6. Limitations

1. The quality score is relative to the dataset itself and any reference versions. It does not guarantee that a high-scoring dataset will produce good ML models.
2. Freshness assessment requires metadata about expected update frequency. Without it, freshness defaults to 100.
3. Consistency checks for cross-column relationships use heuristic rules based on column names. They cannot detect all logical inconsistencies.
4. Anomaly detection flags statistical outliers — anomalies are not automatically incorrect data.
5. ML readiness does not account for the specific model or task requirements.

---

*Last updated: 2026-08-19*
