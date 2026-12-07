"""reel-storyboard — storyboard rules for short-form video.

Voiceover first, as a story — then the video is cut to it.
Voiceover and on-screen text are DIFFERENT scripts, written separately:

- voiceover: full natural spoken sentences, like telling a friend a
  story. Pauses, short sentences, emotion that changes. No digits, no
  numbered list, numbers as words ("first", "second", "a whole year").
- on_screen: 1-4 words only per cut, a hook or a keyword. It may be
  absent on some cuts. Never a numbered list, never "01 / 02 / 03".

A storyboard is a plain dict::

    {"reel_id": "r1", "total_seconds": 25, "sections": [
        {"start": 0, "end": 3,
         "voiceover": "I keep telling myself... I haven't done much this year.",
         "on_screen": "not much this year.",
         "footage": "person at a window at night, city lights",
         "sound": "low, quiet start", "pace": "fast, short",
         "delivery": "almost a whisper, like a thought you don't say out loud.",
         "pause_after": 0.5},
        ...
    ]}

The rules this package checks (see ``check_storyboard``):

- Voiceover is never the caption: the fraction of voiceover words that
  also appear on screen (``overlap_ratio``) must stay below 0.60.
- Pauses are real silences in the voice track, not "..." in the text:
  at least 3 pauses of 0.4s or more.
- One text layer on screen at any moment, 1-4 words, may be absent.
"""

import json
import re

RULES = [
    "Voiceover is never the caption — two separate scripts",
    "Numbers are words, never digits, in the voiceover",
    "Hindi words are phonetic in the TTS input only",
    "ONE text layer on screen at any moment, 1-4 words, may be absent",
    "Text large, middle of screen, not in top 10% or bottom 15%",
    "Footage must match the words, or use a plain dark background",
]

MAX_OVERLAP = 0.60
MIN_PAUSES = 3
MIN_PAUSE_SECONDS = 0.4
MAX_ON_SCREEN_WORDS = 4


def pause_map(sections):
    """Planned real pauses: [(after_section_index, seconds, reason)].
    A pause is a real silence in the voice track (ffmpeg gap), not a
    '...' in the text. At least 3 pauses >= 0.4s are required."""
    out = []
    for i, s in enumerate(sections):
        p = float(s.get("pause_after") or 0)
        if p > 0:
            out.append((i, p, s.get("delivery", "")))
    return out


def voiceover_text(storyboard):
    """All voiceover lines joined into one string."""
    return " ".join(s.get("voiceover") or "" for s in storyboard["sections"])


def on_screen_words(storyboard):
    """Lowercased words that appear on screen, in order."""
    words = []
    for s in storyboard["sections"]:
        words += re.findall(r"[A-Za-z']+", s.get("on_screen") or "")
    return [w.lower() for w in words]


def _spoken_text(voiceover):
    return re.sub(r"\[[^\]]*\]", " ", voiceover).strip()


def voiceover_words(storyboard):
    """Lowercased voiceover words, with [stage directions] removed."""
    return [w.lower() for w in re.findall(r"[A-Za-z']+", _spoken_text(voiceover_text(storyboard)))]


def _caption_overlap(vo, storyboard):
    on = set(on_screen_words(storyboard))
    return sum(1 for w in vo if w in on) / len(vo)


def overlap_ratio(storyboard):
    """Fraction of voiceover words that also appear on screen.
    Must be < 0.60 — the voiceover is not the caption.
    Returns 1.0 when there is no voiceover at all."""
    vo = voiceover_words(storyboard)
    return _caption_overlap(vo, storyboard) if vo else 1.0


def total_pause_seconds(sections):
    """Total planned silence across all sections, in seconds."""
    return round(sum(p for _, p, _ in pause_map(sections)), 2)


