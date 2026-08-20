# IntelliDQ — ML Methods Documentation

> **Version**: 0.1.0
> **Important**: All ML results in IntelliDQ are computed from real data. No results are hardcoded or fabricated.

---

## 1. Anomaly Detection

### 1.1 Algorithm Selection Strategy

IntelliDQ does not blindly apply all anomaly detection algorithms. The algorithm is selected based on dataset characteristics:

| Condition | Selected Algorithm | Reason |
|---|---|---|
| `n_samples < 500` | Local Outlier Factor | LOF works well on small datasets; Isolation Forest needs sufficient samples |
| `n_samples >= 500, n_features <= 20` | Isolation Forest | Default — robust, scalable, handles high-dimensional data |
| `n_samples >= 500, n_features > 20` | Isolation Forest | Still preferred; LOF degrades with high dimensionality |
| Dense cluster structure detected | DBSCAN | When LOF or IF produces noisy results on clustered data |

The selected algorithm, its parameters, and the selection reason are stored with every anomaly result.

---

### 1.2 Isolation Forest

**Purpose**: Detect global anomalies in multivariate data by exploiting the fact that anomalies are few and different — they are isolated quickly in a random tree.

**Input**: Numerical columns only (categorical columns are excluded)

**Output**:
- Anomaly score per row (−1 = anomaly, 1 = normal by scikit-learn convention)
- `anomaly_score`: continuous score (lower = more anomalous)

**Parameters**:
```python
IsolationForest(
    n_estimators=100,
    contamination='auto',  # estimated from data
    random_state=42        # stored for reproducibility
)
```

**Assumptions**:
- Works best with numerical features
- Assumes anomalies are a small minority (<10%)
- Does not require labeled data

**Limitations**:
- Can struggle with local anomalies in dense regions
- Sensitive to the contamination parameter

**Evaluation**: Since anomaly detection is unsupervised, ground truth is unavailable. Results are evaluated qualitatively: anomaly rate, distribution of scores, manual inspection of flagged rows.

---

### 1.3 Local Outlier Factor (LOF)

**Purpose**: Detect local density anomalies. A point is anomalous if its local density is significantly lower than its neighbors.

**Input**: Numerical columns only

**Output**: LOF score per row (scores > 1 indicate anomalies)

**Parameters**:
```python
LocalOutlierFactor(
    n_neighbors=20,
    contamination='auto',
    novelty=False
)
```

**Assumptions**:
- Effective for clustered data where global methods fail
- Requires a meaningful notion of "neighborhood"

**Limitations**:
- Computationally expensive on large datasets (O(n²))
- Degrades in very high dimensions

---

### 1.4 DBSCAN

**Purpose**: Density-based clustering. Points not belonging to any cluster are labeled as anomalies (noise points).

**Input**: Numerical columns only

**Parameters**: Epsilon (neighborhood radius) estimated using k-nearest neighbor distance analysis. Min_samples estimated from dataset size.

**Limitations**:
- Sensitive to epsilon and min_samples
- Does not provide a continuous anomaly score
- Results are binary: anomaly or not

---

### 1.5 Important Note on Anomaly Interpretation

**An anomaly is not automatically an error.** An anomalous row may represent:
- A genuine data entry error
- A legitimate rare event
- A high-value outlier
- A data pipeline artifact

The UI explicitly communicates this distinction. Users should investigate flagged rows before taking corrective action.

---

## 2. ML Impact Analyzer

### 2.1 Purpose

Compare the predictive performance of ML models trained on:
- A **clean** (reference) dataset version
- A **problematic** (current) dataset version

This estimates the downstream impact of data quality issues on model performance.

### 2.2 Supported Problems and Models

**Classification**:
- `logistic_regression`: LogisticRegression (max_iter=1000)
- `random_forest`: RandomForestClassifier (n_estimators=100)
- `gradient_boosting`: GradientBoostingClassifier (n_estimators=100)

