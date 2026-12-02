$env:PYTHONUNBUFFERED='1'
Set-Location "E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main"
$ts = Get-Date -Format o
"START $ts" | Out-File -Encoding utf8 results/phase3_run1/confirmation_reg_fold1_v3/run_wrapper.log
try {
  & .\.venv\Scripts\python.exe -u src/phase3_run1_train.py --tasks reg --outer-folds 1 --debug --out-dir results/phase3_run1/confirmation_reg_fold1_v3 1> results/phase3_run1/confirmation_reg_fold1_v3/stdout.log 2> results/phase3_run1/confirmation_reg_fold1_v3/stderr.log
  $ec = $LASTEXITCODE
} catch {
  $_ | Out-String | Out-File -Append -Encoding utf8 results/phase3_run1/confirmation_reg_fold1_v3/run_wrapper.log
  $ec = 999
}
$ec | Out-File -Encoding ascii results/phase3_run1/confirmation_reg_fold1_v3/exit_code.txt
"END $(Get-Date -Format o) EC=$ec" | Out-File -Append -Encoding utf8 results/phase3_run1/confirmation_reg_fold1_v3/run_wrapper.log
