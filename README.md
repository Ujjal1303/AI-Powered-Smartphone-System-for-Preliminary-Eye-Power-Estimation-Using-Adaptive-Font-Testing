# VisionScreen Myopia

Screen-based refractive screening. A browser test measures near (40 cm) and far
(80 cm) visual acuity — accuracy, response time per font size, and minimum
readable font — and ML models estimate the **sphere** value in diopters and
classify **myopia vs. normal**.

> **Scope:** This version screens for **myopia only** (sphere ≤ −0.50 D).
> Hyperopia detection requires data collection and is future work — the data
> contains no hyperopia rows.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt

.\.venv\Scripts\python.exe src\preprocess.py
.\.venv\Scripts\python.exe src\train_models.py
.\.venv\Scripts\python.exe src\visualise_results.py
.\.venv\Scripts\python.exe src\uv_model.py            # UV model, grouped evaluation
```

Full pipeline, in order:

| # | Script | Purpose |
|---|--------|---------|
| 1 | `src/build_real_dataset.py` | `label.xlsx` + raw per-eye CSVs → one row per eye |
| 2 | `src/load_real_data.py` | feature engineering, label assignment |
| 3 | `src/ctgan_generator.py` | optional CTGAN synthetic data (not used by default) |
| 4 | `src/preprocess.py` | split, `StandardScaler`, `LabelEncoder` |
| 5 | `src/train_models.py` | trains all models, writes `results/` + `models/` |
| 6 | `src/visualise_results.py` | writes `figures/` |
| 7 | `src/uv_model.py` | UV hybrid model: grouped eval vs baselines, `models/uv_model.pkl` |
| 8 | `src/convert_tflite.py` | optional Keras → TFLite for mobile |

## Data

| Stage | File | Rows |
|-------|------|------|
| Raw | `data/raw/real_participants.csv` | 311 |
| After feature engineering | `data/real_participants_processed.csv` | 300 |
| After NaN drop (modeling set) | — | 291 (148 participants) |
| Train / test (`real_only`) | `data/preprocessed_splits.pkl` | 232 / 59 |

- **Labels:** `myopia` (206) vs `normal` (94) on the 300-row processed file;
  197 / 94 on the 291-row modeling set. **No hyperopia rows exist.**
- **Features:** 11 — near/far accuracy, response time, minimum font, the
  response-time-vs-font-size `latency_slope` for each distance, plus
  age-derived `A_max` (Hofstetter) and `cs_factor`.
- **Target:** `sphere` (diopters), per eye.
- **Per-eye sphere:** `load_real_data.py` keeps the per-eye `sphere` column
  built by `build_real_dataset.py`. An earlier bug overwrote it with
  `sphere_od`, corrupting the left-eye target on rows where the eyes differ;
  this is fixed and all results here were regenerated afterwards.
- **Two eyes per participant:** 300 rows come from 156 people. The UV model
  splits by participant (`GroupKFold` / `GroupShuffleSplit`) so both eyes of a
  person never straddle train and test.

## Configuration

`config/config.yaml` selects the run mode:

| `train_on_real` | `combine_real_and_synthetic` | Result |
|---|---|---|
| `true` **(default)** | `true` | `real_only` — 80/20 split of real data |
| `false` | `true` | `combined` — train synthetic, test real |
| `false` | `false` | `synthetic_only` — 80/20 split of synthetic |

## Results — baselines (`real_only`, N=59 test)

**Sphere regression**

| Model | MAE (D) | R² | 5-fold CV MAE |
|---|---|---|---|
| Linear Regression | 0.669 | 0.688 | – |
| Random Forest | 0.275 | 0.818 | 0.273 ± 0.127 |
| **XGBoost** | **0.258** | 0.794 | 0.253 ± 0.162 |
| Neural Network | 0.432 | 0.757 | – |

**Classification** — XGBoost, 9 of 11 features, isotonic-calibrated, decision
threshold 0.490 selected on training out-of-fold predictions:

| Metric | Value |
|---|---|
| Accuracy | 0.983 |
| F1 (weighted) | 0.983 |

Confusion matrix — 39 myopia→myopia, 1 myopia→normal, 0 normal→myopia,
19 normal→normal.

**Uncertainty** — 90% prediction-interval coverage 96.6%; 23.7% of test
predictions exceed the 1.5 D referral threshold.

## Results — UV Model (grouped, 5 repeats, held-out participants)

`python src/uv_model.py --show-leak` trains 3 view experts (near / far / full)
× 3 learners (Ridge / ExtraTrees / XGBoost), blends the 9 out-of-fold
estimates with a non-negative fusion, and adds a myopia probability head, a
90% split-conformal interval, and a referral flag. Every split is by
participant.

| Model | MAE (D) | R² | Accuracy | AUC |
|---|---|---|---|---|
| Random Forest | 0.235 | 0.866 | 0.964 | 0.979 |
| XGBoost | 0.238 | 0.827 | 0.953 | 0.974 |
| **UV Model** | 0.293 | 0.848 | 0.953 | 0.976 |
| Ridge | 0.645 | 0.697 | 0.895 | 0.957 |

- **UV 90% interval coverage: 94.2%** (target 90%) — the interval actually
  means what it says.
- **UV referral rate: 17.8%** of held-out cases.
- Row-level split inflation check: XGBoost MAE 0.252 row-level vs 0.238
  grouped — the baseline scores are not obviously leaked, but participant
  grouping remains the safe default.

**What UV does well:** classification matches the tree models, and the 90%
interval is calibrated.

**Where it loses:** sphere MAE is ~0.055 D worse than the best tree model.

**Why keep it:** calibrated intervals and an explicit referral rule that the
point-estimate models lack. UV sits **alongside** XGBoost — XGBoost for raw
accuracy, UV when you need uncertainty.

**Caveat:** UV hyperparameters were tuned on the same few splits, so its
numbers are slightly optimistic if anything.

## Reading the numbers

- **N = 59 is small** (291 rows, 148 participants overall). One test sample ≈
  1.7pp.
- **Two classes, not three.** The 3-class and hyperopia paths are unexercised
  on real data.
- **Single split, single seed** (`random_state=42`) for the baseline table;
  the UV table is 5 repeats with different held-out participants.
- **The age-stratified table has one row** — all test participants are 19–28.
- **The NN is unseeded** and varies MAE 0.40–0.56 across runs.

## Outputs

- `results/` — `results_summary.csv`, `uv_model_results.csv`,
  `best_model_confusion_matrix.csv`, `shap_feature_importance.csv`,
  `uncertainty_predictions.csv`, `age_stratified_results.csv`,
  `nn_training_history.csv`
- `models/` — fitted artifacts (`*.pkl`, `nn_hyperopia.keras`,
  `uv_model.pkl`)
- `figures/` — all 10 figures

## Future work

- Collect hyperopic participants (sphere ≥ +0.50 D).
- Retrain the UV Model on three classes — the label head already supports it
  with small changes.
- Validate the near-side features, currently untested on real data.

## Documentation

- `PREPROCESSING.md` — the full data pipeline, step by step
- `docs/METRICS.md` — metric definitions
- `docs/ACCURACY_IMPROVEMENT_REPORT.md` — experiment log. **Note:** its 67%→91%
  table is `combined`-mode history and does not match the shipped
  `real_only` config; the report's opening section explains the difference.
