"""A built cut sent to YouTube with its title, description, thumbnail, captions (UR79).

    urdido upload <video.toml> --language pt-BR             what it sends, and its cost
    urdido upload <video.toml> --language pt-BR --execute   send it
    ... --publish-at 2026-12-08T12:00:00-03:00              private until then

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
what is left of today's quota. The day's units are booked beside the credentials,
since YouTube counts them per Google Cloud project (UR94). A cut already uploaded is
refused, its video id read from `<name>.<l>.upload.json`, which every upload writes
beside the build. The OAuth client and token stay outside the repository: a
credentials folder inside the video's own folder is refused. The Google client is the
`youtube` extra.

Once a cut is up, its record is what a running channel works from (UR94), each
operation planned first and sent with `--execute`:

    ... --sync                              read its privacy, length and processing back
    ... --retitle                           send the title and description again
    ... --retire unlist --replaced-by <id>  unlist it, naming its successor
    ... --retire private --replaced-by <id> make it private: its link stops playing
    ... --retire delete --confirm-delete    delete it

A retired cut can be uploaded again, and the new record keeps the old one's history.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from datetime import UTC, date, datetime
from pathlib import Path

from urdido.errors import DeclarationError, Refused

UNITS = {
    "upload": 1600,
    "thumbnail": 50,
    "caption": 400,
    "playlist": 50,
    # UR94: a read, and a change or deletion of a video already up.
    "list": 1,
    "update": 50,
    "delete": 50,
}
DAY = 10000
#: The `status` fields an update can write; the rest (uploadStatus, madeForKids, ...)
#: YouTube sets itself. `publishAt` is left out on purpose (`YouTube.privacy`).
WRITABLE_STATUS = (
    "embeddable",
    "license",
    "publicStatsViewable",
    "selfDeclaredMadeForKids",
    "containsSyntheticMedia",
)
PRIVACY = ("private", "unlisted", "public")
RETIRE = ("unlist", "private", "delete")
#: What each retirement leaves the video as, where it is kept (UR112).
RETIRED_AS = {"unlist": "unlisted", "private": "private"}
#: What each operation on an uploaded cut calls: a new title reads the snippet first,
#: since YouTube's update replaces the whole snippet.
OPERATIONS = {
    "sync": ["list"],
    "retitle": ["list", "update"],
    # A privacy change reads the status first: YouTube's update replaces the whole
    # part, and the fields the upload set (made for kids, embeddable) go back with it.
    "retire:unlist": ["list", "update"],
    "retire:private": ["list", "update"],
    "retire:delete": ["delete"],
}


def record_of(out: Path, name: str, language: str) -> Path:
    return out / f"{name}.{language}.upload.json"


def ledger_of(folder: Path) -> Path:
    return folder / "upload-quota.json"


def spent_today(folder: Path) -> int:
    try:
        return int(
            json.loads(ledger_of(folder).read_text("utf-8")).get(str(date.today()), 0)
        )
    except (OSError, ValueError):
        return 0


def spend(folder: Path, units: int) -> None:
    ledger = ledger_of(folder)
    try:
        days = json.loads(ledger.read_text("utf-8"))
    except (OSError, ValueError):
        days = {}
    today = str(date.today())
    days[today] = int(days.get(today, 0)) + units
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(json.dumps(days, indent=2) + "\n", encoding="utf-8")


def quota_home(spec: dict, here: Path, out: Path) -> Path:
    """Where the day's units are booked (UR94): beside the OAuth credentials, since
    YouTube counts them per Google Cloud project, or beside the build where none are
    declared yet."""
    try:
        return credentials(spec, here)
    except DeclarationError:
        return out


def when(publish_at: str) -> str:
    """A scheduled time in UTC, refused unless it names its zone and is ahead."""
    try:
        moment = datetime.fromisoformat(publish_at)
    except ValueError:
        raise DeclarationError(
            f"upload: --publish-at {publish_at!r} is not an ISO 8601 time"
        ) from None
    if moment.tzinfo is None:
        raise DeclarationError(
            f"upload: --publish-at {publish_at} names no zone; add one (-03:00, Z)"
        )
    if moment <= datetime.now(UTC):
        raise DeclarationError(
            f"upload: --publish-at {publish_at} is not in the future"
        )
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def title_of(decl: dict, language: str) -> str:
    """`[upload] title`, else `[thumbnail] title`, in the cut's language."""
    from urdido.languages import LanguageMissing, in_language

    spec = decl.get("upload") or {}
    titled = spec.get("title") or (decl.get("thumbnail") or {}).get("title")
    try:
        title = in_language(titled, language, "title", "[upload]")
    except LanguageMissing as missing:
        raise DeclarationError(f"upload: {missing}") from None
    if not title:
        raise DeclarationError("upload: declare [upload] title or [thumbnail] title")
    return title


