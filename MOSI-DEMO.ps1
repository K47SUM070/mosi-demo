<#
.SYNOPSIS
    MOSI ASSIST 4.0 PUBLIC DEMO - Windows PowerShell Launcher
.DESCRIPTION
    Launches MOSI-DEMO executable from the extracted package directory.
.EXAMPLE
    .\MOSI-DEMO.ps1 --mode classic --intro 2
.EXAMPLE
    .\MOSI-DEMO.ps1 --smoke-test --intro 0
#>

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$exePath = Join-Path $scriptDir "k47sum070.exe"

if (Test-Path $exePath) {
    # A pipeline makes Windows PowerShell wait even for a GUI-subsystem EXE.
    # Preserve native argument forwarding; do not join/requote user arguments.
    & $exePath @args | Out-Null
    exit $LASTEXITCODE
} else {
    Write-Error "k47sum070.exe not found. Please run from the extracted package directory."
    exit 1
}
