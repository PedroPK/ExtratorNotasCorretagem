"""Verifica Black, Ruff, cargo fmt e cargo clippy só no que mudou em relação a um branch base.

Uso: python scripts/check_quality.py [base]   (padrão: origin/main)

Black exige os arquivos Python alterados sem diferenças. Ruff e cargo fmt não podem ter,
em cada arquivo alterado, mais avisos do que o base já tinha. O clippy não pode apontar
linha alterada.
"""

import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IGNORED = (".claude/", "migration/", "rust/vendor/")


def run(command, cwd=ROOT):
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding="utf-8")


def git(*args):
    result = run(["git", *args])
    if result.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} falhou: {result.stderr}")
    return result.stdout


def changed_files(base, suffix):
    names = git("diff", "--name-only", "--diff-filter=AMR", base).splitlines()
    names += git("ls-files", "--others", "--exclude-standard").splitlines()
    return sorted({n for n in names if n.endswith(suffix) and not n.startswith(IGNORED)})


def increased(current, previous):
    """Chaves com mais ocorrências agora do que no base, com as duas contagens."""
    return {k: (n, previous[k]) for k, n in current.items() if n > previous[k]}


def parse_changed_lines(diff):
    """Linhas novas ou alteradas de cada arquivo, a partir de um diff com -U0."""
    changed, name = {}, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            name = line[6:] if line.startswith("+++ b/") else None
        elif name and (match := re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", line)):
            start, count = int(match[1]), int(match[2] or 1)
            changed.setdefault(name, set()).update(range(start, start + count))
    return changed


def ruff_counts(tree, files):
    counts = Counter()
    for name in files:
        if not (tree / name).exists():
            continue
        result = run(["ruff", "check", "--no-cache", "--output-format", "json", name], tree)
        if result.returncode not in (0, 1):
            raise SystemExit(f"ruff falhou em {name}: {result.stderr}")
        counts.update((name, item["code"]) for item in json.loads(result.stdout or "[]"))
    return counts


def fmt_counts(tree, files):
    result = run(["cargo", "fmt", "--manifest-path", "rust/Cargo.toml", "--check"], tree)
    if result.returncode not in (0, 1):
        raise SystemExit(f"cargo fmt falhou: {result.stderr}")
    counts = Counter()
    for line in result.stdout.splitlines():
        if line.startswith("Diff in "):
            path = line[len("Diff in ") :].replace("\\", "/")
            counts.update(name for name in files if f"/{name}:" in path or f"/{name} " in path)
    return counts


def clippy_on_changed_lines(base):
    changed = parse_changed_lines(git("diff", "-U0", "-w", base, "--", "rust"))
    for name in git("ls-files", "--others", "--exclude-standard", "rust").splitlines():
        if name.endswith(".rs"):
            changed[name] = set(range(1, len((ROOT / name).read_bytes().splitlines()) + 1))
    result = run(
        ["cargo", "clippy", "--manifest-path", "rust/Cargo.toml", "--all-targets"]
        + ["--message-format=json"]
    )
    if result.returncode != 0:
        raise SystemExit(f"cargo clippy falhou: {result.stderr}")
    problems = set()
    for line in result.stdout.splitlines():
        message = json.loads(line).get("message") or {}
        if message.get("level") not in ("warning", "error"):
            continue
        for span in message.get("spans", []):
            name = "rust/" + span["file_name"].replace("\\", "/")
            if span.get("is_primary") and not name.startswith(IGNORED):
                if span["line_start"] in changed.get(name, ()):
                    problems.add(f"{name}:{span['line_start']}: {message['message']}")
    return sorted(problems)


def main(base="origin/main"):
    python_files = changed_files(base, ".py")
    rust_files = changed_files(base, ".rs")
    failures = []

    if python_files:
        black = run(["black", "--check", *python_files])
        if black.returncode != 0:
            failures.append("Black:\n" + black.stderr)

    with tempfile.TemporaryDirectory() as folder:
        previous = Path(folder).resolve()
        archive = subprocess.run(
            ["git", "archive", "--format=tar", base], cwd=ROOT, capture_output=True, check=True
        )
        with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
            tar.extractall(previous, filter="data")
        # As duas árvores são medidas com a mesma configuração.
        (previous / "pyproject.toml").write_bytes((ROOT / "pyproject.toml").read_bytes())

        ruff = increased(ruff_counts(ROOT, python_files), ruff_counts(previous, python_files))
        for (name, code), (now, before) in sorted(ruff.items()):
            failures.append(f"Ruff: {name} tem {now} aviso(s) {code}; o base tinha {before}.")

        if rust_files:
            fmt = increased(fmt_counts(ROOT, rust_files), fmt_counts(previous, rust_files))
            for name, (now, before) in sorted(fmt.items()):
                failures.append(f"cargo fmt: {name} tem {now} diferença(s); o base tinha {before}.")

    if rust_files:
        failures += [f"clippy: {problem}" for problem in clippy_on_changed_lines(base)]

    print("\n".join(failures) if failures else "Qualidade: nenhum problema no código alterado.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
