"""A damaged journal record must not hide the rest of a conversation's replay or export."""
from __future__ import annotations

import json

import pytest

from freehand import export, session


@pytest.mark.parametrize("damaged", [b"null\n", b"[]\n", b"42\n", b'{"text":"cut \xe4\xb8'])
def test_valid_conversation_records_survive_a_damaged_journal_entry(tmp_path, damaged):
    saved = session.create(tmp_path, interactive=True)
    log = saved / "log"
    log.mkdir(exist_ok=True)
    records = [
        {"kind": "user", "text": "Please keep this question"},
        {"kind": "assistant", "text": "And keep this answer"},
    ]
    (log / "journal.jsonl").write_bytes(
        b"".join(json.dumps(record).encode() + b"\n" for record in records) + damaged
    )

    timeline = list(export.timeline(saved))
    markdown = session.export_markdown(saved)

    assert [entry["text"] for entry in timeline] == [record["text"] for record in records]
    assert all(record["text"] in markdown for record in records)


def test_corrupt_middle_record_does_not_hide_later_messages(tmp_path):
    saved = session.create(tmp_path, interactive=True)
    log = saved / "log"
    log.mkdir(exist_ok=True)
    (log / "journal.jsonl").write_bytes(
        b'{"kind":"user","text":"first"}\n'
        b'not json \xff\n'
        b'{"kind":"assistant","text":"last"}\n'
    )

    assert [entry["text"] for entry in export.timeline(saved)] == ["first", "last"]
    markdown = session.export_markdown(saved)
    assert "first" in markdown and "last" in markdown
