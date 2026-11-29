"""UR76: a Short any tool made is held to the bounds, and [shorts] keys have shapes."""

from urdido import providers, shorts
from urdido.declaration import check, reference


def held(monkeypatch, passed=True):
    asked = []

    def accept(root, spec, subject):
        asked.append((root, spec, subject))
        if passed:
            return {"passed": True}
        return {
            "passed": False,
            "predicates": [
                {
                    "measure": "video_seconds",
                    "value": 72.0,
                    "max": 60.0,
                    "passed": False,
                }
            ],
        }

    monkeypatch.setattr(providers, "available", lambda: True)
    monkeypatch.setattr(providers, "accept", accept)
    return asked


def test_an_outside_mp4_is_measured_against_the_bounds(tmp_path, monkeypatch, capsys):
    asked = held(monkeypatch)
    video = tmp_path / "game-1.mp4"
    video.write_bytes(b"mp4")
    assert shorts.main(["--measure", str(video)]) == 0
    assert "game-1.mp4 holds its bounds" in capsys.readouterr().out
    root, spec, subject = asked[0]
    assert subject == "game-1.mp4"
    text = (tmp_path / spec).read_text("utf-8")
    assert 'measure = "video_seconds"' in text and "max = 60" in text


def test_a_short_past_its_bounds_is_refused_with_the_measure(
    tmp_path, monkeypatch, capsys
):
    held(monkeypatch, passed=False)
    video = tmp_path / "long.mp4"
    video.write_bytes(b"mp4")
    assert shorts.main(["--measure", str(video)]) == 1
    assert "video_seconds is 72.0, held to 60" in capsys.readouterr().err


def test_the_declaration_rules_set_the_bounds(tmp_path, monkeypatch):
    asked = held(monkeypatch)
    toml = tmp_path / "video.toml"
    toml.write_text("[shorts.rules]\nloudness = -16.0\n", encoding="utf-8")
    video = tmp_path / "a.mp4"
    video.write_bytes(b"mp4")
    assert shorts.main([str(toml), "--measure", str(video)]) == 0
    spec = (tmp_path / asked[0][1]).read_text("utf-8")
    assert "min = -17" in spec and "max = -15" in spec


def test_a_missing_file_or_provider_is_not_a_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(providers, "available", lambda: False)
    monkeypatch.setattr(
        providers, "unavailable", lambda: "pip install urdido[polyweave]"
    )
    video = tmp_path / "a.mp4"
    video.write_bytes(b"mp4")
    assert shorts.main(["--measure", str(video)]) == 1
    assert shorts.main(["--measure", str(tmp_path / "gone.mp4")]) == 1


def test_shorts_keys_have_value_shapes_in_the_check_and_the_reference():
    decl = {
        "video": {"name": "v", "languages": {"en": "eng"}},
        "shorts": {
            "tags": "#one",
            "rules": {"loudness": "loud"},
            "cut": [{"n": 1, "takes": ["intro"]}],
        },
    }
    problems = check(decl)
    assert any("[shorts.tags]" in p and "array" in p for p in problems)
    assert any("[shorts.rules.loudness]" in p for p in problems)
    assert any("hook" in p for p in problems)
    shown = reference()
    assert "- `tags`: a array" in shown or "- `tags`: an array" in shown
    assert "`plan`: a string" in shown
