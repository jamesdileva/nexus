# Stages the built backend sidecar for Tauri externalBin bundling.
#
# Copies backend/dist/nexus-backend.exe (produced by
# backend/build_backend_exe.ps1) to src-tauri/binaries/ with the target-triple
# suffix Tauri's `bundle.externalBin` requires. Fails hard when the source is
# missing so an installer can never silently ship without the sidecar.
#
# Run from tauri.conf.json beforeBuildCommand; paths are resolved from this
# script's location, not the caller's cwd.

$ErrorActionPreference = 'Stop'

$srcTauri = Split-Path -Parent (Split-Path -Parent $PSCommandPath)
$repoRoot = Split-Path -Parent (Split-Path -Parent $srcTauri)
$src = Join-Path $repoRoot 'backend\dist\nexus-backend.exe'
$binDir = Join-Path $srcTauri 'binaries'
$dst = Join-Path $binDir 'nexus-backend-x86_64-pc-windows-msvc.exe'

if (-not (Test-Path -LiteralPath $src)) {
    throw "backend sidecar not found at '$src'. Build it first: cd backend; .\build_backend_exe.ps1"
}

New-Item -ItemType Directory -Force -Path $binDir | Out-Null
Copy-Item -LiteralPath $src -Destination $dst -Force

$bytes = (Get-Item -LiteralPath $dst).Length
Write-Output "sidecar staged: $dst ($bytes bytes)"
