"""UR75: the credit line and the licence come from what each take's record says."""

import json

import pytest

from urdido.errors import Refused
from urdido.narration import recorded, refuse_licences
from urdido.publish.description import credit
from urdido.publish.strings import strings


def take(folder, name, service, model, commercial, licence=""):
    file = folder / f"{name}.mp3"
    file.write_bytes(b"take")
    engine = {"model": model, "commercial": commercial}
    if licence:
        engine["licence"] = licence
    (folder / f"{name}.mp3.prov.json").write_text(
        json.dumps({"service": service, "engine": engine}), encoding="utf-8"
    )
    return str(file)


def test_a_take_says_what_made_it_and_a_stretched_copy_answers_for_it(tmp_path):
    file = take(tmp_path, "intro", "voicestudio", "voxcpm2", True, "Apache-2.0")
    assert recorded(file) == {
        "service": "voicestudio",
        "model": "voxcpm2",
        "licence": "Apache-2.0",
        "commercial": True,
    }
    assert recorded(str(tmp_path / "tempo-1.1" / "intro.mp3"))["model"] == "voxcpm2"
    assert recorded(str(tmp_path / "missing.mp3")) == {}


def test_the_credit_names_the_service_the_takes_recorded():
    en = strings("en")
    eleven = {"service": "elevenlabs", "model": "eleven_v3"}
    local = {"service": "voicestudio", "model": "voxcpm2"}
    assert credit([eleven, eleven], en) == en["generated"]
    assert credit([], en) == en["generated"]  # no record says otherwise
    assert (
        credit([local, local], en) == "Narration generated with voicestudio (voxcpm2)."
    )
    assert credit([local, eleven], strings("pt-BR")) == (
        "Narração gerada com voicestudio (voxcpm2), elevenlabs (eleven_v3)."
    )


def plan(*files):
    return {"spoken": {"en": [{"at": 0, "length": 1, "file": f} for f in files]}}


def test_a_non_commercial_take_is_refused_on_a_channel_that_earns(tmp_path):
    free = take(tmp_path, "intro", "voicestudio", "omnivoice", False, "CC-BY-NC-4.0")
    sold = take(tmp_path, "outro", "voicestudio", "voxcpm2", True)
    refuse_licences(plan(free, sold), commercial=False)
    refuse_licences(plan(free, sold), commercial=None)
    refuse_licences(plan(sold), commercial=True)
    with pytest.raises(Refused, match="omnivoice.*CC-BY-NC-4.0.*commercial is true"):
        refuse_licences(plan(free, sold), commercial=True)
