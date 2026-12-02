$bakDir = "F:\Defense project\vision-screen-main\data\raw\bak"
$realDir = "F:\Defense project\vision-screen-main\data\raw\real_participant"

$folders = [ordered]@{
    "myopia"    = "mayo"
    "Normal"    = "normal"
    "Hyperopia" = "hype"
}

$matchCount = 0
$mismatchCount = 0
$missingCount = 0
$skippedCount = 0
$errors = @()

foreach ($folder in $folders.Keys) {
    $conditionCode = $folders[$folder]
    $bakFolder = Join-Path $bakDir $folder
    $realFolder = Join-Path $realDir $folder

    if (-not (Test-Path $bakFolder)) { continue }

    $bakFiles = Get-ChildItem -Path $bakFolder -Filter "*.csv" -File

    foreach ($bakFile in $bakFiles) {
        $bakName = $bakFile.Name
        $lowerName = $bakName.ToLower()

        # Parse patient number (same logic as rename script)
        $patientNum = $null
        if ($bakName -match 'p\d?\s*\((\d+)\)') {
            $patientNum = $Matches[1]
        }
        elseif ($bakName -match 'p-(\d+)') {
            $patientNum = $Matches[1]
        }
        elseif ($bakName -match 'p(\d+)') {
            $patientNum = $Matches[1]
        }

        if (-not $patientNum) {
            $skippedCount++
            continue
        }

        # Parse eye side
        $eye = $null
        if ($lowerName -match 'right') { $eye = "right" }
        elseif ($lowerName -match 'left') { $eye = "left" }

        if (-not $eye) {
            $skippedCount++
            continue
        }

        # Compute expected new name
        $expectedName = "p($patientNum)_${eye}_${conditionCode}.csv"
        $expectedPath = Join-Path $realFolder $expectedName

        # Also check with _1 suffix (for duplicates)
        $expectedName1 = "p($patientNum)_${eye}_${conditionCode}_1.csv"
        $expectedPath1 = Join-Path $realFolder $expectedName1

        $realPath = $null
        if (Test-Path $expectedPath) {
            $realPath = $expectedPath
        }
        elseif (Test-Path $expectedPath1) {
            $realPath = $expectedPath1
        }

        if (-not $realPath) {
            $missingCount++
            $errors += "MISSING: bak/$folder/$bakName -> expected $expectedName or ${expectedName1} not found in real_participant"
            continue
        }

        # Compare content
        $bakHash = (Get-FileHash -Path $bakFile.FullName -Algorithm MD5).Hash
        $realHash = (Get-FileHash -Path $realPath -Algorithm MD5).Hash

        if ($bakHash -eq $realHash) {
            $matchCount++
        }
        else {
            $mismatchCount++
            $errors += "MISMATCH: bak/$folder/$bakName vs $(Split-Path $realPath -Leaf)"
        }
    }
}

Write-Host "===== VERIFICATION RESULTS =====" -ForegroundColor Cyan
Write-Host "Files matched (identical content): $matchCount" -ForegroundColor Green
Write-Host "Files with content mismatch:       $mismatchCount" -ForegroundColor $(if ($mismatchCount -gt 0) { "Red" } else { "Green" })
Write-Host "Files missing from real_participant: $missingCount" -ForegroundColor $(if ($missingCount -gt 0) { "Red" } else { "Green" })
Write-Host "Files skipped (unparseable):        $skippedCount" -ForegroundColor Yellow

if ($errors.Count -gt 0) {
    Write-Host "`n===== ERRORS =====" -ForegroundColor Red
    foreach ($e in $errors) {
        Write-Host "  $e" -ForegroundColor Red
    }
}
else {
    Write-Host "`nNo errors found! All files verified successfully." -ForegroundColor Green
}

# Also check if there are extra files in real_participant that don't come from bak
$realAll = Get-ChildItem -Path $realDir -Recurse -Filter "*.csv" -File
$bakAll = Get-ChildItem -Path $bakDir -Recurse -Filter "*.csv" -File
$bakCount = $bakAll.Count
$realCount = ($realAll | Where-Object { $_.DirectoryName -match 'real_participant' }).Count

Write-Host "`nFile counts:"
Write-Host "  bak files:           $bakCount"
Write-Host "  real_participant:    $realCount"
Write-Host "  (skipped by parser: $skippedCount)"
