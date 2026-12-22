# Update an IDE config branch from main and keep that IDE's harness files.
# Usage: .\scripts\aidlc-update-config.ps1 -Ide cursor

param(
    [Parameter(Mandatory = $true)][ValidateSet("cursor", "vscode")][string]$Ide
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\aidlc-harness-paths.ps1"

Test-AidlcCleanTree

$config = Get-AidlcConfigBranch $Ide
git checkout $config
if ($LASTEXITCODE -ne 0) { throw "Nao foi possivel mudar para $config." }

$before = (git rev-parse HEAD).Trim()
git merge --no-ff --no-commit main

foreach ($path in Get-AidlcHarnessPathspecs) {
    git checkout $before -- $path 2>$null
}
Restore-AidlcSharedProjectFiles "main"
git checkout main -- README.md docs/AIDLC_BRANCHES.md scripts

$unmerged = git diff --name-only --diff-filter=U
if ($unmerged) {
    throw "Ainda ha conflitos:`n$unmerged"
}

Write-Host ""
Write-Host "Branch $config atualizado a partir do main, com o harness preservado."
Write-Host "Revise e faca o commit do merge."
