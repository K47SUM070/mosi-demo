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

param(
    [string[]]$Args = @()
)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$exePath = Join-Path $scriptDir "dist\k47sum070.exe"
$fallbackPath = Join-Path $scriptDir "k47sum070.exe"

if (Test-Path $exePath) {
    & $exePath @Args
} elseif (Test-Path $fallbackPath) {
    & $fallbackPath @Args
} else {
    Write-Error "k47sum070.exe not found. Please run from the extracted package directory."
    exit 1
}