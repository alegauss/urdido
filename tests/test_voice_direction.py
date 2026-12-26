"""UR113: a VoiceStudio voice read with a fixed seed and its line's direction as an
instruction; a take bought again steps the seed and keeps the one that passed."""

import json
from pathlib import Path

import pytest

from test_best_of import CLEAN
from test_prepare import prepared  # noqa: F401  (the prepare fixture)
from urdido import best, prepare
from urdido.cache import file_hash
from urdido.narration import Takes

REASON = "the last word was cut"


def script(**extra):
    return {
        "voice": "profile-ana",
        "model": "voxcpm2",
        "intro": {"en": "Hello there."},
        "chapters": {},
        "outro": {"en": "Ready to play?"},
        **extra,
    }


def test_an_instructed_voice_takes_its_direction_beside_the_text(tmp_path):
    takes = Takes(
        script(
            direct="instruct",
            question="rising, as a real question",
            directions={"intro": "warm, smiling"},
        ),
        str(tmp_path),
    )
    assert takes.said("intro", "en", "Hello there.") == "Hello there."
    assert takes.instruct("intro", "Hello there.") == "warm, smiling"
    # a question with no direction of its own is read with the voice's question
    assert takes.instruct("outro", "Ready to play?") == "rising, as a real question"


def test_a_bracketed_voice_keeps_its_direction_in_the_text(tmp_path):
    takes = Takes(
        script(directions={"intro": "warm"}, question="rising"), str(tmp_path)
    )
    assert takes.said("intro", "en", "Hello there.") == "[warm] Hello there."
    assert takes.instruct("outro", "Ready to play?") is None


@pytest.mark.parametrize(
    "voice, message",
    [
        ({"seed": -1}, "seed = -1"),
        ({"seed": 1.5}, "seed = 1.5"),
        ({"direct": "loud"}, "direct = 'loud'"),
    ],
)
def test_a_malformed_direction_is_refused_by_name(tmp_path, voice, message):
    with pytest.raises(ValueError, match=message):
        Takes(script(**voice), str(tmp_path))
    speaker = {"speakers": {"ana": {"voice": "p", **voice}}}
    with pytest.raises(ValueError, match="speaker ana"):
        Takes(script(**speaker), str(tmp_path))


def test_a_stepped_seed_is_kept_while_the_declared_one_is_unchanged(tmp_path):
    takes = Takes(script(seed=7), str(tmp_path))
    assert takes.seed_of("outro", "en") == 7
    takes.keep_seed("outro", "en", 9)
    assert takes.seed_of("outro", "en") == 9
    # a new declared seed starts again from itself
    assert Takes(script(seed=3), str(tmp_path)).seed_of("outro", "en") == 3
    takes.keep_seed("outro", "en", 7)
    assert json.loads((tmp_path / "seeds.json").read_text("utf-8")) == {}


@pytest.fixture
def directed(prepared, monkeypatch):  # noqa: F811
    """voice.lines on VoiceStudio: each take records the seed and instruction it was
    read with as `details.take`, and the lines files are kept to read."""
    video = prepared.cut
    video.script.update(seed=7, direct="instruct", directions={"outro": "slow, final"})
    video.write("script.json", video.script)
    voice, sent = prepared.voice, []

    def studio(root, lines_file, language, service, **kwargs):
        payload = json.loads(Path(lines_file).read_text("utf-8"))
        sent.append(payload)
        answer = voice(root, lines_file, language, service, **kwargs)
        for row in answer.get("voiced", []):
            line = next(one for one in payload["lines"] if one["key"] == row["key"])
            audio = root / row["out"]
            audio.write_bytes(f"seed {line.get('seed')}".encode())
            record = Path(str(audio) + ".prov.json")
            prov = json.loads(record.read_text())
            prov["artefact"]["sha256"] = file_hash(audio)
            prov["details"]["take"] = {
                k: line[k] for k in ("seed", "instruct") if k in line
            }
            record.write_text(json.dumps(prov))
        return answer

    monkeypatch.setattr(prepare, "voice", studio)
    prepared.sent = sent
    return prepared


