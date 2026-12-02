# Full Dataset Reproducibility Report

- Generated: 2026-11-28T23:55:27
- Random state: 42; myopia cutoff: -0.50 D.
- Data: all 958 raw files from `data/raw/real_participant/{myopia,Normal}`; labels from `data/raw/Blank Quiz (Responses).xlsx` with fallback to `label.xlsx`.
- Leakage control: union-find over parsed participant ID and measurement-group ID; GroupKFold(n_splits=5 or smaller).
- Weighting: exact same-ID duplicate variants 1/n within same PID+eye+measurement hash; inverse measurement-group weight; floor 1e-3.
- Models: regression Ridge/RF/ET/XGB/CatBoost; classification LogReg/RF/XGB; unsupervised PCA+KMeans; semi-supervised self-training LogReg demo.
- Outputs saved under `experiments/full_dataset_v1/` only.
- Existing research artifacts/PRIMARY/Phase 3/HTML v3 were not modified by this experiment script; integrity verified separately against baseline.