def left_today(spec: dict, home: Path, units: int) -> int:
    """Today's units still free, refused where `units` would overrun them."""
    quota = int(spec.get("quota", DAY))
    left = quota - spent_today(home)
    if units > left:
        raise Refused(
            f"upload: it spends {units} units and {left} of today's {quota} are left; "
            "run it tomorrow, or raise [upload] quota where the project's is larger"
        )
    return left


def built_pieces(decl: dict, here: Path, out: Path, language: str):
    """A built cut's description, thumbnail and caption tracks, beside the build."""
    name = decl["video"]["name"]
    description = out / f"{name}.{language}.description.txt"
    shape = (decl.get("thumbnail") or {}).get("out", "video/thumbnail.{language}.jpg")
    languages = [
        *((decl.get("video") or {}).get("languages") or {}),
        *((decl.get("video") or {}).get("title_languages") or {}),
    ]
    captions = {
        lang: out / f"{name}.{lang}.srt"
        for lang in dict.fromkeys(languages)
        if (out / f"{name}.{lang}.srt").is_file()
    }
    text = description.read_text("utf-8") if description.is_file() else ""
    return text, here / shape.format(language=language), captions


def outside(args) -> tuple[dict, Path, dict]:
    """UR94: a cut urdido did not build, as a declaration, its folder and its pieces,
    from the command line. Its record is `<stem>.<language>.upload.json` beside it."""
    video = Path(args.file).resolve()
    if not args.title:
        raise DeclarationError("upload: an outside cut needs --title")
    text = Path(args.description).read_text("utf-8") if args.description else ""
    if args.chapters:
        chapters = Path(args.chapters).read_text("utf-8")
        text = (text.rstrip() + "\n\n" + chapters).strip() + "\n"
    captions = {}
    for pair in args.captions or []:
        lang, sep, path = pair.partition("=")
        if not sep or not Path(path).is_file():
            raise DeclarationError(
                f"upload: --captions {pair!r} is <language>=<file.srt> of a file there"
            )
        captions[lang] = Path(path)
    upload_spec = {"title": args.title, "privacy": args.privacy or "private"}
    if args.playlist:
        upload_spec["playlist"] = args.playlist
    if args.credentials:
        upload_spec["credentials"] = args.credentials
    decl = {
        "video": {"name": video.stem, "languages": {args.language: ""}},
        "upload": upload_spec,
    }
    pieces = {
        "video": video,
        "description": text,
        "thumbnail": Path(args.thumbnail) if args.thumbnail else None,
        "captions": captions,
    }
    return decl, video.parent, pieces


