# Render docs/images/pinout.svg to a 4K PNG and an A4 landscape PDF with headless Chrome or Edge.
#   .\tools\pinout\render.ps1 [-Svg docs\images\pinout.svg]
param(
    [string]$Svg = "docs\images\pinout.svg",
    [string]$Browser = "",
    [switch]$NoPdf
)
$ErrorActionPreference = "Stop"
if (-not $Browser) {
    $cands = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
               "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe")
    $Browser = $cands | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $Browser) { throw "Chrome or Edge not found; pass -Browser" }

$svgPath = (Resolve-Path $Svg).Path
$dir     = Split-Path $svgPath
$base    = [IO.Path]::GetFileNameWithoutExtension($svgPath)
$xml     = [xml](Get-Content $svgPath -Raw -Encoding utf8)
$w = [int]$xml.svg.width; $h = [int]$xml.svg.height
$tmp = Join-Path ([IO.Path]::GetTempPath()) ("pinout_" + [guid]::NewGuid())
New-Item -ItemType Directory $tmp | Out-Null
$uri = ([Uri]$svgPath).AbsoluteUri

# PNG: page exactly the SVG size, 1:1
$png = Join-Path $tmp "png.html"
"<!DOCTYPE html><html><head><style>html,body{margin:0;padding:0;overflow:hidden}img{display:block}</style></head><body><img src='$uri' width='$w' height='$h'></body></html>" |
    Set-Content $png -Encoding utf8
function Invoke-Browser([string[]]$a) {
    $all = @("--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", "--user-data-dir=$tmp\profile") + $a
    Start-Process -FilePath $Browser -ArgumentList $all -Wait -NoNewWindow -RedirectStandardError "$tmp\err.txt"
}
Invoke-Browser @("--hide-scrollbars", "--force-device-scale-factor=1", "--window-size=$w,$h",
                 "--screenshot=$dir\$base.png", ([Uri]$png).AbsoluteUri)

if ($NoPdf) { Start-Sleep -Milliseconds 300; Remove-Item $tmp -Recurse -Force; Get-Item "$dir\$base.png" | Select-Object Name, Length; return }
# PDF: A4 landscape, image scaled to fit, vector kept
$pdf = Join-Path $tmp "pdf.html"
"<!DOCTYPE html><html><head><style>@page{size:A4 landscape;margin:0}html,body{margin:0}img{width:297mm;height:210mm;object-fit:contain;display:block}</style></head><body><img src='$uri'></body></html>" |
    Set-Content $pdf -Encoding utf8
Invoke-Browser @("--no-pdf-header-footer", "--print-to-pdf=$dir\$base.pdf", ([Uri]$pdf).AbsoluteUri)

Start-Sleep -Milliseconds 500
Remove-Item $tmp -Recurse -Force
Get-Item "$dir\$base.png", "$dir\$base.pdf" | Select-Object Name, Length
