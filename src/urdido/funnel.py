"""Which link of the funnel holds each video, read off Studio's content export (UR73).

    urdido funnel <content.csv> [--traffic <sources.csv>] [--json]

The input is Studio's content report (Analytics > Content > See more > Export > CSV, the
`Dados da tabela.csv` / `Table data.csv` of the download): one row per video with its
duration, views, watch hours, subscribers, thumbnail impressions and click-through.
Columns are found by their names in Portuguese or English, never by position, so an
export in either language reads the same. The `Total` row is the channel's, and skipped.

For each video: the average share viewed (watch hours over views and duration), the
views that came from thumbnails (impressions times click-through, an estimate), the
subscribers per view, and the first broken link, read in order. The rules are the
heuristics youtube-agent-pro's funnel and claude-youtube's analytics guide give (read on
2026-11-12; marketing VM32), kept as heuristics, and each report names the one it
applied:

1. impressions: under 1,000 means YouTube is not offering the video;
2. click-through: under 4% is the title and the thumbnail;
3. average viewed: under 40% is the opening, and the retention curve says where;
4. subscribers per view: under 0.1% means the ending asks for nothing.

A Short (60 s or less) is read without click-through, and its link is not judged: the
content report does not carry how many chose to watch against how many swiped, which is
a Short's number (Studio > Short > Analytics > Audience).

With `--traffic`, Studio's traffic-source export, a source holding more than 60% of the
views is named: one source is a warning, and views from outside YouTube watch less.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from urdido.retention import RetentionRefused, number

SHORT = 60.0
IMPRESSIONS = 1000
CLICK_THROUGH = 4.0
VIEWED = 40.0
SUBSCRIBED = 0.1
ONE_SOURCE = 60.0

#: Each column by the parts its name holds, Portuguese or English, lower-cased; a part
#: after "!" must not be there (the click-through column also says "impressions").
COLUMNS = {
    "title": (("título",), ("title",)),
    "published": (("publica",), ("publish",)),
    "duration": (("dura", "!média", "!medio"), ("duration", "!average")),
    "views": (("visualiza", "!média", "!dura"), ("views", "!average")),
    "watch_hours": (("exibi",), ("watch time",)),
    "subscribers": (("inscrit",), ("subscriber",)),
    "impressions": (("impress", "!clique", "!click"),),
    "click_through": (("taxa de cliques",), ("click-through",), ("click through",)),
}


def _matches(header: str, parts: tuple[str, ...]) -> bool:
    return all(
        (p[1:] not in header) if p.startswith("!") else (p in header) for p in parts
    )


def columns(header: list[str]) -> dict[str, int]:
    """Where each column is, by its name; a column the funnel needs that is missing is
    refused by name."""
    lowered = [h.strip().lower() for h in header]
    found = {}
    for key, spellings in COLUMNS.items():
        for i, name in enumerate(lowered):
            if any(_matches(name, parts) for parts in spellings):
                found.setdefault(key, i)
                break
    needed = ("duration", "views", "watch_hours", "subscribers")
    missing = [key for key in needed if key not in found]
    if missing:
        raise RetentionRefused(
            f"no {', '.join(missing)} column in the content export "
            f"({', '.join(header)})"
        )
    return found


def rows(file: Path) -> list[dict]:
    """Each video of a content export, its numbers read, the channel's total skipped."""
    with open(file, encoding="utf-8-sig", newline="") as handle:
        table = list(csv.reader(handle))
    if len(table) < 2:
        raise RetentionRefused(f"{file.name}: no videos in it")
    at = columns(table[0])
    videos = []
    for row in table[1:]:
        if not row or row[0].strip().lower() in ("total", ""):
            continue
        video = {"id": row[0].strip()}
        for key, i in at.items():
            text = row[i].strip() if i < len(row) else ""
            video[key] = text if key in ("title", "published") else number(text)
        videos.append(video)
    return videos


def _first_broken(links: list[dict]) -> dict | None:
    return next((link for link in links if link["broken"]), None)


