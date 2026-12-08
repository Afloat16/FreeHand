"""Cumulative Codex counters belong to the model that earned each increment."""
import json

import pytest

from freehand import stats


@pytest.mark.parametrize("last_model", ["first", "second"])
def test_codex_model_changes_do_not_reprice_the_whole_rollout(tmp_path, monkeypatch, last_model):
    monkeypatch.setattr(stats, "PRICING", {
        "first": {"input": 1, "cached_input": .1, "output": 2},
        "second": {"input": 3, "cached_input": .2, "output": 4},
    })
    events = [
        {"type": "turn_context", "payload": {"model": "first"}},
        {"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {
            "input_tokens": 100, "cached_input_tokens": 20, "output_tokens": 10}}}},
        {"type": "turn_context", "payload": {"model": last_model}},
        {"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {
            "input_tokens": 150, "cached_input_tokens": 30, "output_tokens": 30}}}},
    ]
    (tmp_path / "rollout-switch.jsonl").write_text("\n".join(map(json.dumps, events)) + "\n")
    totals = {}
    stats.codex(0, totals, root=tmp_path)

    if last_model == "first":
        assert totals["Codex|first"].input == 150
        assert totals["Codex|first"].calls == 2
    else:
        first, second = totals["Codex|first"], totals["Codex|second"]
        assert (first.calls, first.input, first.cached, first.output) == (1, 100, 20, 10)
        assert (second.calls, second.input, second.cached, second.output) == (1, 50, 10, 20)
        assert first.cost == pytest.approx(102)
        assert second.cost == pytest.approx(202)
    assert sum(value.input for value in totals.values()) == 150
    assert sum(value.output for value in totals.values()) == 30


@pytest.mark.parametrize("model", [{"name": "unknown"}, ["unknown"]])
def test_codex_keeps_malformed_model_values_reportable(tmp_path, model):
    events = [
        {"type": "turn_context", "payload": {"model": model}},
        {"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {
            "input_tokens": 7, "output_tokens": 3}}}},
    ]
    (tmp_path / "rollout-unknown.jsonl").write_text("\n".join(map(json.dumps, events)) + "\n")
    totals = {}
    stats.codex(0, totals, root=tmp_path)
    actual = totals[f"Codex|{model}"]
    assert (actual.calls, actual.input, actual.output, actual.unpriced) == (1, 7, 3, 7)
