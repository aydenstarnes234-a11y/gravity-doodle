#!/usr/bin/env python3
"""Turn a video script (content/scripts/NN-*.md) into an SRT caption file.

Script format (see content/scripts/README.md):

    ## HOOK [0:00-0:02]
    SCREEN: ...
    VO: ...
    CAPTIONS:
    - First caption line
    - Second caption line

Each section's captions are spread evenly across its time window.

Usage:
    python3 tools/caption.py content/scripts/02-csv-weekly-report.md            # writes .srt next to the script
    python3 tools/caption.py SCRIPT -o out.srt
    python3 tools/caption.py SCRIPT --check       # only validate, write nothing
    python3 tools/caption.py SCRIPT --durations   # print section lengths in seconds (used by assemble.sh)
    python3 tools/caption.py SCRIPT --allow-brackets  # write SRT even if [placeholders] remain (for test cuts)

Checks (exit code 1 if any fail):
    - voiceover (all VO: lines) under 120 words
    - every caption under 8 words
    - no [BRACKET] placeholders left (unless --allow-brackets)
    - sections are in order, don't overlap, and the HOOK ends by 0:03
    - total length between 30 and 45 seconds
"""
import argparse
import re
import sys
from pathlib import Path

SECTION_RE = re.compile(r"^##\s+(.+?)\s*\[(\d+):(\d{2}(?:\.\d+)?)\s*-\s*(\d+):(\d{2}(?:\.\d+)?)\]\s*$")
MAX_VO_WORDS = 120          # "under 120"
MAX_CAPTION_WORDS = 8       # "under 8"
GAP = 0.05                  # small gap between consecutive captions, seconds


def parse(path):
    sections = []
    current = None
    mode = None
    for lineno, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.rstrip()
        m = SECTION_RE.match(line)
        if m:
            name, m1, s1, m2, s2 = m.groups()
            current = {
                "name": name.strip(),
                "start": int(m1) * 60 + float(s1),
                "end": int(m2) * 60 + float(s2),
                "vo": [],
                "captions": [],
                "line": lineno,
            }
            sections.append(current)
            mode = None
            continue
        if line.startswith("## ") or line.startswith("# "):
            current, mode = None, None
            continue
        if current is None:
            continue
        if line.startswith("VO:"):
            current["vo"].append(line[3:].strip())
            mode = None
        elif line.startswith("CAPTIONS:"):
            mode = "captions"
        elif line.startswith("SCREEN:"):
            mode = None
        elif mode == "captions" and line.lstrip().startswith("- "):
            current["captions"].append(line.lstrip()[2:].strip())
        elif line.strip() == "":
            mode = None if mode != "captions" else mode
    return sections


def words(text):
    return len(text.split())


def validate(sections, allow_brackets):
    errors, warnings = [], []
    if not sections:
        errors.append("no sections found (expected lines like '## HOOK [0:00-0:02]')")
        return errors, warnings
    prev_end = 0.0
    for s in sections:
        where = f"{s['name']} (line {s['line']})"
        if s["end"] <= s["start"]:
            errors.append(f"{where}: end time is not after start time")
        if s["start"] < prev_end - 1e-6:
            errors.append(f"{where}: starts before the previous section ends")
        elif s["start"] > prev_end + 1e-6:
            warnings.append(f"{where}: {s['start'] - prev_end:.2f}s gap before this section (no captions there)")
        prev_end = s["end"]
        if not s["captions"]:
            warnings.append(f"{where}: no captions")
        for c in s["captions"]:
            if words(c) >= MAX_CAPTION_WORDS:
                errors.append(f"{where}: caption has {words(c)} words (must be under {MAX_CAPTION_WORDS}): {c!r}")
            if "[" in c and not allow_brackets:
                errors.append(f"{where}: caption still has a [placeholder]: {c!r}")
        for v in s["vo"]:
            if "[" in v and not allow_brackets:
                errors.append(f"{where}: VO still has a [placeholder]")
                break
        per = (s["end"] - s["start"]) / max(len(s["captions"]), 1)
        if s["captions"] and per < 1.0:
            warnings.append(f"{where}: only {per:.2f}s per caption, hard to read")
    hook = sections[0]
    if "HOOK" not in hook["name"].upper():
        warnings.append("first section is not named HOOK")
    elif hook["end"] > 3.0:
        errors.append(f"HOOK runs to {hook['end']:.1f}s; the result or problem must land in the first 2 s")
    vo_total = sum(words(v) for s in sections for v in s["vo"])
    if vo_total >= MAX_VO_WORDS:
        errors.append(f"voiceover is {vo_total} words (must be under {MAX_VO_WORDS})")
    total = sections[-1]["end"]
    if not 30 <= total <= 45:
        errors.append(f"video is {total:.1f}s long (target 30-45s)")
    return errors, warnings


def ts(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def to_srt(sections):
    out, n = [], 0
    for s in sections:
        caps = s["captions"]
        if not caps:
            continue
        step = (s["end"] - s["start"]) / len(caps)
        for i, text in enumerate(caps):
            start = s["start"] + i * step
            end = s["start"] + (i + 1) * step
            if i < len(caps) - 1:
                end -= GAP
            n += 1
            out.append(f"{n}\n{ts(start)} --> {ts(end)}\n{text}\n")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script", help="path to a script .md file")
    ap.add_argument("-o", "--output", help="SRT path (default: script path with .srt)")
    ap.add_argument("--check", action="store_true", help="validate only, write nothing")
    ap.add_argument("--durations", action="store_true", help="print one section length (seconds) per line and exit")
    ap.add_argument("--allow-brackets", action="store_true", help="don't fail on [placeholders] (for test cuts)")
    args = ap.parse_args()

    sections = parse(args.script)

    if args.durations:
        if not sections:
            sys.exit("caption.py: no sections found")
        for s in sections:
            print(f"{s['end'] - s['start']:.3f}")
        return

    errors, warnings = validate(sections, args.allow_brackets)
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    for e in errors:
        print(f"error: {e}", file=sys.stderr)

    vo_total = sum(words(v) for s in sections for v in s["vo"])
    n_caps = sum(len(s["captions"]) for s in sections)
    length = sections[-1]["end"] if sections else 0
    print(f"{args.script}: {len(sections)} sections, {length:.1f}s, {vo_total} VO words, {n_caps} captions",
          file=sys.stderr)

    if errors:
        sys.exit(1)
    if args.check:
        return

    out = Path(args.output) if args.output else Path(args.script).with_suffix(".srt")
    out.write_text(to_srt(sections), encoding="utf-8")
    print(f"wrote {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