def read(video: dict) -> dict:
    """One video's funnel: its measures, each link with the rule it was held to, and the
    first broken one."""
    duration = video.get("duration") or 0
    views = video.get("views") or 0
    hours = video.get("watch_hours") or 0
    subscribers = video.get("subscribers") or 0
    impressions = video.get("impressions")
    click = video.get("click_through")
    short = 0 < duration <= SHORT
    viewed = hours * 3600 / views / duration * 100 if views and duration else None
    per_view = subscribers / views * 100 if views else None
    links = []
    if not short:
        if impressions is not None:
            links.append(
                {
                    "link": "impressions",
                    "value": impressions,
                    "rule": f"under {IMPRESSIONS:,} is not offered",
                    "broken": impressions < IMPRESSIONS,
                }
            )
        if click is not None:
            links.append(
                {
                    "link": "click-through",
                    "value": click,
                    "rule": f"under {CLICK_THROUGH:g}% is the title and thumbnail",
                    "broken": click < CLICK_THROUGH,
                }
            )
        if viewed is not None:
            links.append(
                {
                    "link": "average viewed",
                    "value": round(viewed, 1),
                    "rule": f"under {VIEWED:g}% is the opening",
                    "broken": viewed < VIEWED,
                }
            )
        if per_view is not None:
            links.append(
                {
                    "link": "subscribers per view",
                    "value": round(per_view, 3),
                    "rule": f"under {SUBSCRIBED:g}% is an ending that asks nothing",
                    "broken": per_view < SUBSCRIBED,
                }
            )
    first = _first_broken(links)
    return {
        **{k: video.get(k) for k in ("id", "title", "published")},
        "short": short,
        "duration": duration,
        "views": views,
        "impressions": impressions,
        "click_through": click,
        "from_thumbnails": round(impressions * click / 100)
        if impressions is not None and click is not None
        else None,
        "average_viewed": round(viewed, 1) if viewed is not None else None,
        "subscribers": subscribers,
        "subscribers_per_view": round(per_view, 3) if per_view is not None else None,
        "links": links,
        "first_broken": first["link"] if first else None,
    }


def traffic(file: Path) -> dict:
    """The traffic-source export: each source's share of the views, and one holding
    more than 60% of them named."""
    with open(file, encoding="utf-8-sig", newline="") as handle:
        table = list(csv.reader(handle))
    if len(table) < 2:
        raise RetentionRefused(f"{file.name}: no traffic sources in it")
    header = [h.strip().lower() for h in table[0]]
    views_at = next(
        (i for i, h in enumerate(header) if "visualiza" in h or h.startswith("views")),
        None,
    )
    if views_at is None:
        raise RetentionRefused(f"{file.name}: no views column ({', '.join(table[0])})")
    sources = {}
    for row in table[1:]:
        if not row or row[0].strip().lower() in ("total", ""):
            continue
        sources[row[0].strip()] = number(row[views_at]) or 0
    total = sum(sources.values())
    shares = {k: round(v / total * 100, 1) for k, v in sources.items()} if total else {}
    top = max(shares, key=shares.get, default=None)
    return {
        "shares": shares,
        "one_source": top if top and shares[top] > ONE_SOURCE else None,
        "rule": f"more than {ONE_SOURCE:g}% from one source",
    }


def report(content: Path, sources: Path | None = None) -> dict:
    videos = [read(v) for v in rows(content)]
    out = {"videos": videos}
    if sources:
        out["traffic"] = traffic(sources)
    return out


def _amount(value, suffix: str = "") -> str:
    return "-" if value is None else f"{value:g}{suffix}"


def text(found: dict) -> str:
    """The report as the review quotes it."""
    lines = []
    for v in found["videos"]:
        name = v.get("title") or v["id"]
        if v["short"]:
            lines.append(
                f"{name} (a Short, {v['duration']:g} s): {v['views']:g} views, "
                f"{_amount(v['average_viewed'], '%')} viewed, {v['subscribers']:g} "
                "subscribers; chose-to-view is not in the content report"
            )
            continue
        lines.append(
            f"{name}: {_amount(v['impressions'])} impressions, "
            f"{_amount(v['click_through'], '%')} click-through, {v['views']:g} views, "
            f"~{_amount(v['from_thumbnails'])} from thumbnails, "
            f"{_amount(v['average_viewed'], '%')} viewed, "
            f"{v['subscribers']:g} subscribers"
        )
        broken = next((link for link in v["links"] if link["broken"]), None)
        lines.append(
            f"  first broken link: {broken['link']} "
            f"({broken['value']:g}; {broken['rule']})"
            if broken
            else "  no link broken by these rules"
        )
    if "traffic" in found:
        t = found["traffic"]
        if t["one_source"]:
            lines.append(
                f"traffic: {t['one_source']} holds {t['shares'][t['one_source']]:g}% "
                f"of the views ({t['rule']})"
            )
        else:
            lines.append("traffic: no source holds more than 60% of the views")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="urdido funnel",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("content", type=Path, help="Studio's content report CSV")
    parser.add_argument("--traffic", type=Path, help="Studio's traffic-source CSV")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)
    found = report(args.content, args.traffic)
    print(json.dumps(found, ensure_ascii=False, indent=2) if args.json else text(found))
    return 0
