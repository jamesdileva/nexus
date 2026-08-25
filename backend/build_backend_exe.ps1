# Builds dist/nexus-backend.exe from the committed spec (docs/integration.md 3.6).
# PyInstaller is a build-time-only dependency (Master Architecture section 8).
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
& pyinstaller nexus-backend.spec --noconfirm --clean
if ($LASTEXITCODE -ne 0) { throw "pyinstaller failed with exit code $LASTEXITCODE" }
Get-Item -LiteralPath (Join-Path $PSScriptRoot "dist\nexus-backend.exe") |
    Select-Object FullName, @{Name="SizeMB"; Expression={[math]::Round($_.Length / 1MB, 1)}}
