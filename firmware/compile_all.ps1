# Compile every PicoDevBoard example with arduino-cli.
# Usage:  .\firmware\compile_all.ps1  [-Cli path\to\arduino-cli.exe]
# Requires: ESP32 Arduino core (esp32:esp32) and the "Adafruit NeoPixel" library.
param(
  [string]$Cli = "arduino-cli",
  [string]$Fqbn = "esp32:esp32:pico32"
)
$ErrorActionPreference = "Stop"
$lib = Join-Path $PSScriptRoot "PicoDevBoard"
$examples = Get-ChildItem (Join-Path $lib "examples") -Directory | Sort-Object Name
$failed = @()
foreach ($ex in $examples) {
  Write-Host "=== $($ex.Name)"
  & $Cli compile --fqbn $Fqbn --library $lib --warnings all $ex.FullName
  if ($LASTEXITCODE -ne 0) { $failed += $ex.Name }
}
if ($failed.Count) { Write-Host "FAILED: $($failed -join ', ')"; exit 1 }
Write-Host "All $($examples.Count) examples compiled."
