"""UR94: the upload record a running channel works from, and its quota per project."""

import json
from datetime import date

import pytest

from test_upload import Fake, built
from urdido import upload
from urdido.errors import DeclarationError, Refused


class Channel(Fake):
    """A YouTube client that also reads, retitles, unlists and deletes."""

    def upload(self, video, title, description, privacy, language, publish_at=None):
        self.calls.append(("upload", title, privacy, publish_at))
        return f"vid{len(self.calls)}"

    def read(self, video_id):
        self.calls.append(("read", video_id))
        return {"privacy": "public", "seconds": 65, "processing": "succeeded"}

    def retitle(self, video_id, title, description):
        self.calls.append(("retitle", video_id, title, description))

    def privacy(self, video_id, privacy):
        self.calls.append(("privacy", video_id, privacy))

    def delete(self, video_id):
        self.calls.append(("delete", video_id))


def run(toml, *args, client):
    return upload.main([str(toml), "--language", "pt-BR", *args], client=client)


def uploaded(tmp_path, table='privacy = "private"\n'):
    toml, out = built(tmp_path, table)
    channel = Channel()
    run(toml, "--execute", client=channel)
    return toml, out, channel


def record(out):
    return json.loads((out / "promo.pt-BR.upload.json").read_text("utf-8"))


def test_a_scheduled_upload_goes_up_private_with_its_time(tmp_path, capsys):
    toml, out = built(tmp_path, 'privacy = "private"\n')
    channel = Channel()
    run(toml, "--publish-at", "2099-01-02T09:00:00-03:00", client=channel)
    assert "private, public at 2099-01-02T12:00:00Z" in capsys.readouterr().out
    run(toml, "--publish-at", "2099-01-02T09:00:00-03:00", "--execute", client=channel)
    assert channel.calls[0] == (
        "upload",
        "O Shio em minutos",
        "private",
        "2099-01-02T12:00:00Z",
    )
    assert record(out)["publish_at"] == "2099-01-02T12:00:00Z"


@pytest.mark.parametrize(
    ("table", "at", "said"),
    [
        ('privacy = "public"\n', "2099-01-02T09:00:00Z", 'declare "private"'),
        ('privacy = "private"\n', "2099-01-02T09:00:00", "names no zone"),
        ('privacy = "private"\n', "2001-01-02T09:00:00Z", "not in the future"),
    ],
)
def test_a_schedule_youtube_would_refuse_is_refused_first(tmp_path, table, at, said):
    toml, _ = built(tmp_path, table)
    with pytest.raises(DeclarationError, match=said):
        run(toml, "--publish-at", at, client=Channel())


def test_the_days_units_are_booked_beside_the_credentials(tmp_path, monkeypatch):
    keys = tmp_path.parent / f"{tmp_path.name}-keys"
    monkeypatch.setenv("URDIDO_YOUTUBE_CREDENTIALS", str(keys))
    toml, out, _ = uploaded(tmp_path)
    assert not (out / "upload-quota.json").exists()
    days = json.loads((keys / "upload-quota.json").read_text("utf-8"))
    assert days[str(date.today())] == 2450  # upload, thumbnail and two caption tracks


def test_sync_reads_the_video_back_into_its_record(tmp_path, capsys):
    toml, out, channel = uploaded(tmp_path)
    run(toml, "--sync", client=channel)
    assert "sync vid1, 1 units" in capsys.readouterr().out
    run(toml, "--sync", "--execute", client=channel)
    assert channel.calls[-1] == ("read", "vid1")
    kept = record(out)
    assert (kept["privacy"], kept["seconds"], kept["processing"]) == (
        "public",
        65,
        "succeeded",
    )
    assert kept["synced"] == str(date.today())


def test_retitle_sends_the_declarations_title_and_description(tmp_path):
    toml, out, channel = uploaded(tmp_path)
    (out / "promo.pt-BR.description.txt").write_text("Outro resumo.", encoding="utf-8")
    run(toml, "--retitle", "--execute", client=channel)
    assert channel.calls[-1] == (
        "retitle",
        "vid1",
        "O Shio em minutos",
        "Outro resumo.",
    )
    days = json.loads((out / "upload-quota.json").read_text("utf-8"))
    assert days[str(date.today())] == 2450 + 51


def test_a_retired_cut_points_at_its_successor_and_can_go_up_again(tmp_path):
    toml, out, channel = uploaded(tmp_path)
    run(
        toml, "--retire", "unlist", "--replaced-by", "vid9", "--execute", client=channel
    )
    assert channel.calls[-1] == ("privacy", "vid1", "unlisted")
    assert record(out)["retired"]["replaced_by"] == "vid9"
    with pytest.raises(Refused, match="was retired"):
        run(toml, "--sync", client=channel)
    run(toml, "--execute", client=channel)
    again = record(out)
    assert again["id"] != "vid1"
    assert again["history"][0]["id"] == "vid1"


def test_a_claimed_cut_retires_to_private_with_its_successor_ur112(tmp_path, capsys):
    toml, out, channel = uploaded(tmp_path)
    run(toml, "--retire", "private", "--replaced-by", "vid9", client=channel)
    assert "retire:private vid1, 51 units" in capsys.readouterr().out
    run(
        toml, "--retire", "private", "--replaced-by", "vid9", "--execute",
        client=channel,
    )  # fmt: skip
    assert channel.calls[-1] == ("privacy", "vid1", "private")
    kept = record(out)
    assert kept["privacy"] == "private"
    assert kept["retired"]["how"] == "private"
    assert kept["retired"]["replaced_by"] == "vid9"


def test_a_privacy_change_sends_back_the_status_the_upload_set_ur112():
    sent = []

    class Videos:
        def list(self, part, id):
            status = {
                "privacyStatus": "public",
                "uploadStatus": "processed",
                "selfDeclaredMadeForKids": False,
                "embeddable": False,
                "publishAt": "2099-01-02T12:00:00Z",
            }
            return Done({"items": [{"status": status}]})

        def update(self, part, body):
            sent.append((part, body))
            return Done({})

    class Done:
        def __init__(self, answer):
            self.answer = answer

        def execute(self):
            return self.answer

    youtube = object.__new__(upload.YouTube)
    youtube.api = type("Api", (), {"videos": lambda self: Videos()})()
    youtube.privacy("vid1", "private")
    assert sent == [
        (
            "status",
            {
                "id": "vid1",
                "status": {
                    "embeddable": False,
                    "selfDeclaredMadeForKids": False,
                    "privacyStatus": "private",
                },
            },
        )
    ]


def test_delete_needs_a_flag_of_its_own(tmp_path):
    toml, out, channel = uploaded(tmp_path)
    with pytest.raises(Refused, match="cannot be undone; add --confirm-delete"):
        run(toml, "--retire", "delete", "--execute", client=channel)
    run(toml, "--retire", "delete", "--confirm-delete", "--execute", client=channel)
    assert channel.calls[-1] == ("delete", "vid1")
    assert record(out)["retired"]["how"] == "delete"


def test_an_operation_on_a_cut_never_uploaded_is_refused(tmp_path):
    toml, _ = built(tmp_path)
    with pytest.raises(Refused, match="is not uploaded"):
        run(toml, "--sync", client=Channel())


def test_a_youtube_length_reads_as_seconds():
    assert upload.seconds_of("PT1M5S") == 65
    assert upload.seconds_of("PT2H") == 7200
    assert upload.seconds_of("P1DT1S") == 86401
    assert upload.seconds_of(None) == 0
