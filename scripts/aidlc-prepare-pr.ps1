# Create a PR branch from the current feature branch without AI-DLC harness files.
# Usage: .\scripts\aidlc-prepare-pr.ps1

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\aidlc-harness-paths.ps1"

Test-AidlcCleanTree

$source = (git branch --show-current).Trim()
if ($source -notlike "feature/*" -or $source.EndsWith("-pr")) {
    throw "Execute este script em um branch feature/<assunto>. Branch atual: $source"
}

$prBranch = "$source-pr"

git checkout main
if ($LASTEXITCODE -ne 0) { throw "Nao foi possivel mudar para o main." }

git checkout -b $prBranch
if ($LASTEXITCODE -ne 0) { throw "Nao foi possivel criar $prBranch." }

git merge --no-ff --no-commit $source

Remove-AidlcHarnessFromIndex
git checkout $source -- README.md docs/AIDLC_BRANCHES.md scripts

$unmerged = git diff --name-only --diff-filter=U
if ($unmerged) {
    throw "Ainda ha conflitos:`n$unmerged"
}

Write-Host ""
Write-Host "Branch $prBranch preparado sem harness."
Write-Host "Revise com git status e git diff --cached. Se estiver certo, faca o commit e abra o PR a partir de $prBranch."
