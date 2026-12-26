"""UR75: narration from a voice on this machine, which costs time and not money."""

import json

import pytest

from test_prepare import prepared  # noqa: F401  (the prepare fixture)
from urdido import narration_words, prepare, providers
from urdido.sources.model import RecordingRefused


@pytest.fixture
def local(prepared, monkeypatch):  # noqa: F811
    prepared.config.write_text(
        '[service.voicestudio]\nbase="http://127.0.0.1:3900"\nadapter="voicestudio"\n'
    )
    script = prepared.cut.script
    script.update(voice="profile-tuki", model="voxcpm2")
    script["outro"]["en"] = "Goodbye now"
    prepared.cut.write("script.json", script)
    voice = prepared.voice

    def timed(root, lines_file, language, service, **kwargs):
        # As voice.lines plans a free local service: every take at zero, with seconds.
        assert service == "voicestudio"
        answer = voice(root, lines_file, language, service, **kwargs)
        for row in answer["voice"]:
            row.update(price=0.0, seconds=4.0)
        answer.update(unit=None, price=0.0)
        return answer

    heard = []

    def speech(root, take, text):
        heard.append((take, text))
        return [
            {"text": "Goodbye", "start": 0.1, "end": 0.5},
            {"text": "now", "start": 0.6, "end": 0.9},
        ]

    monkeypatch.setattr(prepare, "voice", timed)
    monkeypatch.setattr(prepare, "transcribe", narration_words.transcribe)
    monkeypatch.setattr(providers, "heard", speech)
    prepared.heard = heard
    return prepared


def test_a_free_voice_is_planned_by_time_not_price(local):
    report = prepare.prepare(local.options(service="voicestudio"))
    assert report["free"] and report["voice_estimate"] == 0
    assert report["voice_seconds"] == 8.0  # intro and outro, 4 s each
    assert local.calls == []


def test_a_free_voice_needs_no_max_cost_and_is_heard_here(local):
    report = prepare.prepare(
        local.options(service="voicestudio", execute=True, authorize_take=["outro"])
    )
    assert ("voice", "outro") in local.calls
    assert local.heard == [("narration/en/outro.mp3", "Goodbye now")]
    record = json.loads(
        (local.cut.folder / "narration/en/outro.words.json").read_text("utf-8")
    )
    assert record["service"] == "local speech"
    assert [w["text"] for w in record["words"]] == ["Goodbye", "now"]
    assert report["estimated_spent"] == 0
    assert report["estimate_ceiling"] is None


def second(local, monkeypatch, answer):
    """The first transcriber mishears the line; the second is asked by its name."""
    asked = []

    def speech(root, take, text, transcriber=None):
        asked.append(transcriber)
        if transcriber:
            return answer()
        return [{"text": "Goodbyte", "start": 0.1, "end": 0.9}]

    monkeypatch.setattr(providers, "heard", speech)
    local.cut.script["second_hearing"] = "large-v3-turbo"
    local.cut.write("script.json", local.cut.script)
    report = prepare.prepare(
        local.options(service="voicestudio", execute=True, authorize_take=["outro"])
    )
    record = local.cut.folder / "narration/en/outro.words.json"
    words = json.loads(record.read_text("utf-8"))["words"]
    stage = next(e for e in report["executed"] if e["stage"] == "second_hearing")
    return asked, [w["text"] for w in words], stage


def test_a_faulted_take_has_a_second_hearing_ur150(local, monkeypatch):
    def right():
        return [
            {"text": "Goodbye", "start": 0.1, "end": 0.5},
            {"text": "now", "start": 0.6, "end": 0.9},
        ]

    asked, words, stage = second(local, monkeypatch, right)
    assert asked == [None, "large-v3-turbo"]
    assert words == ["Goodbye", "now"] and stage["kept"]


def test_a_second_transcriber_that_cannot_run_leaves_the_first(local, monkeypatch):
    def refused():
        raise providers.ProviderRefused("sound.speech refused: no such model")

    _, words, stage = second(local, monkeypatch, refused)
    assert words == ["Goodbyte"] and "no such model" in stage["failed"]


def test_a_priced_service_still_needs_max_cost(prepared):  # noqa: F811
    prepared.cut.script["outro"]["en"] = "Changed"
    prepared.cut.write("script.json", prepared.cut.script)
    with pytest.raises(RecordingRefused, match="max-cost"):
        prepare.prepare(prepared.options(execute=True, authorize_take=["outro"]))
