# Merge the current IDE harness branch into main without bringing harness files.
# Usage: from harness/cursor or harness/vscode, run .\scripts\aidlc-merge-to-main.ps1

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\aidlc-harness-paths.ps1"

$source = (git branch --show-current).Trim()
if (-not (Test-AidlcIdeBranch $source)) {
    throw "Este script deve ser executado em harness/cursor ou harness/vscode. Branch atual: $source"
}

$dirty = git status --porcelain
if ($dirty) {
    throw "Ha alteracoes nao commitadas. Faca commit ou stash antes do merge para o main."
}

git checkout main
if ($LASTEXITCODE -ne 0) { throw "Nao foi possivel mudar para o main." }

git merge --no-ff --no-commit $source
if ($LASTEXITCODE -ne 0) {
    Write-Host "O merge parou com conflito. Resolva os arquivos do produto e do aidlc/, depois rode de novo a limpeza de harness deste script."
}

foreach ($path in Get-AidlcHarnessPathspecs) {
    git checkout HEAD -- $path 2>$null
    if ($LASTEXITCODE -ne 0) {
        git rm -r -f --ignore-unmatch -- $path | Out-Null
        if (Test-Path $path) {
            Remove-Item -Recurse -Force $path
        }
    }
}

# A regra do projeto em .cursor/rules/ship-implementation.mdc pertence ao main.
git checkout $source -- $script:AidlcSharedCursorRule
if ($LASTEXITCODE -ne 0) {
    Write-Host "Aviso: nao foi possivel restaurar $script:AidlcSharedCursorRule a partir de $source."
}

Write-Host ""
Write-Host "Merge preparado no main, sem os arquivos de harness de $source."
Write-Host "Revise com git status e git diff --cached. Se estiver certo, faca o commit do merge."
Write-Host "Depois atualize o outro branch de IDE com .\scripts\aidlc-update-from-main.ps1"