def check_storyboard(storyboard):
    """Check a storyboard against the rules. Returns a list of problems
    (plain strings); an empty list means it passes.

    Checks: nonempty voiceover, overlap ratio, enough real pauses, on-screen
    text 1-4 words, no voiceover digits, sections in order with end > start.
    """
    problems = []
    sections = storyboard.get("sections") or []
    if not sections:
        return ["storyboard has no sections"]
    vo = voiceover_words(storyboard)
    ratio = _caption_overlap(vo, storyboard) if vo else 0.0
    if ratio >= MAX_OVERLAP:
        problems.append(
            "overlap ratio %.2f is >= %.2f — the voiceover is the caption; "
            "rewrite the on-screen text" % (ratio, MAX_OVERLAP))
    real_pauses = [p for _, p, _ in pause_map(sections)
                   if p >= MIN_PAUSE_SECONDS]
    if len(real_pauses) < MIN_PAUSES:
        problems.append(
            "only %d pause(s) >= %.1fs — need at least %d, a human breathes"
            % (len(real_pauses), MIN_PAUSE_SECONDS, MIN_PAUSES))
    for i, s in enumerate(sections):
        n = len(re.findall(r"[A-Za-z']+", s.get("on_screen") or ""))
        if n > MAX_ON_SCREEN_WORDS:
            problems.append(
                "section %d has %d on-screen words (max %d): %r"
                % (i, n, MAX_ON_SCREEN_WORDS, s.get("on_screen")))
        voiceover = s.get("voiceover") or ""
        if not _spoken_text(voiceover):
            problems.append("section %d has no voiceover" % i)
        if re.search(r"\d", voiceover):
            problems.append(
                "section %d voiceover has a digit — write numbers as words"
                % i)
        if s.get("end", 0) <= s.get("start", 0):
            problems.append("section %d ends before it starts" % i)
        if i and s.get("start", 0) < sections[i - 1].get("end", 0):
            problems.append("section %d starts before the previous one ends" % i)
    return problems


# --- Example storyboards (from real reels, voice IDs removed) ---

EXAMPLE_KAL_SE = [
    {"start": 0, "end": 3, "voiceover": "[quietly] Bro said 'kal se' a whole year ago.",
     "on_screen": "a whole year.", "footage": "night city traffic",
     "sound": "low, sad, quiet start", "pace": "fast, short", "pause_after": 0.5},
    {"start": 3, "end": 7, "voiceover": "Eleven at night, and the same promise. Again.",
     "on_screen": "same promise.", "footage": "phone scrolling in bed, then phone put down",
     "sound": "low, steady", "pace": "slow", "pause_after": 0.6},
    {"start": 7, "end": 11, "voiceover": "First, the phone goes out of the room. Before eleven.",
     "on_screen": "phone out.", "footage": "phone placed on a hall table at night",
     "sound": "low, steady, soft thud on the put-down", "pace": "slow", "pause_after": 0.5},
    {"start": 11, "end": 15, "voiceover": "Then, one quiet hour, before anyone else wakes up.",
     "on_screen": "one quiet hour.", "footage": "quiet morning, window, cup, notebook",
     "sound": "quietest part", "pace": "slowest", "pause_after": 0.6},
    {"start": 15, "end": 18, "voiceover": "And the rule is simple. Never miss two days.",
     "on_screen": "don't miss two.", "footage": "calendar, streak ticked off",
     "sound": "music back up", "pace": "steady", "pause_after": 0.5},
    {"start": 18, "end": 25, "voiceover": "Still waiting for Monday? Send this to your 'kal se' friend.",
     "on_screen": "send it on.", "footage": "night city traffic",
     "sound": "music lifts", "pace": "firmer", "pause_after": 0.0},
]

