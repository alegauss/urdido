"""UR83: a line bought one sentence at a time, joined with a breath."""

import json
import shutil
import subprocess

import pytest

from urdido import sentences
from urdido.cache import file_hash
from urdido.narration import Takes

SCRIPT = {
    "voice": "v",
    "model": "m",
    "by_sentence": ["chapter-1"],
    "directions": {"chapter-1": "excited"},
    "delivery": {"chapter-1": {"style": 0.8}},
    "intro": {"en": "Hi."},
    "chapters": {
        "1": {"card": {"en": "It fell. Buy it now!"}, "result": {"en": "Ok."}}
    },
    "outro": {"en": "Bye."},
}


def test_a_line_named_by_sentence_is_one_take_per_sentence():
    assert sentences.units(SCRIPT, "chapter-1", "It fell. Buy it now!") == [
        ("chapter-1.s1", "It fell."),
        ("chapter-1.s2", "Buy it now!"),
    ]
    assert sentences.units(SCRIPT, "intro", "Hi.") == [("intro", "Hi.")]
    assert sentences.line_of("chapter-1.s2") == "chapter-1"
    assert sentences.line_of("chapter-1-result") == "chapter-1-result"


def test_a_sentence_take_is_read_as_its_line_is():
    takes = Takes(SCRIPT, "narration")
    assert takes.voice_of("chapter-1.s2")["style"] == 0.8
    assert takes.said("chapter-1.s2", "en", "Buy it now!") == "[excited] Buy it now!"


@pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
    reason="ffmpeg is not here",
)
def test_the_sentences_join_with_a_breath_and_their_word_times(tmp_path):
    parts = []
    for n, seconds in ((1, 1.0), (2, 1.5)):
        part = tmp_path / f"chapter-1.s{n}.mp3"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency=330:duration={seconds}",
                str(part),
            ],
            check=True,
        )
        part.with_suffix(".words.json").write_text(
            json.dumps(
                {
                    "sha256": file_hash(part),
                    "words": [{"text": f"w{n}", "start": 0.1, "end": 0.5}],
                }
            ),
            encoding="utf-8",
        )
        parts.append(part)
    out = sentences.join(parts, tmp_path / "chapter-1.mp3", breath=0.4)
    from urdido import media

    length = media.seconds(str(out))
    first = media.seconds(str(parts[0]))
    assert length == pytest.approx(first + 0.4 + media.seconds(str(parts[1])), abs=0.1)
    heard = json.loads(out.with_suffix(".words.json").read_text("utf-8"))
    assert heard["sha256"] == file_hash(out)
    assert [w["text"] for w in heard["words"]] == ["w1", "w2"]
    assert heard["words"][1]["start"] == pytest.approx(first + 0.4 + 0.1, abs=0.01)
    parts[1].with_suffix(".words.json").unlink()
    sentences.join(parts, tmp_path / "again.mp3")
    assert not (tmp_path / "again.words.json").exists()  # no partial word times
