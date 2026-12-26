"""UR147: each take read adds a row to a log, and `urdido takes` sums it up."""

import json

from test_best_of import CLEAN, bought, lost, scored  # noqa: F401
from test_prepare import prepared  # noqa: F401
from urdido import cli, takelog


def test_every_take_read_is_logged_with_why_it_was_refused(scored):  # noqa: F811
    scored.scores = {"take 1": {**CLEAN, "cut": 1}, "take 2": lost("Fuska")}
    bought(scored)
    root = next(
        p
        for p in [scored.cut.folder, *scored.cut.folder.parents]
        if (takelog.log(p)).is_file()
    )
    rows = takelog.load(root)
    assert [r["try"] for r in rows] == [1, 2, 3]
    assert [takelog.why(r) for r in rows] == ["cut", "differs", "clean"]
    assert [r["kept"] for r in rows] == [False, False, True]
    assert rows[1]["found"]["missing"] == [["Fuska", 1.0]]


def test_the_summary_names_the_faults_and_a_recording_made_twice(tmp_path, capsys):
    row = {"sha": "a", "seed": 45, "read_seconds": 60, "voice": "v"}
    scores = [("a", lost("Fuska")), ("b", CLEAN)]
    takelog.write(
        tmp_path,
        video="forno",
        line="chapter-1",
        language="pt",
        read=[row, row, {**row, "sha": "b", "seed": 46}],
        scored=scores,
        kept="b",
    )
    with takelog.log(tmp_path).open("a", encoding="utf-8") as log:
        log.write('{"at": "2026-')  # a stopped run
    told = takelog.summary(takelog.load(tmp_path))
    assert (told["lines"], told["takes"], told["first_try"]) == (1, 3, 0)
    assert told["why"] == {"differs": 2, "clean": 1}
    assert told["misheard"] == {"fuska": 2}
    assert told["read_twice"] == ["forno chapter-1 seed 45"]
    assert told["read_twice_minutes"] == 1.0
    assert cli.main(["takes", "--root", str(tmp_path)]) == 0
    assert "fuska" in capsys.readouterr().out
    assert cli.main(["takes", "--root", str(tmp_path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["takes"] == 3
    assert cli.main(["takes", "--root", str(tmp_path / "none")]) == 0
