# Merge the IDE AI-DLC config branch into the current feature branch.
# Usage: .\scripts\aidlc-apply-ide.ps1 -Ide cursor

param(
    [Parameter(Mandatory = $true)][ValidateSet("cursor", "vscode")][string]$Ide
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\aidlc-harness-paths.ps1"

Test-AidlcCleanTree

$branch = (git branch --show-current).Trim()
if ($branch -in @("main", "aidlc/cursor", "aidlc/vscode")) {
    throw "Aplique a IDE em um branch de feature. Branch atual: $branch"
}

$config = Get-AidlcConfigBranch $Ide

git merge --no-ff --no-commit $config
if ($LASTEXITCODE -ne 0 -and -not (Test-Path .git/MERGE_HEAD)) {
    throw "Nao foi possivel iniciar o merge de $config."
}

Copy-AidlcHarnessFromRef $config

$unmerged = git diff --name-only --diff-filter=U
if ($unmerged) {
    throw "Ainda ha conflitos:`n$unmerged"
}

git commit -m "chore: aplica o harness do AI-DLC ($Ide) em $branch"
if ($LASTEXITCODE -ne 0) { throw "Nao foi possivel concluir o merge da configuracao." }

Write-Host ""
Write-Host "Branch $branch atualizado com o harness $Ide."
Write-Host "Recarregue a IDE se os hooks ou as skills do AI-DLC ainda nao aparecerem."