def plan(
    decl: dict,
    here: Path,
    out: Path,
    language: str,
    publish_at: str | None = None,
    home: Path | None = None,
    given: dict | None = None,
) -> dict:
    """What an upload of this cut sends, and what it costs; refused before anything is
    sent where a piece is missing, the cut is up already or the quota is short. `given`
    names the pieces of a cut urdido did not build (UR94, `outside`)."""
    name = decl["video"]["name"]
    spec = decl.get("upload") or {}
    video = given["video"] if given else out / f"{name}.{language}.mp4"
    if not video.is_file():
        raise Refused(f"upload: {video} is not built; urdido build it first")
    record = record_of(out, name, language)
    if record.is_file():
        done = json.loads(record.read_text("utf-8"))
        if not done.get("retired"):
            raise Refused(
                f"upload: {video.name} is already uploaded as {done.get('id')}; "
                "retire it (--retire unlist) to upload it again"
            )
    title = title_of(decl, language)
    privacy = spec.get("privacy", "private")
    if privacy not in PRIVACY:
        raise DeclarationError(
            f"upload: privacy is {privacy!r}; it is one of {PRIVACY}"
        )
    scheduled = when(publish_at) if publish_at else None
    if scheduled and privacy != "private":
        raise DeclarationError(
            "upload: a scheduled video goes up private and YouTube makes it public at "
            f'--publish-at; [upload] privacy is {privacy!r}, declare "private"'
        )
    if given:
        text, thumbnail, captions = (
            given["description"],
            given["thumbnail"],
            given["captions"],
        )
    else:
        text, thumbnail, captions = built_pieces(decl, here, out, language)
    calls = [("upload", str(video))]
    if thumbnail and thumbnail.is_file():
        calls.append(("thumbnail", str(thumbnail)))
    calls += [("caption", f"{lang}: {path}") for lang, path in captions.items()]
    if spec.get("playlist"):
        calls.append(("playlist", spec["playlist"]))
    units = sum(UNITS[kind] for kind, _ in calls)
    left = left_today(spec, home or out, units)
    return {
        "video": str(video),
        "title": title,
        "description": text,
        "language": language,
        "privacy": privacy,
        "publish_at": scheduled,
        "thumbnail": str(thumbnail) if thumbnail and thumbnail.is_file() else None,
        "captions": {lang: str(path) for lang, path in captions.items()},
        "playlist": spec.get("playlist"),
        "calls": [
            {"call": kind, "what": what, "units": UNITS[kind]} for kind, what in calls
        ],
        "units": units,
        "left": left,
    }


def execute(
    planned: dict, client, out: Path, name: str, home: Path | None = None
) -> dict:
    """Send what the plan lists through `client`, each call's units booked as it is
    spent (in `home`, beside the credentials), and the video id recorded beside the
    build. A retired record it replaces is kept in the new one's `history`."""
    home = home or out
    scheduled = (
        {"publish_at": planned["publish_at"]} if planned.get("publish_at") else {}
    )
    video_id = client.upload(
        planned["video"],
        planned["title"],
        planned["description"],
        planned["privacy"],
        planned["language"],
        **scheduled,
    )
    spend(home, UNITS["upload"])
    file = record_of(out, name, planned["language"])
    history = []
    if file.is_file():
        old = json.loads(file.read_text("utf-8"))
        history = [*old.pop("history", []), old]
    record = {
        "id": video_id,
        "title": planned["title"],
        "privacy": planned["privacy"],
        "uploaded": str(date.today()),
        **scheduled,
        "captions": [],
        **({"history": history} if history else {}),
    }
    file.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if planned["thumbnail"]:
        client.thumbnail(video_id, planned["thumbnail"])
        spend(home, UNITS["thumbnail"])
    for lang, path in planned["captions"].items():
        client.caption(video_id, lang, path)
        spend(home, UNITS["caption"])
        record["captions"].append(lang)
    if planned["playlist"]:
        client.playlist(video_id, planned["playlist"])
        spend(home, UNITS["playlist"])
        record["playlist"] = planned["playlist"]
    file.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return record


