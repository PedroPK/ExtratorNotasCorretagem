import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import extratorNotasCorretagem as extrator


def test_execution_stats_include_python_implementation():
    stats = extrator._build_execution_stats("notas", None, "name")
    assert stats["implementation"] == "python"
    finalized = extrator._finalize_execution_stats(stats, "completed")
    assert finalized["implementation"] == "python"
    assert "elapsed_seconds" in finalized["totals"]
