"""The codex-bot Reviewer resolves only its own reply-free author-note threads.

Runs the jq filter exactly as written in codex-bot-review.md against sample threads,
so an edit that would resolve a human conversation fails here."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "skills/super-board/references/codex-bot-review.md"
NOTE = "<!-- super-board:author-note v1 key=file-summary -->\n**Purpose:** x"


def _filter():
    m = re.search(r"jq -r --arg me \"\$ME\" '(.*?)' \\", DOC.read_text(encoding="utf-8"), re.S)
    assert m, "codex-bot-review.md lost its note-resolve jq filter"
    return m.group(1)


def _thread(tid, resolved, comments):
    return {"id": tid, "isResolved": resolved,
            "comments": {"totalCount": len(comments), "nodes": comments[:1]}}


@pytest.mark.skipif(shutil.which("jq") is None, reason="jq not installed")
def test_only_own_reply_free_open_notes_are_selected():
    me, other = {"login": "board"}, {"login": "someone"}
    threads = [
        _thread("own-note", False, [{"author": me, "body": NOTE}]),
        _thread("own-note-with-reply", False, [{"author": me, "body": NOTE}, {"author": other, "body": "why?"}]),
        _thread("already-resolved", True, [{"author": me, "body": NOTE}]),
        _thread("others-note", False, [{"author": other, "body": NOTE}]),
        _thread("own-finding", False, [{"author": me, "body": "[reviewer] [report] fixed"}]),
    ]
    payload = {"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": threads}}}}}
    out = subprocess.run(["jq", "-r", "--arg", "me", "board", _filter()], input=json.dumps(payload),
                         capture_output=True, text=True, check=True).stdout.split()
    assert out == ["own-note"]


def test_exception_is_scoped_to_codex_bot_in_the_notes_rule():
    text = (ROOT / "skills/super-board/references/pr-author-notes.md").read_text(encoding="utf-8")
    assert 'pr_review: "codex-bot"' in text and "Resolve the note threads" in text
