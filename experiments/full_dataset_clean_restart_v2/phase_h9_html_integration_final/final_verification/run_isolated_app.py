import os, sys
from pathlib import Path
base=Path(r"E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main")
app_dir=base/'experiments/full_dataset_clean_restart_v2/phase_h9_html_integration_final/isolated_final_app'
sys.path.insert(0,str(app_dir))
os.chdir(app_dir)
from app import app
if __name__=='__main__':
    app.run(host='127.0.0.1', port=5071, debug=False)
