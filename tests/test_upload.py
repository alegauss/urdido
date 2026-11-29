"""UR79: a built cut sent to YouTube with its captions, planned against the quota."""

import json
from datetime import date

import pytest

from urdido import upload
from urdido.errors import DeclarationError, Refused


class Fake:
    """A YouTube client that records what it was asked to send."""

    def __init__(self):
        self.calls = []

    def upload(self, video, title, description, privacy, language):
        self.calls.append(("upload", title, privacy, language))
        return "vid123"

    def thumbnail(self, video_id, path):
        self.calls.append(("thumbnail", video_id))

    def caption(self, video_id, language, path):
        self.calls.append(("caption", video_id, language))

    def playlist(self, video_id, playlist):
        self.calls.append(("playlist", video_id, playlist))


def built(tmp_path, upload_table='privacy = "unlisted"\nplaylist = "PL1"\n'):
    toml = tmp_path / "video.toml"
    toml.write_text(
        '[video]\nname = "promo"\nlanguages = { "pt-BR" = "por" }\n'
        'title_languages = { en = "eng" }\n'
        '[thumbnail]\ntitle = { "pt-BR" = "O Shio em minutos" }\n'
        "[upload]\n" + upload_table,
        encoding="utf-8",
    )
    out = tmp_path / "video"
    out.mkdir()
    (out / "promo.pt-BR.mp4").write_bytes(b"mp4")
    (out / "promo.pt-BR.description.txt").write_text("Um resumo.", encoding="utf-8")
    (out / "promo.pt-BR.srt").write_text("1\n", encoding="utf-8")
    (out / "promo.en.srt").write_text("1\n", encoding="utf-8")
    (out / "thumbnail.pt-BR.jpg").write_bytes(b"jpg")
    return toml, out


def test_the_plan_lists_each_call_and_sends_nothing(tmp_path, capsys):
    toml, out = built(tmp_path)
    fake = Fake()
    assert upload.main([str(toml), "--language", "pt-BR"], client=fake) == 0
    said = capsys.readouterr().out
    assert fake.calls == []
    assert "upload: 2500 units of the 10000 left today, unlisted" in said
    assert "caption: en:" in said and "playlist: PL1 (50 units)" in said


def test_execute_sends_the_cut_its_thumbnail_captions_and_playlist(tmp_path):
    toml, out = built(tmp_path)
    fake = Fake()
    assert (
        upload.main([str(toml), "--language", "pt-BR", "--execute"], client=fake) == 0
    )
    assert fake.calls == [
        ("upload", "O Shio em minutos", "unlisted", "pt-BR"),
        ("thumbnail", "vid123"),
        ("caption", "vid123", "pt-BR"),
        ("caption", "vid123", "en"),
        ("playlist", "vid123", "PL1"),
    ]
    record = json.loads((out / "promo.pt-BR.upload.json").read_text("utf-8"))
    assert record["id"] == "vid123" and record["captions"] == ["pt-BR", "en"]
    days = json.loads((out / "upload-quota.json").read_text("utf-8"))
    assert days[str(date.today())] == 2500
    with pytest.raises(Refused, match="already uploaded as vid123"):
        upload.main([str(toml), "--language", "pt-BR"], client=fake)


def test_a_day_without_the_units_left_is_refused(tmp_path):
    toml, out = built(tmp_path, "quota = 2000\n")
    with pytest.raises(Refused, match="spends 2450 units and 2000"):
        upload.main([str(toml), "--language", "pt-BR"], client=Fake())


def test_credentials_inside_the_video_folder_are_refused(tmp_path, monkeypatch):
    monkeypatch.delenv("URDIDO_YOUTUBE_CREDENTIALS", raising=False)
    with pytest.raises(DeclarationError, match="name the OAuth folder"):
        upload.credentials({}, tmp_path)
    with pytest.raises(DeclarationError, match="outside the repository"):
        upload.credentials({"credentials": str(tmp_path / "keys")}, tmp_path)
    outside = tmp_path.parent / "elsewhere-keys"
    assert (
        upload.credentials({"credentials": str(outside)}, tmp_path) == outside.resolve()
    )


def test_a_cut_not_built_or_a_privacy_unknown_is_refused(tmp_path):
    toml, out = built(tmp_path, 'privacy = "secret"\n')
    with pytest.raises(DeclarationError, match="privacy is 'secret'"):
        upload.main([str(toml), "--language", "pt-BR"], client=Fake())
    (out / "promo.pt-BR.mp4").unlink()
    with pytest.raises(Refused, match="is not built"):
        upload.main([str(toml), "--language", "pt-BR"], client=Fake())
