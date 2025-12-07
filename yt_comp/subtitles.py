from dataclasses import dataclass
import re
from types import SimpleNamespace
import yt_dlp
import requests
import json
from typing import Any, List, Optional
from itertools import pairwise

@dataclass()
class Subtitle:
    startMs: int
    durationMs: int
    txt: str

def getVideoInfo(id: str) -> dict[str, Any]:
    with yt_dlp.YoutubeDL({}) as ydl:
        return ydl.extract_info(f"https://www.youtube.com/watch?v={id}", download=False) # type: ignore

def getEvents(info: dict[str, Any]) -> list[dict[str, Any]]:
    autocaptions: dict[str, Any] | None = info.get("automatic_captions") # type: ignore
    if autocaptions is None:
        raise ValueError("no automatic_captions in info")
    en_captions: list[dict[str, Any]] = autocaptions.get("en") # type: ignore
    if en_captions is None:
        raise ValueError("no en in automatic_captions")
    url: str | None = None
    
    for cap in en_captions:
        ext = cap.get("ext")
        if ext is None:
            raise ValueError("no ext in en caption")
        if ext == "json3":
            url = cap.get("url")

    if url is None:
        raise ValueError("no url in en")

    resp = requests.get(url)
    resp.raise_for_status()
    
    events: list[dict[str, Any]] | None = resp.json().get("events")
    if events is None:
        raise ValueError("no events in subtitles")

    return events

@dataclass
class Segment:
    utf8: str
    tOffsetMs: int

    def __init__(self, utf8: str = "", tOffsetMs: int = 0, **_: Any):
        self.utf8 = utf8
        self.tOffsetMs = tOffsetMs

@dataclass
class Event:
    tStartMs: int
    dDurationMs: int
    segs: List[Segment]

    def __init__(
        self,
        tStartMs: int = 0,
        dDurationMs: int = 0,
        segs: Optional[List[dict]] = None,
        **_: Any,
    ):
        self.tStartMs = tStartMs
        self.dDurationMs = dDurationMs

        # convert segs dicts → Segment objects
        self.segs = []
        if segs:
            for seg in segs:
                # seg may already be a dict OR a Segment
                if isinstance(seg, Segment):
                    self.segs.append(seg)
                else:
                    self.segs.append(Segment(**seg))
    
def parseSubtitles(events: list[dict[str, Any]]) -> list[Subtitle]:
    """Parses the `events` object of YouTube's timedtext.

    The structure is funky, but here's what i can understand of it:
    Each "event" has a tStartMs, which is the number of milliseconds where it starts.
    They also have a dDurationMs, which is how long they should be on screen.
    
    There's always a first element that appears to last the whole video, with no segments.
    The rest of the events have a "segs" array, which contains objects with the following format:
        "utf8" - utf8 text of the segment. Usually a single word or a newline. This is the only required element
        "acAsrConf" - unknown
        "tOffsetMs" - when the segment appears after the event
    """
    subs: list[Subtitle] = []

    seq = (
            (Event(**json.loads(json.dumps(event))),
        Segment(**json.loads(json.dumps(segment))),)
            for event in events
            for segment in event.get("segs", []) # type: ignore
    )

    for (event, segment), (next_event, next_segment) in pairwise(seq):
        txt = re.sub(r'[^a-zA-Z0-9а-яА-Я]', '', segment.utf8.lower())
        if txt == '\n' or txt.isspace() or len(txt) == 0: continue

        sub = Subtitle(event.tStartMs + segment.tOffsetMs, -1, txt)
        if next_event == event:
            sub.durationMs = next_segment.tOffsetMs - segment.tOffsetMs
        else:
            sub.durationMs = next_event.tStartMs - sub.startMs + next_segment.tOffsetMs
        subs.append(sub)


    return subs
