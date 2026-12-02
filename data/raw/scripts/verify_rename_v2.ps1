$bakDir = "F:\Defense project\vision-screen-main\data\raw\bak"
$realDir = "F:\Defense project\vision-screen-main\data\raw\real_participant"

$folders = [ordered]@{
    "myopia"    = "mayo"
    "Normal"    = "normal"
    "Hyperopia" = "hype"
}

$matchCount = 0
$mismatchCount = 0
$skippedCount = 0
$errors = @()

foreach ($folder in $folders.Keys) {
    $conditionCode = $folders[$folder]
    $bakFolder = Join-Path $bakDir $folder
    $realFolder = Join-Path $realDir $folder

    if (-not (Test-Path $bakFolder)) { continue }

    $bakFiles = Get-ChildItem -Path $bakFolder -Filter "*.csv" -File

    # Group bak files by expected new name to detect duplicates
    $bakByExpected = @{}
    foreach ($bakFile in $bakFiles) {
        $bakName = $bakFile.Name
        $lowerName = $bakName.ToLower()

        $patientNum = $null
        if ($bakName -match 'p\d?\s*\((\d+)\)') { $patientNum = $Matches[1] }
        elseif ($bakName -match 'p-(\d+)') { $patientNum = $Matches[1] }
        elseif ($bakName -match 'p(\d+)') { $patientNum = $Matches[1] }

        if (-not $patientNum) { $skippedCount++; continue }

        $eye = $null
        if ($lowerName -match 'right') { $eye = "right" }
        elseif ($lowerName -match 'left') { $eye = "left" }

        if (-not $eye) { $skippedCount++; continue }

        $expectedName = "p($patientNum)_${eye}_${conditionCode}.csv"
        if (-not $bakByExpected.ContainsKey($expectedName)) {
            $bakByExpected[$expectedName] = @()
        }
        $bakByExpected[$expectedName] += $bakFile
    }

    # Get all real files
    $realFiles = Get-ChildItem -Path $realFolder -Filter "*.csv" -File
    $realByName = @{}
    foreach ($rf in $realFiles) {
        $realByName[$rf.Name.ToLower()] = $rf
    }

    # Compare each expected name
    foreach ($expectedName in $bakByExpected.Keys) {
        $bakGroup = $bakByExpected[$expectedName]

        # Find all real files matching this expected name (with or without _1 suffix)
        $baseName = $expectedName.ToLower().Replace('.csv', '')
        $matchingReal = @()
        foreach ($rname in $realByName.Keys) {
            if ($rname -eq $expectedName.ToLower() -or $rname -eq "${baseName}_1.csv") {
                $matchingReal += $realByName[$rname]
            }
        }

        if ($matchingReal.Count -eq 0) {
            $mismatchCount++
            $errors += "MISSING: No real_participant file found for expected $expectedName"
            continue
        }

        # Sort both groups by hash to find the best pairing
        $bakHashes = @{}
        foreach ($bf in $bakGroup) {
            $h = (Get-FileHash -Path $bf.FullName -Algorithm MD5).Hash
            $bakHashes[$bf.Name] = $h
        }
        $realHashes = @{}
        foreach ($rf in $matchingReal) {
            $h = (Get-FileHash -Path $rf.FullName -Algorithm MD5).Hash
            $realHashes[$rf.Name] = $h
        }

        # Check if every bak file has a matching real file
        $bakMatched = @{}
        foreach ($bf in $bakGroup) {
            $bh = $bakHashes[$bf.Name]
            $found = $false
            foreach ($rf in $matchingReal) {
                if ($realHashes[$rf.Name] -eq $bh) {
                    $found = $true
                    $bakMatched[$bf.Name] = $rf.Name
                    break
                }
            }
            if ($found) {
                $matchCount++
            }
            else {
                $mismatchCount++
                $errors += "MISMATCH: bak/$folder/$($bf.Name) has no content match in real_participant"
            }
        }
    }
}

Write-Host "===== CORRECTED VERIFICATION =====" -ForegroundColor Cyan
Write-Host "All files matched (identical content): $matchCount" -ForegroundColor Green
Write-Host "Files with content mismatch:           $mismatchCount" -ForegroundColor $(if ($mismatchCount -gt 0) { "Red" } else { "Green" })
Write-Host "Files skipped (unparseable):           $skippedCount" -ForegroundColor Yellow

if ($errors.Count -gt 0) {
    Write-Host "`n===== ERRORS =====" -ForegroundColor Red
    foreach ($e in $errors) { Write-Host "  $e" -ForegroundColor Red }
}
else {
    Write-Host "`nAll files verified! Content is identical between bak and real_participant." -ForegroundColor Green
}
