# Caminhos de harness do AI-DLC. O workspace aidlc/ nao entra nesta lista.

$script:AidlcSharedCursorRules = @(
    ".cursor/rules/ship-implementation.mdc",
    ".cursor/rules/aidlc-branches.mdc"
)

function Get-AidlcHarnessPathspecs {
    @(
        ".aidlc",
        ".claude",
        ".github/agents",
        ".github/hooks/aidlc.json",
        ".github/skills",
        ".cursor",
        ".vscode/settings.json",
        "AGENTS.md",
        ".gitignore"
    )
}

function Get-AidlcConfigBranch {
    param([Parameter(Mandatory = $true)][ValidateSet("cursor", "vscode")][string]$Ide)
    return "aidlc/$Ide"
}

function Test-AidlcCleanTree {
    $dirty = git status --porcelain
    if ($dirty) {
        throw "Ha alteracoes nao commitadas. Faca commit ou stash antes de continuar."
    }
}

function Test-AidlcGitPath {
    param(
        [Parameter(Mandatory = $true)][string]$Ref,
        [Parameter(Mandatory = $true)][string]$Path
    )
    git rev-parse --verify --quiet "${Ref}:${Path}" | Out-Null
    return ($LASTEXITCODE -eq 0)
}

function Copy-AidlcPathFromRef {
    param(
        [Parameter(Mandatory = $true)][string]$Ref,
        [Parameter(Mandatory = $true)][string]$Path
    )
    if (Test-AidlcGitPath -Ref $Ref -Path $Path) {
        git checkout $Ref -- $Path
        if ($LASTEXITCODE -ne 0) {
            throw "Nao foi possivel copiar $Path de $Ref."
        }
    }
}

function Restore-AidlcSharedProjectFiles {
    param([string]$FromRef = "main")
    foreach ($rule in $script:AidlcSharedCursorRules) {
        Copy-AidlcPathFromRef -Ref $FromRef -Path $rule
    }
}

function Copy-AidlcHarnessFromRef {
    param([Parameter(Mandatory = $true)][string]$Ref)
    foreach ($path in Get-AidlcHarnessPathspecs) {
        Copy-AidlcPathFromRef -Ref $Ref -Path $path
    }
    Restore-AidlcSharedProjectFiles "main"
}

function Remove-AidlcHarnessFromIndex {
    foreach ($path in Get-AidlcHarnessPathspecs) {
        git rm -r -f --ignore-unmatch -- $path | Out-Null
        if (Test-Path $path) {
            Remove-Item -Recurse -Force $path
        }
        Copy-AidlcPathFromRef -Ref "main" -Path $path
    }
    Restore-AidlcSharedProjectFiles "main"
}
