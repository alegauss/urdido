"""UR94: a cut urdido did not build, uploaded from its files, with the same record."""

import json

import pytest

from test_upload_record import Channel
from urdido import upload


@pytest.fixture
def cut(tmp_path, monkeypatch):
    monkeypatch.delenv("URDIDO_YOUTUBE_CREDENTIALS", raising=False)
    folder = tmp_path / "render"
    folder.mkdir()
    (folder / "raider-kid.mp4").write_bytes(b"mp4")
    (folder / "about.txt").write_text("Uma análise.", encoding="utf-8")
    (folder / "chapters.txt").write_text(
        "0:00 Abertura\n1:10 O jogo\n", encoding="utf-8"
    )
    (folder / "thumb.jpg").write_bytes(b"jpg")
    (folder / "pt.srt").write_text("1\n", encoding="utf-8")
    return folder


def run(cut, *extra, client):
    args = [
        "--file", str(cut / "raider-kid.mp4"), "--language", "pt-BR",
        "--title", "Raider Kid: análise", "--description", str(cut / "about.txt"),
        "--chapters", str(cut / "chapters.txt"), "--thumbnail", str(cut / "thumb.jpg"),
        "--captions", f"pt-BR={cut / 'pt.srt'}", "--privacy", "unlisted", *extra,
    ]  # fmt: skip
    return upload.main(args, client=client)


def test_an_outside_cut_is_planned_and_sent_with_its_files(cut, capsys):
    channel = Channel()
    run(cut, client=channel)
    said = capsys.readouterr().out
    assert channel.calls == [] and "2050 units" in said and "unlisted" in said
    run(cut, "--execute", client=channel)
    assert channel.calls == [
        ("upload", "Raider Kid: análise", "unlisted", None),
        ("thumbnail", "vid1"),
        ("caption", "vid1", "pt-BR"),
    ]
    record = json.loads((cut / "raider-kid.pt-BR.upload.json").read_text("utf-8"))
    assert record["id"] == "vid1" and record["captions"] == ["pt-BR"]
    assert (cut / "upload-quota.json").is_file()


def test_its_description_carries_its_chapters(cut):
    decl, folder, given = upload.outside(
        upload.arguments(
            ["--file", str(cut / "raider-kid.mp4"), "--language", "pt-BR",
             "--title", "T", "--description", str(cut / "about.txt"),
             "--chapters", str(cut / "chapters.txt")]
        )
    )  # fmt: skip
    assert given["description"] == "Uma análise.\n\n0:00 Abertura\n1:10 O jogo\n"
    assert folder == cut.resolve() and decl["upload"]["privacy"] == "private"


def test_its_record_takes_the_same_operations(cut):
    channel = Channel()
    run(cut, "--execute", client=channel)
    run(cut, "--retitle", "--execute", client=channel)
    assert channel.calls[-1][:3] == ("retitle", "vid1", "Raider Kid: análise")
    assert "0:00 Abertura" in channel.calls[-1][3]
    run(cut, "--retire", "unlist", "--replaced-by", "vid7", "--execute", client=channel)
    record = json.loads((cut / "raider-kid.pt-BR.upload.json").read_text("utf-8"))
    assert record["retired"]["replaced_by"] == "vid7"


def test_a_declaration_and_a_file_together_or_neither_is_refused(cut):
    with pytest.raises(SystemExit):
        upload.arguments(["video.toml", "--file", "x.mp4", "--language", "en"])
    with pytest.raises(SystemExit):
        upload.arguments(["--language", "en"])
    with pytest.raises(upload.DeclarationError, match="needs --title"):
        upload.main(["--file", str(cut / "raider-kid.mp4"), "--language", "en"])
    with pytest.raises(upload.DeclarationError, match="<language>=<file.srt>"):
        run(cut, "--captions", "en", client=Channel())
