"""UR158: spellings of a name read, heard and compared before the script has one."""

import json
from pathlib import Path

import pytest

from test_prepare import prepared  # noqa: F401  (the prepare fixture)
from urdido import cli, spell
from urdido.cache import file_hash
from urdido.narration import Takes
from urdido.sources.model import RecordingRefused


def said(text):
    return [
        {"text": word, "start": n * 0.4, "end": n * 0.4 + 0.3}
        for n, word in enumerate(text.split())
    ]


@pytest.fixture
def named(prepared, monkeypatch):  # noqa: F811
    """A script that says Mewseum, a voice whose clips hold what was sent, and a
    transcriber that hears only one spelling right."""
    video = prepared.cut
    video.script["outro"]["en"] = "Play Mewseum today. Mewseum is a museum of cats."
    video.script["pronounce"] = {"en": {"Mewseum": "Miuzeum"}}
    video.script["seed"] = 42
    video.write("script.json", video.script)
    reads = []

    def voice(root, lines_file, language, service, *, keys=None, spend=False):
        payload = json.loads(Path(lines_file).read_text("utf-8"))
        planned = []
        for line in payload["lines"]:
            audio = root / payload["out"].format(locale=language, key=line["key"])
            if audio.is_file():
                continue
            planned.append({"key": line["key"], "price": 0.01})
            if spend:
                reads.append((line["text"], line["seed"]))
                audio.parent.mkdir(parents=True, exist_ok=True)
                audio.write_text(f"{line['text']}|{line['seed']}", encoding="utf-8")
        return {"voice": planned, "unit": "USD", "spent": spend}

    def transcribe(audio, language, **kwargs):
        text = audio.read_text("utf-8").split("|")[0]
        # what the transcriber writes for each spelling
        text = text.replace("Miuzíam", "Mewseum").replace("Miuzeum", "Miozião")
        audio.with_suffix(".words.json").write_text(
            json.dumps({"sha256": file_hash(audio), "words": said(text)}),
            encoding="utf-8",
        )

    monkeypatch.setattr(spell, "voice", voice)
    monkeypatch.setattr(spell, "transcribe", transcribe)
    monkeypatch.setattr(spell.media, "seconds", lambda file: 1.0)

    def run(*more):
        args = ["spell", str(video.declaration), "--language", "en"]
        return cli.main([*args, "--name", "Mewseum", *more])

    prepared.reads, prepared.run = reads, run
    return prepared


def answer(named):
    file = named.cut.folder / ".polyweave/urdido/spell/Mewseum.en.json"
    return json.loads(file.read_text("utf-8"))


def test_the_plan_prices_the_reads_and_reads_nothing(named, capsys):
    assert named.run("--try", "Miuzíam") == 0
    out = capsys.readouterr().out
    # the declared spelling is read too: 2 spellings, 2 sentences, 3 seeds
    assert "spellings 2, sentences 2, reads of each 3: 12 to read, 0.12 USD" in out
    assert "nothing read" in out and named.reads == []


def test_each_spelling_says_how_many_reads_passed_and_what_was_heard(named, capsys):
    script = (named.cut.folder / "script.json").read_bytes()
    takes = sorted((named.cut.folder / "narration").rglob("*"))
    assert named.run("--try", "Miuzíam", "--execute", "--max-cost", "1") == 0
    best, declared = answer(named)["spellings"]
    assert (best["spelling"], best["passed"], best["reads"]) == ("Miuzíam", 6, 6)
    assert best["heard"] == {} and not best["declared"]
    assert declared["declared"] and declared["passed"] == 0
    assert declared["heard"] == {"Miozião": 6}
    assert {seed for _, seed in named.reads} == {42, 43, 44}
    out = capsys.readouterr().out
    assert '"Miuzeum" (declared): 0 of 6 passed; heard instead: "Miozião" 6' in out
    assert all(clip["file"] in out for clip in best["clips"])
    # neither the script nor the takes are touched, and no lock is left
    assert (named.cut.folder / "script.json").read_bytes() == script
    assert sorted((named.cut.folder / "narration").rglob("*")) == takes
    assert not (named.cut.folder / ".polyweave/prepare/EXECUTING.lock").exists()
    # a second run finds every clip read
    named.reads.clear()
    assert named.run("--try", "Miuzíam", "--execute", "--max-cost", "1") == 0
    assert named.reads == []


def test_a_priced_service_is_bounded(named):
    args = [str(named.cut.declaration), "--language", "en", "--name", "Mewseum"]
    with pytest.raises(RecordingRefused, match="needs --max-cost"):
        spell.main([*args, "--execute"])
    with pytest.raises(RecordingRefused, match="exceeds --max-cost"):
        spell.main([*args, "--execute", "--max-cost", "0.01"])
    assert named.reads == []


def test_a_sentence_is_given_or_found_in_the_script(named):
    args = [str(named.cut.declaration), "--language", "en"]
    with pytest.raises(ValueError, match="no line of the script says Dolmen"):
        spell.main([*args, "--name", "Dolmen"])
    with pytest.raises(ValueError, match="does not say Dolmen"):
        spell.main([*args, "--name", "Dolmen", "--sentence", "Play it."])
    assert spell.main([*args, "--name", "Dolmen", "--sentence", "Play Dolmen."]) == 0
    takes = Takes(named.cut.script, str(named.cut.folder / "narration"))
    assert spell.sentences_of(takes, "Mewseum", "en") == [
        ("outro", "Play Mewseum today."),
        ("outro", "Mewseum is a museum of cats."),
    ]


def test_a_name_of_two_words_is_judged_word_by_word():
    name = "Mullet Madjack"
    row = {
        "sentence": "Play Mullet Madjack now",
        "script": {"pronounce": {"en": {name: "Mâlet Médjéc"}}},
    }
    assert spell.judge(row, said("Play Mullet Madjack now"), name, "en") is None
    assert spell.judge(row, said("Play Mullet Magic now"), name, "en") == "Magic"