EXAMPLE_YEAR_END = [
    {"start": 0, "end": 3,
     "voiceover": "I keep telling myself... I haven't done much this year.",
     "on_screen": "not much this year.", "footage": "person at a window at night, city lights",
     "sound": "low, quiet start", "pace": "fast, short — hook in the first frame",
     "delivery": "almost a whisper, like a thought you don't say out loud. Fast, short, a little sad.",
     "pause_after": 0.5},
    {"start": 3, "end": 7,
     "voiceover": "[slowly] Then one night I actually looked back. Really looked.",
     "on_screen": "", "footage": "desk, notebook, morning light",
     "sound": "low, steady", "pace": "slow, a pause after each sentence",
     "delivery": "slow, thoughtful. The voice drops, like remembering.",
     "pause_after": 0.8},
    {"start": 7, "end": 12,
     "voiceover": "[slowly] I learned one dish. I called home more. And I kept one friend close, even when it got hard.",
     "on_screen": "one dish. one call.", "footage": "kitchen, phone call, two friends walking",
     "sound": "quietest part", "pace": "slow, quiet",
     "delivery": "warm, slow. Each small win gets its own breath.",
     "pause_after": 0.6},
    {"start": 12, "end": 17,
     "voiceover": "[slowly] I walked out of a bad week... and into a better one.",
     "on_screen": "still here.", "footage": "street, walking, morning light",
     "sound": "low, steady", "pace": "slow, then a beat",
     "delivery": "slow, then a beat before 'and into a better one'.",
     "pause_after": 0.8},
    {"start": 17, "end": 21,
     "voiceover": "[firmer] That's not nothing, yaar. That's a year.",
     "on_screen": "that's a year.", "footage": "sunset, city skyline",
     "sound": "music lifts a little at 17s", "pace": "firmer, shorter sentences",
     "delivery": "firmer, a little faster, voice lifts. The turn.",
     "pause_after": 0.5},
    {"start": 21, "end": 25,
     "voiceover": "So send this to that one friend. The one who thinks their year was wasted.",
     "on_screen": "send it to them.", "footage": "night city traffic",
     "sound": "music lifts", "pace": "warm, firm — the send line",
     "delivery": "warm, direct, slow. Talk to one person, not a crowd.",
     "pause_after": 0.0},
]


def build(idea, reel_id):
    """Build a storyboard dict from an idea dict — pure, no file I/O.

    ``idea`` needs ``hook``; optional ``trend``, ``twist``,
    ``send_reason``, ``footage_needed``. Two hooks have full hand-written
    storyboards (the "kal se" and year-end reels above); anything else
    gets a generic three-part shape: hook, middle, send line.
    Returns the storyboard dict (with ``sections`` and ``rules``).
    """
    idea = idea or {}
    hook = idea.get("hook") or "I haven't done much this year."
    if "haven't done much" in hook.lower():
        sections = [dict(s) for s in EXAMPLE_YEAR_END]
    elif "kal se" in hook.lower():
        sections = [dict(s) for s in EXAMPLE_KAL_SE]
    else:
        footage = idea.get("footage_needed") or "night city"
        sections = [
            {"start": 0, "end": 3, "voiceover": "[quietly] " + hook,
             "on_screen": " ".join(hook.split()[:4]),
             "footage": footage, "sound": "low, quiet start",
             "pace": "fast, short"},
            {"start": 3, "end": 18,
             "voiceover": "Here is what actually happened. " + (idea.get("twist") or ""),
             "on_screen": "",
             "footage": footage, "sound": "low, steady",
             "pace": "slow", "pause_after": 0.8},
            {"start": 18, "end": 25,
             "voiceover": idea.get("send_reason") or "Send this to a friend.",
             "on_screen": "send it on.",
             "footage": footage, "sound": "music lifts",
             "pace": "firmer", "pause_after": 0.6},
            {"start": 25, "end": 28, "voiceover": hook,
             "on_screen": " ".join(hook.split()[:4]),
             "footage": footage, "sound": "music lifts",
             "pace": "firmer", "pause_after": 0.0},
        ]
    return {"reel_id": reel_id, "idea": idea,
            "total_seconds": sections[-1]["end"],
            "sections": sections, "rules": list(RULES)}


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


__all__ = [
    "EXAMPLE_KAL_SE",
    "EXAMPLE_YEAR_END",
    "MAX_ON_SCREEN_WORDS",
    "MAX_OVERLAP",
    "MIN_PAUSES",
    "MIN_PAUSE_SECONDS",
    "RULES",
    "build",
    "check_storyboard",
    "load_json",
    "on_screen_words",
    "overlap_ratio",
    "pause_map",
    "total_pause_seconds",
    "voiceover_text",
    "voiceover_words",
]
