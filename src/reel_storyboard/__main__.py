"""Command line: reel-storyboard storyboard.json [--check] [--out out.json]

``storyboard.json`` is a storyboard dict (``sections`` with ``start``,
``end``, ``voiceover``, ``on_screen``). Prints the overlap ratio, the
pause map, and any rule problems. ``--check`` exits non-zero when the
storyboard breaks a rule. ``--build idea.json`` builds a storyboard
from an idea dict instead of reading a storyboard file.
"""

import argparse
import json
import sys
from pathlib import Path

from .storyboard import build, check_storyboard, overlap_ratio, pause_map, voiceover_words


def main(argv=None):
    p = argparse.ArgumentParser(prog="reel-storyboard",
                                description=__doc__)
    p.add_argument("storyboard", type=Path, nargs="?",
                   help="storyboard JSON file")
    p.add_argument("--build", type=Path, default=None,
                   help="build a storyboard from an idea JSON file")
    p.add_argument("--reel-id", default="reel-1")
    p.add_argument("--out", type=Path, default=None,
                   help="write the built storyboard as JSON")
    p.add_argument("--check", action="store_true",
                   help="exit non-zero if any rule is broken")
    p.add_argument("--quiet", action="store_true",
                   help="only print problems (or nothing when clean)")
    args = p.parse_args(argv)

    if args.build:
        idea = json.loads(args.build.read_text(encoding="utf-8"))
        board = build(idea, args.reel_id)
        if args.out:
            args.out.write_text(json.dumps(board, indent=2), encoding="utf-8")
    elif args.storyboard:
        board = json.loads(args.storyboard.read_text(encoding="utf-8"))
    else:
        p.error("give a storyboard file, or --build an idea file")
        return 2

    problems = check_storyboard(board)
    if not args.quiet:
        if voiceover_words(board):
            print("overlap ratio: %.2f (must be < 0.60)" % overlap_ratio(board))
        else:
            print("overlap ratio: not applicable (no voiceover words)")
        for i, seconds, reason in pause_map(board["sections"]):
            print("pause after section %d: %.1fs %s" % (i, seconds, reason))
        print("sections: %d, total: %ss" % (len(board["sections"]),
                                            board.get("total_seconds")))
    for problem in problems:
        print("PROBLEM: " + problem)
    if not problems and not args.quiet:
        print("OK — storyboard passes the rules")
    if args.check and problems:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
