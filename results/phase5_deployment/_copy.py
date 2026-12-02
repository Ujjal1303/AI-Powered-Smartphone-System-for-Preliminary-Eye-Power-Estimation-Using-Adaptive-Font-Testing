import shutil
from pathlib import Path
import pandas as pd
ROOT=Path.cwd(); P3=ROOT/'results/phase3_full_run1'; P5=ROOT/'results/phase5_deployment'
sel=[('reg','UV2'),('cls','Random_Forest'),('cls','UV2'),('reg','UV1'),('cls','UV1')]
manifest=[]
for task,model in sel:
    for fold in range(1,6):
        src=P3/'models'/f'fold{fold}'/task/f'{model}.joblib'
        dst=P5/'deployment_copy/models'/f'fold{fold}'/task/f'{model}.joblib'
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src,dst)
        manifest.append({'task':task,'model':model,'fold':fold,'src':str(src.relative_to(ROOT)).replace('\\','/'),'dst':str(dst.relative_to(ROOT)).replace('\\','/'),'size':dst.stat().st_size})
        if model=='MLP':
            for ext in ['.keras']:
                k=src.with_suffix(ext); kd=dst.with_suffix(ext)
                if k.exists(): shutil.copy2(k,kd)
pd.DataFrame(manifest).to_csv(P5/'deployment_copy/copy_manifest.csv',index=False)
print(len(manifest))
