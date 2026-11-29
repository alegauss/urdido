"""A built cut sent to YouTube with its title, description, thumbnail, captions (UR79).

    urdido upload <video.toml> --language pt-BR             what it sends, and its cost
    urdido upload <video.toml> --language pt-BR --execute   send it

Everything an upload needs is already beside the build: the cut
(`<name>.<l>.mp4`), its description (`<name>.<l>.description.txt`), the thumbnail
checked against its title, and a caption track per language (`<name>.<l>.srt`). The
title is `[upload] title`, else `[thumbnail] title`, in the cut's language.

    [upload]
    privacy = "private"            # private, unlisted or public (private by default)
    playlist = "PL..."             # the playlist it joins, optional
    credentials = "$YOUTUBE_KEYS"  # a folder holding client_secret.json and token.json
    quota = 10000                  # the project's daily units (YouTube's default)

Without `--execute` nothing is sent: the plan lists each call and the units it spends
(an upload 1,600, a thumbnail 50, each caption track 400, a playlist entry 50) against
what is left of today's quota. A cut already uploaded is refused, its video id read from
`<name>.<l>.upload.json`, which every upload writes beside the build. The OAuth client
and token stay outside the repository: a credentials folder inside the video's own
folder is refused. The Google client is the `youtube` extra.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import date
from pathlib import Path

from urdido.errors import DeclarationError, Refused

UNITS = {"upload": 1600, "thumbnail": 50, "caption": 400, "playlist": 50}
DAY = 10000
PRIVACY = ("private", "unlisted", "public")


def record_of(out: Path, name: str, language: str) -> Path:
    return out / f"{name}.{language}.upload.json"


def ledger_of(out: Path) -> Path:
    return out / "upload-quota.json"


def spent_today(out: Path) -> int:
    try:
        return int(
            json.loads(ledger_of(out).read_text("utf-8")).get(str(date.today()), 0)
        )
    except (OSError, ValueError):
        return 0


def spend(out: Path, units: int) -> None:
    ledger = ledger_of(out)
    try:
        days = json.loads(ledger.read_text("utf-8"))
    except (OSError, ValueError):
        days = {}
    today = str(date.today())
    days[today] = int(days.get(today, 0)) + units
    ledger.write_text(json.dumps(days, indent=2) + "\n", encoding="utf-8")


def plan(decl: dict, here: Path, out: Path, language: str) -> dict:
    """What an upload of this cut sends, and what it costs; refused before anything is
    sent where a piece is missing, the cut is uploaded already or the quota is short."""
    from urdido.languages import LanguageMissing, in_language

    name = decl["video"]["name"]
    spec = decl.get("upload") or {}
    video = out / f"{name}.{language}.mp4"
    if not video.is_file():
        raise Refused(f"upload: {video} is not built; urdido build it first")
    record = record_of(out, name, language)
    if record.is_file():
        done = json.loads(record.read_text("utf-8"))
        raise Refused(
            f"upload: {video.name} is already uploaded as {done.get('id')}; "
            f"delete {record.name} to upload it again"
        )
    titled = spec.get("title") or (decl.get("thumbnail") or {}).get("title")
    try:
        title = in_language(titled, language, "title", "[upload]")
    except LanguageMissing as missing:
        raise DeclarationError(f"upload: {missing}") from None
    if not title:
        raise DeclarationError("upload: declare [upload] title or [thumbnail] title")
    privacy = spec.get("privacy", "private")
    if privacy not in PRIVACY:
        raise DeclarationError(
            f"upload: privacy is {privacy!r}; it is one of {PRIVACY}"
        )
    description = out / f"{name}.{language}.description.txt"
    shape = (decl.get("thumbnail") or {}).get("out", "video/thumbnail.{language}.jpg")
    thumbnail = here / shape.format(language=language)
    languages = [
        *((decl.get("video") or {}).get("languages") or {}),
        *((decl.get("video") or {}).get("title_languages") or {}),
    ]
    captions = {
        lang: out / f"{name}.{lang}.srt"
        for lang in dict.fromkeys(languages)
        if (out / f"{name}.{lang}.srt").is_file()
    }
    calls = [("upload", str(video))]
    if thumbnail.is_file():
        calls.append(("thumbnail", str(thumbnail)))
    calls += [("caption", f"{lang}: {path}") for lang, path in captions.items()]
    if spec.get("playlist"):
        calls.append(("playlist", spec["playlist"]))
    units = sum(UNITS[kind] for kind, _ in calls)
    quota = int(spec.get("quota", DAY))
    left = quota - spent_today(out)
    if units > left:
        raise Refused(
            f"upload: it spends {units} units and {left} of today's {quota} are left; "
            "run it tomorrow, or raise [upload] quota where the project's is larger"
        )
    return {
        "video": str(video),
        "title": title,
        "description": description.read_text("utf-8") if description.is_file() else "",
        "language": language,
        "privacy": privacy,
        "thumbnail": str(thumbnail) if thumbnail.is_file() else None,
        "captions": {lang: str(path) for lang, path in captions.items()},
        "playlist": spec.get("playlist"),
        "calls": [
            {"call": kind, "what": what, "units": UNITS[kind]} for kind, what in calls
        ],
        "units": units,
        "left": left,
    }


def execute(planned: dict, client, out: Path, name: str) -> dict:
    """Send what the plan lists through `client`, each call's units booked as it is
    spent, and the video id recorded beside the build."""
    video_id = client.upload(
        planned["video"],
        planned["title"],
        planned["description"],
        planned["privacy"],
        planned["language"],
    )
    spend(out, UNITS["upload"])
    record = {
        "id": video_id,
        "title": planned["title"],
        "privacy": planned["privacy"],
        "uploaded": str(date.today()),
        "captions": [],
    }
    record_of(out, name, planned["language"]).write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if planned["thumbnail"]:
        client.thumbnail(video_id, planned["thumbnail"])
        spend(out, UNITS["thumbnail"])
    for lang, path in planned["captions"].items():
        client.caption(video_id, lang, path)
        spend(out, UNITS["caption"])
        record["captions"].append(lang)
    if planned["playlist"]:
        client.playlist(video_id, planned["playlist"])
        spend(out, UNITS["playlist"])
        record["playlist"] = planned["playlist"]
    record_of(out, name, planned["language"]).write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return record


def credentials(spec: dict, here: Path) -> Path:
    """The folder holding the OAuth client and token, never inside the video's own."""
    declared = spec.get("credentials") or os.environ.get("URDIDO_YOUTUBE_CREDENTIALS")
    if not declared:
        raise DeclarationError(
            "upload: name the OAuth folder in [upload] credentials or "
            "URDIDO_YOUTUBE_CREDENTIALS (client_secret.json and token.json)"
        )
    if declared.startswith("$"):
        variable = declared.strip("${}")
        if not os.environ.get(variable):
            raise DeclarationError(
                f"upload: [upload] credentials reads ${variable}, unset"
            )
        declared = os.environ[variable]
    folder = Path(declared).expanduser().resolve()
    if folder.is_relative_to(here.resolve()):
        raise DeclarationError(
            f"upload: {folder} is inside the video's folder; keep the OAuth client and "
            "token outside the repository"
        )
    return folder


