"""A partial final JSONL write must not poison the trace's later requests after restart."""
from __future__ import annotations

import json

import pytest

from freehand.runtime.calltrace import Reader, Trace


@pytest.mark.parametrize("invalid", [None, {}, [], {"h": [], "v": 1}, {"h": 1, "v": 1}])
def test_resume_skips_json_values_that_are_not_blob_records(tmp_path, invalid):
    trace = Trace(tmp_path)
    first = {"input": [{"role": "user", "content": "first"}]}
    trace.request(first, "input", 1)
    with trace.blobs.open("a") as stream:
        stream.write(json.dumps(invalid) + "\n")

    resumed = Trace(tmp_path)
    assert resumed.request(first, "input", 2) == 2
    reader = Reader(tmp_path)
    assert reader.body(1) == first and reader.body(2) == first
    assert reader.check(1) and reader.check(2)


def test_resume_rewrites_a_blob_with_its_value_missing(tmp_path):
    trace = Trace(tmp_path)
    body = {"input": [{"role": "user", "content": "hello"}]}
    h = trace.put(body["input"][0])
    trace.blobs.write_text(json.dumps({"h": h}) + "\n")

    resumed = Trace(tmp_path)
    resumed.request(body, "input", 1)
    reader = Reader(tmp_path)
    assert reader.body(1) == body and reader.check(1)


@pytest.mark.parametrize("split_utf8", [False, True])
def test_resume_rewrites_a_blob_that_was_cut_off_during_a_crash(tmp_path, split_utf8):
    trace = Trace(tmp_path)
    first = {"input": [{"role": "user", "content": "first"}]}
    trace.request(first, "input", 1)
    before = trace.blobs.stat().st_size
    value = {"role": "user", "content": "你好, second"}
    trace.put(value)
    raw = trace.blobs.read_bytes()
    cut = raw.index("你".encode(), before) + 1 if split_utf8 else len(raw) - 5
    trace.blobs.write_bytes(raw[:cut])

    resumed = Trace(tmp_path)
    second = {"input": [*first["input"], value]}
    assert resumed.request(second, "input", 2) == 2
    reader = Reader(tmp_path)
    assert reader.body(1) == first and reader.body(2) == second
    assert reader.check(1) and reader.check(2)


def test_resume_separates_a_partial_request_from_the_next_complete_request(tmp_path):
    trace = Trace(tmp_path)
    first = {"input": [{"role": "user", "content": "first"}]}
    trace.request(first, "input", 1)
    before = trace.requests.stat().st_size
    trace.request({"input": [*first["input"], {"role": "user", "content": "lost request"}]}, "input", 2)
    trace.requests.write_bytes(trace.requests.read_bytes()[:before + 70])

    resumed = Trace(tmp_path)
    second = {"input": [*first["input"], {"role": "user", "content": "after restart"}]}
    assert resumed.request(second, "input", 3) == 2
    reader = Reader(tmp_path)
    assert sorted(reader.requests) == [1, 2]
    assert reader.body(2) == second and reader.check(2)


def test_complete_record_without_final_newline_is_kept_before_appending(tmp_path):
    trace = Trace(tmp_path)
    first = {"input": [{"role": "user", "content": "first"}]}
    trace.request(first, "input", 1)
    for path in (trace.blobs, trace.requests):
        path.write_bytes(path.read_bytes().removesuffix(b"\n"))

    resumed = Trace(tmp_path)
    second = {"input": [*first["input"], {"role": "user", "content": "second"}]}
    assert resumed.request(second, "input", 2) == 2
    reader = Reader(tmp_path)
    assert reader.body(1) == first and reader.body(2) == second
    assert reader.check(1) and reader.check(2)
