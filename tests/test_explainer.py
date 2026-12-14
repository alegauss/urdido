"""The explainer plans its lines, shots and callouts as the Japode build did (UR4)."""

from pathlib import Path

import pytest

from urdido import declaration, pipelines
from urdido.errors import DeclarationError, Refused
from urdido.pipelines import explainer

SCRIPT = {
    "intro": {"pt-BR": "Olá."},
    "chapters": {
        "1": {"card": {"pt-BR": "O Git cresceu."}, "result": {"pt-BR": "Mudou."}}
    },
    "outro": {"pt-BR": "Tchau."},
}
VOICE = {"intro": 3.0, "chapter-1": 3.0, "chapter-1-result": 1.5, "outro": 1.0}
SHOTS = {
    "title": "Fixture: a test",
    "segments": [
        {"take": "intro", "shots": [{"src": "a", "at": 0}, {"src": "b", "at": 5}]},
        {"take": "chapter-1", "shots": [{"src": "terminal:git", "at": 0, "dur": 3.5}]},
        {"take": "chapter-1-result", "shots": [{"src": "a", "at": 99}]},
        {"take": "outro", "shots": [{"src": "b", "at": 0}, {"src": "a", "at": 2}]},
    ],
    "callouts": {"chapter-1": [{"show": "Git", "def": "a version control system"}]},
}


def planned(tmp_path, shots=SHOTS, **options):
    for take in VOICE:
        (tmp_path / f"{take}.mp3").write_bytes(b"take")
    lengths = {
        **{str(tmp_path / f"{t}.mp3"): v for t, v in VOICE.items()},
        "a.mp4": 10.0,
        "b.mp4": 30.0,
        "git.webm": 20.0,
        "trailer.mp4": 60.0,
    }
    return explainer.plan(
        SCRIPT,
        shots,
        "pt-BR",
        take_file=lambda name: tmp_path / f"{name}.mp3",
        seconds=lambda path: lengths[
            str(path) if str(path) in lengths else Path(path).name
        ],
        source_file=lambda src: Path(
            src.split(":")[-1] + (".webm" if ":" in src else ".mp4")
        ),
        words_of=lambda seg: [
            {"text": "O", "start": 0.2},
            {"text": "Git", "start": 0.6},
        ],
        **options,
    )


def test_lines_follow_the_lead_and_the_breaths(tmp_path):
    made = planned(tmp_path)
    starts = [
        (s["take"], s["start"], s["voice_at"], s["length"]) for s in made["segments"]
    ]
    assert starts == [
        ("intro", 0.0, 0.4, 3.9),
        ("chapter-1", 3.9, 3.9, 3.5),
        ("chapter-1-result", 7.4, 7.4, 2.0),
        ("outro", 9.4, 9.4, 5.5),
    ]
    assert made["length"] == 14.9


def test_free_shots_share_the_line_and_a_late_start_is_pulled_back(tmp_path):
    made = planned(tmp_path)
    intro = [s for s in made["shots"] if s["start"] < 3.9]
    assert [s["dur"] for s in intro] == [1.95, 1.95] and intro[1]["start"] == 1.95
    result = next(s for s in made["shots"] if s["start"] == 7.4)
    assert result["at"] == round(10.0 - 2.0 - 0.05, 3)  # 99 s is past the clip's end
    terminal = next(s for s in made["shots"] if s["src"] == "terminal:git")
    assert terminal["still"] is True


def test_a_keyword_pops_in_when_said_with_its_definition(tmp_path):
    made = planned(tmp_path)
    assert made["callouts"] == [[4.5, 7.2, "Git", "a version control system"]]


def test_shots_that_cannot_fill_their_line_are_refused(tmp_path):
    short = {
        **SHOTS,
        "segments": [
            {**SHOTS["segments"][0], "shots": [{"src": "a", "at": 0, "dur": 1.0}]},
            *SHOTS["segments"][1:],
        ],
    }
    with pytest.raises(DeclarationError, match="shots last 1.00 s, the line 3.90 s"):
        planned(tmp_path, short)
    missing = {**SHOTS, "segments": SHOTS["segments"][1:]}
    with pytest.raises(DeclarationError, match="nothing for intro"):
        planned(tmp_path, missing)


def test_a_keyword_the_take_never_says_is_refused(tmp_path):
    shots = {**SHOTS, "callouts": {"chapter-1": [{"show": "Mercurial"}]}}
    with pytest.raises(Refused, match='"Mercurial" is not heard'):
        planned(tmp_path, shots)


