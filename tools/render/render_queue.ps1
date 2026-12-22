# Renders the 4K product and close-up views one Blender run per view, skipping views already done.
# Start detached so it survives the terminal / session:
#   Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-File','tools\render\render_queue.ps1'
param(
    [string[]]$Views = @("studio_hero", "detail_esp32", "detail_usb", "detail_imu", "detail_power", "studio_flat", "studio_low"),
    [int]$Res = 3840,
    [int]$Samples = 48,
    [string]$Out = "build\render\final"
)
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
New-Item -ItemType Directory -Force $Out | Out-Null
$status = Join-Path $Out "queue_status.txt"
foreach ($v in $Views) {
    $png = Join-Path $Out "render_$v.png"
    if (Test-Path $png) { Add-Content $status "$(Get-Date -Format s) skip $v (exists)"; continue }
    Add-Content $status "$(Get-Date -Format s) start $v"
    & $blender -b --factory-startup -P tools\render\build_board.py -- --data build\render --out $Out `
        --views $v --res $Res --samples $Samples *> (Join-Path $Out "log_$v.txt")
    if (Test-Path $png) { Add-Content $status "$(Get-Date -Format s) done $v" }
    else { Add-Content $status "$(Get-Date -Format s) FAILED $v (see log_$v.txt)" }
}
Add-Content $status "$(Get-Date -Format s) queue finished"
