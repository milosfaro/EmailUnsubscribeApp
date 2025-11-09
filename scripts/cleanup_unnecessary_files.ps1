<#
.SYNOPSIS
    Safe cleanup script for removing legacy/unused repository files.

.DESCRIPTION
    This script lists a set of known legacy top-level files (e.g. imap_helper.py, ollama.py)
    and, by default, performs a dry-run showing which files exist. Use -Delete to actually
    remove files. Use -Backup to move files into a timestamped .trash folder instead of
    permanent deletion.

.EXAMPLE
    # Dry-run (default)
    .\cleanup_unnecessary_files.ps1

    # Actually delete (permanent)
    .\cleanup_unnecessary_files.ps1 -Delete

    # Backup then delete
    .\cleanup_unnecessary_files.ps1 -Delete -Backup

#>

param(
    [switch]$Delete,
    [switch]$Backup,
    [string]$RepoRoot = (Get-Location).ProviderPath
)

Set-StrictMode -Version Latest

# List of legacy top-level files we consider safe-to-remove. Edit this list if you want to keep any names.
$targets = @(
    'imap_helper.py',
    'ollama.py',
    'notify.py',
    'utils.py'
)

Write-Host "Repository root: $RepoRoot"

$existing = @()
foreach ($name in $targets) {
    $full = Join-Path -Path $RepoRoot -ChildPath $name
    if (Test-Path $full) { $existing += $full }
}

if ($existing.Count -eq 0) {
    Write-Host "No legacy files found among the default targets." -ForegroundColor Yellow
    exit 0
}

Write-Host "Found the following candidate files:" -ForegroundColor Cyan
$existing | ForEach-Object { Write-Host " - $_" }

if (-not $Delete) {
    Write-Host "\nDry-run mode (no files will be removed). To actually remove files, re-run with -Delete." -ForegroundColor Yellow
    exit 0
}

# Confirm with the user before taking destructive action
$confirm = Read-Host "Proceed to remove these $($existing.Count) files? Type 'yes' to confirm"
if ($confirm -ne 'yes') {
    Write-Host "Aborting: user did not confirm." -ForegroundColor Yellow
    exit 0
}

# Prepare backup folder if requested
if ($Backup) {
    $trashRoot = Join-Path -Path $RepoRoot -ChildPath '.trash'
    if (-not (Test-Path $trashRoot)) { New-Item -Path $trashRoot -ItemType Directory | Out-Null }
    $stamp = (Get-Date).ToString('yyyyMMdd_HHmmss')
    $backupDir = Join-Path -Path $trashRoot -ChildPath $stamp
    New-Item -Path $backupDir -ItemType Directory | Out-Null
    Write-Host "Backing up files to: $backupDir" -ForegroundColor Green
}

$errors = @()
foreach ($file in $existing) {
    try {
        if ($Backup) {
            $dest = Join-Path -Path $backupDir -ChildPath (Split-Path -Path $file -Leaf)
            Move-Item -Path $file -Destination $dest -Force
            Write-Host "Backed up: $file -> $dest" -ForegroundColor Green
        }
        else {
            Remove-Item -Path $file -Force
            Write-Host "Deleted: $file" -ForegroundColor Green
        }
    }
    catch {
        # Use safe string formatting to avoid parser issues when $file contains ':' or other chars
        $errMsg = $_ | Out-String
        Write-Host ("Failed to remove/backup {0}: {1}" -f $file, $errMsg) -ForegroundColor Red
        $errors += $file
    }
}

if ($errors.Count -gt 0) {
    Write-Host "Some files failed to be removed or backed up:" -ForegroundColor Red
    $errors | ForEach-Object { Write-Host " - $_" }
    exit 1
}

Write-Host "Operation completed successfully." -ForegroundColor Green
exit 0
