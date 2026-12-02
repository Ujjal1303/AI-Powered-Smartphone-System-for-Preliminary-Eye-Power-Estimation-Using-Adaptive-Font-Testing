from pathlib import Path
import sys, pkgutil, importlib.metadata as md
ROOT=Path.cwd(); P5=ROOT/'results/phase5_deployment'
pkgs=['numpy','pandas','scikit-learn','scipy','joblib','xgboost','catboost','tensorflow','keras','torch']
lines=[]
for p in pkgs:
    try:
        v=md.version(p)
        lines.append(f'{p}=={v}')
    except Exception as e:
        lines.append(f'{p}==NOT_INSTALLED')
lines.append('python==3.10.11')
(P5/'dependency_manifest.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('\n'.join(lines))
