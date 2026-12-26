"""UR90: up to best_of takes of a line, scored, the best kept, with a ledger."""

import json
from pathlib import Path

import pytest

from test_prepare import prepared  # noqa: F401  (the prepare fixture)
from urdido import best, prepare
from urdido.cache import file_hash

CLEAN = {"refused": 0, "cut": 0, "differs": 0, "prosody": 0}


@pytest.fixture
def scored(prepared, monkeypatch):  # noqa: F811
    """Each purchase sounds different, and scores as the test says take n scores."""
    video = prepared.cut
    video.script["outro"]["en"] = "Goodbye now"
    video.script["best_of"] = 3
    video.write("script.json", video.script)
    voice, count = prepared.voice, iter(range(1, 100))

    def fresh(root, lines_file, language, service, **kwargs):
        answer = voice(root, lines_file, language, service, **kwargs)
        for row in answer.get("voiced", []):
            n = next(count)
            audio = root / row["out"]
            audio.write_bytes(f"take {n}".encode())
            record = audio.with_name(audio.name + ".prov.json")
            prov = json.loads(record.read_text())
            prov["artefact"]["sha256"] = file_hash(audio)
            prov["details"]["seed"] = 40 + n
            retake = prov["details"].get("retake")
            if retake:
                # voice.lines stamps each set-aside take with its own time
                old = root / retake["replaced"]
                new = old.with_name(old.name.replace("T120000", f"T12000{n}"))
                old.replace(new)
                Path(str(old) + ".prov.json").replace(Path(str(new) + ".prov.json"))
                retake["replaced"] = new.relative_to(root).as_posix()
            record.write_text(json.dumps(prov))
        return answer

    prepared.scores = {}

    def score(text, words, file, script, language, bounds):
        said = Path(file).read_bytes().decode()
        return prepared.scores.get(said, CLEAN)

    monkeypatch.setattr(prepare, "voice", fresh)
    monkeypatch.setattr(best, "score", score)
    return prepared


def bought(prepared):  # noqa: F811
    return prepare.prepare(
        prepared.options(execute=True, authorize_take=["outro"], max_cost=1.0)
    )


def outro(prepared):  # noqa: F811
    return prepared.cut.folder / "narration/en/outro.mp3"


def test_a_clean_first_take_is_kept_without_another(scored):
    bought(scored)
    assert [c for c in scored.calls if c[0] == "voice"] == [("voice", "outro")]
    ledger = json.loads(outro(scored).with_name("outro.takes.json").read_text("utf-8"))
    assert ledger["why"] == "every check passed"
    assert [row["kept"] for row in ledger["takes"]] == [True]


def test_a_faulty_take_is_bought_again_and_the_best_kept(scored):
    scored.scores = {
        "take 1": {**CLEAN, "cut": 1},
        "take 2": {**CLEAN, "differs": 2},
        "take 3": {**CLEAN, "refused": 1},
    }
    report = bought(scored)
    assert [c for c in scored.calls if c[0] == "voice"] == [("voice", "outro")] * 3
    assert outro(scored).read_bytes() == b"take 2"  # fewest faults by weight
    ledger = json.loads(outro(scored).with_name("outro.takes.json").read_text("utf-8"))
    kept = [row for row in ledger["takes"] if row["kept"]]
    assert kept[0]["file"] == "outro.mp3" and kept[0]["scores"]["differs"] == 2
    assert len(ledger["takes"]) == 3 and ledger["why"] == "the fewest faults: differs 2"
    assert all(row["seed"] is not None for row in ledger["takes"])
    assert sum(1 for e in report["executed"] if e["stage"] == "best_of") == 2
    # the kept take's word times came with it
    words = json.loads(outro(scored).with_suffix(".words.json").read_text("utf-8"))
    assert words["sha256"] == file_hash(outro(scored))


def test_the_ceiling_stops_the_extra_takes(scored):
    scored.scores = {"take 1": {**CLEAN, "cut": 1}}
    prepare.prepare(
        scored.options(execute=True, authorize_take=["outro"], max_cost=0.045)
    )
    # the first take (0.01) and its transcription (0.03) leave no room for another
    assert [c for c in scored.calls if c[0] == "voice"] == [("voice", "outro")]


def test_a_take_in_another_voice_never_competes(tmp_path):
    """UR140: a line whose speaker changed kept an old take of the other voice, which
    scored better, so the program aired the wrong host's voice."""

    def take(name, voice, prompt="Same line"):
        file = tmp_path / name
        file.write_bytes(b"x")
        prov = {"prompt": prompt, "details": {"voice": voice}}
        Path(str(file) + ".prov.json").write_text(json.dumps(prov))
        return file

    audio = take("line.mp3", "rapi")
    same = take("line.retake-20261223T190741.mp3", "rapi")
    take("line.retake-20261223T110203.mp3", "tuki")
    take("line.retake-20261223T110300.mp3", "rapi", prompt="Another line")
    assert best.candidates(audio) == [audio, same]


def test_scores_rank_by_weight_and_a_tie_keeps_the_take_in_place():
    assert best.rank({**CLEAN, "refused": 1}) > best.rank({**CLEAN, "differs": 5})
    assert best.clean(CLEAN) and not best.clean({**CLEAN, "prosody": 1})


def lost(*words, added=(), **faults):
    found = {"missing": [[w, 1.0] for w in words], "added": [list(a) for a in added]}
    return {**CLEAN, "differs": len(words) + len(added), **faults, "found": found}


def test_the_same_word_misheard_twice_buys_no_third_take_ur146(scored):
    scored.scores = {
        "take 1": lost("Fuska", added=[("fuzca", 1.0)]),
        "take 2": lost("Fuska", added=[("fusca", 1.0)]),
    }
    bought(scored)
    assert [c for c in scored.calls if c[0] == "voice"] == [("voice", "outro")] * 2


def test_only_a_repeated_misheard_word_is_the_transcribers():
    first = lost("Fuska", "lago")
    assert best.repeated(lost("Fuska"), first)
    assert not best.repeated(lost("Fuska"), None)
    assert not best.repeated(lost("barco"), first)
    assert not best.repeated(lost("Fuska", cut=1), first)
    # a word said where the line lost none is the take's own
    assert not best.repeated(lost("Fuska", added=[("ah", 6.0)]), first)


def test_the_next_seed_is_past_every_take_of_the_line_ur146(tmp_path):
    """Seed 44 was kept as the best over 45, so each new take was read under 45."""

    def take(name, seed, prompt="Same line"):
        file = tmp_path / name
        file.write_bytes(b"x")
        prov = {"prompt": prompt, "details": {"voice": "v", "take": {"seed": seed}}}
        Path(str(file) + ".prov.json").write_text(json.dumps(prov))
        return file

    audio = take("line.mp3", 44)
    take("line.retake-1.mp3", 45)
    take("line.retake-2.mp3", 90, prompt="Another line")
    assert best.next_seed(audio, 42) == 46
    assert best.next_seed(tmp_path / "none.mp3", 42) == 43