class YouTube:
    """The YouTube Data API v3, through the `youtube` extra."""

    SCOPES = [
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube.force-ssl",
    ]

    def __init__(self, folder: Path):
        from urdido.extras import require

        discovery = require("youtube", "googleapiclient.discovery")
        flow = require("youtube", "google_auth_oauthlib.flow")
        credentials_mod = require("youtube", "google.oauth2.credentials")
        token = folder / "token.json"
        if token.is_file():
            creds = credentials_mod.Credentials.from_authorized_user_file(
                str(token), self.SCOPES
            )
        else:
            creds = flow.InstalledAppFlow.from_client_secrets_file(
                str(folder / "client_secret.json"), self.SCOPES
            ).run_local_server(port=0)
            token.write_text(creds.to_json(), encoding="utf-8")
        self.api = discovery.build("youtube", "v3", credentials=creds)
        self.http = require("youtube", "googleapiclient.http")

    def upload(self, video, title, description, privacy, language) -> str:
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "defaultLanguage": language,
                "defaultAudioLanguage": language,
            },
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
        }
        media = self.http.MediaFileUpload(video, chunksize=-1, resumable=True)
        request = self.api.videos().insert(
            part="snippet,status", body=body, media_body=media
        )
        response = None
        while response is None:
            _, response = request.next_chunk()
        return response["id"]

    def thumbnail(self, video_id, path) -> None:
        self.api.thumbnails().set(
            videoId=video_id, media_body=self.http.MediaFileUpload(path)
        ).execute()

    def caption(self, video_id, language, path) -> None:
        body = {"snippet": {"videoId": video_id, "language": language, "name": ""}}
        self.api.captions().insert(
            part="snippet", body=body, media_body=self.http.MediaFileUpload(path)
        ).execute()

    def playlist(self, video_id, playlist) -> None:
        body = {
            "snippet": {
                "playlistId": playlist,
                "resourceId": {"kind": "youtube#video", "videoId": video_id},
            }
        }
        self.api.playlistItems().insert(part="snippet", body=body).execute()


def main(argv: list[str] | None = None, client=None) -> int:
    p = argparse.ArgumentParser(
        prog="urdido upload",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("declaration", help="the video's .toml")
    p.add_argument("--language", required=True)
    p.add_argument("--execute", action="store_true", help="send it; without, only plan")
    a = p.parse_args(argv)
    from types import SimpleNamespace

    from urdido.build import Build

    build = Build(Path(a.declaration), SimpleNamespace(language=a.language, plan=True))
    planned = plan(build.decl, build.here, build.out, a.language)
    for call in planned["calls"]:
        print(f"{call['call']}: {call['what']} ({call['units']} units)")
    print(
        f"upload: {planned['units']} units of the {planned['left']} left today, "
        f"{planned['privacy']}"
    )
    if not a.execute:
        return 0
    if client is None:
        client = YouTube(credentials(build.decl.get("upload") or {}, build.here))
    done = execute(planned, client, build.out, build.name)
    print(
        f"upload: {done['id']}, recorded in "
        f"{record_of(build.out, build.name, a.language)}"
    )
    return 0
