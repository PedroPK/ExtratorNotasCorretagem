# Caminhos de harness do AI-DLC. O workspace aidlc/ nao entra nesta lista.

$script:AidlcSharedCursorRules = @(
    ".cursor/rules/ship-implementation.mdc",
    ".cursor/rules/aidlc-branches.mdc"
)

function Get-AidlcHarnessPathspecs {
    @(
        ".aidlc",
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

function Restore-AidlcSharedProjectFiles {
    param([string]$FromRef = "main")
    foreach ($rule in $script:AidlcSharedCursorRules) {
        git checkout $FromRef -- $rule 2>$null
    }
}
