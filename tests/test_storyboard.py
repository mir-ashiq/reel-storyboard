import json
import subprocess
import sys
from pathlib import Path

import pytest

from reel_storyboard import (
    EXAMPLE_KAL_SE,
    EXAMPLE_YEAR_END,
    build,
    check_storyboard,
    on_screen_words,
    overlap_ratio,
    pause_map,
    total_pause_seconds,
    voiceover_text,
    voiceover_words,
)

HERE = Path(__file__).parent


def board(sections):
    return {"reel_id": "t", "total_seconds": 25, "sections": sections}


def good_sections():
    return [
        {"start": 0, "end": 3, "voiceover": "[quietly] Bro said kal se a whole year ago.",
         "on_screen": "a whole year.", "pause_after": 0.5},
        {"start": 3, "end": 7, "voiceover": "Eleven at night, and the same promise.",
         "on_screen": "same promise.", "pause_after": 0.6},
        {"start": 7, "end": 11, "voiceover": "First, the phone goes out of the room.",
         "on_screen": "phone out.", "pause_after": 0.5},
        {"start": 11, "end": 15, "voiceover": "Then, one quiet hour, before anyone wakes.",
         "on_screen": "one quiet hour.", "pause_after": 0.6},
    ]


def test_pause_map_lists_only_positive_pauses():
    pauses = pause_map(good_sections())
    assert len(pauses) == 4
    assert pauses[0] == (0, 0.5, "")
    assert total_pause_seconds(good_sections()) == 2.2


def test_pause_map_skips_zero_and_missing():
    sections = [{"start": 0, "end": 3, "voiceover": "hi", "pause_after": 0.0},
                {"start": 3, "end": 6, "voiceover": "there"}]
    assert pause_map(sections) == []


def test_voiceover_words_strip_stage_directions():
    b = board([{"start": 0, "end": 3, "voiceover": "[slowly] I walked out.",
                "on_screen": ""}])
    assert voiceover_words(b) == ["i", "walked", "out"]


def test_on_screen_words_lowercased():
    b = board([{"start": 0, "end": 3, "voiceover": "", "on_screen": "Not Much This Year."}])
    assert on_screen_words(b) == ["not", "much", "this", "year"]


def test_voiceover_text_joins_sections():
    text = voiceover_text(board(good_sections()))
    assert text.startswith("[quietly] Bro said")
    assert "Then, one quiet hour" in text


def test_overlap_low_for_good_storyboard():
    assert overlap_ratio(board(good_sections())) < 0.60


def test_overlap_high_when_voiceover_is_the_caption():
    sections = [
        {"start": 0, "end": 3, "voiceover": "hello world",
         "on_screen": "hello world", "pause_after": 0.5},
        {"start": 3, "end": 6, "voiceover": "hello world",
         "on_screen": "hello world", "pause_after": 0.5},
        {"start": 6, "end": 9, "voiceover": "hello world",
         "on_screen": "hello world", "pause_after": 0.5},
    ]
    assert overlap_ratio(board(sections)) == 1.0


def test_overlap_empty_voiceover_is_one():
    assert overlap_ratio(board([{"start": 0, "end": 3, "voiceover": "",
                                 "on_screen": "hi"}])) == 1.0


def test_check_passes_good_storyboard():
    assert check_storyboard(board(good_sections())) == []


def test_check_flags_high_overlap():
    sections = [
        {"start": 0, "end": 3, "voiceover": "hello world today",
         "on_screen": "hello world", "pause_after": 0.5},
        {"start": 3, "end": 6, "voiceover": "hello world today",
         "on_screen": "hello world", "pause_after": 0.5},
        {"start": 6, "end": 9, "voiceover": "hello world today",
         "on_screen": "hello world", "pause_after": 0.5},
    ]
    problems = check_storyboard(board(sections))
    assert any("overlap" in p for p in problems)


@pytest.mark.parametrize("line", ["", "  ", "[quietly]", None])
def test_check_flags_a_section_without_voiceover(line):
    sections = good_sections()
    if line is None:
        del sections[1]["voiceover"]
    else:
        sections[1]["voiceover"] = line
    assert check_storyboard(board(sections)) == ["section 1 has no voiceover"]


