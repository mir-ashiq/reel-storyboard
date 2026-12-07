# reel-storyboard

Storyboard rules for short-form video. Voiceover and on-screen text
are two separate scripts: the voiceover tells a story, the on-screen
text is 1–4 words per cut. This package builds storyboards from an
idea and checks them against those rules. Pure Python, no
dependencies, no network, no API keys.

## The rules

- **Every section needs voiceover.** Blank lines and stage directions alone
  are reported by section.
- **Voiceover is never the caption.** The fraction of voiceover words
  that also appear on screen (`overlap_ratio`) must stay below 0.60.
- **Pauses are real silences**, not "..." in the text. At least 3
  pauses of 0.4s or more, made as silence gaps in the voice track.
- **One text layer on screen**, 1–4 words, may be absent on some cuts.
- Numbers are words, never digits, in the voiceover.
- Footage must match the words, or use a plain dark background.

## Install

```bash
pip install reel-storyboard
```

## Example (10 lines)

```python
from reel_storyboard import build, check_storyboard, overlap_ratio

board = build({"hook": "365 days of kal se."}, "reel-1")
print(overlap_ratio(board))   # 0.24 — voiceover is not the caption
print(check_storyboard(board))  # [] — passes the rules

bad = {"sections": [
    {"start": 0, "end": 3, "voiceover": "hello world today",
     "on_screen": "hello world", "pause_after": 0.1},
]}
print(check_storyboard(bad))
# ['overlap ratio 1.00 is >= 0.60 — ...', 'only 0 pause(s) >= 0.4s — ...']
```

Or from the command line, with a storyboard JSON file
(see `examples/storyboard.json`):

```bash
reel-storyboard examples/storyboard.json --check
reel-storyboard --build examples/idea.json --reel-id reel-1 --out out.json
```

## Checking the example storyboard

`examples/storyboard.json` is a hand-written 15-second storyboard:
four sections (the "kal se" reel), each with a voiceover line, 1–4
words of on-screen text, a pause, and the footage to shoot. Walk
through it with the checker:

```bash
reel-storyboard examples/storyboard.json --check
```

The command prints the overlap ratio (voiceover words that also
appear on screen), the pause map, and the section count, then exits
0 because no rule is broken:

```text
overlap ratio: 0.29 (must be < 0.60)
pause after section 0: 0.5s
pause after section 1: 0.6s
pause after section 2: 0.5s
pause after section 3: 0.6s
sections: 4, total: 15s
OK — storyboard passes the rules
```

`--check` is the CI gate: exit code 0 means the storyboard passes
every rule, and 1 means at least one `PROBLEM:` line was printed.
Add `--quiet` to print only the problems (nothing at all when the
storyboard is clean).

## Who this is for

If you make Instagram Reels, TikTok videos, or YouTube Shorts, you
already know the failure mode: you write a good voiceover, then put
the same words on screen as captions, and the viewer reads instead
of listening. This package is the check that stops that.

A reel storyboard is the plan for a short-form video — what is said,
what is shown on screen, and where the pauses fall — written before
any recording or editing starts. Creators use it to plan a reel
script in the morning and shoot it in the afternoon: build the
storyboard from a hook, run the checker, and fix the two problems it
catches most often — the voiceover becoming the caption, and a script
with no place to breathe. It is also useful as a voiceover captions
check inside a bigger pipeline: feed it the storyboard your editor
or AI tool produced and it will tell you, in plain words, what
breaks the rules before you spend an hour cutting footage.

## What it does not do

- No transcription, no voice synthesis, no video cutting. It checks
  and builds the *plan* — the storyboard — that the rest of a reel
  pipeline cuts to.
- No network, no keys, no accounts.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Good first issues are
labelled `good first issue`.

## Licence

MIT. See [LICENSE](LICENSE).
