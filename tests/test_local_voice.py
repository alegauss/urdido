"""UR75: narration from a voice on this machine, which costs time and not money."""

import json

import pytest

from test_preflight import cut  # noqa: F401  (the preflight fixture)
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


def test_a_priced_service_still_needs_max_cost(prepared):  # noqa: F811
    prepared.cut.script["outro"]["en"] = "Changed"
    prepared.cut.write("script.json", prepared.cut.script)
    with pytest.raises(RecordingRefused, match="max-cost"):
        prepare.prepare(prepared.options(execute=True, authorize_take=["outro"]))
