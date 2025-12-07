from dataclasses import dataclass
from ytdlp import Subtitle
from copy import deepcopy

@dataclass()
class Phrase:
    startMs: int
    durationMs: int
    endMs: int
    subs: list[Subtitle]

def searchPhrase(phrase: str, subs: list[Subtitle]) -> list[Phrase]:
    foundPhrases: list[Phrase] = []
    splitPhrase: list[str] = phrase.lower().split(' ')
    if len(splitPhrase) == 0:
        return foundPhrases

    matchingSubs: list[Subtitle] = []

    for sub in subs:
        word = splitPhrase[len(matchingSubs)] if 0 <= len(matchingSubs) < len(splitPhrase) else None
        print("word =", word, "matchingSubs =", matchingSubs, "sub =", sub)
        if sub.txt == word: # word matches
            matchingSubs.append(sub)
        elif word is None: # found phrase
            totalDuration = sum([sub.durationMs for sub in matchingSubs])
            ph = Phrase(matchingSubs[0].startMs, totalDuration, matchingSubs[0].startMs + totalDuration, deepcopy(matchingSubs))
            foundPhrases.append(ph)
            matchingSubs = [] 
        elif sub.txt != word: # phrase incomplete
            matchingSubs = []

    if len(matchingSubs) == len(splitPhrase):
            totalDuration = sum([sub.durationMs for sub in matchingSubs])
            ph = Phrase(matchingSubs[0].startMs, totalDuration, matchingSubs[0].startMs + totalDuration, deepcopy(matchingSubs))
            foundPhrases.append(ph)

    return foundPhrases

def searchPhrases(phrases: list[str], subs: list[Subtitle]) -> list[Phrase]:
    found: list[Phrase] = []

    for phrase in phrases:
        found.extend(searchPhrase(phrase, subs))

    return found
