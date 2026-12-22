# Create a feature branch from main and merge the IDE AI-DLC config branch.
# Usage: .\scripts\aidlc-start-feature.ps1 -Name tabela-notas -Ide cursor

param(
    [Parameter(Mandatory = $true)][string]$Name,
    [Parameter(Mandatory = $true)][ValidateSet("cursor", "vscode")][string]$Ide
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\aidlc-harness-paths.ps1"

Test-AidlcCleanTree

$feature = if ($Name.StartsWith("feature/")) { $Name } else { "feature/$Name" }
$config = Get-AidlcConfigBranch $Ide

git checkout main
if ($LASTEXITCODE -ne 0) { throw "Nao foi possivel mudar para o main." }

git checkout -b $feature
if ($LASTEXITCODE -ne 0) { throw "Nao foi possivel criar $feature." }

git merge --no-ff --no-commit $config
# The config branch adds harness files on top of main.

foreach ($path in Get-AidlcHarnessPathspecs) {
    git checkout $config -- $path 2>$null
}
Restore-AidlcSharedProjectFiles "main"

$unmerged = git diff --name-only --diff-filter=U
if ($unmerged) {
    throw "Ainda ha conflitos:`n$unmerged"
}

git commit -m "chore: aplica o harness do AI-DLC ($Ide) em $feature"
if ($LASTEXITCODE -ne 0) { throw "Nao foi possivel concluir o merge da configuracao." }

Write-Host ""
Write-Host "Branch $feature pronto com o harness $Ide."
Write-Host "Recarregue a IDE se os hooks ou as skills do AI-DLC ainda nao aparecerem."
Write-Host "Para o PR, rode .\scripts\aidlc-prepare-pr.ps1"
