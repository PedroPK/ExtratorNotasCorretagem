"""Regras de comparação do verificador de qualidade do código alterado."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_quality import increased, parse_changed_lines  # noqa: E402


def test_only_new_warnings_are_reported():
    current = Counter({("a.py", "E722"): 1, ("a.py", "F401"): 2, ("b.py", "I001"): 1})
    previous = Counter({("a.py", "E722"): 1, ("a.py", "F401"): 3})

    assert increased(current, previous) == {("b.py", "I001"): (1, 0)}


def test_changed_lines_come_from_the_diff_hunks():
    diff = "--- a/rust/src/a.rs\n+++ b/rust/src/a.rs\n@@ -1 +1,2 @@\n+x\n+y\n@@ -9,2 +10,0 @@\n"

    assert parse_changed_lines(diff) == {"rust/src/a.rs": {1, 2}}


def test_deleted_file_has_no_changed_lines():
    diff = "--- a/rust/src/a.rs\n+++ /dev/null\n@@ -1,3 +0,0 @@\n"

    assert parse_changed_lines(diff) == {}
