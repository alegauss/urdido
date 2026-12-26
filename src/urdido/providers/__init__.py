"""The services urdido calls, behind small seams (UR25).

The rest of the code calls these and never runs a service itself: narration voices,
stock footage, reference frames, web capture and media measures all come through here.
Today one provider answers all of them (polyweave, in `urdido.providers.polyweave`); a
second provider for one seam changes this module, not its callers.
"""

from __future__ import annotations

from urdido.providers import polyweave as _provider

ProviderRefused = _provider.ProviderRefused


def available() -> bool:
    return _provider.available()


def unavailable() -> str:
    """Why the provider cannot run here, with the install that fixes it."""
    from urdido.extras import MissingExtra

    return str(MissingExtra(_provider.EXTRA, _provider.EXTRA))


def safe_area(root, subtitles: str, fonts: str | None = None) -> dict:
    """Which burned-in lines reach a platform's controls (the youtube-shorts bounds)."""
    return _provider.operation(
        "video.safe_area", root, subtitles=subtitles, fonts=fonts
    )


def accept(root, spec: str, subject: str) -> dict:
    """A file held to a spec of measured bounds: each predicate's value and verdict."""
    return _provider.operation("accept.check", root, spec=spec, subject=subject)


def operation(name: str, root, **parameters) -> dict:
    """One named operation of the provider, answered as data."""
    return _provider.operation(name, root, **parameters)


def voice_lines(
    root,
    script,
    locale: str,
    service: str,
    *,
    keys=None,
    spend=False,
    retake=None,
    reason=None,
) -> dict:
    """Plan or buy narration takes (`spend`), as the script file lists them; `retake`
    names current takes to buy again, `reason` says why (UR44, polyweave PW720)."""
    again = {"retake": list(retake), "reason": reason} if retake else {}
    return _provider.operation(
        "voice.lines",
        root,
        script=script,
        locale=locale,
        service=service,
        spend=str(bool(spend)).lower(),
        keys=keys,
        **again,
    )


def capture_web(root, source) -> dict:
    """Capture a declared web visit into the recording it names."""
    return _provider.operation("capture.web", root, source=source)


def shows(root, video: str, seconds: list[float], boxes: bool = False) -> dict:
    """What a local vision model says each frame of `video` (relative to `root`) at
    `seconds` shows, and the words on it (UR93): `{"frames": [{at, shows, text}]}`.
    With `boxes`, each frame also has `blocks`, its text as `{text, box}` with the box
    in fractions of the frame (UR108)."""
    return _provider.operation(
        "picture.shows", root, video=video, seconds=seconds, boxes=boxes
    )


def heard(root, take: str, text: str, transcriber: str | None = None) -> list[dict]:
    """A take's words with their times, heard on this machine by the provider's local
    transcriber (UR75), for a voice that costs nothing: `[{text, start, end}]`. `take`
    is relative to `root`; the take's record gives the language it was read in.
    `transcriber` names a model other than the project's (UR150)."""
    from urdido.errors import Refused

    other = {"transcriber": transcriber} if transcriber else {}
    answer = _provider.operation("sound.speech", root, take=take, text=text, **other)
    words = answer.get("words") or []
    if not words:
        raise Refused(
            f"{take}: the provider's local transcriber timed no words; install "
            "faster-whisper where the provider runs, or use a priced transcriber"
        )
    return [{"text": w["word"], "start": w["start"], "end": w["end"]} for w in words]


class Heard:
    """A transcriber (`(name, audio, language) -> words`) for one take, heard by the
    provider on this machine (UR75)."""

    service = "local speech"

    def __init__(self, root, take: str, text: str, transcriber: str | None = None):
        self.root, self.take, self.text = root, take, text
        self.transcriber = transcriber

    def __call__(self, name: str, audio: bytes, language: str) -> list[dict]:
        other = {"transcriber": self.transcriber} if self.transcriber else {}
        return heard(self.root, self.take, self.text, **other)


def config(root) -> dict:
    """The provider's project configuration (its services and prices)."""
    return _provider.config(root)


def config_file(root):
    return _provider.config_file(root)


def work_dir(root, *parts: str):
    """A folder for urdido's own state under the provider's work folder."""
    return _provider.work_dir(root, *parts)
