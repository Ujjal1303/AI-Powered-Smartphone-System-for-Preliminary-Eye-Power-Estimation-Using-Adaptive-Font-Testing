$bakDir = "F:\Defense project\vision-screen-main\data\raw\bak\myopia"
$realDir = "F:\Defense project\vision-screen-main\data\raw\real_participant\myopia"

function Get-Hash($path) {
    return (Get-FileHash -Path $path -Algorithm MD5).Hash
}

Write-Host "=== p(38) files ===" -ForegroundColor Cyan
$h = @{}
$h["bak38a"] = Get-Hash "$bakDir\p(38) mayopia rights .csv"
$h["bak38b"] = Get-Hash "$bakDir\p(38)mayopia right.csv"
$h["real38a"] = Get-Hash "$realDir\p(38)_right_mayo.csv"
$h["real38b"] = Get-Hash "$realDir\p(38)_right_mayo_1.csv"

Write-Host "bak 'mayopia rights':   $($h['bak38a'])"
Write-Host "bak 'mayopia right':    $($h['bak38b'])"
Write-Host "real _mayo:             $($h['real38a'])"
Write-Host "real _mayo_1:           $($h['real38b'])"

Write-Host ""
Write-Host "=== p(43) files ===" -ForegroundColor Cyan
$h["bak43a"] = Get-Hash "$bakDir\p (43) left mayopia .csv"
$h["bak43b"] = Get-Hash "$bakDir\p(43) left mayopia .csv"
$h["real43a"] = Get-Hash "$realDir\p(43)_left_mayo.csv"
$h["real43b"] = Get-Hash "$realDir\p(43)_left_mayo_1.csv"

Write-Host "bak 'p (43) left mayopia': $($h['bak43a'])"
Write-Host "bak 'p(43) left mayopia':  $($h['bak43b'])"
Write-Host "real _mayo:                $($h['real43a'])"
Write-Host "real _mayo_1:              $($h['real43b'])"

Write-Host ""
Write-Host "=== p(44) files ===" -ForegroundColor Cyan
$h["bak44a"] = Get-Hash "$bakDir\p(44) right myopia .csv"
$h["bak44b"] = Get-Hash "$bakDir\p(44).right mayopia.csv"
$h["real44a"] = Get-Hash "$realDir\p(44)_right_mayo.csv"
$h["real44b"] = Get-Hash "$realDir\p(44)_right_mayo_1.csv"

Write-Host "bak 'right myopia':   $($h['bak44a'])"
Write-Host "bak '.right mayopia': $($h['bak44b'])"
Write-Host "real _mayo:           $($h['real44a'])"
Write-Host "real _mayo_1:         $($h['real44b'])"
