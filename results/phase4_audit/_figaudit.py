import json, datetime, os, hashlib
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path.cwd(); P3=ROOT/'results/phase3_full_run1'; P4=ROOT/'results/phase4_audit'
# figure audit
figs=sorted((P3/'figures').glob('*'))
rows=[]
for p in figs:
    row={'figure':p.name,'path':str(p.relative_to(ROOT)).replace('\\','/'),'size':p.stat().st_size,'ext':p.suffix.lower()}
    if p.suffix.lower()=='.png':
        try:
            import matplotlib.image as mpimg
            img=mpimg.imread(p)
            row['height_px']=img.shape[0]; row['width_px']=img.shape[1]
            row['dpi_equiv_w_at_10in']=round(img.shape[1]/10,1)
        except Exception as e:
            row['read_error']=str(e)
    rows.append(row)
df=pd.DataFrame(rows)
df.to_csv(P4/'figure_audit'/'figure_file_audit.csv',index=False)
df.to_excel(P4/'figure_audit'/'figure_quality_checklist.xlsx',index=False)
print(len(df))
