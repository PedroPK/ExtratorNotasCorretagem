# Caminhos de harness do AI-DLC. O workspace aidlc/ nao entra nesta lista.

$script:AidlcSharedCursorRule = ".cursor/rules/ship-implementation.mdc"

function Get-AidlcHarnessPathspecs {
    @(
        ".aidlc",
        ".github/agents",
        ".github/hooks/aidlc.json",
        ".github/skills",
        ".cursor",
        ".vscode/settings.json",
        "AGENTS.md"
    )
}

function Test-AidlcIdeBranch {
    param([string]$Branch)
    return $Branch -in @("harness/cursor", "harness/vscode")
}
