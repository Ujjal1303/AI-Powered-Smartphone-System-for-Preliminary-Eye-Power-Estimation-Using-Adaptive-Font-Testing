$env:PYTHONUNBUFFERED='1'
Set-Location "E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main"
& .\.venv\Scripts\python.exe -u results/phase3_run1/serialization_tests/run_serialization_tests.py 1> results/phase3_run1/serialization_tests/stdout2.log 2> results/phase3_run1/serialization_tests/stderr2.log
$LASTEXITCODE | Out-File -Encoding ascii results/phase3_run1/serialization_tests/exit_code2.txt
