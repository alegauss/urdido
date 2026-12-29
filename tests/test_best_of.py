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


def set_aside(audio, name, heard, seed, **prov):
    """A take beside `audio` with its word times, as a retake leaves it."""
    file = audio.with_name(name)
    file.write_bytes(name.encode())
    kept = json.loads(Path(str(audio) + ".prov.json").read_text())
    kept["artefact"] = {"sha256": file_hash(file)}
    kept["details"] = {**kept["details"], "seed": seed}
    Path(str(file) + ".prov.json").write_text(json.dumps({**kept, **prov}))
    words = [
        {"text": word, "start": n * 0.4, "end": n * 0.4 + 0.3}
        for n, word in enumerate(heard.split())
    ]
    file.with_suffix(".words.json").write_text(
        json.dumps({"sha256": file_hash(file), "words": words})
    )
    return file


@pytest.fixture
def refused(prepared, monkeypatch):  # noqa: F811
    """A line whose name was heard another way in both of its takes on disk."""
    video = prepared.cut
    video.script["outro"]["en"] = "Play Mewseum"
    video.script["pronounce"] = {"en": {"Mewseum": "Miuzeum"}}
    video.write("script.json", video.script)
    bought(prepared)
    monkeypatch.setattr(best.prosody, "check", lambda *args, **kwargs: [])
    set_aside(outro(prepared), "outro.retake-1.mp3", "Play Museum", 43)
    set_aside(
        outro(prepared), "outro.retake-2.mp3", "Play Mewseum", 44, prompt="Another"
    )
    prepared.calls.clear()
    return prepared


def test_a_take_on_disk_the_lexicon_now_passes_is_put_in_place_ur156(refused, capsys):
    first = outro(refused).read_bytes()
    report = bought(refused)
    assert outro(refused).read_bytes() == first  # refused both, so nothing moves
    refused.cut.script["lexicon"] = {"Mewseum": {"also": ["Museum"]}}
    refused.cut.write("script.json", refused.cut.script)
    report = bought(refused)
    assert refused.calls == []  # no voice and no hearing
    assert outro(refused).read_bytes() == b"outro.retake-1.mp3"
    moved = [e for e in report["executed"] if e["stage"] == "take_from_disk"]
    assert moved[0]["was"] == "outro.retake-1.mp3" and moved[0]["of"] == 2
    assert moved[0]["refused_in_place"] == ["Mewseum"]
    row = next(r for r in report["takes"] if r["take"] == "outro")
    assert row["voice_current"] and not row["heard"]["refused"]
    assert "outro now has a take already on disk" in capsys.readouterr().out
    # the next run finds nothing to do, and the plan alone moves nothing
    assert not bought(refused)["executed"]


def test_a_plan_never_moves_a_take_ur156(refused):
    refused.cut.script["lexicon"] = {"Mewseum": {"also": ["Museum"]}}
    refused.cut.write("script.json", refused.cut.script)
    first = outro(refused).read_bytes()
    prepare.prepare(refused.options())
    assert outro(refused).read_bytes() == first


def test_the_ledger_says_what_a_change_let_pass_ur156(tmp_path):
    audio = tmp_path / "line.mp3"
    was = {**CLEAN, "refused": 2, "found": {"refused": ["Mewseum", "Steam"]}}
    now = {**CLEAN, "refused": 1, "found": {"refused": ["Steam"]}}
    file = tmp_path / "line.retake-1.mp3"
    assert best.cleared(audio, file, now) == []
    best.ledger(audio, "x", None, [(audio, was), (file, was)], audio)
    assert best.cleared(audio, file, now) == ["Mewseum"]


def test_a_take_read_with_another_instruction_never_competes_ur156(tmp_path):
    def take(name, instruct):
        file = tmp_path / name
        prov = {"prompt": "Same", "details": {"voice": "v", "take": instruct}}
        Path(str(file) + ".prov.json").write_text(json.dumps(prov))
        file.write_bytes(b"x")
        return file

    audio = take("line.mp3", {"seed": 1, "instruct": "calm"})
    same = take("line.retake-1.mp3", {"seed": 2, "instruct": "calm"})
    take("line.retake-2.mp3", {"seed": 3, "instruct": "shout"})
    assert best.candidates(audio) == [audio, same]


