import hashlib, json, os, datetime
from pathlib import Path
import pandas as pd
root=Path('results/phase3_full_run1')
rows=[]
for p in sorted(root.rglob('*')):
    if p.is_file():
        h=hashlib.sha256()
        with p.open('rb') as f:
            for b in iter(lambda:f.read(1024*1024), b''): h.update(b)
        rows.append({'path':str(p.relative_to(root)).replace('\\','/'),'size':p.stat().st_size,'mtime':datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec='seconds'),'sha256':h.hexdigest()})
df=pd.DataFrame(rows)
df.to_excel('results/phase4_audit/inventory/audit_file_inventory.xlsx', index=False)
df.to_csv('results/phase4_audit/inventory/audit_file_inventory.csv', index=False)
print(len(df))
