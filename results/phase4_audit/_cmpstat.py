import pandas as pd, numpy as np
from pathlib import Path
P3=Path('results/phase3_full_run1'); P4=Path('results/phase4_audit')
old=pd.read_csv(P3/'tables'/'paired_uv1_vs_uv2.csv')
new=pd.read_csv(P4/'statistical_audit'/'uv1_uv2_statistical_reanalysis.csv')
print('OLD')
print(old.to_string(index=False))
print('NEW')
print(new.to_string(index=False))