**Regression**:
- `linear_regression`: LinearRegression
- `random_forest`: RandomForestRegressor (n_estimators=100)
- `gradient_boosting`: GradientBoostingRegressor (n_estimators=100)

### 2.3 Evaluation Protocol

```
Dataset version
      │
      ▼
Drop rows where target is null
      │
      ▼
Encode categorical features (OrdinalEncoder)
      │
      ▼
Impute missing values (median for numerical, mode for categorical)
      │
      ▼
Train/test split (configurable, default 80/20, stratified for classification)
      │
      ▼
Train model
      │
      ▼
Evaluate on test set
      │
      ▼
Store: metrics, parameters, seed, dataset version
```

### 2.4 Classification Metrics

- Accuracy: `correct_predictions / total_predictions`
- Precision (macro): mean per-class precision
- Recall (macro): mean per-class recall
- F1 (macro): harmonic mean of precision and recall
- ROC-AUC (if binary): area under ROC curve

### 2.5 Regression Metrics

- MAE: Mean Absolute Error
- MSE: Mean Squared Error
- RMSE: √MSE
- R²: coefficient of determination

### 2.6 Degradation Calculation

```
degradation_pct = ((clean_metric - problematic_metric) / clean_metric) × 100
```

**Important disclaimer**: This comparison estimates the impact of data quality differences, but does not prove causality. Other factors (model hyperparameters, random seed, sample differences) may contribute to metric differences. The random seed is fixed to maximize reproducibility.

### 2.7 Reproducibility

Every ML experiment stores:
- `model_type`
- `model_parameters` (complete hyperparameter dict)
- `random_seed` (default 42)
- `test_size`
- `dataset_version_id`
- `metrics` (all computed metrics)
- `created_at`

Given the same dataset version and parameters, the result is reproducible.

---

## 3. Quality Forecasting

### 3.1 Purpose

Predict future quality score degradation based on historical quality trends.

### 3.2 Method

**Initial implementation**: Linear trend extrapolation using `scipy.stats.linregress`.

If ≥ 5 historical data points exist:
- Fit a linear trend to the quality score time series
- Extrapolate for the next N periods (default: 4 periods)
- Report the confidence interval from the regression

**Upgrade path**: When ≥ 20 historical points are available, an ARIMA model (via `statsmodels`) can be fitted for more accurate forecasting.

### 3.3 Risk Classification

Based on the forecast:
```
Forecast score ≥ 80 → LOW risk
Forecast score 60–79 → MEDIUM risk
Forecast score 40–59 → HIGH risk
Forecast score < 40 → CRITICAL risk
```

**Important**: Forecasts are labeled as predictions, not facts. Confidence intervals are shown. Users should treat forecasts as directional signals, not guaranteed outcomes.

---

## 4. What-If Simulation

### 4.1 Purpose

Simulate controlled dataset degradation to answer: "What would happen to my data quality if [X] occurred?"

### 4.2 Simulation Strategy

The simulator creates a **copy** of the dataset in memory. It NEVER modifies the original file or database record.

**Available degradation parameters**:

| Parameter | Effect |
|---|---|
| `missing_value_pct` | Randomly set this fraction of values to null (uniform across columns) |
| `outlier_pct` | Replace this fraction of numerical values with extreme outliers (mean ± 5σ) |
| `duplicate_pct` | Duplicate this fraction of rows |
| `drift_magnitude` | Add Gaussian noise scaled by magnitude to numerical columns |
| `category_corruption_pct` | Replace categorical values with random values from the same column's vocabulary |

### 4.3 Quality Re-evaluation

After applying degradation, the full quality engine runs on the modified dataset. This gives a simulated quality score that can be compared to the original.

### 4.4 ML Impact Simulation

If an ML experiment was previously run on the clean dataset, the simulator can train the same model on the degraded dataset and compare performance.

---

*Last updated: 2026-08-19*
