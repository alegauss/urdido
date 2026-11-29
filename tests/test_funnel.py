"""UR73: the funnel read off Studio's content export, its first broken link named."""

import json

import pytest

from urdido import funnel
from urdido.retention import RetentionRefused

PT = (
    "Conteúdo,Título do vídeo,Horário de publicação do vídeo,Duração,"
    "Duração média da visualização,Visualizações,Tempo de exibição (horas),Inscritos,"
    "Impressões,Taxa de cliques de impressões (%)\n"
    "Total,,,,,602,4.1,1,125,14.2\n"
    # The VM32 review's long videos (marketing, 2026-11-24): 300 s each, watch hours
    # set so the average viewed is what the review read.
    "aaa,Scion,11 de nov. de 2026,300,0:22,406,2.5037,0,66,10.6\n"
    "bbb,Docker,10 de nov. de 2026,300,0:31,27,0.23175,0,47,21.3\n"
    "ccc,Git não aguentou a IA,12 de nov. de 2026,35,0:07,131,0.267,0,,\n"
)
EN = (
    "Content,Video title,Video publish time,Duration,Views,Watch time (hours),"
    "Subscribers,Impressions,Impressions click-through rate (%)\n"
    "Total,,,,500,40,9,30000,5\n"
    "ddd,Held,Nov 1 2026,600,500,40,1,30000,5\n"
)


def written(tmp_path, name, text):
    file = tmp_path / name
    file.write_text(text, encoding="utf-8-sig")
    return file


def test_the_vm32_review_reads_impressions_first_for_the_long_videos(tmp_path):
    found = funnel.report(written(tmp_path, "Dados da tabela.csv", PT))
    scion, docker, short = found["videos"]
    assert scion["title"] == "Scion" and scion["average_viewed"] == pytest.approx(7.4)
    assert scion["from_thumbnails"] == 7 and docker["from_thumbnails"] == 10
    assert [scion["first_broken"], docker["first_broken"]] == ["impressions"] * 2
    assert scion["links"][0]["rule"] == "under 1,000 is not offered"
    assert short["short"] and short["first_broken"] is None and short["links"] == []
    shown = funnel.text(found)
    assert "Scion: 66 impressions, 10.6% click-through, 406 views" in shown
    assert "first broken link: impressions (66; under 1,000 is not offered)" in shown
    assert (
        "a Short, 35 s" in shown
        and "chose-to-view is not in the content report" in shown
    )


def test_an_english_export_reads_the_same_and_a_held_video_breaks_late(tmp_path):
    (video,) = funnel.report(written(tmp_path, "Table data.csv", EN))["videos"]
    assert video["average_viewed"] == pytest.approx(48.0)
    assert (
        video["first_broken"] is None
    )  # 0.2% subscribed, 48% viewed, 5% click-through


def test_a_source_holding_most_of_the_views_is_named(tmp_path):
    sources = written(
        tmp_path,
        "sources.csv",
        "Origem do tráfego,Visualizações,Tempo de exibição (horas)\n"
        "Total,500,10\nAnúncios do YouTube,420,6\nPesquisa do YouTube,80,4\n",
    )
    found = funnel.report(written(tmp_path, "c.csv", EN), sources)
    assert found["traffic"]["one_source"] == "Anúncios do YouTube"
    assert "holds 84% of the views" in funnel.text(found)


def test_an_export_without_the_columns_the_funnel_needs_is_refused(tmp_path):
    with pytest.raises(RetentionRefused, match="no duration, views"):
        funnel.report(written(tmp_path, "x.csv", "Content,Title\nTotal,\na,b\n"))


def test_the_command_prints_json(tmp_path, capsys):
    assert funnel.main([str(written(tmp_path, "c.csv", EN)), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["videos"][0]["id"] == "ddd"
