"""Guards `import pfund_plot` against becoming slow.

The import runs in a fresh interpreter, because once pfund_plot is in `sys.modules`
re-importing it costs nothing and would always pass.
"""

import subprocess
import sys

# `import pfund_plot` takes ~0.8s warm as of 2026-12; most of it is importing panel and
# loading its extensions (setup_panel()). The rest is room for slower machines, e.g. CI
IMPORT_TIME_BUDGET = 2.0  # seconds
NUM_RUNS = 5


def test_import_time_within_budget():
    code = "import time; t = time.perf_counter(); import pfund_plot; print(time.perf_counter() - t)"
    # min() filters out noise, e.g. the first run compiling .pyc files or a busy machine
    import_time = min(
        float(
            subprocess.run(
                [sys.executable, "-c", code], capture_output=True, text=True, check=True
            ).stdout
        )
        for _ in range(NUM_RUNS)
    )
    assert import_time < IMPORT_TIME_BUDGET, (
        f"`import pfund_plot` took {import_time:.3f}s, budget is {IMPORT_TIME_BUDGET}s; "
        "run `python -X importtime -c 'import pfund_plot'` to find the slow import"
    )