def operate(
    decl: dict,
    out: Path,
    language: str,
    action: str,
    *,
    home: Path,
    replaced_by: str | None = None,
    confirm_delete: bool = False,
    given: dict | None = None,
) -> dict:
    """UR94: what an operation on an uploaded cut sends and costs: `sync` (read it
    back), `retitle`, or `retire:unlist` / `retire:private` / `retire:delete`."""
    name = decl["video"]["name"]
    record = record_of(out, name, language)
    if not record.is_file():
        raise Refused(f"upload: {name}.{language} is not uploaded; upload it first")
    done = json.loads(record.read_text("utf-8"))
    if done.get("retired"):
        raise Refused(
            f"upload: {done['id']} was retired ({done['retired']['how']}); upload the "
            "cut again for a new record"
        )
    if action == "retire:delete" and not confirm_delete:
        raise Refused(
            f"upload: deleting {done['id']} cannot be undone; add --confirm-delete, or "
            "use --retire private to keep it (and its claim record) where only you "
            "can play it, or --retire unlist to keep it reachable by its link"
        )
    calls = OPERATIONS[action]
    planned = {
        "action": action,
        "id": done["id"],
        "record": str(record),
        "replaced_by": replaced_by,
        "calls": calls,
        "units": sum(UNITS[call] for call in calls),
    }
    if action == "retitle":
        description = out / f"{name}.{language}.description.txt"
        planned["title"] = title_of(decl, language)
        if given:
            planned["description"] = given["description"]
        else:
            planned["description"] = (
                description.read_text("utf-8") if description.is_file() else ""
            )
    planned["left"] = left_today(decl.get("upload") or {}, home, planned["units"])
    return planned


