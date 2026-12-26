"""UR150: a take the first transcriber faults is heard by a second one."""

import json

import pytest

from test_prepare import prepared  # noqa: F401
from urdido import providers, takelog
from urdido.cache import file_hash
from urdido.heard import compare
from urdido.narration_words import second_opinion

LINE = "Um castelo com plataforma no Ubermosh."


def said(text):
    return [
        {"text": w, "start": i * 0.5, "end": i * 0.5 + 0.4}
        for i, w in enumerate(text.split())
    ]


@pytest.fixture
def take(tmp_path):
    audio = tmp_path / "chapter-1.mp3"
    audio.write_bytes(b"take")

    def heard(first, second):
        record = {"sha256": file_hash(audio), "service": "local", "words": said(first)}
        audio.with_suffix(".words.json").write_text(json.dumps(record), "utf-8")
        calls = []

        def hear():
            calls.append(1)
            return said(second)

        answer = second_opinion(audio, lambda words: compare(LINE, words), hear)
        kept = json.loads(audio.with_suffix(".words.json").read_text("utf-8"))
        return answer, " ".join(w["text"] for w in kept["words"]), len(calls)

    heard.audio = audio
    return heard


def test_the_transcript_with_fewer_faults_is_kept(take):
    answer, kept, _ = take("Um castelo completa forma no Ubermosh.", LINE)
    assert kept == LINE and answer["kept"] and answer["both"] == []


def test_a_worse_second_hearing_changes_nothing_and_names_what_both_lost(take):
    first = "Um castelo com plataforma no bermos."
    answer, kept, _ = take(first, "Um mosh.")
    assert kept == first and not answer["kept"]
    assert answer["both"] == ["Ubermosh."]
    assert takelog.second_hearing(take.audio)["both"] == ["Ubermosh."]


def test_a_take_heard_right_has_no_second_hearing(take):
    answer, _, calls = take(LINE, LINE)
    assert answer is None and calls == 0


def test_the_second_transcriber_reaches_the_provider(monkeypatch, tmp_path):
    sent = []

    def operation(name, root, **parameters):
        sent.append(parameters)
        return {"words": [{"word": "Oi", "start": 0, "end": 0.3}]}

    monkeypatch.setattr(providers._provider, "operation", operation)
    providers.Heard(tmp_path, "a.mp3", "Oi")("a.mp3", b"", "por")
    providers.Heard(tmp_path, "a.mp3", "Oi", "large-v3-turbo")("a.mp3", b"", "por")
    assert "transcriber" not in sent[0]
    assert sent[1]["transcriber"] == "large-v3-turbo"
