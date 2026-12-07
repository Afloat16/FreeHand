"""Resuming a trace repairs interrupted appends before recording another request."""
import json

import pytest

from freehand.runtime import calltrace


@pytest.mark.parametrize("filename", ["blobs.jsonl", "requests.jsonl"])
@pytest.mark.parametrize("partial", [b'{"h":"', b'{"text":"\xe4\xbd'])
def test_resuming_does_not_append_to_a_truncated_record(tmp_path, filename, partial):
    first = {"model": "fake", "input": [{"role": "user", "content": "one"}]}
    second = {"model": "fake", "input": first["input"] + [{"role": "user", "content": "two"}]}
    trace = calltrace.Trace(tmp_path)
    trace.request(first, "input", 1)
    with (tmp_path / filename).open("ab") as stream:
        stream.write(partial)
    resumed = calltrace.Trace(tmp_path)
    assert resumed.request(second, "input", 2) == 2
    reader = calltrace.Reader(tmp_path)
    assert reader.body(1) == first and reader.check(1)
    assert reader.body(2) == second and reader.check(2)


def test_a_truncated_blob_is_not_treated_as_already_stored(tmp_path):
    value = {"role": "user", "content": "must survive the next append"}
    digest = calltrace._sha(calltrace._json(value))
    (tmp_path / "blobs.jsonl").write_text(f'{{"h":"{digest}","v":', encoding="utf-8")
    trace = calltrace.Trace(tmp_path)
    body = {"input": [value]}
    trace.request(body, "input", 1)
    assert calltrace.Reader(tmp_path).body(1) == body


@pytest.mark.parametrize("filename", ["blobs.jsonl", "requests.jsonl"])
def test_valid_record_without_final_newline_is_preserved(tmp_path, filename):
    trace = calltrace.Trace(tmp_path)
    body = {"input": [{"role": "user", "content": "kept"}]}
    trace.request(body, "input", 1)
    path = tmp_path / filename
    before = path.read_bytes().rstrip(b"\n")
    path.write_bytes(before)
    resumed = calltrace.Trace(tmp_path)
    resumed.request({"input": body["input"] + [{"role": "user", "content": "next"}]}, "input", 2)
    assert path.read_bytes().startswith(before + b"\n")
    reader = calltrace.Reader(tmp_path)
    assert reader.body(1) == body and reader.check(2)
    assert all(isinstance(json.loads(line), dict) for line in path.read_bytes().splitlines())