def test_the_explainer_is_a_declared_kind_that_needs_its_shots():
    assert "explainer" in pipelines.kinds()
    document = {
        "video": {"name": "x", "languages": {"pt-BR": "por"}},
        "source": {"kind": "explainer"},
    }
    assert declaration.check(document) == [
        "video.toml [source]: an explainer source needs shots",
        "video.toml: an explainer source needs a [narration] table",  # UR126
    ]


def test_a_segment_for_a_take_the_explainer_never_reads_is_refused(tmp_path):
    """A shots segment naming a line from `lines` was dropped without a word (UR100)."""
    shots = {
        **SHOTS,
        "segments": [*SHOTS["segments"], {"take": "build", "shots": [{"src": "a"}]}],
    }
    with pytest.raises(DeclarationError, match="segment build names a take"):
        planned(tmp_path, shots)


def bound_library(candidate, range_id):
    """A library that approved `trailer`'s range `gameplay`, 20-40 s of a 60 s file."""
    assert (candidate, range_id) == ("trailer", "gameplay")
    return {
        "file": "trailer.mp4",
        "start": 20.0,
        "end": 40.0,
        "binding": {"candidate": "trailer", "range": "gameplay", "title": "T"},
    }


def library_shots(shot):
    segments = [dict(s) for s in SHOTS["segments"]]
    segments[0] = {"take": "intro", "shots": [shot]}
    return {**SHOTS, "segments": segments}


def test_a_library_shot_starts_on_its_accepted_range_and_carries_its_credit(tmp_path):
    shots = library_shots({"src": "library:trailer", "range": "gameplay"})
    made = planned(tmp_path, shots, library=bound_library)
    first = made["shots"][0]
    assert (first["file"], first["at"]) == ("trailer.mp4", 20.0)
    assert first["library"]["title"] == "T"
    assert first["still"] is False


def test_a_library_shot_outside_its_accepted_range_stops_the_plan(tmp_path):
    shots = library_shots({"src": "library:trailer", "range": "gameplay", "at": 38})
    with pytest.raises(DeclarationError, match="outside the accepted range gameplay"):
        planned(tmp_path, shots, library=bound_library)


def test_a_library_shot_needs_a_declared_library_and_a_range(tmp_path):
    with pytest.raises(DeclarationError, match="library names no library"):
        planned(tmp_path, library_shots({"src": "library:trailer", "range": "g"}))
    with pytest.raises(DeclarationError, match="names no range"):
        planned(
            tmp_path, library_shots({"src": "library:trailer"}), library=bound_library
        )


def catalogue(tmp_path, rights="approved"):
    """A library holding `trailer`, a local file recorded with its origin and credit."""
    import json
    from types import SimpleNamespace

    from urdido.cache import file_hash

    clip = tmp_path / "trailer.mp4"
    clip.write_bytes(b"trailer bytes")
    review = {"reviewer": "owner", "date": "2026-12-14", "reason": "seen"}
    candidate = {
        "kind": "video",
        "file": "trailer.mp4",
        "sha256": file_hash(clip),
        "measurements": {"duration": 60.0},
        "url": "https://example.org/trailer",
        "title": "A trailer",
        "author": "A studio",
        "license": "with the studio's leave",
        "retrieved_at": "2026-12-14",
        "rights": {"status": rights, **(review if rights == "approved" else {})},
        "ranges": [
            {"id": "gameplay", "status": "accepted", "start": 20, "end": 40, **review}
        ],
    }
    (tmp_path / "library.json").write_text(
        json.dumps({"version": 1, "candidates": {"trailer": candidate}}), "utf-8"
    )
    return SimpleNamespace(
        decl={"source": {"library": "library.json"}},
        here=tmp_path,
        path=lambda p: tmp_path / p,
    )


def test_the_build_binds_a_library_shot_with_the_credit_its_approval_holds(tmp_path):
    bound = explainer.Explainer.library_shot(catalogue(tmp_path), "trailer", "gameplay")
    assert (bound["start"], bound["end"]) == (20, 40)
    assert bound["binding"]["author"] == "A studio"
    assert bound["binding"]["url"] == "https://example.org/trailer"


def test_a_library_shot_whose_rights_are_not_approved_is_refused(tmp_path):
    build = catalogue(tmp_path, rights="unknown")
    with pytest.raises(Refused, match="library rights are unknown"):
        explainer.Explainer.library_shot(build, "trailer", "gameplay")
    with pytest.raises(DeclarationError, match="has no candidate other"):
        explainer.Explainer.library_shot(build, "other", "gameplay")
