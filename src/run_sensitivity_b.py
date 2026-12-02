
import os, sys
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
sys.path.insert(0,'src')
from train_models_v3 import run_analysis, add_figures, ensure_dirs, set_style, check_hybrid_leakage_and_constants, save_table, write_summary
import numpy as np, tensorflow as tf, pandas as pd
from pathlib import Path

ensure_dirs(); set_style()
np.random.seed(42); tf.keras.utils.set_random_seed(42)
os.environ['PYTHONHASHSEED']='42'
catboost_ok, defaults = check_hybrid_leakage_and_constants()
res=run_analysis('SENSITIVITY_B','data/processed/eye_level_dataset_sensitivity_B.csv','participant_id',sensitivity=False)
# relabel as sensitivity B
res['name']='SENSITIVITY_B'
add_figures(res,'sensitivity_b')
# save metrics table
res['cv_df'].to_csv('results/tables/sensitivity_b_metrics_cv_holdout.csv', index=False)
res['cv_df'].to_latex('results/tables/sensitivity_b_metrics_cv_holdout.tex', index=False)
# write note
Path('results/tables/sensitivity_B_note.md').write_text(
    '# Sensitivity B\n\n'
    'Variant B: for the 32 IDs present in both folders with different content, kept only files in the folder matching Excel diagnosis. '
    'IDs 90-110 are normal, 156-160 are myopia, 218 normal, 242 myopia, 313-315 myopia, 353 normal per Excel. '
    'This analysis **assumes the Excel-matching folder is correct** and is labeled sensitivity only. '
    'Same leakage-safe grouped protocol, same folds/metrics/preprocessing/models as PRIMARY.\n', encoding='utf-8')
print('DONE_SENS_B')