def test_cli_explains_empty_voiceover_instead_of_caption_overlap(tmp_path):
    sections = good_sections()
    for section in sections:
        section["voiceover"] = ""
    target = tmp_path / "no_voiceover.json"
    target.write_text(json.dumps(board(sections)), encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "reel_storyboard", str(target),
                        "--check"], capture_output=True, text=True)
    assert r.returncode == 1
    assert "section 0 has no voiceover" in r.stdout
    assert "section 3 has no voiceover" in r.stdout
    assert "overlap ratio: not applicable (no voiceover words)" in r.stdout
    assert "the voiceover is the caption" not in r.stdout


def test_check_flags_too_few_pauses():
    sections = [{"start": 0, "end": 3, "voiceover": "something new here",
                 "on_screen": "new.", "pause_after": 0.2}]
    problems = check_storyboard(board(sections))
    assert any("pause" in p for p in problems)


def test_check_flags_long_on_screen_text():
    sections = good_sections()
    sections[0]["on_screen"] = "this is far too many words on screen"
    problems = check_storyboard(board(sections))
    assert any("on-screen words" in p for p in problems)


def test_check_flags_digits_in_voiceover():
    sections = good_sections()
    sections[0]["voiceover"] = "I did this 3 times."
    problems = check_storyboard(board(sections))
    assert any("digit" in p for p in problems)


def test_check_flags_bad_timing():
    sections = good_sections()
    sections[1]["end"] = 2
    problems = check_storyboard(board(sections))
    assert any("ends before" in p or "starts before" in p for p in problems)


def test_check_empty_storyboard():
    assert check_storyboard({"sections": []}) == ["storyboard has no sections"]


def test_build_kal_se_uses_example():
    b = build({"hook": "365 days of kal se."}, "r1")
    assert len(b["sections"]) == len(EXAMPLE_KAL_SE)
    assert b["total_seconds"] == 25
    assert b["rules"]
    assert "voice_id" not in json.dumps(b)


def test_build_year_end_uses_example():
    b = build({"hook": "I haven't done much this year."}, "r2")
    assert len(b["sections"]) == len(EXAMPLE_YEAR_END)
    assert b["total_seconds"] == 25
    assert check_storyboard(b) == []


def test_build_generic_hook():
    b = build({"hook": "I quit sugar for a month.",
               "twist": "Day one was the hardest.",
               "send_reason": "Send it to a friend who needs a reset.",
               "footage_needed": "kitchen, morning light"}, "r3")
    assert b["sections"][0]["voiceover"].startswith("[quietly] I quit sugar")
    assert b["total_seconds"] == 28


def test_example_storyboards_pass():
    assert check_storyboard({"sections": EXAMPLE_KAL_SE}) == []
    assert check_storyboard({"sections": EXAMPLE_YEAR_END}) == []


def test_cli_check_passes_good_example(tmp_path):
    target = tmp_path / "board.json"
    target.write_text(json.dumps(board(good_sections())), encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "reel_storyboard", str(target),
                        "--check"], capture_output=True, text=True)
    assert r.returncode == 0
    assert "OK" in r.stdout


def test_cli_check_on_example_storyboard():
    """The README walks through --check on examples/storyboard.json;
    that command must pass, from the repo root."""
    example = (Path(__file__).resolve().parents[1]
               / "examples" / "storyboard.json")
    r = subprocess.run([sys.executable, "-m", "reel_storyboard", str(example),
                        "--check"], capture_output=True, text=True)
    assert r.returncode == 0
    assert "overlap ratio" in r.stdout
    assert "OK — storyboard passes the rules" in r.stdout


def test_cli_check_fails_bad_storyboard(tmp_path):
    sections = [{"start": 0, "end": 3, "voiceover": "hello world today",
                 "on_screen": "hello world", "pause_after": 0.1}]
    target = tmp_path / "bad.json"
    target.write_text(json.dumps(board(sections)), encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "reel_storyboard", str(target),
                        "--check"], capture_output=True, text=True)
    assert r.returncode == 1
    assert "PROBLEM" in r.stdout


def test_cli_build_writes_file(tmp_path):
    idea = tmp_path / "idea.json"
    idea.write_text(json.dumps({"hook": "365 days of kal se."}), encoding="utf-8")
    out = tmp_path / "out.json"
    r = subprocess.run([sys.executable, "-m", "reel_storyboard", "--build",
                        str(idea), "--reel-id", "r9", "--out", str(out)],
                       capture_output=True, text=True)
    assert r.returncode == 0
    assert json.loads(out.read_text())["reel_id"] == "r9"