def test_a_refused_name_says_what_was_heard_over_every_take_ur157(refused, capsys):
    set_aside(outro(refused), "outro.retake-3.mp3", "Play museum.", 45)
    set_aside(outro(refused), "outro.retake-4.mp3", "Play Miuzeum", 46)
    capsys.readouterr()
    report = prepare.prepare(refused.options())
    row = next(r for r in report["needs_review"] if r["status"] == "misheard")
    # the take in place heard one word for the whole line, the last one said it right
    assert row["instead"] == {"Museum": 2, "Uôrdpress": 1} and row["takes"] == 4
    assert row["change"] == "pronounce"
    assert (
        'prepare: outro: "Mewseum" not heard: "Museum" 2, "Uôrdpress" 1, in 4 takes; '
        "the voice says it wrong" in capsys.readouterr().out
    )


def test_what_was_heard_names_the_door_ur157():
    def way(script=None, **forms):
        entry = {"takes": 4, "heard": forms}
        return best.door("Mewseum", entry, script or {})

    assert way(Museum=3) == "lexicon"
    assert way(Museum=1) is None  # one take says nothing about the next
    assert way(miozião=2, Museum=1) == "pronounce"
    assert way(nothing=3) == "pronounce"
    # a form the lexicon refuses is the voice's fault, however stable
    assert way({"lexicon": {"Mewseum": {"refused": ["museum"]}}}, Museum=3) == (
        "pronounce"
    )
    assert best.told("Steam", {"takes": 1, "heard": {"nothing": 1}}, {}) == (
        '"Steam" not heard: nothing 1, in 1 take'
    )


def misheard(name="Mewseum", as_="Museum", at=1.0, **faults):
    found = {
        "refused": [name],
        "refused_at": [at],
        "missing": [],
        "added": [[as_, at]],
        "prosody": [],
    }
    return {**CLEAN, "refused": 1, "differs": 1, **faults, "found": found}


def test_only_the_same_name_lost_three_times_alone_stops_the_buying_ur159():
    three = [misheard(), misheard(as_="miozião"), misheard(name="Mewseum,")]
    assert best.lost_names(three) == ["Mewseum"]
    assert best.lost_names(three[:2]) == []
    # only the last three count, and all three must have lost it
    assert best.lost_names([CLEAN | {"found": {"refused": []}}, *three]) == ["Mewseum"]
    assert best.lost_names([*three[:2], misheard(name="Steam")]) == []
    # a fault a seed can mend keeps the line open
    assert best.lost_names([*three[:2], misheard(cut=1)]) == []
    assert best.lost_names([*three[:2], misheard(prosody=1)]) == []
    away = misheard()
    away["found"]["added"].append(["ah", 7.0])
    assert best.lost_names([*three[:2], away]) == []


def test_a_name_lost_in_three_takes_over_runs_buys_no_more_ur159(
    refused, monkeypatch, capsys
):
    refused.cut.script["best_of"] = 5
    refused.cut.write("script.json", refused.cut.script)
    set_aside(outro(refused), "outro.retake-3.mp3", "Play Museum", 45)
    seconds = iter(range(100))

    def read_now(root, lines_file, language, service, **kwargs):
        answer = refused.voice(root, lines_file, language, service, **kwargs)
        for row in answer["voiced"]:
            n = next(seconds)
            (root / row["out"]).write_bytes(f"read {n}".encode())
            record = Path(str(root / row["out"]) + ".prov.json")
            prov = json.loads(record.read_text())
            prov["produced_at"] = f"2026-12-28T12:00:{n:02}Z"
            prov["artefact"]["sha256"] = file_hash(root / row["out"])
            record.write_text(json.dumps(prov))
        return answer

    def hears(audio, language, **kwargs):
        words = [
            {"text": "Play", "start": 0.0, "end": 0.3},
            {"text": "miozião", "start": 0.4, "end": 0.9},
        ]
        audio.with_suffix(".words.json").write_text(
            json.dumps({"sha256": file_hash(audio), "words": words})
        )
        return f"transcribed {audio.stem}: 2 words"

    monkeypatch.setattr(prepare, "voice", read_now)
    monkeypatch.setattr(prepare, "transcribe", hears)
    # an explicit retake opens the line: it buys the take asked for, and no other
    report = prepare.prepare(
        refused.options(execute=True, authorize_take=["outro"], max_cost=1.0),
        retake=["outro"],
        reason="the name is wrong",
    )
    assert [c for c in refused.calls if c[0] == "voice"] == [("voice", "outro")]
    stopped = [e for e in report["executed"] if e["stage"] == "stopped_buying"]
    assert stopped[0]["names"] == ["Mewseum"] and stopped[0]["takes"] == 4
    assert stopped[0]["instead"]["Mewseum"]["miozião"] == 1
    assert "outro: no more takes bought, the last 3 were" in capsys.readouterr().out
