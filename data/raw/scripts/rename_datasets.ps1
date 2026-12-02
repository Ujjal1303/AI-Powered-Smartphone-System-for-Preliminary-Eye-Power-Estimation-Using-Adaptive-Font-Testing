$baseDir = "F:\Defense project\vision-screen-main\data\raw\real_participant"

$folders = [ordered]@{
    "myopia"    = "mayo"
    "Normal"    = "normal"
    "Hyperopia" = "hype"
}

$log = @()
$warnings = @()

foreach ($folder in $folders.Keys) {
    $conditionCode = $folders[$folder]
    $dir = Join-Path $baseDir $folder
    if (-not (Test-Path $dir)) { continue }

    $files = Get-ChildItem -Path $dir -Filter "*.csv" -File

    # Track used names to detect duplicates
    $usedNames = @{}

    foreach ($file in $files) {
        $name = $file.Name
        $lowerName = $name.ToLower()

        # --- Extract patient number ---
        $patientNum = $null

        # Pattern: p\d?\s*\((\d+)\)  -> matches "p(10)", "p (10)", "p1 (11)", "P(19)"
        if ($name -match 'p\d?\s*\((\d+)\)') {
            $patientNum = $Matches[1]
        }
        # Pattern: p-(\d+)  -> matches "p-5"
        elseif ($name -match 'p-(\d+)') {
            $patientNum = $Matches[1]
        }
        # Pattern: p(\d+) (no space/paren before number) -> matches "p35"
        elseif ($name -match 'p(\d+)') {
            $patientNum = $Matches[1]
        }

        if (-not $patientNum) {
            $msg = "SKIP (no patient number): $name"
            $warnings += $msg
            Write-Host $msg -ForegroundColor Yellow
            continue
        }

        # --- Extract eye side ---
        $eye = $null
        if ($lowerName -match 'right') {
            $eye = "right"
        }
        elseif ($lowerName -match 'left') {
            $eye = "left"
        }

        if (-not $eye) {
            $msg = "SKIP (no left/right): $name"
            $warnings += $msg
            Write-Host $msg -ForegroundColor Yellow
            continue
        }

        # --- Build new name ---
        $newBase = "p($patientNum)_${eye}_${conditionCode}"
        $newName = "$newBase.csv"

        # Handle duplicates by adding _1, _2, etc.
        $suffix = 0
        $finalName = $newName
        while ($usedNames.ContainsKey($finalName.ToLower())) {
            $suffix++
            $finalName = "${newBase}_$suffix.csv"
        }
        $usedNames[$finalName.ToLower()] = $true

        # --- Rename ---
        $oldPath = $file.FullName
        $newPath = Join-Path $dir $finalName

        # Warn about anomalies
        if ($name -match 'normal' -and $folder -eq 'myopia') {
            $warnings += "ANOMALY (says 'normal' but in myopia folder): $name -> $finalName"
        }
        if ($suffix -gt 0) {
            $warnings += "DUPLICATE: $name -> $finalName (added suffix _$suffix)"
        }
        if ($name -match '\.csv\.csv') {
            $warnings += "FIXED double extension: $name -> $finalName"
        }

        Rename-Item -Path $oldPath -NewName $finalName
        $log += [PSCustomObject]@{
            OldName    = $name
            NewName    = $finalName
            Folder     = $folder
            PatientNum = $patientNum
            Eye        = $eye
            Condition  = $conditionCode
        }

        Write-Host "  $name  ->  $finalName" -ForegroundColor Green
    }
}

Write-Host "`n===== SUMMARY =====" -ForegroundColor Cyan
Write-Host "Total files renamed: $($log.Count)"

if ($warnings.Count -gt 0) {
    Write-Host "`n===== WARNINGS =====" -ForegroundColor Yellow
    foreach ($w in $warnings) {
        Write-Host "  $w" -ForegroundColor Yellow
    }
}

# Save log
$logPath = Join-Path $baseDir "..\rename_log.csv"
$log | Export-Csv -Path $logPath -NoTypeInformation
Write-Host "`nRename log saved to: $logPath"