def outro(prepared):  # noqa: F811
    return prepared.cut.folder / "narration/en/outro.mp3"


def kept(prepared):  # noqa: F811
    return json.loads((prepared.cut.folder / "narration/seeds.json").read_text("utf-8"))


def buy(prepared, **options):  # noqa: F811
    return prepare.retaken(
        prepared.options(
            execute=True, authorize_take=["outro"], max_cost=1.0, **options
        )
    )


def test_each_line_is_sent_with_its_seed_and_instruction(directed):
    prepare.prepare(directed.options(take=["outro"]))
    (line,) = directed.sent[0]["lines"]
    assert line["seed"] == 7 and line["instruct"] == "slow, final"
    assert not line["text"].startswith("[")


def test_a_take_read_under_another_seed_is_not_current(directed):
    buy(directed, take=["outro"])
    takes = Takes(directed.cut.script, str(directed.cut.folder / "narration"))
    text = takes.text_of("outro", "en")
    assert takes.current(str(outro(directed)), "en", text)
    directed.cut.script["seed"] = 8
    assert not takes.current(str(outro(directed)), "en", text)


def test_a_retake_steps_the_seed_and_keeps_the_one_that_passed(directed):
    buy(directed, take=["outro"])
    assert outro(directed).read_bytes() == b"seed 7"
    buy(directed, take=["outro"], retake=["outro"], retake_reason=REASON)
    assert outro(directed).read_bytes() == b"seed 8"
    assert kept(directed) == {"en/outro": {"base": 7, "seed": 8}}
    # the take read with the stepped seed stays current, so nothing is bought again
    directed.calls.clear()
    report = prepare.prepare(directed.options(take=["outro"]))
    assert directed.sent[-1]["lines"][0]["seed"] == 8
    assert not next(r for r in report["takes"] if r["take"] == "outro")["voice_needed"]


def test_best_of_buys_a_cut_take_again_under_the_next_seed(directed, monkeypatch):
    directed.cut.script["best_of"] = 2
    directed.cut.write("script.json", directed.cut.script)

    def score(text, words, file, script, language, bounds):
        return {**CLEAN, "cut": 1} if Path(file).read_bytes() == b"seed 7" else CLEAN

    monkeypatch.setattr(best, "score", score)
    buy(directed, take=["outro"])
    seeds_sent = [
        line["seed"] for payload in directed.sent for line in payload["lines"]
    ]
    assert seeds_sent[-1] == 8
    assert outro(directed).read_bytes() == b"seed 8"
    assert kept(directed) == {"en/outro": {"base": 7, "seed": 8}}


def test_a_retake_is_heard_and_scored_against_the_take_it_replaces_ur152(
    directed, monkeypatch
):
    """Its seed was not the kept one, so it was never heard and the old take stayed."""
    directed.cut.script["best_of"] = 3
    directed.cut.write("script.json", directed.cut.script)

    def score(text, words, file, script, language, bounds):
        good = Path(file).read_bytes() == b"seed 8"
        return CLEAN if good else {**CLEAN, "prosody": 1}

    monkeypatch.setattr(best, "score", lambda *a: CLEAN)
    buy(directed, take=["outro"])
    monkeypatch.setattr(best, "score", score)
    directed.calls.clear()
    buy(directed, take=["outro"], retake=["outro"], retake_reason=REASON)
    assert ("transcribe", "outro") in directed.calls
    assert outro(directed).read_bytes() == b"seed 8"
    assert kept(directed) == {"en/outro": {"base": 7, "seed": 8}}


def test_an_unknown_exactness_is_refused_by_name_ur153(tmp_path):
    Takes(script(exactness="exact"), str(tmp_path))
    with pytest.raises(ValueError, match="exactness = 'loose'"):
        Takes(script(exactness="loose"), str(tmp_path))