def carry_out(planned: dict, client, home: Path) -> dict:
    """Send an operation `operate` planned, book its units, and write the record."""
    record = Path(planned["record"])
    done = json.loads(record.read_text("utf-8"))
    action, video_id = planned["action"], planned["id"]
    if action == "sync":
        done.update(client.read(video_id))
        done["synced"] = str(date.today())
    elif action == "retitle":
        client.retitle(video_id, planned["title"], planned["description"])
        done.update(title=planned["title"], retitled=str(date.today()))
    elif action in ("retire:unlist", "retire:private"):
        privacy = RETIRED_AS[action.split(":")[1]]
        client.privacy(video_id, privacy)
        done["privacy"] = privacy
    else:
        client.delete(video_id)
    spend(home, planned["units"])
    if action.startswith("retire:"):
        done["retired"] = {"how": action.split(":")[1], "at": str(date.today())}
        if planned.get("replaced_by"):
            done["retired"]["replaced_by"] = planned["replaced_by"]
    record.write_text(
        json.dumps(done, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return done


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


_DURATION = re.compile(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?")


def seconds_of(duration: str | None) -> int:
    """An ISO 8601 duration as YouTube gives a video's length (`PT1M5S`), in seconds."""
    found = _DURATION.fullmatch(duration or "")
    if not found:
        return 0
    d, h, m, s = (int(part or 0) for part in found.groups())
    return d * 86400 + h * 3600 + m * 60 + s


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

    def upload(
        self, video, title, description, privacy, language, publish_at=None
    ) -> str:
        status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
        if publish_at:
            status["publishAt"] = publish_at
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "defaultLanguage": language,
                "defaultAudioLanguage": language,
            },
            "status": status,
        }
        media = self.http.MediaFileUpload(video, chunksize=-1, resumable=True)
        request = self.api.videos().insert(
            part="snippet,status", body=body, media_body=media
        )
        response = None
        while response is None:
            _, response = request.next_chunk()
        return response["id"]

    def _item(self, video_id, part) -> dict:
        found = self.api.videos().list(part=part, id=video_id).execute().get("items")
        if not found:
            raise Refused(f"upload: YouTube has no video {video_id}")
        return found[0]

    def read(self, video_id) -> dict:
        """A video's privacy, length in seconds and processing, as YouTube has it."""
        item = self._item(video_id, "status,contentDetails,processingDetails")
        return {
            "privacy": item["status"]["privacyStatus"],
            "seconds": seconds_of((item.get("contentDetails") or {}).get("duration")),
            "processing": (item.get("processingDetails") or {}).get("processingStatus"),
        }

    def retitle(self, video_id, title, description) -> None:
        snippet = self._item(video_id, "snippet")["snippet"]
        snippet.update(title=title, description=description)
        self.api.videos().update(
            part="snippet", body={"id": video_id, "snippet": snippet}
        ).execute()

    def privacy(self, video_id, privacy) -> None:
        """Change a video's privacy, sending back the status fields it has (UR112):
        the update replaces the whole part, so a field left out is cleared. A
        scheduled `publishAt` is dropped, or a video retired to private would still go
        public at its hour."""
        status = self._item(video_id, "status")["status"]
        kept = {key: status[key] for key in WRITABLE_STATUS if key in status}
        kept["privacyStatus"] = privacy
        self.api.videos().update(
            part="status", body={"id": video_id, "status": kept}
        ).execute()

    def delete(self, video_id) -> None:
        self.api.videos().delete(id=video_id).execute()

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


def arguments(argv):
    p = argparse.ArgumentParser(
        prog="urdido upload",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("declaration", nargs="?", help="the video's .toml")
    p.add_argument("--file", help="or an MP4 urdido did not build (UR94)")
    p.add_argument("--title", help="with --file: its title")
    p.add_argument("--description", help="with --file: a text file of its description")
    p.add_argument("--chapters", help="with --file: a text file of its chapter lines")
    p.add_argument("--thumbnail", help="with --file: its thumbnail")
    p.add_argument(
        "--captions", action="append", help="with --file: <language>=<file.srt>"
    )
    p.add_argument("--privacy", choices=PRIVACY, help="with --file: private by default")
    p.add_argument("--playlist", help="with --file: the playlist it joins")
    p.add_argument("--credentials", help="with --file: the OAuth folder")
    p.add_argument("--language", required=True)
    p.add_argument("--execute", action="store_true", help="send it; without, only plan")
    p.add_argument("--publish-at", help="schedule it: an ISO 8601 time with its zone")
    doing = p.add_mutually_exclusive_group()
    doing.add_argument("--sync", action="store_true", help="read an uploaded cut back")
    doing.add_argument(
        "--retitle", action="store_true", help="send the title and description again"
    )
    doing.add_argument(
        "--retire", choices=RETIRE, help="unlist it, make it private, or delete it"
    )
    p.add_argument("--replaced-by", help="with --retire: the video that replaces it")
    p.add_argument(
        "--confirm-delete", action="store_true", help="with --retire delete: mean it"
    )
    a = p.parse_args(argv)
    if bool(a.declaration) == bool(a.file):
        p.error("name a video.toml, or --file for a cut urdido did not build")
    return a


def main(argv: list[str] | None = None, client=None) -> int:
    a = arguments(argv)
    from types import SimpleNamespace

    from urdido.build import Build

    given = None
    if a.file:
        decl, folder, given = outside(a)
        build = SimpleNamespace(
            decl=decl, here=folder, out=folder, name=decl["video"]["name"]
        )
    else:
        build = Build(
            Path(a.declaration), SimpleNamespace(language=a.language, plan=True)
        )
    spec = build.decl.get("upload") or {}
    home = quota_home(spec, build.here, build.out)
    action = None
    if a.sync or a.retitle:
        action = "sync" if a.sync else "retitle"
    elif a.retire:
        action = f"retire:{a.retire}"
    if action:
        planned = operate(
            build.decl,
            build.out,
            a.language,
            action,
            home=home,
            replaced_by=a.replaced_by,
            confirm_delete=a.confirm_delete,
            given=given,
        )
        print(
            f"upload: {action} {planned['id']}, {planned['units']} units of the "
            f"{planned['left']} left today"
        )
        if a.execute:
            client = client or YouTube(credentials(spec, build.here))
            carry_out(planned, client, home)
            print(f"upload: {action} done; {planned['record']}")
        return 0
    planned = plan(
        build.decl,
        build.here,
        build.out,
        a.language,
        publish_at=a.publish_at,
        home=home,
        given=given,
    )
    for call in planned["calls"]:
        print(f"{call['call']}: {call['what']} ({call['units']} units)")
    scheduled = f", public at {planned['publish_at']}" if planned["publish_at"] else ""
    print(
        f"upload: {planned['units']} units of the {planned['left']} left today, "
        f"{planned['privacy']}{scheduled}"
    )
    if not a.execute:
        return 0
    if client is None:
        client = YouTube(credentials(spec, build.here))
    done = execute(planned, client, build.out, build.name, home)
    print(
        f"upload: {done['id']}, recorded in "
        f"{record_of(build.out, build.name, a.language)}"
    )
    return 0
