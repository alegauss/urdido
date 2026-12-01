"""UR83: prepare buys a by_sentence line a sentence at a time and joins its take."""

import json

import pytest

from test_preflight import cut  # noqa: F401  (the preflight fixture)
from test_prepare import prepared  # noqa: F401  (the prepare fixture)
from urdido import prepare, sentences
from urdido.cache import file_hash
from urdido.narration import Takes

REASON = "the second sentence rushed"


@pytest.fixture
def by_sentence(prepared, monkeypatch):  # noqa: F811
    video = prepared.cut
    video.script["outro"]["en"] = "Goodbye now. See you soon."
    video.script["by_sentence"] = ["outro"]
    video.write("script.json", video.script)

    def join(parts, out, breath=sentences.BREATH):
        # The bytes of the parts stand for the audio; the record is the real one.
        prepared.calls.append(("join", out.stem))
        out.write_bytes(b"|".join(p.read_bytes() for p in parts))
        sentences.remember(out, parts, breath)
        out.with_suffix(".words.json").write_text(
            json.dumps({"sha256": file_hash(out), "words": []}), encoding="utf-8"
        )
        return out

    voice, count = prepared.voice, iter(range(1, 100))

    def fresh(root, lines_file, language, service, **kwargs):
        # Each purchase sounds different from the last, as a real one does.
        answer = voice(root, lines_file, language, service, **kwargs)
        for row in answer.get("voiced", []):
            audio = root / row["out"]
            audio.write_bytes(audio.read_bytes() + f" #{next(count)}".encode())
            record = audio.with_name(audio.name + ".prov.json")
            prov = json.loads(record.read_text())
            prov["artefact"]["sha256"] = file_hash(audio)
            record.write_text(json.dumps(prov))
        return answer

    monkeypatch.setattr(prepare, "voice", fresh)
    monkeypatch.setattr(sentences, "join", join)
    monkeypatch.setattr(prepare.media, "seconds", lambda file: 1.0)
    return prepared


def takes(prepared):  # noqa: F811
    return Takes(
        json.loads((prepared.cut.folder / "script.json").read_text("utf-8")),
        str(prepared.cut.folder / "narration"),
    )


def outro(prepared):  # noqa: F811
    return prepared.cut.folder / "narration/en/outro.mp3"


def bought(prepared, **values):  # noqa: F811
    options = {"execute": True, "authorize_take": ["outro"], "max_cost": 0.5, **values}
    return prepare.retaken(prepared.options(**options))


def test_a_plan_prices_each_sentence_of_the_line(by_sentence):
    report = prepare.prepare(by_sentence.options())
    assert by_sentence.calls == []
    keys = [row["key"] for row in report["quote"]["voice"]]
    assert keys == ["outro.s1", "outro.s2"]
    row = next(r for r in report["takes"] if r["take"] == "outro")
    assert row["voice_needed"]


def test_an_authorized_line_is_bought_by_sentence_heard_and_joined(by_sentence):
    report = bought(by_sentence)
    assert by_sentence.calls == [
        ("voice", "outro.s1"),
        ("voice", "outro.s2"),
        ("transcribe", "outro.s1"),
        ("transcribe", "outro.s2"),
        ("join", "outro"),
    ]
    assert {"stage": "join", "take": "outro", "breath": sentences.BREATH} in report[
        "executed"
    ]
    line = takes(by_sentence)
    assert line.current(str(outro(by_sentence)), "en", "Goodbye now. See you soon.")
    s1 = outro(by_sentence).with_name("outro.s1.mp3")
    assert json.loads(sentences.record_of(outro(by_sentence)).read_text("utf-8"))[
        "parts"
    ][0] == {"take": "outro.s1", "sha256": file_hash(s1)}
    bought(by_sentence)
    assert len(by_sentence.calls) == 5  # nothing changed, nothing bought or joined


def test_one_sentence_is_retaken_alone_and_the_line_joined_again(by_sentence):
    bought(by_sentence)
    s1 = outro(by_sentence).with_name("outro.s1.mp3")
    first = s1.read_bytes()
    del by_sentence.calls[:]
    report = bought(by_sentence, retake=["outro.s2"], retake_reason=REASON)
    assert by_sentence.calls == [
        ("voice", "outro.s2"),
        ("transcribe", "outro.s2"),
        ("join", "outro"),
    ]
    assert s1.read_bytes() == first
    retaken = {"take": "outro.s2", "reason": REASON, "status": "bought"}
    assert report["retakes"] == [retaken]
    assert takes(by_sentence).current(
        str(outro(by_sentence)), "en", "Goodbye now. See you soon."
    )


def test_a_changed_breath_joins_again_without_buying(by_sentence):
    bought(by_sentence)
    by_sentence.cut.script["breath"] = 0.6
    by_sentence.cut.write("script.json", by_sentence.cut.script)
    assert not takes(by_sentence).current(
        str(outro(by_sentence)), "en", "Goodbye now. See you soon."
    )
    del by_sentence.calls[:]
    bought(by_sentence)
    assert by_sentence.calls == [("join", "outro")]


def test_a_sentence_the_line_does_not_have_is_refused(by_sentence):
    with pytest.raises(ValueError, match="by_sentence line has"):
        prepare.retaken(by_sentence.options(retake=["outro.s3"], retake_reason=REASON))
    with pytest.raises(ValueError, match="by_sentence line has"):
        prepare.retaken(by_sentence.options(retake=["intro.s1"], retake_reason=REASON))


def test_by_sentence_naming_no_line_is_refused():
    script = {"intro": {}, "outro": {}, "chapters": {}, "by_sentence": ["chapter-9"]}
    with pytest.raises(ValueError, match="by_sentence names chapter-9"):
        Takes(script, "n")
