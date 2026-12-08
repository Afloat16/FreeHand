"""User shell commands retain the visible head and tail instead of every output chunk."""
import shlex
import sys

import pytest

from freehand import inputs
from freehand.runtime.agent import truncate_middle


@pytest.mark.parametrize("limit", [1, 101, 40_000])
def test_live_shell_capture_is_bounded_and_preserves_unicode_truncation(tmp_path, limit):
    class MeasuredOutput(list):
        peak = 0

        def append(self, chunk):
            super().append(chunk)
            self.peak = max(self.peak, sum(map(len, self)))

    output = MeasuredOutput()
    code = "import sys; sys.stdout.buffer.write(('开始' + '中' * 400_000 + '结束').encode() + b'\\xff'); sys.exit(3)"
    command = f"{shlex.quote(sys.executable)} -c {shlex.quote(code)}"
    rc, text = inputs.run_shell(command, tmp_path, max_chars=limit, output=output)

    assert rc == 3
    assert text == truncate_middle("开始" + "中" * 400_000 + "结束\ufffd", limit, None)
    assert inputs.shown_so_far(output).endswith("结束\ufffd")
    assert output.peak <= 200_000 + 65_536
    assert sum(map(len, output)) <= 200_000


def test_short_shell_output_is_unchanged(tmp_path):
    assert inputs.run_shell("printf 'hello\\nworld\\n'", tmp_path) == (0, "hello\nworld\n")
