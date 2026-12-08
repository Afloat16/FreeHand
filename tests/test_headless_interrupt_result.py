import io
import json

from rich.console import Console

from freehand import session, ui


def test_interrupted_headless_json_finishes_with_a_result(tmp_path, monkeypatch):
    directory = session.create(tmp_path, interactive=False)
    output = io.StringIO()

    def interrupted(agent):
        agent.start()
        raise KeyboardInterrupt

    monkeypatch.setattr(ui.Agent, "run", interrupted)
    code, summary = ui.run_headless(directory, console=Console(file=io.StringIO()), json_out=output)

    events = [json.loads(line) for line in output.getvalue().splitlines()]
    assert code == 130 and summary == ""
    assert events[-1]["type"] == "result"
    assert events[-1]["status"] == "interrupted"
    assert events[-1]["session"] == str(directory)
    assert sum(event["type"] == "result" for event in events) == 1
