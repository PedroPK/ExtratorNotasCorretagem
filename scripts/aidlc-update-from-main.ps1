# Merge main into the current IDE harness branch and keep this IDE's harness files.
# Usage: from harness/cursor or harness/vscode, run .\scripts\aidlc-update-from-main.ps1

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\aidlc-harness-paths.ps1"

$branch = (git branch --show-current).Trim()
if (-not (Test-AidlcIdeBranch $branch)) {
    throw "Este script deve ser executado em harness/cursor ou harness/vscode. Branch atual: $branch"
}

$dirty = git status --porcelain
if ($dirty) {
    throw "Ha alteracoes nao commitadas. Faca commit ou stash antes de atualizar a partir do main."
}

$before = (git rev-parse HEAD).Trim()

git merge --no-ff --no-commit main
if ($LASTEXITCODE -ne 0) {
    Write-Host "O merge parou com conflito. Os arquivos de harness desta IDE serao restaurados a partir de $before."
}

foreach ($path in Get-AidlcHarnessPathspecs) {
    git checkout $before -- $path 2>$null
    if ($LASTEXITCODE -ne 0) {
        git rm -r -f --ignore-unmatch -- $path | Out-Null
        if (Test-Path $path) {
            Remove-Item -Recurse -Force $path
        }
    }
}

git checkout $before -- $script:AidlcSharedCursorRule 2>$null

Write-Host ""
Write-Host "Branch $branch atualizado a partir do main, com o harness desta IDE preservado."
Write-Host "Revise com git status e git diff --cached. Se estiver certo, faca o commit do merge."
