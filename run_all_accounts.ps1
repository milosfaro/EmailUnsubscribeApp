#!/usr/bin/env pwsh
# Helper script to run EmailUnsubscribeApp for all configured accounts and log output.

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

$timestamp = (Get-Date).ToString('yyyyMMdd_HHmmss')
$logFile = Join-Path $scriptDir "logs" -ChildPath "run_$timestamp.log"
New-Item -ItemType Directory -Path (Split-Path $logFile) -Force | Out-Null

Write-Output "Running EmailUnsubscribeApp for all accounts at $timestamp"

# Example: run with collect-only and LLM disabled (adjust flags as needed)
python .\email_unsubscribe.py --all-accounts --collect-only --with-llm 2>&1 | Tee-Object -FilePath $logFile

Write-Output "Done. Log: $logFile"
